"""
Inventory service functions for stock management operations.
"""

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from products.models import Product
from .models import StockMovement, InventorySettings, InventoryAlert
from admin_panel.utils import log_activity
import logging

logger = logging.getLogger(__name__)


@transaction.atomic
def adjust_stock(product, size, quantity, movement_type='adjustment', reason='', notes='', user=None, order=None):
    """
    Adjust stock for a product and size, creating a stock movement record.
    
    Args:
        product: Product instance
        size: Size string (e.g., 'S', 'M', 'L')
        quantity: Quantity to adjust (positive to add, negative to remove)
        movement_type: Type of movement (default: 'adjustment')
        reason: Reason for the movement
        notes: Additional notes
        user: User performing the adjustment
        order: Related order (optional)
    
    Returns:
        StockMovement instance
    
    Raises:
        ValidationError: If adjustment would result in negative stock
    """
    # Get current stock
    current_stock = product.get_stock_for_size(size)
    quantity_after = current_stock + quantity
    
    # Validate that stock won't go negative (unless it's a correction)
    if quantity_after < 0 and movement_type != 'correction':
        raise ValidationError(
            f"Cannot adjust stock. Current stock for {size} is {current_stock}, "
            f"adjustment of {quantity} would result in negative stock."
        )
    
    # Ensure quantity_after is not negative even for corrections
    if quantity_after < 0:
        quantity_after = 0
        # Adjust quantity to not go below zero
        quantity = -current_stock
    
    # Update product stock
    # Create a new dictionary to ensure Django detects the change in JSONField
    # Modifying in-place (product.sizes[size] = ...) may not be detected by Django's ORM
    new_sizes = dict(product.sizes)
    new_sizes[size] = quantity_after
    product.sizes = new_sizes
    product.save(update_fields=['sizes', 'updated_at'])
    
    # Create stock movement record
    movement = StockMovement.objects.create(
        product=product,
        size=size,
        movement_type=movement_type,
        quantity=quantity,
        quantity_before=current_stock,
        quantity_after=quantity_after,
        reason=reason,
        notes=notes,
        user=user,
        order=order
    )
    
    # Check for low stock alerts
    check_stock_alerts(product, size)
    
    # Log activity
    activity_type = 'product_stock_changed'
    log_activity(
        user=user,
        activity_type=activity_type,
        title=f'Stock Adjusted: {product.name} ({size})',
        description=f'Stock adjusted by {quantity:+d}. Before: {current_stock}, After: {quantity_after}',
        object_type='Product',
        object_id=product.id,
        new_values={
            'size': size,
            'quantity_change': quantity,
            'stock_before': current_stock,
            'stock_after': quantity_after,
            'movement_type': movement_type
        }
    )
    
    return movement


@transaction.atomic
def bulk_adjust_stock(adjustments, user=None):
    """
    Perform bulk stock adjustments for multiple products/sizes.
    
    Args:
        adjustments: List of dicts with keys: product, size, quantity, movement_type, reason, notes
        user: User performing the adjustments
    
    Returns:
        List of StockMovement instances
    """
    movements = []
    
    for adj in adjustments:
        try:
            movement = adjust_stock(
                product=adj['product'],
                size=adj['size'],
                quantity=adj['quantity'],
                movement_type=adj.get('movement_type', 'adjustment'),
                reason=adj.get('reason', ''),
                notes=adj.get('notes', ''),
                user=user
            )
            movements.append(movement)
        except Exception as e:
            logger.error(f"Failed to adjust stock for {adj['product'].name} ({adj['size']}): {e}")
            # Continue with other adjustments
    
    return movements


def check_stock_alerts(product, size=None):
    """
    Check stock levels and create alerts if necessary.
    
    Args:
        product: Product instance
        size: Optional size to check (if None, checks all sizes)
    """
    settings = InventorySettings.get_settings()
    
    if not settings.enable_low_stock_alerts:
        return
    
    sizes_to_check = [size] if size else product.sizes.keys()
    
    for check_size in sizes_to_check:
        current_stock = product.get_stock_for_size(check_size)
        
        # Determine alert type and severity
        alert_type = None
        severity = 'info'
        
        if current_stock == 0:
            alert_type = 'out_of_stock'
            severity = 'critical'
            threshold = 0
        elif current_stock < settings.critical_stock_threshold:
            alert_type = 'critical_stock'
            severity = 'critical'
            threshold = settings.critical_stock_threshold
        elif current_stock < settings.low_stock_threshold:
            alert_type = 'low_stock'
            severity = 'warning'
            threshold = settings.low_stock_threshold
        
        if alert_type:
            # Check if active alert already exists
            existing_alert = InventoryAlert.objects.filter(
                product=product,
                size=check_size,
                alert_type=alert_type,
                status='active'
            ).first()
            
            if not existing_alert:
                # Create new alert
                InventoryAlert.objects.create(
                    product=product,
                    size=check_size,
                    alert_type=alert_type,
                    severity=severity,
                    current_stock=current_stock,
                    threshold=threshold,
                    message=f"{product.name} ({check_size}) has {alert_type.replace('_', ' ').title()}. "
                           f"Current stock: {current_stock}, Threshold: {threshold}"
                )
        else:
            # Resolve existing alerts if stock is now above thresholds
            InventoryAlert.objects.filter(
                product=product,
                size=check_size,
                status='active'
            ).update(
                status='resolved',
                resolved_at=timezone.now()
            )


def get_stock_history(product, size=None, limit=50):
    """
    Get stock movement history for a product.
    
    Args:
        product: Product instance
        size: Optional size filter
        limit: Maximum number of records to return
    
    Returns:
        QuerySet of StockMovement instances
    """
    movements = StockMovement.objects.filter(product=product).order_by('-created_at')
    
    if size:
        movements = movements.filter(size=size)
    
    return movements[:limit]


def get_inventory_summary():
    """
    Get inventory summary statistics.
    
    Returns:
        Dict with inventory statistics
    """
    from django.db.models import Sum, Count, Q
    
    # Total products with stock
    products_with_stock = Product.objects.filter(
        is_active=True
    ).annotate(
        total=Sum('sizes__value')  # This won't work with JSONField, need custom logic
    )
    
    # Better approach for JSONField
    total_products = Product.objects.filter(is_active=True).count()
    products_out_of_stock = 0
    products_low_stock = 0
    total_stock_value = 0
    settings = InventorySettings.get_settings()
    
    for product in Product.objects.filter(is_active=True):
        total_stock = product.total_stock
        if total_stock == 0:
            products_out_of_stock += 1
        elif total_stock < settings.low_stock_threshold:
            products_low_stock += 1
        
        # Approximate stock value (price * stock)
        total_stock_value += float(product.price * total_stock)
    
    # Total movements today
    today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    movements_today = StockMovement.objects.filter(created_at__gte=today_start).count()
    
    # Active alerts
    active_alerts = InventoryAlert.objects.filter(status='active').count()
    
    return {
        'total_products': total_products,
        'products_out_of_stock': products_out_of_stock,
        'products_low_stock': products_low_stock,
        'total_stock_value': total_stock_value,
        'movements_today': movements_today,
        'active_alerts': active_alerts,
    }

