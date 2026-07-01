from django.contrib import admin
from .models import CustomerProfile


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user_email', 'phone', 'created_at')
    search_fields = ('full_name', 'user__email', 'phone')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    fieldsets = (
        ('Identity', {
            'fields': ('id', 'user', 'full_name')
        }),
        ('Contact', {
            'fields': ('phone', 'avatar_url')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )

    @admin.display(description='Email')
    def user_email(self, obj):
        return obj.user.email
