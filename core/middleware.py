"""
Custom middleware for authentication and authorization.
"""

from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import logout


class AuthenticationRequiredMiddleware(MiddlewareMixin):
    """
    Middleware that redirects unauthenticated users away from protected routes.
    
    Protected routes:
    - /account/*
    - /checkout/*
    """
    
    PROTECTED_PATHS = [
        '/account',
        '/checkout',
    ]
    
    def process_request(self, request):
        """Check if user needs to be authenticated for this path."""
        if not request.user.is_authenticated:
            path = request.path
            if any(path.startswith(protected) for protected in self.PROTECTED_PATHS):
                login_url = reverse('accounts:login')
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
            redirect_url = f"{login_url}?next={path}"
            return redirect(redirect_url)
        
        # Check staff/admin role
        if not request.user.is_staff and not request.user.is_superuser:
            # Redirect to home with error message
            from django.contrib import messages
            messages.error(request, "You do not have permission to access this area.")
            return redirect('/')
        
        return None

