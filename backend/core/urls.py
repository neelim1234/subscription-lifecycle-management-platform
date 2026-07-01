"""
URL configuration for Subscription Lifecycle Management Platform.

All API routes are versioned under /api/v1/.
App-specific routes are registered in each app's urls.py and included here.
"""

from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView



def health_check(request):
    """Simple liveness probe — returns 200 OK with service status."""
    return JsonResponse({'status': 'ok', 'service': 'subscription-platform'})


urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # Liveness probe
    path('health/', health_check, name='health-check'),

    # ── API v1 ──────────────────────────────────────────────────────────────
    # Auth endpoints (business + customer signup/login/refresh/logout)
    path('api/v1/auth/', include('apps.users.urls', namespace='auth')),

    # Business-facing endpoints (plans, dashboard, subscriptions, customers)
    path('api/v1/business/', include('apps.businesses.urls', namespace='business')),

    # Public discovery endpoints (browse businesses + their plans)
    path('api/v1/', include('apps.businesses.public_urls', namespace='discovery')),

    # Customer profile endpoints
    path('api/v1/customer/', include('apps.customers.urls', namespace='customer')),

    # Subscription action endpoints (purchase, renew, cancel, etc.)
    path('api/v1/subscriptions/', include('apps.subscriptions.urls', namespace='subscriptions')),

    # ── API Documentation (drf-spectacular) ──────────────────────────────────
    path('api/v1/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/v1/schema/swagger/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/v1/schema/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

