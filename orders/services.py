"""
Services for order management.
"""

from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from .models import Order
from products.models import Product
from cart.models import Cart


class OrderService:
    """Service class for order operations."""
    
    @staticmethod
    @transaction.atomic
    def create_order(user, cart, shipping_address):
        """
        Create an order from cart.
        
        Args:
            user: User instance
            cart: Cart instance
            shipping_address: Dictionary or form with address information
        
        Returns:
            Order instance
        """
        # Handle form objects
        if hasattr(shipping_address, 'to_shipping_address_dict'):
            shipping_address = shipping_address.to_shipping_address_dict()
        elif hasattr(shipping_address, 'cleaned_data'):
            shipping_address = shipping_address.cleaned_data
        # Calculate totals and validate stock availability
        # Note: Stock is NOT decreased here - it will be decreased when order status changes to 'paid'
        # This ensures consistency: stock is only reduced when payment is confirmed
        items = []
        subtotal = Decimal('0.00')
        
        for cart_item in cart.items:
            try:
                product = Product.objects.select_for_update().get(id=cart_item['product_id'], is_active=True)
                quantity = cart_item.get('quantity', 1)
                size = cart_item.get('size', '')
                
                # Check stock availability (but don't decrease yet - order is still pending)
                current_stock = product.get_stock_for_size(size)
                if current_stock < quantity:
                    raise ValueError(f"Insufficient stock for {product.name} ({size}). Available: {current_stock}, Requested: {quantity}")
                
                item_price = product.price * quantity
                subtotal += item_price
                
                items.append({
                    'product_id': product.id,
                    'product_name': product.name,
                    'size': size,
                    'quantity': quantity,
                    'price': str(product.price),
                    'image_url': product.images[0] if product.images else '',
                })
                
                # Stock will be decreased by inventory signals when order status becomes 'paid'
                # This ensures atomicity and proper StockMovement tracking
                
            except Product.DoesNotExist:
                continue
        
        # Calculate totals (shipping and tax)
        shipping = Decimal('0.00')  # Free shipping for now
        tax = Decimal('0.00')  # No tax for now
        total = subtotal + shipping + tax
        
        # Create order
        # pending_timestamp will be set automatically in Order.save() method
        order = Order.objects.create(
            user=user,
            items=items,
            subtotal=subtotal,
            shipping=shipping,
            tax=tax,
            total=total,
            shipping_address=shipping_address,
            status='pending',
        )
        
        # Clear cart
        cart.clear()
        
        return order
    
    @staticmethod
    def update_order_status(order, new_status, tracking_number=None, pending_reason=None):
        """
        Update order status.
        
        Args:
            order: Order instance
            new_status: New status string
            tracking_number: Optional tracking number
            pending_reason: Optional reason for pending status
        """
        old_status = order.status
        order.status = new_status
        
        # Handle pending status
        if new_status == 'pending':
            if pending_reason:
                order.pending_reason = pending_reason
            # pending_timestamp will be set automatically in save() method
        elif old_status == 'pending' and new_status != 'pending':
            # Order is no longer pending - clear pending_reason if desired
            # We'll keep it for historical tracking, but you can clear it here if needed
            pass
        
        # Handle other status-specific fields
        if new_status == 'shipped' and tracking_number:
            order.tracking_number = tracking_number
            order.shipped_at = timezone.now()
        elif new_status == 'delivered':
            order.delivered_at = timezone.now()
        
        # Update fields list
        update_fields = ['status', 'updated_at']
        if pending_reason is not None:
            update_fields.append('pending_reason')
        if new_status == 'pending':
            update_fields.append('pending_timestamp')
        if tracking_number:
            update_fields.extend(['tracking_number', 'shipped_at'])
        if new_status == 'delivered':
            update_fields.append('delivered_at')
        
        order.save(update_fields=update_fields)
        
        return order

