# Best Practices: Payment & Session Security

## Table of Contents

1. [Payment Configuration Security](#payment-configuration-security)
2. [Session Management Security](#session-management-security)
3. [Authentication & Authorization](#authentication--authorization)
4. [Error Handling Best Practices](#error-handling-best-practices)
5. [Testing Best Practices](#testing-best-practices)
6. [Production Checklist](#production-checklist)

---

## Payment Configuration Security

### ✅ DO: Use Environment Variables

**Always store sensitive credentials in environment variables:**

```python
# ✅ GOOD: Use environment variables
MERCADOPAGO_ACCESS_TOKEN = os.environ.get('MERCADOPAGO_ACCESS_TOKEN', '')

# ❌ BAD: Hardcode in settings
MERCADOPAGO_ACCESS_TOKEN = 'APP_USR-hardcoded-token-here'
```

**Why:** Environment variables keep secrets out of code and version control.

### ✅ DO: Validate Configuration Early

**Validate payment configuration before attempting to use it:**

```python
# ✅ GOOD: Validate early
def create_payment_preference(request, order_id):
    validator = PaymentConfigurationValidator()
    if not validator.is_configured():
        # Handle error immediately
        return redirect_with_error(...)
    
    # Proceed with payment
    service = MercadoPagoService(validate_config=True)

# ❌ BAD: Assume configuration is valid
def create_payment_preference(request, order_id):
    service = MercadoPagoService()  # May fail unexpectedly
```

**Why:** Early validation provides better error messages and prevents runtime failures.

### ✅ DO: Use Production vs Test Tokens

**Use test tokens for development, production tokens for live:**

```python
# ✅ GOOD: Environment-based configuration
if DEBUG:
    # Use test credentials
    MERCADOPAGO_ACCESS_TOKEN = os.environ.get('MERCADOPAGO_TEST_TOKEN')
else:
    # Use production credentials
    MERCADOPAGO_ACCESS_TOKEN = os.environ.get('MERCADOPAGO_PRODUCTION_TOKEN')
```

**Why:** Separating test and production credentials prevents accidental charges.

### ✅ DO: Secure Webhook Secret

**Use webhook secret for signature verification:**

```python
# ✅ GOOD: Verify webhook signature
def mercadopago_webhook(request):
    x_signature = request.headers.get('X-Signature', '')
    secret = settings.MERCADOPAGO_WEBHOOK_SECRET
    
    if secret:
        is_valid = verify_signature(x_signature, secret, data)
        if not is_valid:
            return HttpResponse(status=400)  # Reject invalid webhooks

# ❌ BAD: Accept all webhooks without verification
def mercadopago_webhook(request):
    # No verification - vulnerable to fake webhooks
    process_webhook(request.body)
```

**Why:** Prevents malicious actors from sending fake payment notifications.

### ❌ DON'T: Expose Error Details

**Don't expose sensitive information in error messages:**

```python
# ✅ GOOD: User-friendly error message
except PaymentConfigurationError as e:
    logger.error(f"Payment config error: {str(e)}")  # Log detailed error
    messages.error(request, "Payment service unavailable. Please try again later.")  # User-friendly

# ❌ BAD: Expose internal details
except PaymentConfigurationError as e:
    messages.error(request, f"MERCADOPAGO_ACCESS_TOKEN missing: {str(e)}")  # Exposes internal structure
```

**Why:** Exposing internal details helps attackers understand your system.

---

## Session Management Security

### ✅ DO: Flush Session on Logout

**Always flush session data on logout:**

```python
# ✅ GOOD: Complete session cleanup
def logout_view(request):
    session_key = request.session.session_key
    django_logout(request)          # Clear authentication
    request.session.flush()         # Clear all session data
    request.session.create()        # Create new session (prevent fixation)
    
    # Cleanup session-based data
    if session_key:
        Cart.objects.filter(session_key=session_key).delete()
    
    return redirect('/')

# ❌ BAD: Only clear authentication
def logout_view(request):
    django_logout(request)  # Session data still exists
    return redirect('/')
```

**Why:** Prevents session fixation attacks and protects user data.

### ✅ DO: Use Secure Session Cookies

**Configure secure session cookies in production:**

```python
# ✅ GOOD: Production session settings
SESSION_COOKIE_HTTPONLY = True      # Prevent XSS
SESSION_COOKIE_SECURE = True        # HTTPS only
SESSION_COOKIE_SAMESITE = 'Lax'     # CSRF protection
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7  # 7 days

# ❌ BAD: Insecure session settings
SESSION_COOKIE_HTTPONLY = False     # Vulnerable to XSS
SESSION_COOKIE_SECURE = False       # Works over HTTP
SESSION_COOKIE_SAMESITE = None      # No CSRF protection
```

**Why:** Protects sessions from XSS, man-in-the-middle, and CSRF attacks.

### ✅ DO: Set Appropriate Session Expiry

**Set reasonable session expiry times:**

```python
# ✅ GOOD: Respect user preference
if remember_me:
    request.session.set_expiry(60 * 60 * 24 * 30)  # 30 days
else:
    request.session.set_expiry(0)  # Session expires on browser close

# ❌ BAD: Very long session expiry
request.session.set_expiry(60 * 60 * 24 * 365)  # 1 year - too long
```

**Why:** Balance between user convenience and security.

### ✅ DO: Validate Sessions on Each Request

**Ensure sessions are validated by middleware:**

```python
# ✅ GOOD: Middleware validates session
MIDDLEWARE = [
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    # ... other middleware
]

# ✅ GOOD: Custom validation if needed
class SessionValidationMiddleware:
    def process_request(self, request):
        if request.user.is_authenticated:
            if not request.session.get('_auth_user_id'):
                logout(request)
                return redirect('accounts:login')
```

**Why:** Ensures expired or invalid sessions are handled properly.

### ❌ DON'T: Store Sensitive Data in Session

**Don't store sensitive information in session:**

```python
# ✅ GOOD: Store minimal data
request.session['user_id'] = user.id
request.session['cart_id'] = cart.id

# ❌ BAD: Store sensitive data
request.session['credit_card'] = card_number  # Never!
request.session['password'] = password  # Never!
request.session['access_token'] = token  # Rarely needed
```

**Why:** Session data is stored in database/cache and could be compromised.

---

## Authentication & Authorization

### ✅ DO: Require Authentication for Payments

**Always require authentication for payment operations:**

```python
# ✅ GOOD: Decorator enforces authentication
@login_required
def create_payment_preference(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    # ... payment logic

# ❌ BAD: No authentication check
def create_payment_preference(request, order_id):
    order = Order.objects.get(id=order_id)  # Anyone can access
    # ... payment logic
```

**Why:** Prevents unauthorized access to payment functionality.

### ✅ DO: Verify Ownership

**Always verify user owns the resource:**

```python
# ✅ GOOD: Check ownership
@login_required
def create_payment_preference(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    # user=request.user ensures ownership

# ❌ BAD: No ownership check
@login_required
def create_payment_preference(request, order_id):
    order = Order.objects.get(id=order_id)  # User could access others' orders
```

**Why:** Prevents users from accessing/modifying other users' data.

### ✅ DO: Use Rate Limiting

**Implement rate limiting for payment endpoints:**

```python
# ✅ GOOD: Rate limit payment attempts
from core.decorators import rate_limit_by_ip

@rate_limit_by_ip(requests=10, period=60)  # 10 requests per minute
@login_required
def create_payment_preference(request, order_id):
    # ... payment logic
```

**Why:** Prevents abuse and brute force attacks.

---

## Error Handling Best Practices

### ✅ DO: Catch Specific Exceptions

**Catch and handle specific exception types:**

```python
# ✅ GOOD: Specific exception handling
try:
    service = MercadoPagoService(validate_config=True)
    preference = service.create_preference(...)
except PaymentConfigurationError:
    # Configuration errors - show user-friendly message
    messages.error(request, "Payment service unavailable. Please try again later.")
except PaymentServiceError:
    # Service errors - show generic message
    messages.error(request, "Error processing payment. Please try again.")
except Exception as e:
    # Unexpected errors - log and show generic message
    logger.error(f"Unexpected error: {str(e)}", exc_info=True)
    messages.error(request, "An unexpected error occurred.")

# ❌ BAD: Generic exception handling
try:
    service = MercadoPagoService()
except Exception as e:
    messages.error(request, str(e))  # Exposes internal errors
```

**Why:** Provides appropriate error messages and proper logging.

### ✅ DO: Log Errors for Debugging

**Always log errors with context:**

```python
# ✅ GOOD: Detailed error logging
try:
    preference = service.create_preference(order, items, base_url)
except PaymentServiceError as e:
    logger.error(
        f"Payment service error for order {order.order_number}: {str(e)}",
        exc_info=True,
        extra={
            'order_id': order.id,
            'user_id': request.user.id,
            'order_total': order.total,
        }
    )
    messages.error(request, "Error processing payment.")

# ❌ BAD: No error logging
try:
    preference = service.create_preference(...)
except PaymentServiceError:
    messages.error(request, "Error processing payment.")  # No logs!
```

**Why:** Enables debugging and monitoring of issues.

### ✅ DO: Provide User-Friendly Messages

**Show user-friendly error messages:**

```python
# ✅ GOOD: User-friendly messages
messages.error(
    request,
    "Payment service is not configured. Please contact support or try again later."
)

# ❌ BAD: Technical error messages
messages.error(
    request,
    "MERCADOPAGO_ACCESS_TOKEN is missing from environment variables"
)
```

**Why:** Better user experience and security (no internal details exposed).

---

## Testing Best Practices

### ✅ DO: Test Configuration Validation

**Test all configuration scenarios:**

```python
# ✅ GOOD: Comprehensive configuration tests
class TestPaymentConfiguration(TestCase):
    def test_missing_token(self):
        with override_settings(MERCADOPAGO_ACCESS_TOKEN=''):
            validator = PaymentConfigurationValidator()
            assert not validator.is_configured()
    
    def test_invalid_token_format(self):
        with override_settings(MERCADOPAGO_ACCESS_TOKEN='invalid'):
            validator = PaymentConfigurationValidator()
            is_valid, errors, warnings = validator.validate_all()
            assert len(warnings) > 0
    
    def test_valid_configuration(self):
        with override_settings(MERCADOPAGO_ACCESS_TOKEN='APP_USR-123'):
            validator = PaymentConfigurationValidator()
            assert validator.is_configured()
```

**Why:** Ensures configuration validation works correctly.

### ✅ DO: Test Session Security

**Test session handling in payment flows:**

```python
# ✅ GOOD: Session security tests
class TestSessionSecurity(TestCase):
    def test_session_persists_during_payment(self):
        # Test that session persists
        session_key = self.client.session.session_key
        # ... payment flow
        assert self.client.session.session_key == session_key
    
    def test_session_cleared_on_logout(self):
        # Test session cleanup
        session_key = self.client.session.session_key
        self.client.post('/logout/')
        # Verify session is cleared
```

**Why:** Ensures session security is maintained.

### ✅ DO: Test Error Scenarios

**Test all error scenarios:**

```python
# ✅ GOOD: Comprehensive error testing
class TestPaymentErrors(TestCase):
    def test_configuration_error(self):
        # Test payment when not configured
        pass
    
    def test_service_error(self):
        # Test payment service errors
        pass
    
    def test_validation_error(self):
        # Test input validation errors
        pass
```

**Why:** Ensures errors are handled gracefully.

---

## Production Checklist

### Before Going Live

- [ ] **Environment Variables Set**
  - [ ] `MERCADOPAGO_ACCESS_TOKEN` (production token)
  - [ ] `MERCADOPAGO_WEBHOOK_SECRET`
  - [ ] `APP_URL` (production URL)
  - [ ] `SECRET_KEY` (strong, unique)
  - [ ] `DEBUG = False`

- [ ] **Session Security**
  - [ ] `SESSION_COOKIE_SECURE = True` (HTTPS)
  - [ ] `SESSION_COOKIE_HTTPONLY = True`
  - [ ] `SESSION_COOKIE_SAMESITE = 'Lax'`
  - [ ] Appropriate session expiry set

- [ ] **CSRF Protection**
  - [ ] `CSRF_COOKIE_SECURE = True` (HTTPS)
  - [ ] `CSRF_TRUSTED_ORIGINS` configured

- [ ] **Error Handling**
  - [ ] No sensitive information in error messages
  - [ ] All errors logged appropriately
  - [ ] User-friendly error messages

- [ ] **Testing**
  - [ ] All tests passing
  - [ ] Payment flow tested end-to-end
  - [ ] Error scenarios tested
  - [ ] Security tests passing

- [ ] **Monitoring**
  - [ ] Error logging configured
  - [ ] Payment logs monitored
  - [ ] Session anomalies monitored

- [ ] **Documentation**
  - [ ] Deployment guide reviewed
  - [ ] Troubleshooting guide available
  - [ ] Configuration documented

---

## Additional Security Recommendations

### 1. Use HTTPS

**Always use HTTPS in production:**

```python
# settings/production.py
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
```

### 2. Implement CSRF Protection

**Django's CSRF protection is enabled by default, ensure it's working:**

```python
# Check CSRF middleware is enabled
MIDDLEWARE = [
    # ...
    'django.middleware.csrf.CsrfViewMiddleware',
    # ...
]
```

### 3. Regular Security Audits

**Regularly audit your code for security issues:**
- Review error handling
- Check for exposed sensitive data
- Verify authentication/authorization
- Test session management
- Review dependencies for vulnerabilities

### 4. Keep Dependencies Updated

**Regularly update dependencies:**

```bash
pip install --upgrade -r requirements.txt
```

### 5. Monitor Payment Activity

**Monitor payment activity for anomalies:**
- Failed payment attempts
- Unusual payment patterns
- Webhook errors
- Configuration errors

---

## Conclusion

Following these best practices ensures:

1. ✅ **Secure payment processing** with proper configuration validation
2. ✅ **Safe session management** preventing common attacks
3. ✅ **Proper error handling** with user-friendly messages
4. ✅ **Comprehensive testing** covering all scenarios
5. ✅ **Production-ready deployment** with security measures in place

Remember: Security is an ongoing process. Regularly review and update your security measures.

