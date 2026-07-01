"""
Subscription action views for the Subscription Lifecycle Management Platform.

All views require:
    - JWT authentication
    - role == 'customer'
    - Object ownership verified against request.user.customer_profile

Ownership pattern:
    get_object_or_404 filters by (pk, customer=customer_profile) simultaneously.
    This means a 404 is returned for both "not found" and "not yours" cases —
    preventing enumeration attacks (never reveals that a resource exists but
    belongs to someone else).

Cache invalidation:
    Any write operation clears the customer's subscription list cache.
    Purchase and renewal also clear the business dashboard cache.
"""

from django.conf import settings
from django.core.cache import cache
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from drf_spectacular.utils import extend_schema, OpenApiParameter
from apps.permissions import IsCustomer

from .models import Subscription, SubscriptionStatus
from .serializers import (
    SubscriptionSerializer,
    PurchaseSerializer,
    RenewSerializer,
    ScheduleChangeSerializer,
    AutoRenewSerializer,
)


# ─── Cache Helper ─────────────────────────────────────────────────────────────

def _invalidate_customer_cache(customer_id):
    """Clear the customer's subscription list cache."""
    cache.delete(f'customer:{customer_id}:subscriptions')


def _invalidate_dashboard_cache(business_id):
    """Clear the business dashboard cache (called after invoice creation)."""
    cache.delete(f'business:{business_id}:dashboard')


# ─── List & Detail ────────────────────────────────────────────────────────────

@extend_schema(
    parameters=[
        OpenApiParameter(name='status', description='Filter subscriptions by status (active, expired, cancelled)', required=False, type=str)
    ],
    responses={200: SubscriptionSerializer(many=True)},
    tags=['Subscriptions']
)
class SubscriptionListView(APIView):
    """
    GET /api/v1/subscriptions/

    Returns all subscriptions belonging to the authenticated customer.
    Results are cached for 5 minutes per customer.

    Query params:
        status → filter by 'active', 'expired', or 'cancelled'

    Cache key: customer:{id}:subscriptions
    Invalidated by: any subscription mutation (purchase, renew, cancel, etc.)
    """

    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request):
        customer_profile = request.user.customer_profile
        cache_key = f'customer:{customer_profile.id}:subscriptions'

        # Only cache unfiltered list
        status_filter = request.query_params.get('status')
        use_cache = status_filter is None

        if use_cache:
            cached = cache.get(cache_key)
            if cached is not None:
                return Response(cached)

        qs = (
            Subscription.objects
            .filter(customer=customer_profile)
            .select_related('plan', 'plan__business', 'business', 'scheduled_plan')
            .order_by('-created_at')
        )

        if status_filter:
            qs = qs.filter(status=status_filter)

        data = SubscriptionSerializer(qs, many=True).data

        if use_cache:
            cache.set(cache_key, data, settings.CACHE_TTL_SUBSCRIPTION_LIST)

        return Response(data)


@extend_schema(
    responses={200: SubscriptionSerializer},
    tags=['Subscriptions']
)
class SubscriptionDetailView(APIView):
    """
    GET /api/v1/subscriptions/{id}/

    Returns full detail of a single subscription owned by the authenticated customer.
    Returns 404 if not found OR if it belongs to another customer (enumeration-safe).
    """

    permission_classes = [IsAuthenticated, IsCustomer]

    def get(self, request, pk):
        customer_profile = request.user.customer_profile
        subscription = get_object_or_404(
            Subscription.objects.select_related(
                'plan', 'plan__business', 'business', 'scheduled_plan'
            ),
            pk=pk,
            customer=customer_profile,
        )
        return Response(SubscriptionSerializer(subscription).data)


# ─── Actions ──────────────────────────────────────────────────────────────────

@extend_schema(
    request=PurchaseSerializer,
    responses={201: SubscriptionSerializer},
    tags=['Subscriptions']
)
class PurchaseView(APIView):
    """
    POST /api/v1/subscriptions/purchase/

    Purchase a new subscription to a plan.

    Request body:
        { "plan_id": "<uuid>" }

    Business rules enforced:
        - Plan must exist and be active
        - No existing ACTIVE subscription for (customer, plan) → 400

    Creates: Subscription (ACTIVE) + Invoice (type='new')

    Date arithmetic (inclusive):
        start = today
        end   = today + duration_days - 1

    Response: 201 + full Subscription representation
    """

    permission_classes = [IsAuthenticated, IsCustomer]

    def post(self, request):
        serializer = PurchaseSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        subscription = serializer.save()

        # Invalidate caches
        _invalidate_customer_cache(subscription.customer_id)
        _invalidate_dashboard_cache(subscription.business_id)

        return Response(
            SubscriptionSerializer(
                Subscription.objects.select_related(
                    'plan', 'plan__business', 'business', 'scheduled_plan'
                ).get(pk=subscription.pk)
            ).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema(
    request=None,
    responses={200: SubscriptionSerializer},
    tags=['Subscriptions']
)
class RenewView(APIView):
    """
    POST /api/v1/subscriptions/{id}/renew/

    Manually renew an EXPIRED or CANCELLED subscription.

    Request body: empty

    Validations:
        - Subscription must be EXPIRED or CANCELLED
        - Plan must still be active

    Creates: updates Subscription (new dates, ACTIVE) + new Invoice (type='renewal')

    Date arithmetic (inclusive, preserves cycle length):
        new_start = today
        new_end   = today + duration_days - 1
    """

    permission_classes = [IsAuthenticated, IsCustomer]

    def post(self, request, pk):
        customer_profile = request.user.customer_profile
        subscription = get_object_or_404(
            Subscription.objects.select_related('plan', 'plan__business', 'business'),
            pk=pk,
            customer=customer_profile,
        )

        serializer = RenewSerializer(
            data={},
            context={'request': request, 'subscription': subscription},
        )
        serializer.is_valid(raise_exception=True)
        updated_subscription = serializer.save()

        # Invalidate caches
        _invalidate_customer_cache(customer_profile.id)
        _invalidate_dashboard_cache(subscription.business_id)

        return Response(
            SubscriptionSerializer(
                Subscription.objects.select_related(
                    'plan', 'plan__business', 'business', 'scheduled_plan'
                ).get(pk=updated_subscription.pk)
            ).data
        )


@extend_schema(
    request=None,
    responses={200: SubscriptionSerializer},
    tags=['Subscriptions']
)
class CancelView(APIView):
    """
    POST /api/v1/subscriptions/{id}/cancel/

    Initiate subscription cancellation.

    Request body: empty

    Behaviour:
        - Sets auto_renew = False
        - Sets cancelled_at = now()
        - Clears any pending scheduled plan change
        - Status remains ACTIVE until end_date (customer retains access)
        - Celery expiry_checker_task transitions to CANCELLED at end_date

    Errors:
        400 — Subscription is not ACTIVE
        400 — Already pending cancellation
    """

    permission_classes = [IsAuthenticated, IsCustomer]

    def post(self, request, pk):
        customer_profile = request.user.customer_profile
        subscription = get_object_or_404(
            Subscription.objects.select_related('plan', 'plan__business', 'business'),
            pk=pk,
            customer=customer_profile,
        )

        if subscription.status != SubscriptionStatus.ACTIVE:
            return Response(
                {'detail': 'Only active subscriptions can be cancelled.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if subscription.is_pending_cancellation:
            return Response(
                {'detail': 'This subscription is already pending cancellation.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        subscription.cancel()  # Model method: sets auto_renew=False, cancelled_at=now()

        _invalidate_customer_cache(customer_profile.id)

        return Response(
            SubscriptionSerializer(
                Subscription.objects.select_related(
                    'plan', 'plan__business', 'business', 'scheduled_plan'
                ).get(pk=subscription.pk)
            ).data
        )


class ScheduleChangeView(APIView):
    """
    POST   /api/v1/subscriptions/{id}/schedule-change/  → Set scheduled plan change
    DELETE /api/v1/subscriptions/{id}/schedule-change/  → Remove scheduled plan change

    POST request body:
        { "new_plan_id": "<uuid>", "change_type": "upgrade"|"downgrade" }

    Posting again when a change is already scheduled overwrites it (idempotent).
    Applied by Celery at next renewal cycle.

    DELETE: Clears scheduled_plan and scheduled_change_type. No request body needed.
    """

    permission_classes = [IsAuthenticated, IsCustomer]

    def _get_subscription(self, request, pk):
        customer_profile = request.user.customer_profile
        return get_object_or_404(
            Subscription.objects.select_related('plan', 'business'),
            pk=pk,
            customer=customer_profile,
        )

    @extend_schema(
        request=ScheduleChangeSerializer,
        responses={200: SubscriptionSerializer},
        tags=['Subscriptions']
    )
    def post(self, request, pk):
        subscription = self._get_subscription(request, pk)

        serializer = ScheduleChangeSerializer(
            data=request.data,
            context={'request': request, 'subscription': subscription},
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()

        _invalidate_customer_cache(request.user.customer_profile.id)

        return Response(
            SubscriptionSerializer(
                Subscription.objects.select_related(
                    'plan', 'plan__business', 'business', 'scheduled_plan'
                ).get(pk=updated.pk)
            ).data
        )

    @extend_schema(
        request=None,
        responses={200: dict},
        tags=['Subscriptions']
    )
    def delete(self, request, pk):
        subscription = self._get_subscription(request, pk)

        if not subscription.has_scheduled_change:
            return Response(
                {'detail': 'No scheduled plan change exists for this subscription.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        subscription.scheduled_plan = None
        subscription.scheduled_change_type = None
        subscription.save(update_fields=['scheduled_plan', 'scheduled_change_type', 'updated_at'])

        _invalidate_customer_cache(request.user.customer_profile.id)

        return Response({'detail': 'Scheduled plan change removed successfully.'})


@extend_schema(
    request=AutoRenewSerializer,
    responses={200: SubscriptionSerializer},
    tags=['Subscriptions']
)
class AutoRenewToggleView(APIView):
    """
    PATCH /api/v1/subscriptions/{id}/auto-renew/

    Toggle auto_renew on an ACTIVE subscription.

    Request body:
        { "auto_renew": true|false }

    Note: Setting auto_renew=False is NOT the same as cancelling.
        - auto_renew=False: subscription expires naturally → status = EXPIRED
        - cancel(): subscription expires with intent → status = CANCELLED
    """

    permission_classes = [IsAuthenticated, IsCustomer]

    def patch(self, request, pk):
        customer_profile = request.user.customer_profile
        subscription = get_object_or_404(
            Subscription,
            pk=pk,
            customer=customer_profile,
        )

        serializer = AutoRenewSerializer(
            data=request.data,
            context={'request': request, 'subscription': subscription},
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()

        _invalidate_customer_cache(customer_profile.id)

        return Response(
            SubscriptionSerializer(
                Subscription.objects.select_related(
                    'plan', 'plan__business', 'business', 'scheduled_plan'
                ).get(pk=updated.pk)
            ).data
        )


@extend_schema(
    responses={200: SubscriptionSerializer}, # Will resolve to InvoiceSerializer(many=True) after view check, but we specify it in decorator to be absolute
    tags=['Subscriptions']
)
class SubscriptionInvoiceListView(APIView):
    """
    GET /api/v1/subscriptions/{id}/invoices/

    Returns the full billing history for a specific subscription owned by
    the authenticated customer — all purchase and renewal invoices in
    chronological order.

    Ownership enforced: returns 404 if the subscription belongs to
    another customer (enumeration-safe).

    Response is ordered oldest → newest (billing_period_start ascending)
    so the customer sees their history in chronological billing order.
    """

    permission_classes = [IsAuthenticated, IsCustomer]


    def get(self, request, pk):
        from .serializers import InvoiceSerializer
        from .models import Invoice

        customer_profile = request.user.customer_profile

        # Ownership check — 404 for both "not found" and "not yours"
        subscription = get_object_or_404(
            Subscription,
            pk=pk,
            customer=customer_profile,
        )

        invoices = (
            Invoice.objects
            .filter(subscription=subscription)
            .order_by('billing_period_start')
        )

        return Response(InvoiceSerializer(invoices, many=True).data)
