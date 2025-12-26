# PythonAnywhere Deployment Guide - Cart Persistence Solution

## Overview

This guide explains how to deploy the cart persistence solution on PythonAnywhere, ensuring cart items are preserved when users log in after adding items while logged out.

---

## Prerequisites

- ✅ PythonAnywhere account (Free tier or higher)
- ✅ Django application already deployed on PythonAnywhere
- ✅ Database configured (MySQL/PostgreSQL)
- ✅ Static files configured
- ✅ Session middleware enabled

---

## Deployment Steps

### Step 1: Verify Current Setup

**1.1 Check Django Settings**

SSH into PythonAnywhere console and verify session configuration:

```bash
cd ~/django_nicecommerce
source venv/bin/activate
python manage.py shell
```

```python
from django.conf import settings

# Verify session middleware
print('SESSION_ENGINE:', settings.SESSION_ENGINE)
print('SESSION_COOKIE_NAME:', settings.SESSION_COOKIE_NAME)
print('SESSION_COOKIE_AGE:', settings.SESSION_COOKIE_AGE)

# Should see:
# SESSION_ENGINE: django.contrib.sessions.backends.db
# SESSION_COOKIE_NAME: sessionid
# SESSION_COOKIE_AGE: 1209600 (or your value)
```

**1.2 Verify Database Setup**

```python
# Check Cart model
from cart.models import Cart
print(Cart._meta.db_table)  # Should be 'carts'

# Check indexes
from django.db import connection
cursor = connection.cursor()
cursor.execute("SHOW INDEX FROM carts")
for row in cursor.fetchall():
    print(row)
```

### Step 2: Update Code

**2.1 Upload New Files**

If using Git:
```bash
cd ~/django_nicecommerce
git pull origin main  # or your branch name
```

If uploading manually:
1. Go to **Files** tab in PythonAnywhere
2. Upload:
   - `cart/services.py`
   - Updated `accounts/views.py`
   - Updated `cart/views.py`
   - Updated `cart/context_processors.py`
   - Test files in `tests/cart/`

**2.2 Verify File Permissions**

```bash
ls -la ~/django_nicecommerce/cart/services.py
# Should be readable: -rw-r--r--
```

### Step 3: Run Migrations

**3.1 Check Migration Status**

```bash
cd ~/django_nicecommerce
source venv/bin/activate
python manage.py showmigrations cart
```

**3.2 Apply Migrations (if needed)**

```bash
python manage.py migrate cart
python manage.py migrate
```

**Note**: This solution doesn't require new migrations, as it uses existing Cart model.

### Step 4: Database Verification

**4.1 Verify Cart Table Structure**

```bash
python manage.py dbshell
```

```sql
-- MySQL
DESCRIBE carts;

-- Should see:
-- id, user_id, session_key, items, created_at, updated_at

-- Check indexes
SHOW INDEX FROM carts;

-- Verify unique constraint
SHOW CREATE TABLE carts;
```

**4.2 Test Database Connection**

```python
python manage.py shell
```

```python
from cart.models import Cart
from cart.services import CartService
from django.contrib.auth import get_user_model

User = get_user_model()

# Verify service can be imported
print("CartService imported successfully")

# Check if table exists
from django.db import connection
cursor = connection.cursor()
cursor.execute("SELECT COUNT(*) FROM carts")
print(f"Existing carts: {cursor.fetchone()[0]}")
```

### Step 5: Static Files (if needed)

Since this solution doesn't add new static files, no static file changes are needed. If you modified templates, collect static files:

```bash
python manage.py collectstatic --noinput
```

### Step 6: Run Tests

**6.1 Install Test Dependencies (if not already installed)**

```bash
pip install pytest pytest-django pytest-cov
```

**6.2 Run Cart Tests**

```bash
# Unit tests
python manage.py test tests.cart.test_services

# Integration tests
python manage.py test tests.cart.test_integration_login

# E2E tests
python manage.py test tests.cart.test_e2e_cart_persistence

# All cart tests
python manage.py test tests.cart
```

**Expected Output:**
```
................................................................
----------------------------------------------------------------------
Ran XX tests in X.XXXs

OK
```

### Step 7: Reload Web App

**7.1 Reload Application**

1. Go to **Web** tab in PythonAnywhere dashboard
2. Click **Reload** button for your web app

**7.2 Verify Application Status**

Check console logs:
```bash
tail -f ~/django_nicecommerce/logs/django.log
```

Or in PythonAnywhere dashboard, check **Errors** tab.

### Step 8: Verify Deployment

**8.1 Manual Testing**

1. **Test Session Cart Creation:**
   - Visit your site (logged out)
   - Add item to cart
   - Check cart page - item should be visible

2. **Test Cart Merge on Login:**
   - While logged out, add 2-3 items to cart
   - Note cart count
   - Log in
   - Check cart - all items should still be there
   - Cart count should match previous count

3. **Test Duplicate Items:**
   - Logged out: Add Product A, size M, qty 2
   - Log in
   - Add Product A, size M, qty 3 (while logged in)
   - Cart should show qty 5 (merged)

4. **Test Different Sizes:**
   - Logged out: Add Product A, size M, qty 1
   - Log in
   - Add Product A, size L, qty 1
   - Cart should show 2 separate items

**8.2 Database Verification**

```python
python manage.py shell
```

```python
from cart.models import Cart
from django.contrib.auth import get_user_model

User = get_user_model()

# Check for orphaned session carts (should be minimal)
session_carts = Cart.objects.filter(user__isnull=True)
print(f"Session carts: {session_carts.count()}")

# Check user carts
user_carts = Cart.objects.filter(user__isnull=False)
print(f"User carts: {user_carts.count()}")

# Check for carts with both user and session_key (should be 0)
invalid_carts = Cart.objects.exclude(user__isnull=True).exclude(session_key__isnull=True)
print(f"Invalid carts: {invalid_carts.count()}")
```

---

## PythonAnywhere-Specific Configuration

### Session Configuration for PythonAnywhere

In your `settings.py` or `settings/production.py`:

```python
# Session configuration
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
SESSION_COOKIE_NAME = 'sessionid'
SESSION_COOKIE_AGE = 1209600  # 2 weeks
SESSION_COOKIE_SECURE = True  # HTTPS only (if using HTTPS)
SESSION_COOKIE_HTTPONLY = True
SESSION_SAVE_EVERY_REQUEST = False
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

# Session database backend
# Ensure sessions app is in INSTALLED_APPS
INSTALLED_APPS = [
    # ... other apps
    'django.contrib.sessions',
    # ... other apps
    'cart',
]
```

### Database Optimization

**Index Optimization:**

Since PythonAnywhere uses MySQL (on free tier) or PostgreSQL, ensure indexes are optimized:

```sql
-- Check index usage
EXPLAIN SELECT * FROM carts WHERE user_id = 1;
EXPLAIN SELECT * FROM carts WHERE session_key = 'abc123';

-- If indexes missing, create them (though migration should handle this)
-- CREATE INDEX idx_carts_user ON carts(user_id);
-- CREATE INDEX idx_carts_session ON carts(session_key);
```

**Cleanup Old Session Carts:**

Create a management command to clean up old session carts:

```python
# cart/management/commands/cleanup_session_carts.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from cart.models import Cart

class Command(BaseCommand):
    help = 'Clean up old session carts (older than 30 days)'
    
    def handle(self, *args, **options):
        cutoff_date = timezone.now() - timedelta(days=30)
        deleted = Cart.objects.filter(
            user__isnull=True,
            updated_at__lt=cutoff_date
        ).delete()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Deleted {deleted[0]} old session carts'
            )
        )
```

Run periodically via scheduled task in PythonAnywhere:

1. Go to **Tasks** tab
2. Create new scheduled task:
   - Command: `cd ~/django_nicecommerce && source venv/bin/activate && python manage.py cleanup_session_carts`
   - Frequency: Daily

---

## Monitoring and Debugging

### Enable Logging

Add to `settings.py`:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'django.log'),
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'cart.services': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
```

### View Logs

```bash
# SSH into PythonAnywhere
tail -f ~/django_nicecommerce/logs/django.log

# Or view in Files tab
# Navigate to: /home/yourusername/django_nicecommerce/logs/django.log
```

### Debug Cart Issues

**Check Cart State:**

```python
python manage.py shell
```

```python
from cart.models import Cart
from django.contrib.sessions.models import Session

# Find all session carts
session_carts = Cart.objects.filter(user__isnull=True)
for cart in session_carts:
    print(f"Session cart: {cart.session_key}, Items: {len(cart.items)}")

# Find all user carts
user_carts = Cart.objects.filter(user__isnull=False)
for cart in user_carts:
    print(f"User cart: {cart.user.email}, Items: {len(cart.items)}")

# Check active sessions
from django.utils import timezone
active_sessions = Session.objects.filter(expire_date__gt=timezone.now())
print(f"Active sessions: {active_sessions.count()}")
```

---

## Troubleshooting

### Issue 1: Cart Still Empty After Login

**Symptoms:**
- User adds items while logged out
- User logs in
- Cart is empty

**Debug Steps:**

1. Check if session key is being stored:
```python
# In accounts/views.py, add logging:
import logging
logger = logging.getLogger(__name__)

def form_valid(self, form):
    session_key = self.request.session.session_key
    logger.info(f"Session key before login: {session_key}")
    # ... rest of code
```

2. Check if session cart exists:
```python
from cart.models import Cart
session_cart = Cart.objects.filter(session_key=session_key).first()
print(f"Session cart exists: {session_cart is not None}")
```

3. Check if merge is being called:
```python
# In CartService.merge_cart_on_login, add logging:
logger.info(f"Merging cart for user {user.email}, session {session_key}")
```

**Solution:**
- Ensure `CartService.merge_cart_on_login()` is called AFTER `login()` but BEFORE redirect
- Verify session_key is stored BEFORE login (Django creates new session during login)

### Issue 2: Session Cart Not Found

**Symptoms:**
- Merge function runs but can't find session cart

**Debug Steps:**

1. Check session key format:
```python
# Session keys are 40 characters
print(f"Session key length: {len(session_key)}")
```

2. Check cart exists with that session key:
```python
from cart.models import Cart
cart = Cart.objects.filter(session_key=session_key).first()
print(f"Cart found: {cart}")
```

**Solution:**
- Ensure session is saved before accessing session_key
- Check database for session carts with correct session_key

### Issue 3: Database Transaction Errors

**Symptoms:**
- Error during cart merge
- Partial merges

**Debug Steps:**

```python
# Check database connection
from django.db import connection
connection.ensure_connection()

# Check for locks
# MySQL: SHOW PROCESSLIST;
# PostgreSQL: SELECT * FROM pg_locks;
```

**Solution:**
- Ensure database user has proper permissions
- Check for long-running transactions
- Verify `@transaction.atomic` decorator is present

### Issue 4: Performance Issues

**Symptoms:**
- Slow login
- Database queries taking long time

**Debug Steps:**

```python
# Enable query logging
from django.db import connection
from django.db import reset_queries

reset_queries()
# Perform login
# ...
print(f"Queries: {len(connection.queries)}")
for query in connection.queries:
    print(query['sql'])
```

**Solution:**
- Ensure database indexes are created
- Consider caching cart data if needed
- Optimize item merging algorithm for large carts

---

## Best Practices for PythonAnywhere

### 1. Database Connection Pooling

PythonAnywhere's MySQL/PostgreSQL connections are limited. Reuse connections:

```python
# In settings.py
DATABASES = {
    'default': {
        # ... your database config
        'CONN_MAX_AGE': 300,  # Reuse connections for 5 minutes
    }
}
```

### 2. Session Storage

For high-traffic sites, consider Redis for sessions:

```python
# If using Redis (requires paid tier)
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://your-redis-url:6379/1',
    }
}
```

### 3. Monitoring

Set up PythonAnywhere scheduled tasks to monitor cart health:

```bash
# Daily cart health check
cd ~/django_nicecommerce && source venv/bin/activate && python manage.py shell -c "
from cart.models import Cart
orphaned = Cart.objects.filter(user__isnull=True).count()
print(f'Orphaned session carts: {orphaned}')
"
```

---

## Rollback Plan

If you need to rollback the changes:

### Option 1: Git Rollback

```bash
cd ~/django_nicecommerce
git log --oneline  # Find commit before changes
git reset --hard <commit-hash>
# Restart web app
```

### Option 2: Manual Rollback

1. Remove `cart/services.py`
2. Revert changes in:
   - `accounts/views.py`
   - `cart/views.py`
   - `cart/context_processors.py`
3. Reload web app

### Option 3: Feature Flag

Add feature flag to enable/disable cart merging:

```python
# settings.py
ENABLE_CART_MERGE = True

# accounts/views.py
from django.conf import settings

if settings.ENABLE_CART_MERGE:
    CartService.merge_cart_on_login(user, session_key)
```

---

## Summary Checklist

- [ ] Code uploaded to PythonAnywhere
- [ ] Migrations applied (if needed)
- [ ] Tests pass
- [ ] Web app reloaded
- [ ] Manual testing completed
- [ ] Database verified
- [ ] Logging configured
- [ ] Monitoring set up
- [ ] Documentation reviewed

---

## Support

If you encounter issues:

1. Check logs: `~/django_nicecommerce/logs/django.log`
2. Run tests: `python manage.py test tests.cart`
3. Review documentation: `docs/CART_PERSISTENCE_SOLUTION.md`
4. Check PythonAnywhere dashboard for error messages

---

## Additional Resources

- [Django Sessions Documentation](https://docs.djangoproject.com/en/stable/topics/http/sessions/)
- [PythonAnywhere Help](https://help.pythonanywhere.com/)
- [Cart Persistence Solution Documentation](./CART_PERSISTENCE_SOLUTION.md)

