from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin panel for the custom User model.

    Extends Django's built-in UserAdmin and overrides the field layout
    to account for our email-based auth and role field.
    """

    list_display = ('email', 'role', 'is_active', 'is_verified', 'is_staff', 'date_joined')
    list_filter = ('role', 'is_active', 'is_verified', 'is_staff')
    search_fields = ('email',)
    ordering = ('-date_joined',)
    readonly_fields = ('id', 'date_joined', 'last_login')

    fieldsets = (
        ('Credentials', {
            'fields': ('id', 'email', 'password')
        }),
        ('Role & Status', {
            'fields': ('role', 'is_active', 'is_verified', 'is_staff', 'is_superuser')
        }),
        ('Permissions', {
            'fields': ('groups', 'user_permissions'),
            'classes': ('collapse',),
        }),
        ('Timestamps', {
            'fields': ('date_joined', 'last_login'),
        }),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'role', 'password1', 'password2'),
        }),
    )

    # Required by BaseUserAdmin since we don't have a username field
    filter_horizontal = ('groups', 'user_permissions')
