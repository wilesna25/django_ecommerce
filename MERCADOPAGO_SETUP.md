# MercadoPago Integration Guide - Official Documentation

This document provides step-by-step instructions for integrating MercadoPago into NiceCommerce Django application, based on official MercadoPago documentation.

## Table of Contents

1. [Getting Started](#getting-started)
2. [SDK Installation](#sdk-installation)
3. [Configuration](#configuration)
4. [Creating Payment Preferences](#creating-payment-preferences)
5. [Webhook Setup](#webhook-setup)
6. [Frontend Integration](#frontend-integration)
7. [Testing](#testing)
8. [Production Deployment](#production-deployment)

## Getting Started

### 1. Create MercadoPago Account

- Sign up at [MercadoPago](https://www.mercadopago.com.ar/)
- Complete business information for production use
- Access [Developer Panel](https://www.mercadopago.com.ar/developers/panel)

### 2. Get Your Credentials

**Test Credentials** (Development):
1. Go to Developer Panel → Your Application
2. Navigate to **Credentials** → **Test credentials**
3. Copy your **Test Access Token**

**Production Credentials** (Live):
1. Complete business verification
2. Go to **Credentials** → **Production credentials**
3. Copy your **Production Access Token**

## SDK Installation

The MercadoPago Python SDK is already included in `requirements.txt`:

```bash
mercadopago>=2.2.0
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Or install directly:

```bash
pip install mercadopago
```

Official SDK Repository: https://github.com/mercadopago/sdk-python

## Configuration

### Environment Variables

Add to your `.env` file:

```bash
MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxxxxxxxxxxxx-xxxxxxxxxxxxx
MERCADOPAGO_WEBHOOK_SECRET=your_webhook_secret  # Optional
```

### Django Settings

Already configured in `nicecommerce/settings/base.py`:

```python
MERCADOPAGO_ACCESS_TOKEN = env('MERCADOPAGO_ACCESS_TOKEN', default='')
MERCADOPAGO_WEBHOOK_SECRET = env('MERCADOPAGO_WEBHOOK_SECRET', default='')
```

## Creating Payment Preferences

### Service Implementation

See `payments/services.py` for complete implementation. Basic usage:

```python
from mercadopago import SDK
from django.conf import settings

sdk = SDK(settings.MERCADOPAGO_ACCESS_TOKEN)

preference_data = {
    "items": [
        {
            "id": "item-ID-1234",
            "title": "Product Name - Size",
            "quantity": 1,
            "unit_price": 100.00,
            "currency_id": "ARS",
        }
    ],
    "external_reference": "ORDER-12345",
    "payer": {
        "email": "customer@example.com",
    },
    "back_urls": {
        "success": "https://yoursite.com/orders/12345/success/",
        "failure": "https://yoursite.com/orders/12345/failure/",
        "pending": "https://yoursite.com/orders/12345/pending/",
    },
    "auto_return": "approved",
    "notification_url": "https://yoursite.com/payments/webhooks/mercadopago/",
}

preference_response = sdk.preference().create(preference_data)
preference = preference_response["response"]
```

### Important Parameters

- **external_reference**: Your order number (used to identify the order)
- **notification_url**: URL where MercadoPago will send payment notifications
- **auto_return**: "approved" to redirect automatically after successful payment
- **currency_id**: "ARS" for Argentine Pesos, "USD" for US Dollars, etc.

Official Documentation: https://www.mercadopago.com.ar/developers/es/docs/checkout-pro/checkout-customization/preferences

## Webhook Setup

### 1. Configure Webhook URL

In MercadoPago Developer Panel:

1. Go to your Application
2. Navigate to **Webhooks**
3. Add webhook URL: `https://yoursite.com/payments/webhooks/mercadopago/`
4. Select events:
   - `payment`
   - `merchant_order`

### 2. Implement Webhook Handler

Example webhook handler (see `payments/views.py` for complete implementation):

```python
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
import json

@csrf_exempt
def mercadopago_webhook(request):
    """Handle MercadoPago webhook notifications."""
    if request.method != 'POST':
        return HttpResponse(status=405)
    
    data = json.loads(request.body)
    event_type = data.get('type')
    data_id = data.get('data', {}).get('id')
    
    # Process payment notification
    if event_type == 'payment':
        # Get payment information
        payment_service = MercadoPagoService()
        payment = payment_service.get_payment(data_id)
        
        if payment:
            # Update order status based on payment status
            order_number = payment.get('external_reference')
            status = payment.get('status')
            
            # Update your order here
            # order = Order.objects.get(order_number=order_number)
            # order.status = map_payment_status(status)
            # order.save()
    
    return HttpResponse(status=200)
```

### 3. Webhook Security

Verify webhook signature (recommended):

```python
import hmac
import hashlib

def verify_webhook_signature(x_signature, request_id, data_id, secret):
    """Verify MercadoPago webhook signature."""
    if not secret:
        return True  # Skip verification if secret not set
    
    m = hmac.new(
        secret.encode(),
        f"{request_id}{data_id}".encode(),
        hashlib.sha256
    )
    expected_signature = m.hexdigest()
    
    return hmac.compare_digest(expected_signature, x_signature)
```

Official Documentation: https://www.mercadopago.com.ar/developers/es/docs/your-integrations/notifications/webhooks

## Frontend Integration

### Option 1: Checkout Pro (Redirect)

Redirect user to MercadoPago checkout:

```html
<a href="{{ preference.init_point }}" class="btn btn-primary">
    Pagar con MercadoPago
</a>
```

### Option 2: Custom Checkout (Embedded)

Include MercadoPago SDK and render checkout:

```html
<script src="https://sdk.mercadopago.com/js/v2"></script>

<div id="wallet_container"></div>

<script>
    const mp = new MercadoPago('{{ PUBLIC_KEY }}', {
        locale: 'es-AR'
    });

    mp.checkout({
        preference: {
            id: '{{ preference.id }}'
        },
        render: {
            container: '#wallet_container',
            label: 'Pagar',
        }
    });
</script>
```

**Note**: For Custom Checkout, you need a Public Key (different from Access Token).

Get Public Key from Developer Panel → Credentials → Public Key

Official Documentation: https://www.mercadopago.com.ar/developers/es/docs/checkout-pro/integration-configuration

## Testing

### Test Cards

Use these test cards for testing:

**Approved Payment:**
- Card: `5031 7557 3453 0604`
- CVV: `123`
- Expiry: Any future date (e.g., 11/25)
- Cardholder: `APRO`
- DNI: `12345678`

**Rejected Payment:**
- Card: `5031 4332 1540 6351`
- CVV: `123`
- Expiry: Any future date
- Cardholder: `OTHE`

**Pending Payment:**
- Card: `5031 7557 3453 0604`
- CVV: `123`
- Expiry: Any future date
- Cardholder: `CONT`

### Test Flow

1. Use Test Access Token
2. Create test order
3. Use test cards above
4. Verify webhook receives notification
5. Check order status updates

Official Test Cards: https://www.mercadopago.com.ar/developers/es/docs/checkout-api/testing

## Payment Status Mapping

Map MercadoPago statuses to your order statuses:

```python
PAYMENT_STATUS_MAPPING = {
    'pending': 'pending',
    'approved': 'paid',
    'authorized': 'paid',
    'in_process': 'processing',
    'in_mediation': 'processing',
    'rejected': 'cancelled',
    'cancelled': 'cancelled',
    'refunded': 'refunded',
    'charged_back': 'refunded',
}
```

## Production Deployment

### Checklist

- [ ] Replace test credentials with production credentials
- [ ] Update webhook URL to production domain
- [ ] Enable HTTPS (required for webhooks)
- [ ] Test webhook with production credentials
- [ ] Monitor payment transactions
- [ ] Set up error logging
- [ ] Configure automatic retries for failed webhooks

### Important Notes

1. **HTTPS Required**: Webhooks only work with HTTPS URLs
2. **Production Credentials**: Only use production credentials in production environment
3. **Webhook Retries**: MercadoPago retries webhooks up to 10 times if not acknowledged
4. **Response Time**: Webhook handler should respond within 5 seconds
5. **Idempotency**: Handle duplicate webhook notifications gracefully

## Official Resources

- **Python SDK**: https://github.com/mercadopago/sdk-python
- **API Reference**: https://www.mercadopago.com.ar/developers/es/reference
- **Checkout Pro Guide**: https://www.mercadopago.com.ar/developers/es/docs/checkout-pro
- **Custom Checkout**: https://www.mercadopago.com.ar/developers/es/docs/checkout-api/integration-configuration
- **Webhooks Guide**: https://www.mercadopago.com.ar/developers/es/docs/your-integrations/notifications/webhooks
- **Test Cards**: https://www.mercadopago.com.ar/developers/es/docs/checkout-api/testing
- **Status Reference**: https://www.mercadopago.com.ar/developers/es/reference/payments/_payments_id/get

## Support

- MercadoPago Support: https://www.mercadopago.com.ar/developers/support
- Developer Forum: https://www.mercadopago.com.ar/developers/en/support
- Documentation: https://www.mercadopago.com.ar/developers/es/docs

