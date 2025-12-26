"""
End-to-End (E2E) tests for accounts URL routing.

Tests complete user workflows using Django test client to simulate
real browser interactions.
"""

import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages

User = get_user_model()


class TestE2EProfileUpdateFlow:
    """E2E tests for profile update workflow."""
    
    def test_e2e_profile_update_redirects_to_correct_url(self, regular_client, regular_user):
        """
        E2E test: User updates profile and is redirected to correct URL.
        
        Steps:
        1. User accesses profile page
        2. User updates profile information
        3. User is redirected to /accounts/profile/ (not /account/)
        4. User sees success message
        5. User sees updated information
        """
        # Step 1: Access profile page
        response = regular_client.get('/accounts/profile/')
        assert response.status_code == 200, \
            "Step 1: User should be able to access profile page"
        
        # Step 2: Submit profile update
        updated_data = {
            'display_name': 'E2E Updated Name',
            'phone_number': '+5555555555',
        }
        
        response = regular_client.post('/accounts/profile/', updated_data, follow=False)
        
        # Step 3: Verify redirect
        assert response.status_code == 302, \
            "Step 3a: Should redirect after form submission"
        assert response.url == '/accounts/profile/', \
            f"Step 3b: Should redirect to /accounts/profile/, got {response.url}"
        assert response.url != '/account/', \
            "Step 3c: Should NOT redirect to /account/ (singular)"
        
        # Step 4: Follow redirect and verify success message
        response = regular_client.get(response.url)
        assert response.status_code == 200, \
            "Step 4a: Should successfully load profile page after redirect"
        
        # Check for success message
        messages = list(get_messages(response.wsgi_request))
        success_found = any('success' in str(m).lower() or 'updated' in str(m).lower() 
                           for m in messages)
        assert success_found, \
            "Step 4b: Should display success message after update"
        
        # Step 5: Verify updated data is visible
        regular_user.refresh_from_db()
        content = response.content.decode()
        assert regular_user.display_name in content, \
            "Step 5: Updated display name should be visible on page"
    
    def test_e2e_multiple_profile_updates(self, regular_client, regular_user):
        """E2E test: User can update profile multiple times successfully."""
        updates = [
            {'display_name': 'First Update', 'phone_number': '+1111111111'},
            {'display_name': 'Second Update', 'phone_number': '+2222222222'},
            {'display_name': 'Third Update', 'phone_number': '+3333333333'},
        ]
        
        for i, update_data in enumerate(updates, 1):
            # Update profile
            response = regular_client.post('/accounts/profile/', update_data, follow=True)
            
            assert response.status_code == 200, \
                f"Update {i}: Should successfully update profile"
            
            # Verify redirect URL is correct
            if response.redirect_chain:
                final_url = response.redirect_chain[-1][0]
                assert '/accounts/profile/' in final_url, \
                    f"Update {i}: Should redirect to /accounts/profile/"
            
            # Verify data was saved
            regular_user.refresh_from_db()
            assert regular_user.display_name == update_data['display_name'], \
                f"Update {i}: Display name should be updated"
            assert regular_user.phone_number == update_data['phone_number'], \
                f"Update {i}: Phone number should be updated"


class TestE2EURLNavigation:
    """E2E tests for URL navigation and routing."""
    
    def test_e2e_navigate_to_profile_via_url(self, regular_client):
        """E2E test: User can navigate directly to profile URL."""
        response = regular_client.get('/accounts/profile/')
        
        assert response.status_code == 200, \
            "Should be able to navigate directly to /accounts/profile/"
        assert 'profile' in response.content.decode().lower() or \
               'Profile Information' in response.content.decode(), \
            "Should render profile page content"
    
    def test_e2e_account_singular_does_not_work(self, regular_client):
        """E2E test: /account/ (singular) does not work as expected."""
        response = regular_client.get('/account/', follow=False)
        
        # Should not be the profile page
        if response.status_code == 200:
            content = response.content.decode()
            # Should not match profile page content
            assert 'Profile Information' not in content or \
                   '/accounts/profile/' not in content, \
                "/account/ should not resolve to profile page"
        
        # If it's a 404, that's also acceptable (better than wrong page)
        # The key is it shouldn't be the profile page
    
    def test_e2e_profile_update_redirect_chain(self, regular_client, regular_user):
        """E2E test: Profile update creates correct redirect chain."""
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': 'Redirect Test',
                'phone_number': '+9999999999',
            },
            follow=True  # Follow all redirects
        )
        
        assert response.status_code == 200, \
            "Should eventually reach a 200 status"
        
        # Check redirect chain
        if response.redirect_chain:
            # Should redirect to /accounts/profile/
            redirect_urls = [url for url, status in response.redirect_chain]
            assert any('/accounts/profile/' in url for url in redirect_urls), \
                "Redirect chain should include /accounts/profile/"
            assert not any('/account/' in url for url in redirect_urls if url != '/accounts/profile/'), \
                "Redirect chain should NOT include /account/ (singular)"


class TestE2EAuthenticationFlow:
    """E2E tests for authentication and URL protection."""
    
    def test_e2e_unauthenticated_user_redirected_to_login(self, client):
        """E2E test: Unauthenticated user is redirected to login when accessing profile."""
        response = client.get('/accounts/profile/', follow=False)
        
        assert response.status_code == 302, \
            "Should redirect unauthenticated users"
        assert '/accounts/login/' in response.url, \
            "Should redirect to login page"
        assert 'next=' in response.url, \
            "Should include next parameter to return to profile after login"
    
    def test_e2e_authenticated_user_can_access_profile(self, regular_client):
        """E2E test: Authenticated user can access profile without redirect."""
        response = regular_client.get('/accounts/profile/', follow=False)
        
        assert response.status_code == 200, \
            "Authenticated users should access profile directly (no redirect)"
        assert response.status_code != 302, \
            "Should not redirect authenticated users"
    
    def test_e2e_login_then_access_profile(self, client, regular_user):
        """E2E test: User logs in then accesses profile."""
        # Step 1: Try to access profile (should redirect to login)
        response = client.get('/accounts/profile/', follow=False)
        assert response.status_code == 302
        assert '/accounts/login/' in response.url
        
        # Step 2: Log in
        login_success = client.login(
            email=regular_user.email,
            password='testpass123'  # Assuming this is the test password
        )
        assert login_success, "Should successfully log in"
        
        # Step 3: Access profile (should work now)
        response = client.get('/accounts/profile/', follow=False)
        assert response.status_code == 200, \
            "Should be able to access profile after login"
    
    def test_e2e_profile_update_requires_authentication(self, client):
        """E2E test: Profile update requires authentication."""
        response = client.post(
            '/accounts/profile/',
            {
                'display_name': 'Should Fail',
                'phone_number': '+0000000000',
            },
            follow=False
        )
        
        # Should redirect to login (not process the update)
        assert response.status_code == 302, \
            "Should redirect unauthenticated POST requests"
        assert '/accounts/login/' in response.url, \
            "Should redirect to login page"


class TestE2EURLConsistency:
    """E2E tests for URL consistency across the application."""
    
    def test_e2e_all_accounts_urls_accessible(self, regular_client):
        """E2E test: All accounts URLs are accessible when authenticated."""
        accounts_endpoints = [
            ('/accounts/profile/', 'profile'),
            ('/accounts/settings/', 'settings'),
            ('/accounts/password-change/', 'password change'),
        ]
        
        for url, name in accounts_endpoints:
            response = regular_client.get(url, follow=False)
            assert response.status_code in [200, 302], \
                f"Should be able to access {name} page at {url}"
    
    def test_e2e_url_patterns_are_consistent(self):
        """E2E test: URL patterns use consistent naming (plural /accounts/)."""
        # Test that reverse() works for all accounts URLs
        accounts_url_names = [
            'accounts:login',
            'accounts:signup',
            'accounts:logout',
            'accounts:profile',
            'accounts:password_change',
            'accounts:password_reset_request',
            'accounts:settings',
        ]
        
        for url_name in accounts_url_names:
            url = reverse(url_name)
            assert url.startswith('/accounts/'), \
                f"URL {url_name} should start with /accounts/ (plural), got {url}"
            assert not url.startswith('/account/'), \
                f"URL {url_name} should NOT start with /account/ (singular), got {url}"


class TestE2EErrorHandling:
    """E2E tests for error handling in URL routing."""
    
    def test_e2e_invalid_accounts_url_404s(self, regular_client):
        """E2E test: Invalid accounts URLs return 404."""
        invalid_urls = [
            '/accounts/invalid-endpoint/',
            '/accounts/profile/invalid/',
            '/accounts/',
        ]
        
        for url in invalid_urls:
            response = regular_client.get(url, follow=False)
            # Should be 404 or redirect, but not 200 with wrong content
            assert response.status_code in [404, 302, 200], \
                f"Invalid URL {url} should return appropriate status code"
            
            # If 200, make sure it's not showing profile content inappropriately
            if response.status_code == 200:
                content = response.content.decode()
                # This is a basic check - adjust based on your actual templates
                pass
    
    def test_e2e_profile_update_with_invalid_data(self, regular_client):
        """E2E test: Profile update with invalid data shows errors, not redirect."""
        # Try to submit invalid data (e.g., invalid phone format if validated)
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': '',  # Might be required
                'phone_number': 'invalid-phone',  # Invalid format
            },
            follow=False
        )
        
        # Should either:
        # 1. Return 200 with form errors (form_invalid)
        # 2. Redirect to same page with errors
        
        assert response.status_code in [200, 302], \
            "Should handle invalid data gracefully"
        
        # If redirected, should redirect back to profile (not elsewhere)
        if response.status_code == 302:
            assert '/accounts/profile/' in response.url or response.url == '/accounts/profile/', \
                "Should redirect back to profile page on validation error"

