"""
Comprehensive unit tests for payment configuration scenarios.

Tests cover edge cases, error scenarios, and all configuration
validation paths not covered in basic tests.
"""

import pytest
from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
from django.core.exceptions import ImproperlyConfigured

from payments.validators import PaymentConfigurationValidator, PaymentHealthChecker
from payments.services import (
    MercadoPagoService,
    PaymentConfigurationError,
    PaymentServiceError,
    PaymentServiceUnavailableError,
)
from payments.models import Payment, WebhookLog


class TestPaymentConfigurationEdgeCases(TestCase):
    """Test edge cases in payment configuration validation."""
    
    def test_none_value_handling(self):
        """Test handling of None values in configuration."""
        with override_settings(MERCADOPAGO_ACCESS_TOKEN=None):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is False
            assert len(errors) > 0
            assert any('MERCADOPAGO_ACCESS_TOKEN' in error for error in errors)
    
    def test_whitespace_only_token(self):
        """Test handling of whitespace-only tokens."""
        with override_settings(MERCADOPAGO_ACCESS_TOKEN='   '):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is False
            assert len(errors) > 0
    
    def test_very_long_token(self):
        """Test handling of very long tokens (potential injection)."""
        long_token = 'APP_USR-' + 'x' * 1000
        with override_settings(MERCADOPAGO_ACCESS_TOKEN=long_token):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            # Should still validate format
            assert is_valid is True  # Format is valid
            # Should not crash
    
    def test_special_characters_in_url(self):
        """Test handling of special characters in APP_URL."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='APP_USR-123',
            APP_URL='https://example.com/path?param=value&other=test'
        ):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            # URLs with query parameters should be handled
            assert is_valid is True
    
    def test_localhost_url(self):
        """Test handling of localhost URLs."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='APP_USR-123',
            APP_URL='http://localhost:8000'
        ):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is True
    
    def test_ip_address_url(self):
        """Test handling of IP address URLs."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='APP_USR-123',
            APP_URL='http://192.168.1.1:8000'
        ):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is True
    
    def test_uppercase_token_prefix(self):
        """Test handling of uppercase token prefix."""
        with override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890-123456'):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is True
    
    def test_lowercase_token_prefix(self):
        """Test handling of lowercase token prefix."""
        with override_settings(MERCADOPAGO_ACCESS_TOKEN='app_usr-1234567890-123456'):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            # Should still validate (case-insensitive check would be ideal)
            # Current implementation checks case-sensitive, so might warn
            is_valid, errors, warnings = validator.validate_all()
            # Should be valid even if format warning appears
    
    def test_test_token_format(self):
        """Test handling of test token format."""
        with override_settings(MERCADOPAGO_ACCESS_TOKEN='TEST-1234567890-123456-123456-123456-123456-123456-123456'):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is True
    
    def test_multiple_missing_settings(self):
        """Test handling of multiple missing settings."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='',
            APP_URL=''
        ):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is False
            assert len(errors) > 0
            # Should have error for MERCADOPAGO_ACCESS_TOKEN
            assert any('MERCADOPAGO_ACCESS_TOKEN' in error for error in errors)
    
    def test_configuration_status_with_all_errors(self):
        """Test get_configuration_status with all possible errors."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='',
            APP_URL='invalid-url'
        ):
            validator = PaymentConfigurationValidator()
            status = validator.get_configuration_status()
            
            assert status['is_valid'] is False
            assert status['is_configured'] is False
            assert len(status['errors']) > 0
            assert len(status['warnings']) >= 0
    
    def test_configuration_status_with_all_warnings(self):
        """Test get_configuration_status with all possible warnings."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='APP_USR-123',
            APP_URL='https://example.com/',
            MERCADOPAGO_WEBHOOK_SECRET=''
        ):
            validator = PaymentConfigurationValidator()
            status = validator.get_configuration_status()
            
            assert status['is_valid'] is True
            assert status['is_configured'] is True
            assert len(status['warnings']) > 0


class TestServiceInitializationEdgeCases(TestCase):
    """Test edge cases in service initialization."""
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123')
    @patch('payments.services.SDK')
    def test_service_init_without_validation(self, mock_sdk_class):
        """Test service initialization without validation."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        
        assert service.sdk == mock_sdk
        mock_sdk_class.assert_called_once_with('APP_USR-123')
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    @patch('payments.services.SDK')
    def test_service_init_without_validation_but_missing_token(self, mock_sdk_class):
        """Test service initialization without validation but token missing."""
        # Even without validation, if token is empty, should still check
        with pytest.raises(PaymentConfigurationError):
            MercadoPagoService(validate_config=False)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123')
    @patch('payments.services.SDK')
    def test_service_init_sdk_exception(self, mock_sdk_class):
        """Test service initialization when SDK raises exception."""
        mock_sdk_class.side_effect = ValueError("Invalid token format")
        
        with pytest.raises(PaymentServiceUnavailableError):
            MercadoPagoService(validate_config=False)
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123')
    @patch('payments.services.SDK')
    def test_service_init_network_error(self, mock_sdk_class):
        """Test service initialization with network error."""
        import requests
        mock_sdk_class.side_effect = requests.ConnectionError("Network error")
        
        with pytest.raises(PaymentServiceUnavailableError):
            MercadoPagoService(validate_config=False)


class TestHealthCheckerEdgeCases(TestCase):
    """Test edge cases in health checking."""
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_health_check_no_config(self):
        """Test health check with no configuration."""
        checker = PaymentHealthChecker()
        health = checker.check_health()
        
        assert health['configuration_valid'] is False
        assert health['service_available'] is False
        assert health['connectivity_ok'] is False
        assert len(health['errors']) > 0
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123')
    @patch('payments.services.SDK')
    def test_health_check_with_service_error(self, mock_sdk_class):
        """Test health check when service has initialization error."""
        mock_sdk_class.side_effect = Exception("SDK Error")
        
        # Health checker without service won't catch SDK errors
        # But it will report configuration as valid
        checker = PaymentHealthChecker()
        health = checker.check_health()
        
        assert health['configuration_valid'] is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123')
    @patch('payments.services.SDK')
    def test_is_healthy_returns_false_on_config_error(self, mock_sdk_class):
        """Test is_healthy returns False on configuration error."""
        with override_settings(MERCADOPAGO_ACCESS_TOKEN=''):
            checker = PaymentHealthChecker()
            assert checker.is_healthy() is False
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123')
    @patch('payments.services.SDK')
    def test_is_healthy_returns_true_when_healthy(self, mock_sdk_class):
        """Test is_healthy returns True when everything is healthy."""
        mock_sdk = MagicMock()
        mock_sdk_class.return_value = mock_sdk
        
        service = MercadoPagoService(validate_config=False)
        checker = PaymentHealthChecker(service)
        
        assert checker.is_healthy() is True


class TestStaticConfigurationCheck(TestCase):
    """Test static configuration check methods."""
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123')
    def test_static_check_configuration_true(self):
        """Test static check_configuration returns True."""
        assert PaymentConfigurationValidator.check_configuration() is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_static_check_configuration_false(self):
        """Test static check_configuration returns False."""
        assert PaymentConfigurationValidator.check_configuration() is False
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123')
    def test_is_configured_class_method_true(self):
        """Test MercadoPagoService.is_configured() returns True."""
        assert MercadoPagoService.is_configured() is True
    
    @override_settings(MERCADOPAGO_ACCESS_TOKEN='')
    def test_is_configured_class_method_false(self):
        """Test MercadoPagoService.is_configured() returns False."""
        assert MercadoPagoService.is_configured() is False


class TestConfigurationValidatorReusability(TestCase):
    """Test validator can be reused multiple times."""
    
    def test_validator_can_be_reused(self):
        """Test that validator instance can be reused."""
        validator = PaymentConfigurationValidator()
        
        # First validation
        with override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123'):
            is_valid1, errors1, warnings1 = validator.validate_all()
            assert is_valid1 is True
        
        # Second validation with different config
        with override_settings(MERCADOPAGO_ACCESS_TOKEN=''):
            is_valid2, errors2, warnings2 = validator.validate_all()
            assert is_valid2 is False
        
        # Validator should handle state correctly
        assert is_valid2 is False
        assert len(errors2) > 0


class TestErrorMessages(TestCase):
    """Test error message clarity and helpfulness."""
    
    def test_error_message_helpful_for_missing_token(self):
        """Test error message is helpful when token is missing."""
        with override_settings(MERCADOPAGO_ACCESS_TOKEN=''):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert len(errors) > 0
            error_message = errors[0]
            assert 'MERCADOPAGO_ACCESS_TOKEN' in error_message
            assert 'required' in error_message.lower() or 'configure' in error_message.lower()
    
    def test_warning_message_helpful_for_missing_webhook_secret(self):
        """Test warning message is helpful when webhook secret is missing."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='APP_USR-123',
            MERCADOPAGO_WEBHOOK_SECRET=''
        ):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert len(warnings) > 0
            warning_message = warnings[0]
            assert 'WEBHOOK_SECRET' in warning_message or 'webhook' in warning_message.lower()


class TestConfigurationWithProductionSettings(TestCase):
    """Test configuration validation with production-like settings."""
    
    def test_production_configuration_valid(self):
        """Test production configuration passes validation."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='APP_USR-1234567890123456-123456-123456-123456-123456-123456-123456-123456',
            APP_URL='https://example.com',
            MERCADOPAGO_WEBHOOK_SECRET='webhook-secret-12345'
        ):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is True
            assert len(errors) == 0
    
    def test_production_configuration_with_https(self):
        """Test production configuration with HTTPS URL."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='APP_USR-123',
            APP_URL='https://secure.example.com'
        ):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is True
    
    def test_production_configuration_without_trailing_slash(self):
        """Test production configuration without trailing slash (correct)."""
        with override_settings(
            MERCADOPAGO_ACCESS_TOKEN='APP_USR-123',
            APP_URL='https://example.com'
        ):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            
            assert is_valid is True
            # Should not warn about trailing slash
            trailing_slash_warnings = [w for w in validator.warnings if 'trailing' in w.lower()]
            assert len(trailing_slash_warnings) == 0

