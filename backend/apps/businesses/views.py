"""
Business-facing views for the Subscription Lifecycle Management Platform.

All views in this module require:
    - JWT authentication (Bearer token)
    - role == 'business' (enforced by IsBusinessAdmin permission class)

Queryset scoping:
    All queries are filtered by `business_id` extracted from the JWT payload
    via `request.auth['business_id']`. This is the multi-tenancy isolation mechanism.
    Reading from request.auth (the JWT AccessToken object) does NOT hit the database.

Cache strategy:
    - Plan list:  cached 15 min, key = business:{id}:plans
    - Dashboard:  cached 5 min,  key = business:{id}:dashboard
    Cache is invalidated on any write operation (plan create/update/deactivate,
    invoice creation via subscription purchase/renewal).
"""

from django.conf import settings
from django.core.cache import cache
from django.db.models import Count, Sum, Q
from django.shortcuts import get_object_or_404

from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from drf_spectacular.utils import extend_schema
from apps.permissions import IsBusinessAdmin
from apps.subscriptions.models import Subscription, Invoice, SubscriptionStatus

from .models import BusinessProfile, SubscriptionPlan
from .serializers import (
    BusinessProfileSerializer,
    BusinessProfileUpdateSerializer,
    SubscriptionPlanSerializer,
    SubscriptionPlanCreateSerializer,
    SubscriptionPlanUpdateSerializer,
    BusinessSubscriptionSerializer,
    BusinessInvoiceSerializer,
    BusinessCustomerBriefSerializer,
)


# ─── Helper ───────────────────────────────────────────────────────────────────

def _get_business_id(request):
    """Extract business_id from JWT payload. No DB query."""
    return request.auth.get('business_id')


# ─── Business Profile ─────────────────────────────────────────────────────────

class BusinessProfileView(APIView):
    """
    GET  /api/v1/business/profile/   → Retrieve own business profile
    PATCH /api/v1/business/profile/  → Update own business profile (partial)

    Immutable: business_slug, user, is_verified.
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    @extend_schema(
        responses={200: BusinessProfileSerializer},
        tags=['Business']
    )
    def get(self, request):
        profile = request.user.business_profile
        return Response(BusinessProfileSerializer(profile).data)

    @extend_schema(
        request=BusinessProfileUpdateSerializer,
        responses={200: BusinessProfileSerializer},
        tags=['Business']
    )
    def patch(self, request):
        profile = request.user.business_profile
        serializer = BusinessProfileUpdateSerializer(
            profile, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(BusinessProfileSerializer(profile).data)


# ─── Plans ────────────────────────────────────────────────────────────────────

class PlanListCreateView(APIView):
    """
    GET  /api/v1/business/plans/  → List all plans for this business (cached 15m)
    POST /api/v1/business/plans/  → Create a new plan

    GET supports optional ?is_active=true/false filter.
    Cache key: business:{id}:plans
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    @extend_schema(
        responses={200: SubscriptionPlanSerializer(many=True)},
        tags=['Business']
    )
    def get(self, request):
        business_id = _get_business_id(request)
        cache_key = f'business:{business_id}:plans'

        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        qs = SubscriptionPlan.objects.filter(business_id=business_id)

        is_active_param = request.query_params.get('is_active')
        if is_active_param is not None:
            qs = qs.filter(is_active=(is_active_param.lower() == 'true'))

        qs = qs.order_by('plan_name')
        data = SubscriptionPlanSerializer(qs, many=True).data
        cache.set(cache_key, data, settings.CACHE_TTL_PLAN_LIST)
        return Response(data)

    @extend_schema(
        request=SubscriptionPlanCreateSerializer,
        responses={201: SubscriptionPlanSerializer},
        tags=['Business']
    )
    def post(self, request):
        business_id = _get_business_id(request)
        serializer = SubscriptionPlanCreateSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        plan = serializer.save()

        # Invalidate plan list cache
        cache.delete(f'business:{business_id}:plans')

        return Response(
            SubscriptionPlanSerializer(plan).data,
            status=status.HTTP_201_CREATED,
        )


class PlanRetrieveUpdateView(APIView):
    """
    GET   /api/v1/business/plans/{id}/  → Retrieve a single plan
    PATCH /api/v1/business/plans/{id}/  → Update plan details (partial)

    Immutable via update: plan_code, business, is_active.
    is_active is managed exclusively via PlanDeactivateView (DELETE).
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    def _get_plan(self, request, pk):
        return get_object_or_404(
            SubscriptionPlan,
            pk=pk,
            business_id=_get_business_id(request),
        )

    @extend_schema(
        responses={200: SubscriptionPlanSerializer},
        tags=['Business']
    )
    def get(self, request, pk):
        plan = self._get_plan(request, pk)
        return Response(SubscriptionPlanSerializer(plan).data)

    @extend_schema(
        request=SubscriptionPlanUpdateSerializer,
        responses={200: SubscriptionPlanSerializer},
        tags=['Business']
    )
    def patch(self, request, pk):
        business_id = _get_business_id(request)
        plan = self._get_plan(request, pk)
        serializer = SubscriptionPlanUpdateSerializer(
            plan, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        cache.delete(f'business:{business_id}:plans')
        return Response(SubscriptionPlanSerializer(plan).data)


@extend_schema(
    request=None,
    responses={200: dict},
    tags=['Business']
)
class PlanDeactivateView(APIView):
    """
    DELETE /api/v1/business/plans/{id}/

    Soft-deactivates a plan (is_active = False).
    Does NOT delete the plan or its subscriptions.

    Business rule:
        - Deactivation is always allowed (no blocking even if active subscribers exist).
        - Active subscriptions remain valid until their end_date.
        - Auto-renewal is blocked by Celery for subscriptions on deactivated plans.
        - New subscriptions to this plan are blocked immediately.

    Response includes a warning payload if active subscriptions exist:
        {
            "detail": "Plan deactivated successfully.",
            "warning": {
                "active_subscriptions_count": 12,
                "note": "..."
            }
        }
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    def delete(self, request, pk):
        business_id = _get_business_id(request)
        plan = get_object_or_404(SubscriptionPlan, pk=pk, business_id=business_id)

        if not plan.is_active:
            return Response(
                {'detail': 'Plan is already inactive.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        active_count = Subscription.objects.filter(
            plan=plan,
            status=SubscriptionStatus.ACTIVE,
        ).count()

        plan.is_active = False
        plan.save(update_fields=['is_active', 'updated_at'])

        # Invalidate caches
        cache.delete(f'business:{business_id}:plans')
        cache.delete(f'business:{business_id}:dashboard')

        response_data = {'detail': 'Plan deactivated successfully.'}

        if active_count > 0:
            response_data['warning'] = {
                'active_subscriptions_count': active_count,
                'note': (
                    f'This plan currently has {active_count} active subscription(s). '
                    'They will remain active until their individual end dates. '
                    'Auto-renewal is blocked — they will expire naturally.'
                ),
            }

        return Response(response_data)


# ─── Customers (Business View) ────────────────────────────────────────────────

class BusinessCustomerListView(APIView):
    """
    GET /api/v1/business/customers/

    Lists all customers who have at least one subscription under this business.
    Annotates each customer with their active subscription count.

    Filters:
        ?status=active|expired|cancelled  → filter by subscription status
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    def get(self, request):
        business_id = _get_business_id(request)
        status_filter = request.query_params.get('status')

        sub_filter = Q(subscriptions__business_id=business_id)
        if status_filter:
            sub_filter &= Q(subscriptions__status=status_filter)

        from apps.customers.models import CustomerProfile

        customers = (
            CustomerProfile.objects
            .filter(subscriptions__business_id=business_id)
            .distinct()
            .annotate(
                active_subscription_count=Count(
                    'subscriptions',
                    filter=Q(
                        subscriptions__business_id=business_id,
                        subscriptions__status=SubscriptionStatus.ACTIVE,
                    ),
                )
            )
            .select_related('user')
            .order_by('full_name')
        )

        data = []
        for c in customers:
            data.append({
                'id': str(c.id),
                'full_name': c.full_name,
                'email': c.user.email,
                'phone': c.phone,
                'active_subscription_count': c.active_subscription_count,
                'created_at': c.created_at,
            })

        return Response(data)


class BusinessCustomerDetailView(APIView):
    """
    GET /api/v1/business/customers/{id}/

    Returns customer profile + all their subscriptions under this business only.
    Customers with subscriptions under other businesses are NOT visible here.
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    def get(self, request, pk):
        business_id = _get_business_id(request)

        from apps.customers.models import CustomerProfile
        from apps.customers.serializers import CustomerProfileSerializer

        customer = get_object_or_404(
            CustomerProfile.objects.select_related('user'),
            pk=pk,
            subscriptions__business_id=business_id,
        )

        subscriptions = (
            Subscription.objects
            .filter(customer=customer, business_id=business_id)
            .select_related('plan', 'customer__user')
            .order_by('-created_at')
        )

        return Response({
            'customer': {
                'id': str(customer.id),
                'full_name': customer.full_name,
                'email': customer.user.email,
                'phone': customer.phone,
                'created_at': customer.created_at,
            },
            'subscriptions': BusinessSubscriptionSerializer(subscriptions, many=True).data,
        })


# ─── Subscriptions (Business View) ───────────────────────────────────────────

class BusinessSubscriptionListView(APIView):
    """
    GET /api/v1/business/subscriptions/

    Lists all subscriptions under this business.
    Filters: ?status=active|expired|cancelled
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    def get(self, request):
        business_id = _get_business_id(request)

        qs = (
            Subscription.objects
            .filter(business_id=business_id)
            .select_related('plan', 'customer', 'customer__user')
            .order_by('-created_at')
        )

        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        return Response(BusinessSubscriptionSerializer(qs, many=True).data)


class BusinessSubscriptionDetailView(APIView):
    """
    GET /api/v1/business/subscriptions/{id}/

    Returns full detail of a single subscription under this business.
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    def get(self, request, pk):
        business_id = _get_business_id(request)
        subscription = get_object_or_404(
            Subscription.objects.select_related('plan', 'customer', 'customer__user'),
            pk=pk,
            business_id=business_id,
        )
        return Response(BusinessSubscriptionSerializer(subscription).data)


# ─── Dashboard ────────────────────────────────────────────────────────────────

class BusinessDashboardView(APIView):
    """
    GET /api/v1/business/dashboard/

    Returns aggregated business statistics (cached 5 min).
    All values computed via DB aggregation — no Python-level loops.

    Cache key: business:{id}:dashboard
    Invalidated by: any invoice creation (purchase/renewal) or plan deactivation.

    Response shape:
        {
            "total_revenue": "₹...",
            "subscriptions": { "total", "active", "expired", "cancelled" },
            "unique_customers": N,
            "top_active_plans": [ { "plan__plan_name", "count" } ]
        }
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    def get(self, request):
        business_id = _get_business_id(request)
        cache_key = f'business:{business_id}:dashboard'

        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        # Revenue total
        revenue = Invoice.objects.filter(business_id=business_id).aggregate(
            total=Sum('amount_charged')
        )

        # Subscription counts
        sub_stats = Subscription.objects.filter(business_id=business_id).aggregate(
            total=Count('id'),
            active=Count('id', filter=Q(status=SubscriptionStatus.ACTIVE)),
            expired=Count('id', filter=Q(status='expired')),
            cancelled=Count('id', filter=Q(status='cancelled')),
        )

        # Unique customers (across all time)
        unique_customers = (
            Subscription.objects
            .filter(business_id=business_id)
            .values('customer_id')
            .distinct()
            .count()
        )

        # Top 5 plans by active subscriber count
        top_plans = list(
            Subscription.objects
            .filter(business_id=business_id, status=SubscriptionStatus.ACTIVE)
            .values('plan__plan_name')
            .annotate(count=Count('id'))
            .order_by('-count')[:5]
        )

        data = {
            'total_revenue': str(revenue['total'] or 0),
            'subscriptions': sub_stats,
            'unique_customers': unique_customers,
            'top_active_plans': top_plans,
        }

        cache.set(cache_key, data, settings.CACHE_TTL_DASHBOARD)
        return Response(data)


# ─── Invoices (Business View) ─────────────────────────────────────────────────

class BusinessInvoiceListView(APIView):
    """
    GET /api/v1/business/invoices/

    Returns all invoices generated under this business.
    Filters: ?from_date=YYYY-MM-DD  ?to_date=YYYY-MM-DD

    Ordered by most recent first.
    """

    permission_classes = [IsAuthenticated, IsBusinessAdmin]

    def get(self, request):
        business_id = _get_business_id(request)

        qs = (
            Invoice.objects
            .filter(business_id=business_id)
            .select_related('customer', 'customer__user')
            .order_by('-created_at')
        )

        from_date = request.query_params.get('from_date')
        to_date = request.query_params.get('to_date')

        if from_date:
            qs = qs.filter(created_at__date__gte=from_date)
        if to_date:
            qs = qs.filter(created_at__date__lte=to_date)

        return Response(BusinessInvoiceSerializer(qs, many=True).data)
