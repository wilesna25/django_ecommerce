"""
MercadoPago payment service implementation.
"""

from mercadopago import SDK
from django.conf import settings
from django.urls import reverse
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


class MercadoPagoService:
    """Service for MercadoPago payment operations."""
    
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
    
    def __init__(self):
        """Initialize MercadoPago SDK."""
        access_token = settings.MERCADOPAGO_ACCESS_TOKEN
        if not access_token:
            raise ValueError("MERCADOPAGO_ACCESS_TOKEN not configured")
        self.sdk = SDK(access_token)
    
    def create_preference(self, order, items, base_url):
        """
        Create a payment preference for MercadoPago.
        
        Args:
            order: Order instance
            items: List of order items (from order.items JSONField)
            base_url: Base URL for redirect URLs
        
        Returns:
            Dictionary with preference data including 'id' and 'init_point'
        """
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
                raise Exception(error_msg)
                
        except Exception as e:
            logger.error(f"Error in create_preference: {str(e)}")
            raise
    
    def get_payment(self, payment_id):
        """
        Get payment information by ID.
        
        Args:
            payment_id: MercadoPago payment ID
        
        Returns:
            Dictionary with payment data or None if not found
        """
        try:
            payment_response = self.sdk.payment().get(payment_id)
            
            if payment_response["status"] == 200:
                return payment_response["response"]
            else:
                logger.warning(f"Payment {payment_id} not found: {payment_response}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting payment {payment_id}: {str(e)}")
            return None
    
    def get_merchant_order(self, merchant_order_id):
        """
        Get merchant order information.
        
        Args:
            merchant_order_id: MercadoPago merchant order ID
        
        Returns:
            Dictionary with merchant order data or None if not found
        """
        try:
            merchant_order_response = self.sdk.merchant_order().get(merchant_order_id)
            
            if merchant_order_response["status"] == 200:
                return merchant_order_response["response"]
            else:
                logger.warning(f"Merchant order {merchant_order_id} not found")
                return None
                
        except Exception as e:
            logger.error(f"Error getting merchant order {merchant_order_id}: {str(e)}")
            return None
    
    def map_payment_status(self, mercadopago_status):
        """
        Map MercadoPago payment status to order status.
        
        Args:
            mercadopago_status: Payment status from MercadoPago
        
        Returns:
            Order status string
        """
        return self.PAYMENT_STATUS_MAPPING.get(mercadopago_status, 'pending')
    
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

