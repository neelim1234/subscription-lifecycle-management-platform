import pytest
from django.urls import reverse
from apps.subscriptions.models import Subscription, Invoice, SubscriptionStatus

@pytest.mark.django_db
def test_purchase_subscription_success(api_client, customer_profile, active_plan, auth_headers_customer):
    url = reverse('subscriptions:purchase')
    headers = auth_headers_customer(customer_profile.user)
    data = {
        'plan_id': str(active_plan.id)
    }
    response = api_client.post(url, data, format='json', **headers)
    assert response.status_code == 201
    assert response.data['status'] == SubscriptionStatus.ACTIVE
    assert response.data['auto_renew'] is True
    
    # Check date arithmetic
    from datetime import date, timedelta
    expected_end = date.today() + timedelta(days=active_plan.duration_days - 1)
    assert response.data['start_date'] == date.today().isoformat()
    assert response.data['end_date'] == expected_end.isoformat()
    
    # Verify DB state
    sub = Subscription.objects.get(id=response.data['id'])
    assert Invoice.objects.filter(subscription=sub).exists()
    assert Invoice.objects.get(subscription=sub).amount_charged == active_plan.price

@pytest.mark.django_db
def test_purchase_duplicate_active_blocked(api_client, customer_profile, active_plan, auth_headers_customer):
    url = reverse('subscriptions:purchase')
    headers = auth_headers_customer(customer_profile.user)
    data = {
        'plan_id': str(active_plan.id)
    }
    
    # Purchase once
    api_client.post(url, data, format='json', **headers)
    
    # Purchase again
    response = api_client.post(url, data, format='json', **headers)
    assert response.status_code == 400
    assert 'detail' in response.data or 'errors' in response.data

@pytest.mark.django_db
def test_purchase_inactive_plan_blocked(api_client, customer_profile, active_plan, auth_headers_customer):
    active_plan.is_active = False
    active_plan.save()
    
    url = reverse('subscriptions:purchase')
    headers = auth_headers_customer(customer_profile.user)
    data = {
        'plan_id': str(active_plan.id)
    }
    response = api_client.post(url, data, format='json', **headers)
    assert response.status_code == 400
