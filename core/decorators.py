"""
Custom decorators for views and functions.
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def staff_required(view_func):
    """
    Decorator that requires user to be staff, superuser, or have admin role.
    
    Checks:
    - is_staff (Django's built-in staff flag)
    - is_superuser (Django's built-in superuser flag)
    - role == 'admin' (custom role field)
    """
    return user_passes_test(
        lambda u: u.is_active and (
            u.is_staff or 
            u.is_superuser or 
            (hasattr(u, 'role') and u.role == 'admin')
        ),
        login_url='/accounts/login/',
        redirect_field_name='next'
    )(view_func)


def admin_required(view_func):
    """
    Decorator that requires user to be superuser.
    """
    return user_passes_test(
        lambda u: u.is_active and u.is_superuser,
        login_url='/accounts/login/',
        redirect_field_name='next'
    )(view_func)


def role_required(*allowed_roles):
    """
    Decorator that requires user to have one of the specified roles.
    
    Usage:
        @role_required('super_admin', 'sales_manager')
        def my_view(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.error(request, "Please log in to access this page.")
                return redirect('accounts:login')
            
            # Check if user has staff role attribute
            if hasattr(request.user, 'staff_role'):
                if request.user.staff_role not in allowed_roles:
                    messages.error(request, "You do not have permission to access this page.")
                    raise PermissionDenied
            
            # Also allow superusers
            if not request.user.is_superuser and not hasattr(request.user, 'staff_role'):
                messages.error(request, "You do not have permission to access this page.")
                raise PermissionDenied
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def rate_limit(requests=60, period=60, key_func=None, block=True, method='GET'):
    """
    Rate limiting decorator using Django's cache framework.
    
    Args:
        requests: Number of requests allowed in the time period
        period: Time period in seconds
        key_func: Optional function to generate cache key (default: uses IP + view name)
        block: If True, returns 429 error, if False, just logs the attempt
        method: HTTP method to rate limit (default: 'GET', use '*' for all methods)
    
    Usage:
        @rate_limit(requests=10, period=60)  # 10 requests per minute
        def my_view(request):
            ...
        
        @rate_limit(requests=100, period=3600, key_func=lambda r: r.user.id)  # 100 per hour per user
        def my_view(request):
            ...
        
        @rate_limit(requests=5, period=300, method='POST')  # 5 POST requests per 5 minutes
        def api_endpoint(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Check if rate limiting is enabled
            if not getattr(settings, 'RATELIMIT_ENABLE', True):
                return view_func(request, *args, **kwargs)
            
            # Check HTTP method
            if method != '*' and request.method != method:
                return view_func(request, *args, **kwargs)
            
            # Generate cache key
            if key_func:
                try:
                    cache_key_base = key_func(request)
                except Exception as e:
                    logger.warning(f"Error in rate limit key_func: {e}")
                    cache_key_base = f"ip:{request.META.get('REMOTE_ADDR', 'unknown')}"
            else:
                # Default: use IP address
                ip_address = request.META.get('REMOTE_ADDR', 'unknown')
                # Try to get real IP from proxy headers
                x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
                if x_forwarded_for:
                    ip_address = x_forwarded_for.split(',')[0].strip()
                cache_key_base = f"ip:{ip_address}"
            
            cache_key = f"ratelimit:{cache_key_base}:{view_func.__name__}:{method}:{period}"
            
            # Get current count
            current_count = cache.get(cache_key, 0)
            
            if current_count >= requests:
                logger.warning(
                    f"Rate limit exceeded for {cache_key_base} on {view_func.__name__}: "
                    f"{current_count}/{requests} requests in {period}s"
                )
                if block:
                    if request.headers.get('Accept', '').startswith('application/json'):
                        return JsonResponse(
                            {'error': 'Rate limit exceeded. Please try again later.'},
                            status=429
                        )
                    return HttpResponse(
                        'Rate limit exceeded. Please try again later.',
                        status=429,
                        content_type='text/plain'
                    )
                # If not blocking, just log and continue
            
            # Increment counter
            if current_count == 0:
                # First request in this period, set with timeout
                cache.set(cache_key, 1, period)
            else:
                # Increment existing counter
                cache.set(cache_key, current_count + 1, period)
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def rate_limit_by_user(requests=60, period=60, block=True):
    """
    Rate limiting decorator that uses user ID as key (for authenticated users).
    Falls back to IP address for anonymous users.
    
    Usage:
        @rate_limit_by_user(requests=20, period=60)  # 20 requests per minute per user
        def my_view(request):
            ...
    """
    def key_func(request):
        if request.user.is_authenticated:
            return f"user:{request.user.id}"
        else:
            ip_address = request.META.get('REMOTE_ADDR', 'unknown')
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip_address = x_forwarded_for.split(',')[0].strip()
            return f"ip:{ip_address}"
    
    return rate_limit(requests=requests, period=period, key_func=key_func, block=block)


def rate_limit_by_ip(requests=60, period=60, block=True):
    """
    Rate limiting decorator that uses IP address as key.
    
    Usage:
        @rate_limit_by_ip(requests=100, period=3600)  # 100 requests per hour per IP
        def my_view(request):
            ...
    """
    def key_func(request):
        ip_address = request.META.get('REMOTE_ADDR', 'unknown')
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0].strip()
        return f"ip:{ip_address}"
    
    return rate_limit(requests=requests, period=period, key_func=key_func, block=block)

