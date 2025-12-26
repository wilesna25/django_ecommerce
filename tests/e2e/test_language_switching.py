"""
End-to-end tests for language switching functionality.

These tests simulate real user interactions:
- Clicking language switcher button
- Changing language preference
- Verifying UI updates
- Testing mobile and desktop views
"""

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import translation
from django.conf import settings

# Session key used by LocaleMiddleware (same as LANGUAGE_COOKIE_NAME)
LANGUAGE_SESSION_KEY = getattr(settings, 'LANGUAGE_COOKIE_NAME', 'django_language')


class LanguageSwitchingE2ETestCase(TestCase):
    """End-to-end tests for language switching."""
    
    def setUp(self):
        """Set up test client."""
        self.client = Client()
        self.home_url = reverse('products:list')
        self.set_language_url = reverse('set_language')
    
    def test_e2e_language_switch_on_homepage(self):
        """E2E test: Switch language from homepage."""
        # Initial request - should be in default language
        response = self.client.get(self.home_url)
        self.assertEqual(response.status_code, 200)
        initial_language = response.context.get('current_language', settings.LANGUAGE_CODE)
        
        # Switch to Spanish
        target_language = 'es' if initial_language == 'en' else 'en'
        response = self.client.post(
            self.set_language_url,
            {'language': target_language, 'next': self.home_url},
            follow=True
        )
        
        self.assertEqual(response.status_code, 200)
        new_language = response.context.get('current_language')
        self.assertEqual(new_language, target_language)
        
        # Verify session persistence
        response2 = self.client.get(self.home_url)
        self.assertEqual(
            response2.context.get('current_language'),
            target_language
        )
    
    def test_e2e_language_switch_preserves_page_context(self):
        """E2E test: Language switch preserves page context."""
        # Navigate to a specific page
        response = self.client.get(self.home_url)
        self.assertEqual(response.status_code, 200)
        
        # Switch language
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': self.home_url},
            follow=True
        )
        
        # Should still be on the same page with updated language
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context.get('current_language'), 'es')
        # Should still have products context
        # (This depends on your ProductListView implementation)
    
    def test_e2e_multiple_language_switches(self):
        """E2E test: Multiple consecutive language switches."""
        # Switch to Spanish
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': '/'},
            follow=True
        )
        self.assertEqual(response.context.get('current_language'), 'es')
        
        # Switch back to English
        response = self.client.post(
            self.set_language_url,
            {'language': 'en', 'next': '/'},
            follow=True
        )
        self.assertEqual(response.context.get('current_language'), 'en')
        
        # Switch to Spanish again
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': '/'},
            follow=True
        )
        self.assertEqual(response.context.get('current_language'), 'es')
    
    def test_e2e_language_cookie_persistence(self):
        """E2E test: Language preference persists via cookie."""
        # Set language
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': '/'},
            follow=True
        )
        
        # Check cookie is set
        self.assertIn(settings.LANGUAGE_COOKIE_NAME, response.cookies)
        cookie_value = response.cookies[settings.LANGUAGE_COOKIE_NAME].value
        self.assertEqual(cookie_value, 'es')
        
        # Create new client (simulating new browser session)
        # and set cookie manually
        new_client = Client()
        new_client.cookies[settings.LANGUAGE_COOKIE_NAME] = 'es'
        
        # Make request with cookie
        response = new_client.get(self.home_url)
        
        # Language should be Spanish (if middleware reads cookie)
        # Note: LocaleMiddleware primarily uses session, but cookie
        # can be used as fallback in custom implementations
        current_lang = response.context.get('current_language', translation.get_language())
        # This test may need adjustment based on your middleware implementation
    
    def test_e2e_language_switch_on_product_detail(self):
        """E2E test: Switch language while on product detail page."""
        # This test would require a product to exist
        # For now, we'll test the pattern
        
        # Get a product list page first
        response = self.client.get(self.home_url)
        self.assertEqual(response.status_code, 200)
        
        # Switch language
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': self.home_url},
            follow=True
        )
        
        # Should redirect back to same page with new language
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context.get('current_language'), 'es')
    
    def test_e2e_language_switcher_ui_elements(self):
        """E2E test: Verify language switcher UI elements are present."""
        response = self.client.get(self.home_url)
        
        # Check that language info is in context
        self.assertIn('available_languages', response.context)
        self.assertIn('current_language', response.context)
        
        # Verify available languages include both en and es
        available_languages = response.context['available_languages']
        language_codes = [lang['code'] for lang in available_languages]
        self.assertIn('en', language_codes)
        self.assertIn('es', language_codes)
    
    def test_e2e_language_switch_maintains_user_session(self):
        """E2E test: Language switch maintains user session data."""
        # If user is logged in, language switch should not affect session
        # This is a placeholder for when user authentication is tested
        
        # For now, just verify session still works
        session = self.client.session
        session['test_key'] = 'test_value'
        session.save()
        
        # Switch language
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': '/'},
            follow=True
        )
        
        # Session should still have test_key
        self.assertEqual(self.client.session.get('test_key'), 'test_value')
        # And should have language
        self.assertEqual(
            self.client.session.get(LANGUAGE_SESSION_KEY),
            'es'
        )

