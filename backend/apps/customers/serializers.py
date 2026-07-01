"""
Customer profile serializers.

CustomerProfileSerializer       → Full read (includes email from related User)
CustomerProfileUpdateSerializer → PATCH (name, phone, avatar_url only)
"""

from rest_framework import serializers
from .models import CustomerProfile


class CustomerProfileSerializer(serializers.ModelSerializer):
    """
    Full read serializer for CustomerProfile.
    Adds `email` from the related User model.
    """

    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = CustomerProfile
        fields = ['id', 'full_name', 'email', 'phone', 'avatar_url', 'created_at', 'updated_at']
        read_only_fields = ['id', 'email', 'created_at', 'updated_at']


class CustomerProfileUpdateSerializer(serializers.ModelSerializer):
    """
    PATCH serializer for customers updating their own profile.

    Excluded:
        - user  → FK, immutable
        - id    → UUID, immutable
    """

    class Meta:
        model = CustomerProfile
        fields = ['full_name', 'phone', 'avatar_url']
