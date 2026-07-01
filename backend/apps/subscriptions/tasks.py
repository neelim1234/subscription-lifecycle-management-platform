"""
Celery tasks for the Subscription Lifecycle Management Platform.

Tasks:
    auto_renewal_task     → Runs daily at 02:00 AM (Asia/Kolkata)
    expiry_checker_task   → Runs daily at 02:05 AM (Asia/Kolkata)

Celery Beat schedule entries for these tasks are created via a data migration
(apps/subscriptions/migrations/0002_celery_beat_tasks.py) — no manual admin
configuration required.

Date arithmetic (approved rule — inclusive end_date):
    new_start = subscription.end_date + timedelta(days=1)
    new_end   = new_start + timedelta(days=plan.duration_days - 1)

This preserves exact cycle lengths without off-by-one errors.
"""

import logging
from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    name='subscriptions.auto_renewal_task',
    max_retries=3,
    default_retry_delay=300,  # 5-minute retry delay
)
def auto_renewal_task(self):
    """
    Auto-renewal task — runs daily at 02:00 AM.

    Finds all ACTIVE subscriptions with auto_renew=True whose end_date <= today,
    then for each:

    Case A — Plan is deactivated (is_active=False):
        → Status = EXPIRED, auto_renew = False  (cannot renew a dead plan)

    Case B — Scheduled plan change pending:
        → Apply change (swap plan), compute new cycle, create renewal Invoice

    Case C — Normal renewal:
        → Compute new cycle using current plan, create renewal Invoice

    All DB operations for each subscription are wrapped in transaction.atomic()
    to prevent partial state on failure. Each subscription is processed
    independently — one failure does not block others.

    Uses select_related() to load all required relations in a single JOIN query,
    avoiding N+1 queries in the loop.
    """

    from apps.subscriptions.models import (
        Subscription, Invoice, SubscriptionStatus, InvoiceType
    )

    today = date.today()
    renewed = 0
    expired_on_inactive = 0
    errors = 0

    candidates = (
        Subscription.objects
        .filter(
            end_date__lte=today,
            auto_renew=True,
            status=SubscriptionStatus.ACTIVE,
        )
        .select_related(
            'plan',
            'plan__business',
            'scheduled_plan',
            'customer',
            'business',
        )
    )

    for subscription in candidates:
        try:
            with transaction.atomic():
                plan = subscription.plan

                # Case A: Plan has been deactivated — expire instead of renew
                if not plan.is_active:
                    subscription.status = SubscriptionStatus.EXPIRED
                    subscription.auto_renew = False
                    subscription.save(update_fields=['status', 'auto_renew', 'updated_at'])
                    expired_on_inactive += 1
                    logger.info(
                        f'auto_renewal: subscription {subscription.id} expired '
                        f'(plan {plan.id} is deactivated)'
                    )
                    continue

                # Case B: Apply scheduled plan change
                if subscription.scheduled_plan_id:
                    plan = subscription.apply_scheduled_change()

                # Compute new cycle (inclusive end_date)
                new_start = subscription.end_date + timedelta(days=1)
                new_end = new_start + timedelta(days=plan.duration_days - 1)

                # Create renewal invoice (snapshot from plan at renewal time)
                amount = Invoice.compute_amount(plan.price, plan.discount_percent)
                Invoice.objects.create(
                    subscription=subscription,
                    customer=subscription.customer,
                    business=subscription.business,
                    plan_snapshot_name=plan.plan_name,
                    plan_snapshot_price=plan.price,
                    discount_snapshot=plan.discount_percent,
                    amount_charged=amount,
                    billing_period_start=new_start,
                    billing_period_end=new_end,
                    invoice_type=InvoiceType.RENEWAL,
                )

                # Update subscription (plan may have changed via scheduled change)
                subscription.plan = plan
                subscription.start_date = new_start
                subscription.end_date = new_end
                subscription.status = SubscriptionStatus.ACTIVE
                subscription.save(update_fields=[
                    'plan', 'start_date', 'end_date', 'status',
                    'scheduled_plan', 'scheduled_change_type',
                    'updated_at',
                ])

                renewed += 1
                logger.info(
                    f'auto_renewal: subscription {subscription.id} renewed → '
                    f'{new_start} – {new_end}'
                )

        except Exception as exc:
            errors += 1
            logger.error(
                f'auto_renewal: FAILED for subscription {subscription.id}: {exc}',
                exc_info=True,
            )

    result = {
        'renewed': renewed,
        'expired_on_inactive_plan': expired_on_inactive,
        'errors': errors,
        'ran_at': today.isoformat(),
    }
    logger.info(f'auto_renewal_task complete: {result}')
    return result


@shared_task(
    bind=True,
    name='subscriptions.expiry_checker_task',
    max_retries=3,
    default_retry_delay=300,
)
def expiry_checker_task(self):
    """
    Expiry checker task — runs daily at 02:05 AM (5 min after auto_renewal_task).

    Finds all ACTIVE subscriptions with auto_renew=False whose end_date < today
    and transitions them to their terminal state:

        cancelled_at IS NOT NULL → CANCELLED  (customer explicitly cancelled)
        cancelled_at IS NULL     → EXPIRED    (natural lapse, no cancellation intent)

    Uses bulk .update() for efficiency (avoids per-row save() calls).
    updated_at is set manually because auto_now does not trigger on .update().
    """

    from apps.subscriptions.models import Subscription, SubscriptionStatus

    today = date.today()
    now = timezone.now()

    # Base queryset: ACTIVE, no auto-renew, end_date has passed
    lapsed = Subscription.objects.filter(
        end_date__lt=today,
        auto_renew=False,
        status=SubscriptionStatus.ACTIVE,
    )

    # Explicitly cancelled → CANCELLED
    cancelled_count = lapsed.filter(cancelled_at__isnull=False).update(
        status=SubscriptionStatus.CANCELLED,
        updated_at=now,
    )

    # Natural lapse (auto_renew turned off, never explicitly cancelled) → EXPIRED
    expired_count = lapsed.filter(cancelled_at__isnull=True).update(
        status=SubscriptionStatus.EXPIRED,
        updated_at=now,
    )

    result = {
        'cancelled': cancelled_count,
        'expired': expired_count,
        'ran_at': today.isoformat(),
    }
    logger.info(f'expiry_checker_task complete: {result}')
    return result
