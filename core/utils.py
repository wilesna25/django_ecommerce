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


# Cache utility functions
from django.core.cache import cache as django_cache
from typing import Any, Optional, Callable
import hashlib
import json


def get_cache_key(prefix: str, *args, **kwargs) -> str:
    """
    Generate a consistent cache key from prefix and arguments.
    
    Args:
        prefix: Cache key prefix
        *args: Positional arguments to include in key
        **kwargs: Keyword arguments to include in key
    
    Returns:
        Cache key string
    """
    key_parts = [prefix]
    
    # Add args
    for arg in args:
        if hasattr(arg, 'pk'):
            key_parts.append(str(arg.pk))
        else:
            key_parts.append(str(arg))
    
    # Add kwargs (sorted for consistency)
    for key, value in sorted(kwargs.items()):
        if hasattr(value, 'pk'):
            key_parts.append(f"{key}:{value.pk}")
        else:
            key_parts.append(f"{key}:{value}")
    
    # Create hash for long keys
    key_string = ':'.join(key_parts)
    if len(key_string) > 200:
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        return f"{prefix}:{key_hash}"
    
    return key_string


def cache_get_or_set(key: str, callable_func: Callable, timeout: int = 300, version: Optional[int] = None) -> Any:
    """
    Get value from cache or set it using callable if not found.
    Enhanced version of Django's cache.get_or_set with better error handling.
    
    Args:
        key: Cache key
        callable_func: Function to call if cache miss
        timeout: Cache timeout in seconds (default: 300)
        version: Optional cache version
    
    Returns:
        Cached or computed value
    """
    try:
        return django_cache.get(key, version=version)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"Cache get error for key {key}: {e}")
    
    # Cache miss, compute value
    try:
        value = callable_func()
        django_cache.set(key, value, timeout, version=version)
        return value
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error computing cache value for key {key}: {e}")
        raise


def cache_invalidate_pattern(pattern: str) -> int:
    """
    Invalidate cache keys matching a pattern.
    Note: This only works with backends that support pattern matching.
    For LocMemCache and DatabaseCache, this is a no-op.
    
    Args:
        pattern: Pattern to match cache keys (e.g., 'product:*')
    
    Returns:
        Number of keys invalidated (0 if not supported)
    """
    # Most Django cache backends don't support pattern deletion
    # This is a placeholder for future implementation
    # For now, return 0 to indicate no keys were invalidated
    return 0


def cache_clear_all() -> None:
    """
    Clear all cache entries.
    Use with caution in production!
    """
    django_cache.clear()


def cache_get_many(keys: list) -> dict:
    """
    Get multiple cache keys at once.
    
    Args:
        keys: List of cache keys
    
    Returns:
        Dictionary of {key: value} for found keys
    """
    return django_cache.get_many(keys)


def cache_set_many(data: dict, timeout: int = 300) -> None:
    """
    Set multiple cache keys at once.
    
    Args:
        data: Dictionary of {key: value} to cache
        timeout: Cache timeout in seconds
    """
    django_cache.set_many(data, timeout)
