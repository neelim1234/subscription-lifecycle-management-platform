"""
User model — central authentication identity for all platform actors.

Both business admins and customers authenticate through this single model.
Role-specific data is stored in separate profile tables (BusinessProfile, CustomerProfile)
linked via OneToOneField.

Design decisions:
- UUID primary key (security: non-sequential IDs)
- Email as USERNAME_FIELD (no username field)
- role field discriminates between business admins and customers
- PermissionsMixin included for Django admin compatibility
- Soft-delete via is_active = False (no hard deletes)
"""

import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.utils import timezone

from .managers import UserManager


class UserRole(models.TextChoices):
    """
    Discriminator values for the User.role field.

    BUSINESS: The user is a registered business admin.
              → Has a linked BusinessProfile.
              → JWT payload includes business_id.

    CUSTOMER: The user is an end customer.
              → Has a linked CustomerProfile.
              → JWT payload has business_id = null.
    """
    BUSINESS = 'business', 'Business Admin'
    CUSTOMER = 'customer', 'Customer'


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model — the single authentication identity for the platform.

    This model extends AbstractBaseUser (provides password hashing, last_login)
    and PermissionsMixin (provides is_superuser, groups, user_permissions for
    Django admin compatibility).

    The `role` field discriminates between the two actor types.
    Profile-specific data lives in BusinessProfile or CustomerProfile.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text='Universally unique identifier for this user.'
    )
    email = models.EmailField(
        unique=True,
        db_index=True,
        help_text='Primary login identifier. Must be unique across all users.'
    )
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        help_text='Determines whether this user is a Business Admin or Customer.'
    )

    # ── Account Status ────────────────────────────────────────────────────────
    is_active = models.BooleanField(
        default=True,
        help_text=(
            'Designates whether this account is active. '
            'Set to False instead of deleting accounts.'
        )
    )
    is_verified = models.BooleanField(
        default=False,
        help_text='Future-ready: marks whether the user has verified their email.'
    )
    is_staff = models.BooleanField(
        default=False,
        help_text='Designates whether the user can access the Django admin site.'
    )

    # ── Timestamps ────────────────────────────────────────────────────────────
    date_joined = models.DateTimeField(
        default=timezone.now,
        help_text='Timestamp when the account was created.'
    )
    # last_login is inherited from AbstractBaseUser

    # ── Manager ───────────────────────────────────────────────────────────────
    objects = UserManager()

    # ── Auth Configuration ────────────────────────────────────────────────────
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['role']  # Required when creating via createsuperuser

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        db_table = 'users'
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.email} ({self.get_role_display()})'

    # ── Convenience properties ────────────────────────────────────────────────
    @property
    def is_business_admin(self):
        """True if this user is a registered business admin."""
        return self.role == UserRole.BUSINESS

    @property
    def is_customer(self):
        """True if this user is an end customer."""
        return self.role == UserRole.CUSTOMER

    @property
    def profile(self):
        """
        Returns the role-appropriate profile object.

        Returns:
            BusinessProfile if role == BUSINESS
            CustomerProfile if role == CUSTOMER
            None if profile has not been created yet
        """
        if self.role == UserRole.BUSINESS:
            return getattr(self, 'business_profile', None)
        elif self.role == UserRole.CUSTOMER:
            return getattr(self, 'customer_profile', None)
        return None
