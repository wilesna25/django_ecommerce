"""
End-to-end tests for Inventory-Product consistency.

These tests verify complete workflows maintain consistency:
1. Order placement -> payment -> stock decrease -> consistency check
2. Order cancellation -> stock restoration -> consistency check
3. Inventory adjustment -> stock update -> consistency check
4. Multiple operations -> cumulative consistency check
"""

import pytest
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from products.models import Product, Category
from inventory.models import StockMovement, InventorySettings
from orders.models import Order

User = get_user_model()


@pytest.mark.django_db
class TestOrderToInventoryConsistencyE2E:
    """
    E2E tests for order workflow maintaining inventory consistency.
    """
    
    def test_complete_order_workflow_maintains_consistency(self, db):
        """
        E2E test: Complete order workflow (create -> pay -> cancel) maintains consistency.
        
        Steps:
        1. Create product with initial stock
        2. Create order
        3. Pay order (triggers stock decrease)
        4. Verify Product stock matches StockMovement audit trail
        5. Cancel order (triggers stock restoration)
        6. Verify Product stock matches StockMovement audit trail
        """
        # Setup
        client = Client()
        customer = User.objects.create_user(
            email='customer@test.com',
            password='testpass123',
            display_name='Customer',
            role='customer',
        )
        category = Category.objects.create(name='Test Category', slug='test-category')
        product = Product.objects.create(
            name='Test Product',
            slug='test-product',
            description='Test',
            price=Decimal('99.99'),
            category=category,
            sizes={'S': 50, 'M': 100, 'L': 75},
            is_active=True,
        )
        
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        quantity = 3
        
        # Step 1: Create order
        subtotal = product.price * quantity
        order = Order.objects.create(
            user=customer,
            order_number='E2E-001',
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
        
        # Verify no stock change yet
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock
        assert StockMovement.objects.filter(product=product).count() == initial_movement_count
        
        # Step 2: Pay order (triggers signal)
        order.status = 'paid'
        order.save()
        
        # Step 3: Verify stock decreased and movement created
        product.refresh_from_db()
        expected_stock_after_sale = initial_stock - quantity
        assert product.get_stock_for_size(size) == expected_stock_after_sale, \
            f"Stock should decrease by {quantity} after order payment"
        
        sale_movements = StockMovement.objects.filter(
            product=product,
            size=size,
            movement_type='sale'
        )
        assert sale_movements.exists(), "Sale movement should be created"
        sale_movement = sale_movements.latest('created_at')
        assert sale_movement.quantity == -quantity
        assert sale_movement.quantity_before == initial_stock
        assert sale_movement.quantity_after == expected_stock_after_sale
        assert sale_movement.order == order
        
        # Step 4: Verify consistency - reconstruct stock from movements
        movements = StockMovement.objects.filter(product=product, size=size).order_by('created_at')
        reconstructed_stock = initial_stock + sum(m.quantity for m in movements)
        assert product.get_stock_for_size(size) == reconstructed_stock, \
            "Product stock should match reconstructed stock from movements"
        
        # Step 5: Cancel order (triggers stock restoration)
        order.status = 'cancelled'
        order.save()
        
        # Step 6: Verify stock restored and return movement created
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock, \
            "Stock should be restored to initial value after cancellation"
        
        return_movements = StockMovement.objects.filter(
            product=product,
            size=size,
            movement_type='return'
        )
        assert return_movements.exists(), "Return movement should be created"
        return_movement = return_movements.latest('created_at')
        assert return_movement.quantity == quantity
        assert return_movement.quantity_before == expected_stock_after_sale
        assert return_movement.quantity_after == initial_stock
        
        # Final consistency check
        movements = StockMovement.objects.filter(product=product, size=size).order_by('created_at')
        final_reconstructed_stock = initial_stock + sum(m.quantity for m in movements)
        assert product.get_stock_for_size(size) == final_reconstructed_stock, \
            "Final stock should match reconstructed stock from all movements"
    
    def test_multiple_orders_maintain_consistency(self, db):
        """
        E2E test: Multiple orders maintain cumulative consistency.
        """
        customer = User.objects.create_user(
            email='customer@test.com',
            password='testpass123',
            display_name='Customer',
            role='customer',
        )
        category = Category.objects.create(name='Test Category', slug='test-category')
        product = Product.objects.create(
            name='Test Product',
            slug='test-product',
            description='Test',
            price=Decimal('99.99'),
            category=category,
            sizes={'M': 100},
            is_active=True,
        )
        
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        
        # Create and pay multiple orders
        orders_data = [
            {'quantity': 5, 'status': 'paid'},
            {'quantity': 3, 'status': 'paid'},
            {'quantity': 2, 'status': 'paid'},
        ]
        
        for order_data in orders_data:
            subtotal = product.price * order_data['quantity']
            order = Order.objects.create(
                user=customer,
                order_number=f'E2E-{order_data["quantity"]}',
                status='pending',
                subtotal=subtotal,
                total=subtotal,
                items=[
                    {
                        'product_id': product.id,
                        'product_name': product.name,
                        'size': size,
                        'quantity': order_data['quantity'],
                        'price': str(product.price),
                    }
                ],
            )
            order.status = order_data['status']
            order.save()
        
        # Verify final stock
        product.refresh_from_db()
        total_sold = sum(od['quantity'] for od in orders_data)
        expected_stock = initial_stock - total_sold
        assert product.get_stock_for_size(size) == expected_stock, \
            f"Stock should be {expected_stock}, got {product.get_stock_for_size(size)}"
        
        # Verify movements match
        movements = StockMovement.objects.filter(product=product, size=size, movement_type='sale')
        assert movements.count() == len(orders_data)
        
        # Verify consistency
        all_movements = StockMovement.objects.filter(product=product, size=size).order_by('created_at')
        reconstructed_stock = initial_stock + sum(m.quantity for m in all_movements)
        assert product.get_stock_for_size(size) == reconstructed_stock


@pytest.mark.django_db
class TestInventoryAdjustmentConsistencyE2E:
    """
    E2E tests for inventory adjustment workflows maintaining consistency.
    """
    
    def test_inventory_adjustment_via_ui_maintains_consistency(self, admin_client, product, admin_user):
        """
        E2E test: Inventory adjustment through UI maintains consistency.
        """
        size = 'L'
        initial_stock = product.get_stock_for_size(size)
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        
        # Make adjustment via AJAX endpoint
        url = reverse('inventory:adjust_ajax')
        import json
        data = {
            'product_id': product.id,
            'size': size,
            'quantity': 25,
            'movement_type': 'restock',
            'reason': 'received_shipment',
            'notes': 'E2E test restock',
        }
        
        response = admin_client.post(
            url,
            data=json.dumps(data),
            content_type='application/json',
        )
        
        assert response.status_code == 200
        response_data = response.json()
        assert response_data['success'] == True
        assert response_data['stock_after'] == initial_stock + 25
        
        # Verify product stock updated
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock + 25
        
        # Verify StockMovement created
        movements = StockMovement.objects.filter(product=product, size=size)
        assert movements.count() > initial_movement_count
        
        latest_movement = movements.latest('created_at')
        assert latest_movement.quantity == 25
        assert latest_movement.movement_type == 'restock'
        assert latest_movement.user == admin_user
        assert latest_movement.quantity_before == initial_stock
        assert latest_movement.quantity_after == initial_stock + 25
        
        # Verify consistency
        all_movements = StockMovement.objects.filter(product=product, size=size).order_by('created_at')
        reconstructed_stock = initial_stock + sum(m.quantity for m in all_movements)
        assert product.get_stock_for_size(size) == reconstructed_stock
    
    def test_multiple_adjustments_maintain_cumulative_consistency(self, admin_client, product, admin_user):
        """
        E2E test: Multiple adjustments maintain cumulative consistency.
        """
        size = 'S'
        initial_stock = product.get_stock_for_size(size)
        
        adjustments = [
            {'quantity': 10, 'type': 'restock'},
            {'quantity': -5, 'type': 'sale'},
            {'quantity': 15, 'type': 'restock'},
            {'quantity': -3, 'type': 'sale'},
        ]
        
        from inventory.services import adjust_stock
        
        for adj in adjustments:
            adjust_stock(
                product=product,
                size=size,
                quantity=adj['quantity'],
                movement_type=adj['type'],
                user=admin_user,
            )
        
        # Verify final stock
        product.refresh_from_db()
        total_change = sum(a['quantity'] for a in adjustments)
        expected_stock = initial_stock + total_change
        assert product.get_stock_for_size(size) == expected_stock
        
        # Verify movements match
        movements = StockMovement.objects.filter(product=product, size=size)
        assert movements.count() >= len(adjustments)
        
        # Verify consistency - can reconstruct from movements
        all_movements = StockMovement.objects.filter(product=product, size=size).order_by('created_at')
        reconstructed_stock = initial_stock + sum(m.quantity for m in all_movements)
        assert product.get_stock_for_size(size) == reconstructed_stock


@pytest.mark.django_db
class TestCompleteWorkflowConsistencyE2E:
    """
    E2E tests for complete workflows combining orders and inventory adjustments.
    """
    
    def test_mixed_operations_maintain_consistency(self, admin_client, db):
        """
        E2E test: Mixed operations (orders + adjustments) maintain consistency.
        """
        customer = User.objects.create_user(
            email='customer@test.com',
            password='testpass123',
            display_name='Customer',
            role='customer',
        )
        category = Category.objects.create(name='Test Category', slug='test-category')
        product = Product.objects.create(
            name='Test Product',
            slug='test-product',
            description='Test',
            price=Decimal('99.99'),
            category=category,
            sizes={'M': 100},
            is_active=True,
        )
        
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        
        from inventory.services import adjust_stock
        
        # Step 1: Restock via inventory service
        adjust_stock(
            product=product,
            size=size,
            quantity=50,
            movement_type='restock',
            user=None,
        )
        product.refresh_from_db()
        stock_after_restock = product.get_stock_for_size(size)
        assert stock_after_restock == initial_stock + 50
        
        # Step 2: Create and pay order
        subtotal = product.price * 10
        order = Order.objects.create(
            user=customer,
            order_number='MIXED-001',
            status='pending',
            subtotal=subtotal,
            total=subtotal,
            items=[
                {
                    'product_id': product.id,
                    'product_name': product.name,
                    'size': size,
                    'quantity': 10,
                    'price': str(product.price),
                }
            ],
        )
        order.status = 'paid'
        order.save()
        product.refresh_from_db()
        stock_after_sale = product.get_stock_for_size(size)
        assert stock_after_sale == stock_after_restock - 10
        
        # Step 3: Another adjustment
        adjust_stock(
            product=product,
            size=size,
            quantity=20,
            movement_type='restock',
            user=None,
        )
        product.refresh_from_db()
        final_stock = product.get_stock_for_size(size)
        assert final_stock == stock_after_sale + 20
        
        # Final consistency check - reconstruct from all movements
        all_movements = StockMovement.objects.filter(product=product, size=size).order_by('created_at')
        reconstructed_stock = initial_stock + sum(m.quantity for m in all_movements)
        assert product.get_stock_for_size(size) == reconstructed_stock, \
            f"Stock ({product.get_stock_for_size(size)}) should match reconstructed ({reconstructed_stock})"
    
    def test_product_properties_maintain_consistency(self, product, admin_user):
        """
        E2E test: Product properties (total_stock, is_available) maintain consistency.
        """
        from inventory.services import adjust_stock
        
        # Set up product with known stock
        initial_sizes = {'S': 10, 'M': 20, 'L': 15}
        product.sizes = initial_sizes
        product.save()
        
        # Verify initial properties
        assert product.total_stock == 45  # 10 + 20 + 15
        assert product.is_available == True
        
        # Make adjustments to different sizes
        adjust_stock(product=product, size='S', quantity=-10, movement_type='sale', user=admin_user)
        adjust_stock(product=product, size='M', quantity=5, movement_type='restock', user=admin_user)
        adjust_stock(product=product, size='L', quantity=-15, movement_type='sale', user=admin_user)
        
        product.refresh_from_db()
        
        # Verify properties updated correctly
        expected_total = 10 + 20 + 15 - 10 + 5 - 15  # = 25
        assert product.total_stock == expected_total
        
        # Product should still be available (M has stock: 20 + 5 = 25)
        assert product.is_available == True
        
        # Remove all stock from M
        adjust_stock(product=product, size='M', quantity=-25, movement_type='sale', user=admin_user)
        product.refresh_from_db()
        
        # Now all sizes should be 0
        assert product.get_stock_for_size('S') == 0
        assert product.get_stock_for_size('M') == 0
        assert product.get_stock_for_size('L') == 0
        assert product.total_stock == 0
        assert product.is_available == False
        
        # Verify consistency - properties match actual stock
        manual_total = sum(product.get_stock_for_size(s) for s in product.sizes.keys())
        assert product.total_stock == manual_total

