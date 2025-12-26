# PythonAnywhere Deployment - Expert Guide

## Table of Contents

1. [Overview](#overview)
2. [Pre-Deployment Checklist](#pre-deployment-checklist)
3. [Account Setup](#account-setup)
4. [Initial Project Setup](#initial-project-setup)
5. [Environment Configuration](#environment-configuration)
6. [Database Setup](#database-setup)
7. [Web Application Configuration](#web-application-configuration)
8. [Static & Media Files](#static--media-files)
9. [SSL/HTTPS Configuration](#sslhttps-configuration)
10. [Custom Domain Setup](#custom-domain-setup)
11. [Deployment Methods](#deployment-methods)
12. [Post-Deployment Tasks](#post-deployment-tasks)
13. [Continuous Deployment](#continuous-deployment)
14. [Monitoring & Maintenance](#monitoring--maintenance)
15. [Troubleshooting](#troubleshooting)
16. [Advanced Deployment Scenarios](#advanced-deployment-scenarios)

---

## Overview

This guide provides comprehensive, step-by-step instructions for deploying Django applications to PythonAnywhere. It covers everything from initial account setup to advanced deployment scenarios, ensuring a smooth and successful deployment process.

### Deployment Architecture

```
┌─────────────────────────────────────────────────────┐
│              Deployment Flow                         │
├─────────────────────────────────────────────────────┤
│  1. Account Setup                                   │
│     └──> Create account, verify email                │
├─────────────────────────────────────────────────────┤
│  2. Project Upload                                   │
│     ├──> Git clone OR                               │
│     └──> File upload                                 │
├─────────────────────────────────────────────────────┤
│  3. Virtual Environment                              │
│     └──> Create venv, install dependencies           │
├─────────────────────────────────────────────────────┤
│  4. Database Setup                                   │
│     ├──> Create MySQL/PostgreSQL database            │
│     └──> Run migrations                              │
├─────────────────────────────────────────────────────┤
│  5. Web App Configuration                            │
│     ├──> Configure WSGI file                         │
│     ├──> Set static/media mappings                   │
│     └──> Configure environment variables             │
├─────────────────────────────────────────────────────┤
│  6. Testing & Verification                           │
│     ├──> Test application                            │
│     ├──> Verify static files                         │
│     └──> Check logs                                  │
├─────────────────────────────────────────────────────┤
│  7. Go Live                                          │
│     ├──> Enable HTTPS (if paid)                      │
│     ├──> Configure custom domain (optional)          │
│     └──> Monitor performance                         │
└─────────────────────────────────────────────────────┘
```

---

## Pre-Deployment Checklist

Before starting deployment, ensure you have:

### Required Items

- [ ] PythonAnywhere account (free tier acceptable for testing)
- [ ] Django project ready for deployment
- [ ] `requirements.txt` file with all dependencies
- [ ] Database migration files up to date
- [ ] Environment variables documented
- [ ] Static files ready to collect
- [ ] Media files strategy determined
- [ ] Secret keys generated (SECRET_KEY, database passwords, etc.)
- [ ] `DEBUG = False` in production settings
- [ ] `ALLOWED_HOSTS` configured
- [ ] CSRF/security settings configured

### Recommended Preparations

- [ ] Project tested locally
- [ ] Database backups strategy planned
- [ ] Error logging configured
- [ ] Monitoring setup planned
- [ ] Deployment documentation reviewed
- [ ] Rollback plan prepared

### Project Requirements

**Minimum Django Project Structure:**
```
mysite/
├── manage.py
├── requirements.txt
├── mysite/              # Project directory
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   └── production.py
│   ├── urls.py
│   └── wsgi.py
├── apps/                # Your Django apps
├── static/              # Source static files
├── staticfiles/         # Collected static files (generated)
├── media/               # User uploads
└── .env                 # Environment variables (local only)
```

---

## Account Setup

### Step 1: Create Account

1. Go to https://www.pythonanywhere.com/
2. Click "Sign up for a free account"
3. Choose account type:
   - **Beginner**: Free tier (good for testing)
   - **Hacker**: $5/month (recommended for small projects)
   - **Web Developer**: $12/month (recommended for production)
4. Complete registration form
5. Verify email address

### Step 2: Initial Dashboard Tour

**Key Tabs to Familiarize:**
- **Dashboard**: Overview and account status
- **Files**: File browser and editor
- **Consoles**: Bash, Python, and Django shells
- **Web**: Web application configuration
- **Tasks**: Scheduled and always-on tasks
- **Databases**: MySQL/PostgreSQL management
- **Account**: Billing and API settings

### Step 3: Access Console

1. Go to **Consoles** tab
2. Click **Bash** to open a new console
3. Familiarize yourself with the terminal
4. Check Python version: `python3 --version`
5. Check your username: `whoami`
6. Check home directory: `pwd` (should be `/home/username`)

---

## Initial Project Setup

### Method 1: Git Clone (Recommended)

**Step 1: Clone Repository**

```bash
# In Bash console
cd ~
git clone https://github.com/yourusername/yourproject.git
cd yourproject
```

**Step 2: Verify Project Structure**

```bash
ls -la
# Should see manage.py, requirements.txt, etc.
```

**Step 3: Create Virtual Environment**

```bash
# Option A: Using venv (recommended)
python3.10 -m venv venv
source venv/bin/activate

# Option B: Using virtualenvwrapper (alternative)
mkvirtualenv --python=/usr/bin/python3.10 mysite-env
workon mysite-env
```

**Step 4: Install Dependencies**

```bash
# Activate virtual environment (if using venv)
source venv/bin/activate

# Install requirements
pip install --upgrade pip
pip install -r requirements.txt

# Verify installation
pip list
```

### Method 2: File Upload

**Step 1: Upload Project Files**

1. Go to **Files** tab
2. Navigate to `/home/username/`
3. Click **Upload a file**
4. Upload project files (or zip archive)
5. Extract if needed: `unzip project.zip`

**Step 2: Continue with Virtual Environment Setup**

Follow steps 3-4 from Method 1.

### Step 3: Verify Project Setup

```bash
# Check Django installation
python manage.py --version

# Check project structure
python manage.py check --deploy

# List installed apps
python manage.py shell
>>> from django.conf import settings
>>> settings.INSTALLED_APPS
```

---

## Environment Configuration

### Step 1: Create Production Settings

**If using settings package structure:**

```python
# mysite/settings/production.py
from .base import *
import os

# Security
DEBUG = False
ALLOWED_HOSTS = [
    'yourusername.pythonanywhere.com',
    # Add custom domain if applicable
]

# Secret Key (set via environment variable)
SECRET_KEY = os.environ.get('SECRET_KEY')

# Database (configured separately)
# See Database Setup section

# Static files
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_ROOT = BASE_DIR / 'media'

# Security settings (for HTTPS)
if os.environ.get('USE_HTTPS') == 'True':
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

# Email configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL')

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs' / 'django.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['file', 'console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Create logs directory if it doesn't exist
import os
logs_dir = BASE_DIR / 'logs'
os.makedirs(logs_dir, exist_ok=True)
```

### Step 2: Set Environment Variables

**In PythonAnywhere Web Tab:**

1. Go to **Web** tab
2. Scroll to **Environment variables** section
3. Add the following variables:

```bash
# Django Core
SECRET_KEY=your-generated-secret-key-here
DEBUG=False
ALLOWED_HOSTS=yourusername.pythonanywhere.com

# Database (get from Databases tab)
DB_NAME=yourusername$database_name
DB_USER=yourusername
DB_PASSWORD=your-database-password
DB_HOST=yourusername.mysql.pythonanywhere-services.com
DB_PORT=3306

# Optional: Use HTTPS (paid accounts)
USE_HTTPS=True

# Email (if using email functionality)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com

# Application-specific variables
APP_URL=https://yourusername.pythonanywhere.com

# Payment Gateway (if applicable)
MERCADOPAGO_ACCESS_TOKEN=your-access-token
MERCADOPAGO_WEBHOOK_SECRET=your-webhook-secret

# CSRF (if using custom domain)
CSRF_TRUSTED_ORIGINS=https://yourusername.pythonanywhere.com
```

**Generate Secret Key:**

```bash
# In Python console
python
>>> from django.core.management.utils import get_random_secret_key
>>> print(get_random_secret_key())
```

### Step 3: Update Settings to Use Environment Variables

```python
# mysite/settings/production.py
import os
from pathlib import Path

# ... other imports ...

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME', 'yourusername$database_name'),
        'USER': os.environ.get('DB_USER', 'yourusername'),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', 'yourusername.mysql.pythonanywhere-services.com'),
        'PORT': os.environ.get('DB_PORT', '3306'),
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
        'CONN_MAX_AGE': 300,  # Connection pooling
    }
}
```

---

## Database Setup

### Step 1: Create MySQL Database

1. Go to **Databases** tab
2. Click **"Initialize MySQL"** (if first time)
3. Set MySQL password (save this securely!)
4. Click **"Create a new database"**
5. Enter database name (e.g., `mysite`)
6. Note the connection details:
   - Host: `username.mysql.pythonanywhere-services.com`
   - Database name: `username$mysite`
   - User: `username`
   - Password: (the one you set)

### Step 2: Install MySQL Client

```bash
# In Bash console with venv activated
pip install mysqlclient

# If mysqlclient fails, use pymysql as alternative
pip install pymysql

# If using pymysql, add to mysite/__init__.py:
# import pymysql
# pymysql.install_as_MySQLdb()
```

### Step 3: Configure Database in Settings

```python
# mysite/settings/production.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME', 'yourusername$mysite'),
        'USER': os.environ.get('DB_USER', 'yourusername'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST', 'yourusername.mysql.pythonanywhere-services.com'),
        'PORT': os.environ.get('DB_PORT', '3306'),
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
        'CONN_MAX_AGE': 300,
    }
}
```

### Step 4: Test Database Connection

```bash
# In Bash console
python manage.py shell

>>> from django.db import connection
>>> connection.ensure_connection()
>>> print("Database connection successful!")
```

### Step 5: Run Migrations

```bash
# In Bash console with venv activated
cd ~/yourproject

# Run migrations
python manage.py migrate

# Create superuser (if needed)
python manage.py createsuperuser

# Load initial data (if any)
python manage.py loaddata initial_data.json
```

### Step 6: Verify Database Setup

```bash
# Check database tables
python manage.py shell

>>> from django.db import connection
>>> cursor = connection.cursor()
>>> cursor.execute("SHOW TABLES")
>>> tables = cursor.fetchall()
>>> print(tables)
```

### Alternative: PostgreSQL Setup (Paid Tiers)

**Step 1: Create PostgreSQL Database**

1. Go to **Databases** tab
2. Click **"Create a PostgreSQL database"** (if available)
3. Set password and note connection details

**Step 2: Install PostgreSQL Client**

```bash
pip install psycopg2-binary
```

**Step 3: Configure Database**

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST', 'username.postgres.pythonanywhere-services.com'),
        'PORT': os.environ.get('DB_PORT', '5432'),
    }
}
```

---

## Web Application Configuration

### Step 1: Create Web App

1. Go to **Web** tab
2. Click **"Add a new web app"**
3. Choose configuration:
   - **Manual configuration** (recommended for existing projects)
   - Or use framework-specific wizard
4. Select Python version (match your project's version)
5. Click **Next**

### Step 2: Configure WSGI File

1. In **Web** tab, find **WSGI configuration file** link
2. Click to open the WSGI file
3. Replace content with:

```python
# /var/www/yourusername_pythonanywhere_com_wsgi.py

import os
import sys

# Add your project directory to the Python path
path = '/home/yourusername/yourproject'
if path not in sys.path:
    sys.path.insert(0, path)

# Add the parent directory to the Python path (if needed)
# parent_path = '/home/yourusername'
# if parent_path not in sys.path:
#     sys.path.insert(0, parent_path)

# Set the Django settings module
os.environ['DJANGO_SETTINGS_MODULE'] = 'mysite.settings.production'

# Optional: Activate virtual environment
activate_this = '/home/yourusername/yourproject/venv/bin/activate_this.py'
if os.path.exists(activate_this):
    with open(activate_this) as file_:
        exec(file_.read(), dict(__file__=activate_this))

# Import Django WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

**Important Notes:**
- Replace `yourusername` with your actual username
- Replace `yourproject` with your actual project directory name
- Replace `mysite.settings.production` with your actual settings path
- If using `virtualenvwrapper`, virtual environment activation may differ

### Step 3: Configure Source Code

In **Web** tab, under **Source code**:
- **Working directory**: `/home/yourusername/yourproject`
- **Virtualenv**: `/home/yourusername/yourproject/venv` (if using venv)
  - OR: Leave empty if using system packages
  - OR: Enter virtualenvwrapper path if using that

### Step 4: Reload Web App

1. Click **Reload** button in Web tab
2. Wait for green checkmark (may take 10-30 seconds)
3. Check for errors in **Error log** link

### Step 5: Test Web App

1. Visit your site: `http://yourusername.pythonanywhere.com`
2. Check if Django admin loads: `http://yourusername.pythonanywhere.com/admin/`
3. Test your application functionality
4. Check error logs if issues occur

---

## Static & Media Files

### Step 1: Collect Static Files

```bash
# In Bash console with venv activated
cd ~/yourproject
python manage.py collectstatic --noinput
```

This will gather all static files into `STATIC_ROOT` directory.

### Step 2: Configure Static Files Mapping

In **Web** tab → **Static files** section:

1. Add mapping for static files:
   - **URL**: `/static/`
   - **Directory**: `/home/yourusername/yourproject/staticfiles/`

2. Add mapping for media files:
   - **URL**: `/media/`
   - **Directory**: `/home/yourusername/yourproject/media/`

**Important:** Media files are served as "static files" on PythonAnywhere.

### Step 3: Create Media Directory

```bash
# In Bash console
cd ~/yourproject
mkdir -p media
chmod 755 media

# Create subdirectories as needed
mkdir -p media/products
mkdir -p media/users
chmod 755 media/products media/users
```

### Step 4: Set Proper Permissions

```bash
# Ensure web server can read files
chmod -R 755 staticfiles/
chmod -R 755 media/

# For uploads, ensure write permissions (use carefully)
# chmod -R 775 media/  # Only if needed for uploads
```

### Step 5: Verify Static Files

1. Visit: `http://yourusername.pythonanywhere.com/static/admin/css/base.css`
2. Should see CSS content (not 404 error)
3. Check browser console for any missing static files
4. Verify media files are accessible (if any exist)

### Step 6: Optimize Static Files (Optional)

**Enable Compression:**

```python
# mysite/settings/production.py

# Use WhiteNoise for static file serving (optional)
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Or use Django's manifest storage
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.ManifestStaticFilesStorage'
```

**Re-collect static files after changes:**

```bash
python manage.py collectstatic --noinput
```

---

## SSL/HTTPS Configuration

### Step 1: Enable HTTPS (Paid Accounts Only)

1. Go to **Web** tab
2. Find **HTTPS** section
3. Click **Enable HTTPS** or **Force HTTPS**
4. SSL certificate is automatically provisioned (Let's Encrypt)
5. Wait for certificate generation (may take a few minutes)

### Step 2: Update Django Settings

```python
# mysite/settings/production.py

# HTTPS Settings
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
```

### Step 3: Update ALLOWED_HOSTS

```python
ALLOWED_HOSTS = [
    'yourusername.pythonanywhere.com',
    'www.yourusername.pythonanywhere.com',  # Include www variant
]
```

### Step 4: Reload Web App

Click **Reload** in Web tab to apply changes.

### Step 5: Verify HTTPS

1. Visit: `https://yourusername.pythonanywhere.com`
2. Check for padlock icon in browser
3. Verify redirect from HTTP to HTTPS
4. Test all functionality over HTTPS

---

## Custom Domain Setup

### Step 1: Purchase Domain (if needed)

Purchase domain from registrar (Namecheap, GoDaddy, etc.)

### Step 2: Configure DNS

**In your domain registrar's DNS settings:**

Add A record:
```
Type: A
Name: @
Value: [PythonAnywhere IP - check Web tab for current IP]
TTL: 3600
```

Add CNAME record for www:
```
Type: CNAME
Name: www
Value: yourusername.pythonanywhere.com
TTL: 3600
```

**Get PythonAnywhere IP:**
- Check **Web** tab for current IP address
- IP may change, but domain will update automatically

### Step 3: Add Domain in PythonAnywhere

1. Go to **Web** tab
2. Find **Domains** section
3. Enter your domain name (e.g., `yourdomain.com`)
4. Click **Add**
5. SSL certificate will be automatically provisioned

### Step 4: Update Django Settings

```python
# mysite/settings/production.py

ALLOWED_HOSTS = [
    'yourdomain.com',
    'www.yourdomain.com',
    'yourusername.pythonanywhere.com',  # Keep original domain
]

CSRF_TRUSTED_ORIGINS = [
    'https://yourdomain.com',
    'https://www.yourdomain.com',
]
```

### Step 5: Update Environment Variables

In **Web** tab → **Environment variables**:
- Update `APP_URL` to use custom domain
- Update `ALLOWED_HOSTS` if using environment variable

### Step 6: Reload and Verify

1. Click **Reload** in Web tab
2. Wait for DNS propagation (can take up to 48 hours, usually < 1 hour)
3. Visit: `https://yourdomain.com`
4. Verify SSL certificate is valid
5. Test all functionality

---

## Deployment Methods

### Method 1: Manual Deployment

**Process:**
1. Make changes locally
2. Commit to Git
3. Push to GitHub/GitLab
4. SSH into PythonAnywhere (or use Files tab)
5. Pull changes: `git pull origin main`
6. Run migrations if needed: `python manage.py migrate`
7. Collect static files: `python manage.py collectstatic --noinput`
8. Reload web app in Web tab

**Pros:**
- Full control over deployment
- Can review changes before deploying
- Easy rollback

**Cons:**
- Manual steps required
- Can be error-prone
- Slower deployment

### Method 2: Git-Based Continuous Deployment

**Step 1: Create Bare Git Repository**

```bash
# In PythonAnywhere Bash console
cd ~
mkdir repos
cd repos
git init --bare yourproject.git
```

**Step 2: Create Post-Receive Hook**

```bash
# Create hook file
nano ~/repos/yourproject.git/hooks/post-receive
```

**Add this content:**

```bash
#!/bin/bash
cd /home/yourusername/yourproject || exit
unset GIT_DIR
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
touch /var/www/yourusername_pythonanywhere_com_wsgi.py
```

**Make executable:**
```bash
chmod +x ~/repos/yourproject.git/hooks/post-receive
```

**Step 3: Add Remote to Local Repository**

```bash
# On your local machine
cd yourproject
git remote add pythonanywhere yourusername@ssh.pythonanywhere.com:repos/yourproject.git
```

**Step 4: Deploy**

```bash
# On your local machine
git push pythonanywhere main
```

**Pros:**
- Automated deployment
- Fast updates
- Version control integrated

**Cons:**
- Requires SSH access (paid tiers)
- More complex setup
- Less control over deployment process

### Method 3: PythonAnywhere API Deployment

**Step 1: Generate API Token**

1. Go to **Account** tab
2. Find **API token** section
3. Generate new token
4. Save token securely

**Step 2: Install PythonAnywhere API**

```bash
pip install pythonanywhere
```

**Step 3: Create Deployment Script**

```python
# deploy.py
from pythonanywhere.api import pythonanywhere

pa = pythonanywhere.PythonAnywhere('yourusername', 'your-api-token')

# Reload web app
pa.reload_webapp('yourusername.pythonanywhere.com')

print("Deployment complete!")
```

**Step 4: Run Deployment Script**

```bash
python deploy.py
```

**Pros:**
- Programmatic control
- Can integrate with CI/CD
- Flexible automation

**Cons:**
- Requires API access
- More setup complexity
- API may have limitations

---

## Post-Deployment Tasks

### Step 1: Verify Deployment

**Checklist:**
- [ ] Site loads correctly
- [ ] All pages accessible
- [ ] Static files loading
- [ ] Media files accessible (if any)
- [ ] Database connections working
- [ ] Admin panel accessible
- [ ] Forms submitting correctly
- [ ] No errors in logs

### Step 2: Test Core Functionality

```bash
# Run Django checks
python manage.py check --deploy

# Test database
python manage.py shell
>>> from django.db import connection
>>> connection.ensure_connection()

# Check static files
python manage.py collectstatic --dry-run
```

### Step 3: Set Up Monitoring

**Error Logging:**
- Check error logs in Web tab
- Set up email alerts (if available)
- Monitor application logs in `logs/` directory

**Performance Monitoring:**
- Monitor CPU usage
- Check disk space usage
- Monitor database performance
- Track response times

### Step 4: Create Backup Strategy

**Database Backup Script:**

```bash
# backup_db.sh
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/yourusername/backups"
mkdir -p $BACKUP_DIR

mysqldump -u yourusername -p'password' yourusername$database_name > $BACKUP_DIR/backup_$DATE.sql

# Keep only last 7 days of backups
find $BACKUP_DIR -name "backup_*.sql" -mtime +7 -delete
```

**Schedule Backup:**

1. Go to **Tasks** tab
2. Create new scheduled task
3. Set command: `bash /home/yourusername/backup_db.sh`
4. Set schedule: Daily at 2 AM

### Step 5: Set Up Scheduled Tasks

**Common Scheduled Tasks:**

1. **Clear Old Sessions:**
   ```bash
   cd /home/yourusername/yourproject && source venv/bin/activate && python manage.py clearsessions
   ```
   Schedule: Daily at 3 AM

2. **Database Backup:**
   ```bash
   /home/yourusername/backup_db.sh
   ```
   Schedule: Daily at 2 AM

3. **Send Reports:**
   ```bash
   cd /home/yourusername/yourproject && source venv/bin/activate && python manage.py send_reports
   ```
   Schedule: Weekly on Monday at 9 AM

---

## Continuous Deployment

### Git Hooks Setup

**Complete Git Hook Configuration:**

```bash
# ~/repos/yourproject.git/hooks/post-receive

#!/bin/bash
set -e

# Configuration
PROJECT_DIR="/home/yourusername/yourproject"
VENV_DIR="$PROJECT_DIR/venv"
WSGI_FILE="/var/www/yourusername_pythonanywhere_com_wsgi.py"

# Change to project directory
cd "$PROJECT_DIR" || exit 1

# Unset GIT_DIR to allow normal git operations
unset GIT_DIR

# Pull latest changes
git fetch origin
git reset --hard origin/main

# Activate virtual environment
source "$VENV_DIR/bin/activate"

# Install/update dependencies
pip install -r requirements.txt --quiet

# Run migrations
python manage.py migrate --noinput

# Collect static files
python manage.py collectstatic --noinput

# Touch WSGI file to trigger reload
touch "$WSGI_FILE"

echo "Deployment completed successfully!"
```

### CI/CD Integration

**GitHub Actions Example:**

```yaml
# .github/workflows/deploy.yml
name: Deploy to PythonAnywhere

on:
  push:
    branches: [ main ]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Deploy to PythonAnywhere
        uses: appleboy/ssh-action@master
        with:
          host: ${{ secrets.PA_HOST }}
          username: ${{ secrets.PA_USERNAME }}
          key: ${{ secrets.PA_SSH_KEY }}
          script: |
            cd /home/${{ secrets.PA_USERNAME }}/yourproject
            git pull origin main
            source venv/bin/activate
            pip install -r requirements.txt
            python manage.py migrate
            python manage.py collectstatic --noinput
            touch /var/www/${{ secrets.PA_USERNAME }}_pythonanywhere_com_wsgi.py
```

---

## Monitoring & Maintenance

### Log Monitoring

**Access Logs:**

1. **Error Logs:**
   - Web tab → Error log link
   - Contains WSGI errors and exceptions

2. **Application Logs:**
   ```bash
   tail -f /home/yourusername/yourproject/logs/django.log
   ```

3. **Server Logs:**
   - Web tab → Server log link
   - Contains web server access logs

### Performance Monitoring

**Check Resource Usage:**

1. **Disk Space:**
   ```bash
   df -h ~
   du -sh ~/yourproject/*
   ```

2. **Database Size:**
   ```bash
   # MySQL
   mysql -u username -p -e "SELECT table_schema AS 'Database', 
   ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)' 
   FROM information_schema.TABLES GROUP BY table_schema;"
   ```

3. **Memory Usage:**
   - Check in Web tab (if available)
   - Monitor process memory in logs

### Regular Maintenance Tasks

**Daily:**
- Monitor error logs
- Check site availability
- Review application logs

**Weekly:**
- Clear old sessions
- Review database size
- Check disk space usage
- Review scheduled task logs

**Monthly:**
- Update dependencies
- Review security updates
- Backup database
- Review and optimize queries
- Clean up old logs

### Update Dependencies

```bash
# Check for updates
pip list --outdated

# Update requirements
pip install --upgrade package-name
pip freeze > requirements.txt.new

# Test updates in staging
# Then update production requirements.txt
```

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: Web App Won't Load

**Symptoms:**
- 500 Internal Server Error
- Blank page
- Connection timeout

**Solutions:**

1. **Check Error Log:**
   - Web tab → Error log
   - Look for specific error messages

2. **Check WSGI Configuration:**
   ```python
   # Verify paths are correct
   # Check virtual environment path
   # Verify settings module path
   ```

3. **Test in Console:**
   ```bash
   python manage.py check --deploy
   python manage.py shell
   ```

4. **Check Environment Variables:**
   - Verify all required variables are set
   - Check for typos in variable names

#### Issue 2: Static Files Not Loading

**Symptoms:**
- CSS/JS files return 404
- Styles not applied
- Images missing

**Solutions:**

1. **Verify Static Files Mapping:**
   - Web tab → Static files
   - Check URL and Directory paths
   - Ensure paths are correct and exist

2. **Re-collect Static Files:**
   ```bash
   python manage.py collectstatic --noinput
   ```

3. **Check File Permissions:**
   ```bash
   chmod -R 755 staticfiles/
   ```

4. **Verify STATIC_ROOT in Settings:**
   ```python
   STATIC_ROOT = BASE_DIR / 'staticfiles'
   ```

#### Issue 3: Database Connection Errors

**Symptoms:**
- "Can't connect to MySQL server"
- Database timeout errors
- Connection refused

**Solutions:**

1. **Verify Database Credentials:**
   - Check Databases tab for correct credentials
   - Verify environment variables are set

2. **Check Database Host:**
   ```python
   # Should be: username.mysql.pythonanywhere-services.com
   # NOT: localhost or 127.0.0.1
   ```

3. **Test Connection:**
   ```bash
   mysql -u username -p -h username.mysql.pythonanywhere-services.com
   ```

4. **Check Database Name Format:**
   ```python
   # Must be: username$database_name
   # NOT: database_name
   ```

#### Issue 4: Migration Errors

**Symptoms:**
- Migration fails
- Table already exists errors
- Foreign key constraint errors

**Solutions:**

1. **Check Migration Status:**
   ```bash
   python manage.py showmigrations
   ```

2. **Fake Migration (if needed):**
   ```bash
   python manage.py migrate --fake app_name migration_name
   ```

3. **Reset Migrations (development only):**
   ```bash
   # Delete migration files
   # Recreate: python manage.py makemigrations
   ```

4. **Manual Database Fix:**
   - Use phpMyAdmin to inspect database
   - Fix data inconsistencies
   - Re-run migrations

#### Issue 5: Media Files Not Uploading

**Symptoms:**
- Upload fails silently
- Permission denied errors
- Files not appearing

**Solutions:**

1. **Check Directory Permissions:**
   ```bash
   chmod 755 media/
   chmod 775 media/upload_directory/  # If needed for uploads
   ```

2. **Verify MEDIA_ROOT:**
   ```python
   MEDIA_ROOT = BASE_DIR / 'media'
   ```

3. **Check Static Files Mapping:**
   - Web tab → Static files
   - Ensure /media/ URL is mapped correctly

4. **Test Upload in Django Shell:**
   ```python
   from django.core.files.uploadedfile import SimpleUploadedFile
   # Test file upload
   ```

#### Issue 6: SSL/HTTPS Issues

**Symptoms:**
- SSL certificate errors
- Mixed content warnings
- Redirect loops

**Solutions:**

1. **Verify SSL Certificate:**
   - Web tab → HTTPS section
   - Ensure certificate is active
   - Wait for certificate generation

2. **Check Django Settings:**
   ```python
   # Only enable if HTTPS is actually available
   SECURE_SSL_REDIRECT = True  # Only if HTTPS enabled
   ```

3. **Update ALLOWED_HOSTS:**
   ```python
   ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']
   ```

4. **Check Mixed Content:**
   - Ensure all resources use HTTPS URLs
   - Update hardcoded HTTP URLs

---

## Advanced Deployment Scenarios

### Multiple Environments

**Development/Staging/Production Setup:**

```python
# mysite/settings/__init__.py
import os

ENVIRONMENT = os.environ.get('ENVIRONMENT', 'development')

if ENVIRONMENT == 'production':
    from .production import *
elif ENVIRONMENT == 'staging':
    from .staging import *
else:
    from .development import *
```

**Set Environment Variable:**
- Web tab → Environment variables
- Add: `ENVIRONMENT=production`

### ASGI Applications (Django Channels)

**Note:** ASGI support is experimental on PythonAnywhere

**Configuration:**

1. Install dependencies:
   ```bash
   pip install channels daphne
   ```

2. Configure ASGI:
   ```python
   # mysite/asgi.py
   import os
   from django.core.asgi import get_asgi_application
   
   os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings.production')
   django_asgi_app = get_asgi_application()
   
   from channels.routing import ProtocolTypeRouter, URLRouter
   from channels.auth import AuthMiddlewareStack
   import your_app.routing
   
   application = ProtocolTypeRouter({
       "http": django_asgi_app,
       "websocket": AuthMiddlewareStack(
           URLRouter(your_app.routing.websocket_urlpatterns)
       ),
   })
   ```

3. Run as Always-On Task:
   ```bash
   daphne -b 0.0.0.0 -p 8000 mysite.asgi:application
   ```

### Background Job Processing (Celery)

**Setup:**

1. Install Celery:
   ```bash
   pip install celery redis
   ```

2. Configure Celery:
   ```python
   # mysite/celery.py
   import os
   from celery import Celery
   
   os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mysite.settings.production')
   
   app = Celery('mysite')
   app.config_from_object('django.conf:settings', namespace='CELERY')
   app.autodiscover_tasks()
   ```

3. Run Celery Worker as Always-On Task:
   ```bash
   cd /home/username/project && source venv/bin/activate && celery -A mysite worker -l info
   ```

**Note:** Requires external Redis instance (not provided by PythonAnywhere)

### Multiple Web Apps

**Scenario:** Deploy multiple Django projects

**Steps:**

1. Create separate web apps for each project
2. Each web app has its own WSGI file
3. Configure different domains/subdomains
4. Isolate virtual environments
5. Use separate databases if needed

**Configuration Example:**

```
Web App 1: api.yourdomain.com
- WSGI: /var/www/username_api_pythonanywhere_com_wsgi.py
- Directory: /home/username/api_project

Web App 2: admin.yourdomain.com
- WSGI: /var/www/username_admin_pythonanywhere_com_wsgi.py
- Directory: /home/username/admin_project
```

---

## Conclusion

Deploying to PythonAnywhere is a straightforward process when following these steps systematically. The platform's managed infrastructure eliminates much of the complexity associated with traditional server deployment, allowing you to focus on your application code.

Remember to:
- Test thoroughly before going live
- Monitor logs and performance regularly
- Keep dependencies updated
- Implement backup strategies
- Follow security best practices

For additional help, refer to:
- PythonAnywhere Help: https://help.pythonanywhere.com/
- Django Deployment Checklist: https://docs.djangoproject.com/en/stable/howto/deployment/checklist/
- PythonAnywhere Blog: https://blog.pythonanywhere.com/

---

**Document Version:** 1.0  
**Last Updated:** 2024  
**Maintained By:** Django Ecommerce Project Team

