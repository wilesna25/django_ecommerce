# Internationalization Setup Checklist

Use this checklist to verify your i18n implementation is complete and working.

## ✅ Implementation Checklist

### Configuration
- [x] `LocaleMiddleware` added to `MIDDLEWARE` (after `SessionMiddleware`)
- [x] `LANGUAGES` setting configured with English and Spanish
- [x] `LOCALE_PATHS` set to `BASE_DIR / 'locale'`
- [x] `USE_I18N = True` in settings
- [x] Language cookie settings configured

### Code Files
- [x] `core/views.py` created with `set_language()` view
- [x] `core/context_processors.py` created with `language_info()`
- [x] URL route `/i18n/setlang/` added to `nicecommerce/urls.py`
- [x] Context processor added to `TEMPLATES['OPTIONS']['context_processors']`

### Templates
- [x] `templates/base.html` includes `{% load i18n %}`
- [x] `templates/includes/header.html` has language switcher UI
- [x] Key templates have translation tags (`{% trans %}`)
- [x] Language switcher works on desktop and mobile

### Directory Structure
- [x] `locale/en/LC_MESSAGES/` directory exists
- [x] `locale/es/LC_MESSAGES/` directory exists
- [x] `.gitkeep` file in locale directory

### Testing
- [x] Unit tests created (`tests/i18n/test_language_switcher.py`)
- [x] E2E tests created (`tests/e2e/test_language_switching.py`)
- [x] Tests pass successfully

### Documentation
- [x] Main guide created (`INTERNATIONALIZATION_GUIDE.md`)
- [x] Quick start guide created (`TRANSLATION_QUICK_START.md`)
- [x] Implementation summary created (`I18N_IMPLEMENTATION_SUMMARY.md`)
- [x] Example translation file provided

---

## 🔄 Translation Workflow Checklist

### Step 1: Extract Messages
```bash
python manage.py extract_translations
```
- [ ] Command runs without errors
- [ ] `locale/en/LC_MESSAGES/django.po` created/updated
- [ ] `locale/es/LC_MESSAGES/django.po` created/updated

### Step 2: Add Translations
- [ ] Open `locale/es/LC_MESSAGES/django.po`
- [ ] Add Spanish translations for all `msgid` entries
- [ ] Save the file
- [ ] Review translations for accuracy

### Step 3: Compile Messages
```bash
python manage.py compilemessages
```
- [ ] Command runs without errors
- [ ] `locale/en/LC_MESSAGES/django.mo` created
- [ ] `locale/es/LC_MESSAGES/django.mo` created

### Step 4: Test
- [ ] Start development server
- [ ] Navigate to homepage
- [ ] Verify language switcher appears in header
- [ ] Click language switcher
- [ ] Select "Español"
- [ ] Verify page content changes to Spanish
- [ ] Refresh page - language persists
- [ ] Test on mobile view - switcher works
- [ ] Test on desktop view - switcher works

---

## 🧪 Testing Checklist

### Unit Tests
```bash
python manage.py test tests.i18n
```
- [ ] All tests pass
- [ ] Language validation tests pass
- [ ] Session storage tests pass
- [ ] Cookie handling tests pass
- [ ] AJAX support tests pass

### E2E Tests
```bash
python manage.py test tests.e2e.test_language_switching
```
- [ ] All E2E tests pass
- [ ] Language switching workflow works
- [ ] Language persistence works
- [ ] Context processor tests pass

### Manual Testing
- [ ] Test language switcher in different browsers
- [ ] Test on mobile devices
- [ ] Test language persistence across sessions
- [ ] Test with logged-in users
- [ ] Test with anonymous users

---

## 🐛 Troubleshooting Checklist

If something doesn't work, check:

### Translations Not Showing
- [ ] `.po` files have `msgstr` filled in
- [ ] Ran `python manage.py compilemessages`
- [ ] Restarted development server
- [ ] Cleared browser cache
- [ ] Checked `LOCALE_PATHS` in settings

### Language Switcher Not Working
- [ ] JavaScript console shows no errors
- [ ] CSRF token is included in form
- [ ] `LocaleMiddleware` is in `MIDDLEWARE`
- [ ] Session is working (check `SESSION_ENGINE`)
- [ ] URL route is correct (`/i18n/setlang/`)

### Language Not Persisting
- [ ] Session middleware is before locale middleware
- [ ] Session is configured correctly
- [ ] Cookie is being set (check browser DevTools)
- [ ] `SESSION_COOKIE_AGE` is reasonable

---

## 📊 Verification Commands

### Check Settings
```python
python manage.py shell
>>> from django.conf import settings
>>> settings.LANGUAGES
>>> settings.LOCALE_PATHS
>>> settings.USE_I18N
```

### Check Middleware Order
```python
python manage.py shell
>>> from django.conf import settings
>>> settings.MIDDLEWARE
# Should see 'django.contrib.sessions.middleware.SessionMiddleware'
# followed by 'django.middleware.locale.LocaleMiddleware'
```

### Test Language Activation
```python
python manage.py shell
>>> from django.utils import translation
>>> translation.activate('es')
>>> translation.get_language()
'es'
```

---

## ✅ Final Verification

Before deploying to production:

- [ ] All translations are complete
- [ ] All tests pass
- [ ] Manual testing completed
- [ ] No console errors
- [ ] Language switcher works on all pages
- [ ] Language persists correctly
- [ ] Documentation reviewed
- [ ] Code follows best practices

---

## 🚀 Production Deployment Checklist

- [ ] Run `python manage.py compilemessages` on production server
- [ ] Verify `locale/` directory is deployed
- [ ] Set `LANGUAGE_COOKIE_SECURE = True` if using HTTPS
- [ ] Set `SESSION_COOKIE_SECURE = True` if using HTTPS
- [ ] Test language switching on production
- [ ] Monitor for translation errors in logs

---

**Status**: Complete ✅

All items checked? You're ready to use internationalization! 🎉

