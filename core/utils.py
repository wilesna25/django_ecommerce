"""
Utility functions and helpers.
"""

import secrets
import hashlib
import hmac
from typing import Optional
from django.conf import settings
from django.utils.crypto import constant_time_compare


def generate_secure_token(length: int = 32) -> str:
    """
    Generate a cryptographically secure random token.
    
    Args:
        length: Length of the token in bytes (default: 32)
    
    Returns:
        Hexadecimal string token
    """
    return secrets.token_hex(length)


def generate_id(prefix: str = '') -> str:
    """
    Generate a unique ID with optional prefix.
    
    Args:
        prefix: Optional prefix for the ID
    
    Returns:
        Unique ID string
    """
    import time
    import random
    import string
    
    timestamp = str(int(time.time() * 1000))
    random_part = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    
    if prefix:
        return f"{prefix}_{timestamp}_{random_part}"
    return f"{timestamp}-{random_part}"


def verify_webhook_signature(body: bytes, signature: str, secret: str) -> bool:
    """
    Verify webhook signature using HMAC-SHA256.
    
    Args:
        body: Request body as bytes
        signature: Signature from request headers
        secret: Secret key for verification
    
    Returns:
        True if signature is valid, False otherwise
    """
    if not secret or not signature:
        return False
    
    expected_signature = hmac.new(
        secret.encode('utf-8'),
        body,
        hashlib.sha256
    ).hexdigest()
    
    return constant_time_compare(signature, expected_signature)


def format_currency(amount: float, currency: str = 'ARS') -> str:
    """
    Format amount as currency.
    
    Args:
        amount: Amount to format
        currency: Currency code (default: ARS)
    
    Returns:
        Formatted currency string
    """
    if currency == 'ARS':
        return f"${amount:,.2f}"
    elif currency == 'USD':
        return f"${amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency}"

