"""
End-to-end tests for cart persistence across login/logout.

These tests simulate complete user workflows to ensure cart consistency
is maintained in all scenarios.
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from cart.models import Cart
from products.models import Product, Category

User = get_user_model()


class CartPersistenceE2ETestCase(TestCase):
    """
    End-to-end tests for cart persistence.
    
    Tests complete user journeys to ensure cart items are preserved
    across login/logout cycles.
    """
    
    def setUp(self):
        """Set up test data."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='user@example.com',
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
    
    def test_complete_workflow_logout_add_login_checkout(self):
        """
        Complete E2E test: Logout -> Add to cart -> Login -> Checkout
        
        This is the exact scenario described in the issue:
        - User is logged out
        - User adds products to cart
        - User logs in to checkout
        - Cart should still contain items
        """
        # Step 1: Ensure user is logged out
        self.client.logout()
        
        # Step 2: Create session (simulate browsing)
        session = self.client.session
        session.save()
        session_key = session.session_key
        self.assertIsNotNone(session_key)
        
        # Step 3: Add products to cart while logged out
        response1 = self.client.post(
            reverse('cart:add'),
            {
                'product_id': self.product1.id,
                'size': 'M',
                'quantity': 2
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertIn(response1.status_code, [200, 302])
        
        response2 = self.client.post(
            reverse('cart:add'),
            {
                'product_id': self.product2.id,
                'size': 'L',
                'quantity': 1
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertIn(response2.status_code, [200, 302])
        
        # Step 4: Verify items are in session cart
        session_cart = Cart.objects.get(session_key=session_key)
        self.assertEqual(len(session_cart.items), 2)
        self.assertEqual(session_cart.get_item_count(), 3)  # 2 + 1
        
        # Step 5: User tries to access checkout (should redirect to login)
        checkout_response = self.client.get(reverse('orders:checkout'))
        self.assertEqual(checkout_response.status_code, 302)  # Redirect to login
        self.assertIn('login', checkout_response.url.lower())
        
        # Step 6: User logs in
        login_response = self.client.post(
            reverse('accounts:login'),
            {
                'email': 'user@example.com',
                'password': 'testpass123'
            },
            follow=True  # Follow redirects
        )
        self.assertEqual(login_response.status_code, 200)
        
        # Step 7: Verify cart was merged (this is the critical test)
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(len(user_cart.items), 2, "Cart should contain 2 items after login")
        self.assertEqual(user_cart.get_item_count(), 3, "Cart should contain 3 total items after login")
        
        # Verify specific items
        product_ids = {item['product_id'] for item in user_cart.items}
        self.assertIn(self.product1.id, product_ids)
        self.assertIn(self.product2.id, product_ids)
        
        # Verify quantities
        item1 = next(item for item in user_cart.items if item['product_id'] == self.product1.id)
        item2 = next(item for item in user_cart.items if item['product_id'] == self.product2.id)
        self.assertEqual(item1['quantity'], 2)
        self.assertEqual(item2['quantity'], 1)
        
        # Step 8: Verify session cart was deleted
        self.assertFalse(
            Cart.objects.filter(session_key=session_key).exists(),
            "Session cart should be deleted after merge"
        )
        
        # Step 9: Verify cart total is correct
        expected_total = (19.99 * 2) + (29.99 * 1)
        actual_total = float(user_cart.get_total_price())
        self.assertAlmostEqual(actual_total, expected_total, places=2)
        
        # Step 10: User can now access checkout
        checkout_response_after_login = self.client.get(reverse('orders:checkout'))
        self.assertEqual(checkout_response_after_login.status_code, 200)
    
    def test_complete_workflow_multiple_sessions(self):
        """
        E2E test: User adds items in multiple sessions before logging in.
        """
        # User adds items while logged out (session 1)
        self.client.logout()
        session1 = self.client.session
        session1.save()
        
        self.client.post(reverse('cart:add'), {
            'product_id': self.product1.id,
            'size': 'M',
            'quantity': 1
        })
        
        # User logs in
        self.client.post(reverse('accounts:login'), {
            'email': 'user@example.com',
            'password': 'testpass123'
        })
        
        # Verify cart
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(len(user_cart.items), 1)
        
        # User adds more items while logged in
        self.client.post(reverse('cart:add'), {
            'product_id': self.product2.id,
            'size': 'L',
            'quantity': 2
        })
        
        # Verify all items are in user cart
        user_cart.refresh_from_db()
        self.assertEqual(len(user_cart.items), 2)
        self.assertEqual(user_cart.get_item_count(), 3)
    
    def test_cart_view_shows_merged_items(self):
        """
        E2E test: Verify cart view displays merged items correctly.
        """
        # User adds items while logged out
        self.client.logout()
        self.client.session.save()
        
        self.client.post(reverse('cart:add'), {
            'product_id': self.product1.id,
            'size': 'M',
            'quantity': 2
        })
        
        # User logs in
        self.client.post(reverse('accounts:login'), {
            'email': 'user@example.com',
            'password': 'testpass123'
        })
        
        # View cart page
        cart_response = self.client.get(reverse('cart:view'))
        self.assertEqual(cart_response.status_code, 200)
        
        # Verify context contains cart items
        self.assertIn('cart', cart_response.context)
        self.assertIn('cart_items', cart_response.context)
        self.assertEqual(len(cart_response.context['cart_items']), 1)
    
    def test_cart_count_in_header_after_login(self):
        """
        E2E test: Verify cart count in header updates correctly after login.
        """
        # User adds items while logged out
        self.client.logout()
        self.client.session.save()
        
        self.client.post(reverse('cart:add'), {
            'product_id': self.product1.id,
            'size': 'M',
            'quantity': 2
        })
        
        # Get home page before login (should show session cart count)
        home_before = self.client.get(reverse('products:list'))
        self.assertEqual(home_before.status_code, 200)
        
        # User logs in
        self.client.post(reverse('accounts:login'), {
            'email': 'user@example.com',
            'password': 'testpass123'
        })
        
        # Get home page after login (should show merged cart count)
        home_after = self.client.get(reverse('products:list'))
        self.assertEqual(home_after.status_code, 200)
        
        # Verify cart context is available
        self.assertIn('cart', home_after.context)
        self.assertEqual(home_after.context['cart'].get_item_count(), 2)
    
    def test_duplicate_items_merged_correctly(self):
        """
        E2E test: Verify duplicate items (same product + size) are merged correctly.
        """
        # User adds item while logged out
        self.client.logout()
        self.client.session.save()
        
        self.client.post(reverse('cart:add'), {
            'product_id': self.product1.id,
            'size': 'M',
            'quantity': 2
        })
        
        # User logs in
        self.client.post(reverse('accounts:login'), {
            'email': 'user@example.com',
            'password': 'testpass123'
        })
        
        # User adds same item again (now logged in)
        self.client.post(reverse('cart:add'), {
            'product_id': self.product1.id,
            'size': 'M',
            'quantity': 3
        })
        
        # Verify quantities were merged (2 + 3 = 5)
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(len(user_cart.items), 1)
        self.assertEqual(user_cart.items[0]['quantity'], 5)
    
    def test_different_sizes_same_product_not_merged(self):
        """
        E2E test: Verify same product with different sizes are NOT merged.
        """
        # User adds item with size M while logged out
        self.client.logout()
        self.client.session.save()
        
        self.client.post(reverse('cart:add'), {
            'product_id': self.product1.id,
            'size': 'M',
            'quantity': 2
        })
        
        # User logs in
        self.client.post(reverse('accounts:login'), {
            'email': 'user@example.com',
            'password': 'testpass123'
        })
        
        # User adds same product with different size
        self.client.post(reverse('cart:add'), {
            'product_id': self.product1.id,
            'size': 'L',
            'quantity': 1
        })
        
        # Verify two separate items exist
        user_cart = Cart.objects.get(user=self.user)
        self.assertEqual(len(user_cart.items), 2)
        
        # Verify sizes are different
        sizes = {item['size'] for item in user_cart.items}
        self.assertIn('M', sizes)
        self.assertIn('L', sizes)

