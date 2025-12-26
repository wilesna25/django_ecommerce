"""
Base Django settings for nicecommerce project.

This file contains common settings that are shared across all environments.
Environment-specific settings should be in development.py, production.py, or testing.py
"""

import os
from pathlib import Path
import environ

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Initialize environment variables
env = environ.Env(
    DEBUG=(bool, False),
)

# Read .env file if it exists
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env('SECRET_KEY', default='django-insecure-change-this-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env('DEBUG', default=False)

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])

# Application definition
INSTALLED_APPS = [
    # Django core apps
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    
    # Third-party apps
    'rest_framework',
    'corsheaders',
    'django_extensions',
    
    # Local apps
    'core',
    'accounts',
    'products',
    'cart',
    'orders',
    'payments',
    'admin_panel',
    'ai_chat',
    'inventory',
    'financial_control',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',  # Must come after SessionMiddleware and before CommonMiddleware
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Custom middleware
    'core.middleware.AuthenticationRequiredMiddleware',
    'core.middleware.AdminRequiredMiddleware',
    # Optional: Uncomment to enable global rate limiting middleware
    # Note: You can also use @rate_limit decorator on specific views for more granular control
    # 'core.middleware.RateLimitMiddleware',
]

ROOT_URLCONF = 'nicecommerce.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',  # Django's built-in i18n context processor
                'cart.context_processors.cart',
                'core.context_processors.language_info',  # Custom language info processor
            ],
        },
    },
]

WSGI_APPLICATION = 'nicecommerce.wsgi.application'

# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases
# MySQL/MariaDB configuration
DATABASES = {
    'default': env.db(
        'DATABASE_URL',
        default=f"mysql://nicecommerce:nicecommerce@localhost:3306/nicecommerce"
    )
}

# MySQL-specific settings
DATABASES['default']['OPTIONS'] = {
    'charset': 'utf8mb4',
    'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
    'isolation_level': 'read committed',
}

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 8,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/
LANGUAGE_CODE = 'es'  # Default language set to Spanish

# Available languages for the application
LANGUAGES = [
    ('en', 'English'),
    ('es', 'Spanish'),
]

# Location of translation files
LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

# Language cookie settings
LANGUAGE_COOKIE_NAME = 'django_language'
LANGUAGE_COOKIE_AGE = 60 * 60 * 24 * 365  # 1 year
LANGUAGE_COOKIE_PATH = '/'
LANGUAGE_COOKIE_DOMAIN = None
LANGUAGE_COOKIE_SAMESITE = 'Lax'
LANGUAGE_COOKIE_SECURE = False  # Set to True in production with HTTPS

TIME_ZONE = 'UTC'
USE_I18N = True
USE_L10N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Media files (user uploaded)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Session configuration
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7  # 7 days
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = env('SESSION_COOKIE_SECURE', default=False)
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_SAVE_EVERY_REQUEST = False

# CSRF configuration
CSRF_COOKIE_SECURE = env('CSRF_COOKIE_SECURE', default=False)
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[])

# Security settings
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Email configuration
# Using Django's built-in SMTP backend (no cloud dependencies)
# Supports any SMTP provider: Gmail, SendGrid, Mailgun, Outlook, etc.
# For development: uses console backend (emails printed to console)
# For production: uses SMTP backend (configure EMAIL_HOST, EMAIL_HOST_USER, etc.)
EMAIL_BACKEND = env('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = env('EMAIL_HOST', default='localhost')
EMAIL_PORT = env.int('EMAIL_PORT', default=587)
EMAIL_USE_TLS = env.bool('EMAIL_USE_TLS', default=True)
EMAIL_HOST_USER = env('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='noreply@nicecommerce.com')

# Alternative: AWS SES (requires django-ses package and AWS credentials)
# EMAIL_BACKEND = 'django_ses.SESBackend'
# AWS_SES_REGION_NAME = 'us-east-1'
# AWS_SES_REGION_ENDPOINT = 'email.us-east-1.amazonaws.com'
# AWS_ACCESS_KEY_ID = env('AWS_ACCESS_KEY_ID', default='')
# AWS_SECRET_ACCESS_KEY = env('AWS_SECRET_ACCESS_KEY', default='')

# Site ID (for django.contrib.sites)
SITE_ID = 1

# Logging configuration
# Ensure logs directory exists
LOGS_DIR = BASE_DIR / 'logs'
LOGS_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': LOGS_DIR / 'django.log',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': env('DJANGO_LOG_LEVEL', default='INFO'),
            'propagate': False,
        },
        'nicecommerce': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
    },
}

# Django REST Framework configuration
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
}

# CORS settings (for AJAX requests)
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS', default=[])
CORS_ALLOW_CREDENTIALS = True

# Cache configuration (Django built-in - optimized for single server)
# Uses LocMemCache - fastest option for single server deployments
# For production with multiple servers, use DatabaseCache (see production.py)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'nicecommerce-cache',
        'KEY_PREFIX': 'nicecommerce',
        'TIMEOUT': 300,  # 5 minutes default timeout
        'OPTIONS': {
            'MAX_ENTRIES': 50000,  # Increased for startup growth (was 10000)
            'CULL_FREQUENCY': 3,  # Remove 1/3 of entries when MAX_ENTRIES is reached
        }
    }
}

# Cache timeouts for different content types (in seconds)
CACHE_TIMEOUTS = {
    'product_list': 300,      # 5 minutes - product listings
    'product_detail': 600,     # 10 minutes - individual products
    'category_list': 1800,     # 30 minutes - categories (rarely change)
    'user_profile': 60,        # 1 minute - user profiles
    'cart': 3600,              # 1 hour - cart data
    'analytics': 3600,         # 1 hour - analytics data
    'rate_limit': 60,          # 1 minute - rate limiting counters
}

# Alternative cache backends (uncomment to use):
# 
# Database Cache (for production with multiple servers):
# Requires: python manage.py createcachetable
# CACHES = {
#     'default': {
#         'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
#         'LOCATION': 'cache_table',
#         'KEY_PREFIX': 'nicecommerce',
#         'TIMEOUT': 300,
#     }
# }
#
# File-based Cache (simple, persistent, but slower):
# CACHES = {
#     'default': {
#         'BACKEND': 'django.core.cache.backends.filebased.FileBasedCache',
#         'LOCATION': BASE_DIR / 'cache',
#         'KEY_PREFIX': 'nicecommerce',
#         'TIMEOUT': 300,
#     }
# }

# File Storage Configuration
# Using Django's default local file storage (in-house solution)
# Media files are stored locally in MEDIA_ROOT directory
# For production, consider using a local network storage or self-hosted solution
DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'

# MercadoPago configuration
MERCADOPAGO_ACCESS_TOKEN = env('MERCADOPAGO_ACCESS_TOKEN', default='')
MERCADOPAGO_WEBHOOK_SECRET = env('MERCADOPAGO_WEBHOOK_SECRET', default='')

# AI Chat Configuration (Optional - can be disabled for fully in-house setup)
# Leave GEMINI_API_KEY empty to disable AI chat feature
# Alternative: Use local LLM (Ollama, LocalAI) or self-hosted solution
GEMINI_API_KEY = env('GEMINI_API_KEY', default='')

# Application URL
APP_URL = env('APP_URL', default='http://localhost:8000')

# Rate limiting configuration (optimized for startup)
# Using Django's built-in cache - no external dependencies
RATELIMIT_ENABLE = env.bool('RATELIMIT_ENABLE', default=True)

# Global rate limits (applied by middleware if enabled)
# These are moderate limits that protect against abuse while allowing growth
RATELIMIT_REQUESTS_PER_MINUTE = env.int('RATELIMIT_REQUESTS_PER_MINUTE', default=120)  # 120/min = 2/sec
RATELIMIT_REQUESTS_PER_HOUR = env.int('RATELIMIT_REQUESTS_PER_HOUR', default=2000)     # 2000/hour
RATELIMIT_REQUESTS_PER_DAY = env.int('RATELIMIT_REQUESTS_PER_DAY', default=20000)      # 20000/day

# Specific rate limits for different endpoint types
RATELIMIT_LOGIN_ATTEMPTS = env.int('RATELIMIT_LOGIN_ATTEMPTS', default=5)              # 5 attempts
RATELIMIT_LOGIN_PERIOD = env.int('RATELIMIT_LOGIN_PERIOD', default=900)               # 15 minutes
RATELIMIT_SIGNUP_ATTEMPTS = env.int('RATELIMIT_SIGNUP_ATTEMPTS', default=5)            # 5 signups
RATELIMIT_SIGNUP_PERIOD = env.int('RATELIMIT_SIGNUP_PERIOD', default=900)              # 15 minutes
RATELIMIT_PASSWORD_RESET = env.int('RATELIMIT_PASSWORD_RESET', default=3)              # 3 requests
RATELIMIT_PASSWORD_RESET_PERIOD = env.int('RATELIMIT_PASSWORD_RESET_PERIOD', default=3600)  # 1 hour
RATELIMIT_CHECKOUT_ATTEMPTS = env.int('RATELIMIT_CHECKOUT_ATTEMPTS', default=10)       # 10 attempts
RATELIMIT_CHECKOUT_PERIOD = env.int('RATELIMIT_CHECKOUT_PERIOD', default=60)           # 1 minute
RATELIMIT_API_REQUESTS = env.int('RATELIMIT_API_REQUESTS', default=60)                # 60 requests
RATELIMIT_API_PERIOD = env.int('RATELIMIT_API_PERIOD', default=60)                  # 1 minute
RATELIMIT_PUBLIC_PAGES = env.int('RATELIMIT_PUBLIC_PAGES', default=100)                # 100 requests
RATELIMIT_PUBLIC_PAGES_PERIOD = env.int('RATELIMIT_PUBLIC_PAGES_PERIOD', default=60)  # 1 minute

# Rate limit patterns (regex patterns for URLs to rate limit, empty = all URLs)
# Empty list means middleware applies to all URLs (except exempt patterns)
RATELIMIT_PATTERNS = env.list('RATELIMIT_PATTERNS', default=[])

# Rate limit exempt patterns (URLs that should not be rate limited)
RATELIMIT_EXEMPT_PATTERNS = env.list('RATELIMIT_EXEMPT_PATTERNS', default=[
    r'^/admin/',           # Django admin (has its own protection)
    r'^/static/',          # Static files
    r'^/media/',           # Media files
    r'^/favicon\.ico',     # Favicon
    r'^/robots\.txt',      # Robots.txt
])

# Low stock alert configuration
LOW_STOCK_THRESHOLD = env.int('LOW_STOCK_THRESHOLD', default=10)
LOW_STOCK_EMAIL_ENABLED = env.bool('LOW_STOCK_EMAIL_ENABLED', default=False)
LOW_STOCK_EMAIL_RECIPIENTS = env.list('LOW_STOCK_EMAIL_RECIPIENTS', default=[])

# Slack webhook for notifications (optional)
SLACK_WEBHOOK_URL = env('SLACK_WEBHOOK_URL', default='')

