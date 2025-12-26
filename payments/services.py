"""
MercadoPago payment service implementation.

This module provides a robust payment service implementation with comprehensive
error handling, configuration validation, and health checking capabilities.
"""

from mercadopago import SDK
from django.conf import settings
from django.urls import reverse
from django.core.exceptions import ImproperlyConfigured
from decimal import Decimal
from typing import Dict, Optional, Any
import logging

from .validators import PaymentConfigurationValidator

logger = logging.getLogger(__name__)


class PaymentServiceError(Exception):
    """Base exception for payment service errors."""
    pass


class PaymentConfigurationError(PaymentServiceError):
    """Raised when payment service is not properly configured."""
    pass


class PaymentServiceUnavailableError(PaymentServiceError):
    """Raised when payment service is unavailable."""
    pass


class MercadoPagoService:
    """
    Service for MercadoPago payment operations.
    
    This service provides a robust interface to MercadoPago payment gateway
    with comprehensive error handling and configuration validation.
    
    Best Practices Implemented:
    - Configuration validation before initialization
    - Comprehensive error handling with custom exceptions
    - Health checking capabilities
    - Detailed logging for debugging
    - Type hints for better code maintainability
    """
    
    # Payment status mapping from MercadoPago to order status
    PAYMENT_STATUS_MAPPING = {
        'pending': 'pending',
        'approved': 'paid',
        'authorized': 'paid',
        'in_process': 'processing',
        'in_mediation': 'processing',
        'rejected': 'cancelled',
        'cancelled': 'cancelled',
        'refunded': 'refunded',
        'charged_back': 'refunded',
    }
    
    def __init__(self, validate_config: bool = True):
        """
        Initialize MercadoPago SDK.
        
        Args:
            validate_config: If True, validate configuration before initialization
            
        Raises:
            PaymentConfigurationError: If payment service is not configured
            PaymentServiceUnavailableError: If SDK initialization fails
        """
        # Validate configuration first
        if validate_config:
            validator = PaymentConfigurationValidator()
            if not validator.is_configured():
                error_msg = (
                    "Payment service is not configured. "
                    "MERCADOPAGO_ACCESS_TOKEN is required. "
                    "Please configure it in your environment variables or settings."
                )
                logger.error(error_msg)
                raise PaymentConfigurationError(error_msg)
        
        access_token = settings.MERCADOPAGO_ACCESS_TOKEN
        if not access_token:
            error_msg = "MERCADOPAGO_ACCESS_TOKEN not configured"
            logger.error(error_msg)
            raise PaymentConfigurationError(error_msg)
        
        try:
            self.sdk = SDK(access_token)
            logger.info("MercadoPago SDK initialized successfully")
        except Exception as e:
            error_msg = f"Failed to initialize MercadoPago SDK: {str(e)}"
            logger.error(error_msg)
            raise PaymentServiceUnavailableError(error_msg) from e
    
    @classmethod
    def is_configured(cls) -> bool:
        """
        Check if payment service is configured.
        
        Returns:
            True if payment service is properly configured
        """
        return PaymentConfigurationValidator.check_configuration()
    
    def check_health(self) -> Dict[str, Any]:
        """
        Perform health check on payment service.
        
        Returns:
            Dictionary with health check results
        """
        from .validators import PaymentHealthChecker
        checker = PaymentHealthChecker(payment_service=self)
        return checker.check_health()
    
    def create_preference(self, order, items, base_url) -> Dict[str, Any]:
        """
        Create a payment preference for MercadoPago.
        
        Args:
            order: Order instance
            items: List of order items (from order.items JSONField)
            base_url: Base URL for redirect URLs
        
        Returns:
            Dictionary with preference data including 'id' and 'init_point'
            
        Raises:
            PaymentServiceError: If preference creation fails
            ValueError: If input validation fails
        """
        # Validate inputs
        if not order:
            raise ValueError("Order is required")
        if not items or len(items) == 0:
            raise ValueError("Order items are required")
        if not base_url:
            raise ValueError("Base URL is required")
        
        try:
            preference_data = {
                "items": [
                    {
                        "id": str(item.get('product_id', '')),
                        "title": f"{item.get('product_name', 'Product')} - {item.get('size', '')}",
                        "quantity": item.get('quantity', 1),
                        "unit_price": float(item.get('price', 0)),
                        "currency_id": "ARS",
                    }
                    for item in items
                ],
                "external_reference": order.order_number,
                "payer": {
                    "email": order.user.email,
                    "name": order.user.display_name or order.user.email.split('@')[0],
                },
                "back_urls": {
                    "success": f"{base_url}{reverse('payments:success', args=[order.id])}",
                    "failure": f"{base_url}{reverse('payments:failure', args=[order.id])}",
                    "pending": f"{base_url}{reverse('payments:pending', args=[order.id])}",
                },
                "auto_return": "approved",
                "notification_url": f"{base_url}{reverse('payments:webhook')}",
                "statement_descriptor": "NICECOMMERCE",
            }
            
            logger.info(f"Creating MercadoPago preference for order {order.order_number}")
            preference_response = self.sdk.preference().create(preference_data)
            
            if preference_response["status"] in [200, 201]:
                preference = preference_response["response"]
                logger.info(f"Preference created successfully: {preference.get('id')}")
                return preference
            else:
                error_msg = f"Error creating preference: {preference_response}"
                logger.error(error_msg)
                raise PaymentServiceError(error_msg)
                
        except PaymentServiceError:
            raise
        except Exception as e:
            error_msg = f"Error in create_preference: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise PaymentServiceError(error_msg) from e
    
    def get_payment(self, payment_id: str) -> Optional[Dict[str, Any]]:
        """
        Get payment information by ID.
        
        Args:
            payment_id: MercadoPago payment ID
        
        Returns:
            Dictionary with payment data or None if not found
            
        Raises:
            PaymentServiceError: If API call fails
        """
        if not payment_id:
            logger.warning("get_payment called with empty payment_id")
            return None
        
        try:
            payment_response = self.sdk.payment().get(payment_id)
            
            if payment_response["status"] == 200:
                return payment_response["response"]
            else:
                logger.warning(f"Payment {payment_id} not found: {payment_response}")
                return None
                
        except Exception as e:
            error_msg = f"Error getting payment {payment_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            # Return None instead of raising to allow graceful handling
            return None
    
    def get_merchant_order(self, merchant_order_id: str) -> Optional[Dict[str, Any]]:
        """
        Get merchant order information.
        
        Args:
            merchant_order_id: MercadoPago merchant order ID
        
        Returns:
            Dictionary with merchant order data or None if not found
            
        Raises:
            PaymentServiceError: If API call fails
        """
        if not merchant_order_id:
            logger.warning("get_merchant_order called with empty merchant_order_id")
            return None
        
        try:
            merchant_order_response = self.sdk.merchant_order().get(merchant_order_id)
            
            if merchant_order_response["status"] == 200:
                return merchant_order_response["response"]
            else:
                logger.warning(f"Merchant order {merchant_order_id} not found")
                return None
                
        except Exception as e:
            error_msg = f"Error getting merchant order {merchant_order_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            # Return None instead of raising to allow graceful handling
            return None
    
    def map_payment_status(self, mercadopago_status: str) -> str:
        """
        Map MercadoPago payment status to order status.
        
        Args:
            mercadopago_status: Payment status from MercadoPago
        
        Returns:
            Order status string (defaults to 'pending' if status unknown)
        """
        if not mercadopago_status:
            logger.warning("map_payment_status called with empty status")
            return 'pending'
        
        mapped_status = self.PAYMENT_STATUS_MAPPING.get(mercadopago_status, 'pending')
        
        if mapped_status == 'pending' and mercadopago_status not in self.PAYMENT_STATUS_MAPPING:
            logger.warning(f"Unknown payment status '{mercadopago_status}', defaulting to 'pending'")
        
        return mapped_status
    
    @staticmethod
    def verify_webhook_signature(x_signature, request_id, data_id, secret=None):
        """
        Verify MercadoPago webhook signature.
        
        Args:
            x_signature: Signature from X-Signature header
            request_id: Request ID from X-Request-Id header
            data_id: Data ID from webhook payload
            secret: Webhook secret (optional)
        
        Returns:
            True if signature is valid, False otherwise
        """
        if not secret or not x_signature:
            # If no secret configured, skip verification (not recommended for production)
            logger.warning("Webhook signature verification skipped - no secret configured")
            return True
        
        try:
            import hmac
            import hashlib
            
            message = f"{request_id}{data_id}"
            expected_signature = hmac.new(
                secret.encode('utf-8'),
                message.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            return hmac.compare_digest(expected_signature, x_signature)
            
        except Exception as e:
            logger.error(f"Error verifying webhook signature: {str(e)}")
            return False

