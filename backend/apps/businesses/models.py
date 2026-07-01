"""
Business models — BusinessProfile and SubscriptionPlan.

BusinessProfile represents the tenant entity. Every SubscriptionPlan,
Subscription, and Invoice trace back to a BusinessProfile via FK.

Multi-tenancy isolation is enforced at the application layer:
all queries against these models are filtered by business_id extracted
from the authenticated user's JWT payload.

SubscriptionPlan uses JSONB features_metadata for flexible, business-defined
feature lists that are display-only (never queried by platform logic).
"""

import uuid
from django.db import models
from django.utils.text import slugify


class BusinessProfile(models.Model):
    """
    Extended profile for business admin users.

    Represents a registered business (tenant) on the platform.
    One BusinessProfile exists per business admin User (OneToOne).

    The business_slug is auto-generated from business_name at signup
    with suffix appended on conflict (e.g., fitpro-gym, fitpro-gym-2).
    It is immutable after creation for URL stability.

    Relationships:
        user (OneToOne → users.User)
        plans (reverse FK → SubscriptionPlan)
        subscriptions (reverse FK → subscriptions.Subscription, denormalized)
        invoices (reverse FK → subscriptions.Invoice, denormalized)
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.OneToOneField(
        'users.User',
        on_delete=models.CASCADE,
        related_name='business_profile',
        help_text='The admin user account that owns this business profile.'
    )
    business_name = models.CharField(
        max_length=255,
        help_text='Display name of the business (e.g., "FitPro Gym").'
    )
    business_slug = models.SlugField(
        max_length=100,
        unique=True,
        help_text=(
            'URL-safe identifier auto-generated from business_name. '
            'Immutable after creation. Used in public discovery URLs.'
        )
    )
    business_type = models.CharField(
        max_length=100,
        blank=True,
        help_text='Free-text business category (e.g., "Gym", "EdTech", "OTT").'
    )
    description = models.TextField(
        blank=True,
        help_text='Optional public-facing description of the business.'
    )
    logo_url = models.URLField(
        max_length=500,
        blank=True,
        help_text='Optional URL to the business logo image.'
    )
    website = models.URLField(
        max_length=500,
        blank=True,
        help_text='Optional external website URL.'
    )
    is_verified = models.BooleanField(
        default=False,
        help_text='Platform admin approval flag. Future-ready — not enforced in Phase 1.'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Business Profile'
        verbose_name_plural = 'Business Profiles'
        db_table = 'business_profiles'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.business_name} ({self.business_slug})'

    @staticmethod
    def generate_unique_slug(business_name):
        """
        Generate a unique URL-safe slug from business_name.

        Algorithm:
            1. Slugify the name: "FitPro Gym" → "fitpro-gym"
            2. Check if slug exists in DB
            3. If collision, append incrementing suffix: "fitpro-gym-2", "fitpro-gym-3"

        Args:
            business_name (str): The display name to slugify.

        Returns:
            str: A unique slug string.
        """
        base_slug = slugify(business_name)
        slug = base_slug
        counter = 2

        while BusinessProfile.objects.filter(business_slug=slug).exists():
            slug = f'{base_slug}-{counter}'
            counter += 1

        return slug


class SubscriptionPlan(models.Model):
    """
    A subscription plan offered by a business.

    Plans are fully dynamic — each business defines its own plan catalogue.
    No platform-level plan hierarchy (no hardcoded Silver/Gold/Premium tiers).

    Plans are NEVER hard-deleted. Deactivation (is_active = False) prevents
    new subscriptions while leaving existing subscriptions unaffected until
    their end_date. Auto-renewal is also blocked for subscriptions on
    deactivated plans (enforced in Celery tasks).

    features_metadata is a JSONB field containing business-defined key-value
    feature descriptors. It is display-only — platform logic never queries
    inside this field.

    Unique constraint: (business, plan_code) — plan codes unique per business.

    Relationships:
        business (FK → BusinessProfile)
        subscriptions (reverse FK → subscriptions.Subscription)
        scheduled_subscriptions (reverse FK → Subscription.scheduled_plan)
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    business = models.ForeignKey(
        BusinessProfile,
        on_delete=models.CASCADE,
        related_name='plans',
        help_text='The business that owns this plan.'
    )
    plan_name = models.CharField(
        max_length=255,
        help_text='Display name of the plan (e.g., "Monthly", "Family Pack", "DSA Bootcamp").'
    )
    plan_code = models.CharField(
        max_length=100,
        help_text=(
            'Business-defined code for internal reference (e.g., "GYM-MONTHLY-001"). '
            'Must be unique within the business.'
        )
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Plan price in the platform\'s default currency (INR).'
    )
    duration_days = models.PositiveIntegerField(
        help_text='Subscription cycle length in days (e.g., 30 for monthly, 365 for annual).'
    )
    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text='Optional discount percentage applied at purchase (0–100).'
    )
    features_metadata = models.JSONField(
        null=True,
        blank=True,
        help_text=(
            'Business-defined feature key-values (stored as PostgreSQL JSONB). '
            'Display-only — platform logic never queries inside this field. '
            'Examples: {"pool_access": true} | {"screens": 4, "resolution": "4K"}'
        )
    )
    description = models.TextField(
        blank=True,
        help_text='Optional human-readable description of what this plan includes.'
    )
    is_active = models.BooleanField(
        default=True,
        help_text=(
            'Controls plan visibility and purchasability. '
            'False = deactivated: no new subscriptions allowed. '
            'Existing active subscriptions are NOT affected. '
            'Auto-renewal is blocked for subscriptions on deactivated plans.'
        )
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Subscription Plan'
        verbose_name_plural = 'Subscription Plans'
        db_table = 'subscription_plans'
        ordering = ['business', 'plan_name']
        constraints = [
            models.UniqueConstraint(
                fields=['business', 'plan_code'],
                name='unique_plan_code_per_business'
            ),
            models.CheckConstraint(
                condition=models.Q(price__gte=0),
                name='plan_price_non_negative'
            ),
            models.CheckConstraint(
                condition=models.Q(duration_days__gt=0),
                name='plan_duration_positive'
            ),
            models.CheckConstraint(
                condition=models.Q(discount_percent__gte=0) & models.Q(discount_percent__lte=100),
                name='plan_discount_valid_range'
            ),
        ]

    def __str__(self):
        status = 'Active' if self.is_active else 'Inactive'
        return f'{self.plan_name} — {self.business.business_name} [{status}]'

    @property
    def effective_price(self):
        """
        Compute the final price after applying discount.

        Returns:
            Decimal: price × (1 - discount_percent / 100)
        """
        from decimal import Decimal
        discount = self.discount_percent or Decimal('0')
        return self.price * (1 - discount / Decimal('100'))
