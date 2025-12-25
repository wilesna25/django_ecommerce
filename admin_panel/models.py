"""
Admin panel models (ActivityLog, AdminMessage, AnalyticsCache).
"""

from django.db import models
from django.conf import settings
from core.models import TimeStampedModel


class ActivityLog(TimeStampedModel):
    """Activity log for admin dashboard with comprehensive audit logging."""
    
    ACTIVITY_TYPES = [
        ('order_created', 'Order Created'),
        ('order_shipped', 'Order Shipped'),
        ('order_delivered', 'Order Delivered'),
        ('order_cancelled', 'Order Cancelled'),
        ('high_value_order', 'High Value Order'),
        ('message_sent', 'Message Sent'),
        # Product audit logs
        ('product_created', 'Product Created'),
        ('product_updated', 'Product Updated'),
        ('product_deleted', 'Product Deleted'),
        ('product_price_changed', 'Product Price Changed'),
        ('product_stock_changed', 'Product Stock Changed'),
        ('product_status_changed', 'Product Status Changed'),
        ('product_bulk_delete', 'Products Bulk Deleted'),
        # Category audit logs
        ('category_created', 'Category Created'),
        ('category_updated', 'Category Updated'),
        ('category_deleted', 'Category Deleted'),
        # User audit logs
        ('user_created', 'User Created'),
        ('user_updated', 'User Updated'),
        ('user_deleted', 'User Deleted'),
        ('user_role_changed', 'User Role Changed'),
    ]
    
    SEVERITY_CHOICES = [
        ('info', 'Info'),
        ('success', 'Success'),
        ('warning', 'Warning'),
        ('error', 'Error'),
    ]
    
    type = models.CharField(max_length=50, choices=ACTIVITY_TYPES, db_index=True)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='info')
    title = models.CharField(max_length=255)
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    read_by = models.JSONField(default=list, blank=True, help_text="List of staff user IDs who read this")
    # Audit trail fields
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activity_logs',
        help_text="User who performed the action"
    )
    object_type = models.CharField(max_length=100, blank=True, help_text="Model name (e.g., 'Product', 'Order')")
    object_id = models.IntegerField(null=True, blank=True, help_text="ID of the affected object")
    old_values = models.JSONField(default=dict, blank=True, help_text="Previous values before change")
    new_values = models.JSONField(default=dict, blank=True, help_text="New values after change")
    
    class Meta:
        db_table = 'activity_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['type']),
            models.Index(fields=['severity']),
            models.Index(fields=['created_at']),
            models.Index(fields=['user']),
            models.Index(fields=['object_type', 'object_id']),
        ]
    
    def __str__(self):
        return f"{self.type} - {self.title} ({self.created_at})"


class AdminMessage(TimeStampedModel):
    """Admin messages for customer communication."""
    
    MESSAGE_TYPES = [
        ('order_update', 'Order Update'),
        ('shipping_notification', 'Shipping Notification'),
        ('general', 'General'),
    ]
    
    STATUS_CHOICES = [
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('read', 'Read'),
    ]
    
    from_staff = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_messages'
    )
    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_messages'
    )
    message_type = models.CharField(max_length=30, choices=MESSAGE_TYPES)
    subject = models.CharField(max_length=255)
    content = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='sent')
    sent_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'admin_messages'
        ordering = ['-sent_at']


class AnalyticsCache(TimeStampedModel):
    """Analytics data cache."""
    
    CACHE_TYPES = [
        ('sales_summary', 'Sales Summary'),
        ('top_products', 'Top Products'),
        ('customer_stats', 'Customer Stats'),
    ]
    
    type = models.CharField(max_length=50, choices=CACHE_TYPES, unique=True, db_index=True)
    data = models.JSONField(default=dict)
    calculated_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)
    
    class Meta:
        db_table = 'analytics_cache'
        verbose_name_plural = 'Analytics Caches'


class LowStockAlert(TimeStampedModel):
    """Low stock alerts for products."""
    
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='low_stock_alerts'
    )
    threshold = models.IntegerField(help_text="Stock level threshold")
    current_stock = models.IntegerField(help_text="Current stock level when alert was triggered")
    notified = models.BooleanField(default=False, db_index=True)
    notified_at = models.DateTimeField(null=True, blank=True)
    resolved = models.BooleanField(default=False, db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'low_stock_alerts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['notified']),
            models.Index(fields=['resolved']),
            models.Index(fields=['product']),
        ]
    
    def __str__(self):
        return f"Low Stock Alert: {self.product.name} ({self.current_stock}/{self.threshold})"

