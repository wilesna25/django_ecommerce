# Rate Limit Configuration for Startup

This document describes the rate limiting configuration optimized for a startup e-commerce platform.

## Overview

Rate limiting is configured at multiple levels to protect against abuse while allowing legitimate traffic to grow. The configuration uses Django's built-in cache framework (no external dependencies).

## Global Rate Limits (Middleware)

If you enable `RateLimitMiddleware` in settings, these limits apply globally:

- **Per Minute**: 120 requests (2 requests/second)
- **Per Hour**: 2,000 requests
- **Per Day**: 20,000 requests

These are moderate limits that protect against DDoS while allowing normal usage.

## Endpoint-Specific Rate Limits

### Authentication Endpoints

#### Login (`/accounts/login/`)
- **Limit**: 5 attempts per 15 minutes per IP
- **Purpose**: Prevent brute force attacks
- **Applied**: Via `@rate_limit_by_ip` decorator

#### Sign Up (`/accounts/signup/`)
- **Limit**: 5 registrations per 15 minutes per IP
- **Purpose**: Prevent spam account creation
- **Applied**: Via `@rate_limit_by_ip` decorator

#### Password Reset (`/accounts/password-reset/`)
- **Limit**: 3 requests per hour per IP
- **Purpose**: Prevent email spam and abuse
- **Applied**: Via `@rate_limit_by_ip` decorator

### E-commerce Endpoints

#### Checkout (`/orders/checkout/`)
- **Limit**: 10 attempts per minute per user
- **Purpose**: Prevent order manipulation and abuse
- **Applied**: Via `@rate_limit_by_user` decorator
- **Note**: Uses user ID, so authenticated users have individual limits

#### Product List (`/products/`)
- **Limit**: 100 requests per minute per IP
- **Purpose**: Allow browsing while preventing scraping
- **Applied**: Via `@rate_limit_by_ip` decorator

#### Product Detail (`/products/<slug>/`)
- **Limit**: 100 requests per minute per IP
- **Purpose**: Allow viewing while preventing scraping
- **Applied**: Via `@rate_limit_by_ip` decorator

## Configuration Settings

All rate limits are configurable via environment variables in `settings/base.py`:

```python
# Global limits
RATELIMIT_REQUESTS_PER_MINUTE = 120
RATELIMIT_REQUESTS_PER_HOUR = 2000
RATELIMIT_REQUESTS_PER_DAY = 20000

# Authentication
RATELIMIT_LOGIN_ATTEMPTS = 5
RATELIMIT_LOGIN_PERIOD = 900  # 15 minutes
RATELIMIT_SIGNUP_ATTEMPTS = 5
RATELIMIT_SIGNUP_PERIOD = 900  # 15 minutes
RATELIMIT_PASSWORD_RESET = 3
RATELIMIT_PASSWORD_RESET_PERIOD = 3600  # 1 hour

# E-commerce
RATELIMIT_CHECKOUT_ATTEMPTS = 10
RATELIMIT_CHECKOUT_PERIOD = 60  # 1 minute
RATELIMIT_PUBLIC_PAGES = 100
RATELIMIT_PUBLIC_PAGES_PERIOD = 60  # 1 minute
```

## Exempt Patterns

The following URLs are exempt from rate limiting:

- `/admin/` - Django admin (has its own protection)
- `/static/` - Static files
- `/media/` - Media files
- `/favicon.ico` - Favicon
- `/robots.txt` - Robots.txt

## Adjusting Limits for Growth

As your startup grows, you may need to adjust these limits:

### If you're getting legitimate rate limit errors:

1. **Increase global limits**:
   ```python
   RATELIMIT_REQUESTS_PER_MINUTE = 200  # Increase from 120
   RATELIMIT_REQUESTS_PER_HOUR = 5000   # Increase from 2000
   ```

2. **Increase public page limits**:
   ```python
   RATELIMIT_PUBLIC_PAGES = 200  # Increase from 100
   ```

3. **Consider user-based limits** instead of IP-based for authenticated users

### If you're experiencing abuse:

1. **Decrease limits** for sensitive endpoints:
   ```python
   RATELIMIT_LOGIN_ATTEMPTS = 3  # Decrease from 5
   RATELIMIT_CHECKOUT_ATTEMPTS = 5  # Decrease from 10
   ```

2. **Enable middleware** for global protection:
   ```python
   MIDDLEWARE = [
       ...
       'core.middleware.RateLimitMiddleware',  # Uncomment
   ]
   ```

3. **Add more exempt patterns** if needed

## Monitoring

Rate limit hits are logged with warnings. Check your logs for:

```
Rate limit exceeded for ip:192.168.1.1 on login_view: 6/5 requests in 900s
```

This helps you identify:
- Legitimate users hitting limits (increase limits)
- Abuse attempts (keep or decrease limits)

## Best Practices for Startups

1. **Start Conservative**: Begin with these moderate limits
2. **Monitor Logs**: Watch for rate limit warnings
3. **Adjust Based on Data**: Increase limits as you see legitimate usage patterns
4. **Protect Critical Endpoints**: Keep strict limits on login, signup, checkout
5. **Allow Growth**: Public pages can have higher limits

## Disabling Rate Limiting

To temporarily disable rate limiting (not recommended for production):

```python
# In settings/base.py
RATELIMIT_ENABLE = False
```

Or disable for specific views by removing the decorators.

## Cache Configuration

Rate limiting uses Django's cache framework. For single-server deployments, LocMemCache is used (configured in `settings/base.py`).

The cache is optimized with:
- **MAX_ENTRIES**: 50,000 entries (increased for startup growth)
- **CULL_FREQUENCY**: 3 (removes 1/3 of entries when limit reached)
- **TIMEOUT**: 300 seconds (5 minutes default)

## Summary

✅ **Moderate limits** that protect without hindering growth  
✅ **Endpoint-specific** limits for different use cases  
✅ **Configurable** via environment variables  
✅ **Startup-friendly** - allows legitimate traffic to grow  
✅ **Production-ready** - protects against abuse  

For questions or adjustments, modify the settings in `nicecommerce/settings/base.py`.

