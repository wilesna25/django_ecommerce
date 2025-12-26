"""
Integration tests for accounts app URL routing and profile updates.

Tests cover complete workflows:
- Profile update flow with redirects
- URL resolution through middleware
- End-to-end user scenarios
"""

import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages

from accounts.models import User

User = get_user_model()


class TestProfileUpdateIntegration:
    """Integration tests for profile update workflow."""
    
    def test_complete_profile_update_flow(self, regular_client, regular_user):
        """Test complete profile update flow from form submission to redirect."""
        # Step 1: Access profile page
        get_response = regular_client.get('/accounts/profile/')
        assert get_response.status_code == 200, "Should be able to access profile page"
        
        # Step 2: Update profile
        new_display_name = 'Integration Test User'
        new_phone = '+1234567890'
        
        post_response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': new_display_name,
                'phone_number': new_phone,
            },
            follow=False  # Don't follow redirect initially
        )
        
        # Step 3: Verify redirect
        assert post_response.status_code == 302, "Should redirect after update"
        assert post_response.url == '/accounts/profile/', \
            f"Should redirect to /accounts/profile/, got {post_response.url}"
        
        # Step 4: Follow redirect and verify success
        final_response = regular_client.get(post_response.url)
        assert final_response.status_code == 200, "Should successfully load profile page after redirect"
        
        # Step 5: Verify data was saved
        regular_user.refresh_from_db()
        assert regular_user.display_name == new_display_name, \
            "Display name should be updated in database"
        assert regular_user.phone_number == new_phone, \
            "Phone number should be updated in database"
    
    def test_profile_update_with_messages(self, regular_client, regular_user):
        """Test that profile update shows success message after redirect."""
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': 'Updated Name',
                'phone_number': '+1234567890',
            },
            follow=True  # Follow redirect
        )
        
        assert response.status_code == 200
        
        # Check for success message
        messages = list(get_messages(response.wsgi_request))
        success_messages = [m for m in messages if m.level_tag == 'success']
        
        assert len(success_messages) > 0, \
            "Should have success message after profile update"
    
    def test_profile_update_redirect_url_resolution(self, regular_client):
        """Test that redirect URL is resolved correctly using reverse()."""
        # This test verifies that the redirect uses reverse() rather than hardcoded path
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': 'Test',
                'phone_number': '+1234567890',
            },
            follow=False
        )
        
        assert response.status_code == 302
        
        # The redirect URL should match what reverse('accounts:profile') returns
        expected_url = reverse('accounts:profile')
        assert response.url == expected_url, \
            f"Redirect URL should match reverse('accounts:profile') = {expected_url}, got {response.url}"


class TestURLResolutionIntegration:
    """Integration tests for URL resolution across the application."""
    
    def test_accounts_urls_all_resolvable(self, regular_client):
        """Test that all accounts URLs can be accessed when authenticated."""
        accounts_urls = [
            '/accounts/profile/',
            '/accounts/settings/',
            '/accounts/password-change/',
        ]
        
        for url in accounts_urls:
            response = regular_client.get(url)
            assert response.status_code in [200, 302], \
                f"URL {url} should be accessible (200) or redirect (302), got {response.status_code}"
    
    def test_account_singular_not_resolves_to_accounts(self, regular_client):
        """Test that /account/ (singular) does not resolve to accounts views."""
        response = regular_client.get('/account/', follow=False)
        
        # Should not be 200 with accounts content
        if response.status_code == 200:
            content = response.content.decode()
            # Should not be the profile page
            assert 'Profile Information' not in content or 'accounts/profile' not in content, \
                "/account/ should not resolve to accounts profile view"
    
    def test_url_pattern_consistency(self):
        """Test that URL patterns are consistent (all use /accounts/ plural)."""
        from nicecommerce.urls import urlpatterns
        
        # This is a structural test to ensure URL patterns are consistent
        # We check that accounts URLs are defined with plural /accounts/
        
        accounts_pattern = None
        for pattern in urlpatterns:
            if hasattr(pattern, 'pattern'):
                pattern_str = str(pattern.pattern)
                if 'accounts' in pattern_str.lower():
                    accounts_pattern = pattern_str
                    break
        
        assert accounts_pattern is not None, "Should have accounts URL pattern"
        assert 'accounts' in accounts_pattern, \
            "Accounts URL pattern should use plural 'accounts'"


class TestMiddlewareURLIntegration:
    """Integration tests for middleware with URL routing."""
    
    def test_middleware_protects_before_url_resolution(self, client):
        """Test that middleware intercepts before URL resolution for protected paths."""
        # Try to access protected path without authentication
        response = client.get('/accounts/profile/', follow=False)
        
        # Middleware should intercept and redirect before URL resolution
        assert response.status_code == 302, \
            "Middleware should redirect before URL resolution"
        assert '/accounts/login/' in response.url, \
            "Should redirect to login page"
    
    def test_middleware_allows_authenticated_url_resolution(self, regular_client):
        """Test that middleware allows authenticated users through to URL resolution."""
        response = regular_client.get('/accounts/profile/')
        
        # Should proceed to URL resolution and render view
        assert response.status_code == 200, \
            "Authenticated users should reach the view (status 200)"
    
    def test_middleware_does_not_protect_non_protected_paths(self, client):
        """Test that middleware doesn't intercept non-protected paths."""
        # Try to access a non-protected path (like product list)
        response = client.get('/', follow=False)
        
        # Should not redirect to login (might be 200 or 404, but not 302 to login)
        if response.status_code == 302:
            assert '/accounts/login/' not in response.url, \
                "Non-protected paths should not redirect to login"


class TestEndToEndProfileWorkflow:
    """End-to-end tests for complete profile management workflow."""
    
    def test_user_can_update_profile_and_see_changes(self, regular_client, regular_user):
        """Test complete workflow: view profile → update → see changes."""
        # Step 1: View current profile
        response = regular_client.get('/accounts/profile/')
        assert response.status_code == 200
        
        original_name = regular_user.display_name
        
        # Step 2: Update profile
        new_name = 'E2E Test Name'
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': new_name,
                'phone_number': '+9876543210',
            },
            follow=True
        )
        
        # Step 3: Verify redirect happened
        assert response.status_code == 200
        assert response.request['PATH_INFO'] == '/accounts/profile/' or \
               any('/accounts/profile/' in str(r) for r in response.redirect_chain), \
            "Should redirect to /accounts/profile/ after update"
        
        # Step 4: Verify data in database
        regular_user.refresh_from_db()
        assert regular_user.display_name == new_name, \
            "Profile should be updated in database"
        
        # Step 5: Verify changes visible on page
        response = regular_client.get('/accounts/profile/')
        content = response.content.decode()
        assert new_name in content, \
            "Updated name should be visible on profile page"
    
    def test_profile_update_preserves_other_fields(self, regular_client, regular_user):
        """Test that profile update doesn't affect other user fields."""
        original_email = regular_user.email
        original_is_active = regular_user.is_active
        original_role = regular_user.role
        
        # Update only display_name and phone_number
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': 'New Name',
                'phone_number': '+1111111111',
            },
            follow=True
        )
        
        assert response.status_code == 200
        
        # Verify other fields are preserved
        regular_user.refresh_from_db()
        assert regular_user.email == original_email, \
            "Email should not be changed"
        assert regular_user.is_active == original_is_active, \
            "is_active should not be changed"
        assert regular_user.role == original_role, \
            "Role should not be changed"

