import pytest
from django.urls import reverse
from apps.users.models import User, UserRole
from apps.businesses.models import BusinessProfile
from apps.customers.models import CustomerProfile

@pytest.mark.django_db
def test_business_signup_success(api_client):
    url = reverse('auth:signup')
    data = {
        'email': 'newowner@example.com',
        'password': 'password123',
        'role': 'business',
        'business_name': 'New Fitness Club',
        'business_type': 'gym'
    }
    response = api_client.post(url, data, format='json')
    assert response.status_code == 201
    assert 'access' in response.data
    assert response.data['user']['email'] == 'newowner@example.com'
    assert response.data['user']['role'] == 'business'
    
    # Check profile created
    user = User.objects.get(email='newowner@example.com')
    assert hasattr(user, 'business_profile')
    assert user.business_profile.business_name == 'New Fitness Club'

@pytest.mark.django_db
def test_customer_signup_success(api_client):
    url = reverse('auth:signup')
    data = {
        'email': 'newcustomer@example.com',
        'password': 'password123',
        'role': 'customer',
        'full_name': 'Jane Doe',
        'phone': '9876543210'
    }
    response = api_client.post(url, data, format='json')
    assert response.status_code == 201
    assert 'access' in response.data
    assert response.data['user']['email'] == 'newcustomer@example.com'
    assert response.data['user']['role'] == 'customer'
    
    # Check profile created
    user = User.objects.get(email='newcustomer@example.com')
    assert hasattr(user, 'customer_profile')
    assert user.customer_profile.full_name == 'Jane Doe'

@pytest.mark.django_db
def test_signup_duplicate_email(api_client):
    # Register once
    url = reverse('auth:signup')
    data = {
        'email': 'dup@example.com',
        'password': 'password123',
        'role': 'customer',
        'full_name': 'First User'
    }
    api_client.post(url, data, format='json')
    
    # Register again with same email
    response = api_client.post(url, data, format='json')
    assert response.status_code == 400
    assert 'email' in response.data

@pytest.mark.django_db
def test_signup_business_missing_name(api_client):
    url = reverse('auth:signup')
    data = {
        'email': 'badowner@example.com',
        'password': 'password123',
        'role': 'business'
        # missing business_name
    }
    response = api_client.post(url, data, format='json')
    assert response.status_code == 400
    assert 'business_name' in response.data or 'errors' in response.data or 'non_field_errors' in response.data

@pytest.mark.django_db
def test_signup_customer_missing_full_name(api_client):
    url = reverse('auth:signup')
    data = {
        'email': 'badcustomer@example.com',
        'password': 'password123',
        'role': 'customer'
        # missing full_name
    }
    response = api_client.post(url, data, format='json')
    assert response.status_code == 400
    assert 'full_name' in response.data or 'errors' in response.data or 'non_field_errors' in response.data

@pytest.mark.django_db
def test_login_success_business(api_client):
    # Signup first
    signup_url = reverse('auth:signup')
    data = {
        'email': 'owner1@example.com',
        'password': 'password123',
        'role': 'business',
        'business_name': 'Gym 1'
    }
    api_client.post(signup_url, data, format='json')
    
    # Login
    login_url = reverse('auth:login')
    login_data = {
        'email': 'owner1@example.com',
        'password': 'password123',
        'role': 'business'
    }
    response = api_client.post(login_url, login_data, format='json')
    assert response.status_code == 200
    assert 'access' in response.data
    assert 'refresh_token' in response.cookies

@pytest.mark.django_db
def test_login_success_customer(api_client):
    signup_url = reverse('auth:signup')
    data = {
        'email': 'cust1@example.com',
        'password': 'password123',
        'role': 'customer',
        'full_name': 'Customer 1'
    }
    api_client.post(signup_url, data, format='json')
    
    login_url = reverse('auth:login')
    login_data = {
        'email': 'cust1@example.com',
        'password': 'password123',
        'role': 'customer'
    }
    response = api_client.post(login_url, login_data, format='json')
    assert response.status_code == 200
    assert 'access' in response.data
    assert 'refresh_token' in response.cookies

@pytest.mark.django_db
def test_login_invalid_password(api_client):
    signup_url = reverse('auth:signup')
    data = {
        'email': 'cust2@example.com',
        'password': 'password123',
        'role': 'customer',
        'full_name': 'Customer 2'
    }
    api_client.post(signup_url, data, format='json')
    
    login_url = reverse('auth:login')
    login_data = {
        'email': 'cust2@example.com',
        'password': 'wrongpassword',
        'role': 'customer'
    }
    response = api_client.post(login_url, login_data, format='json')
    assert response.status_code == 400

@pytest.mark.django_db
def test_login_cross_role_blocked(api_client):
    signup_url = reverse('auth:signup')
    data = {
        'email': 'owner2@example.com',
        'password': 'password123',
        'role': 'business',
        'business_name': 'Gym 2'
    }
    api_client.post(signup_url, data, format='json')
    
    login_url = reverse('auth:login')
    login_data = {
        'email': 'owner2@example.com',
        'password': 'password123',
        'role': 'customer'  # Logging in as customer while they are a business
    }
    response = api_client.post(login_url, login_data, format='json')
    assert response.status_code == 400

@pytest.mark.django_db
def test_token_refresh_valid_cookie(api_client):
    signup_url = reverse('auth:signup')
    data = {
        'email': 'cust3@example.com',
        'password': 'password123',
        'role': 'customer',
        'full_name': 'Customer 3'
    }
    login_res = api_client.post(signup_url, data, format='json')
    refresh_cookie = login_res.cookies.get('refresh_token').value
    
    api_client.cookies.clear()
    api_client.cookies['refresh_token'] = refresh_cookie
    
    refresh_url = reverse('auth:token-refresh')
    response = api_client.post(refresh_url, format='json')
    assert response.status_code == 200
    assert 'access' in response.data

@pytest.mark.django_db
def test_token_refresh_no_cookie(api_client):
    refresh_url = reverse('auth:token-refresh')
    response = api_client.post(refresh_url, format='json')
    assert response.status_code == 400

@pytest.mark.django_db
def test_logout_clears_cookie(api_client):
    signup_url = reverse('auth:signup')
    data = {
        'email': 'cust4@example.com',
        'password': 'password123',
        'role': 'customer',
        'full_name': 'Customer 4'
    }
    login_res = api_client.post(signup_url, data, format='json')
    access_token = login_res.data['access']
    
    logout_url = reverse('auth:logout')
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
    response = api_client.post(logout_url, format='json')
    assert response.status_code == 200
    
    # check that cookie is cleared / set to expire
    refresh_cookie = response.cookies.get('refresh_token')
    assert refresh_cookie.value == ''
