# Translation Setup Instructions

## ✅ What Has Been Done

1. ✅ Added translation tags (`{% trans %}`) to all key templates
2. ✅ Created Spanish translation file (`locale/es/LC_MESSAGES/django.po`)
3. ✅ Added 62+ Spanish translations
4. ✅ Set Spanish as default language in settings

## 🚀 Next Steps (REQUIRED)

You need to complete these steps to see Spanish translations working:

### Step 1: Activate Virtual Environment

```bash
# On Windows
venv\Scripts\activate

# On Linux/Mac
source venv/bin/activate
```

### Step 2: Extract All Translatable Strings

This will update the django.po file with any new strings we added:

```bash
python manage.py makemessages -l es --ignore=venv
```

**Note:** If you get an error about `xgettext` not found, you need to install gettext:
- **Windows**: Download from https://mlocati.github.io/articles/gettext-iconv-windows.html or use Chocolatey: `choco install gettext`
- **Linux**: `sudo apt-get install gettext` (Ubuntu/Debian) or `sudo yum install gettext` (CentOS/RHEL)
- **Mac**: `brew install gettext`

### Step 3: Compile Translations

Compile the `.po` file into binary `.mo` format that Django uses:

```bash
python manage.py compilemessages
```

### Step 4: Restart Django Server

**Important:** You MUST restart your Django development server for translations to take effect:

```bash
# Stop the server (Ctrl+C)
# Then start it again:
python manage.py runserver
```

### Step 5: Test Translations

1. Visit your site - it should now load in Spanish by default
2. Check the header - all navigation should be in Spanish
3. Browse products - product listings should be in Spanish
4. Use the language switcher to switch to English if needed

## 🔍 Verifying Translations Are Working

After compiling, check that `.mo` file was created:

```bash
# Should exist:
locale/es/LC_MESSAGES/django.mo
```

If the `.mo` file exists, translations should work!

## 🐛 Troubleshooting

### Translations Still Not Showing?

1. **Did you compile messages?** 
   - Run: `python manage.py compilemessages`
   - Check that `django.mo` file exists

2. **Did you restart the server?**
   - Translations are loaded at server startup
   - Stop and restart: `python manage.py runserver`

3. **Check browser cache**
   - Hard refresh: Ctrl+Shift+R (Windows/Linux) or Cmd+Shift+R (Mac)

4. **Verify settings**
   - Check `LANGUAGE_CODE = 'es'` in `nicecommerce/settings/base.py`
   - Check `LocaleMiddleware` is in `MIDDLEWARE` list

### Gettext Not Found Error?

If `makemessages` fails with "xgettext not found":

**Windows:**
- Install gettext from: https://mlocati.github.io/articles/gettext-iconv-windows.html
- Or use Chocolatey: `choco install gettext`
- Add gettext bin directory to PATH

**Linux:**
```bash
sudo apt-get install gettext  # Ubuntu/Debian
sudo yum install gettext      # CentOS/RHEL
```

**Mac:**
```bash
brew install gettext
```

### Adding More Translations

1. Add `{% trans "New Text" %}` to templates
2. Run: `python manage.py makemessages -l es`
3. Edit `locale/es/LC_MESSAGES/django.po` and add translation to `msgstr`
4. Run: `python manage.py compilemessages`
5. Restart server

## 📝 Current Translation Status

✅ **62+ strings translated** including:
- Navigation (Shop, Login, Sign Up, Profile, Orders)
- Product pages (Filters, Categories, Sort, View Details)
- Product details (Description, Material, Size Guide, Add to Cart)
- Stock status (In Stock, Out of Stock, Low Stock)
- Common UI elements (Previous, Next, Search, etc.)

## 🎯 Quick Reference Commands

```bash
# Extract messages for Spanish
python manage.py makemessages -l es --ignore=venv

# Compile messages
python manage.py compilemessages

# Extract for all languages
python manage.py makemessages -l en -l es --ignore=venv

# Or use the helper command
python manage.py extract_translations --compile
```

---

**After completing these steps, your site should display in Spanish by default!** 🇪🇸

