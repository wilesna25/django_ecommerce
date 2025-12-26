"""
Unit tests for AuthenticationRequiredMiddleware.

Tests cover:
- Middleware protection of /accounts/ paths
- Redirect behavior for unauthenticated users
- Correct URL pattern matching
"""

import pytest
from django.urls import reverse
from django.test import RequestFactory, Client
from django.contrib.auth import get_user_model

from core.middleware import AuthenticationRequiredMiddleware

User = get_user_model()


class TestAuthenticationRequiredMiddleware:
    """Test AuthenticationRequiredMiddleware behavior."""
    
    @pytest.fixture
    def middleware(self):
        """Create middleware instance."""
        return AuthenticationRequiredMiddleware(lambda request: None)
    
    @pytest.fixture
    def factory(self):
        """Create request factory."""
        return RequestFactory()
    
    def test_protected_paths_include_accounts_plural(self, middleware):
        """Test that PROTECTED_PATHS includes /accounts (plural)."""
        assert '/accounts' in middleware.PROTECTED_PATHS, \
            "PROTECTED_PATHS should include /accounts (plural)"
    
    def test_protected_paths_not_include_account_singular(self, middleware):
        """Test that PROTECTED_PATHS does NOT include /account (singular)."""
        assert '/account' not in middleware.PROTECTED_PATHS, \
            "PROTECTED_PATHS should NOT include /account (singular)"
    
    def test_middleware_protects_accounts_paths(self, middleware, factory):
        """Test that middleware protects paths starting with /accounts."""
        request = factory.get('/accounts/profile/')
        request.user = type('User', (), {'is_authenticated': False})()
        
        response = middleware.process_request(request)
        
        assert response is not None, \
            "Middleware should return redirect response for unauthenticated users"
        assert response.status_code == 302, \
            "Should redirect unauthenticated users"
        assert '/accounts/login/' in response.url, \
            "Should redirect to login page"
    
    def test_middleware_allows_authenticated_users(self, middleware, factory, regular_user):
        """Test that middleware allows authenticated users to access protected paths."""
        request = factory.get('/accounts/profile/')
        request.user = regular_user
        
        response = middleware.process_request(request)
        
        assert response is None, \
            "Middleware should return None for authenticated users (allow request to continue)"
    
    def test_middleware_protects_accounts_subpaths(self, middleware, factory):
        """Test that middleware protects all /accounts/* subpaths."""
        protected_paths = [
            '/accounts/profile/',
            '/accounts/settings/',
            '/accounts/password-change/',
        ]
        
        for path in protected_paths:
            request = factory.get(path)
            request.user = type('User', (), {'is_authenticated': False})()
            
            response = middleware.process_request(request)
            
            assert response is not None, \
                f"Middleware should protect {path}"
            assert response.status_code == 302, \
                f"Should redirect from {path}"
    
    def test_middleware_does_not_protect_account_singular(self, middleware, factory):
        """Test that middleware does NOT protect /account/ (singular)."""
        # Note: This test verifies that /account/ is not in PROTECTED_PATHS
        # In practice, /account/ might match other patterns (like product detail)
        # but the middleware should not specifically protect it
        
        request = factory.get('/account/')
        request.user = type('User', (), {'is_authenticated': False})()
        
        # Since /account is not in PROTECTED_PATHS, middleware should return None
        response = middleware.process_request(request)
        
        # The middleware should not intercept /account/ requests
        # (they would be handled by other URL patterns)
        assert response is None, \
            "Middleware should not protect /account/ (singular) - it's not in PROTECTED_PATHS"
    
    def test_middleware_redirect_includes_next_parameter(self, middleware, factory):
        """Test that middleware redirect includes next parameter."""
        request = factory.get('/accounts/profile/')
        request.user = type('User', (), {'is_authenticated': False})()
        
        response = middleware.process_request(request)
        
        assert response is not None
        assert 'next=' in response.url, \
            "Redirect URL should include next parameter"
        assert '/accounts/profile/' in response.url, \
            "next parameter should include the original path"
    
    def test_middleware_does_not_redirect_login_page(self, middleware, factory):
        """Test that middleware does not redirect when already going to login."""
        login_url = reverse('accounts:login')
        request = factory.get(login_url)
        request.user = type('User', (), {'is_authenticated': False})()
        
        response = middleware.process_request(request)
        
        # Should not redirect (return None) to avoid redirect loops
        assert response is None, \
            "Middleware should not redirect when already going to login page"
    
    def test_middleware_protects_checkout_paths(self, middleware, factory):
        """Test that middleware also protects /checkout/ paths."""
        request = factory.get('/checkout/')
        request.user = type('User', (), {'is_authenticated': False})()
        
        response = middleware.process_request(request)
        
        assert response is not None, \
            "Middleware should protect /checkout/ paths"
        assert response.status_code == 302, \
            "Should redirect unauthenticated users from checkout"


class TestMiddlewareIntegration:
    """Integration tests for middleware with actual requests."""
    
    def test_unauthenticated_profile_access_redirects(self, client):
        """Test that unauthenticated users are redirected from profile page."""
        response = client.get('/accounts/profile/', follow=False)
        
        assert response.status_code == 302, \
            "Should redirect unauthenticated users"
        assert '/accounts/login/' in response.url, \
            "Should redirect to login page"
        assert 'next=' in response.url, \
            "Should include next parameter in redirect"
    
    def test_authenticated_profile_access_allowed(self, regular_client):
        """Test that authenticated users can access profile page."""
        response = regular_client.get('/accounts/profile/')
        
        assert response.status_code == 200, \
            "Authenticated users should be able to access profile"
    
    def test_account_singular_not_protected_by_middleware(self, client):
        """Test that /account/ (singular) is not protected by middleware."""
        # This test verifies that /account/ is not intercepted by middleware
        # It might match other patterns (like product detail) but middleware won't protect it
        
        response = client.get('/account/', follow=False)
        
        # Middleware should not intercept this (it's not in PROTECTED_PATHS)
        # The request will go through to URL resolution
        # If /account/ matches a product detail pattern, it will try to find a product
        # If not, it will 404
        # The key is that middleware doesn't protect it specifically
        
        # We can't assert a specific status code here because it depends on URL patterns
        # But we can verify that middleware doesn't redirect to login (which it would
        # if it was protecting /account/)
        if response.status_code == 302:
            assert '/accounts/login/' not in response.url or 'next=/account/' not in response.url, \
                "Middleware should not redirect /account/ to login (it's not protected)"
    
    def test_middleware_protects_all_accounts_routes(self, client):
        """Test that middleware protects all /accounts/* routes."""
        accounts_routes = [
            '/accounts/profile/',
            '/accounts/settings/',
            '/accounts/password-change/',
        ]
        
        for route in accounts_routes:
            response = client.get(route, follow=False)
            
            assert response.status_code == 302, \
                f"Should redirect unauthenticated users from {route}"
            assert '/accounts/login/' in response.url, \
                f"Should redirect to login from {route}"

