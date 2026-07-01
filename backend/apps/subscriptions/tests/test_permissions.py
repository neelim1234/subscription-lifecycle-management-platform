import pytest
from django.urls import reverse
from apps.subscriptions.models import Subscription, SubscriptionStatus
from datetime import date, timedelta

@pytest.mark.django_db
def test_customer_cannot_access_business_endpoints(api_client, customer_profile, auth_headers_customer):
    url = reverse('business:dashboard')
    headers = auth_headers_customer(customer_profile.user)
    
    response = api_client.get(url, **headers)
    assert response.status_code == 403

@pytest.mark.django_db
def test_business_cannot_access_customer_endpoints(api_client, business_profile, auth_headers_business):
    url = reverse('customer:profile')
    headers = auth_headers_business(business_profile.user)
    
    response = api_client.get(url, **headers)
    assert response.status_code == 403

@pytest.mark.django_db
def test_unauthenticated_cannot_access_protected(api_client):
    url = reverse('customer:profile')
    response = api_client.get(url)
    assert response.status_code == 401

@pytest.mark.django_db
def test_customer_cannot_access_other_customer_subs(api_client, customer_profile, active_plan, business_profile, auth_headers_customer):
    from conftest import CustomerProfileFactory
    other_customer = CustomerProfileFactory()
    
    # Create sub owned by other customer
    sub = Subscription.objects.create(
        customer=other_customer,
        plan=active_plan,
        business=business_profile,
        status=SubscriptionStatus.ACTIVE,
        start_date=date.today(),
        end_date=date.today() + timedelta(days=29)
    )
    
    url = reverse('subscriptions:detail', kwargs={'pk': sub.id})
    headers = auth_headers_customer(customer_profile.user)
    
    response = api_client.get(url, **headers)
    assert response.status_code == 404 # Enumeration safe 404


