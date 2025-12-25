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
        # Calculate totals
        items = []
        subtotal = Decimal('0.00')
        
        for cart_item in cart.items:
            try:
                product = Product.objects.get(id=cart_item['product_id'], is_active=True)
                quantity = cart_item.get('quantity', 1)
                size = cart_item.get('size', '')
                
                # Check stock
                if not product.get_stock_for_size(size) >= quantity:
                    raise ValueError(f"Insufficient stock for {product.name} ({size})")
                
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
                
                # Decrease stock
                product.decrease_stock(size, quantity)
                
            except Product.DoesNotExist:
                continue
        
        # Calculate totals (shipping and tax)
        shipping = Decimal('0.00')  # Free shipping for now
        tax = Decimal('0.00')  # No tax for now
        total = subtotal + shipping + tax
        
        # Create order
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
    def update_order_status(order, new_status, tracking_number=None):
        """
        Update order status.
        
        Args:
            order: Order instance
            new_status: New status string
            tracking_number: Optional tracking number
        """
        order.status = new_status
        
        if new_status == 'shipped' and tracking_number:
            order.tracking_number = tracking_number
            order.shipped_at = timezone.now()
        elif new_status == 'delivered':
            order.delivered_at = timezone.now()
        
        order.save(update_fields=['status', 'tracking_number', 'shipped_at', 'delivered_at', 'updated_at'])
        
        return order

