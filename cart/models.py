"""
Cart models.
"""

from django.db import models
from django.conf import settings
from core.models import TimeStampedModel


class Cart(TimeStampedModel):
    """
    Shopping cart model.
    
    Supports both authenticated users and anonymous users (via session_key).
    """
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='carts',
        null=True,
        blank=True
    )
    session_key = models.CharField(max_length=40, db_index=True, null=True, blank=True)
    items = models.JSONField(
        default=list,
        help_text="List of cart items: [{'product_id': 1, 'size': 'M', 'quantity': 2}]"
    )
    
    class Meta:
        db_table = 'carts'
        unique_together = ['user', 'session_key']
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['session_key']),
        ]
    
    def __str__(self):
        if self.user:
            return f"Cart for {self.user.email}"
        return f"Cart for session {self.session_key}"
    
    def get_total_price(self):
        """Calculate total price of all items in cart."""
        from products.models import Product
        total = 0
        for item in self.items:
            try:
                product = Product.objects.get(id=item['product_id'], is_active=True)
                quantity = item.get('quantity', 1)
                total += float(product.price) * quantity
            except Product.DoesNotExist:
                continue
        return total
    
    def get_item_count(self):
        """Get total number of items in cart."""
        return sum(item.get('quantity', 1) for item in self.items)
    
    def add_item(self, product_id, size, quantity=1):
        """Add item to cart."""
        # Check if item already exists
        for item in self.items:
            if item['product_id'] == product_id and item['size'] == size:
                item['quantity'] += quantity
                self.save(update_fields=['items', 'updated_at'])
                return
        
        # Add new item
        self.items.append({
            'product_id': product_id,
            'size': size,
            'quantity': quantity
        })
        self.save(update_fields=['items', 'updated_at'])
    
    def remove_item(self, product_id, size):
        """Remove item from cart."""
        self.items = [
            item for item in self.items
            if not (item['product_id'] == product_id and item['size'] == size)
        ]
        self.save(update_fields=['items', 'updated_at'])
    
    def update_item_quantity(self, product_id, size, quantity):
        """Update quantity of an item."""
        for item in self.items:
            if item['product_id'] == product_id and item['size'] == size:
                if quantity <= 0:
                    self.remove_item(product_id, size)
                else:
                    item['quantity'] = quantity
                    self.save(update_fields=['items', 'updated_at'])
                return
    
    def clear(self):
        """Clear all items from cart."""
        self.items = []
        self.save(update_fields=['items', 'updated_at'])

