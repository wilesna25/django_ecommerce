"""
Admin configuration for payments app.
"""

from django.contrib import admin
from .models import Payment, WebhookLog


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['payment_id', 'order', 'status', 'amount', 'currency', 'created_at']
    list_filter = ['status', 'currency', 'created_at']
    search_fields = ['payment_id', 'order__order_number']
    readonly_fields = ['payment_id', 'created_at', 'updated_at', 'raw_data']
    date_hierarchy = 'created_at'


@admin.register(WebhookLog)
class WebhookLogAdmin(admin.ModelAdmin):
    list_display = ['event_type', 'processed', 'created_at']
    list_filter = ['event_type', 'processed', 'created_at']
    readonly_fields = ['event_type', 'payload', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'
    
    def has_add_permission(self, request):
        return False  # Webhook logs are created automatically

