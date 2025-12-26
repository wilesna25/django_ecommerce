# MercadoPago Integration Guide - Step by Step

This comprehensive guide will walk you through integrating MercadoPago payment gateway into your Django e-commerce application.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Step 1: Create MercadoPago Account](#step-1-create-mercadopago-account)
3. [Step 2: Install Dependencies](#step-2-install-dependencies)
4. [Step 3: Configure Django Settings](#step-3-configure-django-settings)
5. [Step 4: Set Up Environment Variables](#step-4-set-up-environment-variables)
6. [Step 5: Verify Payment Service Configuration](#step-5-verify-payment-service-configuration)
7. [Step 6: Configure Webhooks](#step-6-configure-webhooks)
8. [Step 7: Test the Integration](#step-7-test-the-integration)
9. [Step 8: Production Deployment](#step-8-production-deployment)
10. [Troubleshooting](#troubleshooting)
11. [Best Practices](#best-practices)

---

## Prerequisites

Before starting, ensure you have:

- ✅ Django project set up and running
- ✅ User authentication system in place
- ✅ Order management system implemented
- ✅ Python 3.8+ installed
- ✅ Access to your server/hosting environment

---

## Step 1: Create MercadoPago Account

### 1.1 Register for MercadoPago

1. Go to [MercadoPago Argentina](https://www.mercadopago.com.ar/) or your country's MercadoPago site
2. Click **"Crear cuenta"** (Create account) or **"Registrarse"** (Sign up)
3. Complete the registration form with your business information
4. Verify your email address

### 1.2 Access Developer Panel

1. Once logged in, navigate to [MercadoPago Developers Panel](https://www.mercadopago.com.ar/developers/panel)
2. You'll need to complete your business profile if prompted

### 1.3 Create an Application

1. In the Developers Panel, click **"Crear aplicación"** (Create application)
2. Fill in the application details:
   - **Name**: Your application name (e.g., "NiceCommerce")
   - **Description**: Brief description of your application
   - **Platform**: Web
   - **Redirect URI**: `http://localhost:8000/payments/success/` (for testing)
3. Click **"Crear"** (Create)

### 1.4 Get Your Credentials

1. After creating the application, you'll see your credentials:
   - **Public Key** (starts with `TEST-` for test mode)
   - **Access Token** (starts with `TEST-` for test mode or `APP_USR-` for production)
2. **Important**: Copy your **Access Token** - you'll need it in Step 4
3. For production, you'll need to:
   - Complete business verification
   - Switch to production credentials
   - Get production Access Token (starts with `APP_USR-`)

---

## Step 2: Install Dependencies

### 2.1 Install MercadoPago SDK

The MercadoPago Python SDK is already included in `requirements.txt`. If you need to install it manually:

```bash
pip install mercadopago>=2.2.0
```

Or install all dependencies:

```bash
pip install -r requirements.txt
```

### 2.2 Verify Installation

```bash
python -c "import mercadopago; print(mercadopago.__version__)"
```

You should see the version number (e.g., `2.2.0`).

---

## Step 3: Configure Django Settings

### 3.1 Check Settings File

The MercadoPago settings are already configured in `nicecommerce/settings/base.py`:

```python
# Payment Configuration
MERCADOPAGO_ACCESS_TOKEN = env('MERCADOPAGO_ACCESS_TOKEN', default='')
MERCADOPAGO_WEBHOOK_SECRET = env('MERCADOPAGO_WEBHOOK_SECRET', default='')
APP_URL = env('APP_URL', default='')
```

### 3.2 Verify Payment App is Installed

Check that `payments` is in your `INSTALLED_APPS` in `nicecommerce/settings/base.py`:

```python
INSTALLED_APPS = [
    # ... other apps
    'payments',
    # ... other apps
]
```

### 3.3 Verify URL Configuration

Ensure payment URLs are included in your main `urls.py`:

```python
# nicecommerce/urls.py
urlpatterns = [
    # ... other patterns
    path('payments/', include('payments.urls')),
    # ... other patterns
]
```

---

## Step 4: Set Up Environment Variables

### 4.1 For Local Development

Create or edit `.env` file in your project root:

```bash
# .env file
MERCADOPAGO_ACCESS_TOKEN=TEST-your-test-access-token-here
APP_URL=http://localhost:8000
MERCADOPAGO_WEBHOOK_SECRET=your-webhook-secret-optional
```

**Important Notes:**
- Replace `TEST-your-test-access-token-here` with your actual test Access Token from Step 1.4
- For local development, `APP_URL` should be `http://localhost:8000` (no trailing slash)
- `MERCADOPAGO_WEBHOOK_SECRET` is optional but recommended for production
- Make sure `.env` is in your `.gitignore` file to prevent committing secrets

### 4.2 For PythonAnywhere Deployment

1. Go to your PythonAnywhere dashboard
2. Navigate to **Web** tab
3. Scroll down to **Environment variables** section
4. Add the following variables:

```
MERCADOPAGO_ACCESS_TOKEN=APP_USR-your-production-access-token-here
APP_URL=https://yourusername.pythonanywhere.com
MERCADOPAGO_WEBHOOK_SECRET=your-webhook-secret-optional
```

5. Click **Reload** button to apply changes

### 4.3 For Other Hosting Platforms

Set environment variables according to your hosting platform's documentation:

- **Heroku**: Use `heroku config:set MERCADOPAGO_ACCESS_TOKEN=...`
- **AWS/Docker**: Set in your environment configuration
- **VPS/Server**: Set in your system environment or `.env` file

---

## Step 5: Verify Payment Service Configuration

### 5.1 Use the Configuration Checker

The project includes a management command to verify your configuration:

```bash
python manage.py check_payment_config
```

Expected output:
```
✓ Configuration is valid
✓ Payment service is properly configured and ready to use.
```

### 5.2 Verbose Check (with details)

```bash
python manage.py check_payment_config --verbose
```

This will show detailed information about your configuration.

### 5.3 Health Check

Test the connection to MercadoPago API:

```bash
python manage.py check_payment_config --health-check
```

This will verify:
- Configuration is valid
- Access token is correct
- API connection is working

### 5.4 Manual Verification (Python Shell)

```bash
python manage.py shell
```

```python
from django.conf import settings
from payments.validators import PaymentConfigurationValidator

# Check configuration
validator = PaymentConfigurationValidator()
is_configured = validator.is_configured()
print(f"Configured: {is_configured}")

# Get detailed status
status = validator.get_configuration_status()
print(status)
```

---

## Step 6: Configure Webhooks

Webhooks allow MercadoPago to notify your application about payment status changes in real-time.

### 6.1 Get Your Webhook URL

Your webhook URL should be:
- **Local testing**: `http://localhost:8000/payments/webhooks/mercadopago/`
- **Production**: `https://yourdomain.com/payments/webhooks/mercadopago/`

**Note**: For local testing, you'll need to use a tool like [ngrok](https://ngrok.com/) to expose your local server to the internet.

### 6.2 Configure Webhook in MercadoPago Panel

1. Go to [MercadoPago Developers Panel](https://www.mercadopago.com.ar/developers/panel)
2. Select your application
3. Navigate to **Webhooks** section
4. Click **"Agregar URL"** (Add URL)
5. Enter your webhook URL:
   ```
   https://yourdomain.com/payments/webhooks/mercadopago/
   ```
6. Select events to listen to:
   - ✅ `payment` - Payment status changes
   - ✅ `merchant_order` - Order updates
7. Click **"Guardar"** (Save)

### 6.3 Set Webhook Secret (Optional but Recommended)

1. In the webhook configuration, you can set a secret
2. Copy the secret and add it to your environment variables:
   ```bash
   MERCADOPAGO_WEBHOOK_SECRET=your-webhook-secret-here
   ```
3. This adds an extra layer of security to verify webhook authenticity

### 6.4 Test Webhook Locally with ngrok

If you need to test webhooks locally:

1. Install ngrok:
   ```bash
   # Download from https://ngrok.com/download
   # Or use package manager
   ```

2. Start your Django server:
   ```bash
   python manage.py runserver
   ```

3. In another terminal, start ngrok:
   ```bash
   ngrok http 8000
   ```

4. Copy the HTTPS URL (e.g., `https://abc123.ngrok.io`)
5. Use this URL in MercadoPago webhook configuration:
   ```
   https://abc123.ngrok.io/payments/webhooks/mercadopago/
   ```

---

## Step 7: Test the Integration

### 7.1 Test Cards

MercadoPago provides test cards for testing different scenarios:

#### Approved Payment
- **Card Number**: `5031 7557 3453 0604`
- **CVV**: `123`
- **Expiry**: Any future date (e.g., `12/25`)
- **Cardholder Name**: `APRO`
- **Expected Result**: Payment approved, order status changes to "paid"

#### Rejected Payment
- **Card Number**: `5031 4332 1540 6351`
- **CVV**: `123`
- **Expiry**: Any future date
- **Cardholder Name**: `OTHE`
- **Expected Result**: Payment rejected, order status remains "pending"

#### Pending Payment
- **Card Number**: `5031 7557 3453 0604`
- **CVV**: `123`
- **Expiry**: Any future date
- **Cardholder Name**: `CONT`
- **Expected Result**: Payment pending, order status changes to "pending"

### 7.2 Testing Flow

1. **Create a Test Order**:
   - Add products to cart
   - Proceed to checkout
   - Complete order creation

2. **Initiate Payment**:
   - On the order detail page, click **"Pay Now"** or **"Pagar"**
   - You should be redirected to MercadoPago checkout page

3. **Complete Test Payment**:
   - Use one of the test cards above
   - Fill in the payment form
   - Submit payment

4. **Verify Results**:
   - You should be redirected back to your site
   - Check order status in admin panel
   - Verify payment record was created
   - Check webhook logs (if configured)

### 7.3 Check Payment Records

```bash
python manage.py shell
```

```python
from payments.models import Payment, WebhookLog
from orders.models import Order

# Check recent payments
payments = Payment.objects.all()[:5]
for payment in payments:
    print(f"Payment ID: {payment.payment_id}")
    print(f"Status: {payment.status}")
    print(f"Amount: {payment.amount}")
    print(f"Order: {payment.order.order_number}")
    print("---")

# Check webhook logs
webhooks = WebhookLog.objects.all()[:5]
for webhook in webhooks:
    print(f"Event: {webhook.event_type}")
    print(f"Processed: {webhook.processed}")
    print(f"Error: {webhook.error_message}")
    print("---")
```

---

## Step 8: Production Deployment

### 8.1 Switch to Production Credentials

1. Complete business verification in MercadoPago
2. Go to Developers Panel → Your Application
3. Switch from **Test** to **Production** mode
4. Copy your **Production Access Token** (starts with `APP_USR-`)
5. Update your environment variables with production credentials

### 8.2 Update Environment Variables

**Production `.env` or environment variables:**

```bash
MERCADOPAGO_ACCESS_TOKEN=APP_USR-your-production-access-token-here
APP_URL=https://yourdomain.com
MERCADOPAGO_WEBHOOK_SECRET=your-production-webhook-secret
DEBUG=False
```

### 8.3 Update Django Settings for Production

Ensure production settings include:

```python
# nicecommerce/settings/production.py
from .base import *

DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']

# Security settings for HTTPS
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = True

# Payment Configuration
MERCADOPAGO_ACCESS_TOKEN = os.environ.get('MERCADOPAGO_ACCESS_TOKEN', '')
APP_URL = os.environ.get('APP_URL', 'https://yourdomain.com')
```

### 8.4 Update Webhook URL

1. Go to MercadoPago Developers Panel
2. Update webhook URL to your production domain:
   ```
   https://yourdomain.com/payments/webhooks/mercadopago/
   ```
3. Verify webhook is active

### 8.5 Final Verification

Before going live:

1. ✅ Test with production credentials (use small test amount)
2. ✅ Verify webhook is receiving notifications
3. ✅ Check payment records are being created
4. ✅ Verify order status updates correctly
5. ✅ Test all payment scenarios (success, failure, pending)
6. ✅ Monitor logs for any errors

---

## Troubleshooting

### Problem: "Payment service is not configured"

**Solution:**
1. Check that `MERCADOPAGO_ACCESS_TOKEN` is set in environment variables
2. Verify token format (should start with `TEST-` or `APP_USR-`)
3. Restart your server/application
4. Run configuration checker: `python manage.py check_payment_config`

### Problem: "Error creating payment preference"

**Possible Causes:**
- Invalid Access Token
- Network connectivity issues
- Invalid order data (missing items, zero amount, etc.)

**Solution:**
1. Verify Access Token is correct
2. Check order has items and valid total
3. Check server logs for detailed error messages
4. Test API connection: `python manage.py check_payment_config --health-check`

### Problem: Webhooks not being received

**Possible Causes:**
- Webhook URL not configured in MercadoPago
- URL is not publicly accessible
- Firewall blocking requests
- SSL certificate issues

**Solution:**
1. Verify webhook URL in MercadoPago panel
2. Test webhook URL is accessible (use curl or browser)
3. Check `WebhookLog` model for incoming requests
4. Verify SSL certificate is valid (for production)
5. Check server logs for webhook errors

### Problem: Payment approved but order status not updating

**Possible Causes:**
- Webhook not configured or not working
- Order not found by external_reference
- Error in webhook processing

**Solution:**
1. Check `WebhookLog` entries for errors
2. Verify `external_reference` matches order number
3. Check server logs for webhook processing errors
4. Manually trigger payment status check if needed

### Problem: Redirect URLs not working

**Solution:**
1. Verify `APP_URL` is set correctly (no trailing slash)
2. Check URL patterns in `payments/urls.py`
3. Ensure URLs are accessible (not blocked by firewall)
4. For production, ensure HTTPS is configured

### Problem: Test cards not working

**Solution:**
1. Ensure you're using test credentials (token starts with `TEST-`)
2. Verify card details are entered correctly
3. Check card expiry date is in the future
4. Try different test cards for different scenarios

---

## Best Practices

### Security

1. **Never commit credentials to version control**
   - Use `.env` file (in `.gitignore`)
   - Use environment variables in production

2. **Use webhook signature verification**
   - Set `MERCADOPAGO_WEBHOOK_SECRET`
   - Verify all incoming webhooks

3. **Use HTTPS in production**
   - Required for secure payment processing
   - Set `SESSION_COOKIE_SECURE = True`
   - Set `CSRF_COOKIE_SECURE = True`

4. **Validate all payment data**
   - Always verify payment amounts match order totals
   - Check payment status before updating order
   - Use database transactions for consistency

### Error Handling

1. **Log all payment operations**
   - Use Django logging framework
   - Log webhook events in `WebhookLog` model
   - Monitor logs regularly

2. **Handle edge cases**
   - Duplicate webhook notifications
   - Network timeouts
   - Invalid payment data
   - Order not found scenarios

3. **Provide user feedback**
   - Clear error messages
   - Success confirmations
   - Pending payment notifications

### Testing

1. **Test all payment scenarios**
   - Successful payments
   - Failed payments
   - Pending payments
   - Refunds (if applicable)

2. **Test webhook processing**
   - Verify webhooks are received
   - Check order status updates
   - Test duplicate webhook handling

3. **Monitor in production**
   - Set up error alerts
   - Monitor payment success rates
   - Track webhook processing times

### Performance

1. **Optimize webhook processing**
   - Process webhooks asynchronously if possible
   - Use database transactions efficiently
   - Avoid blocking operations

2. **Cache configuration checks**
   - Don't validate configuration on every request
   - Cache health check results

3. **Monitor API usage**
   - MercadoPago has rate limits
   - Implement retry logic with exponential backoff
   - Handle rate limit errors gracefully

---

## Additional Resources

### Official Documentation

- [MercadoPago Developers Documentation](https://www.mercadopago.com.ar/developers/es/docs)
- [Checkout Pro Documentation](https://www.mercadopago.com.ar/developers/es/docs/checkout-pro/checkout-customization/preferences)
- [Webhooks Documentation](https://www.mercadopago.com.ar/developers/es/docs/your-integrations/notifications/webhooks)

### Project Files Reference

- **Payment Service**: `payments/services.py`
- **Payment Views**: `payments/views.py`
- **Payment Models**: `payments/models.py`
- **Payment URLs**: `payments/urls.py`
- **Configuration Validator**: `payments/validators.py`

### Management Commands

- `python manage.py check_payment_config` - Verify configuration
- `python manage.py check_payment_config --verbose` - Detailed check
- `python manage.py check_payment_config --health-check` - Test API connection

---

## Quick Reference Checklist

### Initial Setup
- [ ] Created MercadoPago account
- [ ] Created application in Developers Panel
- [ ] Copied Access Token
- [ ] Installed MercadoPago SDK
- [ ] Configured environment variables
- [ ] Verified configuration with checker

### Webhook Setup
- [ ] Configured webhook URL in MercadoPago panel
- [ ] Set webhook secret (optional)
- [ ] Tested webhook reception
- [ ] Verified webhook processing

### Testing
- [ ] Tested with approved payment card
- [ ] Tested with rejected payment card
- [ ] Tested with pending payment card
- [ ] Verified order status updates
- [ ] Checked payment records creation
- [ ] Verified webhook logs

### Production
- [ ] Switched to production credentials
- [ ] Updated environment variables
- [ ] Updated webhook URL to production
- [ ] Enabled HTTPS
- [ ] Tested with small real payment
- [ ] Monitored logs and errors

---

## Support

If you encounter issues:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review server logs and webhook logs
3. Use the configuration checker: `python manage.py check_payment_config --verbose`
4. Check MercadoPago Developers Panel for API status
5. Review MercadoPago official documentation

---

**Last Updated**: 2024
**Version**: 1.0

