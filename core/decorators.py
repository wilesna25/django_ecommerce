"""
Custom decorators for views and functions.
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.core.exceptions import PermissionDenied


def staff_required(view_func):
    """
    Decorator that requires user to be staff or superuser.
    """
    return user_passes_test(
        lambda u: u.is_active and (u.is_staff or u.is_superuser),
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

