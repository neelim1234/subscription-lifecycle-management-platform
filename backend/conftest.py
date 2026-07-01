import pytest
from django.conf import settings

# Override cache for testing to use locmem, avoiding Redis client connection issues
settings.CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
    }
}

from rest_framework.test import APIClient

from apps.users.models import User, UserRole
from apps.businesses.models import BusinessProfile, SubscriptionPlan
from apps.customers.models import CustomerProfile
from datetime import timedelta
import factory
from factory.django import DjangoModelFactory

class UserFactory(DjangoModelFactory):
    class Meta:
        model = User
    email = factory.Sequence(lambda n: f'user{n}@example.com')
    role = UserRole.CUSTOMER
    is_active = True

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        password = kwargs.pop('password', 'password123')
        user = super(UserFactory, cls)._create(model_class, *args, **kwargs)
        user.set_password(password)
        user.save()
        return user

class BusinessProfileFactory(DjangoModelFactory):
    class Meta:
        model = BusinessProfile
    user = factory.SubFactory(UserFactory, role=UserRole.BUSINESS)
    business_name = factory.Sequence(lambda n: f'Business {n}')
    business_slug = factory.Sequence(lambda n: f'business-{n}')

class CustomerProfileFactory(DjangoModelFactory):
    class Meta:
        model = CustomerProfile
    user = factory.SubFactory(UserFactory, role=UserRole.CUSTOMER)
    full_name = factory.Sequence(lambda n: f'Customer {n}')

class SubscriptionPlanFactory(DjangoModelFactory):
    class Meta:
        model = SubscriptionPlan
    business = factory.SubFactory(BusinessProfileFactory)
    plan_name = factory.Sequence(lambda n: f'Plan {n}')
    plan_code = factory.Sequence(lambda n: f'CODE_{n}')
    price = 1000.00
    duration_days = 30
    discount_percent = 0.00
    is_active = True

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def business_profile():
    return BusinessProfileFactory()

@pytest.fixture
def customer_profile():
    return CustomerProfileFactory()

@pytest.fixture
def active_plan(business_profile):
    return SubscriptionPlanFactory(business=business_profile)

@pytest.fixture
def auth_headers_business():
    def _auth(user):
        from rest_framework_simplejwt.tokens import RefreshToken
        from apps.users.serializers import CustomTokenObtainPairSerializer
        token = CustomTokenObtainPairSerializer.get_token(user)
        return {'HTTP_AUTHORIZATION': f'Bearer {token.access_token}'}
    return _auth

@pytest.fixture
def auth_headers_customer():
    def _auth(user):
        from rest_framework_simplejwt.tokens import RefreshToken
        from apps.users.serializers import CustomTokenObtainPairSerializer
        token = CustomTokenObtainPairSerializer.get_token(user)
        return {'HTTP_AUTHORIZATION': f'Bearer {token.access_token}'}
    return _auth
