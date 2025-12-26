"""
End-to-end tests for logout functionality.

These tests simulate real user scenarios:
- Complete logout flow
- Browser navigation after logout
- Session persistence across page loads
- Integration with other features (cart, language, etc.)
"""

import pytest
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.sessions.models import Session

from accounts.models import User
from cart.models import Cart

User = get_user_model()


class LogoutE2ETestCase(TestCase):
    """End-to-end tests for complete logout workflow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='e2e@example.com',
            password='testpass123',
            display_name='E2E Test User'
        )
    
    def test_complete_logout_workflow(self):
        """Test complete logout workflow from login to logout."""
        # Step 1: Login
        response = self.client.post(
            reverse('accounts:login'),
            {'email': 'e2e@example.com', 'password': 'testpass123'},
            follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        
        # Step 2: Access protected page
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)
        
        # Step 3: Set session data (simulating user activity)
        session = self.client.session
        session['test_data'] = 'value'
        session.save()
        
        # Step 4: Logout
        response = self.client.post(reverse('accounts:logout'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        
        # Step 5: Verify session is cleared
        session = self.client.session
        self.assertNotIn('test_data', session)
        
        # Step 6: Try to access protected page (should redirect)
        response = self.client.get(reverse('accounts:profile'), follow=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
    
    def test_logout_with_cart_integration(self):
        """Test logout with cart data present."""
        # Login
        self.client.login(email='e2e@example.com', password='testpass123')
        
        # Create session-based cart
        session_key = self.client.session.session_key
        cart = Cart.objects.create(
            session_key=session_key,
            items=[{'product_id': 1, 'size': 'M', 'quantity': 1}]
        )
        
        # Verify cart exists
        self.assertTrue(Cart.objects.filter(session_key=session_key).exists())
        
        # Logout
        response = self.client.post(reverse('accounts:logout'), follow=True)
        self.assertEqual(response.status_code, 200)
        
        # Verify session cart is deleted
        self.assertFalse(Cart.objects.filter(session_key=session_key).exists())
    
    def test_logout_with_language_preference(self):
        """Test logout with language preference in session."""
        # Login
        self.client.login(email='e2e@example.com', password='testpass123')
        
        # Set language preference
        session = self.client.session
        session['django_language'] = 'es'
        session.save()
        
        # Logout
        response = self.client.post(reverse('accounts:logout'), follow=True)
        self.assertEqual(response.status_code, 200)
        
        # Verify language preference is cleared
        session = self.client.session
        self.assertNotIn('django_language', session)
    
    def test_logout_then_navigate_back(self):
        """Test that navigating back after logout doesn't restore session."""
        # Login and access profile
        self.client.login(email='e2e@example.com', password='testpass123')
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)
        
        # Set session data
        session = self.client.session
        session['sensitive_data'] = 'should_not_persist'
        session.save()
        original_session_key = session.session_key
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Simulate browser back button (access same URL again)
        response = self.client.get(reverse('accounts:profile'), follow=False)
        
        # Should redirect to login (not restore session)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
        
        # Verify session data is gone
        session = self.client.session
        self.assertNotIn('sensitive_data', session)
        self.assertNotEqual(session.session_key, original_session_key)
    
    def test_logout_then_new_session(self):
        """Test that after logout, a new clean session is created."""
        # Login
        self.client.login(email='e2e@example.com', password='testpass123')
        original_session_key = self.client.session.session_key
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Verify new session exists
        new_session_key = self.client.session.session_key
        self.assertIsNotNone(new_session_key)
        self.assertNotEqual(original_session_key, new_session_key)
        
        # Verify new session is empty
        session = self.client.session
        self.assertEqual(len(session.keys()), 0)
    
    def test_multiple_logout_requests(self):
        """Test that multiple logout requests don't cause errors."""
        # Login
        self.client.login(email='e2e@example.com', password='testpass123')
        
        # First logout
        response1 = self.client.post(reverse('accounts:logout'))
        self.assertEqual(response1.status_code, 302)
        
        # Second logout (should not error)
        response2 = self.client.post(reverse('accounts:logout'))
        self.assertEqual(response2.status_code, 302)
        
        # Third logout (should not error)
        response3 = self.client.post(reverse('accounts:logout'))
        self.assertEqual(response3.status_code, 302)
    
    def test_logout_from_different_pages(self):
        """Test logout from different pages works correctly."""
        # Login
        self.client.login(email='e2e@example.com', password='testpass123')
        
        # Test logout from profile page
        self.client.get(reverse('accounts:profile'))
        response = self.client.post(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(self.client.session.get('_auth_user_id'))
        
        # Login again
        self.client.login(email='e2e@example.com', password='testpass123')
        
        # Test logout from home page
        self.client.get('/')
        response = self.client.post(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(self.client.session.get('_auth_user_id'))
    
    def test_logout_preserves_anonymous_session_data_after_new_session(self):
        """Test that after logout, new session can store data independently."""
        # Login and set data
        self.client.login(email='e2e@example.com', password='testpass123')
        session = self.client.session
        session['old_data'] = 'should_be_gone'
        session.save()
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Set new data in new session
        session = self.client.session
        session['new_data'] = 'should_persist'
        session.save()
        
        # Verify old data is gone, new data exists
        session = self.client.session
        self.assertNotIn('old_data', session)
        self.assertIn('new_data', session)
        self.assertEqual(session['new_data'], 'should_persist')


class LogoutSecurityE2ETestCase(TestCase):
    """E2E security tests for logout functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
        self.user = User.objects.create_user(
            email='security@example.com',
            password='testpass123'
        )
    
    def test_session_fixation_prevention_e2e(self):
        """E2E test for session fixation prevention."""
        # Login
        self.client.login(email='security@example.com', password='testpass123')
        original_session_key = self.client.session.session_key
        
        # Verify session exists in database
        self.assertTrue(Session.objects.filter(session_key=original_session_key).exists())
        
        # Logout
        self.client.post(reverse('accounts:logout'))
        
        # Verify old session is deleted
        self.assertFalse(Session.objects.filter(session_key=original_session_key).exists())
        
        # Verify new session is created
        new_session_key = self.client.session.session_key
        self.assertIsNotNone(new_session_key)
        self.assertNotEqual(original_session_key, new_session_key)
    
    def test_cross_user_session_isolation(self):
        """Test that logout doesn't affect other users' sessions."""
        # Create second user
        user2 = User.objects.create_user(
            email='user2@example.com',
            password='testpass123'
        )
        
        # Login as first user
        self.client.login(email='security@example.com', password='testpass123')
        session1_key = self.client.session.session_key
        
        # Create client for second user
        client2 = Client()
        client2.login(email='user2@example.com', password='testpass123')
        session2_key = client2.session.session_key
        
        # Logout first user
        self.client.post(reverse('accounts:logout'))
        
        # Verify second user's session is still valid
        self.assertTrue(Session.objects.filter(session_key=session2_key).exists())
        
        # Verify second user can still access protected pages
        response = client2.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)

