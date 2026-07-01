import pytest
from django.urls import reverse
from apps.subscriptions.models import Subscription, SubscriptionStatus, Invoice
from datetime import date, timedelta

@pytest.mark.django_db
def test_cancel_active_subscription(api_client, customer_profile, active_plan, auth_headers_customer):
    # Purchase plan
    url_purchase = reverse('subscriptions:purchase')
    headers = auth_headers_customer(customer_profile.user)
    pur_res = api_client.post(url_purchase, {'plan_id': str(active_plan.id)}, format='json', **headers)
    sub_id = pur_res.data['id']
    
    url_cancel = reverse('subscriptions:cancel', kwargs={'pk': sub_id})
    response = api_client.post(url_cancel, format='json', **headers)
    assert response.status_code == 200
    assert response.data['auto_renew'] is False
    assert response.data['is_pending_cancellation'] is True
    assert response.data['status'] == SubscriptionStatus.ACTIVE # Remains active until end_date
    assert response.data['cancelled_at'] is not None

@pytest.mark.django_db
def test_schedule_plan_change(api_client, customer_profile, active_plan, auth_headers_customer, business_profile):
    from conftest import SubscriptionPlanFactory
    new_plan = SubscriptionPlanFactory(business=business_profile, plan_code='UPGRADE')
    
    headers = auth_headers_customer(customer_profile.user)
    pur_res = api_client.post(reverse('subscriptions:purchase'), {'plan_id': str(active_plan.id)}, format='json', **headers)
    sub_id = pur_res.data['id']
    
    url_change = reverse('subscriptions:schedule-change', kwargs={'pk': sub_id})
    data = {
        'new_plan_id': str(new_plan.id),
        'change_type': 'upgrade'
    }
    response = api_client.post(url_change, data, format='json', **headers)
    assert response.status_code == 200
    assert response.data['scheduled_plan']['id'] == str(new_plan.id)
    assert response.data['scheduled_change_type'] == 'upgrade'

@pytest.mark.django_db
def test_subscription_invoice_history(api_client, customer_profile, active_plan, auth_headers_customer):
    headers = auth_headers_customer(customer_profile.user)
    pur_res = api_client.post(reverse('subscriptions:purchase'), {'plan_id': str(active_plan.id)}, format='json', **headers)
    sub_id = pur_res.data['id']
    
    url = reverse('subscriptions:invoice-list', kwargs={'pk': sub_id})
    response = api_client.get(url, **headers)
    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]['plan_snapshot_name'] == active_plan.plan_name

@pytest.mark.django_db
def test_list_subscriptions(api_client, customer_profile, active_plan, auth_headers_customer):
    headers = auth_headers_customer(customer_profile.user)
    api_client.post(reverse('subscriptions:purchase'), {'plan_id': str(active_plan.id)}, format='json', **headers)
    
    url = reverse('subscriptions:list')
    response = api_client.get(url, **headers)
    assert response.status_code == 200
    assert len(response.data) == 1

@pytest.mark.django_db
def test_auto_renew_toggle(api_client, customer_profile, active_plan, auth_headers_customer):
    headers = auth_headers_customer(customer_profile.user)
    pur_res = api_client.post(reverse('subscriptions:purchase'), {'plan_id': str(active_plan.id)}, format='json', **headers)
    sub_id = pur_res.data['id']
    
    url = reverse('subscriptions:auto-renew', kwargs={'pk': sub_id})
    response = api_client.patch(url, {'auto_renew': False}, format='json', **headers)
    assert response.status_code == 200
    assert response.data['auto_renew'] is False

@pytest.mark.django_db
def test_delete_scheduled_change(api_client, customer_profile, active_plan, auth_headers_customer, business_profile):
    from conftest import SubscriptionPlanFactory
    new_plan = SubscriptionPlanFactory(business=business_profile, plan_code='UPGRADE2')
    headers = auth_headers_customer(customer_profile.user)
    
    pur_res = api_client.post(reverse('subscriptions:purchase'), {'plan_id': str(active_plan.id)}, format='json', **headers)
    sub_id = pur_res.data['id']
    
    # Schedule change
    url_change = reverse('subscriptions:schedule-change', kwargs={'pk': sub_id})
    api_client.post(url_change, {'new_plan_id': str(new_plan.id), 'change_type': 'upgrade'}, format='json', **headers)
    
    # Delete change
    response = api_client.delete(url_change, **headers)
    assert response.status_code == 200
    
    # Check deleted
    url_detail = reverse('subscriptions:detail', kwargs={'pk': sub_id})
    detail_res = api_client.get(url_detail, **headers)
    assert detail_res.data['scheduled_plan'] is None

@pytest.mark.django_db
def test_manual_renewal_flow(api_client, customer_profile, active_plan, auth_headers_customer, business_profile):
    headers = auth_headers_customer(customer_profile.user)
    # Create an expired subscription
    sub = Subscription.objects.create(
        customer=customer_profile,
        plan=active_plan,
        business=business_profile,
        status=SubscriptionStatus.EXPIRED,
        start_date=date.today() - timedelta(days=30),
        end_date=date.today() - timedelta(days=1),
        auto_renew=False
    )
    
    url = reverse('subscriptions:renew', kwargs={'pk': sub.id})
    response = api_client.post(url, format='json', **headers)
    assert response.status_code == 200
    assert response.data['status'] == SubscriptionStatus.ACTIVE
    
    # Assert new cycle starts today
    assert response.data['start_date'] == date.today().isoformat()


