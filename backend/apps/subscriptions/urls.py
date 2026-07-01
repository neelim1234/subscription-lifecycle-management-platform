"""
Subscription URL patterns.

POST   /api/v1/subscriptions/purchase/
GET    /api/v1/subscriptions/
GET    /api/v1/subscriptions/{id}/
POST   /api/v1/subscriptions/{id}/renew/
POST   /api/v1/subscriptions/{id}/cancel/
POST   /api/v1/subscriptions/{id}/schedule-change/
DELETE /api/v1/subscriptions/{id}/schedule-change/
PATCH  /api/v1/subscriptions/{id}/auto-renew/
"""

from django.urls import path
from .views import (
    SubscriptionListView,
    SubscriptionDetailView,
    PurchaseView,
    RenewView,
    CancelView,
    ScheduleChangeView,
    AutoRenewToggleView,
    SubscriptionInvoiceListView,
)

app_name = 'subscriptions'

urlpatterns = [
    # Collection
    path('', SubscriptionListView.as_view(), name='list'),
    path('purchase/', PurchaseView.as_view(), name='purchase'),

    # Item
    path('<uuid:pk>/', SubscriptionDetailView.as_view(), name='detail'),
    path('<uuid:pk>/renew/', RenewView.as_view(), name='renew'),
    path('<uuid:pk>/cancel/', CancelView.as_view(), name='cancel'),
    path('<uuid:pk>/schedule-change/', ScheduleChangeView.as_view(), name='schedule-change'),
    path('<uuid:pk>/auto-renew/', AutoRenewToggleView.as_view(), name='auto-renew'),
    path('<uuid:pk>/invoices/', SubscriptionInvoiceListView.as_view(), name='invoice-list'),
]
