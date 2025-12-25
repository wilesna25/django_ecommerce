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
        user = form.save()
        login(self.request, user)
        messages.success(self.request, "Account created successfully! Welcome to NiceCommerce.")
        return redirect(self.get_success_url())


class LoginView(FormView):
    """View for user login."""
    
    template_name = 'accounts/login.html'
    form_class = LoginForm
    success_url = '/'
    
    def dispatch(self, request, *args, **kwargs):
        """Redirect if already authenticated."""
        if request.user.is_authenticated:
            return redirect(self.get_success_url())
        return super().dispatch(request, *args, **kwargs)
    
    def get_success_url(self):
        """Get redirect URL from next parameter or default."""
        next_url = self.request.GET.get('next', '/')
        return next_url
    
    def form_valid(self, form):
        """Authenticate and log in user."""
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
        
        # Set session expiry based on remember_me
        if remember_me:
            self.request.session.set_expiry(60 * 60 * 24 * 30)  # 30 days
        else:
            self.request.session.set_expiry(0)  # Session expires on browser close
        
        messages.success(self.request, f"Welcome back, {user.display_name or user.email}!")
        return redirect(self.get_success_url())


@require_http_methods(["POST", "GET"])
def logout_view(request):
    """View for user logout."""
    if request.method == 'POST' or request.user.is_authenticated:
        django_logout(request)
        messages.success(request, "You have been logged out successfully.")
    return redirect('/')


@login_required
class ProfileView(UpdateView):
    """View for viewing and updating user profile."""
    
    model = User
    form_class = ProfileUpdateForm
    template_name = 'accounts/profile.html'
    success_url = '/account/'
    
    def get_object(self):
        return self.request.user
    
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


@login_required
class AccountSettingsView(TemplateView):
    """View for account settings page."""
    template_name = 'accounts/settings.html'

