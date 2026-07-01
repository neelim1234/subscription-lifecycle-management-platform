from django.contrib import admin
from .models import Subscription, Invoice, SubscriptionStatus


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        'id_short', 'customer_name', 'plan_name', 'business_name',
        'status', 'start_date', 'end_date', 'auto_renew', 'has_scheduled_change'
    )
    list_filter = ('status', 'auto_renew', 'business')
    search_fields = ('customer__full_name', 'customer__user__email', 'plan__plan_name')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Core', {
            'fields': ('id', 'customer', 'plan', 'business')
        }),
        ('Lifecycle', {
            'fields': ('status', 'start_date', 'end_date', 'auto_renew', 'cancelled_at')
        }),
        ('Scheduled Change', {
            'fields': ('scheduled_plan', 'scheduled_change_type'),
            'classes': ('collapse',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
        }),
    )

    @admin.display(description='ID')
    def id_short(self, obj):
        return str(obj.id)[:8] + '...'

    @admin.display(description='Customer')
    def customer_name(self, obj):
        return obj.customer.full_name

    @admin.display(description='Plan')
    def plan_name(self, obj):
        return obj.plan.plan_name

    @admin.display(description='Business')
    def business_name(self, obj):
        return obj.business.business_name

    @admin.display(description='Scheduled?', boolean=True)
    def has_scheduled_change(self, obj):
        return obj.has_scheduled_change


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        'id_short', 'customer_name', 'plan_snapshot_name', 'business_name',
        'amount_charged', 'invoice_type', 'created_at'
    )
    list_filter = ('invoice_type', 'business')
    search_fields = ('customer__full_name', 'plan_snapshot_name', 'business__business_name')
    readonly_fields = (
        'id', 'subscription', 'customer', 'business',
        'plan_snapshot_name', 'plan_snapshot_price', 'discount_snapshot',
        'amount_charged', 'billing_period_start', 'billing_period_end',
        'invoice_type', 'created_at'
    )
    ordering = ('-created_at',)

    # Invoices are immutable — no editing allowed
    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    fieldsets = (
        ('Record', {
            'fields': ('id', 'subscription', 'customer', 'business', 'invoice_type')
        }),
        ('Plan Snapshot', {
            'fields': ('plan_snapshot_name', 'plan_snapshot_price', 'discount_snapshot', 'amount_charged')
        }),
        ('Billing Period', {
            'fields': ('billing_period_start', 'billing_period_end')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
        }),
    )

    @admin.display(description='ID')
    def id_short(self, obj):
        return str(obj.id)[:8] + '...'

    @admin.display(description='Customer')
    def customer_name(self, obj):
        return obj.customer.full_name

    @admin.display(description='Business')
    def business_name(self, obj):
        return obj.business.business_name
