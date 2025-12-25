"""
Payment models.
"""

from django.db import models
from django.conf import settings
from core.models import TimeStampedModel


class Payment(TimeStampedModel):
    """Payment transaction model."""
    
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.PROTECT,
        related_name='payments'
    )
    payment_id = models.CharField(max_length=255, unique=True, db_index=True)
    status = models.CharField(max_length=50, db_index=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='ARS')
    payment_method = models.CharField(max_length=50, blank=True)
    raw_data = models.JSONField(default=dict, help_text="Raw response from payment gateway")
    
    class Meta:
        db_table = 'payments'
        ordering = ['-created_at']
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
    
    def __str__(self):
        return f"Payment {self.payment_id} - {self.order.order_number}"


class WebhookLog(TimeStampedModel):
    """Webhook request log for debugging."""
    
    event_type = models.CharField(max_length=100)
    payload = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)
    error_message = models.TextField(blank=True)
    
    class Meta:
        db_table = 'webhook_logs'
        ordering = ['-created_at']

