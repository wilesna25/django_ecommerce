"""
Custom middleware for authentication, authorization, and rate limiting.
"""

from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import logout
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.conf import settings
import re
import logging

logger = logging.getLogger(__name__)


class AuthenticationRequiredMiddleware(MiddlewareMixin):
    """
    Middleware that redirects unauthenticated users away from protected routes.
    
    Protected routes:
    - /accounts/* (authentication required)
    - /checkout/* (authentication required)
    """
    
    PROTECTED_PATHS = [
        '/accounts',
        '/checkout',
    ]
    
    def process_request(self, request):
        """Check if user needs to be authenticated for this path."""
        if not request.user.is_authenticated:
            path = request.path
            if any(path.startswith(protected) for protected in self.PROTECTED_PATHS):
                login_url = reverse('accounts:login')
                # Prevent redirect loops - don't redirect to login if already going there
                if path.startswith(login_url):
                    return None
                # Add next parameter to redirect back after login
                redirect_url = f"{login_url}?next={path}"
                return redirect(redirect_url)
        return None


class AdminRequiredMiddleware(MiddlewareMixin):
    """
    Middleware that ensures only staff users can access admin routes.
    
    Admin routes:
    - /admin-panel/*
    """
    
    ADMIN_PATHS = [
        '/admin-panel',
    ]
    
    def process_request(self, request):
        """Check if user has admin access for this path."""
        path = request.path
        
        # Skip if not an admin path
        if not any(path.startswith(admin_path) for admin_path in self.ADMIN_PATHS):
            return None
        
        # Check authentication
        if not request.user.is_authenticated:
            login_url = reverse('accounts:login')
            # Prevent redirect loops - don't redirect to login if already going there
            if path.startswith(login_url):
                return None
            redirect_url = f"{login_url}?next={path}"
            return redirect(redirect_url)
        
        # Check staff/admin role
        # Allow access if user is staff, superuser, or has admin role
        has_staff_access = (
            request.user.is_staff or 
            request.user.is_superuser or 
            (hasattr(request.user, 'role') and request.user.role == 'admin')
        )
        
        if not has_staff_access:
            # Redirect to home with error message
            from django.contrib import messages
            messages.error(request, "You do not have permission to access this area.")
            return redirect('/')
        
        return None


class RateLimitMiddleware(MiddlewareMixin):
    """
    Global rate limiting middleware using Django's built-in cache.
    Applies rate limiting to all requests or specific URL patterns.
    
    Configuration in settings:
    - RATELIMIT_ENABLE: Enable/disable rate limiting (default: True)
    - RATELIMIT_REQUESTS_PER_MINUTE: Requests per minute (default: 60)
    - RATELIMIT_REQUESTS_PER_HOUR: Requests per hour (default: 1000)
    - RATELIMIT_REQUESTS_PER_DAY: Requests per day (default: 10000)
    - RATELIMIT_PATTERNS: List of regex patterns to rate limit (empty = all URLs)
    - RATELIMIT_EXEMPT_PATTERNS: List of regex patterns to exempt from rate limiting
    """
    
    def process_request(self, request):
        """Check rate limits for the request."""
        # Check if rate limiting is enabled
        if not getattr(settings, 'RATELIMIT_ENABLE', True):
            return None
        
        path = request.path
        
        # Check exempt patterns
        exempt_patterns = getattr(settings, 'RATELIMIT_EXEMPT_PATTERNS', [])
        for pattern in exempt_patterns:
            if re.match(pattern, path):
                return None
        
        # Check if this path should be rate limited
        limit_patterns = getattr(settings, 'RATELIMIT_PATTERNS', [])
        if limit_patterns:
            should_limit = False
            for pattern in limit_patterns:
                if re.match(pattern, path):
                    should_limit = True
                    break
            if not should_limit:
                return None
        
        # Generate cache keys based on IP address
        ip_address = request.META.get('REMOTE_ADDR', 'unknown')
        # Try to get real IP from proxy headers
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0].strip()
        
        # Get rate limit settings
        requests_per_minute = getattr(settings, 'RATELIMIT_REQUESTS_PER_MINUTE', 60)
        requests_per_hour = getattr(settings, 'RATELIMIT_REQUESTS_PER_HOUR', 1000)
        requests_per_day = getattr(settings, 'RATELIMIT_REQUESTS_PER_DAY', 10000)
        
        # Check per-minute limit
        minute_key = f"ratelimit:middleware:minute:{ip_address}"
        minute_count = cache.get(minute_key, 0)
        
        if minute_count >= requests_per_minute:
            logger.warning(f"Rate limit exceeded (minute) for IP {ip_address} on {path}")
            return self._rate_limit_response(request)
        
        # Check per-hour limit
        hour_key = f"ratelimit:middleware:hour:{ip_address}"
        hour_count = cache.get(hour_key, 0)
        
        if hour_count >= requests_per_hour:
            logger.warning(f"Rate limit exceeded (hour) for IP {ip_address} on {path}")
            return self._rate_limit_response(request)
        
        # Check per-day limit
        day_key = f"ratelimit:middleware:day:{ip_address}"
        day_count = cache.get(day_key, 0)
        
        if day_count >= requests_per_day:
            logger.warning(f"Rate limit exceeded (day) for IP {ip_address} on {path}")
            return self._rate_limit_response(request)
        
        # Increment counters
        if minute_count == 0:
            cache.set(minute_key, 1, 60)  # 60 seconds
        else:
            cache.set(minute_key, minute_count + 1, 60)
        
        if hour_count == 0:
            cache.set(hour_key, 1, 3600)  # 1 hour
        else:
            cache.set(hour_key, hour_count + 1, 3600)
        
        if day_count == 0:
            cache.set(day_key, 1, 86400)  # 24 hours
        else:
            cache.set(day_key, day_count + 1, 86400)
        
        return None
    
    def _rate_limit_response(self, request):
        """Generate rate limit exceeded response."""
        if request.headers.get('Accept', '').startswith('application/json'):
            return JsonResponse(
                {
                    'error': 'Rate limit exceeded',
                    'message': 'Too many requests. Please try again later.'
                },
                status=429
            )
        return HttpResponse(
            'Too many requests. Please try again later.',
            status=429,
            content_type='text/plain'
        )

