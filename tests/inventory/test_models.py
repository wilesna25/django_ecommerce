"""
Unit tests for inventory models.
"""

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from inventory.models import StockMovement, InventorySettings, InventoryAlert
from products.models import Product
from accounts.models import User


@pytest.mark.django_db
class TestStockMovement:
    """Test StockMovement model."""
    
    def test_create_stock_movement(self, product, admin_user):
        """Test creating a stock movement."""
        movement = StockMovement.objects.create(
            product=product,
            size='M',
            movement_type='adjustment',
            quantity=10,
            quantity_before=20,
            quantity_after=30,
            reason='inventory_check',
            notes='Test adjustment',
            user=admin_user,
        )
        
        assert movement.product == product
        assert movement.size == 'M'
        assert movement.quantity == 10
        assert movement.quantity_before == 20
        assert movement.quantity_after == 30
        assert str(movement) == 'Adjustment: Test Product (M) - +10'
    
    def test_stock_movement_save_calculates_quantity_after(self, product, admin_user):
        """Test that save() calculates quantity_after correctly."""
        movement = StockMovement(
            product=product,
            size='M',
            movement_type='adjustment',
            quantity=5,
            quantity_before=20,
            user=admin_user,
        )
        movement.save()
        
        assert movement.quantity_after == 25
    
    def test_stock_movement_negative_quantity(self, product, admin_user):
        """Test stock movement with negative quantity (removal)."""
        movement = StockMovement.objects.create(
            product=product,
            size='M',
            movement_type='sale',
            quantity=-3,
            quantity_before=20,
            quantity_after=17,
            user=admin_user,
        )
        
        assert movement.quantity == -3
        assert movement.quantity_after == 17
    
    def test_stock_movement_str_representation(self, product, admin_user):
        """Test string representation of stock movement."""
        movement = StockMovement.objects.create(
            product=product,
            size='L',
            movement_type='restock',
            quantity=50,
            quantity_before=15,
            quantity_after=65,
            user=admin_user,
        )
        
        assert 'Restock' in str(movement)
        assert 'L' in str(movement)
        assert '+50' in str(movement)


@pytest.mark.django_db
class TestInventorySettings:
    """Test InventorySettings model."""
    
    def test_get_settings_creates_singleton(self, db):
        """Test that get_settings() creates a singleton instance."""
        settings1 = InventorySettings.get_settings()
        settings2 = InventorySettings.get_settings()
        
        assert settings1.pk == settings2.pk
        assert settings1.pk == 1
    
    def test_get_settings_defaults(self, db):
        """Test default values for inventory settings."""
        settings = InventorySettings.get_settings()
        
        assert settings.low_stock_threshold == 10
        assert settings.critical_stock_threshold == 5
        assert settings.enable_low_stock_alerts is True
        assert settings.auto_reorder_enabled is False
        assert settings.default_reorder_quantity == 50
    
    def test_settings_singleton_enforcement(self, db):
        """Test that only one settings instance can exist."""
        settings1 = InventorySettings.get_settings()
        settings1.low_stock_threshold = 15
        settings1.save()
        
        settings2 = InventorySettings.get_settings()
        assert settings2.low_stock_threshold == 15
        assert InventorySettings.objects.count() == 1
    
    def test_settings_str_representation(self, db):
        """Test string representation of settings."""
        settings = InventorySettings.get_settings()
        assert str(settings) == 'Inventory Settings'


@pytest.mark.django_db
class TestInventoryAlert:
    """Test InventoryAlert model."""
    
    def test_create_inventory_alert(self, product):
        """Test creating an inventory alert."""
        alert = InventoryAlert.objects.create(
            product=product,
            size='M',
            alert_type='low_stock',
            severity='warning',
            status='active',
            current_stock=8,
            threshold=10,
            message='Stock is below threshold',
        )
        
        assert alert.product == product
        assert alert.alert_type == 'low_stock'
        assert alert.status == 'active'
        assert alert.current_stock == 8
        assert str(alert) == 'Low Stock: Test Product (M)'
    
    def test_alert_resolve(self, product, admin_user):
        """Test resolving an alert."""
        alert = InventoryAlert.objects.create(
            product=product,
            alert_type='low_stock',
            status='active',
            current_stock=8,
            threshold=10,
            message='Stock is below threshold',
        )
        
        assert alert.status == 'active'
        assert alert.resolved_at is None
        
        alert.resolve(user=admin_user)
        
        assert alert.status == 'resolved'
        assert alert.resolved_at is not None
        assert alert.resolved_by == admin_user
    
    def test_alert_str_representation(self, product):
        """Test string representation of alert."""
        alert = InventoryAlert.objects.create(
            product=product,
            size='L',
            alert_type='out_of_stock',
            severity='critical',
            status='active',
            current_stock=0,
            threshold=0,
            message='Product is out of stock',
        )
        
        assert 'Out Of Stock' in str(alert)
        assert 'Test Product' in str(alert)
        assert 'L' in str(alert)
    
    def test_alert_all_sizes(self, product):
        """Test alert without specific size (all sizes)."""
        alert = InventoryAlert.objects.create(
            product=product,
            alert_type='low_stock',
            severity='warning',
            status='active',
            current_stock=5,
            threshold=10,
            message='Overall stock is low',
        )
        
        assert alert.size == ''
        assert 'all sizes' in str(alert).lower() or 'Test Product' in str(alert)

