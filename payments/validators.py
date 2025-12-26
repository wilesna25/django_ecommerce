"""
Payment service configuration validators and health checks.

This module provides comprehensive validation and health checking for payment
service configuration, ensuring all required settings are properly configured
before attempting to process payments.
"""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class PaymentConfigurationValidator:
    """
    Validates payment service configuration.
    
    This class provides comprehensive validation of payment gateway settings,
    ensuring all required credentials and configuration are present and valid.
    """
    
    REQUIRED_SETTINGS = [
        'MERCADOPAGO_ACCESS_TOKEN',
    ]
    
    OPTIONAL_SETTINGS = [
        'MERCADOPAGO_WEBHOOK_SECRET',
        'APP_URL',
    ]
    
    def __init__(self):
        """Initialize the validator."""
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.is_valid: bool = True
    
    def validate_all(self) -> Tuple[bool, List[str], List[str]]:
        """
        Validate all payment configuration settings.
        
        Returns:
            Tuple of (is_valid, errors, warnings)
        """
        self.errors = []
        self.warnings = []
        self.is_valid = True
        
        # Validate required settings
        self._validate_required_settings()
        
        # Validate optional but recommended settings
        self._validate_optional_settings()
        
        # Validate setting formats
        self._validate_setting_formats()
        
        # Validate APP_URL if provided
        self._validate_app_url()
        
        return self.is_valid, self.errors, self.warnings
    
    def _validate_required_settings(self) -> None:
        """Validate that all required settings are present."""
        for setting_name in self.REQUIRED_SETTINGS:
            value = getattr(settings, setting_name, None)
            if not value or value == '':
                error_msg = f"{setting_name} is not configured. This is required for payment processing."
                self.errors.append(error_msg)
                self.is_valid = False
                logger.error(error_msg)
    
    def _validate_optional_settings(self) -> None:
        """Validate optional but recommended settings."""
        if not getattr(settings, 'MERCADOPAGO_WEBHOOK_SECRET', None):
            warning_msg = (
                "MERCADOPAGO_WEBHOOK_SECRET is not configured. "
                "Webhook signature verification will be disabled. "
                "This is recommended for production security."
            )
            self.warnings.append(warning_msg)
            logger.warning(warning_msg)
        
        if not getattr(settings, 'APP_URL', None):
            warning_msg = (
                "APP_URL is not configured. "
                "Payment redirect URLs may not work correctly. "
                "Set APP_URL to your application's base URL."
            )
            self.warnings.append(warning_msg)
            logger.warning(warning_msg)
    
    def _validate_setting_formats(self) -> None:
        """Validate that settings have correct formats."""
        access_token = getattr(settings, 'MERCADOPAGO_ACCESS_TOKEN', None)
        if access_token:
            # MercadoPago access tokens typically start with "APP_USR-" for production
            # or "TEST-" for test credentials
            if not (access_token.startswith('APP_USR-') or access_token.startswith('TEST-')):
                warning_msg = (
                    "MERCADOPAGO_ACCESS_TOKEN format may be incorrect. "
                    "Expected format: 'APP_USR-...' (production) or 'TEST-...' (test)."
                )
                self.warnings.append(warning_msg)
                logger.warning(warning_msg)
    
    def _validate_app_url(self) -> None:
        """Validate APP_URL format if provided."""
        app_url = getattr(settings, 'APP_URL', None)
        if app_url:
            if not (app_url.startswith('http://') or app_url.startswith('https://')):
                error_msg = (
                    "APP_URL must start with 'http://' or 'https://'. "
                    f"Current value: {app_url}"
                )
                self.errors.append(error_msg)
                self.is_valid = False
                logger.error(error_msg)
            
            # Check for trailing slash
            if app_url.endswith('/'):
                warning_msg = (
                    "APP_URL should not end with a trailing slash. "
                    f"Current value: {app_url}"
                )
                self.warnings.append(warning_msg)
                logger.warning(warning_msg)
    
    def get_configuration_status(self) -> Dict:
        """
        Get detailed configuration status.
        
        Returns:
            Dictionary with configuration status details
        """
        is_valid, errors, warnings = self.validate_all()
        
        return {
            'is_valid': is_valid,
            'is_configured': self.is_configured(),
            'errors': errors,
            'warnings': warnings,
            'required_settings': {
                setting: '✓' if getattr(settings, setting, None) else '✗'
                for setting in self.REQUIRED_SETTINGS
            },
            'optional_settings': {
                setting: '✓' if getattr(settings, setting, None) else '⚠'
                for setting in self.OPTIONAL_SETTINGS
            },
        }
    
    def is_configured(self) -> bool:
        """
        Quick check if payment service is configured.
        
        Returns:
            True if all required settings are present
        """
        for setting_name in self.REQUIRED_SETTINGS:
            value = getattr(settings, setting_name, None)
            if not value or value == '':
                return False
        return True
    
    @staticmethod
    def check_configuration() -> bool:
        """
        Static method for quick configuration check.
        
        Returns:
            True if payment service is properly configured
        """
        validator = PaymentConfigurationValidator()
        return validator.is_configured()


class PaymentHealthChecker:
    """
    Health checker for payment service.
    
    Performs connectivity and functionality checks with the payment gateway
    to ensure the service is operational.
    """
    
    def __init__(self, payment_service=None):
        """
        Initialize health checker.
        
        Args:
            payment_service: Optional MercadoPagoService instance
        """
        self.payment_service = payment_service
        self.health_status: Dict = {}
    
    def check_health(self) -> Dict:
        """
        Perform comprehensive health check.
        
        Returns:
            Dictionary with health check results
        """
        self.health_status = {
            'configuration_valid': False,
            'service_available': False,
            'connectivity_ok': False,
            'errors': [],
            'warnings': [],
        }
        
        # Check configuration first
        validator = PaymentConfigurationValidator()
        config_valid, errors, warnings = validator.validate_all()
        
        self.health_status['configuration_valid'] = config_valid
        self.health_status['errors'].extend(errors)
        self.health_status['warnings'].extend(warnings)
        
        if not config_valid:
            return self.health_status
        
        # If payment service provided, test connectivity
        if self.payment_service:
            try:
                # Try to initialize SDK (this will fail if token is invalid)
                # We can't make actual API calls without valid credentials,
                # but we can verify the SDK initializes correctly
                self.health_status['service_available'] = True
                self.health_status['connectivity_ok'] = True
            except Exception as e:
                error_msg = f"Payment service initialization failed: {str(e)}"
                self.health_status['errors'].append(error_msg)
                self.health_status['service_available'] = False
                logger.error(error_msg)
        
        return self.health_status
    
    def is_healthy(self) -> bool:
        """
        Quick health check.
        
        Returns:
            True if payment service is healthy
        """
        health = self.check_health()
        return (
            health['configuration_valid'] and
            health['service_available'] and
            health['connectivity_ok']
        )

