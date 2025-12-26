"""
Unit tests for URL routing in accounts app.

Tests cover:
- URL pattern matching
- Named URL reverse resolution
- ProfileView redirect behavior
- URL consistency checks
"""

import pytest
from django.urls import reverse, resolve, NoReverseMatch
from django.http import Http404
from django.test import RequestFactory

from accounts.views import ProfileView
from accounts.models import User


class TestURLPatterns:
    """Test URL pattern definitions and resolution."""
    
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
    
    def test_login_url_exists(self):
        """Test that accounts:login URL pattern exists."""
        url = reverse('accounts:login')
        assert url == '/accounts/login/'
    
    def test_signup_url_exists(self):
        """Test that accounts:signup URL pattern exists."""
        url = reverse('accounts:signup')
        assert url == '/accounts/signup/'
    
    def test_logout_url_exists(self):
        """Test that accounts:logout URL pattern exists."""
        url = reverse('accounts:logout')
        assert url == '/accounts/logout/'
    
    def test_accounts_urls_are_consistent(self):
        """Test that all accounts URLs use plural /accounts/ prefix."""
        account_urls = [
            'accounts:login',
            'accounts:signup',
            'accounts:logout',
            'accounts:profile',
            'accounts:password_change',
            'accounts:password_reset_request',
            'accounts:settings',
        ]
        
        for url_name in account_urls:
            url = reverse(url_name)
            assert url.startswith('/accounts/'), \
                f"URL {url_name} ({url}) should start with /accounts/"
    
    def test_account_singular_does_not_resolve_to_profile(self):
        """Test that /account/ (singular) does NOT resolve to ProfileView."""
        with pytest.raises(Http404):
            resolve('/account/')
    
    def test_account_singular_does_not_match_accounts_pattern(self):
        """Test that /account/ does not match the /accounts/ pattern."""
        # This should not match accounts URLs
        try:
            resolved = resolve('/account/')
            # If it resolves, it shouldn't be to accounts views
            assert resolved.namespace != 'accounts', \
                "/account/ should not resolve to accounts namespace"
        except Http404:
            # This is expected - /account/ should not resolve
            pass


class TestProfileViewURLResolution:
    """Test ProfileView URL resolution and redirect behavior."""
    
    @pytest.fixture
    def user(self, db):
        """Create a test user."""
        return User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            display_name='Test User'
        )
    
    @pytest.fixture
    def factory(self):
        """Create request factory."""
        return RequestFactory()
    
    def test_profile_view_get_success_url(self, user, factory):
        """Test that get_success_url returns correct URL."""
        request = factory.get('/accounts/profile/')
        request.user = user
        
        view = ProfileView()
        view.request = request
        
        success_url = view.get_success_url()
        assert success_url == '/accounts/profile/'
        assert success_url.startswith('/accounts/')
    
    def test_profile_view_uses_reverse_in_get_success_url(self, user, factory):
        """Test that get_success_url uses reverse() instead of hardcoded path."""
        request = factory.get('/accounts/profile/')
        request.user = user
        
        view = ProfileView()
        view.request = request
        
        # Get the source code to verify it uses reverse
        import inspect
        source = inspect.getsource(view.get_success_url)
        assert 'reverse' in source or 'accounts:profile' in source
    
    def test_profile_view_success_url_not_hardcoded(self, user, factory):
        """Test that success_url is not hardcoded to /account/."""
        view = ProfileView()
        
        # success_url should be None (using get_success_url instead)
        assert view.success_url is None or view.success_url != '/account/', \
            "ProfileView should not have hardcoded success_url = '/account/'"
    
    def test_profile_view_redirect_after_update(self, regular_client, regular_user):
        """Test that profile update redirects to correct URL."""
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': 'Updated Name',
                'phone_number': '+1234567890',
            }
        )
        
        # Should redirect to /accounts/profile/ (not /account/)
        assert response.status_code == 302, "Should redirect after successful update"
        assert response.url == '/accounts/profile/', \
            f"Should redirect to /accounts/profile/, got {response.url}"


class TestURLReverseResolution:
    """Test reverse URL resolution for accounts app."""
    
    def test_reverse_accounts_profile(self):
        """Test reverse('accounts:profile') works correctly."""
        url = reverse('accounts:profile')
        assert url == '/accounts/profile/'
    
    def test_reverse_with_namespace(self):
        """Test that namespace is properly used in reverse."""
        url = reverse('accounts:profile')
        assert '/accounts/' in url
    
    def test_all_accounts_urls_reversible(self):
        """Test that all accounts URLs can be reversed."""
        url_names = [
            ('accounts:login', '/accounts/login/'),
            ('accounts:signup', '/accounts/signup/'),
            ('accounts:logout', '/accounts/logout/'),
            ('accounts:profile', '/accounts/profile/'),
            ('accounts:password_change', '/accounts/password-change/'),
            ('accounts:password_reset_request', '/accounts/password-reset/'),
            ('accounts:settings', '/accounts/settings/'),
        ]
        
        for url_name, expected_url in url_names:
            url = reverse(url_name)
            assert url == expected_url, \
                f"reverse('{url_name}') should return '{expected_url}', got '{url}'"
    
    def test_no_reverse_for_account_singular(self):
        """Test that there's no URL name for /account/ (singular)."""
        # There should be no URL pattern named 'account' (singular)
        # This test ensures we're using plural 'accounts' consistently
        account_urls = [
            'accounts:login',
            'accounts:signup',
            'accounts:logout',
            'accounts:profile',
        ]
        
        for url_name in account_urls:
            url = reverse(url_name)
            assert not url.startswith('/account/'), \
                f"URL {url_name} should use plural /accounts/, not /account/"


class TestURLConsistency:
    """Test URL consistency across the application."""
    
    def test_no_singular_account_patterns(self):
        """Test that there are no URL patterns using /account/ (singular)."""
        from nicecommerce.urls import urlpatterns
        
        def check_patterns(patterns, prefix=''):
            """Recursively check URL patterns."""
            for pattern in patterns:
                if hasattr(pattern, 'pattern'):
                    pattern_str = str(pattern.pattern)
                    full_pattern = f"{prefix}{pattern_str}"
                    
                    # Check for singular /account/ (but allow /accounts/)
                    if '/account/' in full_pattern and '/accounts/' not in full_pattern:
                        # This might be in a comment or string, so check context
                        if 'account' in full_pattern.lower() and 'accounts' not in full_pattern.lower():
                            pytest.fail(
                                f"Found singular '/account/' pattern: {full_pattern}. "
                                "Use plural '/accounts/' instead."
                            )
                    
                    # If pattern includes other URLs, check recursively
                    if hasattr(pattern, 'url_patterns'):
                        check_patterns(pattern.url_patterns, full_pattern)
        
        check_patterns(urlpatterns)
    
    def test_middleware_protects_accounts_plural(self):
        """Test that middleware protects /accounts/ (plural), not /account/."""
        from core.middleware import AuthenticationRequiredMiddleware
        
        middleware = AuthenticationRequiredMiddleware(lambda request: None)
        
        assert '/accounts' in middleware.PROTECTED_PATHS, \
            "Middleware should protect /accounts (plural)"
        assert '/account' not in middleware.PROTECTED_PATHS, \
            "Middleware should NOT protect /account (singular)"

