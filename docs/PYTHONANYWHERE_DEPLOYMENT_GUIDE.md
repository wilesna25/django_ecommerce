# PythonAnywhere Deployment Guide - Payment Configuration

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Initial Setup](#initial-setup)
3. [Payment Configuration](#payment-configuration)
4. [Webhook Configuration](#webhook-configuration)
5. [Session Configuration](#session-configuration)
6. [Testing & Verification](#testing--verification)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

Before deploying, ensure you have:

- ✅ PythonAnywhere account (Free or Paid)
- ✅ MercadoPago developer account
- ✅ MercadoPago Access Token
- ✅ Domain name configured (if using custom domain)

---

## Initial Setup

### Step 1: Upload Your Code

**Option A: Using Git (Recommended)**
```bash
# SSH into your PythonAnywhere console
cd ~
git clone https://github.com/yourusername/django_nicecommerce.git
cd django_nicecommerce
```

**Option B: Using Files Tab**
1. Go to Files tab in PythonAnywhere
2. Upload your project files
3. Extract if needed

### Step 2: Create Virtual Environment

```bash
# In PythonAnywhere console
cd ~/django_nicecommerce
python3.10 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 3: Database Setup

**For MySQL (PythonAnywhere provides MySQL):**
```bash
# Create database (if not exists)
mysql -u yourusername -p -e "CREATE DATABASE nicecommerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# Run migrations
python manage.py migrate
```

**For SQLite (Development only):**
```bash
# SQLite is already configured by default
python manage.py migrate
```

---

## Payment Configuration

### Step 1: Get MercadoPago Access Token

1. Go to [MercadoPago Developers Panel](https://www.mercadopago.com.ar/developers/panel)
2. Log in or create account
3. Create a new application or select existing
4. Go to **Credentials** section
5. Copy your **Access Token**:
   - **Test credentials** for testing
   - **Production credentials** for live payments

### Step 2: Configure Environment Variables

**Method 1: Using PythonAnywhere Web Tab (Recommended)**

1. Go to **Web** tab in PythonAnywhere dashboard
2. Scroll down to **Environment variables** section
3. Add the following variables:

```
MERCADOPAGO_ACCESS_TOKEN=APP_USR-your-access-token-here
APP_URL=https://yourusername.pythonanywhere.com
MERCADOPAGO_WEBHOOK_SECRET=your-webhook-secret-optional
DEBUG=False
SECRET_KEY=your-secret-key-here
```

**Method 2: Using .env File**

```bash
# Create .env file in project root
cd ~/django_nicecommerce
nano .env
```

Add to `.env`:
```bash
MERCADOPAGO_ACCESS_TOKEN=APP_USR-your-access-token-here
APP_URL=https://yourusername.pythonanywhere.com
MERCADOPAGO_WEBHOOK_SECRET=your-webhook-secret-optional
DEBUG=False
SECRET_KEY=your-secret-key-here
DATABASE_URL=mysql://yourusername:password@yourusername.mysql.pythonanywhere-services.com/yourusername$nicecommerce
```

**Important:** Make sure `.env` is in `.gitignore` to prevent committing secrets!

### Step 3: Update Django Settings

Edit `nicecommerce/settings/production.py` (or create it):

```python
# nicecommerce/settings/production.py
from .base import *

DEBUG = False
ALLOWED_HOSTS = ['yourusername.pythonanywhere.com']

# Payment Configuration
MERCADOPAGO_ACCESS_TOKEN = os.environ.get('MERCADOPAGO_ACCESS_TOKEN', '')
APP_URL = os.environ.get('APP_URL', 'https://yourusername.pythonanywhere.com')

# Session Configuration for HTTPS
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True

# Database (use MySQL provided by PythonAnywhere)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'yourusername$nicecommerce',
        'USER': 'yourusername',
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': 'yourusername.mysql.pythonanywhere-services.com',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

# Static Files
STATIC_ROOT = '/home/yourusername/django_nicecommerce/staticfiles'
MEDIA_ROOT = '/home/yourusername/django_nicecommerce/media'
```

---

## Webhook Configuration

### Step 1: Configure Webhook URL in MercadoPago

1. Go to MercadoPago Developer Panel
2. Select your application
3. Go to **Webhooks** section
4. Add webhook URL:
   ```
   https://yourusername.pythonanywhere.com/payments/webhooks/mercadopago/
   ```
5. Select events to listen:
   - ✅ Payment updates
   - ✅ Merchant order updates

### Step 2: Get Webhook Secret (Optional but Recommended)

1. In MercadoPago Webhooks section
2. Find or generate webhook secret
3. Add to environment variables:
   ```
   MERCADOPAGO_WEBHOOK_SECRET=your-secret-here
   ```

### Step 3: Test Webhook

You can test webhooks using MercadoPago's test webhook feature or use tools like ngrok for local testing during development.

---

## Session Configuration

### Secure Session Settings for Production

In your production settings, ensure:

```python
# Session Security
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True  # HTTPS only
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7  # 7 days

# CSRF Security
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_TRUSTED_ORIGINS = ['https://yourusername.pythonanywhere.com']
```

**Note:** PythonAnywhere free accounts may not support HTTPS. Upgrade to a paid account for secure sessions.

---

## Testing & Verification

### Step 1: Verify Configuration

Run the payment configuration check command:

```bash
cd ~/django_nicecommerce
source venv/bin/activate
python manage.py check_payment_config
```

**Expected Output:**
```
✓ Payment service is configured
✓ MERCADOPAGO_ACCESS_TOKEN: ✓
✓ APP_URL: ✓
⚠ MERCADOPAGO_WEBHOOK_SECRET: ⚠ (optional)
```

### Step 2: Test Payment Flow

1. Create a test order
2. Navigate to order detail page
3. Click "Pay Now"
4. You should be redirected to MercadoPago checkout
5. Use test card: `5031 7557 3453 0604` (CVV: 123)
6. Complete test payment
7. Verify order status updates

### Step 3: Run Tests

```bash
# Run all payment tests
python manage.py test tests.payments

# Run specific test suite
python manage.py test tests.payments.test_services
python manage.py test tests.payments.test_validators
python manage.py test tests.payments.test_integration
python manage.py test tests.payments.test_e2e
```

---

## Web Server Configuration

### Step 1: WSGI Configuration

1. Go to **Web** tab in PythonAnywhere
2. Click on **WSGI configuration file** link
3. Update the file:

```python
# This file contains the WSGI configuration required to serve up your
# web application at http://<your-username>.pythonanywhere.com/
# It works by setting the variable 'application' to a WSGI application of your Django app.

import os
import sys

# Add your project directory to sys.path
path = '/home/yourusername/django_nicecommerce'
if path not in sys.path:
    sys.path.insert(0, path)

# Set environment variables
os.environ['DJANGO_SETTINGS_MODULE'] = 'nicecommerce.settings.production'

# Activate virtual environment (if needed)
activate_this = '/home/yourusername/django_nicecommerce/venv/bin/activate_this.py'
if os.path.exists(activate_this):
    exec(open(activate_this).read(), {'__file__': activate_this})

# Import Django WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

### Step 2: Static Files Configuration

In **Web** tab, under **Static files**:

```
URL: /static/
Directory: /home/yourusername/django_nicecommerce/staticfiles

URL: /media/
Directory: /home/yourusername/django_nicecommerce/media
```

### Step 3: Collect Static Files

```bash
cd ~/django_nicecommerce
source venv/bin/activate
python manage.py collectstatic --noinput
```

### Step 4: Reload Web App

1. Go to **Web** tab
2. Click **Reload** button
3. Wait for green checkmark

---

## Troubleshooting

### Issue: "Payment service is not configured"

**Symptoms:**
- Error message appears when trying to pay
- `check_payment_config` shows errors

**Solutions:**

1. **Check Environment Variables:**
   ```bash
   # In PythonAnywhere console
   python
   >>> import os
   >>> print(os.environ.get('MERCADOPAGO_ACCESS_TOKEN'))
   ```
   Should show your token, not `None` or empty.

2. **Verify Web Tab Configuration:**
   - Go to Web tab
   - Check Environment variables section
   - Ensure variables are set correctly
   - **Important:** Reload web app after changing environment variables

3. **Check Settings File:**
   ```python
   # Verify settings are loading environment variables
   print(settings.MERCADOPAGO_ACCESS_TOKEN)
   ```

### Issue: Webhook Not Working

**Symptoms:**
- Payments complete but order status doesn't update
- Webhook logs show errors

**Solutions:**

1. **Verify Webhook URL:**
   - Should be: `https://yourusername.pythonanywhere.com/payments/webhooks/mercadopago/`
   - Must use HTTPS (not HTTP)
   - Must end with `/`

2. **Check Webhook Logs:**
   ```bash
   # In Django shell
   python manage.py shell
   >>> from payments.models import WebhookLog
   >>> WebhookLog.objects.all().order_by('-created_at')[:5]
   ```

3. **Test Webhook Endpoint:**
   ```bash
   # Using curl (from PythonAnywhere console)
   curl -X POST https://yourusername.pythonanywhere.com/payments/webhooks/mercadopago/ \
     -H "Content-Type: application/json" \
     -d '{"type": "payment", "data": {"id": "123"}}'
   ```

### Issue: Static Files Not Loading

**Symptoms:**
- CSS/JS files return 404
- Styles not applied

**Solutions:**

1. **Check Static Files Configuration:**
   - Web tab → Static files section
   - Verify paths are correct

2. **Re-collect Static Files:**
   ```bash
   python manage.py collectstatic --noinput
   ```

3. **Check File Permissions:**
   ```bash
   chmod -R 755 staticfiles/
   ```

### Issue: Session Not Working

**Symptoms:**
- Users logged out unexpectedly
- Session data lost

**Solutions:**

1. **Check Session Configuration:**
   - Ensure `SESSION_COOKIE_SECURE = False` if using HTTP (free account)
   - Or use HTTPS (paid account)

2. **Check Database:**
   ```bash
   # Verify session table exists
   python manage.py shell
   >>> from django.contrib.sessions.models import Session
   >>> Session.objects.count()
   ```

3. **Clear Old Sessions:**
   ```bash
   python manage.py clearsessions
   ```

### Issue: Database Connection Errors

**Symptoms:**
- "Can't connect to MySQL server"
- Database timeout errors

**Solutions:**

1. **Check MySQL Host:**
   - Should be: `yourusername.mysql.pythonanywhere-services.com`
   - Not: `localhost` or `127.0.0.1`

2. **Check Database Name:**
   - Format: `yourusername$database_name`
   - Example: `johndoe$nicecommerce`

3. **Verify MySQL is Running:**
   - Go to Databases tab
   - Click "Initialize MySQL" if needed

---

## Security Checklist

Before going live, verify:

- [ ] `DEBUG = False` in production settings
- [ ] `SECRET_KEY` is set and strong
- [ ] `ALLOWED_HOSTS` includes your domain
- [ ] `MERCADOPAGO_ACCESS_TOKEN` is set (production token)
- [ ] `SESSION_COOKIE_SECURE = True` (if using HTTPS)
- [ ] `CSRF_COOKIE_SECURE = True` (if using HTTPS)
- [ ] Environment variables are not in version control
- [ ] Database passwords are secure
- [ ] Webhook secret is configured (optional but recommended)
- [ ] Static files are served correctly
- [ ] Error pages don't expose sensitive information

---

## Maintenance

### Regular Tasks

**Daily:**
- Monitor error logs
- Check webhook processing

**Weekly:**
- Clear old sessions: `python manage.py clearsessions`
- Review payment logs
- Check for failed payments

**Monthly:**
- Update dependencies: `pip install --upgrade -r requirements.txt`
- Review security updates
- Backup database

### Monitoring

Use PythonAnywhere's logs tab to monitor:
- Error logs
- Access logs
- Application logs

Access logs:
```
/home/yourusername/django_nicecommerce/logs/django.log
```

---

## Support

If you encounter issues:

1. **Check Logs:**
   ```bash
   tail -f /home/yourusername/django_nicecommerce/logs/django.log
   ```

2. **Run Diagnostics:**
   ```bash
   python manage.py check_payment_config
   python manage.py check
   ```

3. **PythonAnywhere Help:**
   - Documentation: https://help.pythonanywhere.com/
   - Support: https://www.pythonanywhere.com/support/

4. **MercadoPago Support:**
   - Developer Docs: https://www.mercadopago.com.ar/developers
   - Support: https://www.mercadopago.com.ar/developers/support

---

## Quick Reference

### Environment Variables
```bash
MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxx
APP_URL=https://yourusername.pythonanywhere.com
MERCADOPAGO_WEBHOOK_SECRET=xxx (optional)
DEBUG=False
SECRET_KEY=xxx
DATABASE_URL=mysql://user:pass@host/db
```

### Important Commands
```bash
# Check payment config
python manage.py check_payment_config

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Clear old sessions
python manage.py clearsessions

# Run tests
python manage.py test tests.payments
```

### Important URLs
- Webhook: `https://yourusername.pythonanywhere.com/payments/webhooks/mercadopago/`
- Payment Success: `https://yourusername.pythonanywhere.com/payments/success/<order_id>/`
- Payment Failure: `https://yourusername.pythonanywhere.com/payments/failure/<order_id>/`

---

## Conclusion

This guide provides step-by-step instructions for deploying the Django NiceCommerce application with payment integration on PythonAnywhere. Follow each section carefully and verify each step before proceeding to the next.

For additional help, refer to:
- `docs/PAYMENT_CONFIGURATION_COMPLETE_SOLUTION.md` - Complete solution documentation
- `docs/BEST_PRACTICES_SESSION_MANAGEMENT.md` - Session management best practices
- Django Documentation: https://docs.djangoproject.com/
- PythonAnywhere Help: https://help.pythonanywhere.com/

