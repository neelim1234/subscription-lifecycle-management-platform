"""
Auth URL configuration.

POST /api/v1/auth/signup/         → SignupView
POST /api/v1/auth/login/          → LoginView
POST /api/v1/auth/token/refresh/  → TokenRefreshCookieView
POST /api/v1/auth/logout/         → LogoutView
"""

from django.urls import path
from .views import SignupView, LoginView, TokenRefreshCookieView, LogoutView

app_name = 'auth'

urlpatterns = [
    path('signup/', SignupView.as_view(), name='signup'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshCookieView.as_view(), name='token-refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
]
