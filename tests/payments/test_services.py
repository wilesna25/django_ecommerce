"""
Unit tests for payment service.

Tests cover:
- Service initialization
- Configuration validation
- Payment preference creation
- Payment status retrieval
- Error handling
- Status mapping
"""

import pytest
from unittest.mock import patch, MagicMock, Mock
from django.test import TestCase, override_settings
from decimal import Decimal

from payments.services import (
    MercadoPagoService,
    PaymentConfigurationError,
    PaymentServiceError,
    PaymentServiceUnavailableError,
)
from payments.validators import PaymentConfigurationValidator


class TestMercadoPagoServiceInitialization(TestCase):
    """Test MercadoPago service initialization."""
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_service_initialization_success(self, mock_sdk_class):
        """Test service initializes successfully with valid token."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=True)
        
        assert service.sdk == mock_sdk
        mock_sdk_class.assert_called_once_with('APP_USR-1234567890-123456')
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_service_initialization_missing_token(self):
        """Test service raises error when token is missing."""
        with pytest.raises(PaymentConfigurationError) as exc_info:
            MercadoPagoService(validate_config=True)
        
        assert 'not configured' in str(exc_info.value).lower()
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_service_initialization_sdk_failure(self, mock_sdk_class):
        """Test service raises error when SDK initialization fails."""
        mock_sdk_class.side_effect = Exception("SDK initialization failed")
        
        with pytest.raises(PaymentServiceUnavailableError):
            MercadoPagoService(validate_config=False)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    def test_is_configured_class_method(self):
        """Test is_configured class method."""
        assert MercadoPagoService.is_configured() is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_is_configured_class_method_false(self):
        """Test is_configured returns False when not configured."""
        assert MercadoPagoService.is_configured() is False
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_check_health(self, mock_sdk_class):
        """Test health check method."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=True)
        health = service.check_health()
        
        assert 'configuration_valid' in health
        assert 'service_available' in health


class TestMercadoPagoServiceCreatePreference(TestCase):
    """Test payment preference creation."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.order = MagicMock()
        self.order.order_number = 'ORD-12345'
        self.order.user.email = 'test@example.com'
        self.order.user.display_name = 'Test User'
        
        self.items = [
            {
                'product_id': 1,
                'product_name': 'Test Product',
                'size': 'M',
                'quantity': 2,
                'price': 100.00,
            }
        ]
        
        self.base_url = 'https://example.com'
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_create_preference_success(self, mock_sdk_class):
        """Test successful preference creation."""
        # Mock SDK and preference response
        mock_preference = MagicMock()
        mock_preference.create.return_value = {
            'status': 201,
            'response': {
                'id': 'pref-12345',
                'init_point': 'https://mercadopago.com/checkout',
            }
        }
        
        mock_sdk = MagicMock()
        mock_sdk.preference.return_value = mock_preference
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        result = service.create_preference(self.order, self.items, self.base_url)
        
        assert result['id'] == 'pref-12345'
        assert result['init_point'] == 'https://mercadopago.com/checkout'
        mock_preference.create.assert_called_once()
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_create_preference_missing_order(self, mock_sdk_class):
        """Test preference creation fails with missing order."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        
        with pytest.raises(ValueError, match='Order is required'):
            service.create_preference(None, self.items, self.base_url)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_create_preference_empty_items(self, mock_sdk_class):
        """Test preference creation fails with empty items."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        
        with pytest.raises(ValueError, match='Order items are required'):
            service.create_preference(self.order, [], self.base_url)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_create_preference_api_error(self, mock_sdk_class):
        """Test preference creation handles API errors."""
        mock_preference = MagicMock()
        mock_preference.create.return_value = {
            'status': 400,
            'response': {'message': 'Invalid request'}
        }
        
        mock_sdk = MagicMock()
        mock_sdk.preference.return_value = mock_preference
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        
        with pytest.raises(PaymentServiceError):
            service.create_preference(self.order, self.items, self.base_url)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_create_preference_exception_handling(self, mock_sdk_class):
        """Test preference creation handles exceptions."""
        mock_preference = MagicMock()
        mock_preference.create.side_effect = Exception("Network error")
        
        mock_sdk = MagicMock()
        mock_sdk.preference.return_value = mock_preference
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        
        with pytest.raises(PaymentServiceError):
            service.create_preference(self.order, self.items, self.base_url)


class TestMercadoPagoServiceGetPayment(TestCase):
    """Test payment retrieval."""
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_get_payment_success(self, mock_sdk_class):
        """Test successful payment retrieval."""
        payment_data = {
            'id': '12345',
            'status': 'approved',
            'transaction_amount': 100.00,
        }
        
        mock_payment = MagicMock()
        mock_payment.get.return_value = {
            'status': 200,
            'response': payment_data
        }
        
        mock_sdk = MagicMock()
        mock_sdk.payment.return_value = mock_payment
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        result = service.get_payment('12345')
        
        assert result == payment_data
        mock_payment.get.assert_called_once_with('12345')
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_get_payment_not_found(self, mock_sdk_class):
        """Test payment retrieval when payment not found."""
        mock_payment = MagicMock()
        mock_payment.get.return_value = {
            'status': 404,
            'response': None
        }
        
        mock_sdk = MagicMock()
        mock_sdk.payment.return_value = mock_payment
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        result = service.get_payment('12345')
        
        assert result is None
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_get_payment_empty_id(self, mock_sdk_class):
        """Test payment retrieval with empty ID."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        result = service.get_payment('')
        
        assert result is None


class TestMercadoPagoServiceMapStatus(TestCase):
    """Test payment status mapping."""
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_map_payment_status_approved(self, mock_sdk_class):
        """Test mapping approved status."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        result = service.map_payment_status('approved')
        
        assert result == 'paid'
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_map_payment_status_pending(self, mock_sdk_class):
        """Test mapping pending status."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        result = service.map_payment_status('pending')
        
        assert result == 'pending'
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_map_payment_status_unknown(self, mock_sdk_class):
        """Test mapping unknown status defaults to pending."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        result = service.map_payment_status('unknown_status')
        
        assert result == 'pending'
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_map_payment_status_empty(self, mock_sdk_class):
        """Test mapping empty status defaults to pending."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        result = service.map_payment_status('')
        
        assert result == 'pending'

