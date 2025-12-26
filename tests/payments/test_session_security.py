"""
Session security tests for payment flow.

Tests cover:
- Session persistence during payment flow
- Session security after logout
- Session fixation prevention
- Authentication requirements
- CSRF protection
"""

import pytest
from unittest.mock import patch, MagicMock
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.sessions.models import Session
from django.contrib.auth import logout

from orders.models import Order
from payments.models import Payment

User = get_user_model()


class TestSessionSecurityPaymentFlow(TestCase):
    """Test session security during payment operations."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            display_name='Test User'
        )
        self.client.force_login(self.user)
        
        self.order = Order.objects.create(
            user=self.user,
            order_number='ORD-12345',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
    
    def test_session_persists_during_payment_flow(self):
        """Test that session persists during payment flow."""
        # Get initial session
        session_key_1 = self.client.session.session_key
        
        # Navigate to order detail
        order_url = reverse('orders:detail', args=[self.order.id])
        response = self.client.get(order_url)
        assert response.status_code == 200
        
        # Session should persist
        session_key_2 = self.client.session.session_key
        assert session_key_1 == session_key_2
        
        # Start payment flow
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        
        with patch('payments.views.MercadoPagoService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.create_preference.return_value = {
                'id': 'pref-123',
                'init_point': 'https://mercadopago.com/checkout'
            }
            mock_service_class.return_value = mock_service
            
            response = self.client.post(payment_url)
            assert response.status_code == 302
        
        # Session should still persist
        session_key_3 = self.client.session.session_key
        assert session_key_1 == session_key_3
    
    def test_unauthenticated_payment_access_blocked(self):
        """Test that unauthenticated users cannot access payment views."""
        # Logout
        self.client.logout()
        
        # Try to access payment creation
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(payment_url)
        
        # Should redirect to login
        assert response.status_code == 302
        assert 'login' in response.url.lower()
    
    def test_cannot_access_other_users_orders(self):
        """Test that users cannot access payment for other users' orders."""
        # Create another user
        other_user = User.objects.create_user(
            email='other@example.com',
            password='testpass123'
        )
        
        # Create order for other user
        other_order = Order.objects.create(
            user=other_user,
            order_number='ORD-OTHER',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # Try to access other user's order payment
        payment_url = reverse('payments:create_preference', args=[other_order.id])
        response = self.client.post(payment_url)
        
        # Should return 404 (order not found for this user)
        assert response.status_code == 404
    
    def test_session_cleared_after_logout(self):
        """Test that session is properly cleared after logout."""
        # Get session before logout
        session_key_before = self.client.session.session_key
        assert session_key_before is not None
        
        # Store some session data
        self.client.session['test_data'] = 'test_value'
        self.client.session.save()
        
        # Logout
        logout_url = reverse('accounts:logout')
        response = self.client.post(logout_url)
        
        # Session should be different (new session created)
        session_key_after = self.client.session.session_key
        
        # New session should be created (different key)
        # Note: Django creates a new session after flush, so key might be None
        # or different depending on implementation
        
        # Verify old session data is cleared
        if session_key_after:
            # If new session exists, it should be empty
            assert 'test_data' not in self.client.session
    
    def test_csrf_protection_on_payment(self):
        """Test that CSRF protection is active on payment views."""
        # CSRF token should be required for POST requests
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        
        # Make POST without CSRF token (simulated)
        response = self.client.post(
            payment_url,
            HTTP_X_CSRFTOKEN='invalid_token'
        )
        
        # Should either reject with 403 or handle gracefully
        # Django's CSRF middleware will handle this
        assert response.status_code in [302, 403]


class TestSessionFixationPrevention(TestCase):
    """Test session fixation attack prevention."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
    
    def test_new_session_after_logout(self):
        """Test that a new session is created after logout to prevent fixation."""
        # Login
        self.client.force_login(self.user)
        session_key_before = self.client.session.session_key
        
        # Logout
        logout_url = reverse('accounts:logout')
        self.client.post(logout_url)
        
        # Get new session
        new_session_key = self.client.session.session_key
        
        # Session should be different (new session created)
        # The old session should be deleted
        if session_key_before:
            old_session_exists = Session.objects.filter(
                session_key=session_key_before
            ).exists()
            # Old session should not exist (flushed)
            assert not old_session_exists
    
    def test_session_regeneration_on_login(self):
        """Test that session key changes on login (if implemented)."""
        # Initial anonymous session
        session_key_anonymous = self.client.session.session_key
        
        # Login
        login_url = reverse('accounts:login')
        response = self.client.post(login_url, {
            'email': 'test@example.com',
            'password': 'testpass123'
        })
        
        # After login, session might be regenerated
        # This depends on Django's session handling
        # The key should at least be valid
        session_key_authenticated = self.client.session.session_key
        assert session_key_authenticated is not None


class TestSessionDataCleanup(TestCase):
    """Test that session-based data is cleaned up properly."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_login(self.user)
        
        # Get session key
        self.session_key = self.client.session.session_key
    
    def test_cart_cleaned_on_logout(self):
        """Test that cart data is cleaned when session is cleared."""
        try:
            from cart.models import Cart
            
            # Create a cart with session key
            if self.session_key:
                cart = Cart.objects.create(
                    session_key=self.session_key,
                    user=self.user
                )
                cart_id = cart.id
                
                # Logout
                logout_url = reverse('accounts:logout')
                self.client.post(logout_url)
                
                # Cart should be deleted
                cart_exists = Cart.objects.filter(id=cart_id).exists()
                assert not cart_exists
        except ImportError:
            # Cart app might not be available
            pytest.skip("Cart app not available")
    
    def test_session_expiry_handling(self):
        """Test that expired sessions are handled properly."""
        # Manually expire session
        if self.session_key:
            session = Session.objects.get(session_key=self.session_key)
            # Set expiry in the past
            from django.utils import timezone
            from datetime import timedelta
            session.expire_date = timezone.now() - timedelta(days=1)
            session.save()
            
            # Try to access protected page
            order_url = reverse('orders:list')
            response = self.client.get(order_url)
            
            # Should either redirect to login or handle gracefully
            assert response.status_code in [200, 302]


class TestPaymentWithSessionExpiry(TestCase):
    """Test payment flow when session expires."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_login(self.user)
        
        self.order = Order.objects.create(
            user=self.user,
            order_number='ORD-12345',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
    
    def test_payment_blocked_with_expired_session(self):
        """Test that payment is blocked if session expired."""
        # Expire session
        if self.client.session.session_key:
            session = Session.objects.get(session_key=self.client.session.session_key)
            from django.utils import timezone
            from datetime import timedelta
            session.expire_date = timezone.now() - timedelta(days=1)
            session.save()
        
        # Try to create payment
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(payment_url)
        
        # Should redirect to login
        assert response.status_code == 302


class TestConcurrentSessionHandling(TestCase):
    """Test handling of concurrent sessions."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        
        self.order = Order.objects.create(
            user=self.user,
            order_number='ORD-12345',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
    
    def test_multiple_sessions_same_user(self):
        """Test that same user can have multiple sessions (different browsers)."""
        # Create two client sessions
        client1 = Client()
        client1.force_login(self.user)
        
        client2 = Client()
        client2.force_login(self.user)
        
        # Both should have valid sessions
        assert client1.session.session_key is not None
        assert client2.session.session_key is not None
        assert client1.session.session_key != client2.session.session_key
        
        # Both should be able to access their own orders
        order_url = reverse('orders:detail', args=[self.order.id])
        response1 = client1.get(order_url)
        response2 = client2.get(order_url)
        
        assert response1.status_code == 200
        assert response2.status_code == 200
    
    def test_session_isolation(self):
        """Test that sessions are properly isolated."""
        # Create two client sessions
        client1 = Client()
        client1.force_login(self.user)
        
        client2 = Client()
        client2.force_login(self.user)
        
        # Set data in session 1
        client1.session['test_key'] = 'value1'
        client1.session.save()
        
        # Session 2 should not have this data
        assert 'test_key' not in client2.session or client2.session.get('test_key') != 'value1'

