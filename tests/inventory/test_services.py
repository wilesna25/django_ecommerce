"""
Unit tests for inventory services.
"""

import pytest
from django.core.exceptions import ValidationError
from inventory.models import StockMovement, InventoryAlert, InventorySettings
from inventory.services import (
    adjust_stock,
    bulk_adjust_stock,
    check_stock_alerts,
    get_stock_history,
    get_inventory_summary,
)


@pytest.mark.django_db
class TestAdjustStock:
    """Test adjust_stock service function."""
    
    def test_adjust_stock_adds_stock(self, product, admin_user):
        """Test adding stock."""
        initial_stock = product.get_stock_for_size('M')
        quantity = 10
        
        movement = adjust_stock(
            product=product,
            size='M',
            quantity=quantity,
            movement_type='restock',
            user=admin_user,
        )
        
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == initial_stock + quantity
        assert movement.quantity == quantity
        assert movement.quantity_before == initial_stock
        assert movement.quantity_after == initial_stock + quantity
    
    def test_adjust_stock_removes_stock(self, product, admin_user):
        """Test removing stock."""
        initial_stock = product.get_stock_for_size('M')
        quantity = -5
        
        movement = adjust_stock(
            product=product,
            size='M',
            quantity=quantity,
            movement_type='sale',
            user=admin_user,
        )
        
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == initial_stock + quantity
        assert movement.quantity == quantity
    
    def test_adjust_stock_prevents_negative(self, product, admin_user):
        """Test that adjustment prevents negative stock (except for corrections)."""
        product.sizes = {'M': 5}
        product.save()
        
        with pytest.raises(ValidationError):
            adjust_stock(
                product=product,
                size='M',
                quantity=-10,
                movement_type='adjustment',
                user=admin_user,
            )
    
    def test_adjust_stock_allows_correction_to_negative(self, product, admin_user):
        """Test that corrections can result in negative stock (then set to 0)."""
        product.sizes = {'M': 5}
        product.save()
        
        movement = adjust_stock(
            product=product,
            size='M',
            quantity=-10,
            movement_type='correction',
            user=admin_user,
        )
        
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == 0  # Should not go negative
    
    def test_adjust_stock_creates_movement_record(self, product, admin_user):
        """Test that adjust_stock creates a StockMovement record."""
        initial_count = StockMovement.objects.count()
        
        adjust_stock(
            product=product,
            size='L',
            quantity=20,
            movement_type='restock',
            user=admin_user,
        )
        
        assert StockMovement.objects.count() == initial_count + 1
        movement = StockMovement.objects.latest('created_at')
        assert movement.product == product
        assert movement.size == 'L'
        assert movement.user == admin_user


@pytest.mark.django_db
class TestBulkAdjustStock:
    """Test bulk_adjust_stock service function."""
    
    def test_bulk_adjust_stock(self, product, admin_user):
        """Test bulk stock adjustment."""
        initial_stock_m = product.get_stock_for_size('M')
        initial_stock_l = product.get_stock_for_size('L')
        
        adjustments = [
            {
                'product': product,
                'size': 'M',
                'quantity': 10,
                'movement_type': 'restock',
                'reason': 'received_shipment',
            },
            {
                'product': product,
                'size': 'L',
                'quantity': 5,
                'movement_type': 'restock',
                'reason': 'received_shipment',
            },
        ]
        
        movements = bulk_adjust_stock(adjustments, user=admin_user)
        
        assert len(movements) == 2
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == initial_stock_m + 10
        assert product.get_stock_for_size('L') == initial_stock_l + 5


@pytest.mark.django_db
class TestCheckStockAlerts:
    """Test check_stock_alerts service function."""
    
    def test_check_stock_alerts_creates_low_stock_alert(self, product, inventory_settings):
        """Test that low stock alerts are created."""
        inventory_settings.low_stock_threshold = 10
        inventory_settings.enable_low_stock_alerts = True
        inventory_settings.save()
        
        # Set stock below threshold
        product.sizes = {'M': 8}
        product.save()
        
        check_stock_alerts(product, 'M')
        
        alert = InventoryAlert.objects.filter(
            product=product,
            size='M',
            alert_type='low_stock',
            status='active'
        ).first()
        
        assert alert is not None
        assert alert.current_stock == 8
        assert alert.threshold == 10
    
    def test_check_stock_alerts_creates_critical_alert(self, product, inventory_settings):
        """Test that critical stock alerts are created."""
        inventory_settings.critical_stock_threshold = 5
        inventory_settings.enable_low_stock_alerts = True
        inventory_settings.save()
        
        # Set stock below critical threshold
        product.sizes = {'M': 3}
        product.save()
        
        check_stock_alerts(product, 'M')
        
        alert = InventoryAlert.objects.filter(
            product=product,
            size='M',
            alert_type='critical_stock',
            status='active'
        ).first()
        
        assert alert is not None
        assert alert.severity == 'critical'
    
    def test_check_stock_alerts_creates_out_of_stock_alert(self, product, inventory_settings):
        """Test that out of stock alerts are created."""
        inventory_settings.enable_low_stock_alerts = True
        inventory_settings.save()
        
        # Set stock to zero
        product.sizes = {'M': 0}
        product.save()
        
        check_stock_alerts(product, 'M')
        
        alert = InventoryAlert.objects.filter(
            product=product,
            size='M',
            alert_type='out_of_stock',
            status='active'
        ).first()
        
        assert alert is not None
        assert alert.severity == 'critical'
    
    def test_check_stock_alerts_resolves_when_stock_increased(self, product, inventory_settings):
        """Test that alerts are resolved when stock increases above threshold."""
        inventory_settings.low_stock_threshold = 10
        inventory_settings.enable_low_stock_alerts = True
        inventory_settings.save()
        
        # Create low stock alert
        product.sizes = {'M': 5}
        product.save()
        check_stock_alerts(product, 'M')
        
        alert = InventoryAlert.objects.filter(
            product=product,
            size='M',
            status='active'
        ).first()
        assert alert is not None
        
        # Increase stock above threshold
        product.sizes = {'M': 15}
        product.save()
        check_stock_alerts(product, 'M')
        
        alert.refresh_from_db()
        assert alert.status == 'resolved'


@pytest.mark.django_db
class TestGetStockHistory:
    """Test get_stock_history service function."""
    
    def test_get_stock_history(self, product, admin_user):
        """Test retrieving stock history."""
        # Create some stock movements
        for i in range(5):
            adjust_stock(
                product=product,
                size='M',
                quantity=10,
                movement_type='restock',
                user=admin_user,
            )
        
        history = get_stock_history(product, size='M', limit=10)
        
        assert len(history) == 5
        for movement in history:
            assert movement.product == product
            assert movement.size == 'M'
    
    def test_get_stock_history_with_size_filter(self, product, admin_user):
        """Test stock history with size filter."""
        adjust_stock(product=product, size='M', quantity=10, movement_type='restock', user=admin_user)
        adjust_stock(product=product, size='L', quantity=5, movement_type='restock', user=admin_user)
        
        history_m = get_stock_history(product, size='M')
        history_l = get_stock_history(product, size='L')
        
        assert all(m.size == 'M' for m in history_m)
        assert all(m.size == 'L' for m in history_l)


@pytest.mark.django_db
class TestGetInventorySummary:
    """Test get_inventory_summary service function."""
    
    def test_get_inventory_summary(self, product, inventory_settings):
        """Test inventory summary statistics."""
        summary = get_inventory_summary()
        
        assert 'total_products' in summary
        assert 'products_low_stock' in summary
        assert 'products_out_of_stock' in summary
        assert 'total_stock_value' in summary
        assert 'movements_today' in summary
        assert 'active_alerts' in summary
        
        assert summary['total_products'] >= 1  # At least our test product
    
    def test_get_inventory_summary_counts_low_stock(self, product, inventory_settings):
        """Test that summary correctly counts low stock products."""
        inventory_settings.low_stock_threshold = 10
        inventory_settings.save()
        
        # Set product to low stock
        product.sizes = {'M': 5}
        product.save()
        
        summary = get_inventory_summary()
        assert summary['products_low_stock'] >= 1

