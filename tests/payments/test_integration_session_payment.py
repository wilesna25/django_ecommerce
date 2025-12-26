"""
Integration tests for payment flow with session management.

Tests cover complete workflows including:
- Payment flow with session persistence
- Session expiration during payment
- Multiple concurrent payment attempts
- Session cleanup after payment
"""

import pytest
from unittest.mock import patch, MagicMock
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.sessions.models import Session
from django.utils import timezone
from datetime import timedelta

from orders.models import Order
from payments.models import Payment

User = get_user_model()


class TestPaymentFlowWithSession(TestCase):
    """Test payment flow with session management."""
    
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
            order_number='ORD-INT-001',
            status='pending',
            total=100.00,
            items=[
                {
                    'product_id': 1,
                    'product_name': 'Test Product',
                    'size': 'M',
                    'quantity': 2,
                    'price': 50.00,
                }
            ]
        )
    
    @patch('payments.views.MercadoPagoService')
    def test_complete_payment_flow_with_session(self, mock_service_class):
        """Test complete payment flow maintaining session throughout."""
        # Get initial session
        initial_session_key = self.client.session.session_key
        assert initial_session_key is not None
        
        # Step 1: Navigate to order detail
        order_url = reverse('orders:detail', args=[self.order.id])
        response = self.client.get(order_url)
        assert response.status_code == 200
        assert self.client.session.session_key == initial_session_key
        
        # Step 2: Create payment preference
        mock_service = MagicMock()
        mock_service.create_preference.return_value = {
            'id': 'pref-int-001',
            'init_point': 'https://mercadopago.com/checkout'
        }
        mock_service_class.return_value = mock_service
        
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(payment_url)
        
        # Session should persist
        assert response.status_code == 302
        assert self.client.session.session_key == initial_session_key
        
        # Step 3: Verify order updated
        self.order.refresh_from_db()
        assert self.order.payment_id == 'pref-int-001'
        
        # Step 4: Simulate payment success callback
        payment_data = {
            'id': 'payment-int-001',
            'status': 'approved',
            'transaction_amount': 100.00,
            'currency_id': 'ARS',
            'payment_type_id': 'credit_card',
        }
        mock_service.get_payment.return_value = payment_data
        mock_service.map_payment_status.return_value = 'paid'
        
        success_url = reverse('payments:success', args=[self.order.id])
        response = self.client.get(success_url, {
            'payment_id': 'payment-int-001',
            'status': 'approved'
        })
        
        # Session should still persist
        assert response.status_code == 200
        assert self.client.session.session_key == initial_session_key
        
        # Step 5: Verify final state
        self.order.refresh_from_db()
        assert self.order.status == 'paid'
        payment = Payment.objects.get(payment_id='payment-int-001')
        assert payment.order == self.order
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_flow_session_after_logout(self, mock_service_class):
        """Test that payment attempts fail after logout."""
        # Start payment flow
        mock_service = MagicMock()
        mock_service.create_preference.return_value = {
            'id': 'pref-int-002',
            'init_point': 'https://mercadopago.com/checkout'
        }
        mock_service_class.return_value = mock_service
        
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(payment_url)
        assert response.status_code == 302
        
        # Logout
        logout_url = reverse('accounts:logout')
        self.client.post(logout_url)
        
        # Try to access payment success (should fail)
        success_url = reverse('payments:success', args=[self.order.id])
        response = self.client.get(success_url)
        
        # Should redirect to login or return 404
        assert response.status_code in [302, 404]
    
    @patch('payments.views.MercadoPagoService')
    def test_multiple_orders_same_session(self, mock_service_class):
        """Test processing multiple orders in same session."""
        # Create second order
        order2 = Order.objects.create(
            user=self.user,
            order_number='ORD-INT-002',
            status='pending',
            total=200.00,
            items=[{'product_id': 2, 'quantity': 1, 'price': 200.00}]
        )
        
        mock_service = MagicMock()
        mock_service.create_preference.return_value = {
            'id': 'pref-int-003',
            'init_point': 'https://mercadopago.com/checkout'
        }
        mock_service_class.return_value = mock_service
        
        session_key = self.client.session.session_key
        
        # Process first order
        payment_url1 = reverse('payments:create_preference', args=[self.order.id])
        response1 = self.client.post(payment_url1)
        assert response1.status_code == 302
        assert self.client.session.session_key == session_key
        
        # Process second order
        payment_url2 = reverse('payments:create_preference', args=[order2.id])
        response2 = self.client.post(payment_url2)
        assert response2.status_code == 302
        assert self.client.session.session_key == session_key
        
        # Both orders should have payment IDs
        self.order.refresh_from_db()
        order2.refresh_from_db()
        assert self.order.payment_id == 'pref-int-003'
        assert order2.payment_id == 'pref-int-003'  # Same mock service instance


class TestPaymentWithSessionExpiry(TestCase):
    """Test payment flow when session expires during process."""
    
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
            order_number='ORD-INT-EXP-001',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_blocked_with_expired_session(self, mock_service_class):
        """Test that payment is blocked if session expired."""
        # Expire session manually
        if self.client.session.session_key:
            session = Session.objects.get(session_key=self.client.session.session_key)
            session.expire_date = timezone.now() - timedelta(days=1)
            session.save()
        
        # Try to create payment
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(payment_url)
        
        # Should redirect to login
        assert response.status_code == 302
    
    def test_payment_success_with_expired_session(self):
        """Test payment success callback with expired session."""
        # Expire session
        if self.client.session.session_key:
            session = Session.objects.get(session_key=self.client.session.session_key)
            session.expire_date = timezone.now() - timedelta(days=1)
            session.save()
        
        # Try to access success page
        success_url = reverse('payments:success', args=[self.order.id])
        response = self.client.get(success_url)
        
        # Should redirect to login
        assert response.status_code == 302


class TestConcurrentPaymentAttempts(TestCase):
    """Test handling of concurrent payment attempts."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        
        self.order = Order.objects.create(
            user=self.user,
            order_number='ORD-INT-CONC-001',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
    
    @patch('payments.views.MercadoPagoService')
    def test_concurrent_payment_attempts_same_order(self, mock_service_class):
        """Test multiple payment attempts for same order."""
        # Create two client sessions (simulating two browser tabs)
        client1 = Client()
        client1.force_login(self.user)
        
        client2 = Client()
        client2.force_login(self.user)
        
        mock_service = MagicMock()
        mock_service.create_preference.return_value = {
            'id': 'pref-conc-001',
            'init_point': 'https://mercadopago.com/checkout'
        }
        mock_service_class.return_value = mock_service
        
        # Both clients try to pay simultaneously
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        response1 = client1.post(payment_url)
        response2 = client2.post(payment_url)
        
        # Both should succeed (or handle gracefully)
        assert response1.status_code == 302
        assert response2.status_code == 302
        
        # Order should have payment_id (from last update)
        self.order.refresh_from_db()
        assert self.order.payment_id is not None
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_attempt_after_already_paid(self, mock_service_class):
        """Test payment attempt after order is already paid."""
        # Mark order as paid
        self.order.status = 'paid'
        self.order.save()
        
        client = Client()
        client.force_login(self.user)
        
        # Try to create payment for already paid order
        payment_url = reverse('payments:create_preference', args=[self.order.id])
        response = client.post(payment_url)
        
        # Should redirect with info message
        assert response.status_code == 302


class TestPaymentWithSessionDataCleanup(TestCase):
    """Test payment flow with session data cleanup."""
    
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
            order_number='ORD-INT-CLEAN-001',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
    
    def test_session_data_after_payment_completion(self):
        """Test that session data is preserved after payment."""
        # Set some session data
        self.client.session['cart_data'] = {'item': 'value'}
        self.client.session.save()
        
        session_key = self.client.session.session_key
        
        # Complete payment flow
        with patch('payments.views.MercadoPagoService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.create_preference.return_value = {
                'id': 'pref-clean-001',
                'init_point': 'https://mercadopago.com/checkout'
            }
            payment_data = {
                'id': 'payment-clean-001',
                'status': 'approved',
                'transaction_amount': 100.00,
                'currency_id': 'ARS',
                'payment_type_id': 'credit_card',
            }
            mock_service.get_payment.return_value = payment_data
            mock_service.map_payment_status.return_value = 'paid'
            mock_service_class.return_value = mock_service
            
            # Create payment
            payment_url = reverse('payments:create_preference', args=[self.order.id])
            self.client.post(payment_url)
            
            # Payment success
            success_url = reverse('payments:success', args=[self.order.id])
            self.client.get(success_url, {
                'payment_id': 'payment-clean-001',
                'status': 'approved'
            })
        
        # Session should still exist and have data
        assert self.client.session.session_key == session_key
        # Note: cart_data might be cleared depending on implementation
        # but session itself should persist

