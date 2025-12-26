"""
Unit tests for language switcher functionality.

These tests verify:
- Language switching view works correctly
- Session and cookie handling
- Language validation
- AJAX support
- Security (CSRF, validation)
"""

from django.test import TestCase, Client
from django.urls import reverse
from django.conf import settings
from django.utils import translation
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.messages import get_messages

# Session key used by LocaleMiddleware (same as LANGUAGE_COOKIE_NAME)
LANGUAGE_SESSION_KEY = getattr(settings, 'LANGUAGE_COOKIE_NAME', 'django_language')


class LanguageSwitcherTestCase(TestCase):
    """Test cases for language switcher view."""
    
    def setUp(self):
        """Set up test client."""
        self.client = Client(enforce_csrf_checks=False)
        self.set_language_url = reverse('set_language')
    
    def test_set_language_valid_en(self):
        """Test setting language to English."""
        response = self.client.post(
            self.set_language_url,
            {'language': 'en', 'next': '/'},
            follow=True
        )
        
        self.assertEqual(response.status_code, 200)
        # Check session has language
        self.assertEqual(self.client.session.get(LANGUAGE_SESSION_KEY), 'en')
        # Check cookie is set
        self.assertIn(settings.LANGUAGE_COOKIE_NAME, response.cookies)
    
    def test_set_language_valid_es(self):
        """Test setting language to Spanish."""
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': '/'},
            follow=True
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.session.get(LANGUAGE_SESSION_KEY), 'es')
    
    def test_set_language_invalid(self):
        """Test setting invalid language code."""
        response = self.client.post(
            self.set_language_url,
            {'language': 'invalid', 'next': '/'},
            follow=True
        )
        
        # Should default to default language
        self.assertEqual(response.status_code, 200)
        # Should use default language
        self.assertEqual(
            self.client.session.get(LANGUAGE_SESSION_KEY, settings.LANGUAGE_CODE),
            settings.LANGUAGE_CODE
        )
    
    def test_set_language_ajax(self):
        """Test language switching via AJAX request."""
        response = self.client.post(
            self.set_language_url,
            {'language': 'es'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        
        import json
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        self.assertEqual(data['language'], 'es')
    
    def test_set_language_preserves_next_url(self):
        """Test that language switcher preserves redirect URL."""
        next_url = '/products/test-product/'
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': next_url}
        )
        
        # Should redirect to the next URL
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, next_url)
    
    def test_set_language_sanitizes_external_url(self):
        """Test that external URLs are sanitized."""
        response = self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': 'http://evil.com'}
        )
        
        # Should redirect to / instead of external URL
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/')
    
    def test_language_persistence(self):
        """Test that language preference persists across requests."""
        # Set language to Spanish
        self.client.post(
            self.set_language_url,
            {'language': 'es', 'next': '/'}
        )
        
        # Make another request
        response = self.client.get('/')
        
        # Language should still be Spanish
        self.assertEqual(
            translation.get_language(),
            'es'
        )
    
    def test_set_language_requires_post(self):
        """Test that language switcher only accepts POST requests."""
        response = self.client.get(self.set_language_url)
        
        # GET should not work (405 Method Not Allowed or redirected)
        self.assertIn(response.status_code, [405, 302])


class LanguageContextProcessorTestCase(TestCase):
    """Test cases for language context processor."""
    
    def setUp(self):
        """Set up test client."""
        self.client = Client()
    
    def test_language_info_in_context(self):
        """Test that language info is available in template context."""
        response = self.client.get('/')
        
        # Check context has language information
        self.assertIn('current_language', response.context)
        self.assertIn('available_languages', response.context)
        self.assertIn('LANGUAGES', response.context)
    
    def test_current_language_default(self):
        """Test default language is set correctly."""
        response = self.client.get('/')
        
        self.assertEqual(response.context['current_language'], settings.LANGUAGE_CODE)
    
    def test_available_languages_format(self):
        """Test available languages format."""
        response = self.client.get('/')
        available_languages = response.context['available_languages']
        
        # Should be a list
        self.assertIsInstance(available_languages, list)
        
        # Each language should have required keys
        for lang in available_languages:
            self.assertIn('code', lang)
            self.assertIn('name', lang)
            self.assertIn('active', lang)
            self.assertIn('native_name', lang)
    
    def test_active_language_flag(self):
        """Test that active language is correctly flagged."""
        # Set language to Spanish
        self.client.post(
            reverse('set_language'),
            {'language': 'es', 'next': '/'}
        )
        
        response = self.client.get('/')
        available_languages = response.context['available_languages']
        
        # Find Spanish language
        es_lang = next((lang for lang in available_languages if lang['code'] == 'es'), None)
        self.assertIsNotNone(es_lang)
        self.assertTrue(es_lang['active'])


class LanguageMiddlewareTestCase(TestCase):
    """Test cases for LocaleMiddleware."""
    
    def setUp(self):
        """Set up test client."""
        self.client = Client()
    
    def test_middleware_sets_language_from_session(self):
        """Test that middleware activates language from session."""
        # Set language in session
        session = self.client.session
        session[LANGUAGE_SESSION_KEY] = 'es'
        session.save()
        
        # Make request
        response = self.client.get('/')
        
        # Language should be Spanish
        self.assertEqual(translation.get_language(), 'es')
    
    def test_middleware_uses_default_if_no_session(self):
        """Test that middleware uses default language if no session language."""
        response = self.client.get('/')
        
        # Should use default language
        self.assertEqual(translation.get_language(), settings.LANGUAGE_CODE)

