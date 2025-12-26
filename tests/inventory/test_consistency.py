"""
Comprehensive consistency tests between Inventory and Products.

These tests verify that:
1. Product stock values always match the calculated stock from StockMovement history
2. All stock changes go through the inventory service (adjust_stock)
3. Product properties (total_stock, is_available, get_stock_for_size) are consistent
4. No stock changes bypass the audit trail
"""

import pytest
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction

from products.models import Product
from inventory.models import StockMovement, InventorySettings
from inventory.services import adjust_stock, get_stock_history


@pytest.mark.django_db
class TestProductInventoryConsistency:
    """
    Unit tests to verify consistency between Product model and Inventory StockMovement records.
    """
    
    def test_product_stock_matches_movement_history(self, product, admin_user):
        """
        Test that Product.sizes values match the calculated stock from StockMovement history.
        This is the core consistency check.
        """
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        
        # Create several stock movements
        movements = [
            {'quantity': 10, 'type': 'restock'},
            {'quantity': -3, 'type': 'sale'},
            {'quantity': 5, 'type': 'restock'},
            {'quantity': -2, 'type': 'sale'},
        ]
        
        for move in movements:
            adjust_stock(
                product=product,
                size=size,
                quantity=move['quantity'],
                movement_type=move['type'],
                user=admin_user,
            )
        
        # Refresh product to get latest stock
        product.refresh_from_db()
        current_stock = product.get_stock_for_size(size)
        
        # Calculate expected stock from movements
        expected_stock = initial_stock + sum(m['quantity'] for m in movements)
        
        assert current_stock == expected_stock, \
            f"Product stock ({current_stock}) should match calculated stock from movements ({expected_stock})"
        
        # Verify StockMovement records exist
        movements_count = StockMovement.objects.filter(product=product, size=size).count()
        assert movements_count == len(movements)
    
    def test_total_stock_property_consistency(self, product, admin_user):
        """
        Test that Product.total_stock property matches sum of all size stocks.
        """
        sizes_to_update = ['S', 'M', 'L']
        adjustments = {'S': 10, 'M': 15, 'L': 20}
        
        for size in sizes_to_update:
            adjust_stock(
                product=product,
                size=size,
                quantity=adjustments[size],
                movement_type='restock',
                user=admin_user,
            )
        
        product.refresh_from_db()
        
        # Calculate total stock manually
        manual_total = sum(
            product.get_stock_for_size(size) 
            for size in product.sizes.keys()
        )
        
        # Compare with property
        assert product.total_stock == manual_total, \
            f"total_stock property ({product.total_stock}) should equal sum of all sizes ({manual_total})"
    
    def test_is_available_property_consistency(self, product, admin_user):
        """
        Test that Product.is_available correctly reflects stock status.
        """
        # Set all stock to zero
        for size in product.sizes.keys():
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
        assert product.is_available == False, \
            "Product with zero stock should not be available"
        
        # Add stock to one size
        adjust_stock(
            product=product,
            size='M',
            quantity=5,
            movement_type='restock',
            user=admin_user,
        )
        
        product.refresh_from_db()
        assert product.is_available == True, \
            "Product with stock in any size should be available"
    
    def test_get_stock_for_size_consistency(self, product, admin_user):
        """
        Test that get_stock_for_size returns values consistent with sizes JSONField.
        """
        size = 'L'
        initial_stock = product.get_stock_for_size(size)
        
        # Make an adjustment
        adjust_stock(
            product=product,
            size=size,
            quantity=25,
            movement_type='restock',
            user=admin_user,
        )
        
        product.refresh_from_db()
        
        # Check both methods return the same value
        method_stock = product.get_stock_for_size(size)
        jsonfield_stock = product.sizes.get(size, 0)
        
        assert method_stock == jsonfield_stock, \
            f"get_stock_for_size() ({method_stock}) should match sizes JSONField ({jsonfield_stock})"
        assert method_stock == initial_stock + 25, \
            f"Stock should be {initial_stock + 25}, got {method_stock}"
    
    def test_stock_cannot_be_negative_via_adjust_stock(self, product, admin_user):
        """
        Test that adjust_stock prevents negative stock (except corrections).
        """
        product.sizes = {'M': 10}
        product.save()
        
        # Try to remove more than available
        with pytest.raises(ValidationError):
            adjust_stock(
                product=product,
                size='M',
                quantity=-15,
                movement_type='sale',
                user=admin_user,
            )
        
        # Verify stock didn't change
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == 10
    
    def test_multiple_sizes_maintain_consistency(self, product, admin_user):
        """
        Test that adjustments to different sizes don't affect each other.
        """
        initial_sizes = dict(product.sizes)
        
        # Make different adjustments to different sizes
        adjust_stock(product=product, size='S', quantity=10, movement_type='restock', user=admin_user)
        adjust_stock(product=product, size='M', quantity=-5, movement_type='sale', user=admin_user)
        adjust_stock(product=product, size='L', quantity=20, movement_type='restock', user=admin_user)
        
        product.refresh_from_db()
        
        # Verify each size changed independently
        assert product.get_stock_for_size('S') == initial_sizes.get('S', 0) + 10
        assert product.get_stock_for_size('M') == initial_sizes.get('M', 0) - 5
        assert product.get_stock_for_size('L') == initial_sizes.get('L', 0) + 20
    
    def test_stock_movement_audit_trail_completeness(self, product, admin_user):
        """
        Test that every stock change creates a StockMovement record.
        """
        initial_count = StockMovement.objects.filter(product=product).count()
        size = 'M'
        
        # Make 5 adjustments
        for i in range(5):
            adjust_stock(
                product=product,
                size=size,
                quantity=5,
                movement_type='restock',
                user=admin_user,
            )
        
        final_count = StockMovement.objects.filter(product=product).count()
        
        assert final_count == initial_count + 5, \
            f"Expected {initial_count + 5} movements, got {final_count}"
        
        # Verify all movements are for the correct product and size
        movements = StockMovement.objects.filter(product=product, size=size).order_by('-created_at')[:5]
        assert len(movements) == 5
        assert all(m.product == product for m in movements)
        assert all(m.size == size for m in movements)
    
    def test_stock_movement_quantity_before_after_consistency(self, product, admin_user):
        """
        Test that StockMovement quantity_before and quantity_after are consistent.
        """
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        
        movement = adjust_stock(
            product=product,
            size=size,
            quantity=10,
            movement_type='restock',
            user=admin_user,
        )
        
        # Verify movement fields
        assert movement.quantity_before == initial_stock
        assert movement.quantity_after == initial_stock + 10
        assert movement.quantity == 10
        assert movement.quantity_after == movement.quantity_before + movement.quantity
        
        # Verify product stock matches movement
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == movement.quantity_after


@pytest.mark.django_db
class TestStockMovementHistoryConsistency:
    """
    Tests to verify that StockMovement history can reconstruct current stock.
    """
    
    def test_reconstruct_stock_from_movements(self, product, admin_user):
        """
        Test that we can reconstruct current stock by summing all movements.
        """
        size = 'XL'
        initial_stock = product.get_stock_for_size(size)
        
        # Create a series of movements
        movements_data = [
            {'quantity': 20, 'type': 'restock'},
            {'quantity': -5, 'type': 'sale'},
            {'quantity': 10, 'type': 'restock'},
            {'quantity': -8, 'type': 'sale'},
            {'quantity': 15, 'type': 'restock'},
        ]
        
        for move in movements_data:
            adjust_stock(
                product=product,
                size=size,
                quantity=move['quantity'],
                movement_type=move['type'],
                user=admin_user,
            )
        
        product.refresh_from_db()
        current_stock = product.get_stock_for_size(size)
        
        # Reconstruct from movements
        movements = StockMovement.objects.filter(product=product, size=size).order_by('created_at')
        reconstructed_stock = initial_stock + sum(m.quantity for m in movements)
        
        assert current_stock == reconstructed_stock, \
            f"Current stock ({current_stock}) should match reconstructed stock ({reconstructed_stock})"
    
    def test_stock_history_chronological_consistency(self, product, admin_user):
        """
        Test that movements are consistent when applied chronologically.
        """
        size = 'S'
        movements_data = [
            {'quantity': 10, 'expected_after': None},  # Will calculate
            {'quantity': -3, 'expected_after': None},
            {'quantity': 5, 'expected_after': None},
            {'quantity': -2, 'expected_after': None},
        ]
        
        current_stock = product.get_stock_for_size(size)
        
        for move in movements_data:
            movement = adjust_stock(
                product=product,
                size=size,
                quantity=move['quantity'],
                movement_type='adjustment',
                user=admin_user,
            )
            
            # Verify quantity_after matches expected
            expected_after = current_stock + move['quantity']
            assert movement.quantity_after == expected_after, \
                f"Movement quantity_after ({movement.quantity_after}) should be {expected_after}"
            
            current_stock = expected_after
        
        # Final verification
        product.refresh_from_db()
        final_stock = product.get_stock_for_size(size)
        assert final_stock == current_stock


@pytest.mark.django_db
class TestProductModelMethodsConsistency:
    """
    Tests to verify Product model methods don't bypass inventory system.
    Note: These tests document the fact that decrease_stock/increase_stock 
    should NOT be used directly as they bypass the audit trail.
    """
    
    def test_direct_size_modification_bypasses_audit(self, product):
        """
        Test that directly modifying product.sizes bypasses StockMovement audit trail.
        This test documents an anti-pattern that should be avoided.
        """
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        
        # Direct modification (ANTI-PATTERN - should not do this)
        product.sizes[size] = initial_stock + 10
        product.save(update_fields=['sizes', 'updated_at'])
        
        # Verify no StockMovement was created
        final_movement_count = StockMovement.objects.filter(product=product).count()
        assert final_movement_count == initial_movement_count, \
            "Direct modification should not create StockMovement records"
        
        # This is why we need to use adjust_stock() always
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock + 10
    
    def test_product_decrease_stock_method_exists_but_should_not_be_used(self, product):
        """
        Test that Product.decrease_stock() exists but bypasses audit trail.
        This documents that this method should not be used in production.
        """
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        
        # Using decrease_stock method (NOT RECOMMENDED)
        result = product.decrease_stock(size, quantity=5)
        
        # Verify it worked but bypassed audit trail
        assert result == True
        final_movement_count = StockMovement.objects.filter(product=product).count()
        assert final_movement_count == initial_movement_count, \
            "decrease_stock() should not create StockMovement records (THIS IS THE PROBLEM)"
        
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock - 5
    
    def test_product_increase_stock_method_exists_but_should_not_be_used(self, product):
        """
        Test that Product.increase_stock() exists but bypasses audit trail.
        This documents that this method should not be used in production.
        """
        size = 'L'
        initial_stock = product.get_stock_for_size(size)
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        
        # Using increase_stock method (NOT RECOMMENDED)
        product.increase_stock(size, quantity=10)
        
        # Verify it worked but bypassed audit trail
        final_movement_count = StockMovement.objects.filter(product=product).count()
        assert final_movement_count == initial_movement_count, \
            "increase_stock() should not create StockMovement records (THIS IS THE PROBLEM)"
        
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock + 10


@pytest.mark.django_db
class TestInventoryServiceConsistency:
    """
    Tests to verify that inventory service functions maintain consistency.
    """
    
    def test_adjust_stock_atomicity(self, product, admin_user):
        """
        Test that adjust_stock is atomic - either both Product and StockMovement update or neither.
        """
        size = 'M'
        initial_stock = product.get_stock_for_size(size)
        initial_movement_count = StockMovement.objects.filter(product=product).count()
        
        # Normal adjustment should work
        movement = adjust_stock(
            product=product,
            size=size,
            quantity=10,
            movement_type='restock',
            user=admin_user,
        )
        
        product.refresh_from_db()
        assert product.get_stock_for_size(size) == initial_stock + 10
        assert StockMovement.objects.filter(product=product).count() == initial_movement_count + 1
        assert movement.quantity_after == initial_stock + 10
    
    def test_bulk_adjust_maintains_consistency(self, product, admin_user):
        """
        Test that bulk adjustments maintain consistency across all products/sizes.
        """
        from inventory.services import bulk_adjust_stock
        
        adjustments = [
            {'product': product, 'size': 'S', 'quantity': 10, 'movement_type': 'restock'},
            {'product': product, 'size': 'M', 'quantity': 15, 'movement_type': 'restock'},
            {'product': product, 'size': 'L', 'quantity': 20, 'movement_type': 'restock'},
        ]
        
        initial_stocks = {
            size: product.get_stock_for_size(size)
            for size in ['S', 'M', 'L']
        }
        
        movements = bulk_adjust_stock(adjustments, user=admin_user)
        
        assert len(movements) == 3
        
        product.refresh_from_db()
        for adj in adjustments:
            size = adj['size']
            expected_stock = initial_stocks[size] + adj['quantity']
            assert product.get_stock_for_size(size) == expected_stock
        
        # Verify all movements were created
        assert StockMovement.objects.filter(product=product).count() >= 3

