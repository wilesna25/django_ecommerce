"""
Views for user authentication and account management.
"""

from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout as django_logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views.generic import FormView, TemplateView, UpdateView
from django.conf import settings

from .forms import SignUpForm, LoginForm, ProfileUpdateForm, PasswordChangeForm
from .models import User, PasswordResetToken
from core.utils import generate_secure_token
from core.decorators import rate_limit_by_ip
from django.conf import settings
from cart.services import CartService


@method_decorator(
    rate_limit_by_ip(
        requests=getattr(settings, 'RATELIMIT_SIGNUP_ATTEMPTS', 5),
        period=getattr(settings, 'RATELIMIT_SIGNUP_PERIOD', 900),
        block=True
    ),
    name='dispatch'
)
class SignUpView(FormView):
    """View for user registration."""
    
    template_name = 'accounts/signup.html'
    form_class = SignUpForm
    success_url = '/'
    
    def dispatch(self, request, *args, **kwargs):
        """Redirect if already authenticated."""
        if request.user.is_authenticated:
            return redirect('/')
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        """Create user and log them in."""
        # Store session key before login (needed for cart merging)
        session_key = self.request.session.session_key
        
        user = form.save()
        login(self.request, user)
        
        # Merge session cart into user cart if session cart exists
        if session_key:
            try:
                CartService.merge_cart_on_login(user, session_key)
            except Exception:
                # Silently fail if cart merge fails (not critical for signup)
                # Log the error in production
                pass
        
        messages.success(self.request, "Account created successfully! Welcome to NiceCommerce.")
        return redirect(self.get_success_url())


@method_decorator(
    rate_limit_by_ip(
        requests=getattr(settings, 'RATELIMIT_LOGIN_ATTEMPTS', 5),
        period=getattr(settings, 'RATELIMIT_LOGIN_PERIOD', 900),
        block=True
    ),
    name='dispatch'
)
class LoginView(FormView):
    """View for user login."""
    
    template_name = 'accounts/login.html'
    form_class = LoginForm
    success_url = '/'
    
    def dispatch(self, request, *args, **kwargs):
        """Redirect if already authenticated."""
        if request.user.is_authenticated:
            # Ignore next parameter when redirecting authenticated users to avoid loops
            return redirect('/')
        return super().dispatch(request, *args, **kwargs)
    
    def get_success_url(self):
        """Get redirect URL from next parameter or default."""
        next_url = self.request.GET.get('next', '/')
        # Prevent redirect loops by ensuring next is not the login page
        login_url = reverse('accounts:login')
        # Normalize URLs by removing trailing slashes for comparison
        login_url_normalized = login_url.rstrip('/')
        next_url_normalized = next_url.split('?')[0].rstrip('/')
        
        # Check if next points to login page (with or without trailing slash, with or without query params)
        if (next_url_normalized == login_url_normalized or 
            next_url.startswith(login_url) or 
            next_url.startswith(login_url + '/')):
            return '/'
        return next_url
    
    def form_valid(self, form):
        """Authenticate and log in user."""
        # Store session key before login (needed for cart merging)
        session_key = self.request.session.session_key
        
        email = form.cleaned_data['email']
        password = form.cleaned_data['password']
        remember_me = form.cleaned_data.get('remember_me', False)
        
        user = authenticate(request=self.request, username=email, password=password)
        
        if user is None:
            form.add_error(None, "Invalid email or password.")
            return self.form_invalid(form)
        
        if not user.is_active:
            form.add_error(None, "Your account is inactive. Please contact support.")
            return self.form_invalid(form)
        
        # Update last login
        user.last_login_at = timezone.now()
        user.save(update_fields=['last_login_at'])
        
        # Log in user
        login(self.request, user)
        
        # Merge session cart into user cart if session cart exists
        # This ensures cart items added while logged out are preserved after login
        if session_key:
            try:
                CartService.merge_cart_on_login(user, session_key)
            except Exception:
                # Silently fail if cart merge fails (not critical for login)
                # In production, log this error for monitoring
                pass
        
        # Set session expiry based on remember_me
        if remember_me:
            self.request.session.set_expiry(60 * 60 * 24 * 30)  # 30 days
        else:
            self.request.session.set_expiry(0)  # Session expires on browser close
        
        messages.success(self.request, f"Welcome back, {user.display_name or user.email}!")
        return redirect(self.get_success_url())


@require_http_methods(["POST", "GET"])
def logout_view(request):
    """
    View for user logout.
    
    This view properly clears all session data and authentication:
    1. Logs out the user (clears authentication)
    2. Flushes the entire session (clears all session data)
    3. Deletes the session cookie
    4. Clears any session-based cart data
    
    Security Best Practices:
    - Flushes session to prevent session fixation attacks
    - Clears all session data, not just authentication
    - Works with both POST and GET (for convenience, but POST is preferred)
    """
    # Only process logout if user is authenticated or if it's a POST request
    if request.user.is_authenticated or request.method == 'POST':
        # Store session key before logout (needed for cart cleanup)
        session_key = request.session.session_key
        
        # Step 1: Log out the user (clears authentication)
        django_logout(request)
        
        # Step 2: Flush the entire session to clear all session data
        # This prevents session data from persisting after logout
        request.session.flush()
        
        # Step 3: Create a new empty session to prevent session fixation
        # This ensures a fresh session is created for the next request
        request.session.create()
        
        # Step 4: Clear any session-based cart data (optional cleanup)
        # This prevents cart data from being associated with the old session
        if session_key:
            try:
                from cart.models import Cart
                Cart.objects.filter(session_key=session_key).delete()
            except Exception:
                # Silently fail if cart cleanup fails (not critical)
                pass
        
        messages.success(request, "You have been logged out successfully.")
    
    return redirect('/')


@method_decorator(login_required, name='dispatch')
class ProfileView(UpdateView):
    """View for viewing and updating user profile."""
    
    model = User
    form_class = ProfileUpdateForm
    template_name = 'accounts/profile.html'
    success_url = None  # Will be set via get_success_url() to use reverse()
    
    def get_object(self):
        return self.request.user
    
    def get_success_url(self):
        """Return the URL to redirect to after successful form submission."""
        return reverse('accounts:profile')
    
    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully!")
        return super().form_valid(form)


@login_required
@require_http_methods(["GET", "POST"])
def password_change_view(request):
    """View for changing password."""
    if request.method == 'GET':
        form = PasswordChangeForm(user=request.user)
        return render(request, 'accounts/password_change.html', {'form': form})
    
    form = PasswordChangeForm(user=request.user, data=request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "Your password has been changed successfully.")
        return redirect('accounts:profile')
    
    return render(request, 'accounts/password_change.html', {'form': form})


@rate_limit_by_ip(
    requests=getattr(settings, 'RATELIMIT_PASSWORD_RESET', 3),
    period=getattr(settings, 'RATELIMIT_PASSWORD_RESET_PERIOD', 3600),
    block=True
)
@require_http_methods(["GET", "POST"])
def password_reset_request_view(request):
    """View for requesting password reset."""
    if request.method == 'GET':
        return render(request, 'accounts/password_reset_request.html')
    
    email = request.POST.get('email', '').strip().lower()
    
    if not email:
        messages.error(request, "Please provide an email address.")
        return render(request, 'accounts/password_reset_request.html')
    
    try:
        user = User.objects.get(email=email, is_active=True)
        
        # Invalidate existing tokens
        PasswordResetToken.objects.filter(user=user, used=False).update(used=True)
        
        # Create new token
        token = generate_secure_token(32)
        expires_at = timezone.now() + timezone.timedelta(hours=1)
        
        PasswordResetToken.objects.create(
            user=user,
            token=token,
            expires_at=expires_at
        )
        
        # TODO: Send email with reset link
        reset_url = f"{settings.APP_URL}/accounts/password-reset/{token}/"
        messages.info(request, f"Password reset link: {reset_url}")
        # In production, send email instead of showing URL
        # send_password_reset_email(user.email, reset_url)
        
    except User.DoesNotExist:
        # Don't reveal if email exists (security best practice)
        pass
    
    messages.success(
        request,
        "If an account with that email exists, a password reset link has been sent."
    )
    return redirect('accounts:login')


@require_http_methods(["GET", "POST"])
def password_reset_confirm_view(request, token):
    """View for confirming password reset."""
    try:
        reset_token = PasswordResetToken.objects.get(
            token=token,
            used=False,
            expires_at__gt=timezone.now()
        )
    except PasswordResetToken.DoesNotExist:
        messages.error(request, "Invalid or expired password reset token.")
        return redirect('accounts:password_reset_request')
    
    if request.method == 'GET':
        return render(request, 'accounts/password_reset_confirm.html', {'token': token})
    
    password = request.POST.get('password', '')
    password_confirm = request.POST.get('password_confirm', '')
    
    if not password or len(password) < 8:
        messages.error(request, "Password must be at least 8 characters long.")
        return render(request, 'accounts/password_reset_confirm.html', {'token': token})
    
    if password != password_confirm:
        messages.error(request, "Passwords do not match.")
        return render(request, 'accounts/password_reset_confirm.html', {'token': token})
    
    # Update password
    user = reset_token.user
    user.set_password(password)
    user.save()
    
    # Mark token as used
    reset_token.used = True
    reset_token.save()
    
    messages.success(request, "Your password has been reset. You can now log in.")
    return redirect('accounts:login')


@method_decorator(login_required, name='dispatch')
class AccountSettingsView(TemplateView):
    """View for account settings page."""
    template_name = 'accounts/settings.html'

