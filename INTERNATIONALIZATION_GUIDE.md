# Django Internationalization (i18n) Implementation Guide

## Table of Contents

1. [Overview](#overview)
2. [Architecture Diagram](#architecture-diagram)
3. [Implementation Details](#implementation-details)
4. [Setup Instructions](#setup-instructions)
5. [Usage Guide](#usage-guide)
6. [Testing](#testing)
7. [Best Practices](#best-practices)
8. [Troubleshooting](#troubleshooting)

---

## Overview

This Django application has been internationalized to support multiple languages (English and Spanish). The implementation follows Django's built-in internationalization framework and includes:

- **Language Support**: English (en) and Spanish (es)
- **Language Switcher**: UI component for users to change language preference
- **Session-based Storage**: Language preference stored in user session
- **Cookie Support**: Optional cookie for client-side language preference
- **Context Processor**: Language information available in all templates
- **Comprehensive Testing**: Unit tests and E2E tests

---

## Architecture Diagram

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      User Browser                            │
│  ┌──────────────────────────────────────────────────────┐   │
│  │          Language Switcher Button (UI)               │   │
│  │  [EN] [ES]                                          │   │
│  └──────────────────────────────────────────────────────┘   │
└───────────────────────┬─────────────────────────────────────┘
                        │ HTTP POST
                        │ /i18n/setlang/
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                  Django Application                          │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              URL Routing (urls.py)                   │   │
│  │  path('i18n/setlang/', core_views.set_language)     │   │
│  └───────────────────────┬───────────────────────────────┘   │
│                          ▼                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         Language Switcher View                       │   │
│  │  core/views.py::set_language()                       │   │
│  │  • Validates language code                           │   │
│  │  • Sets session[LANGUAGE_SESSION_KEY]                │   │
│  │  • Sets language cookie                              │   │
│  │  • Redirects to next URL                             │   │
│  └───────────────────────┬───────────────────────────────┘   │
│                          ▼                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │           LocaleMiddleware                           │   │
│  │  django.middleware.locale.LocaleMiddleware           │   │
│  │  • Reads language from session                       │   │
│  │  • Activates language for request                    │   │
│  │  • Sets translation.get_language()                   │   │
│  └───────────────────────┬───────────────────────────────┘   │
│                          ▼                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         Context Processors                           │   │
│  │  core/context_processors.py::language_info()         │   │
│  │  • Adds current_language to context                  │   │
│  │  • Adds available_languages to context               │   │
│  │  • Adds is_rtl flag                                  │   │
│  └───────────────────────┬───────────────────────────────┘   │
│                          ▼                                    │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              Template Rendering                      │   │
│  │  • {% load i18n %}                                   │   │
│  │  • {% trans "Text" %}                                │   │
│  │  • {% blocktrans %}Text{% endblocktrans %}           │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### Request Flow Diagram

```
User Request
    │
    ├─► LocaleMiddleware
    │   │
    │   ├─► Check session[LANGUAGE_SESSION_KEY]
    │   │   │
    │   │   └─► If found: Activate language
    │   │
    │   └─► If not found: Use LANGUAGE_CODE (default)
    │
    ├─► View Processing
    │   │
    │   └─► translation.get_language() returns active language
    │
    ├─► Context Processors
    │   │
    │   └─► language_info() adds language data to context
    │
    └─► Template Rendering
        │
        ├─► {% trans %} tags translated using .po files
        │
        └─► Rendered HTML with translated content
```

### Language Switcher Flow Diagram

```
User Clicks Language Switcher
    │
    ├─► JavaScript: toggleLanguageMenu()
    │   └─► Shows dropdown with language options
    │
    ├─► User Selects Language (e.g., "Español")
    │
    ├─► Form Submission (POST)
    │   │
    │   ├─► URL: /i18n/setlang/
    │   ├─► Data: {language: 'es', next: '/current/page/'}
    │   └─► CSRF Token included
    │
    ├─► set_language() View
    │   │
    │   ├─► Validate language code (in LANGUAGES setting)
    │   │
    │   ├─► Set session[LANGUAGE_SESSION_KEY] = 'es'
    │   │
    │   ├─► Set language cookie
    │   │
    │   └─► Redirect to 'next' URL (preserves current page)
    │
    └─► Page Reloads with Spanish Content
        │
        └─► LocaleMiddleware activates Spanish for all subsequent requests
```

### Data Flow Diagram

```
┌──────────────┐
│   Settings   │
│  LANGUAGES   │────┐
│  LOCALE_PATHS│    │
└──────────────┘    │
                    │
                    ▼
         ┌─────────────────────┐
         │  Translation Files  │
         │  locale/            │
         │  ├── en/            │
         │  │   └── LC_MESSAGES│
         │  │       └── django.po│
         │  └── es/            │
         │      └── LC_MESSAGES│
         │          └── django.po│
         └─────────────────────┘
                    │
                    ▼
         ┌─────────────────────┐
         │  Compiled .mo files │
         │  (compilemessages)  │
         └─────────────────────┘
                    │
                    ▼
         ┌─────────────────────┐
         │  Template Tags      │
         │  {% trans %}        │
         └─────────────────────┘
                    │
                    ▼
         ┌─────────────────────┐
         │  Translated HTML    │
         └─────────────────────┘
```

---

## Implementation Details

### 1. Settings Configuration (`nicecommerce/settings/base.py`)

```python
# Languages configuration
LANGUAGE_CODE = 'en'  # Default language
LANGUAGES = [
    ('en', 'English'),
    ('es', 'Spanish'),
]

# Translation files location
LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

# Language cookie settings
LANGUAGE_COOKIE_NAME = 'django_language'
LANGUAGE_COOKIE_AGE = 60 * 60 * 24 * 365  # 1 year
```

**Key Settings:**
- `LANGUAGE_CODE`: Default language for the application
- `LANGUAGES`: List of available languages with display names
- `LOCALE_PATHS`: Directory where translation files are stored
- `USE_I18N`: Must be `True` to enable internationalization
- `LocaleMiddleware`: Added to `MIDDLEWARE` list (after SessionMiddleware)

### 2. Middleware (`MIDDLEWARE` configuration)

```python
MIDDLEWARE = [
    # ... other middleware ...
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',  # ← Must be here
    'django.middleware.common.CommonMiddleware',
    # ... other middleware ...
]
```

**Order is Critical:**
- `LocaleMiddleware` must come **after** `SessionMiddleware`
- `LocaleMiddleware` must come **before** `CommonMiddleware`
- This ensures session is available for language preference storage

### 3. Language Switcher View (`core/views.py`)

```python
@require_POST
def set_language(request):
    """
    Set the user's language preference.
    
    Features:
    - Validates language code against LANGUAGES
    - Stores in session for persistence
    - Sets cookie for client-side preference
    - Supports AJAX requests
    - Sanitizes redirect URLs (prevents open redirects)
    """
    language_code = request.POST.get('language')
    
    if language_code and language_code in dict(settings.LANGUAGES):
        translation.activate(language_code)
        request.session[translation.LANGUAGE_SESSION_KEY] = language_code
        # ... set cookie and redirect ...
```

**Security Features:**
- Uses `@require_POST` to prevent CSRF via GET
- Validates language code against allowed languages
- Sanitizes redirect URLs to prevent open redirect attacks

### 4. Context Processor (`core/context_processors.py`)

```python
def language_info(request):
    """
    Makes language information available in all templates.
    
    Adds to context:
    - current_language: Current language code ('en' or 'es')
    - available_languages: List of all languages with metadata
    - is_rtl: Boolean for right-to-left languages
    """
    return {
        'current_language': translation.get_language(),
        'available_languages': [...],
        'is_rtl': False,  # For future RTL language support
    }
```

### 5. Template Integration

**Base Template (`templates/base.html`):**
```django
{% load i18n %}
<html lang="{{ current_language|default:'en' }}">
```

**Language Switcher (`templates/includes/header.html`):**
```django
{% load i18n %}
<div class="language-switcher">
    {% for lang in available_languages %}
        <form method="post" action="{% url 'set_language' %}">
            {% csrf_token %}
            <input type="hidden" name="language" value="{{ lang.code }}">
            <button type="submit">{{ lang.native_name }}</button>
        </form>
    {% endfor %}
</div>
```

**Translatable Strings:**
```django
{% trans "Shop" %}
{% trans "Login" %}
{% blocktrans %}You have {{ count }} items{% endblocktrans %}
```

---

## Setup Instructions

### Step 1: Verify Settings

Ensure your `settings/base.py` has the correct configuration:

```python
USE_I18N = True
USE_L10N = True
LANGUAGE_CODE = 'en'
LANGUAGES = [
    ('en', 'English'),
    ('es', 'Spanish'),
]
LOCALE_PATHS = [BASE_DIR / 'locale']
```

### Step 2: Create Locale Directories

The locale directories are already created. If you need to recreate them:

```bash
# On Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "locale\en\LC_MESSAGES", "locale\es\LC_MESSAGES"

# On Linux/Mac
mkdir -p locale/en/LC_MESSAGES locale/es/LC_MESSAGES
```

### Step 3: Extract Translatable Strings

Extract all translatable strings from templates and Python code:

```bash
# Extract messages for English
python manage.py makemessages -l en

# Extract messages for Spanish
python manage.py makemessages -l es
```

This creates/updates `locale/en/LC_MESSAGES/django.po` and `locale/es/LC_MESSAGES/django.po`

### Step 4: Translate Strings

Edit the `.po` files and add translations:

**`locale/es/LC_MESSAGES/django.po`:**
```po
msgid "Shop"
msgstr "Tienda"

msgid "Login"
msgstr "Iniciar sesión"

msgid "Sign Up"
msgstr "Registrarse"
```

### Step 5: Compile Messages

Compile the translation files to binary `.mo` format:

```bash
python manage.py compilemessages
```

### Step 6: Test Language Switching

1. Start the development server: `python manage.py runserver`
2. Navigate to the homepage
3. Click the language switcher button
4. Select "Español"
5. Verify the page content changes to Spanish

---

## Usage Guide

### For Developers

#### Adding New Translatable Strings

**In Templates:**
```django
{% load i18n %}
<h1>{% trans "Welcome" %}</h1>
<p>{% blocktrans %}Hello, {{ user_name }}!{% endblocktrans %}</p>
```

**In Python Code:**
```python
from django.utils.translation import gettext_lazy as _

class MyModel(models.Model):
    name = models.CharField(_("Name"), max_length=100)
    description = models.TextField(_("Description"))
```

**In Views:**
```python
from django.utils.translation import gettext as _
from django.contrib import messages

messages.success(request, _("Your profile has been updated."))
```

#### Updating Translations

1. Add `{% trans %}` tags or `_()` calls in your code
2. Run `python manage.py makemessages -l en -l es`
3. Edit the `.po` files with translations
4. Run `python manage.py compilemessages`
5. Restart the server

#### Programmatic Language Switching

```python
from django.utils import translation

# Activate a language
translation.activate('es')

# Get current language
current_lang = translation.get_language()  # Returns 'es'

# Deactivate (use default)
translation.deactivate()
```

### For Translators

1. Open `locale/es/LC_MESSAGES/django.po` in a text editor
2. Find the strings that need translation (look for `msgid`)
3. Add Spanish translation in the `msgstr` field
4. Save the file
5. Run `python manage.py compilemessages`
6. Test the translations in the application

**Example Translation Entry:**
```po
#: templates/includes/header.html:35
msgid "Shop"
msgstr "Tienda"
```

---

## Testing

### Running Tests

```bash
# Run all i18n tests
python manage.py test tests.i18n

# Run specific test class
python manage.py test tests.i18n.test_language_switcher.LanguageSwitcherTestCase

# Run E2E tests
python manage.py test tests.e2e.test_language_switching
```

### Test Coverage

The test suite includes:

1. **Unit Tests** (`tests/i18n/test_language_switcher.py`):
   - Language validation
   - Session storage
   - Cookie handling
   - AJAX support
   - Security (URL sanitization)

2. **E2E Tests** (`tests/e2e/test_language_switching.py`):
   - Complete user workflow
   - Language persistence
   - UI element verification
   - Multi-language switching

### Writing New Tests

```python
from django.test import TestCase
from django.urls import reverse

class MyI18nTest(TestCase):
    def test_my_feature(self):
        response = self.client.post(
            reverse('set_language'),
            {'language': 'es', 'next': '/'}
        )
        self.assertEqual(response.status_code, 200)
```

---

## Best Practices

### 1. Template Translation

✅ **DO:**
```django
{% trans "Welcome" %}
{% blocktrans %}Hello, {{ name }}!{% endblocktrans %}
```

❌ **DON'T:**
```django
{{ "Welcome"|trans }}  <!-- Wrong syntax -->
```

### 2. Python Code Translation

✅ **DO:**
```python
from django.utils.translation import gettext_lazy as _

name = models.CharField(_("Name"), max_length=100)
```

❌ **DON'T:**
```python
name = models.CharField("Name", max_length=100)  # Not translatable
```

### 3. String Context

Use context when the same string has different meanings:

```python
from django.utils.translation import pgettext_lazy

# Different translations for same English word
name = models.CharField(pgettext_lazy("context", "Name"), ...)
```

### 4. Pluralization

Handle plural forms correctly:

```django
{% blocktrans count counter=items|length %}
You have {{ counter }} item.
{% plural %}
You have {{ counter }} items.
{% endblocktrans %}
```

### 5. Date and Number Formatting

Django automatically formats dates and numbers based on language:

```python
from django.utils import formats

# Automatically uses correct format for current language
formatted_date = formats.date_format(date_object)
```

### 6. URL Patterns (Advanced)

For language-specific URLs, use `i18n_patterns`:

```python
from django.conf.urls.i18n import i18n_patterns

urlpatterns += i18n_patterns(
    path('products/', include('products.urls')),
    prefix_default_language=False,  # /products/ instead of /en/products/
)
```

---

## Troubleshooting

### Issue: Translations not showing

**Symptoms:** Strings remain in English after switching to Spanish

**Solutions:**
1. Verify `.po` files have translations (`msgstr` is filled)
2. Run `python manage.py compilemessages`
3. Restart the development server
4. Clear browser cache
5. Check `LOCALE_PATHS` in settings

### Issue: Language switcher not working

**Symptoms:** Clicking language switcher does nothing

**Solutions:**
1. Check JavaScript console for errors
2. Verify CSRF token is included in form
3. Check that `LocaleMiddleware` is in `MIDDLEWARE`
4. Verify session is working (check `SESSION_ENGINE`)

### Issue: Language resets on page reload

**Symptoms:** Language preference doesn't persist

**Solutions:**
1. Verify session is configured correctly
2. Check that `LocaleMiddleware` reads from session
3. Verify cookie is being set (check browser DevTools)
4. Check `SESSION_COOKIE_AGE` setting

### Issue: Some strings not translated

**Symptoms:** Some text translated, some not

**Solutions:**
1. Run `makemessages` again to extract new strings
2. Check that strings are marked with `{% trans %}` or `_()`
3. Verify `.po` files have translations for those strings
4. Run `compilemessages` after editing `.po` files

### Debug Mode

Enable translation debugging:

```python
# In settings.py
DEBUG = True

# Add to settings to see which strings aren't translated
# (Shows original string if translation missing)
USE_I18N = True
```

---

## Additional Resources

- [Django i18n Documentation](https://docs.djangoproject.com/en/stable/topics/i18n/)
- [Translation Files Format (.po)](https://www.gnu.org/software/gettext/manual/html_node/PO-Files.html)
- [LocaleMiddleware Reference](https://docs.djangoproject.com/en/stable/ref/middleware/#django.middleware.locale.LocaleMiddleware)

---

## Summary

This internationalization implementation provides:

✅ **Full i18n support** for English and Spanish
✅ **User-friendly language switcher** in the header
✅ **Session-based persistence** of language preference
✅ **Comprehensive testing** (unit + E2E)
✅ **Security best practices** (CSRF, validation, URL sanitization)
✅ **Developer-friendly** workflow for adding translations
✅ **Production-ready** configuration

The implementation follows Django best practices and is ready for production deployment on PythonAnywhere or any Django hosting platform.

