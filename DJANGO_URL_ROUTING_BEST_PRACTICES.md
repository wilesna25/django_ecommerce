# Django URL Routing Best Practices

## Table of Contents
1. [Core Principles](#core-principles)
2. [URL Pattern Design](#url-pattern-design)
3. [Named URLs and Reverse Resolution](#named-urls-and-reverse-resolution)
4. [Redirects and Success URLs](#redirects-and-success-urls)
5. [Middleware and URL Protection](#middleware-and-url-protection)
6. [Testing URL Routing](#testing-url-routing)
7. [Common Pitfalls and How to Avoid Them](#common-pitfalls-and-how-to-avoid-them)
8. [Code Examples](#code-examples)

---

## Core Principles

### 1. **Consistency is Key**
Always use consistent URL naming conventions throughout your application:
- Use **plural nouns** for resource collections: `/accounts/`, `/products/`, `/orders/`
- Use **singular nouns** for specific actions: `/accounts/profile/`, `/products/detail/`
- Maintain consistency between URL patterns, middleware, and views

### 2. **Use Named URLs**
Always use named URL patterns instead of hardcoded paths:
- Makes refactoring easier
- Prevents typos and mismatches
- Works better with internationalization
- Easier to test

### 3. **Avoid Catch-All Patterns at Root**
Catch-all patterns (like `<slug:slug>/`) at the root level can interfere with other routes:
- Place specific patterns before catch-all patterns
- Use more specific patterns when possible
- Document catch-all patterns clearly

### 4. **Centralize URL Configuration**
Keep URL patterns organized and centralized:
- Use `include()` to organize by app
- Group related URLs together
- Document URL patterns

---

## URL Pattern Design

### ✅ Good URL Patterns

```python
# nicecommerce/urls.py
urlpatterns = [
    # Specific patterns first
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),  # ✅ Plural, clear
    path('products/', include('products.urls')),
    
    # Catch-all patterns last (if necessary)
    path('', include('products.urls')),  # ⚠️ Use with caution
]
```

### ❌ Bad URL Patterns

```python
# ❌ Inconsistent naming
path('account/', include('accounts.urls')),  # Singular, but views use plural

# ❌ Catch-all before specific patterns
path('', include('products.urls')),  # This will catch everything!
path('accounts/', include('accounts.urls')),  # Never reached

# ❌ Hardcoded paths in views
success_url = '/account/'  # ❌ Hardcoded, inconsistent
```

### Best Practices for URL Patterns

1. **Order Matters**: Place specific patterns before general ones
2. **Use Namespaces**: Group related URLs with `app_name`
3. **Be Explicit**: Use clear, descriptive URL patterns
4. **Avoid Ambiguity**: Don't create patterns that might conflict

---

## Named URLs and Reverse Resolution

### ✅ Always Use Named URLs

```python
# accounts/urls.py
app_name = 'accounts'  # ✅ Define namespace

urlpatterns = [
    path('profile/', views.ProfileView.as_view(), name='profile'),  # ✅ Named URL
    path('login/', views.LoginView.as_view(), name='login'),
]
```

### ✅ Use reverse() in Code

```python
# accounts/views.py
from django.urls import reverse

class ProfileView(UpdateView):
    def get_success_url(self):
        return reverse('accounts:profile')  # ✅ Uses named URL
```

### ❌ Avoid Hardcoded Paths

```python
# ❌ Bad: Hardcoded path
class ProfileView(UpdateView):
    success_url = '/account/'  # ❌ Hardcoded, fragile

# ❌ Bad: String concatenation
def get_success_url(self):
    return f'/account/profile/'  # ❌ Hardcoded, fragile
```

### Benefits of Named URLs

1. **Refactoring Safety**: Change URL pattern without breaking code
2. **Type Safety**: `NoReverseMatch` exception if URL doesn't exist
3. **Self-Documenting**: URL names explain intent
4. **Maintainability**: Centralized URL management

---

## Redirects and Success URLs

### ✅ Correct Redirect Implementation

```python
# accounts/views.py
class ProfileView(UpdateView):
    model = User
    form_class = ProfileUpdateForm
    success_url = None  # ✅ Will use get_success_url()
    
    def get_success_url(self):
        """Return the URL to redirect to after successful form submission."""
        return reverse('accounts:profile')  # ✅ Uses named URL
    
    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully!")
        return super().form_valid(form)
```

### ❌ Incorrect Redirect Implementation

```python
# ❌ Bad: Hardcoded success_url
class ProfileView(UpdateView):
    success_url = '/account/'  # ❌ Hardcoded, wrong path

# ❌ Bad: Hardcoded in form_valid
def form_valid(self, form):
    # ... save form ...
    return redirect('/account/')  # ❌ Hardcoded path
```

### Redirect Best Practices

1. **Use `get_success_url()` method**: More flexible than `success_url` attribute
2. **Use `reverse()` with named URLs**: Don't hardcode paths
3. **Consider context**: Redirect based on request context when needed
4. **Handle edge cases**: Account for different scenarios (AJAX, next parameter, etc.)

---

## Middleware and URL Protection

### ✅ Correct Middleware Configuration

```python
# core/middleware.py
class AuthenticationRequiredMiddleware(MiddlewareMixin):
    """
    Middleware that redirects unauthenticated users away from protected routes.
    """
    
    PROTECTED_PATHS = [
        '/accounts',  # ✅ Matches actual URL pattern
        '/checkout',
    ]
    
    def process_request(self, request):
        if not request.user.is_authenticated:
            path = request.path
            if any(path.startswith(protected) for protected in self.PROTECTED_PATHS):
                login_url = reverse('accounts:login')  # ✅ Uses reverse()
                redirect_url = f"{login_url}?next={path}"
                return redirect(redirect_url)
        return None
```

### ❌ Incorrect Middleware Configuration

```python
# ❌ Bad: Doesn't match actual URL patterns
PROTECTED_PATHS = [
    '/account',  # ❌ Singular, but URLs use plural /accounts/
    '/checkout',
]

# ❌ Bad: Hardcoded login URL
login_url = '/accounts/login/'  # ❌ Should use reverse()
```

### Middleware Best Practices

1. **Match URL Patterns**: Protected paths should match actual URL patterns exactly
2. **Use reverse()**: Don't hardcode redirect URLs
3. **Handle Edge Cases**: Prevent redirect loops, handle AJAX requests
4. **Document Protected Paths**: Clear documentation of what's protected

---

## Testing URL Routing

### ✅ Comprehensive URL Testing

```python
# tests/accounts/test_url_routing.py
class TestURLPatterns:
    def test_profile_url_exists(self):
        """Test that accounts:profile URL pattern exists."""
        url = reverse('accounts:profile')
        assert url == '/accounts/profile/'
    
    def test_profile_url_resolves_to_correct_view(self):
        """Test that /accounts/profile/ resolves to ProfileView."""
        resolved = resolve('/accounts/profile/')
        assert resolved.func.view_class == ProfileView
    
    def test_accounts_urls_are_consistent(self):
        """Test that all accounts URLs use plural /accounts/ prefix."""
        account_urls = ['accounts:login', 'accounts:profile', ...]
        for url_name in account_urls:
            url = reverse(url_name)
            assert url.startswith('/accounts/')
```

### Test Coverage Areas

1. **URL Resolution**: Test that URLs resolve to correct views
2. **Reverse Resolution**: Test that named URLs reverse correctly
3. **Redirect Behavior**: Test redirect URLs after form submissions
4. **Middleware Protection**: Test that protected URLs require authentication
5. **Error Handling**: Test 404s for invalid URLs

---

## Common Pitfalls and How to Avoid Them

### Pitfall 1: URL Pattern Mismatch

**Problem:**
```python
# urls.py
path('accounts/', include('accounts.urls'))  # Plural

# views.py
success_url = '/account/'  # ❌ Singular - doesn't match!
```

**Solution:**
```python
# views.py
def get_success_url(self):
    return reverse('accounts:profile')  # ✅ Uses named URL
```

### Pitfall 2: Catch-All Pattern Conflicts

**Problem:**
```python
# urls.py
urlpatterns = [
    path('', include('products.urls')),  # ❌ Catches everything!
    path('accounts/', include('accounts.urls')),  # Never reached
]

# products/urls.py
path('<slug:slug>/', views.ProductDetailView)  # ❌ Catches /account/
```

**Solution:**
```python
# urls.py
urlpatterns = [
    path('accounts/', include('accounts.urls')),  # ✅ Specific first
    path('products/', include('products.urls')),
    path('', include('products.urls')),  # ✅ Catch-all last
]
```

### Pitfall 3: Hardcoded URLs in Multiple Places

**Problem:**
```python
# views.py
success_url = '/account/'  # ❌ Hardcoded

# middleware.py
PROTECTED_PATHS = ['/account']  # ❌ Hardcoded

# templates
<a href="/account/">Profile</a>  # ❌ Hardcoded
```

**Solution:**
```python
# views.py
def get_success_url(self):
    return reverse('accounts:profile')  # ✅ Named URL

# middleware.py
PROTECTED_PATHS = ['/accounts']  # ✅ Match actual pattern

# templates
<a href="{% url 'accounts:profile' %}">Profile</a>  # ✅ Template tag
```

### Pitfall 4: Inconsistent URL Naming

**Problem:**
```python
# Some files use singular
path('account/', ...)  # ❌

# Other files use plural
path('accounts/', ...)  # ✅
```

**Solution:**
- Establish URL naming conventions at project start
- Use linters or tests to enforce consistency
- Document conventions in project README

---

## Code Examples

### Example 1: Complete Profile View Implementation

```python
# accounts/views.py
from django.urls import reverse
from django.views.generic import UpdateView
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.contrib import messages

@method_decorator(login_required, name='dispatch')
class ProfileView(UpdateView):
    """View for viewing and updating user profile."""
    
    model = User
    form_class = ProfileUpdateForm
    template_name = 'accounts/profile.html'
    success_url = None  # ✅ Will use get_success_url()
    
    def get_object(self):
        """Return the current user."""
        return self.request.user
    
    def get_success_url(self):
        """Return the URL to redirect to after successful form submission."""
        return reverse('accounts:profile')  # ✅ Uses named URL
    
    def form_valid(self, form):
        """Handle valid form submission."""
        messages.success(self.request, "Profile updated successfully!")
        return super().form_valid(form)
```

### Example 2: URL Configuration

```python
# accounts/urls.py
from django.urls import path
from . import views

app_name = 'accounts'  # ✅ Define namespace

urlpatterns = [
    path('login/', views.LoginView.as_view(), name='login'),
    path('signup/', views.SignUpView.as_view(), name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.ProfileView.as_view(), name='profile'),  # ✅ Named URL
    path('password-change/', views.password_change_view, name='password_change'),
    path('settings/', views.AccountSettingsView.as_view(), name='settings'),
]
```

### Example 3: Middleware Implementation

```python
# core/middleware.py
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin

class AuthenticationRequiredMiddleware(MiddlewareMixin):
    """
    Middleware that redirects unauthenticated users away from protected routes.
    
    Protected routes:
    - /accounts/* (authentication required)
    - /checkout/* (authentication required)
    """
    
    PROTECTED_PATHS = [
        '/accounts',  # ✅ Matches actual URL pattern
        '/checkout',
    ]
    
    def process_request(self, request):
        """Check if user needs to be authenticated for this path."""
        if not request.user.is_authenticated:
            path = request.path
            if any(path.startswith(protected) for protected in self.PROTECTED_PATHS):
                login_url = reverse('accounts:login')  # ✅ Uses reverse()
                # Prevent redirect loops
                if path.startswith(login_url):
                    return None
                # Add next parameter to redirect back after login
                redirect_url = f"{login_url}?next={path}"
                return redirect(redirect_url)
        return None
```

### Example 4: Template Usage

```django
{# templates/accounts/profile.html #}
{# ✅ Good: Uses URL template tag #}
<a href="{% url 'accounts:profile' %}">View Profile</a>

{# ❌ Bad: Hardcoded URL #}
<a href="/account/">View Profile</a>
```

### Example 5: Test Implementation

```python
# tests/accounts/test_url_routing.py
import pytest
from django.urls import reverse, resolve
from accounts.views import ProfileView

class TestURLPatterns:
    def test_profile_url_exists(self):
        """Test that accounts:profile URL pattern exists."""
        url = reverse('accounts:profile')
        assert url == '/accounts/profile/'
    
    def test_profile_url_resolves_to_correct_view(self):
        """Test that /accounts/profile/ resolves to ProfileView."""
        resolved = resolve('/accounts/profile/')
        assert resolved.func.view_class == ProfileView
        assert resolved.url_name == 'profile'
        assert resolved.namespace == 'accounts'
    
    def test_accounts_urls_are_consistent(self):
        """Test that all accounts URLs use plural /accounts/ prefix."""
        account_urls = [
            'accounts:login',
            'accounts:signup',
            'accounts:profile',
        ]
        
        for url_name in account_urls:
            url = reverse(url_name)
            assert url.startswith('/accounts/'), \
                f"URL {url_name} should start with /accounts/"
```

---

## Summary Checklist

Use this checklist when working with Django URLs:

- [ ] Use named URL patterns (`name='...'`) for all URLs
- [ ] Use `reverse()` instead of hardcoded paths in views
- [ ] Use `{% url %}` template tag instead of hardcoded paths in templates
- [ ] Define `app_name` in URL configuration files
- [ ] Use consistent URL naming (plural for collections)
- [ ] Place specific URL patterns before catch-all patterns
- [ ] Match middleware protected paths to actual URL patterns
- [ ] Use `get_success_url()` method instead of `success_url` attribute when dynamic
- [ ] Test URL resolution and reverse resolution
- [ ] Document URL patterns and their purposes
- [ ] Avoid catch-all patterns at root level when possible
- [ ] Handle edge cases (redirect loops, AJAX requests, etc.)

---

## Additional Resources

- [Django URL Dispatcher Documentation](https://docs.djangoproject.com/en/stable/topics/http/urls/)
- [Django URL Namespaces Documentation](https://docs.djangoproject.com/en/stable/topics/http/urls/#url-namespaces-and-included-urlconfs)
- [Django reverse() Documentation](https://docs.djangoproject.com/en/stable/ref/urlresolvers/#django.urls.reverse)

