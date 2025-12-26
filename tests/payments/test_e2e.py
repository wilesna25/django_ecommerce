"""
End-to-end tests for payment scenarios.

These tests simulate real user interactions with the payment system,
testing complete workflows from order creation to payment completion.
"""

import pytest
from unittest.mock import patch, MagicMock
from django.test import TestCase, Client, TransactionTestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.messages import get_messages

from orders.models import Order
from payments.models import Payment

User = get_user_model()


class TestPaymentE2EScenarios(TransactionTestCase):
    """
    End-to-end payment scenarios.
    
    These tests use TransactionTestCase to ensure database
    transactions are properly handled across the payment flow.
    """
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='customer@example.com',
            password='testpass123',
            display_name='Test Customer'
        )
        self.client.force_login(self.user)
    
    @patch('payments.views.MercadoPagoService')
    def test_complete_payment_flow_e2e(self, mock_service_class):
        """
        Test complete E2E payment flow:
        1. Create order
        2. Initiate payment
        3. Process payment success
        4. Verify order and payment status
        """
        # Step 1: Create order
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-001',
            status='pending',
            total=250.00,
            items=[
                {
                    'product_id': 1,
                    'product_name': 'Test Product 1',
                    'size': 'L',
                    'quantity': 2,
                    'price': 125.00,
                }
            ]
        )
        
        # Step 2: Mock payment service
        mock_service = MagicMock()
        mock_service.create_preference.return_value = {
            'id': 'pref-e2e-001',
            'init_point': 'https://mercadopago.com/checkout/pref-e2e-001'
        }
        
        payment_data = {
            'id': 'payment-e2e-001',
            'status': 'approved',
            'transaction_amount': 250.00,
            'currency_id': 'ARS',
            'payment_type_id': 'credit_card',
        }
        mock_service.get_payment.return_value = payment_data
        mock_service.map_payment_status.return_value = 'paid'
        mock_service_class.return_value = mock_service
        
        # Step 3: Initiate payment
        payment_url = reverse('payments:create_preference', args=[order.id])
        response = self.client.post(payment_url)
        
        # Verify redirect to MercadoPago
        assert response.status_code == 302
        assert 'mercadopago.com' in response.url
        
        # Step 4: Verify order updated with preference ID
        order.refresh_from_db()
        assert order.payment_id == 'pref-e2e-001'
        
        # Step 5: Simulate payment success callback
        success_url = reverse('payments:success', args=[order.id])
        response = self.client.get(success_url, {
            'payment_id': 'payment-e2e-001',
            'status': 'approved'
        })
        
        assert response.status_code == 200
        
        # Step 6: Verify final state
        order.refresh_from_db()
        assert order.status == 'paid'
        assert order.payment_id == 'payment-e2e-001'
        
        # Verify payment record created
        payment = Payment.objects.get(payment_id='payment-e2e-001')
        assert payment.order == order
        assert payment.status == 'approved'
        assert payment.amount == 250.00
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_failure_flow_e2e(self, mock_service_class):
        """
        Test E2E payment failure flow:
        1. Create order
        2. Initiate payment
        3. Payment fails
        4. Verify order remains pending
        """
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-002',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        mock_service = MagicMock()
        mock_service.create_preference.return_value = {
            'id': 'pref-e2e-002',
            'init_point': 'https://mercadopago.com/checkout/pref-e2e-002'
        }
        mock_service_class.return_value = mock_service
        
        # Initiate payment
        payment_url = reverse('payments:create_preference', args=[order.id])
        self.client.post(payment_url)
        
        # Simulate payment failure
        failure_url = reverse('payments:failure', args=[order.id])
        response = self.client.get(failure_url, {'status': 'rejected'})
        
        assert response.status_code == 200
        
        # Verify order still pending
        order.refresh_from_db()
        assert order.status == 'pending'
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_pending_flow_e2e(self, mock_service_class):
        """
        Test E2E payment pending flow:
        1. Create order
        2. Initiate payment
        3. Payment pending
        4. Verify order status updated
        """
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-003',
            status='pending',
            total=150.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 150.00}]
        )
        
        mock_service = MagicMock()
        mock_service.create_preference.return_value = {
            'id': 'pref-e2e-003',
            'init_point': 'https://mercadopago.com/checkout/pref-e2e-003'
        }
        
        payment_data = {
            'id': 'payment-e2e-003',
            'status': 'pending',
            'transaction_amount': 150.00,
            'currency_id': 'ARS',
        }
        mock_service.get_payment.return_value = payment_data
        mock_service.map_payment_status.return_value = 'pending'
        mock_service_class.return_value = mock_service
        
        # Initiate payment
        payment_url = reverse('payments:create_preference', args=[order.id])
        self.client.post(payment_url)
        
        # Simulate pending payment
        pending_url = reverse('payments:pending', args=[order.id])
        response = self.client.get(pending_url, {
            'payment_id': 'payment-e2e-003',
            'status': 'pending'
        })
        
        assert response.status_code == 200
        
        # Verify order status
        order.refresh_from_db()
        assert order.status == 'pending'
        assert order.payment_id == 'payment-e2e-003'
    
    @patch('payments.views.MercadoPagoService')
    def test_webhook_payment_update_e2e(self, mock_service_class):
        """
        Test E2E webhook payment update flow:
        1. Create order with pending payment
        2. Receive webhook notification
        3. Verify order and payment updated
        """
        import json
        
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-004',
            status='pending',
            total=200.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 200.00}]
        )
        
        payment_data = {
            'id': 'payment-e2e-004',
            'status': 'approved',
            'transaction_amount': 200.00,
            'currency_id': 'ARS',
            'payment_type_id': 'credit_card',
            'external_reference': 'ORD-E2E-004',
        }
        
        mock_service = MagicMock()
        mock_service.get_payment.return_value = payment_data
        mock_service.map_payment_status.return_value = 'paid'
        mock_service_class.return_value = mock_service
        
        # Simulate webhook notification
        webhook_data = {
            'type': 'payment',
            'data': {
                'id': 'payment-e2e-004'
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
        assert order.payment_id == 'payment-e2e-004'
        
        # Verify payment record
        payment = Payment.objects.get(payment_id='payment-e2e-004')
        assert payment.status == 'approved'
        assert payment.amount == 200.00


class TestPaymentErrorScenariosE2E(TransactionTestCase):
    """Test error scenarios in E2E payment flow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='customer@example.com',
            password='testpass123',
        )
        self.client.force_login(self.user)
    
    def test_payment_not_configured_e2e(self):
        """Test E2E scenario when payment service is not configured."""
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-ERROR-001',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # Don't mock service - will use real validator
        with patch('payments.views.settings') as mock_settings:
            mock_settings.MERCADOPAGO_ACCESS_TOKEN = ''
            
            payment_url = reverse('payments:create_preference', args=[order.id])
            response = self.client.post(payment_url)
            
            assert response.status_code == 302
            
            # Check error message
            messages = list(get_messages(response.wsgi_request))
            assert any('not configured' in str(msg).lower() for msg in messages)
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_service_error_e2e(self, mock_service_class):
        """Test E2E scenario when payment service encounters an error."""
        order = Order.objects.create(
            user=self.user,
            order_number='ORD-E2E-ERROR-002',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
        
        # Mock service to raise error
        from payments.services import PaymentServiceError
        mock_service = MagicMock()
        mock_service.create_preference.side_effect = PaymentServiceError(
            "Payment service unavailable"
        )
        mock_service_class.return_value = mock_service
        
        payment_url = reverse('payments:create_preference', args=[order.id])
        response = self.client.post(payment_url)
        
        assert response.status_code == 302
        
        # Check error message
        messages = list(get_messages(response.wsgi_request))
        assert any('error' in str(msg).lower() for msg in messages)

