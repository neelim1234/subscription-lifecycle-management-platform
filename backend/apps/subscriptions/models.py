"""
Subscription models — Subscription and Invoice.

Subscription is the core domain entity of the platform.
One row represents one customer's ownership of one plan cycle,
with full lifecycle state, renewal settings, and optional scheduled plan change.

Invoice is an immutable billing record generated per subscription cycle.
It captures a snapshot of plan pricing at the time of each cycle, ensuring
historical revenue data remains accurate even if plan prices are later updated.

State Machine:
    ACTIVE → ACTIVE (auto-renewal)
    ACTIVE → EXPIRED (natural lapse, auto_renew=False, no cancel intent)
    ACTIVE → CANCELLED (explicit cancel, runs to end_date, then terminal)
    EXPIRED → ACTIVE (manual renewal)
    CANCELLED → ACTIVE (manual renewal)

PENDING state deliberately omitted (no payment gateway in scope).

Scheduled Changes:
    Upgrade/downgrade is stored in-row as (scheduled_plan, scheduled_change_type).
    It is a sub-state modifier on ACTIVE — not a separate primary state.
    Applied atomically by Celery auto_renewal_task at cycle boundary.

Denormalization:
    business_id is denormalized onto Subscription and Invoice for query efficiency:
    - Business dashboard queries (filter by business_id) avoid plan JOIN.
    - Revenue aggregation SUM(amount_charged) WHERE business_id = X is O(1) index scan.
"""

import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone


class SubscriptionStatus(models.TextChoices):
    """
    Primary states of a Subscription.

    ACTIVE: Subscription is live. Customer has full access.
    EXPIRED: Lapsed naturally. auto_renew was False, no explicit cancellation.
    CANCELLED: Explicitly cancelled by customer. Ran to end_date, now terminal.

    Transitions:
        purchase()          → ACTIVE
        auto_renew=True     → ACTIVE (new cycle, Celery)
        auto_renew=False    → EXPIRED (Celery, no cancelled_at set)
        cancel()            → ACTIVE* → CANCELLED (after end_date, Celery)
        renew() [manual]    → ACTIVE  (from EXPIRED or CANCELLED)
    """
    ACTIVE = 'active', 'Active'
    EXPIRED = 'expired', 'Expired'
    CANCELLED = 'cancelled', 'Cancelled'


class ScheduledChangeType(models.TextChoices):
    """Type of plan change scheduled for next renewal."""
    UPGRADE = 'upgrade', 'Upgrade'
    DOWNGRADE = 'downgrade', 'Downgrade'


class InvoiceType(models.TextChoices):
    """Distinguishes first-purchase invoices from renewal invoices."""
    NEW = 'new', 'New Subscription'
    RENEWAL = 'renewal', 'Renewal'


class Subscription(models.Model):
    """
    Core domain entity — one customer's subscription to one plan cycle.

    Each row tracks:
    - WHO subscribed (customer FK)
    - WHAT they subscribed to (plan FK)
    - WHICH business it belongs to (business FK — denormalized)
    - WHEN the cycle runs (start_date / end_date)
    - WHAT STATE it is in (status)
    - WHETHER it auto-renews (auto_renew)
    - IF a plan change is pending (scheduled_plan / scheduled_change_type)
    - IF it was explicitly cancelled (cancelled_at)

    Business Rule — No duplicate ACTIVE subscriptions on same plan:
    Enforced at the API layer before creation:
        EXISTS Subscription WHERE customer=X AND plan=Y AND status='active'
        → Reject with 409 Conflict
    NOT a DB unique constraint: EXPIRED/CANCELLED records must not block
    re-subscription to the same plan.

    Scheduled Change Invariant:
    scheduled_plan and scheduled_change_type are either both null or both non-null.
    Enforced via CheckConstraint.

    Indexes:
    - end_date: daily Celery tasks query WHERE end_date <= today
    - status: frequent filter in business dashboard and customer subscription list
    - (customer, status): customer subscription list filtered by status
    - (business, status): business dashboard subscriptions filtered by status
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    # ── Core FKs ──────────────────────────────────────────────────────────────
    customer = models.ForeignKey(
        'customers.CustomerProfile',
        on_delete=models.CASCADE,
        related_name='subscriptions',
        help_text='The customer who owns this subscription.'
    )
    plan = models.ForeignKey(
        'businesses.SubscriptionPlan',
        on_delete=models.PROTECT,
        related_name='subscriptions',
        help_text='The currently active plan for this subscription cycle.'
    )
    business = models.ForeignKey(
        'businesses.BusinessProfile',
        on_delete=models.CASCADE,
        related_name='subscriptions',
        help_text=(
            'Denormalized FK to the plan\'s business. '
            'Avoids JOIN in business dashboard queries.'
        )
    )

    # ── Lifecycle State ───────────────────────────────────────────────────────
    status = models.CharField(
        max_length=20,
        choices=SubscriptionStatus.choices,
        default=SubscriptionStatus.ACTIVE,
        db_index=True,
        help_text='Current lifecycle state of this subscription.'
    )

    # ── Cycle Dates ───────────────────────────────────────────────────────────
    start_date = models.DateField(
        help_text='Start date of the current billing cycle.'
    )
    end_date = models.DateField(
        db_index=True,
        help_text=(
            'End date of the current billing cycle. '
            'Indexed — queried daily by Celery expiry and renewal tasks.'
        )
    )

    # ── Renewal Settings ──────────────────────────────────────────────────────
    auto_renew = models.BooleanField(
        default=True,
        help_text=(
            'If True, Celery will automatically create a new cycle when this '
            'subscription expires. If False, subscription will expire naturally.'
        )
    )

    # ── Scheduled Plan Change ─────────────────────────────────────────────────
    scheduled_plan = models.ForeignKey(
        'businesses.SubscriptionPlan',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='scheduled_subscriptions',
        help_text=(
            'Target plan for a pending upgrade or downgrade. '
            'Applied at next renewal cycle by Celery. '
            'Must be from the same business as the current plan. '
            'Cleared after application or after explicit removal.'
        )
    )
    scheduled_change_type = models.CharField(
        max_length=20,
        choices=ScheduledChangeType.choices,
        null=True,
        blank=True,
        help_text=(
            'Type of scheduled plan change. '
            'Either both scheduled_plan and scheduled_change_type are set, '
            'or both are null — enforced via DB constraint.'
        )
    )

    # ── Cancellation ──────────────────────────────────────────────────────────
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=(
            'Timestamp of explicit cancellation request by customer. '
            'When set, subscription remains ACTIVE until end_date, '
            'then Celery transitions it to CANCELLED (not EXPIRED). '
            'Null = not explicitly cancelled (natural lapse → EXPIRED).'
        )
    )

    # ── Timestamps ────────────────────────────────────────────────────────────
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Subscription'
        verbose_name_plural = 'Subscriptions'
        db_table = 'subscriptions'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['end_date'],
                name='idx_sub_end_date'
            ),
            models.Index(
                fields=['customer', 'status'],
                name='idx_sub_customer_status'
            ),
            models.Index(
                fields=['business', 'status'],
                name='idx_sub_business_status'
            ),
            models.Index(
                fields=['auto_renew', 'status', 'end_date'],
                name='idx_sub_renewal_candidates'
            ),
        ]
        constraints = [
            # Scheduled change fields must both be set or both be null
            models.CheckConstraint(
                condition=(
                    models.Q(scheduled_plan__isnull=True, scheduled_change_type__isnull=True) |
                    models.Q(scheduled_plan__isnull=False, scheduled_change_type__isnull=False)
                ),
                name='consistent_scheduled_change_fields'
            ),
        ]

    def __str__(self):
        return (
            f'{self.customer.full_name} → {self.plan.plan_name} '
            f'[{self.get_status_display()}] '
            f'({self.start_date} – {self.end_date})'
        )

    # ── State Machine Helpers ─────────────────────────────────────────────────
    @property
    def is_active(self):
        """True if subscription is currently live."""
        return self.status == SubscriptionStatus.ACTIVE

    @property
    def is_pending_cancellation(self):
        """
        True if subscription has been cancelled but is still within its active period.

        State: ACTIVE + cancelled_at IS NOT NULL
        Celery will transition to CANCELLED at end_date.
        """
        return self.status == SubscriptionStatus.ACTIVE and self.cancelled_at is not None

    @property
    def has_scheduled_change(self):
        """True if a plan upgrade or downgrade is queued for next renewal."""
        return self.scheduled_plan_id is not None

    def cancel(self):
        """
        Initiate subscription cancellation.

        Sets auto_renew=False and records cancelled_at timestamp.
        Status remains ACTIVE — customer retains access until end_date.
        Clears any pending scheduled plan change.
        Celery transitions to CANCELLED after end_date is reached.
        """
        self.auto_renew = False
        self.cancelled_at = timezone.now()
        self.scheduled_plan = None
        self.scheduled_change_type = None
        self.save(update_fields=[
            'auto_renew', 'cancelled_at',
            'scheduled_plan', 'scheduled_change_type',
            'updated_at'
        ])

    def apply_scheduled_change(self):
        """
        Apply the pending plan change at renewal time.

        Swaps current plan for scheduled_plan, then clears
        the scheduled change fields. Called by Celery auto_renewal_task.
        Returns the new plan so the caller can compute the new cycle.
        """
        new_plan = self.scheduled_plan
        self.plan = new_plan
        self.scheduled_plan = None
        self.scheduled_change_type = None
        return new_plan


class Invoice(models.Model):
    """
    Immutable billing record for one subscription cycle.

    Generated when:
    - A customer first purchases a plan (invoice_type='new')
    - Celery auto-renews a subscription (invoice_type='renewal')

    Contains snapshot fields (plan_snapshot_name, plan_snapshot_price,
    discount_snapshot) that freeze the plan state at the moment of billing.
    This ensures historical revenue figures remain accurate even if the
    business later updates plan prices.

    amount_charged = plan_snapshot_price × (1 - discount_snapshot / 100)

    Denormalization:
    customer and business FKs are duplicated here for query efficiency:
    - Revenue: SELECT SUM(amount_charged) WHERE business_id = X
    - Customer billing history: SELECT * FROM invoices WHERE customer_id = Y

    Invoices are never modified after creation (immutable billing record).
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    # ── Core FKs ──────────────────────────────────────────────────────────────
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name='invoices',
        help_text='The subscription this invoice was generated for.'
    )
    customer = models.ForeignKey(
        'customers.CustomerProfile',
        on_delete=models.CASCADE,
        related_name='invoices',
        help_text='Denormalized customer FK for direct billing history queries.'
    )
    business = models.ForeignKey(
        'businesses.BusinessProfile',
        on_delete=models.CASCADE,
        related_name='invoices',
        help_text='Denormalized business FK for revenue aggregation queries.'
    )

    # ── Plan Snapshot (frozen at invoice creation time) ───────────────────────
    plan_snapshot_name = models.CharField(
        max_length=255,
        help_text='Plan name captured at invoice creation. Immutable historical record.'
    )
    plan_snapshot_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Plan price captured at invoice creation. Immutable historical record.'
    )
    discount_snapshot = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text='Discount percentage captured at invoice creation.'
    )

    # ── Computed Amount ───────────────────────────────────────────────────────
    amount_charged = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text=(
            'Final amount charged: plan_snapshot_price × (1 - discount_snapshot / 100). '
            'Computed and stored at invoice creation.'
        )
    )

    # ── Billing Period ────────────────────────────────────────────────────────
    billing_period_start = models.DateField(
        help_text='Start date of the billing period (matches subscription.start_date).'
    )
    billing_period_end = models.DateField(
        help_text='End date of the billing period (matches subscription.end_date).'
    )

    # ── Invoice Type ──────────────────────────────────────────────────────────
    invoice_type = models.CharField(
        max_length=20,
        choices=InvoiceType.choices,
        help_text='Whether this is a first purchase or an auto-renewal invoice.'
    )

    # ── Timestamp ─────────────────────────────────────────────────────────────
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text='Timestamp when this invoice was generated.'
    )

    class Meta:
        verbose_name = 'Invoice'
        verbose_name_plural = 'Invoices'
        db_table = 'invoices'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['business', 'created_at'],
                name='idx_invoice_business_date'
            ),
            models.Index(
                fields=['customer', 'created_at'],
                name='idx_invoice_customer_date'
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount_charged__gte=0),
                name='invoice_amount_non_negative'
            ),
            models.CheckConstraint(
                condition=models.Q(plan_snapshot_price__gte=0),
                name='invoice_snapshot_price_non_negative'
            ),
        ]

    def __str__(self):
        return (
            f'Invoice #{self.id} — {self.plan_snapshot_name} '
            f'({self.get_invoice_type_display()}) '
            f'₹{self.amount_charged}'
        )

    @classmethod
    def compute_amount(cls, price, discount_percent):
        """
        Compute the final charged amount from price and discount.

        Args:
            price (Decimal): Plan price.
            discount_percent (Decimal): Discount percentage (0–100).

        Returns:
            Decimal: price × (1 - discount_percent / 100), rounded to 2dp.
        """
        discount = Decimal(str(discount_percent or '0'))
        return round(Decimal(str(price)) * (1 - discount / Decimal('100')), 2)
