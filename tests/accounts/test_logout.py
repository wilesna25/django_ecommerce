"""
Unit and integration tests for logout functionality.

Tests cover:
- Session clearing on logout
- Authentication state after logout
- Session data persistence (should not persist)
- Cart cleanup on logout
- Browser back button behavior
- Security aspects of logout
"""

import pytest
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.sessions.models import Session
from django.contrib.messages import get_messages

from accounts.models import User
from cart.models import Cart

User = get_user_model()


class LogoutViewTestCase(TestCase):
    """Unit tests for logout view functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            display_name='Test User'
        )
    
    def test_logout_requires_authentication_or_post(self):
        """Test that logout works with POST even if not authenticated."""
        # GET request without authentication should still work (redirect)
        response = self.client.get(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/')
    
    def test_logout_clears_authentication(self):
        """Test that logout clears user authentication."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Verify user is authenticated
        response = self.client.get('/')
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        
        # Logout
        response = self.client.post(reverse('accounts:logout'))
        
        # Verify user is no longer authenticated
        response = self.client.get('/')
        self.assertFalse(response.wsgi_request.user.is_authenticated)
    
    def test_logout_flushes_session(self):
        """Test that logout flushes all session data."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Set some session data
        session = self.client.session
        session['test_key'] = 'test_value'
        session['another_key'] = 'another_value'
        session.save()
        
        # Verify session data exists
        session = self.client.session
        self.assertIn('test_key', session)
        self.assertEqual(session['test_key'], 'test_value')
        
        # Logout
        response = self.client.post(reverse('accounts:logout'))
        
        # Verify session data is cleared
        session = self.client.session
        self.assertNotIn('test_key', session)
        self.assertNotIn('another_key', session)
    
    def test_logout_creates_new_session(self):
        """Test that logout creates a new empty session."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Get original session key
        original_session_key = self.client.session.session_key
        
        # Logout
        response = self.client.post(reverse('accounts:logout'))
        
        # Verify new session is created (different session key)
        new_session_key = self.client.session.session_key
        self.assertIsNotNone(new_session_key)
        self.assertNotEqual(original_session_key, new_session_key)
    
    def test_logout_shows_success_message(self):
        """Test that logout displays success message."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Logout
        response = self.client.post(reverse('accounts:logout'), follow=True)
        
        # Check for success message
        messages = list(get_messages(response.wsgi_request))
        success_messages = [m for m in messages if m.level_tag == 'success']
        self.assertGreater(len(success_messages), 0)
        self.assertIn('logged out', success_messages[0].message.lower())
    
    def test_logout_redirects_to_home(self):
        """Test that logout redirects to home page."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Logout
        response = self.client.post(reverse('accounts:logout'), follow=False)
        
        # Verify redirect
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/')
    
    def test_logout_works_with_get_request(self):
        """Test that logout works with GET request (for convenience)."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Logout with GET
        response = self.client.get(reverse('accounts:logout'))
        
        # Verify logout worked
        response = self.client.get('/')
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class LogoutSessionPersistenceTestCase(TestCase):
    """Tests for session persistence after logout (security tests)."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
    
    def test_session_data_not_persistent_after_logout(self):
        """Test that session data does not persist after logout."""
        # Login and set session data
        self.client.login(email='test@example.com', password='testpass123')
        session = self.client.session
        session['language'] = 'es'
        session['cart_id'] = '12345'
        session['user_preference'] = 'test'
        session.save()
        
        # Store session key
        session_key = session.session_key
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Try to access session data (should be empty)
        session = self.client.session
        self.assertNotIn('language', session)
        self.assertNotIn('cart_id', session)
        self.assertNotIn('user_preference', session)
        
        # Verify old session is deleted from database
        if session_key:
            self.assertFalse(Session.objects.filter(session_key=session_key).exists())
    
    def test_multiple_session_variables_cleared(self):
        """Test that all session variables are cleared on logout."""
        # Login and set multiple session variables
        self.client.login(email='test@example.com', password='testpass123')
        session = self.client.session
        
        # Set various types of session data
        session['string_value'] = 'test'
        session['int_value'] = 123
        session['list_value'] = [1, 2, 3]
        session['dict_value'] = {'key': 'value'}
        session.save()
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Verify all data is cleared
        session = self.client.session
        self.assertEqual(len(session.keys()), 0, "Session should be empty after logout")
    
    def test_language_preference_cleared_on_logout(self):
        """Test that language preference in session is cleared on logout."""
        # Login and set language preference
        self.client.login(email='test@example.com', password='testpass123')
        session = self.client.session
        session['django_language'] = 'es'
        session.save()
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Verify language preference is cleared
        session = self.client.session
        self.assertNotIn('django_language', session)


class LogoutCartCleanupTestCase(TestCase):
    """Tests for cart cleanup on logout."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
    
    def test_session_cart_deleted_on_logout(self):
        """Test that session-based cart is deleted on logout."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Create a session-based cart (simulating anonymous user cart)
        session_key = self.client.session.session_key
        cart = Cart.objects.create(
            session_key=session_key,
            items=[{'product_id': 1, 'size': 'M', 'quantity': 2}]
        )
        
        # Verify cart exists
        self.assertTrue(Cart.objects.filter(session_key=session_key).exists())
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Verify session-based cart is deleted
        self.assertFalse(Cart.objects.filter(session_key=session_key).exists())
    
    def test_user_cart_not_deleted_on_logout(self):
        """Test that user-based cart is NOT deleted on logout."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Create a user-based cart
        cart = Cart.objects.create(
            user=self.user,
            items=[{'product_id': 1, 'size': 'M', 'quantity': 2}]
        )
        cart_id = cart.id
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Verify user-based cart still exists
        self.assertTrue(Cart.objects.filter(id=cart_id).exists())
        cart.refresh_from_db()
        self.assertEqual(cart.user, self.user)


class LogoutSecurityTestCase(TestCase):
    """Security-focused tests for logout functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
    
    def test_logout_prevents_session_fixation(self):
        """Test that logout prevents session fixation attacks."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        original_session_key = self.client.session.session_key
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Verify new session is created (prevents session fixation)
        new_session_key = self.client.session.session_key
        self.assertNotEqual(original_session_key, new_session_key)
        
        # Verify old session is deleted
        self.assertFalse(Session.objects.filter(session_key=original_session_key).exists())
    
    def test_logout_clears_csrf_token(self):
        """Test that logout creates new session (which gets new CSRF token)."""
        # Login first
        self.client.login(email='test@example.com', password='testpass123')
        
        # Get CSRF token from session
        # Note: Django stores CSRF token in session
        original_session_key = self.client.session.session_key
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Verify new session (which will have new CSRF token)
        new_session_key = self.client.session.session_key
        self.assertNotEqual(original_session_key, new_session_key)
    
    def test_logout_works_without_authentication(self):
        """Test that logout doesn't fail if user is not authenticated."""
        # Try to logout without being logged in
        response = self.client.post(reverse('accounts:logout'))
        
        # Should not raise error, just redirect
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/')


class LogoutBrowserBackButtonTestCase(TestCase):
    """Tests for browser back button behavior after logout."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
    
    def test_session_cleared_prevents_back_button_access(self):
        """Test that cleared session prevents access via back button."""
        # Login and access protected page
        self.client.login(email='test@example.com', password='testpass123')
        session = self.client.session
        session['protected_data'] = 'sensitive_info'
        session.save()
        
        # Access protected page
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Simulate browser back button (access same page again)
        # Session should be cleared, so user should be redirected
        response = self.client.get(reverse('accounts:profile'))
        
        # Should redirect to login (middleware protection)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
    
    def test_authentication_state_cleared_after_logout(self):
        """Test that authentication state is cleared, preventing back button access."""
        # Login
        self.client.login(email='test@example.com', password='testpass123')
        
        # Verify authenticated
        response = self.client.get('/')
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Simulate back button - try to access protected page
        response = self.client.get(reverse('accounts:profile'))
        
        # Should be redirected to login
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
        
        # Verify not authenticated
        response = self.client.get('/')
        self.assertFalse(response.wsgi_request.user.is_authenticated)

