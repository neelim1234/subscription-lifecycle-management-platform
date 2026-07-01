"""
Public discovery views — unauthenticated browsing of businesses and plans.

GET /api/v1/businesses/                       → Paginated business list
GET /api/v1/businesses/{slug}/                → Single business public profile
GET /api/v1/businesses/{slug}/plans/          → Active plans for a business (cached)
GET /api/v1/businesses/{slug}/plans/{id}/     → Single plan detail
"""

from django.conf import settings
from django.core.cache import cache
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.pagination import PageNumberPagination

from .models import BusinessProfile, SubscriptionPlan
from .serializers import BusinessProfileSerializer, SubscriptionPlanSerializer


# ─── Pagination ───────────────────────────────────────────────────────────────

class BusinessPagination(PageNumberPagination):
    """
    Pagination for the public business list endpoint.

    Query params:
        page  (int)  : Page number (default 1)
        limit (int)  : Results per page (default 20, max 100)

    Example:
        GET /api/v1/businesses/?page=2&limit=10&business_type=gym
    """

    page_size = 20
    page_size_query_param = 'limit'
    page_query_param = 'page'
    max_page_size = 100


# ─── Views ────────────────────────────────────────────────────────────────────

class PublicBusinessListView(APIView):
    """
    GET /api/v1/businesses/

    Paginated list of all registered businesses.
    No authentication required.

    Query params:
        page          (int)    : Page number
        limit         (int)    : Results per page (max 100)
        business_type (str)    : Case-insensitive partial match on business_type

    Example:
        GET /api/v1/businesses/?page=1&limit=20&business_type=gym
    """

    permission_classes = [AllowAny]

    def get(self, request):
        qs = BusinessProfile.objects.all().order_by('business_name')

        business_type = request.query_params.get('business_type')
        if business_type:
            qs = qs.filter(business_type__icontains=business_type)

        paginator = BusinessPagination()
        page = paginator.paginate_queryset(qs, request)
        serializer = BusinessProfileSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class PublicBusinessDetailView(APIView):
    """
    GET /api/v1/businesses/{slug}/

    Public profile of a single business identified by its unique slug.
    No authentication required.
    """

    permission_classes = [AllowAny]

    def get(self, request, slug):
        business = get_object_or_404(BusinessProfile, business_slug=slug)
        return Response(BusinessProfileSerializer(business).data)


class PublicPlanListView(APIView):
    """
    GET /api/v1/businesses/{slug}/plans/

    All ACTIVE plans for a business. Cached for 10 minutes.
    No authentication required. Used by customers browsing plan options.

    Cache key: public:business:{slug}:plans
    Invalidated by: plan create/update/deactivate (done in business admin views)
    """

    permission_classes = [AllowAny]

    def get(self, request, slug):
        business = get_object_or_404(BusinessProfile, business_slug=slug)
        cache_key = f'public:business:{slug}:plans'

        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        plans = SubscriptionPlan.objects.filter(
            business=business,
            is_active=True,
        ).order_by('price')

        data = SubscriptionPlanSerializer(plans, many=True).data
        cache.set(cache_key, data, settings.CACHE_TTL_DISCOVERY_PLANS)
        return Response(data)


class PublicPlanDetailView(APIView):
    """
    GET /api/v1/businesses/{slug}/plans/{id}/

    Public detail of a single plan. Returns even inactive plans (informational).
    No authentication required.
    """

    permission_classes = [AllowAny]

    def get(self, request, slug, pk):
        business = get_object_or_404(BusinessProfile, business_slug=slug)
        plan = get_object_or_404(SubscriptionPlan, pk=pk, business=business)
        return Response(SubscriptionPlanSerializer(plan).data)
