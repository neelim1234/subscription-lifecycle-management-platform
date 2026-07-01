"""
Subscription serializers for the Subscription Lifecycle Management Platform.

Key design rules enforced here:
    - Duplicate ACTIVE subscription check in PurchaseSerializer (approved business rule)
    - Inclusive end_date: end_date = start_date + timedelta(days=duration_days - 1)
    - Renewal logic: new_start = old_end_date + timedelta(days=1)
                     new_end   = new_start + timedelta(days=duration_days - 1)
    - All Subscription + Invoice creation is wrapped in transaction.atomic()
    - Invoice snapshot fields are always taken from the plan at the moment of purchase/renewal
"""

from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction

from rest_framework import serializers

from apps.businesses.models import SubscriptionPlan
from apps.businesses.serializers import SubscriptionPlanBriefSerializer

from .models import Subscription, Invoice, SubscriptionStatus, InvoiceType, ScheduledChangeType


# ─── Read Serializers ─────────────────────────────────────────────────────────

class InvoiceSerializer(serializers.ModelSerializer):
    """Full read serializer for a single invoice (from customer's perspective)."""

    class Meta:
        model = Invoice
        fields = [
            'id', 'plan_snapshot_name', 'plan_snapshot_price',
            'discount_snapshot', 'amount_charged',
            'invoice_type', 'billing_period_start', 'billing_period_end',
            'created_at',
        ]
        read_only_fields = fields


class SubscriptionSerializer(serializers.ModelSerializer):
    """
    Full read serializer for Subscription (customer-facing).

    Nests plan and scheduled_plan as brief representations.
    Exposes computed properties from the model as read-only fields.
    """

    plan = SubscriptionPlanBriefSerializer(read_only=True)
    scheduled_plan = SubscriptionPlanBriefSerializer(read_only=True)
    business_name = serializers.CharField(source='business.business_name', read_only=True)
    business_slug = serializers.CharField(source='business.business_slug', read_only=True)
    is_pending_cancellation = serializers.BooleanField(read_only=True)
    has_scheduled_change = serializers.BooleanField(read_only=True)

    class Meta:
        model = Subscription
        fields = [
            'id',
            'plan',
            'business_name',
            'business_slug',
            'status',
            'start_date',
            'end_date',
            'auto_renew',
            'scheduled_plan',
            'scheduled_change_type',
            'is_pending_cancellation',
            'has_scheduled_change',
            'cancelled_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


# ─── Write Serializers (Action Serializers) ───────────────────────────────────

class PurchaseSerializer(serializers.Serializer):
    """
    Handles subscription purchase.

    Input:
        { "plan_id": "<uuid>" }

    Validations (in order):
        1. Plan exists
        2. Plan is active (is_active == True)
        3. No existing ACTIVE subscription for (customer, plan)  ← approved business rule

    On success, creates:
        - Subscription (status=ACTIVE)
        - Invoice (invoice_type='new', snapshot from plan)

    Date arithmetic (inclusive end_date):
        start_date = today
        end_date   = today + timedelta(days=duration_days - 1)

    Returns the created Subscription instance.
    """

    plan_id = serializers.UUIDField()

    def validate_plan_id(self, value):
        try:
            plan = SubscriptionPlan.objects.select_related('business').get(pk=value)
        except SubscriptionPlan.DoesNotExist:
            raise serializers.ValidationError('Plan not found.')

        if not plan.is_active:
            raise serializers.ValidationError(
                'This plan is not currently available for subscription.'
            )

        # Store for use in validate() and create()
        self._plan = plan
        return value

    def validate(self, data):
        request = self.context['request']
        customer_profile = request.user.customer_profile

        # ── Business rule: no duplicate ACTIVE subscription on same plan ──────
        if Subscription.objects.filter(
            customer=customer_profile,
            plan_id=data['plan_id'],
            status=SubscriptionStatus.ACTIVE,
        ).exists():
            raise serializers.ValidationError({
                'detail': 'You already have an active subscription to this plan.'
            })

        return data

    def create(self, validated_data):
        request = self.context['request']
        customer_profile = request.user.customer_profile
        plan = self._plan

        # Inclusive end_date (approved date arithmetic)
        start_date = date.today()
        end_date = start_date + timedelta(days=plan.duration_days - 1)

        with transaction.atomic():
            subscription = Subscription.objects.create(
                customer=customer_profile,
                plan=plan,
                business=plan.business,
                status=SubscriptionStatus.ACTIVE,
                start_date=start_date,
                end_date=end_date,
                auto_renew=True,
            )

            amount = Invoice.compute_amount(plan.price, plan.discount_percent)
            Invoice.objects.create(
                subscription=subscription,
                customer=customer_profile,
                business=plan.business,
                plan_snapshot_name=plan.plan_name,
                plan_snapshot_price=plan.price,
                discount_snapshot=plan.discount_percent,
                amount_charged=amount,
                billing_period_start=start_date,
                billing_period_end=end_date,
                invoice_type=InvoiceType.NEW,
            )

        return subscription


class RenewSerializer(serializers.Serializer):
    """
    Handles manual subscription renewal.

    Valid for: EXPIRED or CANCELLED subscriptions only.

    Validations:
        1. Subscription is not ACTIVE
        2. Plan is still active

    Date arithmetic (preserves exact cycle length):
        new_start = today
        new_end   = today + timedelta(days=duration_days - 1)

    On success, creates:
        - Updates existing Subscription (status=ACTIVE, new cycle dates)
        - Invoice (invoice_type='renewal', snapshot from plan)
        - Clears cancelled_at if set

    Returns the updated Subscription instance.
    """

    def validate(self, data):
        subscription = self.context['subscription']

        if subscription.status == SubscriptionStatus.ACTIVE:
            raise serializers.ValidationError({
                'detail': 'This subscription is already active.'
            })

        if not subscription.plan.is_active:
            raise serializers.ValidationError({
                'detail': (
                    'Cannot renew: the plan is no longer available. '
                    'Please subscribe to a different plan.'
                )
            })

        return data

    def save(self):
        subscription = self.context['subscription']
        plan = subscription.plan

        # Inclusive end_date
        new_start = date.today()
        new_end = new_start + timedelta(days=plan.duration_days - 1)

        with transaction.atomic():
            subscription.status = SubscriptionStatus.ACTIVE
            subscription.start_date = new_start
            subscription.end_date = new_end
            subscription.auto_renew = True
            subscription.cancelled_at = None
            subscription.save(update_fields=[
                'status', 'start_date', 'end_date',
                'auto_renew', 'cancelled_at', 'updated_at',
            ])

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

        return subscription


class ScheduleChangeSerializer(serializers.Serializer):
    """
    Handles scheduling a plan upgrade or downgrade for the next renewal.

    Input:
        { "new_plan_id": "<uuid>", "change_type": "upgrade"|"downgrade" }

    Validations:
        1. Subscription is ACTIVE
        2. Target plan exists and belongs to the same business
        3. Target plan is active
        4. Target plan is different from the current plan

    On success, sets:
        subscription.scheduled_plan = new_plan
        subscription.scheduled_change_type = change_type

    Applied by Celery auto_renewal_task at the next cycle boundary.
    """

    new_plan_id = serializers.UUIDField()
    change_type = serializers.ChoiceField(choices=[c[0] for c in ScheduledChangeType.choices])

    def validate_new_plan_id(self, value):
        try:
            plan = SubscriptionPlan.objects.get(pk=value)
        except SubscriptionPlan.DoesNotExist:
            raise serializers.ValidationError('Plan not found.')
        self._new_plan = plan
        return value

    def validate(self, data):
        subscription = self.context['subscription']
        new_plan = self._new_plan

        if subscription.status != SubscriptionStatus.ACTIVE:
            raise serializers.ValidationError({
                'detail': 'Can only schedule changes for active subscriptions.'
            })

        if str(new_plan.business_id) != str(subscription.business_id):
            raise serializers.ValidationError({
                'new_plan_id': 'Cannot switch to a plan from a different business.'
            })

        if not new_plan.is_active:
            raise serializers.ValidationError({
                'new_plan_id': 'The target plan is not currently active.'
            })

        if str(new_plan.id) == str(subscription.plan_id):
            raise serializers.ValidationError({
                'new_plan_id': 'The target plan is the same as the current plan.'
            })

        return data

    def save(self):
        subscription = self.context['subscription']
        subscription.scheduled_plan = self._new_plan
        subscription.scheduled_change_type = self.validated_data['change_type']
        subscription.save(update_fields=[
            'scheduled_plan', 'scheduled_change_type', 'updated_at'
        ])
        return subscription


class AutoRenewSerializer(serializers.Serializer):
    """
    Toggles the auto_renew flag on an ACTIVE subscription.

    Input:
        { "auto_renew": true|false }

    Validation:
        Subscription must be ACTIVE.

    Note: Setting auto_renew=False does NOT cancel the subscription.
    The customer retains access until end_date; it simply won't renew.
    To explicitly cancel (guaranteeing CANCELLED terminal state vs EXPIRED),
    use the CancelView instead.
    """

    auto_renew = serializers.BooleanField()

    def validate(self, data):
        subscription = self.context['subscription']
        if subscription.status != SubscriptionStatus.ACTIVE:
            raise serializers.ValidationError({
                'detail': 'Can only toggle auto-renew on active subscriptions.'
            })
        return data

    def save(self):
        subscription = self.context['subscription']
        subscription.auto_renew = self.validated_data['auto_renew']
        subscription.save(update_fields=['auto_renew', 'updated_at'])
        return subscription
