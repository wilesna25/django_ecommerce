"""
Integration tests for cart merging during login and signup.

These tests verify that cart items added while logged out are properly
merged into the user's cart when they log in or sign up.
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from cart.models import Cart
from products.models import Product, Category

User = get_user_model()


class LoginCartMergeIntegrationTestCase(TestCase):
    """Integration tests for cart merging during login."""
    
    def setUp(self):
        """Set up test data."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            display_name='Test User'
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
    
    def test_login_merges_session_cart(self):
        """Test that login merges session cart into user cart."""
        # Step 1: User is logged out, adds items to cart
        self.client.logout()
        
        # Ensure session exists
        session = self.client.session
        session.save()
        session_key = session.session_key
        
        # Add items to cart while logged out
        response = self.client.post(
            reverse('cart:add'),
            {
                'product_id': self.product1.id,
                'size': 'M',
                'quantity': 2
            }
        )
        self.assertEqual(response.status_code, 302 or 200)  # Redirect or JSON
        
        # Verify session cart has items
        session_cart = Cart.objects.get(session_key=session_key)
        self.assertEqual(len(session_cart.items), 1)
        self.assertEqual(session_cart.items[0]['product_id'], self.product1.id)
        
        # Step 2: User logs in
        response = self.client.post(
            reverse('accounts:login'),
            {
                'email': 'test@example.com',
                'password': 'testpass123'
            }
        )
        self.assertEqual(response.status_code, 302)  # Redirect after login
        
        # Step 3: Verify cart was merged
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(len(user_cart.items), 1)
        self.assertEqual(user_cart.items[0]['product_id'], self.product1.id)
        self.assertEqual(user_cart.items[0]['quantity'], 2)
        
        # Step 4: Verify session cart was deleted
        self.assertFalse(Cart.objects.filter(session_key=session_key).exists())
    
    def test_login_merges_multiple_items(self):
        """Test that login merges multiple items from session cart."""
        # User is logged out, adds multiple items
        self.client.logout()
        
        session = self.client.session
        session.save()
        session_key = session.session_key
        
        # Add multiple items
        self.client.post(
            reverse('cart:add'),
            {'product_id': self.product1.id, 'size': 'M', 'quantity': 1}
        )
        self.client.post(
            reverse('cart:add'),
            {'product_id': self.product2.id, 'size': 'L', 'quantity': 2}
        )
        
        # Verify session cart has items
        session_cart = Cart.objects.get(session_key=session_key)
        self.assertEqual(len(session_cart.items), 2)
        
        # User logs in
        self.client.post(
            reverse('accounts:login'),
            {'email': 'test@example.com', 'password': 'testpass123'}
        )
        
        # Verify all items were merged
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(len(user_cart.items), 2)
        product_ids = {item['product_id'] for item in user_cart.items}
        self.assertIn(self.product1.id, product_ids)
        self.assertIn(self.product2.id, product_ids)
    
    def test_login_merges_duplicate_items(self):
        """Test that login merges duplicate items (same product + size)."""
        # User is logged out, adds item
        self.client.logout()
        
        session = self.client.session
        session.save()
        session_key = session.session_key
        
        self.client.post(
            reverse('cart:add'),
            {'product_id': self.product1.id, 'size': 'M', 'quantity': 2}
        )
        
        # User already has same item in cart (if they were logged in before)
        # Or user logs in and then adds same item again
        self.client.post(
            reverse('accounts:login'),
            {'email': 'test@example.com', 'password': 'testpass123'}
        )
        
        # After login, add same item again (now logged in)
        self.client.post(
            reverse('cart:add'),
            {'product_id': self.product1.id, 'size': 'M', 'quantity': 3}
        )
        
        # Verify quantities were merged (2 + 3 = 5)
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(len(user_cart.items), 1)
        self.assertEqual(user_cart.items[0]['quantity'], 5)
    
    def test_login_with_existing_user_cart(self):
        """Test login when user already has items in cart."""
        # User logs in first and adds item
        self.client.force_login(self.user)
        self.client.post(
            reverse('cart:add'),
            {'product_id': self.product1.id, 'size': 'M', 'quantity': 1}
        )
        
        # User logs out
        self.client.logout()
        
        # User adds different item while logged out
        session = self.client.session
        session.save()
        session_key = session.session_key
        
        self.client.post(
            reverse('cart:add'),
            {'product_id': self.product2.id, 'size': 'L', 'quantity': 2}
        )
        
        # User logs in again
        self.client.post(
            reverse('accounts:login'),
            {'email': 'test@example.com', 'password': 'testpass123'}
        )
        
        # Verify both items are in cart
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(len(user_cart.items), 2)
        product_ids = {item['product_id'] for item in user_cart.items}
        self.assertIn(self.product1.id, product_ids)
        self.assertIn(self.product2.id, product_ids)


class SignupCartMergeIntegrationTestCase(TestCase):
    """Integration tests for cart merging during signup."""
    
    def setUp(self):
        """Set up test data."""
        self.client = Client()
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
    
    def test_signup_merges_session_cart(self):
        """Test that signup merges session cart into new user cart."""
        # User is logged out, adds items to cart
        self.client.logout()
        
        session = self.client.session
        session.save()
        session_key = session.session_key
        
        # Add items to cart while logged out
        self.client.post(
            reverse('cart:add'),
            {'product_id': self.product.id, 'size': 'M', 'quantity': 2}
        )
        
        # Verify session cart has items
        session_cart = Cart.objects.get(session_key=session_key)
        self.assertEqual(len(session_cart.items), 1)
        
        # User signs up
        response = self.client.post(
            reverse('accounts:signup'),
            {
                'email': 'newuser@example.com',
                'password1': 'securepass123',
                'password2': 'securepass123',
                'display_name': 'New User'
            }
        )
        self.assertEqual(response.status_code, 302)  # Redirect after signup
        
        # Verify user was created and logged in
        new_user = User.objects.get(email='newuser@example.com')
        self.assertTrue(new_user.is_authenticated)
        
        # Verify cart was merged
        user_cart = Cart.objects.get(user=new_user)
        self.assertEqual(len(user_cart.items), 1)
        self.assertEqual(user_cart.items[0]['product_id'], self.product.id)
        self.assertEqual(user_cart.items[0]['quantity'], 2)
        
        # Verify session cart was deleted
        self.assertFalse(Cart.objects.filter(session_key=session_key).exists())
    
    def test_signup_with_empty_session_cart(self):
        """Test signup when session cart is empty."""
        # User signs up without adding items
        response = self.client.post(
            reverse('accounts:signup'),
            {
                'email': 'newuser2@example.com',
                'password1': 'securepass123',
                'password2': 'securepass123',
                'display_name': 'New User 2'
            }
        )
        self.assertEqual(response.status_code, 302)
        
        # Verify user cart was created but is empty
        new_user = User.objects.get(email='newuser2@example.com')
        user_cart = Cart.objects.get(user=new_user)
        self.assertEqual(len(user_cart.items), 0)

