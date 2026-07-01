"""
Customer URL patterns.

GET/PATCH /api/v1/customer/profile/
"""

from django.urls import path
from .views import CustomerProfileView

app_name = 'customer'

urlpatterns = [
    path('profile/', CustomerProfileView.as_view(), name='profile'),
]
