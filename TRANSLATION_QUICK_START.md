# Translation Quick Start Guide

This guide helps translators quickly get started with translating the application.

## Quick Steps

### 1. Extract Translatable Strings

```bash
# Extract all strings for all languages
python manage.py extract_translations

# Or extract for specific language
python manage.py extract_translations --language es
```

### 2. Edit Translation Files

Open the `.po` file for the language you're translating:

- **Spanish**: `locale/es/LC_MESSAGES/django.po`
- **English**: `locale/en/LC_MESSAGES/django.po`

### 3. Add Translations

Each entry looks like this:

```po
#: templates/includes/header.html:35
msgid "Shop"
msgstr "Tienda"
```

- `msgid`: Original English text (DO NOT translate this)
- `msgstr`: Your translation in Spanish

### 4. Compile Messages

After editing, compile the translations:

```bash
python manage.py compilemessages
```

### 5. Test Translations

1. Start the server: `python manage.py runserver`
2. Go to the website
3. Click the language switcher
4. Select Spanish
5. Verify translations appear correctly

## Translation File Structure

```
locale/
├── es/
│   └── LC_MESSAGES/
│       ├── django.po       ← Edit this file
│       └── django.mo       ← Auto-generated (after compilemessages)
└── en/
    └── LC_MESSAGES/
        ├── django.po
        └── django.mo
```

## Common Translation Entries

See `locale/es/LC_MESSAGES/django.po.example` for example translations.

## Tips for Translators

1. **Keep it natural**: Translate meaning, not word-by-word
2. **Be consistent**: Use the same translation for the same English word
3. **Context matters**: Consider where the text appears
4. **Length**: Keep translations similar length to English when possible
5. **Formatting**: Preserve HTML tags and placeholders like `{{ variable }}`

## Example Translation Entry

```po
#: templates/products/detail.html:182
#. Translators: Product description heading
msgid "Description"
msgstr "Descripción"
```

## Getting Help

- See `INTERNATIONALIZATION_GUIDE.md` for detailed documentation
- Check Django i18n docs: https://docs.djangoproject.com/en/stable/topics/i18n/

