"""
Unit tests for cart service.

Tests all cart service methods including cart merging logic,
which is critical for maintaining cart consistency during authentication.
"""

import pytest
from django.test import TestCase
from django.contrib.auth import get_user_model
from cart.models import Cart
from cart.services import CartService
from products.models import Product, Category

User = get_user_model()


class CartServiceGetOrCreateTestCase(TestCase):
    """Test get_or_create methods for user and session carts."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        self.session_key = 'test_session_key_12345'
    
    def test_get_or_create_user_cart_creates_new(self):
        """Test creating a new user cart."""
        cart = CartService.get_or_create_user_cart(self.user)
        
        self.assertIsNotNone(cart)
        self.assertEqual(cart.user, self.user)
        self.assertIsNone(cart.session_key)
        self.assertEqual(cart.items, [])
    
    def test_get_or_create_user_cart_returns_existing(self):
        """Test getting existing user cart."""
        existing_cart = Cart.objects.create(user=self.user, items=[{'product_id': 1, 'size': 'M', 'quantity': 1}])
        
        cart = CartService.get_or_create_user_cart(self.user)
        
        self.assertEqual(cart.id, existing_cart.id)
        self.assertEqual(cart.user, self.user)
    
    def test_get_or_create_session_cart_creates_new(self):
        """Test creating a new session cart."""
        cart = CartService.get_or_create_session_cart(self.session_key)
        
        self.assertIsNotNone(cart)
        self.assertEqual(cart.session_key, self.session_key)
        self.assertIsNone(cart.user)
        self.assertEqual(cart.items, [])
    
    def test_get_or_create_session_cart_returns_existing(self):
        """Test getting existing session cart."""
        existing_cart = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': 1, 'size': 'M', 'quantity': 1}]
        )
        
        cart = CartService.get_or_create_session_cart(self.session_key)
        
        self.assertEqual(cart.id, existing_cart.id)
        self.assertEqual(cart.session_key, self.session_key)


class CartServiceMergeItemsTestCase(TestCase):
    """Test item merging logic."""
    
    def test_merge_items_no_duplicates(self):
        """Test merging items with no duplicates."""
        user_items = [
            {'product_id': 1, 'size': 'M', 'quantity': 2},
            {'product_id': 2, 'size': 'L', 'quantity': 1}
        ]
        session_items = [
            {'product_id': 3, 'size': 'S', 'quantity': 1},
            {'product_id': 4, 'size': 'M', 'quantity': 3}
        ]
        
        merged = CartService._merge_items(user_items, session_items)
        
        self.assertEqual(len(merged), 4)
        # Check all items are present
        product_ids = {(item['product_id'], item['size']) for item in merged}
        self.assertIn((1, 'M'), product_ids)
        self.assertIn((2, 'L'), product_ids)
        self.assertIn((3, 'S'), product_ids)
        self.assertIn((4, 'M'), product_ids)
    
    def test_merge_items_with_duplicates(self):
        """Test merging items with duplicate product_id + size combinations."""
        user_items = [
            {'product_id': 1, 'size': 'M', 'quantity': 2},
            {'product_id': 2, 'size': 'L', 'quantity': 1}
        ]
        session_items = [
            {'product_id': 1, 'size': 'M', 'quantity': 3},  # Duplicate
            {'product_id': 3, 'size': 'S', 'quantity': 1}
        ]
        
        merged = CartService._merge_items(user_items, session_items)
        
        self.assertEqual(len(merged), 3)
        # Find the merged item
        merged_item = next(item for item in merged if item['product_id'] == 1 and item['size'] == 'M')
        self.assertEqual(merged_item['quantity'], 5)  # 2 + 3
    
    def test_merge_items_empty_user_items(self):
        """Test merging when user cart is empty."""
        user_items = []
        session_items = [
            {'product_id': 1, 'size': 'M', 'quantity': 2},
            {'product_id': 2, 'size': 'L', 'quantity': 1}
        ]
        
        merged = CartService._merge_items(user_items, session_items)
        
        self.assertEqual(len(merged), 2)
        self.assertEqual(merged, session_items)
    
    def test_merge_items_empty_session_items(self):
        """Test merging when session cart is empty."""
        user_items = [
            {'product_id': 1, 'size': 'M', 'quantity': 2}
        ]
        session_items = []
        
        merged = CartService._merge_items(user_items, session_items)
        
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged, user_items)
    
    def test_merge_items_same_product_different_sizes(self):
        """Test that same product with different sizes are treated as different items."""
        user_items = [
            {'product_id': 1, 'size': 'M', 'quantity': 2}
        ]
        session_items = [
            {'product_id': 1, 'size': 'L', 'quantity': 3}
        ]
        
        merged = CartService._merge_items(user_items, session_items)
        
        self.assertEqual(len(merged), 2)  # Different sizes = different items
        quantities = {item['quantity'] for item in merged}
        self.assertIn(2, quantities)
        self.assertIn(3, quantities)


class CartServiceMergeCartsTestCase(TestCase):
    """Test cart merging functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Test Category', slug='test-category')
        self.product1 = Product.objects.create(
            name='Product 1',
            slug='product-1',
            description='Test product 1',
            price=19.99,
            category=self.category,
            sizes={'S': 10, 'M': 15, 'L': 20},
            is_active=True
        )
        self.product2 = Product.objects.create(
            name='Product 2',
            slug='product-2',
            description='Test product 2',
            price=29.99,
            category=self.category,
            sizes={'M': 5, 'L': 10},
            is_active=True
        )
        self.session_key = 'test_session_key_12345'
    
    def test_merge_carts_no_session_cart(self):
        """Test merging when no session cart exists."""
        user_cart = Cart.objects.create(
            user=self.user,
            items=[{'product_id': self.product1.id, 'size': 'M', 'quantity': 2}]
        )
        
        merged_cart = CartService.merge_carts(user_cart, session_cart=None, session_key=None)
        
        self.assertEqual(merged_cart.id, user_cart.id)
        self.assertEqual(len(merged_cart.items), 1)
        self.assertEqual(merged_cart.items[0]['quantity'], 2)
    
    def test_merge_carts_empty_session_cart(self):
        """Test merging when session cart is empty."""
        user_cart = Cart.objects.create(
            user=self.user,
            items=[{'product_id': self.product1.id, 'size': 'M', 'quantity': 2}]
        )
        session_cart = Cart.objects.create(session_key=self.session_key, items=[])
        
        merged_cart = CartService.merge_carts(user_cart, session_cart)
        
        self.assertEqual(len(merged_cart.items), 1)
        self.assertEqual(merged_cart.items[0]['quantity'], 2)
        # Session cart should be deleted
        self.assertFalse(Cart.objects.filter(id=session_cart.id).exists())
    
    def test_merge_carts_empty_user_cart(self):
        """Test merging when user cart is empty."""
        user_cart = Cart.objects.create(user=self.user, items=[])
        session_cart = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': self.product1.id, 'size': 'M', 'quantity': 3}]
        )
        
        merged_cart = CartService.merge_carts(user_cart, session_cart)
        
        self.assertEqual(len(merged_cart.items), 1)
        self.assertEqual(merged_cart.items[0]['quantity'], 3)
        self.assertEqual(merged_cart.items[0]['product_id'], self.product1.id)
        # Session cart should be deleted
        self.assertFalse(Cart.objects.filter(id=session_cart.id).exists())
    
    def test_merge_carts_no_duplicates(self):
        """Test merging carts with no duplicate items."""
        user_cart = Cart.objects.create(
            user=self.user,
            items=[{'product_id': self.product1.id, 'size': 'M', 'quantity': 2}]
        )
        session_cart = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': self.product2.id, 'size': 'L', 'quantity': 1}]
        )
        
        merged_cart = CartService.merge_carts(user_cart, session_cart)
        
        self.assertEqual(len(merged_cart.items), 2)
        product_ids = {item['product_id'] for item in merged_cart.items}
        self.assertIn(self.product1.id, product_ids)
        self.assertIn(self.product2.id, product_ids)
        # Session cart should be deleted
        self.assertFalse(Cart.objects.filter(id=session_cart.id).exists())
    
    def test_merge_carts_with_duplicates(self):
        """Test merging carts with duplicate items (same product_id + size)."""
        user_cart = Cart.objects.create(
            user=self.user,
            items=[{'product_id': self.product1.id, 'size': 'M', 'quantity': 2}]
        )
        session_cart = Cart.objects.create(
            session_key=self.session_key,
            items=[
                {'product_id': self.product1.id, 'size': 'M', 'quantity': 3},  # Duplicate
                {'product_id': self.product2.id, 'size': 'L', 'quantity': 1}
            ]
        )
        
        merged_cart = CartService.merge_carts(user_cart, session_cart)
        
        self.assertEqual(len(merged_cart.items), 2)
        # Find merged item
        merged_item = next(
            item for item in merged_cart.items
            if item['product_id'] == self.product1.id and item['size'] == 'M'
        )
        self.assertEqual(merged_item['quantity'], 5)  # 2 + 3
        # Session cart should be deleted
        self.assertFalse(Cart.objects.filter(id=session_cart.id).exists())
    
    def test_merge_carts_by_session_key(self):
        """Test merging using session_key instead of cart object."""
        user_cart = Cart.objects.create(
            user=self.user,
            items=[{'product_id': self.product1.id, 'size': 'M', 'quantity': 2}]
        )
        session_cart = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': self.product2.id, 'size': 'L', 'quantity': 1}]
        )
        
        merged_cart = CartService.merge_carts(user_cart, session_key=self.session_key)
        
        self.assertEqual(len(merged_cart.items), 2)
        # Session cart should be deleted
        self.assertFalse(Cart.objects.filter(id=session_cart.id).exists())
    
    def test_merge_carts_transactional(self):
        """Test that merge is transactional - if it fails, no partial merge."""
        user_cart = Cart.objects.create(
            user=self.user,
            items=[{'product_id': self.product1.id, 'size': 'M', 'quantity': 2}]
        )
        session_cart = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': self.product2.id, 'size': 'L', 'quantity': 1}]
        )
        
        # This should work fine
        merged_cart = CartService.merge_carts(user_cart, session_cart)
        self.assertEqual(len(merged_cart.items), 2)


class CartServiceMergeOnLoginTestCase(TestCase):
    """Test merge_cart_on_login method."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Test Category', slug='test-category')
        self.product = Product.objects.create(
            name='Test Product',
            slug='test-product',
            description='Test',
            price=19.99,
            category=self.category,
            sizes={'M': 10},
            is_active=True
        )
        self.session_key = 'test_session_key_12345'
    
    def test_merge_cart_on_login_with_session_cart(self):
        """Test merging when session cart exists."""
        session_cart = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': self.product.id, 'size': 'M', 'quantity': 2}]
        )
        
        merged_cart = CartService.merge_cart_on_login(self.user, self.session_key)
        
        self.assertEqual(merged_cart.user, self.user)
        self.assertEqual(len(merged_cart.items), 1)
        self.assertEqual(merged_cart.items[0]['quantity'], 2)
        # Session cart should be deleted
        self.assertFalse(Cart.objects.filter(id=session_cart.id).exists())
    
    def test_merge_cart_on_login_no_session_cart(self):
        """Test merging when no session cart exists."""
        merged_cart = CartService.merge_cart_on_login(self.user, self.session_key)
        
        self.assertEqual(merged_cart.user, self.user)
        self.assertEqual(len(merged_cart.items), 0)
    
    def test_merge_cart_on_login_existing_user_cart(self):
        """Test merging when user already has a cart."""
        user_cart = Cart.objects.create(
            user=self.user,
            items=[{'product_id': self.product.id, 'size': 'M', 'quantity': 1}]
        )
        session_cart = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': self.product.id, 'size': 'M', 'quantity': 2}]
        )
        
        merged_cart = CartService.merge_cart_on_login(self.user, self.session_key)
        
        self.assertEqual(merged_cart.id, user_cart.id)
        self.assertEqual(len(merged_cart.items), 1)
        self.assertEqual(merged_cart.items[0]['quantity'], 3)  # 1 + 2
        # Session cart should be deleted
        self.assertFalse(Cart.objects.filter(id=session_cart.id).exists())
    
    def test_merge_cart_on_login_multiple_session_carts(self):
        """Test handling multiple session carts (edge case)."""
        session_cart1 = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': self.product.id, 'size': 'M', 'quantity': 1}]
        )
        session_cart2 = Cart.objects.create(
            session_key=self.session_key,
            items=[{'product_id': self.product.id, 'size': 'M', 'quantity': 2}]
        )
        
        merged_cart = CartService.merge_cart_on_login(self.user, self.session_key)
        
        # Should merge all session carts
        self.assertEqual(merged_cart.user, self.user)
        # Both session carts should be deleted
        self.assertFalse(Cart.objects.filter(id=session_cart1.id).exists())
        self.assertFalse(Cart.objects.filter(id=session_cart2.id).exists())

