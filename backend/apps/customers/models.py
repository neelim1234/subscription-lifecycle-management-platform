"""
Customer models — CustomerProfile.

CustomerProfile stores extended metadata for customer users.
Kept intentionally minimal: no payment info or address since there
is no payment gateway in scope.

Each CustomerProfile has a OneToOne link to a User (role='customer').
All subscription data is accessed via the reverse FK from Subscription.

Relationships:
    user (OneToOne → users.User)
    subscriptions (reverse FK → subscriptions.Subscription)
    invoices (reverse FK → subscriptions.Invoice, denormalized)
"""

import uuid
from django.db import models


class CustomerProfile(models.Model):
    """
    Extended profile for customer users.

    Stores personal metadata beyond the core auth fields on User.
    Intentionally minimal — extensible for future phases (address, timezone, etc.).

    Relationships:
        user (OneToOne → users.User)
        subscriptions (reverse FK → Subscription)
        invoices (reverse FK → Invoice, denormalized)
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    user = models.OneToOneField(
        'users.User',
        on_delete=models.CASCADE,
        related_name='customer_profile',
        help_text='The customer user account linked to this profile.'
    )
    full_name = models.CharField(
        max_length=255,
        help_text='Customer\'s display name.'
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        help_text='Optional contact phone number.'
    )
    avatar_url = models.URLField(
        max_length=500,
        blank=True,
        help_text='Optional URL to the customer\'s profile picture.'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Customer Profile'
        verbose_name_plural = 'Customer Profiles'
        db_table = 'customer_profiles'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.full_name} ({self.user.email})'
