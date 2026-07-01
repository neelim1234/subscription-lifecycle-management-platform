"""
Auth serializers for the Subscription Lifecycle Management Platform.

SignupSerializer    — handles both 'business' and 'customer' roles in one endpoint.
LoginSerializer     — validates credentials + role, returns authenticated user object.
CustomTokenObtainPairSerializer — injects `role` and `business_id` into JWT payload.

Design decisions:
- Single signup/login endpoint with `role` field (per team lead review).
- User + Profile creation inside transaction.atomic() to prevent partial state.
- LoginSerializer validates role match to prevent cross-role authentication.
- CustomTokenObtainPairSerializer is used directly in views (not via SIMPLE_JWT setting)
  because we use custom login views, not the built-in TokenObtainPairView.
"""

from django.db import transaction
from django.contrib.auth import authenticate

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.users.models import User, UserRole
from apps.businesses.models import BusinessProfile
from apps.customers.models import CustomerProfile


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Extends the default simplejwt serializer to embed custom claims into the JWT.

    Additional claims injected into the access token payload:
        role        (str)  : 'business' or 'customer'
        business_id (str|None) : UUID string for business admins, None for customers

    These claims are read by views (via `request.auth['business_id']`) to scope
    querysets to the correct tenant without an extra DB query.
    """

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        # Inject role and email claims
        token['role'] = user.role
        token['email'] = user.email

        # Inject business_id for tenant scoping in business-facing views
        if user.is_business_admin:
            try:
                token['business_id'] = str(user.business_profile.id)
            except BusinessProfile.DoesNotExist:
                token['business_id'] = None
        else:
            token['business_id'] = None

        return token



class SignupSerializer(serializers.Serializer):
    """
    Unified signup serializer for both business admins and customers.

    Conditional required fields:
        role == 'business' → business_name is required
        role == 'customer' → full_name is required

    Creates User + Profile atomically. Returns the created User instance.
    """

    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={'input_type': 'password'},
    )
    role = serializers.ChoiceField(choices=[UserRole.BUSINESS, UserRole.CUSTOMER])

    # Business-only fields
    business_name = serializers.CharField(max_length=255, required=False, allow_blank=False)
    business_type = serializers.CharField(max_length=100, required=False, allow_blank=True, default='')

    # Customer-only fields
    full_name = serializers.CharField(max_length=255, required=False, allow_blank=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default='')

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                'An account with this email address already exists.'
            )
        return value

    def validate(self, data):
        role = data.get('role')

        if role == UserRole.BUSINESS and not data.get('business_name'):
            raise serializers.ValidationError({
                'business_name': 'This field is required for business signup.'
            })

        if role == UserRole.CUSTOMER and not data.get('full_name'):
            raise serializers.ValidationError({
                'full_name': 'This field is required for customer signup.'
            })

        return data

    def create(self, validated_data):
        role = validated_data['role']

        with transaction.atomic():
            user = User.objects.create_user(
                email=validated_data['email'],
                password=validated_data['password'],
                role=role,
            )

            if role == UserRole.BUSINESS:
                slug = BusinessProfile.generate_unique_slug(validated_data['business_name'])
                BusinessProfile.objects.create(
                    user=user,
                    business_name=validated_data['business_name'],
                    business_slug=slug,
                    business_type=validated_data.get('business_type', ''),
                )

            elif role == UserRole.CUSTOMER:
                CustomerProfile.objects.create(
                    user=user,
                    full_name=validated_data['full_name'],
                    phone=validated_data.get('phone', ''),
                )

        return user


class LoginSerializer(serializers.Serializer):
    """
    Unified login serializer for both roles.

    Validates:
    1. Credentials (email + password)
    2. Account is active
    3. User's role matches the `role` field in the request body
       → Prevents a customer from logging in via a business form and vice versa.

    Sets `validated_data['user']` with the authenticated User object on success.
    """

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    role = serializers.ChoiceField(choices=[UserRole.BUSINESS, UserRole.CUSTOMER])

    def validate(self, data):
        # authenticate() uses USERNAME_FIELD ('email') internally
        user = authenticate(
            request=self.context.get('request'),
            email=data['email'],
            password=data['password'],
        )

        if not user:
            raise serializers.ValidationError({
                'detail': 'Invalid email or password.'
            })

        if not user.is_active:
            raise serializers.ValidationError({
                'detail': 'This account has been deactivated.'
            })

        if user.role != data['role']:
            raise serializers.ValidationError({
                'detail': (
                    f'This account is not registered as a {data["role"]}. '
                    f'Please use the correct role.'
                )
            })

        data['user'] = user
        return data


class AuthUserBriefSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    email = serializers.EmailField()
    role = serializers.CharField()


class AuthResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    user = AuthUserBriefSerializer()


class TokenRefreshResponseSerializer(serializers.Serializer):
    access = serializers.CharField()

