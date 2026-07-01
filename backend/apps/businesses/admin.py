from django.contrib import admin
from .models import BusinessProfile, SubscriptionPlan


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'business_slug', 'business_type', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'business_type')
    search_fields = ('business_name', 'business_slug', 'user__email')
    readonly_fields = ('id', 'business_slug', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    fieldsets = (
        ('Identity', {
            'fields': ('id', 'user', 'business_name', 'business_slug', 'business_type')
        }),
        ('Details', {
            'fields': ('description', 'logo_url', 'website')
        }),
        ('Status', {
            'fields': ('is_verified',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ('plan_name', 'plan_code', 'business', 'price', 'duration_days', 'is_active')
    list_filter = ('is_active', 'business')
    search_fields = ('plan_name', 'plan_code', 'business__business_name')
    readonly_fields = ('id', 'effective_price', 'created_at', 'updated_at')
    ordering = ('business', 'plan_name')

    fieldsets = (
        ('Identity', {
            'fields': ('id', 'business', 'plan_name', 'plan_code')
        }),
        ('Pricing', {
            'fields': ('price', 'discount_percent', 'effective_price', 'duration_days')
        }),
        ('Content', {
            'fields': ('description', 'features_metadata')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )
