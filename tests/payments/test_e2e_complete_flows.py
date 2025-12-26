"""
Complete End-to-End tests for payment and authentication flows.

Tests cover real user scenarios:
- Complete checkout to payment flow
- Authentication required scenarios
- Error recovery flows
- Multi-step user journeys
"""

import pytest
import json
from unittest.mock import patch, MagicMock
from django.test import TransactionTestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.messages import get_messages

from orders.models import Order
from payments.models import Payment

User = get_user_model()


class TestCompleteCheckoutToPaymentE2E(TransactionTestCase):
    """Test complete checkout to payment completion flow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='customer@example.com',
            password='testpass123',
            display_name='Test Customer'
        )
    
    def test_complete_journey_anonymous_to_paid(self):
        """Test complete journey from anonymous user to paid order."""
        # Step 1: Login
        login_url = reverse('accounts:login')
        response = self.client.post(login_url, {
            'email': 'customer@example.com',
            'password': 'testpass123'
        })
        assert response.status_code == 302
        assert self.client.session.get('_auth_user_id') is not None
        
        # Step 2: Create order (simulate checkout)
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-FULL-001',
            status='pending',
            total=150.00,
            items=[
                {
                    'product_id': 1,
                    'product_name': 'Test Product',
                    'size': 'L',
                    'quantity': 1,
                    'price': 150.00,
                }
            ]
        )
        
        # Step 3: Navigate to order detail
        order_url = reverse('orders:detail', args=[order.id])
        response = self.client.get(order_url)
        assert response.status_code == 200
        assert self.client.session.get('_auth_user_id') is not None
        
        # Step 4: Initiate payment
        with patch('payments.views.MercadoPagoService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.create_preference.return_value = {
                'id': 'pref-e2e-full-001',
                'init_point': 'https://mercadopago.com/checkout'
            }
            payment_data = {
                'id': 'payment-e2e-full-001',
                'status': 'approved',
                'transaction_amount': 150.00,
                'currency_id': 'ARS',
                'payment_type_id': 'credit_card',
                'external_reference': 'ORD-E2E-FULL-001',
            }
            mock_service.get_payment.return_value = payment_data
            mock_service.map_payment_status.return_value = 'paid'
            mock_service_class.return_value = mock_service
            
            payment_url = reverse('payments:create_preference', args=[order.id])
            response = self.client.post(payment_url)
            assert response.status_code == 302
            assert 'mercadopago.com' in response.url
        
        # Step 5: Payment success callback
        success_url = reverse('payments:success', args=[order.id])
        response = self.client.get(success_url, {
            'payment_id': 'payment-e2e-full-001',
            'status': 'approved'
        })
        assert response.status_code == 200
        
        # Step 6: Verify final state
        order.refresh_from_db()
        assert order.status == 'paid'
        assert order.payment_id == 'payment-e2e-full-001'
        
        payment = Payment.objects.get(payment_id='payment-e2e-full-001')
        assert payment.order == order
        assert payment.status == 'approved'
    
    def test_journey_with_payment_configuration_error(self):
        """Test complete journey when payment service not configured."""
        # Step 1: Login
        login_url = reverse('accounts:login')
        self.client.post(login_url, {
            'email': 'customer@example.com',
            'password': 'testpass123'
        })
        
        # Step 2: Create order
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-CONFIG-ERROR',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # Step 3: Try to pay (without mocking service - will check real config)
        with patch('payments.views.settings') as mock_settings:
            mock_settings.MERCADOPAGO_ACCESS_TOKEN = ''
            
            payment_url = reverse('payments:create_preference', args=[order.id])
            response = self.client.post(payment_url)
            
            # Should redirect with error message
            assert response.status_code == 302
            
            # Check error message
            messages = list(get_messages(response.wsgi_request))
            assert any('not configured' in str(msg).lower() for msg in messages)
    
    def test_journey_with_payment_failure(self):
        """Test complete journey when payment fails."""
        # Step 1: Login
        login_url = reverse('accounts:login')
        self.client.post(login_url, {
            'email': 'customer@example.com',
            'password': 'testpass123'
        })
        
        # Step 2: Create order
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-FAILURE',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # Step 3: Initiate payment
        with patch('payments.views.MercadoPagoService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.create_preference.return_value = {
                'id': 'pref-e2e-failure',
                'init_point': 'https://mercadopago.com/checkout'
            }
            mock_service_class.return_value = mock_service
            
            payment_url = reverse('payments:create_preference', args=[order.id])
            self.client.post(payment_url)
        
        # Step 4: Payment failure callback
        failure_url = reverse('payments:failure', args=[order.id])
        response = self.client.get(failure_url, {'status': 'rejected'})
        assert response.status_code == 200
        
        # Step 5: Verify order still pending
        order.refresh_from_db()
        assert order.status == 'pending'


class TestAuthenticationRequiredFlowsE2E(TransactionTestCase):
    """Test flows requiring authentication."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='user@example.com',
            password='testpass123'
        )
    
    def test_payment_redirects_to_login_when_not_authenticated(self):
        """Test that payment view redirects to login when not authenticated."""
        # Create order
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-AUTH-001',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # Try to access payment (not logged in)
        payment_url = reverse('payments:create_preference', args=[order.id])
        response = self.client.post(payment_url)
        
        # Should redirect to login
        assert response.status_code == 302
        assert 'login' in response.url.lower()
    
    def test_payment_success_requires_authentication(self):
        """Test that payment success requires authentication."""
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-AUTH-002',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # Try to access success page (not logged in)
        success_url = reverse('payments:success', args=[order.id])
        response = self.client.get(success_url)
        
        # Should redirect to login
        assert response.status_code == 302


class TestErrorRecoveryFlowsE2E(TransactionTestCase):
    """Test error recovery in payment flows."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='customer@example.com',
            password='testpass123'
        )
        self.client.force_login(self.user)
    
    def test_recovery_from_payment_service_error(self):
        """Test recovery when payment service encounters error."""
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-RECOVERY-001',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # Mock service to raise error
        from payments.services import PaymentServiceError
        with patch('payments.views.MercadoPagoService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.create_preference.side_effect = PaymentServiceError(
                "Service unavailable"
            )
            mock_service_class.return_value = mock_service
            
            payment_url = reverse('payments:create_preference', args=[order.id])
            response = self.client.post(payment_url)
            
            # Should redirect with error message
            assert response.status_code == 302
            
            # User should be able to try again
            # (order should still be accessible)
            order_url = reverse('orders:detail', args=[order.id])
            response = self.client.get(order_url)
            assert response.status_code == 200
    
    def test_recovery_from_validation_error(self):
        """Test recovery from validation error."""
        # Create order without items (invalid for payment)
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-RECOVERY-002',
            status='pending',
            total=0.00,
            items=[]  # Empty items
        )
        
        payment_url = reverse('payments:create_preference', args=[order.id])
        response = self.client.post(payment_url)
        
        # Should redirect with error
        assert response.status_code == 302
        
        # Order should still be accessible
        order_url = reverse('orders:detail', args=[order.id])
        response = self.client.get(order_url)
        assert response.status_code == 200


class TestWebhookFlowE2E(TransactionTestCase):
    """Test complete webhook processing flow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='customer@example.com',
            password='testpass123'
        )
    
    @patch('payments.views.MercadoPagoService')
    def test_complete_webhook_payment_update(self, mock_service_class):
        """Test complete webhook payment update flow."""
        # Create order
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-WEBHOOK-001',
            status='pending',
            total=200.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 200.00}]
        )
        
        # Mock payment data
        payment_data = {
            'id': 'payment-e2e-webhook-001',
            'status': 'approved',
            'transaction_amount': 200.00,
            'currency_id': 'ARS',
            'payment_type_id': 'credit_card',
            'external_reference': 'ORD-E2E-WEBHOOK-001',
        }
        
        mock_service = MagicMock()
        mock_service.get_payment.return_value = payment_data
        mock_service.map_payment_status.return_value = 'paid'
        mock_service_class.return_value = mock_service
        
        # Webhook notification
        webhook_data = {
            'type': 'payment',
            'data': {
                'id': 'payment-e2e-webhook-001'
            }
        }
        
        webhook_url = reverse('payments:webhook')
        response = self.client.post(
            webhook_url,
            data=json.dumps(webhook_data),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        
        # Verify order updated
        order.refresh_from_db()
        assert order.status == 'paid'
        assert order.payment_id == 'payment-e2e-webhook-001'
        
        # Verify payment record
        payment = Payment.objects.get(payment_id='payment-e2e-webhook-001')
        assert payment.order == order


class TestMultiUserPaymentScenariosE2E(TransactionTestCase):
    """Test payment scenarios with multiple users."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.user1 = User.objects.create_user(
            email='user1@example.com',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123'
        )
        
        self.client1 = Client()
        self.client1.force_login(self.user1)
        
        self.client2 = Client()
        self.client2.force_login(self.user2)
    
    def test_users_cannot_access_each_others_orders(self):
        """Test that users cannot access each other's order payments."""
        # User1 creates order
        order1 = Order.objects.create(
            user=self.user1,
            order_number='ORD-E2E-USER1',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # User2 tries to access User1's order payment
        payment_url = reverse('payments:create_preference', args=[order1.id])
        response = self.client2.post(payment_url)
        
        # Should return 404 (order not found for this user)
        assert response.status_code == 404
    
    def test_concurrent_payments_different_users(self):
        """Test concurrent payments by different users."""
        # Create orders for both users
        order1 = Order.objects.create(
            user=self.user1,
            order_number='ORD-E2E-CONC-1',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        order2 = Order.objects.create(
            user=self.user2,
            order_number='ORD-E2E-CONC-2',
            status='pending',
            total=200.00,
            items=[{'product_id': 2, 'quantity': 1, 'price': 200.00}]
        )
        
        # Both users try to pay simultaneously
        with patch('payments.views.MercadoPagoService') as mock_service_class:
            mock_service = MagicMock()
            mock_service.create_preference.return_value = {
                'id': 'pref-conc',
                'init_point': 'https://mercadopago.com/checkout'
            }
            mock_service_class.return_value = mock_service
            
            payment_url1 = reverse('payments:create_preference', args=[order1.id])
            payment_url2 = reverse('payments:create_preference', args=[order2.id])
            
            response1 = self.client1.post(payment_url1)
            response2 = self.client2.post(payment_url2)
            
            # Both should succeed
            assert response1.status_code == 302
            assert response2.status_code == 302

