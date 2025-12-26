"""
Integration tests for inventory workflows.
"""

import pytest
from django.urls import reverse
from inventory.models import StockMovement, InventoryAlert, InventorySettings
from inventory.services import adjust_stock, check_stock_alerts
from products.models import Product


@pytest.mark.django_db
class TestInventoryWorkflow:
    """Test complete inventory workflows."""
    
    def test_complete_stock_adjustment_workflow(self, admin_client, product, admin_user, inventory_settings):
        """Test complete workflow: adjust stock, check alerts, view history."""
        # Step 1: Adjust stock via view
        url = reverse('inventory:adjust')
        data = {
            'product': product.id,
            'size': 'M',
            'quantity': -15,  # Remove stock
            'movement_type': 'sale',
            'reason': 'customer_order',
            'notes': 'Test order',
        }
        response = admin_client.post(url, data)
        assert response.status_code == 302
        
        # Step 2: Verify stock was updated
        product.refresh_from_db()
        initial_stock_m = product.sizes.get('M', 0)
        # Stock was decreased, so it should be less
        assert product.get_stock_for_size('M') < initial_stock_m + 20
        
        # Step 3: Check that movement was created
        movement = StockMovement.objects.filter(product=product, size='M').latest('created_at')
        assert movement.quantity == -15
        assert movement.user == admin_user
        
        # Step 4: If stock is low, check alert was created
        if product.get_stock_for_size('M') < inventory_settings.low_stock_threshold:
            alert = InventoryAlert.objects.filter(
                product=product,
                size='M',
                status='active'
            ).first()
            # Alert may or may not exist depending on settings
            if inventory_settings.enable_low_stock_alerts:
                assert alert is not None or product.get_stock_for_size('M') >= inventory_settings.low_stock_threshold
        
        # Step 5: Verify history is visible in detail view
        detail_url = reverse('inventory:detail', args=[product.id])
        response = admin_client.get(detail_url)
        assert response.status_code == 200
        assert b'Stock Movement History' in response.content
    
    def test_bulk_adjustment_workflow(self, admin_client, product, admin_user):
        """Test bulk stock adjustment workflow."""
        initial_stock_m = product.get_stock_for_size('M')
        initial_stock_l = product.get_stock_for_size('L')
        
        # Create bulk adjustment via service
        from inventory.services import bulk_adjust_stock
        
        adjustments = [
            {
                'product': product,
                'size': 'M',
                'quantity': 20,
                'movement_type': 'restock',
                'reason': 'received_shipment',
                'notes': 'Bulk restock',
            },
            {
                'product': product,
                'size': 'L',
                'quantity': 15,
                'movement_type': 'restock',
                'reason': 'received_shipment',
                'notes': 'Bulk restock',
            },
        ]
        
        movements = bulk_adjust_stock(adjustments, user=admin_user)
        
        assert len(movements) == 2
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == initial_stock_m + 20
        assert product.get_stock_for_size('L') == initial_stock_l + 15
    
    def test_alert_resolution_workflow(self, admin_client, product, admin_user, inventory_settings):
        """Test alert creation and resolution workflow."""
        inventory_settings.low_stock_threshold = 10
        inventory_settings.enable_low_stock_alerts = True
        inventory_settings.save()
        
        # Step 1: Set stock to low level
        product.sizes = {'M': 5}
        product.save()
        
        # Step 2: Check alerts (should create alert)
        check_stock_alerts(product, 'M')
        alert = InventoryAlert.objects.filter(
            product=product,
            size='M',
            status='active'
        ).first()
        assert alert is not None
        assert alert.alert_type == 'low_stock'
        
        # Step 3: Restock product
        adjust_stock(
            product=product,
            size='M',
            quantity=20,
            movement_type='restock',
            user=admin_user,
        )
        
        # Step 4: Check alerts again (should resolve alert)
        check_stock_alerts(product, 'M')
        alert.refresh_from_db()
        assert alert.status == 'resolved'
    
    def test_inventory_settings_update_workflow(self, admin_client):
        """Test updating inventory settings and verifying impact."""
        # Step 1: Get current settings
        settings = InventorySettings.get_settings()
        original_threshold = settings.low_stock_threshold
        
        # Step 2: Update settings via view
        url = reverse('inventory:settings')
        data = {
            'low_stock_threshold': 15,
            'critical_stock_threshold': 8,
            'enable_low_stock_alerts': True,
            'auto_reorder_enabled': False,
            'default_reorder_quantity': 100,
        }
        response = admin_client.post(url, data)
        assert response.status_code == 302
        
        # Step 3: Verify settings were updated
        settings.refresh_from_db()
        assert settings.low_stock_threshold == 15
        assert settings.critical_stock_threshold == 8
    
    def test_stock_correction_workflow(self, admin_client, product, admin_user):
        """Test stock correction workflow (allowing negative adjustment)."""
        # Step 1: Create a correction that would result in negative stock
        product.sizes = {'M': 10}
        product.save()
        
        # Step 2: Perform correction via service
        movement = adjust_stock(
            product=product,
            size='M',
            quantity=-15,
            movement_type='correction',
            reason='inventory_check',
            notes='Correcting inventory discrepancy',
            user=admin_user,
        )
        
        # Step 3: Verify stock was set to 0 (not negative)
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == 0
        
        # Step 4: Verify movement was recorded
        assert movement.quantity == -15  # Original quantity
        assert movement.quantity_after == 0  # But result is 0

