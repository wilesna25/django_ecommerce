# Payment Service Configuration - Quick Fix Guide

## Problem
Error: **"Payment service is not configured. Please contact support or try again later."**

## Quick Solution

### Step 1: Check Current Configuration
```bash
python manage.py check_payment_config
```

### Step 2: Get MercadoPago Access Token
1. Go to: https://www.mercadopago.com.ar/developers/panel
2. Create or select your application
3. Go to **Credentials** → **Test credentials** (for testing)
4. Copy your **Access Token** (starts with `APP_USR-` or `TEST-`)

### Step 3: Configure Environment Variable

#### For Local Development:
Create or edit `.env` file in project root:
```bash
MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxxxxxxxxxxxx-xxxxxxxxxxxxx
APP_URL=http://localhost:8000
```

#### For PythonAnywhere:
1. Go to **Web** tab
2. Find **Environment variables** section
3. Add:
   ```
   MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxxxxxxxxxxxx-xxxxxxxxxxxxx
   APP_URL=https://yourusername.pythonanywhere.com
   ```
4. Click **Reload** button

### Step 4: Verify Configuration
```bash
python manage.py check_payment_config --verbose
```

You should see:
```
✓ Configuration is valid
✓ Payment service is properly configured and ready to use.
```

### Step 5: Test Payment
1. Create a test order
2. Click "Pay Now"
3. Should redirect to MercadoPago checkout

## Troubleshooting

### Still Getting Error?

1. **Verify token is set:**
   ```bash
   # Local
   python manage.py shell
   >>> from django.conf import settings
   >>> print(settings.MERCADOPAGO_ACCESS_TOKEN)
   ```

2. **Check for typos:**
   - Token should start with `APP_USR-` or `TEST-`
   - No extra spaces or quotes
   - APP_URL should not have trailing slash

3. **Restart application:**
   - Local: Restart development server
   - PythonAnywhere: Click "Reload" in Web tab

4. **Check logs:**
   ```bash
   python manage.py check_payment_config --health-check
   ```

## Need More Help?

See `PAYMENT_CONFIGURATION_SOLUTION.md` for:
- Detailed architecture diagrams
- Complete implementation guide
- Testing strategies
- Best practices

