"""
Public discovery URL patterns — no authentication required.

GET /api/v1/businesses/                   → Paginated business list
GET /api/v1/businesses/{slug}/            → Business public profile
GET /api/v1/businesses/{slug}/plans/      → Active plan list for a business
GET /api/v1/businesses/{slug}/plans/{id}/ → Single plan detail
"""

from django.urls import path
from .public_views import (
    PublicBusinessListView,
    PublicBusinessDetailView,
    PublicPlanListView,
    PublicPlanDetailView,
)

app_name = 'discovery'

urlpatterns = [
    path('businesses/', PublicBusinessListView.as_view(), name='business-list'),
    path('businesses/<slug:slug>/', PublicBusinessDetailView.as_view(), name='business-detail'),
    path('businesses/<slug:slug>/plans/', PublicPlanListView.as_view(), name='plan-list'),
    path('businesses/<slug:slug>/plans/<uuid:pk>/', PublicPlanDetailView.as_view(), name='plan-detail'),
]
