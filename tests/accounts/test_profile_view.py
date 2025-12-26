"""
Unit tests for ProfileView.

Tests cover:
- View rendering
- Form submission
- Success URL generation
- User authentication requirements
"""

import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.test import Client

from accounts.views import ProfileView
from accounts.models import User

User = get_user_model()


class TestProfileViewAccess:
    """Test ProfileView access control."""
    
    def test_profile_view_requires_authentication(self, client):
        """Test that unauthenticated users are redirected to login."""
        response = client.get('/accounts/profile/')
        
        # Should redirect to login page
        assert response.status_code == 302, "Should redirect unauthenticated users"
        assert '/accounts/login/' in response.url, \
            "Should redirect to login page"
    
    def test_profile_view_accessible_when_authenticated(self, regular_client):
        """Test that authenticated users can access profile view."""
        response = regular_client.get('/accounts/profile/')
        
        assert response.status_code == 200, \
            "Authenticated users should be able to access profile"
        assert 'Profile Information' in response.content.decode() or \
               'profile' in response.content.decode().lower(), \
            "Should render profile template"
    
    def test_profile_view_uses_correct_template(self, regular_client):
        """Test that ProfileView uses correct template."""
        response = regular_client.get('/accounts/profile/')
        
        assert response.status_code == 200
        # Check that the correct template is used
        templates = [t.name for t in response.templates]
        assert 'accounts/profile.html' in templates, \
            "Should use accounts/profile.html template"


class TestProfileViewFormSubmission:
    """Test ProfileView form submission and redirect behavior."""
    
    def test_profile_update_redirects_to_correct_url(self, regular_client, regular_user):
        """Test that profile update redirects to /accounts/profile/."""
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': 'Updated Display Name',
                'phone_number': '+1234567890',
            },
            follow=True
        )
        
        assert response.status_code == 200, "Should successfully update profile"
        # Check that we're on the profile page (not redirected elsewhere)
        assert response.request['PATH_INFO'] == '/accounts/profile/' or \
               '/accounts/profile/' in str(response.redirect_chain[-1]) if response.redirect_chain else True
    
    def test_profile_update_uses_get_success_url(self, regular_client, regular_user):
        """Test that profile update uses get_success_url() method."""
        initial_name = regular_user.display_name
        
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': 'New Name',
                'phone_number': '+1234567890',
            }
        )
        
        # Should redirect (302)
        assert response.status_code == 302, "Should redirect after successful update"
        
        # Redirect URL should be /accounts/profile/ (from get_success_url)
        assert response.url == '/accounts/profile/' or response.url.endswith('/accounts/profile/'), \
            f"Should redirect to /accounts/profile/, got {response.url}"
    
    def test_profile_update_preserves_user_data(self, regular_client, regular_user):
        """Test that profile update correctly saves user data."""
        new_display_name = 'Updated Name'
        new_phone = '+9876543210'
        
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': new_display_name,
                'phone_number': new_phone,
            },
            follow=True
        )
        
        assert response.status_code == 200
        
        # Refresh user from database
        regular_user.refresh_from_db()
        assert regular_user.display_name == new_display_name, \
            "Display name should be updated"
        assert regular_user.phone_number == new_phone, \
            "Phone number should be updated"
    
    def test_profile_update_shows_success_message(self, regular_client, regular_user):
        """Test that profile update shows success message."""
        response = regular_client.post(
            '/accounts/profile/',
            {
                'display_name': 'Updated Name',
                'phone_number': '+1234567890',
            },
            follow=True
        )
        
        messages = list(response.context['messages'])
        success_messages = [m for m in messages if m.level_tag == 'success']
        
        assert len(success_messages) > 0, \
            "Should display success message after profile update"
        assert any('success' in str(m).lower() or 'updated' in str(m).lower() 
                   for m in success_messages), \
            "Success message should indicate profile was updated"


class TestProfileViewGetSuccessURL:
    """Test ProfileView.get_success_url() method."""
    
    def test_get_success_url_returns_correct_url(self, regular_user):
        """Test that get_success_url returns /accounts/profile/."""
        from django.test import RequestFactory
        
        factory = RequestFactory()
        request = factory.get('/accounts/profile/')
        request.user = regular_user
        
        view = ProfileView()
        view.request = request
        
        success_url = view.get_success_url()
        assert success_url == '/accounts/profile/'
    
    def test_get_success_url_uses_reverse(self, regular_user):
        """Test that get_success_url uses reverse() for URL resolution."""
        from django.test import RequestFactory
        from django.urls import reverse
        
        factory = RequestFactory()
        request = factory.get('/accounts/profile/')
        request.user = regular_user
        
        view = ProfileView()
        view.request = request
        
        success_url = view.get_success_url()
        expected_url = reverse('accounts:profile')
        
        assert success_url == expected_url, \
            "get_success_url should return the same URL as reverse('accounts:profile')"
    
    def test_get_success_url_not_hardcoded(self, regular_user):
        """Test that get_success_url is not hardcoded to /account/."""
        from django.test import RequestFactory
        
        factory = RequestFactory()
        request = factory.get('/accounts/profile/')
        request.user = regular_user
        
        view = ProfileView()
        view.request = request
        
        success_url = view.get_success_url()
        
        assert success_url != '/account/', \
            "get_success_url should not return /account/ (singular)"
        assert success_url == '/accounts/profile/', \
            "get_success_url should return /accounts/profile/ (plural)"


class TestProfileViewObject:
    """Test ProfileView object retrieval."""
    
    def test_get_object_returns_current_user(self, regular_client, regular_user):
        """Test that get_object returns the currently authenticated user."""
        response = regular_client.get('/accounts/profile/')
        
        assert response.status_code == 200
        
        # The view should have the current user as the object
        view = response.context.get('view')
        if view:
            obj = view.get_object()
            assert obj == regular_user, \
                "get_object should return the currently authenticated user"
    
    def test_profile_view_shows_current_user_data(self, regular_client, regular_user):
        """Test that profile view displays current user's data."""
        response = regular_client.get('/accounts/profile/')
        
        assert response.status_code == 200
        content = response.content.decode()
        
        # Should display user's email (email is always present)
        assert regular_user.email in content, \
            "Profile page should display user's email"
        
        # Should display display_name if set
        if regular_user.display_name:
            assert regular_user.display_name in content, \
                "Profile page should display user's display name"

