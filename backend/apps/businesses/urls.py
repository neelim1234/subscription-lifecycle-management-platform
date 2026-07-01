"""
Business admin URL patterns.

All routes require JWT auth + role == 'business'.
"""

from django.urls import path
from .views import (
    BusinessProfileView,
    PlanListCreateView,
    PlanRetrieveUpdateView,
    PlanDeactivateView,
    BusinessCustomerListView,
    BusinessCustomerDetailView,
    BusinessSubscriptionListView,
    BusinessSubscriptionDetailView,
    BusinessDashboardView,
    BusinessInvoiceListView,
)

app_name = 'business'

urlpatterns = [
    # Profile
    path('profile/', BusinessProfileView.as_view(), name='profile'),

    # Plans
    path('plans/', PlanListCreateView.as_view(), name='plan-list-create'),
    path('plans/<uuid:pk>/', PlanRetrieveUpdateView.as_view(), name='plan-detail-update'),
    path('plans/<uuid:pk>/deactivate/', PlanDeactivateView.as_view(), name='plan-deactivate'),

    # Customers
    path('customers/', BusinessCustomerListView.as_view(), name='customer-list'),
    path('customers/<uuid:pk>/', BusinessCustomerDetailView.as_view(), name='customer-detail'),

    # Subscriptions
    path('subscriptions/', BusinessSubscriptionListView.as_view(), name='subscription-list'),
    path('subscriptions/<uuid:pk>/', BusinessSubscriptionDetailView.as_view(), name='subscription-detail'),

    # Dashboard
    path('dashboard/', BusinessDashboardView.as_view(), name='dashboard'),

    # Invoices
    path('invoices/', BusinessInvoiceListView.as_view(), name='invoice-list'),
]
