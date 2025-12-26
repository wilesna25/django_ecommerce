"""
Development settings for nicecommerce project.
"""

from .base import *

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']

# Add debug toolbar
INSTALLED_APPS += ['debug_toolbar']
MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')

# Debug toolbar configuration
INTERNAL_IPS = ['127.0.0.1', 'localhost']

# Development-specific email backend
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Development-specific logging
LOGGING['loggers']['nicecommerce']['level'] = 'DEBUG'

# Development cache configuration
# Using LocMemCache for development (faster than DummyCache, allows testing cache functionality)
# Switch to DummyCache if you want to disable caching completely during development
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'nicecommerce-dev-cache',
        'KEY_PREFIX': 'nicecommerce-dev',
        'TIMEOUT': 300,
        'OPTIONS': {
            'MAX_ENTRIES': 1000,
        }
    }
}
# To disable caching in development, uncomment:
# CACHES = {
#     'default': {
#         'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
#     }
# }

# CORS settings for development
CORS_ALLOW_ALL_ORIGINS = True

# Allow less secure session cookies in development
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

