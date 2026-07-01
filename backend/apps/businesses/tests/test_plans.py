import pytest
from django.urls import reverse
from django.core.cache import cache
from apps.businesses.models import SubscriptionPlan

@pytest.mark.django_db
def test_create_plan_success(api_client, business_profile, auth_headers_business):
    url = reverse('business:plan-list-create')
    headers = auth_headers_business(business_profile.user)
    data = {
        'plan_name': 'Gold Plan',
        'plan_code': 'GOLD_30',
        'price': 1500.00,
        'duration_days': 30,
        'discount_percent': 10.00,
        'description': 'A premium gold membership plan'
    }
    response = api_client.post(url, data, format='json', **headers)
    assert response.status_code == 201
    assert response.data['plan_name'] == 'Gold Plan'
    assert response.data['plan_code'] == 'GOLD_30'
    assert float(response.data['price']) == 1500.00
    assert float(response.data['effective_price']) == 1350.00

@pytest.mark.django_db
def test_create_plan_duplicate_code(api_client, business_profile, active_plan, auth_headers_business):
    url = reverse('business:plan-list-create')
    headers = auth_headers_business(business_profile.user)
    data = {
        'plan_name': 'Duplicate Code Plan',
        'plan_code': active_plan.plan_code,  # using already existing code
        'price': 1000.00,
        'duration_days': 30,
        'discount_percent': 0.00
    }
    response = api_client.post(url, data, format='json', **headers)
    assert response.status_code == 400

@pytest.mark.django_db
def test_update_plan_code_immutable(api_client, business_profile, active_plan, auth_headers_business):
    url = reverse('business:plan-detail-update', kwargs={'pk': active_plan.id})
    headers = auth_headers_business(business_profile.user)
    data = {
        'plan_name': 'Updated Plan Name',
        'plan_code': 'NEW_CODE'  # trying to change plan_code
    }
    response = api_client.patch(url, data, format='json', **headers)
    assert response.status_code == 200
    assert response.data['plan_name'] == 'Updated Plan Name'
    
    # plan_code must remain unchanged
    active_plan.refresh_from_db()
    assert active_plan.plan_code != 'NEW_CODE'

@pytest.mark.django_db
def test_deactivate_plan_warning_flow(api_client, business_profile, active_plan, auth_headers_business, customer_profile):
    from apps.subscriptions.models import Subscription, SubscriptionStatus
    from datetime import date, timedelta
    
    # Create active subscription on this plan
    Subscription.objects.create(
        customer=customer_profile,
        plan=active_plan,
        business=business_profile,
        status=SubscriptionStatus.ACTIVE,
        start_date=date.today(),
        end_date=date.today() + timedelta(days=29)
    )
    
    url = reverse('business:plan-deactivate', kwargs={'pk': active_plan.id})
    headers = auth_headers_business(business_profile.user)
    
    response = api_client.delete(url, **headers)
    assert response.status_code == 200
    assert 'warning' in response.data
    assert response.data['warning']['active_subscriptions_count'] == 1
    
    active_plan.refresh_from_db()
    assert not active_plan.is_active

@pytest.mark.django_db
def test_plan_list_invalidates_cache_on_create(api_client, business_profile, auth_headers_business):
    url = reverse('business:plan-list-create')
    headers = auth_headers_business(business_profile.user)
    
    # Populate list (which caches it)
    api_client.get(url, **headers)
    cache_key = f'business:{business_profile.id}:plans'
    assert cache.get(cache_key) is not None
    
    # Create plan
    data = {
        'plan_name': 'Cached Plan',
        'plan_code': 'CACHE_1',
        'price': 100.00,
        'duration_days': 7,
        'discount_percent': 0.00
    }
    api_client.post(url, data, format='json', **headers)
    
    # Cache should be deleted (invalidated)
    assert cache.get(cache_key) is None
