# Caching and Rate Limiting Guide

This project uses **Django's built-in cache framework** for both caching and rate limiting, eliminating the need for Redis or external dependencies.

## Cache Configuration

### Available Cache Backends

The project supports multiple cache backends depending on your deployment needs:

#### 1. **LocMemCache** (Default - Development/Single Server)
- **Best for**: Development, single-server production
- **Pros**: Fast, no setup required, zero dependencies
- **Cons**: Not shared across multiple processes/servers
- **Location**: In-memory (process-specific)

#### 2. **DatabaseCache** (Production - Multiple Servers)
- **Best for**: Production with multiple servers/workers
- **Pros**: Shared across all servers, persistent
- **Cons**: Slightly slower than LocMemCache
- **Setup**: Requires running `python manage.py createcachetable`

#### 3. **FileBasedCache** (Alternative)
- **Best for**: Simple deployments needing persistence
- **Pros**: Simple, persistent, no database table needed
- **Cons**: Slower than other options

### Current Configuration

**Development** (`settings/development.py`):
- Uses `LocMemCache` for testing cache functionality
- Can be switched to `DummyCache` to disable caching

**Production** (`settings/production.py`):
- Inherits `LocMemCache` from base settings
- Can be switched to `DatabaseCache` for multi-server deployments

**Base Settings** (`settings/base.py`):
- Default: `LocMemCache`
- Configurable via environment variables

### Switching Cache Backends

#### To use DatabaseCache (for production):

1. Update `settings/production.py`:
```python
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'cache_table',
        'KEY_PREFIX': 'nicecommerce',
        'TIMEOUT': 300,
    }
}
```

2. Create the cache table:
```bash
python manage.py createcachetable
```

3. Run migrations if needed:
```bash
python manage.py migrate
```

## Rate Limiting

### Overview

Rate limiting is implemented using Django's cache framework with two approaches:
1. **Decorator-based**: Apply to specific views
2. **Middleware-based**: Apply globally to all requests

### Configuration

Settings in `settings/base.py`:

```python
RATELIMIT_ENABLE = True  # Enable/disable rate limiting
RATELIMIT_REQUESTS_PER_MINUTE = 60  # Requests per minute per IP/user
RATELIMIT_REQUESTS_PER_HOUR = 1000  # Requests per hour per IP/user
RATELIMIT_REQUESTS_PER_DAY = 10000  # Requests per day per IP/user
RATELIMIT_PATTERNS = []  # URL patterns to rate limit (empty = all)
RATELIMIT_EXEMPT_PATTERNS = [  # URLs exempt from rate limiting
    r'^/admin/',
    r'^/static/',
    r'^/media/',
]
```

### Using Rate Limiting Decorators

#### Basic Usage

```python
from core.decorators import rate_limit, rate_limit_by_user, rate_limit_by_ip

# Rate limit by IP address (10 requests per minute)
@rate_limit(requests=10, period=60)
def my_view(request):
    ...

# Rate limit by user ID (100 requests per hour per user)
@rate_limit_by_user(requests=100, period=3600)
def api_view(request):
    ...

# Rate limit by IP (50 requests per 5 minutes)
@rate_limit_by_ip(requests=50, period=300)
def public_endpoint(request):
    ...
```

#### Advanced Usage

```python
# Custom key function
@rate_limit(
    requests=5,
    period=300,
    key_func=lambda r: f"{r.user.id}:{r.path}",
    method='POST'
)
def checkout_view(request):
    ...

# Rate limit only POST requests
@rate_limit(requests=10, period=60, method='POST')
def submit_form(request):
    ...

# Rate limit all methods
@rate_limit(requests=20, period=60, method='*')
def api_endpoint(request):
    ...

# Non-blocking rate limit (logs but doesn't block)
@rate_limit(requests=100, period=60, block=False)
def logging_view(request):
    ...
```

### Using Rate Limiting Middleware

To enable global rate limiting, uncomment in `settings/base.py`:

```python
MIDDLEWARE = [
    ...
    'core.middleware.RateLimitMiddleware',  # Uncomment this line
]
```

The middleware applies rate limits based on:
- IP address (with proxy header support)
- Per-minute, per-hour, and per-day limits
- Configurable exempt patterns

### Rate Limit Response

When rate limit is exceeded:
- **JSON requests**: Returns `{"error": "Rate limit exceeded", "message": "..."}` with status 429
- **HTML requests**: Returns plain text "Too many requests..." with status 429

## Cache Utility Functions

The `core.utils` module provides helpful cache utilities:

```python
from core.utils import (
    get_cache_key,
    cache_get_or_set,
    cache_clear_all,
    cache_get_many,
    cache_set_many,
)

# Generate consistent cache keys
key = get_cache_key('product', product_id=123, user_id=456)
# Returns: 'product:product_id:123:user_id:456'

# Get or set with automatic computation
def expensive_computation():
    # ... expensive operation
    return result

value = cache_get_or_set('expensive_key', expensive_computation, timeout=3600)

# Get multiple keys
values = cache_get_many(['key1', 'key2', 'key3'])

# Set multiple keys
cache_set_many({'key1': value1, 'key2': value2}, timeout=300)

# Clear all cache (use with caution!)
cache_clear_all()
```

## Best Practices

### Caching

1. **Use appropriate timeouts**: 
   - Frequently changing data: 60-300 seconds
   - Semi-static data: 3600+ seconds
   - Static data: 86400+ seconds

2. **Cache key naming**:
   - Use consistent prefixes: `product:123`, `user:456`
   - Include version numbers for cache invalidation
   - Use `get_cache_key()` utility for consistency

3. **Cache invalidation**:
   - Invalidate related cache when data changes
   - Use cache versioning for major changes
   - Consider TTL-based expiration for automatic cleanup

### Rate Limiting

1. **Choose appropriate limits**:
   - Public APIs: 60-100 requests/minute
   - Authenticated APIs: 100-200 requests/minute
   - Admin endpoints: Higher limits or exempt

2. **Use decorators for specific views**:
   - More granular control
   - Different limits for different endpoints
   - Better performance (only checks when needed)

3. **Use middleware for global protection**:
   - Protects all endpoints automatically
   - Good for DDoS protection
   - Can be combined with decorators

4. **Monitor rate limit hits**:
   - Check logs for rate limit warnings
   - Adjust limits based on legitimate usage patterns
   - Consider whitelisting trusted IPs

## Migration from Redis

If you were previously using Redis:

1. ✅ **Cache backend changed**: No code changes needed, Django cache API is the same
2. ✅ **Rate limiting**: Replaced `django-ratelimit` with custom decorators/middleware
3. ✅ **No Redis dependency**: Removed from `requirements.txt`
4. ✅ **Docker Compose**: Redis service is optional (can be removed if not needed)

### Removing Redis from Docker Compose

If you no longer need Redis, you can remove it from `docker-compose.yml`:

```yaml
# Remove the redis service and redis_data volume
```

## Troubleshooting

### Cache not working

1. **Check cache backend**: Verify `CACHES` setting in your environment
2. **Check cache timeout**: Ensure timeout is not 0
3. **Check cache key**: Verify keys are consistent
4. **Development**: Ensure not using `DummyCache` in development

### Rate limiting too aggressive

1. **Adjust limits**: Increase `RATELIMIT_REQUESTS_PER_MINUTE` in settings
2. **Add exemptions**: Add patterns to `RATELIMIT_EXEMPT_PATTERNS`
3. **Use decorators**: Replace middleware with view-specific decorators
4. **Disable temporarily**: Set `RATELIMIT_ENABLE = False`

### Rate limiting not working

1. **Check if enabled**: Verify `RATELIMIT_ENABLE = True`
2. **Check middleware**: Ensure middleware is in `MIDDLEWARE` list
3. **Check cache**: Rate limiting requires working cache backend
4. **Check logs**: Look for rate limit warnings in logs

## Performance Considerations

### LocMemCache
- **Memory usage**: Each process has its own cache (not shared)
- **Best for**: Single server, development
- **Limitation**: Cache not shared across Gunicorn workers

### DatabaseCache
- **Database load**: Adds queries to database
- **Best for**: Multiple servers, shared cache
- **Optimization**: Consider separate database for cache table

### FileBasedCache
- **Disk I/O**: Slower than memory-based caches
- **Best for**: Simple deployments, persistence needed
- **Optimization**: Use fast storage (SSD)

## Examples

### Example: Caching Product List

```python
from django.views.generic import ListView
from django.core.cache import cache
from core.utils import get_cache_key

class ProductListView(ListView):
    def get_queryset(self):
        # Generate cache key based on filters
        cache_key = get_cache_key(
            'products:list',
            category=self.request.GET.get('category'),
            search=self.request.GET.get('search'),
            page=self.request.GET.get('page', 1)
        )
        
        # Try to get from cache
        queryset = cache.get(cache_key)
        if queryset is None:
            queryset = Product.objects.filter(is_active=True)
            # Apply filters...
            cache.set(cache_key, list(queryset), 300)  # Cache for 5 minutes
        
        return queryset
```

### Example: Rate Limited API Endpoint

```python
from rest_framework.views import APIView
from rest_framework.response import Response
from core.decorators import rate_limit_by_user

class ProductAPIView(APIView):
    @rate_limit_by_user(requests=100, period=3600)  # 100 per hour per user
    def get(self, request):
        # Your view logic
        return Response({'data': '...'})
```

### Example: Rate Limited Login View

```python
from django.views import View
from core.decorators import rate_limit_by_ip

class LoginView(View):
    @rate_limit_by_ip(requests=5, period=300)  # 5 attempts per 5 minutes per IP
    def post(self, request):
        # Login logic
        ...
```

## Summary

✅ **No Redis required** - Uses Django's built-in cache backends  
✅ **Flexible rate limiting** - Decorators and middleware options  
✅ **Production ready** - Supports multiple cache backends  
✅ **Easy to configure** - Settings-based configuration  
✅ **Well documented** - Comprehensive utilities and examples  

For questions or issues, refer to Django's cache documentation: https://docs.djangoproject.com/en/stable/topics/cache/

