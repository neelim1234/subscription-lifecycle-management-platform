import pytest
from apps.subscriptions.models import Subscription, SubscriptionStatus, Invoice
from apps.subscriptions.tasks import auto_renewal_task, expiry_checker_task
from datetime import date, timedelta

@pytest.mark.django_db
def test_auto_renewal_task_success(customer_profile, active_plan, business_profile):
    # Setup active subscription expiring today with auto_renew=True
    sub = Subscription.objects.create(
        customer=customer_profile,
        plan=active_plan,
        business=business_profile,
        status=SubscriptionStatus.ACTIVE,
        start_date=date.today() - timedelta(days=29),
        end_date=date.today(),
        auto_renew=True
    )
    
    # Run task
    res = auto_renewal_task()
    assert res['renewed'] == 1
    assert res['errors'] == 0
    
    # Verify sub renewed
    sub.refresh_from_db()
    assert sub.status == SubscriptionStatus.ACTIVE
    assert sub.start_date == date.today() + timedelta(days=1)
    assert sub.end_date == date.today() + timedelta(days=30)
    
    # Verify invoice created
    assert Invoice.objects.filter(subscription=sub).count() == 1

@pytest.mark.django_db
def test_expiry_checker_task_lapsed(customer_profile, active_plan, business_profile):
    # Setup active subscription that ended yesterday with auto_renew=False
    sub = Subscription.objects.create(
        customer=customer_profile,
        plan=active_plan,
        business=business_profile,
        status=SubscriptionStatus.ACTIVE,
        start_date=date.today() - timedelta(days=30),
        end_date=date.today() - timedelta(days=1),
        auto_renew=False
    )
    
    # Run task
    res = expiry_checker_task()
    assert res['expired'] == 1
    
    # Verify expired
    sub.refresh_from_db()
    assert sub.status == SubscriptionStatus.EXPIRED
