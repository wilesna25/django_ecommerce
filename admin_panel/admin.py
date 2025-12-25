"""
Admin configuration for admin_panel models.
"""

from django.contrib import admin
from .models import ActivityLog, AdminMessage, AnalyticsCache, LowStockAlert


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    """Admin interface for ActivityLog."""
    
    list_display = ('type', 'title', 'user', 'severity', 'created_at', 'object_type', 'object_id')
    list_filter = ('type', 'severity', 'created_at', 'object_type')
    search_fields = ('title', 'description', 'user__email')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Activity Information', {
            'fields': ('type', 'severity', 'title', 'description', 'user')
        }),
        ('Object Reference', {
            'fields': ('object_type', 'object_id')
        }),
        ('Change Tracking', {
            'fields': ('old_values', 'new_values', 'metadata'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(AdminMessage)
class AdminMessageAdmin(admin.ModelAdmin):
    """Admin interface for AdminMessage."""
    
    list_display = ('subject', 'from_staff', 'to_user', 'message_type', 'status', 'sent_at')
    list_filter = ('message_type', 'status', 'sent_at')
    search_fields = ('subject', 'content', 'from_staff__email', 'to_user__email')
    readonly_fields = ('sent_at', 'delivered_at', 'read_at', 'created_at', 'updated_at')
    date_hierarchy = 'sent_at'


@admin.register(AnalyticsCache)
class AnalyticsCacheAdmin(admin.ModelAdmin):
    """Admin interface for AnalyticsCache."""
    
    list_display = ('type', 'calculated_at', 'expires_at')
    list_filter = ('type', 'calculated_at', 'expires_at')
    readonly_fields = ('calculated_at', 'created_at', 'updated_at')


@admin.register(LowStockAlert)
class LowStockAlertAdmin(admin.ModelAdmin):
    """Admin interface for LowStockAlert."""
    
    list_display = ('product', 'current_stock', 'threshold', 'notified', 'resolved', 'created_at')
    list_filter = ('notified', 'resolved', 'created_at')
    search_fields = ('product__name', 'product__slug')
    readonly_fields = ('created_at', 'updated_at', 'notified_at', 'resolved_at')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Alert Information', {
            'fields': ('product', 'threshold', 'current_stock')
        }),
        ('Status', {
            'fields': ('notified', 'notified_at', 'resolved', 'resolved_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

