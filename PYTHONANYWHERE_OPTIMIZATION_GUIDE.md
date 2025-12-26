# PythonAnywhere Optimization Guide - NiceCommerce Django

This guide provides PythonAnywhere-specific optimizations and best practices for deploying and maintaining the NiceCommerce Django application.

---

## Table of Contents

1. [Initial Setup Checklist](#initial-setup-checklist)
2. [Database Configuration](#database-configuration)
3. [Static & Media Files](#static--media-files)
4. [WSGI Configuration](#wsgi-configuration)
5. [Scheduled Tasks](#scheduled-tasks)
6. [Performance Tuning](#performance-tuning)
7. [Monitoring & Logging](#monitoring--logging)
8. [Troubleshooting](#troubleshooting)
9. [Cost Optimization](#cost-optimization)

---

## Initial Setup Checklist

### Step 1: Account Setup
- [ ] Create PythonAnywhere account (Free tier for testing, Hacker/Web Developer for production)
- [ ] Verify email address
- [ ] Set up SSH access (for file management)

### Step 2: Project Setup
```bash
# In PythonAnywhere Bash console
cd ~
git clone https://github.com/yourusername/nicecommerce.git
cd nicecommerce/django_nicecommerce

# Create virtual environment
mkvirtualenv --python=/usr/bin/python3.10 nicecommerce-env
workon nicecommerce-env

# Install dependencies
pip install --user -r requirements.txt
```

### Step 3: Environment Variables
Create `.env` file in project root:
```bash
# In PythonAnywhere Files tab or Bash console
nano ~/nicecommerce/django_nicecommerce/.env
```

**Required variables:**
```bash
SECRET_KEY=your-generated-secret-key-here
DEBUG=False
ALLOWED_HOSTS=yourusername.pythonanywhere.com

# Database (get from PythonAnywhere Databases tab)
DATABASE_URL=mysql://yourusername:yourpassword@yourusername.mysql.pythonanywhere-services.com:3306/yourusername$nicecommerce

# Email
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com

# MercadoPago
MERCADOPAGO_ACCESS_TOKEN=your-production-access-token
MERCADOPAGO_WEBHOOK_SECRET=your-webhook-secret

# Application
APP_URL=https://yourusername.pythonanywhere.com

# CSRF
CSRF_TRUSTED_ORIGINS=https://yourusername.pythonanywhere.com
```

---

## Database Configuration

### MySQL Setup on PythonAnywhere

1. **Create Database:**
   - Go to **Databases** tab
   - Click **"Create a new database"**
   - Database name will be: `yourusername$nicecommerce`
   - Note your username and password

2. **Update Settings:**
```python
# nicecommerce/settings/production.py
# Already configured via DATABASE_URL, but verify:
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'yourusername$nicecommerce',  # PythonAnywhere format
        'USER': 'yourusername',
        'PASSWORD': 'yourpassword',
        'HOST': 'yourusername.mysql.pythonanywhere-services.com',
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            'connect_timeout': 10,
            'read_timeout': 30,
            'write_timeout': 30,
        },
        'CONN_MAX_AGE': 300,  # Reuse connections for 5 minutes
    }
}
```

3. **Run Migrations:**
```bash
# In Bash console
workon nicecommerce-env
cd ~/nicecommerce/django_nicecommerce
python manage.py migrate
python manage.py createsuperuser
```

### Database Connection Limits

**Free Tier:** Limited connections (typically 5-10)
**Hacker/Web Developer:** More connections available

**Optimization:**
- Use `CONN_MAX_AGE` to reuse connections
- Close unused connections in views if needed
- Avoid connection leaks in long-running processes

### Database Backup Strategy

**Free Tier:** Manual backups via mysqldump
**Paid Tier:** Can automate via scheduled tasks

```bash
# Create backup script
# core/management/commands/backup_db.py
from django.core.management.base import BaseCommand
from django.conf import settings
import subprocess
import os
from datetime import datetime

class Command(BaseCommand):
    help = 'Backup database'
    
    def handle(self, *args, **options):
        db = settings.DATABASES['default']
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_dir = os.path.expanduser('~/backups')
        os.makedirs(backup_dir, exist_ok=True)
        backup_file = f'{backup_dir}/nicecommerce_{timestamp}.sql'
        
        cmd = [
            'mysqldump',
            f"--user={db['USER']}",
            f"--password={db['PASSWORD']}",
            f"--host={db['HOST']}",
            db['NAME'],
            '>', backup_file
        ]
        
        subprocess.run(' '.join(cmd), shell=True)
        self.stdout.write(f'Backup created: {backup_file}')
```

**Schedule in PythonAnywhere Tasks tab:**
- Command: `python3.10 /home/yourusername/nicecommerce/django_nicecommerce/manage.py backup_db`
- Schedule: Daily at 3 AM

---

## Static & Media Files

### Static Files Configuration

1. **Collect Static Files:**
```bash
python manage.py collectstatic --noinput
```

2. **Configure in Web Tab:**
   - Go to **Web** tab
   - Scroll to **Static files** section
   - Add mapping:
     - **URL:** `/static/`
     - **Directory:** `/home/yourusername/nicecommerce/django_nicecommerce/staticfiles`

3. **WhiteNoise Configuration (Already in settings):**
```python
# nicecommerce/settings/production.py
# Already configured, but verify:
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Must be after SecurityMiddleware
    # ... rest of middleware
]

STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```

### Media Files Strategy

**Option 1: PythonAnywhere Web App (Free Tier - Limited)**
- Store in `media/` directory
- Configure in Web tab:
  - **URL:** `/media/`
  - **Directory:** `/home/yourusername/nicecommerce/django_nicecommerce/media`
- **Limitation:** ~100MB on free tier
- **Recommendation:** Optimize images, compress files

**Option 2: External Storage (Recommended for Growth)**
- Use free tier services:
  - Cloudinary (25GB free)
  - ImageKit (free tier)
  - Or self-hosted storage server

**Option 3: Backup Media Files**
```bash
# Backup media files to external storage or local machine
# Schedule via PythonAnywhere Tasks
tar -czf ~/backups/media_backup_$(date +%Y%m%d).tar.gz ~/nicecommerce/django_nicecommerce/media
```

---

## WSGI Configuration

### Optimized WSGI File

**In PythonAnywhere Web tab, click on WSGI configuration file:**

```python
# /var/www/yourusername_pythonanywhere_com_wsgi.py
import os
import sys

# Add your project directory to the Python path
path = '/home/yourusername/nicecommerce/django_nicecommerce'
if path not in sys.path:
    sys.path.insert(0, path)

# Set environment variable for Django settings
os.environ['DJANGO_SETTINGS_MODULE'] = 'nicecommerce.settings.production'

# Ensure DEBUG is False
os.environ['DJANGO_DEBUG'] = 'False'

# Import Django WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()

# PythonAnywhere-specific optimizations
# Pre-import commonly used modules to reduce first-request latency
try:
    import django
    django.setup()
    
    # Pre-import models (optional, can help with cold starts)
    # from products.models import Product
    # from orders.models import Order
except Exception as e:
    # Log error but don't fail startup
    import logging
    logging.basicConfig(level=logging.ERROR)
    logging.error(f"Error during WSGI initialization: {e}")
```

### Virtualenv Configuration

**In Web tab, set:**
- **Virtualenv:** `/home/yourusername/.virtualenvs/nicecommerce-env`

---

## Scheduled Tasks

### Free Tier: 1 Scheduled Task
**Prioritize the most important task:**

**Option 1: Database Backup (Recommended)**
```bash
python3.10 /home/yourusername/nicecommerce/django_nicecommerce/manage.py backup_db
Schedule: Daily at 3 AM
```

**Option 2: Abandoned Cart Recovery**
```bash
python3.10 /home/yourusername/nicecommerce/django_nicecommerce/manage.py recover_abandoned_carts
Schedule: Daily at 10 AM
```

**Option 3: Cache Warming**
```bash
python3.10 /home/yourusername/nicecommerce/django_nicecommerce/manage.py warm_cache
Schedule: Every 6 hours
```

### Paid Tier: Multiple Tasks

**Recommended schedule:**
1. **Database Backup** - Daily at 3 AM
2. **Abandoned Cart Recovery** - Daily at 10 AM
3. **Cache Warming** - Every 6 hours
4. **Low Stock Alerts** - Daily at 9 AM
5. **Daily Sales Report** - Daily at 11 PM
6. **Database Maintenance** - Weekly on Sunday at 2 AM

### Creating Management Commands

**Example: Daily cleanup task**
```python
# core/management/commands/daily_cleanup.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from cart.models import Cart
from orders.models import Order

class Command(BaseCommand):
    help = 'Daily cleanup tasks'
    
    def handle(self, *args, **options):
        # Delete old abandoned carts (older than 90 days)
        old_carts = Cart.objects.filter(
            updated_at__lt=timezone.now() - timedelta(days=90),
            items__isnull=True
        )
        count = old_carts.count()
        old_carts.delete()
        self.stdout.write(f'Deleted {count} old abandoned carts')
        
        # Archive old completed orders (optional)
        # Move to archive table or mark as archived
```

---

## Performance Tuning

### 1. Database Connection Pooling

**Already configured, but verify:**
```python
DATABASES['default']['CONN_MAX_AGE'] = 300  # 5 minutes
```

**Why:** Reduces connection overhead on PythonAnywhere's limited connections.

### 2. Query Optimization

**Always use select_related and prefetch_related:**
```python
# Good
products = Product.objects.select_related('category').prefetch_related('images')

# Bad (causes N+1 queries)
products = Product.objects.all()
```

### 3. Caching Strategy

**Use DatabaseCache (persists across reloads):**
```python
# nicecommerce/settings/production.py
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
        'LOCATION': 'cache_table',
        'KEY_PREFIX': 'nicecommerce',
        'TIMEOUT': 300,
    }
}

# Create cache table (run once)
# python manage.py createcachetable
```

**Why DatabaseCache on PythonAnywhere:**
- Persists across web app reloads
- No external dependencies (no Redis needed)
- Works on free tier
- Slower than LocMemCache but more reliable

### 4. Static Files Optimization

**Compress static files:**
```python
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```

**Benefits:**
- Reduces bandwidth usage (important on free tier)
- Faster page loads
- Better user experience

### 5. Image Optimization

**Optimize images on upload:**
```python
# Use Pillow to compress images
from PIL import Image

def optimize_image(image_file, max_width=1200, quality=85):
    img = Image.open(image_file)
    if img.width > max_width:
        ratio = max_width / img.width
        img = img.resize((max_width, int(img.height * ratio)), Image.Resampling.LANCZOS)
    # Save with compression
    # ... (see CONSULTANT_RECOMMENDATIONS.md for full implementation)
```

### 6. Reduce First-Request Latency

**Pre-import in WSGI (see WSGI Configuration section):**
- Pre-import commonly used models
- Pre-warm cache on startup (if needed)

---

## Monitoring & Logging

### 1. Access Logs

**PythonAnywhere provides access logs:**
- Go to **Web** tab
- Click **Error log** link
- View server logs and access logs

### 2. Application Logging

**Configure logging to files:**
```python
# nicecommerce/settings/production.py
LOGGING = {
    # ... (see CONSULTANT_RECOMMENDATIONS.md for full config)
    'handlers': {
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/home/yourusername/logs/django.log',
            'maxBytes': 10 * 1024 * 1024,  # 10 MB
            'backupCount': 5,
        },
    },
}
```

**Create logs directory:**
```bash
mkdir -p ~/logs
```

### 3. Health Check Endpoint

**Add health check for monitoring:**
```python
# core/views.py
def health_check(request):
    """Health check endpoint."""
    # ... (see CONSULTANT_RECOMMENDATIONS.md for implementation)
    pass

# nicecommerce/urls.py
urlpatterns = [
    path('health/', health_check, name='health_check'),
]
```

**Monitor with external service:**
- UptimeRobot (free: 50 monitors)
- Ping to: `https://yourusername.pythonanywhere.com/health/`

### 4. Error Tracking

**Use Sentry (already configured):**
```python
# nicecommerce/settings/production.py
SENTRY_DSN = env('SENTRY_DSN', default=None)
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        # ... (see CONSULTANT_RECOMMENDATIONS.md)
    )
```

**Or use PythonAnywhere's error log:**
- Check Web tab → Error log regularly
- Set up email alerts (if available on your plan)

---

## Troubleshooting

### Common Issues

#### 1. 500 Internal Server Error

**Check error log:**
- Go to Web tab → Error log
- Look for Python tracebacks
- Common causes:
  - Missing environment variables
  - Database connection issues
  - Import errors
  - Missing migrations

**Quick fixes:**
```bash
# Check if virtualenv is correct
workon nicecommerce-env
which python
# Should show: /home/yourusername/.virtualenvs/nicecommerce-env/bin/python

# Check if dependencies are installed
pip list | grep Django

# Check if migrations are up to date
python manage.py showmigrations

# Check if static files are collected
ls staticfiles/
```

#### 2. Static Files Not Loading

**Check:**
- Static files mapping in Web tab
- Run `collectstatic` command
- Check STATIC_ROOT in settings
- Verify WhiteNoise middleware is enabled

**Fix:**
```bash
python manage.py collectstatic --noinput
# Reload web app
```

#### 3. Database Connection Errors

**Check:**
- Database credentials in .env
- Database is running (Databases tab)
- Network connectivity

**Fix:**
```bash
# Test database connection
python manage.py dbshell
# Or
mysql -u yourusername -p yourusername$nicecommerce
```

#### 4. Slow Performance

**Check:**
- Database query performance (enable query logging)
- Cache is working
- Static files are compressed
- Images are optimized

**Debug:**
```python
# Enable query logging temporarily
LOGGING['loggers']['django.db.backends'] = {
    'level': 'DEBUG',
    'handlers': ['console'],
}
```

#### 5. Memory Issues

**Free tier has limited memory (~512MB):**
- Optimize queries (use only() to select specific fields)
- Reduce cache size
- Limit number of processes
- Use DatabaseCache instead of LocMemCache

#### 6. Web App Reloads Frequently

**Common causes:**
- File changes trigger auto-reload
- Memory issues causing crashes
- Database connection issues

**Fix:**
- Check error logs
- Monitor memory usage
- Review database connections

---

## Cost Optimization

### Free Tier Limits

**What you get:**
- 1 web app
- 1 MySQL database (limited size)
- 1 scheduled task
- Limited CPU time
- Limited bandwidth (~100GB/month)
- Limited disk space (~512MB)

**Optimization strategies:**
1. **Use DatabaseCache** (no Redis needed)
2. **Compress static files** (reduce bandwidth)
3. **Optimize images** (reduce storage)
4. **Use efficient queries** (reduce CPU time)
5. **Cache expensive operations** (reduce database load)

### When to Upgrade

**Upgrade to Hacker ($5/month) if:**
- Need custom domain
- Need SSL for custom domain
- Need more bandwidth

**Upgrade to Web Developer ($10/month) if:**
- Need more scheduled tasks
- Need more database storage
- Need more CPU time
- Need more bandwidth for traffic

**Consider dedicated server only if:**
- Very high traffic (>100k visits/month)
- Need guaranteed resources
- Need root access

### Cost-Saving Tips

1. **Use free tier services:**
   - Cloudinary for images (25GB free)
   - Sentry for error tracking (free tier)
   - UptimeRobot for monitoring (free)

2. **Optimize code:**
   - Reduce database queries
   - Cache expensive operations
   - Compress assets

3. **Monitor usage:**
   - Check bandwidth usage regularly
   - Monitor CPU time
   - Review database size

---

## Quick Reference

### Essential Commands

```bash
# Activate virtualenv
workon nicecommerce-env

# Navigate to project
cd ~/nicecommerce/django_nicecommerce

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Create superuser
python manage.py createsuperuser

# Run management command
python manage.py backup_db

# Check Django version
python manage.py version

# Check for issues
python manage.py check --deploy
```

### Important Paths

- **Project:** `/home/yourusername/nicecommerce/django_nicecommerce/`
- **Virtualenv:** `/home/yourusername/.virtualenvs/nicecommerce-env/`
- **Logs:** `/home/yourusername/logs/`
- **Static files:** `/home/yourusername/nicecommerce/django_nicecommerce/staticfiles/`
- **Media files:** `/home/yourusername/nicecommerce/django_nicecommerce/media/`
- **WSGI file:** `/var/www/yourusername_pythonanywhere_com_wsgi.py`

### Web Tab Settings

- **Source code:** `/home/yourusername/nicecommerce/django_nicecommerce/`
- **Working directory:** `/home/yourusername/nicecommerce/django_nicecommerce/`
- **Virtualenv:** `/home/yourusername/.virtualenvs/nicecommerce-env`
- **Static files:** `/static/` → `/home/yourusername/nicecommerce/django_nicecommerce/staticfiles/`
- **Media files:** `/media/` → `/home/yourusername/nicecommerce/django_nicecommerce/media/`

---

## Deployment Checklist

### Pre-Deployment

- [ ] Code is committed and pushed to repository
- [ ] Environment variables are set in .env
- [ ] DEBUG = False in production settings
- [ ] ALLOWED_HOSTS is configured
- [ ] Database credentials are correct
- [ ] Email credentials are configured
- [ ] Payment gateway credentials are set
- [ ] SECRET_KEY is unique and secure

### Deployment Steps

1. [ ] SSH into PythonAnywhere or use Bash console
2. [ ] Pull latest code: `git pull origin main`
3. [ ] Activate virtualenv: `workon nicecommerce-env`
4. [ ] Install/update dependencies: `pip install -r requirements.txt`
5. [ ] Run migrations: `python manage.py migrate`
6. [ ] Collect static files: `python manage.py collectstatic --noinput`
7. [ ] Create cache table (if using DatabaseCache): `python manage.py createcachetable`
8. [ ] Reload web app (Web tab → Reload button)
9. [ ] Test website: Visit your URL
10. [ ] Check error log for any issues

### Post-Deployment

- [ ] Test critical paths (login, checkout, payment)
- [ ] Verify static files are loading
- [ ] Check health check endpoint
- [ ] Monitor error logs
- [ ] Test scheduled tasks (if applicable)
- [ ] Verify email sending works
- [ ] Test payment webhooks

---

## Support & Resources

### PythonAnywhere Documentation
- **Help Center:** https://help.pythonanywhere.com/
- **FAQ:** https://www.pythonanywhere.com/faq/
- **Forums:** https://www.pythonanywhere.com/forums/

### Django Documentation
- **Deployment Checklist:** https://docs.djangoproject.com/en/stable/howto/deployment/checklist/
- **Performance:** https://docs.djangoproject.com/en/stable/topics/performance/

### Project Documentation
- See `CONSULTANT_RECOMMENDATIONS.md` for detailed recommendations
- See `LOCAL_DEPLOYMENT.md` for local development setup
- See `README.md` for project overview

---

**Last Updated:** 2024  
**Maintained By:** Development Team

