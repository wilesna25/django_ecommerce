"""
Signals for inventory app.
"""

from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.db import transaction
from orders.models import Order
from products.models import Product
from .models import StockMovement
from .services import adjust_stock, check_stock_alerts
import logging

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=Order)
def store_old_order_status(sender, instance, **kwargs):
    """
    Store the old status of an order before saving.
    This allows us to detect status changes.
    """
    if instance.pk:
        try:
            old_instance = Order.objects.get(pk=instance.pk)
            instance._old_status = old_instance.status
        except Order.DoesNotExist:
            instance._old_status = None
    else:
        instance._old_status = None


@receiver(post_save, sender=Order)
def create_stock_movements_for_order(sender, instance, created, **kwargs):
    """
    Create stock movements when an order is created or updated.
    """
    if created and instance.status == 'paid':
        # Order was created and paid - decrease stock
        create_stock_movements_for_sale(instance)
    elif not created:
        # Order was updated
        old_status = getattr(instance, '_old_status', None)
        if old_status != 'paid' and instance.status == 'paid':
            # Order status changed to paid - decrease stock
            create_stock_movements_for_sale(instance)
        elif old_status == 'paid' and instance.status in ['cancelled', 'refunded']:
            # Order was cancelled or refunded after payment - restore stock
            restore_stock_for_cancelled_order(instance)


@transaction.atomic
def create_stock_movements_for_sale(order):
    """
    Create stock movements for a sale when order status becomes 'paid'.
    Uses inventory service to ensure atomicity and proper StockMovement tracking.
    """
    # Extract items from order.items JSONField
    items = order.items if hasattr(order, 'items') and order.items else []
    
    for item in items:
        try:
            product_id = item.get('product_id')
            size = item.get('size', 'M')  # Default size
            quantity = item.get('quantity', 1)
            
            if product_id:
                # Lock product row to prevent race conditions
                product = Product.objects.select_for_update().get(id=product_id)
                
                # Verify stock is still available
                current_stock = product.get_stock_for_size(size)
                if current_stock < quantity:
                    error_msg = (
                        f"Insufficient stock for order {order.order_number}. "
                        f"Product {product.name} ({size}): Available {current_stock}, Required {quantity}"
                    )
                    logger.error(error_msg)
                    # Raise exception to rollback transaction - ensures consistency
                    # Stock should have been checked at order creation, so this indicates a race condition
                    raise ValueError(error_msg)
                
                # Use inventory service to decrease stock atomically
                # This creates StockMovement record and updates product stock in one transaction
                adjust_stock(
                    product=product,
                    size=size,
                    quantity=-quantity,  # Negative for sale
                    movement_type='sale',
                    reason='',  # Empty string - movement_type='sale' already indicates the reason
                    notes=f'Order #{order.order_number} - Payment confirmed',
                    user=order.user,
                    order=order
                )
                # adjust_stock already calls check_stock_alerts, so we don't need to call it again
        
        except Product.DoesNotExist:
            error_msg = f"Product {product_id} not found for order {order.order_number}"
            logger.error(error_msg)
            # Raise exception to rollback transaction - product should exist
            raise ValueError(error_msg)
        except Exception as e:
            # Log error and re-raise to rollback transaction
            # This ensures consistency - either all items are processed or none
            logger.exception(f"Error creating stock movement for order {order.id}: {e}")
            raise


@transaction.atomic
def restore_stock_for_cancelled_order(order):
    """
    Restore stock when order is cancelled or refunded after payment.
    Uses inventory service to ensure atomicity and proper StockMovement tracking.
    """
    items = order.items if hasattr(order, 'items') and order.items else []
    
    for item in items:
        try:
            product_id = item.get('product_id')
            size = item.get('size', 'M')
            quantity = item.get('quantity', 1)
            
            if product_id:
                # Lock product row to prevent race conditions
                product = Product.objects.select_for_update().get(id=product_id)
                
                # Use inventory service to increase stock atomically
                # This creates StockMovement record and updates product stock in one transaction
                adjust_stock(
                    product=product,
                    size=size,
                    quantity=quantity,  # Positive for return
                    movement_type='return',
                    reason='customer_return',
                    notes=f'Order #{order.order_number} cancelled/refunded - Stock restored',
                    user=order.user,
                    order=order
                )
                # adjust_stock already calls check_stock_alerts, so we don't need to call it again
        
        except Product.DoesNotExist:
            logger.warning(f"Product {product_id} not found for order {order.order_number}")
            continue
        except Exception as e:
            # Log error but continue processing other items
            logger.exception(f"Error restoring stock for cancelled order {order.id}: {e}")
            # Re-raise in transaction context so the transaction is rolled back
            # This ensures consistency - either all items are processed or none
            raise

