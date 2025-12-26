"""
Unit tests for payment configuration validators.

Tests cover:
- Configuration validation
- Health checking
- Error detection
- Warning generation
"""

import pytest
from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
from django.core.exceptions import ImproperlyConfigured

from payments.validators import PaymentConfigurationValidator, PaymentHealthChecker
from payments.services import MercadoPagoService, PaymentConfigurationError


class TestPaymentConfigurationValidator(TestCase):
    """Test payment configuration validator."""
    
    def test_validator_initialization(self):
        """Test validator initializes correctly."""
        validator = PaymentConfigurationValidator()
        assert validator.errors == []
        assert validator.warnings == []
        assert validator.is_valid is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    def test_valid_configuration(self):
        """Test validation with valid configuration."""
        validator = PaymentConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        
        assert is_valid is True
        assert len(errors) == 0
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_missing_access_token(self):
        """Test validation fails when access token is missing."""
        validator = PaymentConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        
        assert is_valid is False
        assert len(errors) > 0
        assert any('MERCADOPAGO_ACCESS_TOKEN' in error for error in errors)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN=None)
    def test_none_access_token(self):
        """Test validation fails when access token is None."""
        validator = PaymentConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        
        assert is_valid is False
        assert len(errors) > 0
    
    @override_settings(
        MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456',
        MERCADOPAGO_WEBHOOK_SECRET='',
    )
    def test_missing_optional_settings(self):
        """Test warnings for missing optional settings."""
        validator = PaymentConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        
        assert is_valid is True  # Should still be valid
        assert len(warnings) > 0
        assert any('MERCADOPAGO_WEBHOOK_SECRET' in warning for warning in warnings)
    
    @override_settings(
        MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456',
        APP_URL='invalid-url',
    )
    def test_invalid_app_url_format(self):
        """Test validation fails with invalid APP_URL format."""
        validator = PaymentConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        
        assert is_valid is False
        assert any('APP_URL' in error for error in errors)
    
    @override_settings(
        MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456',
        APP_URL='https://example.com/',
    )
    def test_app_url_trailing_slash_warning(self):
        """Test warning for APP_URL with trailing slash."""
        validator = PaymentConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        
        assert is_valid is True
        assert any('trailing slash' in warning.lower() for warning in warnings)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='INVALID-TOKEN-FORMAT')
    def test_invalid_token_format_warning(self):
        """Test warning for invalid token format."""
        validator = PaymentConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        
        assert is_valid is True  # Still valid, just a warning
        assert any('format' in warning.lower() for warning in warnings)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    def test_is_configured_true(self):
        """Test is_configured returns True with valid config."""
        validator = PaymentConfigurationValidator()
        assert validator.is_configured() is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_is_configured_false(self):
        """Test is_configured returns False with missing config."""
        validator = PaymentConfigurationValidator()
        assert validator.is_configured() is False
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    def test_get_configuration_status(self):
        """Test get_configuration_status returns complete status."""
        validator = PaymentConfigurationValidator()
        status = validator.get_configuration_status()
        
        assert 'is_valid' in status
        assert 'is_configured' in status
        assert 'errors' in status
        assert 'warnings' in status
        assert 'required_settings' in status
        assert 'optional_settings' in status
        assert status['is_configured'] is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    def test_static_check_configuration(self):
        """Test static method for quick configuration check."""
        assert PaymentConfigurationValidator.check_configuration() is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_static_check_configuration_false(self):
        """Test static method returns False when not configured."""
        assert PaymentConfigurationValidator.check_configuration() is False


class TestPaymentHealthChecker(TestCase):
    """Test payment health checker."""
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_health_check_without_config(self):
        """Test health check fails when not configured."""
        checker = PaymentHealthChecker()
        health = checker.check_health()
        
        assert health['configuration_valid'] is False
        assert health['service_available'] is False
        assert len(health['errors']) > 0
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_health_check_with_valid_config(self, mock_sdk_class):
        """Test health check with valid configuration."""
        # Mock SDK initialization
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=True)
        checker = PaymentHealthChecker(service)
        health = checker.check_health()
        
        assert health['configuration_valid'] is True
        assert health['service_available'] is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    def test_health_check_without_service(self):
        """Test health check without service instance."""
        checker = PaymentHealthChecker()
        health = checker.check_health()
        
        assert health['configuration_valid'] is True
        # Service availability can't be checked without service instance
        assert 'service_available' in health
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456')
    @patch('payments.services.SDK')
    def test_is_healthy_true(self, mock_sdk_class):
        """Test is_healthy returns True when healthy."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=True)
        checker = PaymentHealthChecker(service)
        
        assert checker.is_healthy() is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_is_healthy_false(self):
        """Test is_healthy returns False when not configured."""
        checker = PaymentHealthChecker()
        assert checker.is_healthy() is False

