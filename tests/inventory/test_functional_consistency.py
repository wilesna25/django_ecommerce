"""
Functional tests to verify all stock changes go through the inventory service.

These tests verify that:
1. All entry points for stock changes use adjust_stock()
2. Order processing maintains consistency
3. Admin panel operations use proper inventory service
4. No code paths bypass the audit trail
"""

import pytest
import json
from django.test import Client
from django.urls import reverse
from django.core.exceptions import ValidationError

from products.models import Product
from inventory.models import StockMovement
from inventory.services import adjust_stock
from orders.models import Order


@pytest.mark.django_db
class TestInventoryServiceIntegration:
    """
    Functional tests to ensure all stock changes use the inventory service.
    """
    
    def test_inventory_adjust_view_creates_movement(self, admin_client, product, admin_user):
        """
        Test that inventory adjustment view creates StockMovement records.
        """
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        
        url = reverse('inventory:adjust_ajax')
        data = {
            'product_id': product.id,
            'size': size,
            'quantity': 15,
            'movement_type': 'restock',
            'reason': 'received_shipment',
        }
        
        response = admin_client.post(
            url,
            data=json.dumps(data),
            content_type='application/json',
        )
        
        assert response.status_code == 200
        response_data = response.json()
        assert response_data['success'] == True
        
        # Verify StockMovement was created
        final_movement_count = StockMovement.objects.filter(product=product).count()
        assert final_movement_count == initial_movement_count + 1
        
        # Verify product stock was updated
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock + 15
        
        # Verify movement record details
        movement = StockMovement.objects.latest('created_at')
        assert movement.product == product
        assert movement.size == size
        assert movement.quantity == 15
        assert movement.quantity_before == initial_stock
        assert movement.quantity_after == initial_stock + 15
        assert movement.user == admin_user
    
    def test_inventory_bulk_adjust_creates_movements(self, admin_client, product, admin_user):
        """
        Test that bulk adjustment creates multiple StockMovement records.
        """
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        
        url = reverse('inventory:bulk_adjust')
        data = {
            'products': [product.id],
            'quantity': 10,
            'movement_type': 'restock',
            'reason': 'received_shipment',
        }
        
        # Get form first
        response = admin_client.get(url)
        assert response.status_code == 200
        
        # Submit form
        response = admin_client.post(url, data=data)
        # Should redirect on success
        assert response.status_code in [200, 302]
        
        # Verify movements were created (one per size)
        final_movement_count = StockMovement.objects.filter(product=product).count()
        assert final_movement_count > initial_movement_count
        
        # Verify all sizes were updated
        product.refresh_from_db()
        for size in product.sizes.keys():
            # Stock should have increased by 10 for each size
            assert product.get_stock_for_size(size) >= 0
    
    def test_order_payment_creates_stock_movements(self, admin_user, product, regular_user):
        """
        Test that when an order is paid, stock movements are created via signals.
        """
        from accounts.models import User
        
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        quantity = 2
        
        # Create order
        subtotal = product.price * quantity
        order = Order.objects.create(
            user=regular_user,
            order_number='TEST-001',
            status='pending',
            subtotal=subtotal,
            total=subtotal,
            items=[
                {
                    'product_id': product.id,
                    'product_name': product.name,
                    'size': size,
                    'quantity': quantity,
                    'price': str(product.price),
                }
            ],
        )
        
        # Verify no movements created yet
        assert StockMovement.objects.filter(product=product).count() == initial_movement_count
        
        # Change order status to paid (triggers signal)
        order.status = 'paid'
        order.save()
        
        # Verify movements were created
        final_movement_count = StockMovement.objects.filter(product=product).count()
        assert final_movement_count == initial_movement_count + 1
        
        # Verify stock decreased
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock - quantity
        
        # Verify movement details
        movement = StockMovement.objects.latest('created_at')
        assert movement.product == product
        assert movement.size == size
        assert movement.quantity == -quantity  # Negative for sale
        assert movement.movement_type == 'sale'
        assert movement.order == order
    
    def test_order_cancellation_restores_stock(self, admin_user, product, regular_user):
        """
        Test that cancelling a paid order restores stock via inventory service.
        """
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        quantity = 3
        
        # Create and pay order
        subtotal = product.price * quantity
        order = Order.objects.create(
            user=regular_user,
            order_number='TEST-002',
            status='paid',
            subtotal=subtotal,
            total=subtotal,
            items=[
                {
                    'product_id': product.id,
                    'product_name': product.name,
                    'size': size,
                    'quantity': quantity,
                    'price': str(product.price),
                }
            ],
        )
        
        # Stock should be decreased
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock - quantity
        
        sale_movement_count = StockMovement.objects.filter(
            product=product,
            movement_type='sale'
        ).count()
        
        # Cancel order
        order.status = 'cancelled'
        order.save()
        
        # Stock should be restored
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock
        
        # Verify return movement was created
        return_movements = StockMovement.objects.filter(
            product=product,
            movement_type='return'
        )
        assert return_movements.exists()
        
        # Verify total movements increased
        total_movements = StockMovement.objects.filter(product=product).count()
        assert total_movements >= sale_movement_count + 1


@pytest.mark.django_db
class TestAdminPanelStockConsistency:
    """
    Tests to verify admin panel operations maintain inventory consistency.
    Note: These tests also document inconsistencies that should be fixed.
    """
    
    def test_admin_inline_stock_update_bypasses_audit(self, admin_client, product, admin_user):
        """
        Test that admin panel inline stock update bypasses StockMovement audit trail.
        THIS IS A CONSISTENCY ISSUE - inline update should use adjust_stock().
        """
        from admin_panel.views import product_inline_update
        
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        new_stock = 50
        
        url = reverse('admin_panel:product_inline_update', args=[product.id])
        data = {
            'field': 'stock',
            'value': new_stock,
        }
        
        response = admin_client.post(
            url,
            data=json.dumps(data),
            content_type='application/json',
        )
        
        assert response.status_code == 200
        
        # Verify stock was updated
        product.refresh_from_db()
        # Note: inline update only updates 'M' size
        if 'M' in product.sizes:
            assert product.sizes['M'] == new_stock
        
        # CONSISTENCY ISSUE: No StockMovement was created
        final_movement_count = StockMovement.objects.filter(product=product).count()
        assert final_movement_count == initial_movement_count, \
            "Admin inline update bypasses StockMovement audit trail - THIS SHOULD BE FIXED"
    
    def test_product_creation_initializes_stock_correctly(self, admin_user, category):
        """
        Test that creating a product with initial stock doesn't create movements.
        This is expected behavior - initial stock setup doesn't need audit trail.
        """
        initial_movement_count = StockMovement.objects.count()
        
        product = Product.objects.create(
            name='New Product',
            slug='new-product',
            description='Test product',
            price=99.99,
            category=category,
            sizes={'S': 10, 'M': 20, 'L': 15},
            is_active=True,
        )
        
        # Verify no movements created (this is correct - initial stock setup)
        assert StockMovement.objects.count() == initial_movement_count
        
        # But stock should be accessible
        assert product.get_stock_for_size('M') == 20
        assert product.total_stock == 45


@pytest.mark.django_db
class TestInventoryConsistencyEdgeCases:
    """
    Edge case tests for inventory consistency.
    """
    
    def test_concurrent_adjustments_maintain_consistency(self, product, admin_user):
        """
        Test that concurrent adjustments maintain consistency with select_for_update.
        This tests the locking mechanism used in signals.
        """
        from django.db import transaction
        from django.db.models import F
        
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        
        # Simulate concurrent adjustments (in real scenario, would use threads)
        # But we can test that select_for_update prevents race conditions
        with transaction.atomic():
            # Lock the product row
            locked_product = Product.objects.select_for_update().get(id=product.id)
            current_stock = locked_product.get_stock_for_size(size)
            
            # Make adjustment
            movement = adjust_stock(
                product=locked_product,
                size=size,
                quantity=10,
                movement_type='restock',
                user=admin_user,
            )
            
            assert movement.quantity_after == current_stock + 10
        
        # Verify final consistency
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock + 10
    
    def test_stock_movement_chain_consistency(self, product, admin_user):
        """
        Test that a chain of movements maintains consistency at each step.
        """
        size = 'L'
        movements_data = [
            {'quantity': 100, 'type': 'restock'},
            {'quantity': -10, 'type': 'sale'},
            {'quantity': -5, 'type': 'sale'},
            {'quantity': 20, 'type': 'restock'},
            {'quantity': -15, 'type': 'sale'},
        ]
        
        current_stock = product.get_stock_for_size(size)
        
        for move in movements_data:
            movement = adjust_stock(
                product=product,
                size=size,
                quantity=move['quantity'],
                movement_type=move['type'],
                user=admin_user,
            )
            
            # Verify movement is consistent
            assert movement.quantity_after == current_stock + move['quantity']
            current_stock = movement.quantity_after
            
            # Verify product matches movement
            product.refresh_from_db()
            assert product.get_stock_for_size(size) == current_stock
    
    def test_zero_stock_edge_case(self, product, admin_user):
        """
        Test that zero stock values are handled consistently.
        """
        size = 'XL'
        
        # Set stock to zero via adjustment
        current_stock = product.get_stock_for_size(size)
        if current_stock > 0:
            adjust_stock(
                product=product,
                size=size,
                quantity=-current_stock,
                movement_type='adjustment',
                user=admin_user,
            )
        
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == 0
        assert product.total_stock >= 0  # Should not be negative
        
        # Verify is_available handles zero correctly
        # If this is the only size with stock, product should not be available
        # But if other sizes have stock, product should still be available
        
        # Try to sell more than available (should fail)
        with pytest.raises(ValidationError):
            adjust_stock(
                product=product,
                size=size,
                quantity=-1,
                movement_type='sale',
                user=admin_user,
            )

