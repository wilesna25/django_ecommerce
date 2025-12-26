# Payment Service Configuration - Complete Solution Guide

## Table of Contents
1. [Problem Overview](#problem-overview)
2. [Solution Architecture](#solution-architecture)
3. [Implementation Details](#implementation-details)
4. [Configuration Flow Diagrams](#configuration-flow-diagrams)
5. [Payment Flow Diagrams](#payment-flow-diagrams)
6. [Best Practices](#best-practices)
7. [Testing Strategy](#testing-strategy)
8. [Troubleshooting Guide](#troubleshooting-guide)
9. [PythonAnywhere Deployment](#pythonanywhere-deployment)

---

## Problem Overview

### Error Message
```
"Payment service is not configured. Please contact support or try again later."
```

### Root Cause
The error occurs when `MERCADOPAGO_ACCESS_TOKEN` environment variable is not set or is empty. This prevents the payment service from initializing and processing payments.

### Impact
- Users cannot complete purchases
- Payment preferences cannot be created
- Order processing is blocked
- Poor user experience with generic error messages

---

## Solution Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    Django Application Layer                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐    │
│  │   Views      │───▶│   Services   │───▶│  Validators  │    │
│  │              │    │              │    │              │    │
│  │ - create_   │    │ - MercadoPago│    │ - Config     │    │
│  │   preference │    │   Service    │    │   Validator  │    │
│  │ - success    │    │ - Payment    │    │ - Health     │    │
│  │ - failure    │    │   Operations │    │   Checker    │    │
│  │ - webhook    │    │              │    │              │    │
│  └──────────────┘    └──────────────┘    └──────────────┘    │
│         │                    │                    │            │
│         └────────────────────┼────────────────────┘            │
│                             │                                  │
│                    ┌─────────▼─────────┐                       │
│                    │  Django Settings  │                       │
│                    │  - Environment    │                       │
│                    │    Variables      │                       │
│                    └─────────┬─────────┘                       │
│                               │                                  │
└───────────────────────────────┼────────────────────────────────┘
                                 │
                    ┌─────────────▼─────────────┐
                    │   Environment Variables  │
                    │   (.env / System Env)    │
                    │                           │
                    │ - MERCADOPAGO_ACCESS_TOKEN│
                    │ - APP_URL                 │
                    │ - MERCADOPAGO_WEBHOOK_    │
                    │   SECRET                   │
                    └───────────────────────────┘
                                 │
                    ┌─────────────▼─────────────┐
                    │   MercadoPago API        │
                    │   (External Service)     │
                    └───────────────────────────┘
```

### Component Interaction Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                    Payment Request Flow                         │
└──────────────────────────────────────────────────────────────────┘

User Request
    │
    ▼
┌─────────────────┐
│  Payment View   │
│  (views.py)     │
└────────┬────────┘
         │
         │ 1. Check Configuration
         ▼
┌─────────────────┐
│  Validator      │◀───────┐
│  (validators.py)│        │
└────────┬────────┘        │
         │                  │
         │ Valid?           │ Invalid
         │                  │
         ▼                  │
┌─────────────────┐         │
│  Service Init   │         │
│  (services.py)  │         │
└────────┬────────┘         │
         │                  │
         │ Success          │
         ▼                  │
┌─────────────────┐         │
│ Create          │         │
│ Preference      │         │
└────────┬────────┘         │
         │                  │
         │                  │
         ▼                  ▼
    ┌─────────┐      ┌──────────┐
    │ Success │      │  Error    │
    │ Redirect│      │  Message  │
    └─────────┘      └──────────┘
```

---

## Implementation Details

### 1. Configuration Validator (`payments/validators.py`)

The validator provides comprehensive configuration checking:

```python
PaymentConfigurationValidator
├── validate_all()           # Complete validation
├── is_configured()          # Quick check
├── get_configuration_status() # Detailed status
└── _validate_*()           # Individual validators
```

**Validation Flow:**

```
┌─────────────────────────────────────────┐
│  Configuration Validation Process       │
└─────────────────────────────────────────┘

Start
  │
  ├─▶ Validate Required Settings
  │   │
  │   ├─▶ MERCADOPAGO_ACCESS_TOKEN
  │   │   └─▶ Present? ✓
  │   │       Missing? ✗ → Error
  │   │
  │   └─▶ Format Check
  │       └─▶ Valid format? ✓
  │           Invalid? ⚠ → Warning
  │
  ├─▶ Validate Optional Settings
  │   │
  │   ├─▶ MERCADOPAGO_WEBHOOK_SECRET
  │   │   └─▶ Missing? ⚠ → Warning
  │   │
  │   └─▶ APP_URL
  │       ├─▶ Missing? ⚠ → Warning
  │       └─▶ Format Check
  │           └─▶ Valid? ✓
  │               Invalid? ✗ → Error
  │
  └─▶ Return Results
      │
      ├─▶ is_valid: bool
      ├─▶ errors: List[str]
      └─▶ warnings: List[str]
```

### 2. Enhanced Payment Service (`payments/services.py`)

**Service Initialization Flow:**

```
┌─────────────────────────────────────────┐
│  MercadoPagoService Initialization     │
└─────────────────────────────────────────┘

__init__(validate_config=True)
  │
  ├─▶ Validate Configuration?
  │   │
  │   ├─▶ Yes
  │   │   │
  │   │   ├─▶ Validator.check_configuration()
  │   │   │   │
  │   │   │   ├─▶ Valid? → Continue
  │   │   │   └─▶ Invalid? → Raise PaymentConfigurationError
  │   │   │
  │   │   └─▶ Get Access Token
  │   │       │
  │   │       ├─▶ Present? → Continue
  │   │       └─▶ Missing? → Raise PaymentConfigurationError
  │   │
  │   └─▶ No → Skip validation
  │
  ├─▶ Initialize SDK
  │   │
  │   ├─▶ Success? → Service Ready ✓
  │   └─▶ Failure? → Raise PaymentServiceUnavailableError
  │
  └─▶ Service Initialized
```

**Error Handling Hierarchy:**

```
PaymentServiceError (Base)
    │
    ├── PaymentConfigurationError
    │   └── Raised when: Missing/invalid configuration
    │
    └── PaymentServiceUnavailableError
        └── Raised when: SDK initialization fails
```

### 3. Management Command (`payments/management/commands/check_payment_config.py`)

**Command Usage Flow:**

```
┌─────────────────────────────────────────┐
│  Management Command Execution           │
└─────────────────────────────────────────┘

python manage.py check_payment_config
  │
  ├─▶ Initialize Validator
  │   │
  │   └─▶ Run Validation
  │
  ├─▶ Display Results
  │   │
  │   ├─▶ Configuration Status
  │   ├─▶ Required Settings
  │   ├─▶ Optional Settings
  │   ├─▶ Errors
  │   └─▶ Warnings
  │
  ├─▶ Health Check? (--health-check)
  │   │
  │   └─▶ Test Service Connectivity
  │
  └─▶ Output Format
      │
      ├─▶ Text (default)
      └─▶ JSON (--json)
```

---

## Configuration Flow Diagrams

### Configuration Setup Flow

```
┌─────────────────────────────────────────────────────────────┐
│           Payment Configuration Setup Process              │
└─────────────────────────────────────────────────────────────┘

Step 1: Get MercadoPago Credentials
    │
    ├─▶ Go to MercadoPago Developer Panel
    │   https://www.mercadopago.com.ar/developers/panel
    │
    ├─▶ Create/Select Application
    │
    └─▶ Get Access Token
        │
        ├─▶ Test Credentials (for development)
        └─▶ Production Credentials (for production)

Step 2: Configure Environment Variables
    │
    ├─▶ Local Development (.env file)
    │   │
    │   └─▶ MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxxxx
    │       APP_URL=http://localhost:8000
    │
    └─▶ Production (PythonAnywhere)
        │
        └─▶ Web Tab → Environment Variables
            │
            └─▶ MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxxxx
                APP_URL=https://yourusername.pythonanywhere.com

Step 3: Verify Configuration
    │
    └─▶ Run: python manage.py check_payment_config
        │
        ├─▶ Valid? → Ready to use ✓
        └─▶ Invalid? → Fix errors and retry

Step 4: Test Payment Flow
    │
    └─▶ Create test order → Initiate payment
        │
        └─▶ Verify redirect to MercadoPago
```

### Configuration Validation Flow

```
┌─────────────────────────────────────────────────────────────┐
│         Configuration Validation Decision Tree              │
└─────────────────────────────────────────────────────────────┘

Request Payment
    │
    ▼
┌──────────────────┐
│ Check Config     │
│ Validator        │
└────────┬─────────┘
         │
         ├─▶ is_configured()?
         │   │
         │   ├─▶ True
         │   │   │
         │   │   └─▶ Continue to Service Init
         │   │
         │   └─▶ False
         │       │
         │       ├─▶ Log Error
         │       ├─▶ Show User Message
         │       └─▶ Redirect to Order Detail
         │
         └─▶ validate_all()?
             │
             ├─▶ Valid?
             │   │
             │   ├─▶ Yes → Continue
             │   │
             │   └─▶ No
             │       │
             │       ├─▶ Check Errors
             │       │   │
             │       │   ├─▶ Missing Required? → Error
             │       │   └─▶ Invalid Format? → Error
             │       │
             │       └─▶ Check Warnings
             │           │
             │           └─▶ Missing Optional? → Warning
```

---

## Payment Flow Diagrams

### Complete Payment Flow

```
┌─────────────────────────────────────────────────────────────┐
│              Complete Payment Processing Flow               │
└─────────────────────────────────────────────────────────────┘

User Initiates Payment
    │
    ▼
┌─────────────────────┐
│ Order Detail Page   │
│ "Pay Now" Button    │
└──────────┬──────────┘
           │
           │ POST /payments/create/<order_id>/
           ▼
┌─────────────────────┐
│ create_payment_     │
│ preference()        │
└──────────┬──────────┘
           │
           │ 1. Validate Order
           │    ├─▶ Already paid? → Error
           │    └─▶ Has items? → Continue
           │
           │ 2. Check Configuration
           ▼
┌─────────────────────┐
│ Validator           │
│ is_configured()     │
└──────────┬──────────┘
           │
           ├─▶ Not Configured?
           │   │
           │   └─▶ Show Error → Redirect
           │
           └─▶ Configured?
               │
               │ 3. Initialize Service
               ▼
┌─────────────────────┐
│ MercadoPagoService  │
│ create_preference() │
└──────────┬──────────┘
           │
           │ 4. Create Preference
           │    ├─▶ Build preference data
           │    ├─▶ Call MercadoPago API
           │    └─▶ Get init_point
           │
           │ 5. Save Preference ID
           ▼
┌─────────────────────┐
│ Update Order        │
│ payment_id = pref_id│
└──────────┬──────────┘
           │
           │ 6. Redirect to MercadoPago
           ▼
┌─────────────────────┐
│ MercadoPago         │
│ Checkout Page       │
└──────────┬──────────┘
           │
           │ User Completes Payment
           │
           ├─▶ Success
           │   │
           │   └─▶ Redirect to /payments/success/<order_id>/
           │       │
           │       └─▶ Update Order Status → "paid"
           │
           ├─▶ Failure
           │   │
           │   └─▶ Redirect to /payments/failure/<order_id>/
           │
           └─▶ Pending
               │
               └─▶ Redirect to /payments/pending/<order_id>/
                   │
                   └─▶ Update Order Status → "pending"
```

### Webhook Processing Flow

```
┌─────────────────────────────────────────────────────────────┐
│              Webhook Payment Update Flow                   │
└─────────────────────────────────────────────────────────────┘

MercadoPago Sends Webhook
    │
    │ POST /payments/webhooks/mercadopago/
    ▼
┌─────────────────────┐
│ mercadopago_webhook()│
└──────────┬──────────┘
           │
           │ 1. Parse Webhook Data
           │    ├─▶ Extract event_type
           │    └─▶ Extract data.id
           │
           │ 2. Log Webhook
           ▼
┌─────────────────────┐
│ Create WebhookLog   │
│ Record              │
└──────────┬──────────┘
           │
           │ 3. Verify Signature (if configured)
           │    ├─▶ Valid? → Continue
           │    └─▶ Invalid? → Return 400
           │
           │ 4. Process by Event Type
           ▼
┌─────────────────────┐
│ Event Type?         │
└──────────┬──────────┘
           │
           ├─▶ "payment"
           │   │
           │   ├─▶ Get Payment Data
           │   │   └─▶ service.get_payment(id)
           │   │
           │   ├─▶ Find Order
           │   │   └─▶ Order.objects.get(
           │   │         order_number=external_reference)
           │   │
           │   ├─▶ Map Status
           │   │   └─▶ service.map_payment_status()
           │   │
           │   └─▶ Update Order & Payment
           │       ├─▶ order.status = mapped_status
           │       └─▶ Payment.objects.get_or_create()
           │
           └─▶ "merchant_order"
               │
               └─▶ Process Merchant Order Update
                   │
                   └─▶ Update Order if needed

           │
           │ 5. Mark Webhook as Processed
           ▼
┌─────────────────────┐
│ Return 200 OK       │
│ (Acknowledge)       │
└─────────────────────┘
```

---

## Best Practices

### 1. Configuration Management

**✅ DO:**
- Store sensitive credentials in environment variables
- Use different credentials for development and production
- Validate configuration on application startup
- Provide clear error messages when configuration is missing

**❌ DON'T:**
- Hardcode credentials in source code
- Commit `.env` files to version control
- Use production credentials in development
- Ignore configuration validation errors

### 2. Error Handling

**✅ DO:**
- Use specific exception types for different error scenarios
- Log errors with sufficient context for debugging
- Provide user-friendly error messages
- Handle errors gracefully without exposing internal details

**❌ DON'T:**
- Catch generic `Exception` without specific handling
- Expose internal error details to users
- Fail silently on configuration errors
- Use generic error messages

### 3. Testing

**✅ DO:**
- Write unit tests for all components
- Test error scenarios, not just happy paths
- Use mocks for external API calls
- Test configuration validation thoroughly
- Include integration and E2E tests

**❌ DON'T:**
- Skip testing error cases
- Make real API calls in tests
- Test only successful scenarios
- Ignore edge cases

### 4. Logging

**✅ DO:**
- Log configuration issues at ERROR level
- Log payment operations at INFO level
- Include relevant context (order_id, payment_id, etc.)
- Use structured logging for better analysis

**❌ DON'T:**
- Log sensitive information (tokens, passwords)
- Use excessive logging that impacts performance
- Log at inappropriate levels
- Ignore log messages

### 5. Security

**✅ DO:**
- Verify webhook signatures in production
- Use HTTPS for all payment-related endpoints
- Validate all input data
- Use secure storage for credentials

**❌ DON'T:**
- Skip webhook signature verification
- Expose payment endpoints without authentication
- Trust external input without validation
- Store credentials in plain text

---

## Testing Strategy

### Test Pyramid

```
                    ┌─────────────┐
                    │   E2E Tests │  ← Few, high-level
                    │   (10-15%)  │
                    └─────────────┘
                  ┌─────────────────┐
                  │ Integration      │  ← Some, medium-level
                  │ Tests (20-30%)   │
                  └─────────────────┘
            ┌─────────────────────────────┐
            │ Unit Tests                  │  ← Many, low-level
            │ (60-70%)                    │
            └─────────────────────────────┘
```

### Test Coverage

```
┌─────────────────────────────────────────────────────────────┐
│                    Test Coverage Map                       │
└─────────────────────────────────────────────────────────────┘

Unit Tests (tests/payments/test_*.py)
├── test_validators.py
│   ├── Configuration validation
│   ├── Health checking
│   └── Error detection
│
├── test_services.py
│   ├── Service initialization
│   ├── Preference creation
│   ├── Payment retrieval
│   └── Status mapping
│
└── test_views.py (if created)
    ├── View logic
    └── Error handling

Integration Tests (tests/payments/test_integration.py)
├── Payment preference creation flow
├── Payment success flow
├── Payment failure flow
└── Webhook processing flow

E2E Tests (tests/payments/test_e2e.py)
├── Complete payment flow
├── Payment failure scenarios
├── Payment pending scenarios
└── Webhook update scenarios
```

### Running Tests

```bash
# Run all payment tests
pytest tests/payments/

# Run specific test file
pytest tests/payments/test_validators.py

# Run with coverage
pytest tests/payments/ --cov=payments --cov-report=html

# Run specific test
pytest tests/payments/test_services.py::TestMercadoPagoServiceInitialization::test_service_initialization_success
```

---

## Troubleshooting Guide

### Common Issues and Solutions

#### Issue 1: "Payment service is not configured"

**Symptoms:**
- Error message appears when trying to pay
- Payment button doesn't work

**Diagnosis:**
```bash
python manage.py check_payment_config
```

**Solution:**
1. Check if `MERCADOPAGO_ACCESS_TOKEN` is set:
   ```bash
   # Local
   echo $MERCADOPAGO_ACCESS_TOKEN
   
   # PythonAnywhere
   # Check Web tab → Environment variables
   ```

2. Set the token:
   ```bash
   # Local (.env file)
   MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxxxx
   
   # PythonAnywhere
   # Add in Web tab → Environment variables
   ```

3. Restart application:
   ```bash
   # Local
   # Restart development server
   
   # PythonAnywhere
   # Click "Reload" in Web tab
   ```

#### Issue 2: Invalid token format

**Symptoms:**
- Token is set but service fails
- Warning about token format

**Solution:**
- Verify token starts with `APP_USR-` (production) or `TEST-` (test)
- Get new token from MercadoPago Developer Panel
- Update environment variable

#### Issue 3: APP_URL not configured

**Symptoms:**
- Payment redirects fail
- Webhook URLs incorrect

**Solution:**
```bash
# Local development
APP_URL=http://localhost:8000

# Production
APP_URL=https://yourusername.pythonanywhere.com
```

#### Issue 4: Webhook not working

**Symptoms:**
- Payment status not updating
- Webhook logs show errors

**Solution:**
1. Verify webhook URL is correct:
   ```
   https://yourdomain.com/payments/webhooks/mercadopago/
   ```

2. Check webhook secret (if configured):
   ```bash
   MERCADOPAGO_WEBHOOK_SECRET=your_secret
   ```

3. Check webhook logs:
   ```python
   from payments.models import WebhookLog
   WebhookLog.objects.all().order_by('-created_at')[:10]
   ```

---

## PythonAnywhere Deployment

### Step-by-Step Configuration

```
┌─────────────────────────────────────────────────────────────┐
│         PythonAnywhere Payment Configuration               │
└─────────────────────────────────────────────────────────────┘

Step 1: Get MercadoPago Credentials
    │
    └─▶ https://www.mercadopago.com.ar/developers/panel
        │
        ├─▶ Create Application
        ├─▶ Get Test Credentials (for testing)
        └─▶ Get Production Credentials (for live site)

Step 2: Configure Environment Variables
    │
    └─▶ PythonAnywhere Dashboard
        │
        ├─▶ Go to Web tab
        ├─▶ Find "Environment variables" section
        └─▶ Add variables:
            │
            ├─▶ MERCADOPAGO_ACCESS_TOKEN=APP_USR-xxxxx
            ├─▶ APP_URL=https://yourusername.pythonanywhere.com
            └─▶ MERCADOPAGO_WEBHOOK_SECRET=your_secret (optional)

Step 3: Verify Configuration
    │
    └─▶ Open Bash Console
        │
        └─▶ Run: python manage.py check_payment_config
            │
            ├─▶ Valid? → Continue
            └─▶ Invalid? → Fix and retry

Step 4: Configure Webhook
    │
    └─▶ MercadoPago Developer Panel
        │
        ├─▶ Go to Your Application
        ├─▶ Webhooks section
        └─▶ Add webhook URL:
            │
            └─▶ https://yourusername.pythonanywhere.com/payments/webhooks/mercadopago/

Step 5: Test Payment Flow
    │
    └─▶ Create test order
        │
        └─▶ Initiate payment
            │
            ├─▶ Should redirect to MercadoPago
            └─▶ Complete test payment

Step 6: Monitor
    │
    └─▶ Check logs:
        │
        ├─▶ Application logs (PythonAnywhere)
        └─▶ Webhook logs (Django admin)
```

### Environment Variables Checklist

```
┌─────────────────────────────────────────────────────────────┐
│              Required Environment Variables                 │
└─────────────────────────────────────────────────────────────┘

✅ MERCADOPAGO_ACCESS_TOKEN
   └─▶ Format: APP_USR-xxxxxxxxxxxxx-xxxxxxxxxxxxx
       └─▶ Required: Yes
       └─▶ Where: MercadoPago Developer Panel

✅ APP_URL
   └─▶ Format: https://yourusername.pythonanywhere.com
       └─▶ Required: Yes (for production)
       └─▶ No trailing slash

⚠️ MERCADOPAGO_WEBHOOK_SECRET
   └─▶ Format: Your secret string
       └─▶ Required: No (but recommended)
       └─▶ Used for webhook signature verification
```

---

## Quick Reference

### Configuration Check Command

```bash
# Basic check
python manage.py check_payment_config

# Verbose output
python manage.py check_payment_config --verbose

# Health check
python manage.py check_payment_config --health-check

# JSON output
python manage.py check_payment_config --json
```

### Code Usage Examples

```python
# Check if configured
from payments.services import MercadoPagoService

if MercadoPagoService.is_configured():
    service = MercadoPagoService()
    # Use service
else:
    # Handle not configured

# Validate configuration
from payments.validators import PaymentConfigurationValidator

validator = PaymentConfigurationValidator()
is_valid, errors, warnings = validator.validate_all()

if not is_valid:
    for error in errors:
        print(f"Error: {error}")
```

### Testing Commands

```bash
# Run all payment tests
pytest tests/payments/

# Run with verbose output
pytest tests/payments/ -v

# Run specific test category
pytest tests/payments/test_validators.py
pytest tests/payments/test_services.py
pytest tests/payments/test_integration.py
pytest tests/payments/test_e2e.py

# Run with coverage
pytest tests/payments/ --cov=payments --cov-report=term-missing
```

---

## Summary

This solution provides:

1. ✅ **Comprehensive Configuration Validation** - Detects and reports configuration issues
2. ✅ **Enhanced Error Handling** - Specific exceptions with clear error messages
3. ✅ **Health Checking** - Verify service availability and connectivity
4. ✅ **Management Command** - Easy configuration validation from command line
5. ✅ **Complete Test Suite** - Unit, integration, and E2E tests
6. ✅ **Best Practices** - Following Django and payment processing best practices
7. ✅ **Detailed Documentation** - Complete guide with diagrams

The solution ensures that payment service configuration issues are detected early, reported clearly, and resolved quickly, providing a better experience for both developers and end users.

