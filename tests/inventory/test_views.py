"""
Unit tests for inventory views and permissions.
"""

import pytest
import json
from django.urls import reverse
from inventory.models import StockMovement, InventorySettings, InventoryAlert
from inventory.services import adjust_stock


@pytest.mark.django_db
class TestInventoryList:
    """Test inventory list view."""
    
    def test_inventory_list_requires_admin(self, admin_client, product):
        """Test that inventory list requires admin access."""
        url = reverse('inventory:list')
        response = admin_client.get(url)
        assert response.status_code == 200
    
    def test_inventory_list_rejects_staff(self, staff_client):
        """Test that staff users cannot access inventory list."""
        url = reverse('inventory:list')
        response = staff_client.get(url)
        assert response.status_code == 302  # Redirect to login
    
    def test_inventory_list_rejects_regular_user(self, regular_client):
        """Test that regular users cannot access inventory list."""
        url = reverse('inventory:list')
        response = regular_client.get(url)
        assert response.status_code == 302  # Redirect to login
    
    def test_inventory_list_shows_products(self, admin_client, product):
        """Test that inventory list displays products."""
        url = reverse('inventory:list')
        response = admin_client.get(url)
        assert response.status_code == 200
        assert product.name.encode() in response.content
    
    def test_inventory_list_search(self, admin_client, product):
        """Test inventory list search functionality."""
        url = reverse('inventory:list')
        response = admin_client.get(url, {'search': 'Test Product'})
        assert response.status_code == 200
        assert product.name.encode() in response.content
    
    def test_inventory_list_filter_low_stock(self, admin_client, product):
        """Test filtering by low stock."""
        # Set product stock to low
        product.sizes = {'M': 5}
        product.save()
        
        url = reverse('inventory:list')
        response = admin_client.get(url, {'stock': 'low'})
        assert response.status_code == 200


@pytest.mark.django_db
class TestInventoryDetail:
    """Test inventory detail view."""
    
    def test_inventory_detail_requires_admin(self, admin_client, product):
        """Test that inventory detail requires admin access."""
        url = reverse('inventory:detail', args=[product.id])
        response = admin_client.get(url)
        assert response.status_code == 200
    
    def test_inventory_detail_rejects_staff(self, staff_client, product):
        """Test that staff users cannot access inventory detail."""
        url = reverse('inventory:detail', args=[product.id])
        response = staff_client.get(url)
        assert response.status_code == 302
    
    def test_inventory_detail_shows_product_info(self, admin_client, product):
        """Test that detail view shows product information."""
        url = reverse('inventory:detail', args=[product.id])
        response = admin_client.get(url)
        assert response.status_code == 200
        assert product.name.encode() in response.content
    
    def test_inventory_detail_shows_stock_history(self, admin_client, product, admin_user):
        """Test that detail view shows stock movement history."""
        # Create a stock movement
        StockMovement.objects.create(
            product=product,
            size='M',
            movement_type='adjustment',
            quantity=10,
            quantity_before=20,
            quantity_after=30,
            user=admin_user,
        )
        
        url = reverse('inventory:detail', args=[product.id])
        response = admin_client.get(url)
        assert response.status_code == 200
        assert b'Stock Movement History' in response.content


@pytest.mark.django_db
class TestInventoryAdjust:
    """Test stock adjustment view."""
    
    def test_inventory_adjust_requires_admin(self, admin_client, product):
        """Test that stock adjustment requires admin access."""
        url = reverse('inventory:adjust')
        response = admin_client.get(url)
        assert response.status_code == 200
    
    def test_inventory_adjust_rejects_staff(self, staff_client):
        """Test that staff users cannot adjust stock."""
        url = reverse('inventory:adjust')
        response = staff_client.get(url)
        assert response.status_code == 302
    
    def test_inventory_adjust_post(self, admin_client, product, admin_user):
        """Test POST request to adjust stock."""
        initial_stock = product.get_stock_for_size('M')
        
        url = reverse('inventory:adjust')
        data = {
            'product': product.id,
            'size': 'M',
            'quantity': 10,
            'movement_type': 'adjustment',
            'reason': 'inventory_check',
            'notes': 'Test adjustment',
        }
        response = admin_client.post(url, data)
        
        assert response.status_code == 302  # Redirect after success
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == initial_stock + 10
        
        # Check that stock movement was created
        movement = StockMovement.objects.filter(product=product, size='M').latest('created_at')
        assert movement.quantity == 10
    
    def test_inventory_adjust_ajax(self, admin_client, product):
        """Test AJAX stock adjustment."""
        initial_stock = product.get_stock_for_size('M')
        
        url = reverse('inventory:adjust_ajax')
        data = {
            'product_id': product.id,
            'size': 'M',
            'quantity': 15,
            'movement_type': 'restock',
            'reason': 'received_shipment',
        }
        response = admin_client.post(
            url,
            data=json.dumps(data),
            content_type='application/json',
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        assert response.status_code == 200
        result = json.loads(response.content)
        assert result['success'] is True
        assert result['stock_after'] == initial_stock + 15


@pytest.mark.django_db
class TestInventoryAlerts:
    """Test inventory alerts view."""
    
    def test_inventory_alerts_requires_admin(self, admin_client):
        """Test that alerts view requires admin access."""
        url = reverse('inventory:alerts')
        response = admin_client.get(url)
        assert response.status_code == 200
    
    def test_inventory_alerts_rejects_staff(self, staff_client):
        """Test that staff users cannot view alerts."""
        url = reverse('inventory:alerts')
        response = staff_client.get(url)
        assert response.status_code == 302
    
    def test_inventory_alerts_shows_active_alerts(self, admin_client, product):
        """Test that alerts view shows active alerts."""
        InventoryAlert.objects.create(
            product=product,
            size='M',
            alert_type='low_stock',
            severity='warning',
            status='active',
            current_stock=5,
            threshold=10,
            message='Low stock alert',
        )
        
        url = reverse('inventory:alerts')
        response = admin_client.get(url)
        assert response.status_code == 200
        assert product.name.encode() in response.content
    
    def test_resolve_alert(self, admin_client, product, admin_user):
        """Test resolving an alert."""
        alert = InventoryAlert.objects.create(
            product=product,
            alert_type='low_stock',
            status='active',
            current_stock=5,
            threshold=10,
            message='Low stock alert',
        )
        
        url = reverse('inventory:alert_resolve', args=[alert.id])
        response = admin_client.post(url)
        
        assert response.status_code == 302  # Redirect
        alert.refresh_from_db()
        assert alert.status == 'resolved'
        assert alert.resolved_by == admin_user


@pytest.mark.django_db
class TestInventorySettings:
    """Test inventory settings view."""
    
    def test_inventory_settings_requires_admin(self, admin_client):
        """Test that settings view requires admin access."""
        url = reverse('inventory:settings')
        response = admin_client.get(url)
        assert response.status_code == 200
    
    def test_inventory_settings_rejects_staff(self, staff_client):
        """Test that staff users cannot access settings."""
        url = reverse('inventory:settings')
        response = staff_client.get(url)
        assert response.status_code == 302
    
    def test_update_inventory_settings(self, admin_client):
        """Test updating inventory settings."""
        url = reverse('inventory:settings')
        data = {
            'low_stock_threshold': 15,
            'critical_stock_threshold': 7,
            'enable_low_stock_alerts': True,
            'auto_reorder_enabled': False,
            'default_reorder_quantity': 100,
        }
        response = admin_client.post(url, data)
        
        assert response.status_code == 302  # Redirect after success
        settings = InventorySettings.get_settings()
        assert settings.low_stock_threshold == 15
        assert settings.critical_stock_threshold == 7


@pytest.mark.django_db
class TestInventorySummary:
    """Test inventory summary API."""
    
    def test_inventory_summary_requires_admin(self, admin_client, product):
        """Test that summary API requires admin access."""
        url = reverse('inventory:summary')
        response = admin_client.get(url)
        assert response.status_code == 200
        
        data = json.loads(response.content)
        assert 'total_products' in data
        assert 'products_low_stock' in data
    
    def test_inventory_summary_rejects_staff(self, staff_client):
        """Test that staff users cannot access summary."""
        url = reverse('inventory:summary')
        response = staff_client.get(url)
        assert response.status_code == 302

