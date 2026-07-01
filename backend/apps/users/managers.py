"""
Custom UserManager for the email-based User model.

Provides create_user() and create_superuser() implementations
compatible with Django's AbstractBaseUser and PermissionsMixin.
"""

from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    """
    Manager for the custom User model.

    Email is the unique identifier for authentication (no username field).
    """

    def create_user(self, email, password=None, **extra_fields):
        """
        Create and return a regular user with a hashed password.

        Args:
            email: User's email address (used as login identifier).
            password: Plain-text password (will be hashed).
            **extra_fields: Additional fields (role, is_active, etc.).

        Raises:
            ValueError: If email is not provided.
        """
        if not email:
            raise ValueError('An email address is required to create a user.')

        email = self.normalize_email(email)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Create and return a superuser with admin privileges.

        Superusers bypass all permission checks and have full Django admin access.

        Args:
            email: Superuser's email address.
            password: Plain-text password.
            **extra_fields: Additional fields.

        Raises:
            ValueError: If is_staff or is_superuser are explicitly set to False.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        # Superusers are assigned 'business' role arbitrarily; they use Django admin directly.
        extra_fields.setdefault('role', 'business')

        return self.create_user(email, password, **extra_fields)
