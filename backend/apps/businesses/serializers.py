"""
Business and Plan serializers.

Serializers in this module are used by both:
    - Business-facing authenticated endpoints (profile, plan CRUD, dashboard, etc.)
    - Public discovery endpoints (read-only business + plan browsing)

Naming convention:
    *Serializer        → read-only or general use
    *WriteSerializer   → create/update (write operations)
    *BriefSerializer   → lightweight nested representation
"""

from django.db.models import Count, Sum, Q

from rest_framework import serializers

from .models import BusinessProfile, SubscriptionPlan


# ─── BusinessProfile ─────────────────────────────────────────────────────────

class BusinessProfileSerializer(serializers.ModelSerializer):
    """
    Full read serializer for BusinessProfile.
    Used in public discovery endpoints and business admin profile GET.
    """

    class Meta:
        model = BusinessProfile
        fields = [
            'id', 'business_name', 'business_slug', 'business_type',
            'description', 'logo_url', 'website', 'is_verified', 'created_at',
        ]
        read_only_fields = fields


class BusinessProfileUpdateSerializer(serializers.ModelSerializer):
    """
    PATCH serializer for business admin updating their own profile.

    Immutable fields excluded:
        - business_slug (URL stability — never changes after creation)
        - user          (FK — cannot be reassigned)
        - is_verified   (platform admin controlled — not self-service)
    """

    class Meta:
        model = BusinessProfile
        fields = ['business_name', 'business_type', 'description', 'logo_url', 'website']


# ─── SubscriptionPlan ────────────────────────────────────────────────────────

class SubscriptionPlanSerializer(serializers.ModelSerializer):
    """
    Full read serializer for SubscriptionPlan.
    Includes computed `effective_price`.
    """

    effective_price = serializers.SerializerMethodField()

    class Meta:
        model = SubscriptionPlan
        fields = [
            'id', 'plan_name', 'plan_code', 'price', 'duration_days',
            'discount_percent', 'effective_price', 'features_metadata',
            'description', 'is_active', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'effective_price', 'created_at', 'updated_at']

    def get_effective_price(self, obj):
        return str(obj.effective_price)


class SubscriptionPlanCreateSerializer(serializers.ModelSerializer):
    """
    Write serializer for business admin creating a new plan.

    The `business` FK is injected from the authenticated user's JWT
    (never accepted from the request body — prevents cross-business injection).

    Validates `plan_code` uniqueness within the authenticated business.
    """

    class Meta:
        model = SubscriptionPlan
        fields = [
            'plan_name', 'plan_code', 'price', 'duration_days',
            'discount_percent', 'features_metadata', 'description',
        ]

    def validate_plan_code(self, value):
        business_id = self.context['request'].auth.get('business_id')
        if SubscriptionPlan.objects.filter(business_id=business_id, plan_code=value).exists():
            raise serializers.ValidationError(
                'A plan with this code already exists for your business.'
            )
        return value

    def create(self, validated_data):
        business_id = self.context['request'].auth.get('business_id')
        return SubscriptionPlan.objects.create(business_id=business_id, **validated_data)


class SubscriptionPlanUpdateSerializer(serializers.ModelSerializer):
    """
    PATCH serializer for updating plan details.

    Immutable fields excluded:
        - plan_code  (business reference key — changing breaks external integrations)
        - business   (FK — cannot be reassigned)
        - is_active  (managed via dedicated DELETE /plans/{id}/ endpoint)
    """

    class Meta:
        model = SubscriptionPlan
        fields = [
            'plan_name', 'price', 'duration_days',
            'discount_percent', 'features_metadata', 'description',
        ]


class SubscriptionPlanBriefSerializer(serializers.ModelSerializer):
    """
    Lightweight plan serializer for nesting inside Subscription responses.
    """

    effective_price = serializers.SerializerMethodField()

    class Meta:
        model = SubscriptionPlan
        fields = ['id', 'plan_name', 'plan_code', 'price', 'duration_days', 'effective_price', 'is_active']

    def get_effective_price(self, obj):
        return str(obj.effective_price)


# ─── Business-side Subscription + Invoice ────────────────────────────────────

class BusinessCustomerBriefSerializer(serializers.Serializer):
    """
    Lightweight customer representation for business customer list.
    This is a plain Serializer (not ModelSerializer) because it represents
    an annotated queryset, not a plain model instance.
    """

    id = serializers.UUIDField()
    full_name = serializers.CharField()
    email = serializers.EmailField(source='user.email')
    phone = serializers.CharField()
    active_subscription_count = serializers.IntegerField()
    created_at = serializers.DateTimeField()

    class Meta:
        pass


class BusinessSubscriptionSerializer(serializers.Serializer):
    """
    Read-only subscription representation from the business admin's perspective.
    Shows customer info alongside subscription state.
    """

    id = serializers.UUIDField()
    customer_id = serializers.UUIDField()
    customer_name = serializers.SerializerMethodField()
    customer_email = serializers.SerializerMethodField()
    plan_id = serializers.UUIDField()
    plan_name = serializers.SerializerMethodField()
    status = serializers.CharField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    auto_renew = serializers.BooleanField()
    cancelled_at = serializers.DateTimeField()
    created_at = serializers.DateTimeField()

    def get_customer_name(self, obj):
        return obj.customer.full_name

    def get_customer_email(self, obj):
        return obj.customer.user.email

    def get_plan_name(self, obj):
        return obj.plan.plan_name


class BusinessInvoiceSerializer(serializers.Serializer):
    """
    Read-only invoice representation for business revenue records.
    """

    id = serializers.UUIDField()
    customer_name = serializers.SerializerMethodField()
    customer_email = serializers.SerializerMethodField()
    plan_snapshot_name = serializers.CharField()
    plan_snapshot_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    discount_snapshot = serializers.DecimalField(max_digits=5, decimal_places=2)
    amount_charged = serializers.DecimalField(max_digits=10, decimal_places=2)
    invoice_type = serializers.CharField()
    billing_period_start = serializers.DateField()
    billing_period_end = serializers.DateField()
    created_at = serializers.DateTimeField()

    def get_customer_name(self, obj):
        return obj.customer.full_name

    def get_customer_email(self, obj):
        return obj.customer.user.email
