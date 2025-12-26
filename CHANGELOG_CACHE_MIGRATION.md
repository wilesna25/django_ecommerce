# Changelog: Migration from Redis to Django Built-in Cache

## Summary

This project has been migrated from Redis-based caching and `django-ratelimit` to Django's built-in cache framework with custom rate limiting implementation. This eliminates external dependencies while maintaining full functionality.

## Changes Made

### 1. Cache Backend Migration

**Before:**
- Redis cache backend (`django.core.cache.backends.redis.RedisCache`)
- Required Redis server running
- External dependency on Redis

**After:**
- Django's built-in cache backends:
  - **LocMemCache** (default): Fast in-memory cache for single-server deployments
  - **DatabaseCache**: Database-backed cache for multi-server deployments
  - **FileBasedCache**: File-based cache as alternative
- No external dependencies required
- Fully compatible with Django's cache API (no code changes needed)

### 2. Rate Limiting Implementation

**Before:**
- `django-ratelimit` package
- External dependency

**After:**
- Custom rate limiting decorators (`core/decorators.py`):
  - `@rate_limit()`: Flexible rate limiting with custom key functions
  - `@rate_limit_by_user()`: Rate limit by authenticated user
  - `@rate_limit_by_ip()`: Rate limit by IP address
- Custom rate limiting middleware (`core/middleware.py`):
  - `RateLimitMiddleware`: Global rate limiting for all requests
  - Configurable per-minute, per-hour, per-day limits
  - Pattern-based exemptions
- Uses Django's cache framework (no external dependencies)

### 3. Cache Utility Functions

**Added** (`core/utils.py`):
- `get_cache_key()`: Generate consistent cache keys
- `cache_get_or_set()`: Enhanced get-or-set with error handling
- `cache_get_many()`: Get multiple cache keys at once
- `cache_set_many()`: Set multiple cache keys at once
- `cache_clear_all()`: Clear all cache entries
- `cache_invalidate_pattern()`: Pattern-based invalidation (placeholder)

### 4. Settings Updates

**Modified Files:**
- `nicecommerce/settings/base.py`:
  - Changed cache backend to LocMemCache
  - Added comprehensive rate limiting configuration
  - Removed Redis-specific settings
  
- `nicecommerce/settings/development.py`:
  - Updated to use LocMemCache (was DummyCache)
  - Allows testing cache functionality in development
  
- `nicecommerce/settings/production.py`:
  - Added DatabaseCache option for multi-server deployments
  - Documented cache backend selection

### 5. Dependencies

**Removed:**
- `django-ratelimit>=4.1.0` from `requirements.txt`

**No additions needed** - Uses Django's built-in features

### 6. Documentation

**Created:**
- `CACHING_AND_RATE_LIMITING.md`: Comprehensive guide for caching and rate limiting

**Updated:**
- `LOCAL_DEPLOYMENT.md`: Updated Redis references to reflect optional status
- `README.md`: Updated prerequisites and setup instructions
- `IN_HOUSE_SETUP.md`: Updated caching section

## Migration Guide

### For Existing Deployments

1. **Update Settings:**
   - No code changes needed if using Django's cache API correctly
   - Update `CACHES` setting in your environment files
   - Remove `REDIS_URL` from environment variables (if not using Redis)

2. **Remove Redis Dependency:**
   ```bash
   pip uninstall django-ratelimit
   # Redis is optional - can keep it if you want to use it
   ```

3. **Choose Cache Backend:**
   - **Single server**: Use LocMemCache (default)
   - **Multiple servers**: Switch to DatabaseCache in production.py
   - **Want Redis**: Keep Redis and update CACHES setting

4. **Update Rate Limiting:**
   - If using `django-ratelimit` decorators, replace with custom decorators:
     ```python
     # Before
     from django_ratelimit.decorators import ratelimit
     
     # After
     from core.decorators import rate_limit_by_user
     ```

5. **Create Cache Table (if using DatabaseCache):**
   ```bash
   python manage.py createcachetable
   ```

## Benefits

✅ **No External Dependencies**: Eliminates Redis requirement  
✅ **Simpler Deployment**: Fewer services to manage  
✅ **Better Performance**: LocMemCache is faster for single-server deployments  
✅ **More Flexible**: Multiple cache backend options  
✅ **Better Control**: Custom rate limiting with full control over behavior  
✅ **Production Ready**: DatabaseCache supports multi-server deployments  

## Backward Compatibility

- ✅ **Cache API**: Fully compatible - no code changes needed
- ✅ **Rate Limiting**: Similar API, easy migration
- ⚠️ **Redis**: Still supported if you want to use it (just update CACHES setting)

## Testing

All existing cache usage should work without changes. Test:
- Cache hit/miss behavior
- Rate limiting on protected endpoints
- Cache expiration
- Multi-process behavior (if using LocMemCache)

## Performance Notes

- **LocMemCache**: Fastest, but not shared across processes
- **DatabaseCache**: Shared across servers, slightly slower
- **FileBasedCache**: Persistent, slower than memory-based

Choose based on your deployment architecture.

## Support

For questions or issues:
- See `CACHING_AND_RATE_LIMITING.md` for detailed documentation
- Check Django cache documentation: https://docs.djangoproject.com/en/stable/topics/cache/

