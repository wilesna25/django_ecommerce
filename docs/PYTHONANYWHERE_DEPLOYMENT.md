# PythonAnywhere Deployment Guide

## Table of Contents
1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Step-by-Step Deployment](#step-by-step-deployment)
4. [Image Upload Configuration](#image-upload-configuration)
5. [Media Files Setup](#media-files-setup)
6. [Database Configuration](#database-configuration)
7. [Static Files Configuration](#static-files-configuration)
8. [Troubleshooting](#troubleshooting)
9. [Best Practices](#best-practices)

---

## Overview

This guide provides step-by-step instructions for deploying the Django NiceCommerce application with image upload functionality to PythonAnywhere.

### PythonAnywhere Architecture

```
┌─────────────────────────────────────────────────────────┐
│              PythonAnywhere Platform                     │
│                                                          │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Web App (WSGI Configuration)                       │ │
│  │  - Handles HTTP requests                           │ │
│  │  - Routes to Django application                   │ │
│  └────────────────────────────────────────────────────┘ │
│                        │                                  │
│                        ▼                                  │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Django Application                                 │ │
│  │  - Your codebase                                   │ │
│  │  - Settings configured for PA                      │ │
│  └────────────────────────────────────────────────────┘ │
│                        │                                  │
│        ┌───────────────┼───────────────┐                 │
│        ▼               ▼               ▼                 │
│  ┌─────────┐   ┌──────────┐   ┌──────────────┐          │
│  │ MySQL    │   │ Files    │   │ Static Files │          │
│  │ Database │   │ Storage  │   │ (CDN)       │          │
│  └─────────┘   └──────────┘   └──────────────┘          │
└─────────────────────────────────────────────────────────┘
```

---

## Prerequisites

### 1. PythonAnywhere Account
- Free account: Limited features
- Hacker account ($5/month): Recommended for development
- Web Developer account ($12/month): Recommended for production

### 2. Required Information
- PythonAnywhere username
- Database credentials (provided by PA)
- Domain name (yourusername.pythonanywhere.com)

### 3. Local Preparation
- Codebase ready and tested
- All dependencies listed in `requirements.txt`
- Database migrations ready
- Static files collected

---

## Step-by-Step Deployment

### Step 1: Upload Your Code

#### Option A: Using Git (Recommended)

```bash
# On PythonAnywhere Bash Console
cd ~
git clone https://github.com/yourusername/django_nicecommerce.git
cd django_nicecommerce
```

#### Option B: Using Files Tab

1. Go to **Files** tab in PythonAnywhere dashboard
2. Navigate to `/home/yourusername/`
3. Upload your project files (or use zip upload)

**Directory Structure:**
```
/home/yourusername/
└── django_nicecommerce/
    ├── manage.py
    ├── requirements.txt
    ├── nicecommerce/
    ├── products/
    ├── admin_panel/
    └── ...
```

### Step 2: Set Up Virtual Environment

```bash
# In PythonAnywhere Bash Console
cd ~/django_nicecommerce

# Create virtual environment
python3.10 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

**Important:** Note the Python version (3.10 recommended for PythonAnywhere)

### Step 3: Configure Database

#### 3.1 Create MySQL Database

1. Go to **Databases** tab
2. Click **Create a new database**
3. Note the database name and credentials:
   - Database name: `yourusername$nicecommerce`
   - Username: `yourusername`
   - Password: (shown once, save it!)

#### 3.2 Update Settings

Edit `nicecommerce/settings/production.py`:

```python
# Database configuration for PythonAnywhere
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'yourusername$nicecommerce',
        'USER': 'yourusername',
        'PASSWORD': 'your_database_password',
        'HOST': 'yourusername.mysql.pythonanywhere-services.com',
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        }
    }
}
```

**Security Note:** Use environment variables for sensitive data:

```python
import os

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME', 'yourusername$nicecommerce'),
        'USER': os.environ.get('DB_USER', 'yourusername'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST', 'yourusername.mysql.pythonanywhere-services.com'),
        'PORT': '3306',
    }
}
```

Set environment variables in **Web** tab → **Environment variables**

### Step 4: Run Migrations

```bash
# In Bash Console (with venv activated)
cd ~/django_nicecommerce
source venv/bin/activate

# Run migrations
python manage.py migrate

# Create superuser (if needed)
python manage.py createsuperuser
```

### Step 5: Configure Static Files

#### 5.1 Collect Static Files

```bash
# In Bash Console
python manage.py collectstatic --noinput
```

#### 5.2 Configure Static Files Mapping

In **Web** tab → **Static files**:

```
URL: /static/
Directory: /home/yourusername/django_nicecommerce/staticfiles/
```

#### 5.3 Configure Media Files (IMPORTANT for Image Upload)

In **Web** tab → **Static files**:

```
URL: /media/
Directory: /home/yourusername/django_nicecommerce/media/
```

**Note:** Media files are served as "static files" on PythonAnywhere

### Step 6: Configure WSGI File

#### 6.1 Edit WSGI Configuration

Go to **Web** tab → Click **WSGI configuration file**

Replace with:

```python
import os
import sys

# Add your project directory to the path
path = '/home/yourusername/django_nicecommerce'
if path not in sys.path:
    sys.path.insert(0, path)

# Set the Django settings module
os.environ['DJANGO_SETTINGS_MODULE'] = 'nicecommerce.settings.production'

# Activate virtual environment
activate_this = '/home/yourusername/django_nicecommerce/venv/bin/activate_this.py'
with open(activate_this) as file_:
    exec(file_.read(), dict(__file__=activate_this))

# Import Django WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

#### 6.2 Update Settings for Production

Edit `nicecommerce/settings/production.py`:

```python
import os
from .base import *

# Security settings
DEBUG = False
ALLOWED_HOSTS = ['yourusername.pythonanywhere.com']

# Static files
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATIC_URL = '/static/'

# Media files (for image uploads)
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = '/media/'

# Database (configured in Step 3)
# ...

# Session and CSRF
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CSRF_TRUSTED_ORIGINS = ['https://yourusername.pythonanywhere.com']

# Email Configuration (SMTP - no cloud dependencies)
# The application uses Django's built-in SMTP backend by default
# Configure your SMTP provider in environment variables (see Step 7.1)
```

### Step 7: Configure Email (SMTP)

#### 7.1 Set Email Environment Variables

In **Web** tab → **Environment variables**, add:

```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
DEFAULT_FROM_EMAIL=noreply@nicecommerce.com
```

**Popular SMTP Providers:**

- **Gmail:** `smtp.gmail.com:587` (requires App Password)
- **SendGrid:** `smtp.sendgrid.net:587` (USER: `apikey`, PASSWORD: your API key)
- **Mailgun:** `smtp.mailgun.org:587`
- **Outlook:** `smtp.office365.com:587`

**Note:** The application uses SMTP by default (no AWS SES dependency). This works with any SMTP provider and is fully compatible with PythonAnywhere.

### Step 8: Reload Web App

1. Go to **Web** tab
2. Click **Reload yourusername.pythonanywhere.com**
3. Wait for reload to complete

### Step 9: Test Your Application

1. Visit `https://yourusername.pythonanywhere.com`
2. Test admin panel login
3. Test image upload in Quick Add Product form

---

## Image Upload Configuration

### Critical Settings for Image Upload

#### 1. Media Files Directory

Ensure `MEDIA_ROOT` is set correctly:

```python
# nicecommerce/settings/production.py
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
```

Create the directory if it doesn't exist:

```bash
mkdir -p ~/django_nicecommerce/media/products
```

#### 2. File Upload Size Limits

PythonAnywhere has default limits. Update if needed:

```python
# nicecommerce/settings/production.py

# Maximum upload size (10MB for images)
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
```

#### 3. Static Files Mapping for Media

In **Web** tab → **Static files**, add:

```
URL: /media/
Directory: /home/yourusername/django_nicecommerce/media/
```

**Important:** Media files must be mapped as static files on PythonAnywhere

#### 4. Permissions

Ensure proper file permissions:

```bash
# In Bash Console
chmod 755 ~/django_nicecommerce/media
chmod 755 ~/django_nicecommerce/media/products
```

### Image Processing Dependencies

Ensure Pillow is installed:

```bash
# In Bash Console (with venv activated)
pip install Pillow
```

Verify installation:

```bash
python -c "from PIL import Image; print('Pillow installed successfully')"
```

---

## Media Files Setup

### Directory Structure

```
/home/yourusername/django_nicecommerce/
├── media/
│   └── products/
│       ├── product-slug_1.jpg
│       ├── product-slug_2.jpg
│       └── ...
├── staticfiles/
└── ...
```

### Creating Required Directories

```bash
# In Bash Console
cd ~/django_nicecommerce
mkdir -p media/products
mkdir -p staticfiles
```

### File Permissions

```bash
# Make directories writable
chmod 755 media
chmod 755 media/products

# If you need to write files programmatically
chmod 777 media/products  # Use with caution
```

**Better approach:** Ensure the web app user has write permissions:

```bash
# Check current user
whoami

# Set ownership (if needed)
chown -R yourusername:yourusername media/
```

---

## Database Configuration

### MySQL Configuration

#### Connection Settings

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'yourusername$nicecommerce',
        'USER': 'yourusername',
        'PASSWORD': 'your_password',
        'HOST': 'yourusername.mysql.pythonanywhere-services.com',
        'PORT': '3306',
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
            'isolation_level': 'read committed',
        }
    }
}
```

#### Install MySQL Client

```bash
# In Bash Console
pip install mysqlclient
# OR
pip install pymysql

# If using pymysql, add to settings:
# import pymysql
# pymysql.install_as_MySQLdb()
```

### Database Migrations

```bash
# Run migrations
python manage.py migrate

# Create initial data (if needed)
python manage.py loaddata initial_data.json
```

---

## Static Files Configuration

### Collect Static Files

```bash
# In Bash Console (with venv activated)
python manage.py collectstatic --noinput
```

### Static Files Mapping

In **Web** tab → **Static files**, configure:

```
URL: /static/
Directory: /home/yourusername/django_nicecommerce/staticfiles/

URL: /media/
Directory: /home/yourusername/django_nicecommerce/media/
```

### WhiteNoise Configuration (Optional)

If using WhiteNoise for static files:

```python
# nicecommerce/settings/production.py
MIDDLEWARE = [
    # ...
    'whitenoise.middleware.WhiteNoiseMiddleware',
    # ...
]

STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```

---

## Troubleshooting

### Issue 1: Image Upload Fails

**Symptoms:** 
- 500 error on image upload
- Images not saving

**Solutions:**

1. **Check MEDIA_ROOT permissions:**
```bash
ls -la ~/django_nicecommerce/media
chmod 755 ~/django_nicecommerce/media/products
```

2. **Verify static files mapping:**
   - Go to **Web** tab → **Static files**
   - Ensure `/media/` is mapped correctly

3. **Check file size limits:**
   - Verify `DATA_UPLOAD_MAX_MEMORY_SIZE` in settings
   - PythonAnywhere free accounts have 512MB disk space limit

4. **Check logs:**
   - Go to **Web** tab → **Error log**
   - Look for permission or file system errors

### Issue 2: Images Not Displaying

**Symptoms:**
- Images upload but don't display
- 404 errors for image URLs

**Solutions:**

1. **Verify static files mapping:**
   - URL: `/media/`
   - Directory: `/home/yourusername/django_nicecommerce/media/`

2. **Check MEDIA_URL setting:**
```python
MEDIA_URL = '/media/'
```

3. **Reload web app:**
   - Go to **Web** tab → Click **Reload**

### Issue 3: Database Connection Error

**Symptoms:**
- `OperationalError: (2003, "Can't connect to MySQL server")`

**Solutions:**

1. **Verify database credentials:**
   - Check **Databases** tab for correct credentials

2. **Test connection:**
```bash
mysql -h yourusername.mysql.pythonanywhere-services.com \
      -u yourusername \
      -p yourusername$nicecommerce
```

3. **Check database name format:**
   - Must be: `yourusername$database_name`

### Issue 4: Pillow Not Working

**Symptoms:**
- Image optimization fails
- `ImportError: No module named 'PIL'`

**Solutions:**

1. **Install Pillow in virtual environment:**
```bash
source venv/bin/activate
pip install Pillow
```

2. **Verify installation:**
```bash
python -c "from PIL import Image; print('OK')"
```

3. **Reload web app** after installing

### Issue 5: CSRF Token Errors

**Symptoms:**
- 403 Forbidden on form submission

**Solutions:**

1. **Update CSRF_TRUSTED_ORIGINS:**
```python
CSRF_TRUSTED_ORIGINS = ['https://yourusername.pythonanywhere.com']
```

2. **Check HTTPS:**
   - PythonAnywhere uses HTTPS by default
   - Ensure `SESSION_COOKIE_SECURE = True`

### Debug Checklist

```
□ Virtual environment activated
□ All dependencies installed (pip install -r requirements.txt)
□ Database configured correctly
□ Migrations run (python manage.py migrate)
□ Static files collected (python manage.py collectstatic)
□ Media directory exists and is writable
□ Static files mapping configured (/static/ and /media/)
□ WSGI file configured correctly
□ Settings file uses production settings
□ ALLOWED_HOSTS includes your domain
□ CSRF_TRUSTED_ORIGINS configured
□ Web app reloaded
```

---

## Best Practices

### 1. Security

✅ **Use Environment Variables**
```python
# Store sensitive data in environment variables
# Set in Web tab → Environment variables
SECRET_KEY = os.environ.get('SECRET_KEY')
DB_PASSWORD = os.environ.get('DB_PASSWORD')
```

✅ **Enable HTTPS**
```python
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
```

✅ **Restrict ALLOWED_HOSTS**
```python
ALLOWED_HOSTS = ['yourusername.pythonanywhere.com']
```

### 2. Performance

✅ **Use Database Indexes**
- Ensure frequently queried fields are indexed

✅ **Optimize Images**
- Images are automatically optimized (max 1200px, quality 85)
- Consider CDN for production

✅ **Enable Caching** (if needed)
```python
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}
```

### 3. Monitoring

✅ **Check Error Logs Regularly**
- Go to **Web** tab → **Error log**

✅ **Monitor Disk Usage**
- Free accounts: 512MB limit
- Check: `du -sh ~/django_nicecommerce`

✅ **Database Usage**
- Check in **Databases** tab

### 4. Backup Strategy

✅ **Backup Database**
```bash
# In Bash Console
mysqldump -h yourusername.mysql.pythonanywhere-services.com \
          -u yourusername \
          -p yourusername$nicecommerce > backup.sql
```

✅ **Backup Media Files**
```bash
# Download media directory
# Use Files tab or SCP
```

✅ **Version Control**
- Keep code in Git
- Push to GitHub/GitLab regularly

### 5. Maintenance

✅ **Regular Updates**
```bash
# Update dependencies
pip install --upgrade -r requirements.txt

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Reload web app
```

✅ **Clean Up**
- Remove old/unused images periodically
- Clean up log files
- Optimize database tables

---

## Quick Reference

### Important Paths

```
Project Root:     /home/yourusername/django_nicecommerce/
Virtual Env:      /home/yourusername/django_nicecommerce/venv/
Static Files:     /home/yourusername/django_nicecommerce/staticfiles/
Media Files:      /home/yourusername/django_nicecommerce/media/
WSGI File:        /var/www/yourusername_pythonanywhere_com_wsgi.py
```

### Common Commands

```bash
# Activate virtual environment
source ~/django_nicecommerce/venv/bin/activate

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Create superuser
python manage.py createsuperuser

# Run Django shell
python manage.py shell

# Check disk usage
du -sh ~/django_nicecommerce
```

### PythonAnywhere Dashboard Links

- **Web App:** https://www.pythonanywhere.com/web_apps/
- **Files:** https://www.pythonanywhere.com/files/
- **Databases:** https://www.pythonanywhere.com/databases/
- **Tasks:** https://www.pythonanywhere.com/tasks/
- **Consoles:** https://www.pythonanywhere.com/consoles/

---

## Summary

This guide covers:

1. ✅ **Code Upload** - Git or Files tab
2. ✅ **Virtual Environment** - Python 3.10 venv
3. ✅ **Database Setup** - MySQL configuration
4. ✅ **Static/Media Files** - Collection and mapping
5. ✅ **WSGI Configuration** - Web app setup
6. ✅ **Image Upload** - Media files configuration
7. ✅ **Troubleshooting** - Common issues and solutions
8. ✅ **Best Practices** - Security, performance, monitoring

Your Django application with image upload functionality should now be running on PythonAnywhere!

For additional help:
- PythonAnywhere Documentation: https://help.pythonanywhere.com/
- Django Documentation: https://docs.djangoproject.com/
- Support: support@pythonanywhere.com

