"""
Integration tests for payment flow.

Tests cover complete payment workflows:
- Payment preference creation flow
- Payment status updates
- Webhook processing
- Error handling in complete flows
"""

import pytest
import json
from unittest.mock import patch, MagicMock
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.messages import get_messages

from orders.models import Order
from payments.models import Payment, WebhookLog

User = get_user_model()


class TestPaymentPreferenceCreationFlow(TestCase):
    """Test complete payment preference creation flow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            display_name='Test User'
        )
        self.client.force_login(self.user)
        
        # Create a test order
        self.order = Order.objects.create(
            user=self.user,
            order_number='ORD-12345',
            status='pending',
            total=100.00,
            items=[
                {
                    'product_id': 1,
                    'product_name': 'Test Product',
                    'size': 'M',
                    'quantity': 1,
                    'price': 100.00,
                }
            ]
        )
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_preference_creation_success(self, mock_service_class):
        """Test successful payment preference creation flow."""
        # Mock service
        mock_service = MagicMock()
        mock_service.create_preference.return_value = {
            'id': 'pref-12345',
            'init_point': 'https://mercadopago.com/checkout'
        }
        mock_service_class.return_value = mock_service
        
        # Make request
        url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(url)
        
        # Verify redirect to MercadoPago
        assert response.status_code == 302
        assert 'mercadopago.com' in response.url
        
        # Verify order was updated
        self.order.refresh_from_db()
        assert self.order.payment_id == 'pref-12345'
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_preference_creation_not_configured(self, mock_service_class):
        """Test payment preference creation when service not configured."""
        # Mock service to raise configuration error
        mock_service_class.side_effect = PaymentConfigurationError(
            "Payment service is not configured"
        )
        
        url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(url)
        
        # Should redirect back to order detail
        assert response.status_code == 302
        assert 'orders' in response.url
        
        # Check error message
        messages = list(get_messages(response.wsgi_request))
        assert any('not configured' in str(msg).lower() for msg in messages)
    
    def test_payment_preference_creation_already_paid(self):
        """Test payment preference creation for already paid order."""
        self.order.status = 'paid'
        self.order.save()
        
        url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(url)
        
        assert response.status_code == 302
        messages = list(get_messages(response.wsgi_request))
        assert any('already paid' in str(msg).lower() for msg in messages)
    
    def test_payment_preference_creation_no_items(self):
        """Test payment preference creation for order with no items."""
        self.order.items = []
        self.order.save()
        
        url = reverse('payments:create_preference', args=[self.order.id])
        response = self.client.post(url)
        
        assert response.status_code == 302
        messages = list(get_messages(response.wsgi_request))
        assert any('no items' in str(msg).lower() for msg in messages)


class TestPaymentSuccessFlow(TestCase):
    """Test payment success flow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
        )
        self.client.force_login(self.user)
        
        self.order = Order.objects.create(
            user=self.user,
            order_number='ORD-12345',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
    
    @patch('payments.views.MercadoPagoService')
    def test_payment_success_approved(self, mock_service_class):
        """Test successful payment approval flow."""
        # Mock payment data
        payment_data = {
            'id': '12345',
            'status': 'approved',
            'transaction_amount': 100.00,
            'currency_id': 'ARS',
            'payment_type_id': 'credit_card',
        }
        
        mock_service = MagicMock()
        mock_service.get_payment.return_value = payment_data
        mock_service.map_payment_status.return_value = 'paid'
        mock_service_class.return_value = mock_service
        
        # Make request with payment_id and status
        url = reverse('payments:success', args=[self.order.id])
        response = self.client.get(url, {
            'payment_id': '12345',
            'status': 'approved'
        })
        
        assert response.status_code == 200
        
        # Verify order was updated
        self.order.refresh_from_db()
        assert self.order.status == 'paid'
        assert self.order.payment_id == '12345'
        
        # Verify payment record was created
        payment = Payment.objects.get(payment_id='12345')
        assert payment.order == self.order
        assert payment.status == 'approved'


class TestPaymentWebhookFlow(TestCase):
    """Test payment webhook processing flow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
        )
        
        self.order = Order.objects.create(
            user=self.user,
            order_number='ORD-12345',
            status='pending',
            total=100.00,
            items=[{'product_id': 1, 'quantity': 1, 'price': 100.00}]
        )
    
    @patch('payments.views.MercadoPagoService')
    def test_webhook_payment_update(self, mock_service_class):
        """Test webhook updates payment status."""
        # Mock payment data
        payment_data = {
            'id': '12345',
            'status': 'approved',
            'transaction_amount': 100.00,
            'currency_id': 'ARS',
            'payment_type_id': 'credit_card',
            'external_reference': 'ORD-12345',
        }
        
        mock_service = MagicMock()
        mock_service.get_payment.return_value = payment_data
        mock_service.map_payment_status.return_value = 'paid'
        mock_service_class.return_value = mock_service
        
        # Webhook payload
        webhook_data = {
            'type': 'payment',
            'data': {
                'id': '12345'
            }
        }
        
        url = reverse('payments:webhook')
        response = self.client.post(
            url,
            data=json.dumps(webhook_data),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        
        # Verify order was updated
        self.order.refresh_from_db()
        assert self.order.status == 'paid'
        
        # Verify webhook was logged
        webhook_log = WebhookLog.objects.filter(event_type='payment').first()
        assert webhook_log is not None
        assert webhook_log.processed is True
    
    @patch('payments.views.MercadoPagoService')
    def test_webhook_invalid_json(self, mock_service_class):
        """Test webhook handles invalid JSON."""
        url = reverse('payments:webhook')
        response = self.client.post(
            url,
            data='invalid json',
            content_type='application/json'
        )
        
        assert response.status_code == 400
    
    @patch('payments.views.MercadoPagoService')
    def test_webhook_order_not_found(self, mock_service_class):
        """Test webhook handles order not found."""
        payment_data = {
            'id': '12345',
            'status': 'approved',
            'external_reference': 'ORD-NOTFOUND',
        }
        
        mock_service = MagicMock()
        mock_service.get_payment.return_value = payment_data
        mock_service.map_payment_status.return_value = 'paid'
        mock_service_class.return_value = mock_service
        
        webhook_data = {
            'type': 'payment',
            'data': {'id': '12345'}
        }
        
        url = reverse('payments:webhook')
        response = self.client.post(
            url,
            data=json.dumps(webhook_data),
            content_type='application/json'
        )
        
        assert response.status_code == 200  # Webhook should still return 200
        
        # Verify webhook was logged with error
        webhook_log = WebhookLog.objects.filter(event_type='payment').first()
        assert webhook_log is not None
        assert 'not found' in webhook_log.error_message.lower()

