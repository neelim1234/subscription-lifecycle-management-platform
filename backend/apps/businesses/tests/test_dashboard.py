import pytest
from django.urls import reverse
from apps.subscriptions.models import Subscription, Invoice, SubscriptionStatus, InvoiceType
from datetime import date, timedelta

@pytest.mark.django_db
def test_dashboard_aggregations(api_client, business_profile, active_plan, customer_profile, auth_headers_business):
    # Setup sub and invoice data
    sub = Subscription.objects.create(
        customer=customer_profile,
        plan=active_plan,
        business=business_profile,
        status=SubscriptionStatus.ACTIVE,
        start_date=date.today(),
        end_date=date.today() + timedelta(days=29)
    )
    
    Invoice.objects.create(
        subscription=sub,
        customer=customer_profile,
        business=business_profile,
        plan_snapshot_name=active_plan.plan_name,
        plan_snapshot_price=active_plan.price,
        discount_snapshot=active_plan.discount_percent,
        amount_charged=1000.00,
        billing_period_start=date.today(),
        billing_period_end=date.today() + timedelta(days=29),
        invoice_type=InvoiceType.NEW
    )
    
    url = reverse('business:dashboard')
    headers = auth_headers_business(business_profile.user)
    
    response = api_client.get(url, **headers)
    assert response.status_code == 200
    assert response.data['total_revenue'] == '1000.00'
    assert response.data['subscriptions']['active'] == 1
    assert response.data['unique_customers'] == 1
