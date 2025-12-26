"""
Inventory models for stock management and tracking.
"""

from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.conf import settings
from core.models import TimeStampedModel


class StockMovement(TimeStampedModel):
    """
    Model to track all stock movements (additions, removals, adjustments).
    
    This provides a complete audit trail of all inventory changes.
    """
    
    MOVEMENT_TYPES = [
        ('adjustment', 'Manual Adjustment'),
        ('restock', 'Restock'),
        ('sale', 'Sale'),
        ('return', 'Return'),
        ('damaged', 'Damaged/Lost'),
        ('transfer', 'Transfer'),
        ('correction', 'Stock Correction'),
    ]
    
    REASON_CHOICES = [
        ('inventory_check', 'Inventory Check'),
        ('received_shipment', 'Received Shipment'),
        ('customer_return', 'Customer Return'),
        ('damaged_item', 'Damaged Item'),
        ('lost_item', 'Lost Item'),
        ('system_correction', 'System Correction'),
        ('vendor_return', 'Vendor Return'),
        ('other', 'Other'),
    ]
    
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='stock_movements',
        db_index=True
    )
    size = models.CharField(max_length=20, db_index=True)
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES, db_index=True)
    quantity = models.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Positive for additions, negative for removals"
    )
    quantity_before = models.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Stock quantity before this movement"
    )
    quantity_after = models.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Stock quantity after this movement"
    )
    reason = models.CharField(max_length=30, choices=REASON_CHOICES, blank=True)
    notes = models.TextField(blank=True, help_text="Additional notes about this movement")
    
    # Audit fields
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_movements',
        help_text="User who performed this movement"
    )
    
    # Reference fields (optional)
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stock_movements',
        help_text="Related order (for sales/returns)"
    )
    
    class Meta:
        db_table = 'stock_movements'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['product', 'size']),
            models.Index(fields=['movement_type']),
            models.Index(fields=['created_at']),
            models.Index(fields=['user']),
        ]
        verbose_name = 'Stock Movement'
        verbose_name_plural = 'Stock Movements'
    
    def __str__(self):
        return f"{self.movement_type.title()}: {self.product.name} ({self.size}) - {self.quantity:+d}"
    
    def save(self, *args, **kwargs):
        """Calculate quantity_after before saving."""
        self.quantity_after = self.quantity_before + self.quantity
        super().save(*args, **kwargs)


class InventorySettings(TimeStampedModel):
    """
    Global inventory settings and thresholds.
    
    Singleton pattern - only one instance should exist.
    """
    
    low_stock_threshold = models.IntegerField(
        default=10,
        validators=[MinValueValidator(0)],
        help_text="Stock level below which alerts are triggered"
    )
    critical_stock_threshold = models.IntegerField(
        default=5,
        validators=[MinValueValidator(0)],
        help_text="Stock level below which critical alerts are triggered"
    )
    enable_low_stock_alerts = models.BooleanField(
        default=True,
        help_text="Enable automatic low stock alerts"
    )
    auto_reorder_enabled = models.BooleanField(
        default=False,
        help_text="Enable automatic reorder suggestions"
    )
    default_reorder_quantity = models.IntegerField(
        default=50,
        validators=[MinValueValidator(1)],
        help_text="Default quantity for automatic reorder suggestions"
    )
    
    class Meta:
        db_table = 'inventory_settings'
        verbose_name = 'Inventory Settings'
        verbose_name_plural = 'Inventory Settings'
    
    def __str__(self):
        return "Inventory Settings"
    
    def save(self, *args, **kwargs):
        """Ensure only one instance exists."""
        self.pk = 1
        super().save(*args, **kwargs)
    
    @classmethod
    def get_settings(cls):
        """Get or create the singleton settings instance."""
        settings_obj, created = cls.objects.get_or_create(pk=1)
        return settings_obj


class InventoryAlert(TimeStampedModel):
    """
    Alerts for low stock, out of stock, or other inventory issues.
    """
    
    ALERT_TYPES = [
        ('low_stock', 'Low Stock'),
        ('out_of_stock', 'Out of Stock'),
        ('critical_stock', 'Critical Stock'),
        ('negative_stock', 'Negative Stock Error'),
        ('discrepancy', 'Stock Discrepancy'),
    ]
    
    SEVERITY_CHOICES = [
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('critical', 'Critical'),
        ('error', 'Error'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('acknowledged', 'Acknowledged'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    ]
    
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='inventory_alerts',
        db_index=True
    )
    size = models.CharField(max_length=20, blank=True, db_index=True)
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES, db_index=True)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='warning')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', db_index=True)
    current_stock = models.IntegerField(help_text="Current stock level when alert was created")
    threshold = models.IntegerField(null=True, blank=True, help_text="Threshold that triggered the alert")
    message = models.TextField(help_text="Alert message")
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_inventory_alerts'
    )
    
    class Meta:
        db_table = 'inventory_alerts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['alert_type']),
            models.Index(fields=['severity']),
            models.Index(fields=['product', 'size']),
        ]
        verbose_name = 'Inventory Alert'
        verbose_name_plural = 'Inventory Alerts'
    
    def __str__(self):
        return f"{self.alert_type}: {self.product.name} ({self.size or 'all sizes'})"
    
    def resolve(self, user=None):
        """Mark alert as resolved."""
        self.status = 'resolved'
        self.resolved_at = timezone.now()
        if user:
            self.resolved_by = user
        self.save(update_fields=['status', 'resolved_at', 'resolved_by'])

