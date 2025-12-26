"""
Production settings for nicecommerce project.
"""

import os
from .base import *
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

DEBUG = False

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=[])

# Security settings for production
SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=True)
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
# CSRF trusted origins - should include your PythonAnywhere domain
# Can be set via CSRF_TRUSTED_ORIGINS environment variable (comma-separated)
# Example: CSRF_TRUSTED_ORIGINS=https://yourusername.pythonanywhere.com,https://www.yourdomain.com
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[])
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Static files (use WhiteNoise in production)
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Email backend for production
# Default: SMTP backend (works with any SMTP provider - Gmail, SendGrid, Mailgun, etc.)
# No cloud dependencies required - uses standard SMTP protocol
# Alternative: AWS SES (requires django-ses package) - uncomment and configure if needed
EMAIL_BACKEND = env('EMAIL_BACKEND', default='django.core.mail.backends.smtp.EmailBackend')

# Sentry configuration (if DSN is provided)
SENTRY_DSN = env('SENTRY_DSN', default=None)
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[DjangoIntegration()],
        traces_sample_rate=0.1,
        send_default_pii=False,
        environment='production',
    )

# Production logging
# Use user-accessible path for PythonAnywhere (can be overridden via environment variable)
LOG_FILE_PATH = env('LOG_FILE_PATH', default=os.path.join(BASE_DIR, 'logs', 'django.log'))
LOGGING['handlers']['file']['filename'] = LOG_FILE_PATH
LOGGING['handlers']['file']['level'] = 'WARNING'
LOGGING['loggers']['django']['handlers'] = ['file']
LOGGING['loggers']['nicecommerce']['handlers'] = ['file']

# Database configuration for PythonAnywhere
# Uses environment variables for security
# Set DB_NAME, DB_USER, DB_PASSWORD, DB_HOST in environment variables
# If DATABASE_URL is set, it will be used instead
if env('DATABASE_URL', default=None):
    # Use DATABASE_URL if provided (takes precedence)
    DATABASES = {
        'default': env.db('DATABASE_URL')
    }
    # Add MySQL-specific options
    if DATABASES['default']['ENGINE'] == 'django.db.backends.mysql':
        DATABASES['default']['OPTIONS'] = {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            'isolation_level': 'read committed',
        }
else:
    # Use individual environment variables for PythonAnywhere
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': env('DB_NAME', default=''),
            'USER': env('DB_USER', default=''),
            'PASSWORD': env('DB_PASSWORD', default=''),
            'HOST': env('DB_HOST', default=''),
            'PORT': env('DB_PORT', default='3306'),
            'OPTIONS': {
                'charset': 'utf8mb4',
                'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
                'isolation_level': 'read committed',
            }
        }
    }

# Disable CORS for production (configure specific origins)
CORS_ALLOW_ALL_ORIGINS = False

# Production cache configuration (DatabaseCache for multi-server deployments)
# For single server, LocMemCache is fine and faster
# Uncomment to use DatabaseCache:
# CACHES = {
#     'default': {
#         'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
#         'LOCATION': 'cache_table',
#         'KEY_PREFIX': 'nicecommerce',
#         'TIMEOUT': 300,
#     }
# }
# Note: Run 'python manage.py createcachetable' after switching to DatabaseCache

