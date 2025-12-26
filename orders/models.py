"""
Order models.
"""

from django.db import models
from django.core.validators import MinValueValidator
from django.conf import settings
from django.utils import timezone
from core.models import TimeStampedModel


class Order(TimeStampedModel):
    """
    Order model.
    
    Status choices:
    - pending: Order created, awaiting payment
    - paid: Payment received
    - processing: Order being prepared
    - shipped: Order shipped
    - delivered: Order delivered
    - cancelled: Order cancelled
    - refunded: Order refunded
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='orders',
        db_index=True
    )
    order_number = models.CharField(max_length=50, unique=True, db_index=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )
    
    # Items stored as JSON
    items = models.JSONField(
        default=list,
        help_text="List of order items"
    )
    
    # Totals
    subtotal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    shipping = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=0
    )
    tax = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=0
    )
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        db_index=True
    )
    
    # Shipping address
    shipping_address = models.JSONField(
        default=dict,
        help_text="Shipping address information"
    )
    
    # Payment
    payment_id = models.CharField(max_length=255, blank=True, db_index=True)
    payment_method = models.CharField(max_length=50, blank=True)
    
    # Shipping
    tracking_number = models.CharField(max_length=255, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    
    # Pending status tracking
    pending_reason = models.TextField(
        blank=True,
        help_text="Explanation for why the order is in pending status"
    )
    pending_timestamp = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Timestamp when the order entered pending status"
    )
    
    # Admin notes
    notes = models.TextField(blank=True)
    staff_notes = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_orders'
    )
    
    class Meta:
        db_table = 'orders'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['order_number']),
            models.Index(fields=['status']),
            models.Index(fields=['payment_id']),
            models.Index(fields=['created_at']),
            models.Index(fields=['pending_timestamp']),
        ]
    
    def __str__(self):
        return f"Order {self.order_number} - {self.user.email}"
    
    def generate_order_number(self):
        """Generate unique order number."""
        import random
        import string
        import time
        timestamp = str(int(self.created_at.timestamp() * 1000)) if hasattr(self, 'created_at') and self.created_at else str(int(time.time() * 1000))
        random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        return f"ORD-{timestamp[-8:]}-{random_part}"
    
    def save(self, *args, **kwargs):
        """Generate order number on first save and track pending status."""
        if not self.order_number:
            self.order_number = self.generate_order_number()
        
        # Track pending status changes
        if self.status == 'pending':
            # If status is pending and we don't have a pending_timestamp, set it
            if not self.pending_timestamp:
                self.pending_timestamp = timezone.now()
        else:
            # If status is not pending, clear pending_timestamp (optional - you may want to keep history)
            # For now, we'll keep the timestamp for historical tracking
            pass
        
        super().save(*args, **kwargs)
    
    @property
    def is_paid(self):
        """Check if order is paid."""
        return self.status in ['paid', 'processing', 'shipped', 'delivered']


class OrderItem(models.Model):
    """
    Individual order item (alternative to storing in JSONField).
    
    This model can be used instead of JSONField for better querying capabilities.
    """
    
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='order_items'
    )
    product_id = models.IntegerField()
    product_name = models.CharField(max_length=255)
    size = models.CharField(max_length=20)
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    image_url = models.URLField(blank=True)
    
    class Meta:
        db_table = 'order_items'
    
    def __str__(self):
        return f"{self.product_name} ({self.size}) x{self.quantity}"
    
    @property
    def subtotal(self):
        """Calculate item subtotal."""
        return float(self.price) * self.quantity

