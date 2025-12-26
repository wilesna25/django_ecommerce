"""
Product models.
"""

from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from core.models import TimeStampedModel


class Category(models.Model):
    """Product category model."""
    
    name = models.CharField(max_length=100, unique=True, db_index=True)
    slug = models.SlugField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'categories'
        verbose_name_plural = 'Categories'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Product(TimeStampedModel):
    """
    Product model.
    
    Fields:
    - name, description
    - price (DecimalField)
    - category (ForeignKey)
    - images (stored as JSONField or separate model)
    - sizes (JSONField: {size: stock})
    - material, size_guide
    - is_drop, release_date
    """
    
    name = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        db_index=True
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
        db_index=True
    )
    images = models.JSONField(
        default=list,
        help_text="List of image URLs"
    )
    sizes = models.JSONField(
        default=dict,
        help_text="Dictionary mapping size to stock quantity, e.g., {'S': 10, 'M': 5}"
    )
    material = models.CharField(max_length=255, blank=True)
    size_guide = models.JSONField(
        default=dict,
        blank=True,
        help_text="Dictionary mapping size to measurements"
    )
    occasions_of_use = models.JSONField(
        default=list,
        blank=True,
        help_text="List of occasions, e.g., ['casual', 'formal']"
    )
    is_drop = models.BooleanField(default=False, db_index=True)
    release_date = models.DateTimeField(null=True, blank=True, db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    
    class Meta:
        db_table = 'products'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['category']),
            models.Index(fields=['price']),
            models.Index(fields=['is_drop']),
            models.Index(fields=['is_active']),
            models.Index(fields=['release_date']),
        ]
    
    def __str__(self):
        return self.name
    
    @property
    def is_available(self):
        """Check if product has any stock."""
        if not self.sizes:
            return False
        return any(stock > 0 for stock in self.sizes.values() if isinstance(stock, (int, float)))
    
    @property
    def total_stock(self):
        """Get total stock across all sizes."""
        if not self.sizes:
            return 0
        return sum(
            stock for stock in self.sizes.values()
            if isinstance(stock, (int, float))
        )
    
    def get_stock_for_size(self, size):
        """Get stock for a specific size."""
        return self.sizes.get(size, 0)
    
    def decrease_stock(self, size, quantity=1):
        """Decrease stock for a size."""
        current_stock = self.get_stock_for_size(size)
        if current_stock >= quantity:
            # Create a new dictionary to ensure Django detects the change in JSONField
            new_sizes = dict(self.sizes)
            new_sizes[size] = current_stock - quantity
            self.sizes = new_sizes
            self.save(update_fields=['sizes', 'updated_at'])
            return True
        return False
    
    def increase_stock(self, size, quantity=1):
        """Increase stock for a size."""
        current_stock = self.get_stock_for_size(size)
        # Create a new dictionary to ensure Django detects the change in JSONField
        new_sizes = dict(self.sizes)
        new_sizes[size] = current_stock + quantity
        self.sizes = new_sizes
        self.save(update_fields=['sizes', 'updated_at'])


class ProductImage(models.Model):
    """Separate model for product images (alternative to JSONField)."""
    
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='product_images'
    )
    image = models.ImageField(upload_to='products/')
    alt_text = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'product_images'
        ordering = ['order', 'created_at']
        indexes = [
            models.Index(fields=['product', 'is_primary']),
        ]
    
    def __str__(self):
        return f"Image for {self.product.name}"


class Waitlist(TimeStampedModel):
    """Waitlist entries for out-of-stock products."""
    
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='waitlist_entries'
    )
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='waitlist_entries',
        null=True,
        blank=True
    )
    email = models.EmailField(db_index=True)
    size = models.CharField(max_length=20, blank=True)
    notified = models.BooleanField(default=False, db_index=True)
    notified_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'waitlist'
        unique_together = ['product', 'email', 'size']
        indexes = [
            models.Index(fields=['product', 'notified']),
            models.Index(fields=['email']),
        ]
    
    def __str__(self):
        return f"Waitlist: {self.email} for {self.product.name} ({self.size})"

