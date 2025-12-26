"""
Django admin configuration for inventory models.
"""

from django.contrib import admin
from .models import StockMovement, InventorySettings, InventoryAlert


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    """Admin interface for StockMovement model."""
    
    list_display = [
        'product', 'size', 'movement_type', 'quantity', 
        'quantity_before', 'quantity_after', 'user', 'created_at'
    ]
    list_filter = ['movement_type', 'reason', 'created_at']
    search_fields = ['product__name', 'size', 'notes', 'user__email']
    readonly_fields = ['quantity_before', 'quantity_after', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Product Information', {
            'fields': ('product', 'size')
        }),
        ('Movement Details', {
            'fields': ('movement_type', 'quantity', 'reason', 'notes')
        }),
        ('Stock Levels', {
            'fields': ('quantity_before', 'quantity_after')
        }),
        ('Audit Information', {
            'fields': ('user', 'order', 'created_at', 'updated_at')
        }),
    )


@admin.register(InventorySettings)
class InventorySettingsAdmin(admin.ModelAdmin):
    """Admin interface for InventorySettings model."""
    
    def has_add_permission(self, request):
        """Only allow one settings instance."""
        return not InventorySettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of settings."""
        return False


@admin.register(InventoryAlert)
class InventoryAlertAdmin(admin.ModelAdmin):
    """Admin interface for InventoryAlert model."""
    
    list_display = [
        'product', 'size', 'alert_type', 'severity', 'status',
        'current_stock', 'threshold', 'created_at'
    ]
    list_filter = ['alert_type', 'severity', 'status', 'created_at']
    search_fields = ['product__name', 'size', 'message']
    readonly_fields = ['created_at', 'updated_at', 'resolved_at', 'resolved_by']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Alert Information', {
            'fields': ('product', 'size', 'alert_type', 'severity', 'status')
        }),
        ('Stock Information', {
            'fields': ('current_stock', 'threshold')
        }),
        ('Message', {
            'fields': ('message',)
        }),
        ('Resolution', {
            'fields': ('resolved_at', 'resolved_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    actions = ['resolve_alerts']
    
    def resolve_alerts(self, request, queryset):
        """Action to resolve selected alerts."""
        count = 0
        for alert in queryset.filter(status='active'):
            alert.resolve(user=request.user)
            count += 1
        self.message_user(request, f'{count} alerts resolved successfully.')
    resolve_alerts.short_description = 'Resolve selected alerts'

