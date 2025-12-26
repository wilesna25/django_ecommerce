# Local Deployment Guide - Django NiceCommerce

This guide provides step-by-step instructions for deploying the Django NiceCommerce application locally on your development machine.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Initial Setup](#initial-setup)
3. [Database Setup](#database-setup)
4. [Environment Configuration](#environment-configuration)
5. [Install Dependencies](#install-dependencies)
6. [Database Migrations](#database-migrations)
7. [Create Superuser](#create-superuser)
8. [Run the Development Server](#run-the-development-server)
9. [Optional Services Setup](#optional-services-setup)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

Before you begin, ensure you have the following installed on your system:

### Required Software

- **Python 3.10 or higher** 
  - Check your version: `python --version` or `python3 --version`
  - Download from [python.org](https://www.python.org/downloads/) if needed

- **MySQL 8.0 or higher** (or MariaDB 10.5+)
  - Download from [mysql.com](https://dev.mysql.com/downloads/mysql/) or [mariadb.org](https://mariadb.org/download/)
  - Or use Docker (see [Database Setup with Docker](#database-setup-with-docker))

- **Git** (for cloning the repository)
  - Download from [git-scm.com](https://git-scm.com/downloads)

### Optional Software

- **Docker Desktop** (recommended for easier database setup)
  - Download from [docker.com](https://www.docker.com/products/docker-desktop/)
  
- **Redis** (optional, not required - project uses Django's built-in cache)
  - Only needed if you want to use Redis specifically
  - Download from [redis.io](https://redis.io/download/) if needed
  - Or use Docker (recommended)

---

## Initial Setup

### 1. Clone the Repository

If you haven't already cloned the repository:

```bash
git clone <repository-url>
cd nicecommerce
```

### 2. Navigate to Django Project Directory

```bash
cd django_nicecommerce
```

### 3. Create a Virtual Environment

**On Windows:**
```powershell
python -m venv venv
venv\Scripts\activate
```

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt, indicating the virtual environment is active.

> **Note:** Always activate the virtual environment before working on the project.

---

## Database Setup

You have two options for setting up MySQL: using Docker (recommended) or installing it locally.

### Option A: Database Setup with Docker (Recommended)

This is the easiest method and ensures consistent database configuration across different machines.

1. **Start MySQL and Redis using Docker Compose:**

```bash
# Make sure you're in the django_nicecommerce directory
docker-compose up -d
```

This will start:
- MySQL 8.0 on port `3306`
- Redis 7 on port `6379` (optional - project works without it)

2. **Verify containers are running:**

```bash
docker-compose ps
```

You should see `db` service with status "Up". Redis is optional and only needed if you want to use it.

3. **Database credentials (from docker-compose.yml):**
- **Username:** `nicecommerce`
- **Password:** `nicecommerce`
- **Database:** `nicecommerce`
- **Host:** `localhost`
- **Port:** `3306`

The database will persist in a Docker volume, so your data won't be lost when you stop the containers.

### Option B: Local MySQL Installation

If you prefer to install MySQL locally:

1. **Install MySQL** (if not already installed)
   - Windows: Download from [mysql.com](https://dev.mysql.com/downloads/installer/)
   - macOS: `brew install mysql` or download installer
   - Linux: `sudo apt-get install mysql-server` (Ubuntu/Debian) or `sudo yum install mysql-server` (CentOS/RHEL)

2. **Start MySQL service:**

```bash
# Windows: Start MySQL service from Services
# macOS: brew services start mysql
# Linux: sudo systemctl start mysql
```

3. **Create database and user:**

```bash
# Connect to MySQL as root
mysql -u root -p

# In MySQL shell, run:
CREATE DATABASE nicecommerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'nicecommerce'@'localhost' IDENTIFIED BY 'nicecommerce';
GRANT ALL PRIVILEGES ON nicecommerce.* TO 'nicecommerce'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

4. **Update DATABASE_URL in .env** (see Environment Configuration section below)

---

## Environment Configuration

### 1. Create Environment File

Create a `.env` file in the `django_nicecommerce` directory. You can create it manually or use a text editor.

**On Windows:**
```powershell
# Create a new file named .env in the django_nicecommerce directory
New-Item -Path .env -ItemType File
```

**On macOS/Linux:**
```bash
touch .env
```

### 2. Configure Environment Variables

Edit the `.env` file and add the following variables with appropriate values:

```bash
# Django Configuration
SECRET_KEY=_u+5ETEN*bvsQc3u0idCQ&)zibz3N5w%e2X15l6HSA3_0pqY#_
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0

# Database Configuration
# For Docker setup (default):
DATABASE_URL=mysql://nicecommerce:nicecommerce@localhost:3306/nicecommerce

# For local MySQL (if different credentials):
# DATABASE_URL=mysql://username:password@localhost:3306/nicecommerce

# Redis Configuration (optional - not required)
# Project uses Django's built-in cache by default (LocMemCache or DatabaseCache)
# Only set this if you want to use Redis specifically
# REDIS_URL=redis://localhost:6379/1

# Email Configuration
# For development (emails printed to console):
# EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend

# For production (SMTP - see email service configurations below):
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
DEFAULT_FROM_EMAIL=noreply@nicecommerce.com

# Application URL
APP_URL=http://localhost:8000

# Optional: Payment Integration (MercadoPago)
# MERCADOPAGO_ACCESS_TOKEN=your_mercadopago_access_token
# MERCADOPAGO_WEBHOOK_SECRET=your_webhook_secret

# Optional: Google AI (Gemini) for AI Chat
# GEMINI_API_KEY=your_gemini_api_key

# Optional: Google Cloud Storage (for production media files)
# GS_BUCKET_NAME=your_bucket_name
# GS_PROJECT_ID=your_project_id
```

> **Note:** The root `env.example` file contains variables for the Next.js frontend. The Django app uses different environment variables. Make sure you're creating the `.env` file in the `django_nicecommerce` directory with the Django-specific variables listed above.

### 3. Generate SECRET_KEY

Generate a secure secret key for Django:

**On Windows PowerShell:**
```powershell
[Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes(-join ((48..57) + (65..90) + (97..122) | Get-Random -Count 50 | ForEach-Object {[char]$_})))
```

**On macOS/Linux:**
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Or use an online generator: https://djecrety.ir/

Copy the generated key and paste it as the value for `SECRET_KEY` in your `.env` file.

---

### 4. Configure Email Backend

Django supports multiple email backends. Choose the one that fits your needs:

#### Option A: Console Backend (Development Only)
For development, emails are printed to the console instead of being sent:

```bash
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

#### Option B: SMTP Backend (Production)
For production, configure SMTP with your email service provider. Add these to your `.env` file:

**Gmail (Google Workspace)**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password  # Use App Password, not regular password
DEFAULT_FROM_EMAIL=noreply@nicecommerce.com
```

> **Note for Gmail:** You need to enable "App Passwords" in your Google Account settings. Regular passwords won't work.

**Outlook / Microsoft 365**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.office365.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@outlook.com
EMAIL_HOST_PASSWORD=your_password
DEFAULT_FROM_EMAIL=noreply@nicecommerce.com
```

**SendGrid**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your_sendgrid_api_key
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

**Mailgun**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.mailgun.org
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=postmaster@yourdomain.mailgun.org
EMAIL_HOST_PASSWORD=your_mailgun_password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

**Amazon SES (Simple Email Service)**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=email-smtp.us-east-1.amazonaws.com  # Change region as needed
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_ses_smtp_username
EMAIL_HOST_PASSWORD=your_ses_smtp_password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

**Custom SMTP Server**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=your-smtp-server.com
EMAIL_PORT=587  # or 465 for SSL
EMAIL_USE_TLS=True  # Use False if using SSL on port 465
EMAIL_USE_SSL=False  # Set to True if using port 465
EMAIL_HOST_USER=your_username
EMAIL_HOST_PASSWORD=your_password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

**Self-Hosted Mail Server**
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=mail.yourdomain.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@yourdomain.com
EMAIL_HOST_PASSWORD=your_password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

#### Option C: File Backend (Testing)
For testing, emails are saved to files:

```bash
EMAIL_BACKEND=django.core.mail.backends.filebased.EmailBackend
EMAIL_FILE_PATH=/path/to/app-messages  # Directory where emails will be saved
```

#### Email Configuration Tips:

1. **Security**: Never commit your `.env` file with real credentials to version control
2. **App Passwords**: For Gmail and some providers, you need to generate app-specific passwords
3. **Ports**: 
   - Port 587: TLS (recommended)
   - Port 465: SSL (set `EMAIL_USE_SSL=True` and `EMAIL_USE_TLS=False`)
   - Port 25: Usually blocked by ISPs
4. **Testing**: Use console backend during development to avoid sending real emails
5. **DEFAULT_FROM_EMAIL**: Should match your domain for better deliverability

---

## Install Dependencies

### 1. Upgrade pip (recommended)

```bash
python -m pip install --upgrade pip
```

### 2. Install Production Dependencies

```bash
pip install -r requirements.txt
```

### 3. Install Development Dependencies (Optional)

If you plan to develop or run tests:

```bash
pip install -r requirements-dev.txt
```

This will install additional packages for testing, code quality, and development tools.

---

## Database Migrations

### 1. Create Migration Files

```bash
python manage.py makemigrations
```

This scans all installed apps and creates migration files for any model changes.

### 2. Apply Migrations

```bash
python manage.py migrate
```

This applies all pending migrations to create the database schema.

You should see output like:
```
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, sessions, accounts, products, cart, orders, payments, ...
Running migrations:
  Applying contenttypes.0001_initial... OK
  Applying accounts.0001_initial... OK
  ...
```

### 3. Verify Database Tables

You can verify that tables were created by connecting to MySQL:

```bash
# Using Docker
docker-compose exec db mysql -u nicecommerce -pnicecommerce nicecommerce -e "SHOW TABLES;"

# Or using local MySQL
mysql -u nicecommerce -pnicecommerce nicecommerce -e "SHOW TABLES;"
```

---

## Create Superuser

Create an admin user to access the Django admin panel:

```bash
python manage.py createsuperuser
```

Follow the prompts to enter:
- Username (or email, depending on your User model)
- Email address
- Password

Example:
```
Username: admin
Email address: admin@example.com
Password: ********
Password (again): ********
Superuser created successfully.
```

---

## Run the Development Server

### 1. Start the Server

```bash
python manage.py runserver
```

By default, the server will run on `http://127.0.0.1:8000/`

To run on a specific port:

```bash
python manage.py runserver 8080
```

To allow access from other devices on your network:

```bash
python manage.py runserver 0.0.0.0:8000
```

### 2. Access the Application

Open your web browser and navigate to:

- **Home Page:** http://localhost:8000/
- **Admin Panel:** http://localhost:8000/admin/
- **Django Debug Toolbar:** Available on pages when DEBUG=True

### 3. Stop the Server

Press `Ctrl+C` in the terminal to stop the development server.

---

## Optional Services Setup

### Redis (Optional - Not Required)

**Note**: This project now uses Django's built-in cache framework (LocMemCache or DatabaseCache) instead of Redis. Redis is **optional** and only needed if you specifically want to use it.

If you want to use Redis for caching (optional):

1. **Using Docker** (easiest):
   ```bash
   docker-compose up -d redis
   ```

2. **Verify Redis is running:**
   ```bash
   # Using Docker
   docker-compose exec redis redis-cli ping
   # Should return: PONG
   ```

3. **Update settings** - To use Redis, update `settings/base.py`:
   ```python
   CACHES = {
       'default': {
           'BACKEND': 'django.core.cache.backends.redis.RedisCache',
           'LOCATION': env('REDIS_URL', default='redis://localhost:6379/1'),
           'KEY_PREFIX': 'nicecommerce',
           'TIMEOUT': 300,
       }
   }
   ```

**Default Configuration**: The project uses Django's built-in cache backends:
- **Development**: LocMemCache (in-memory, fast)
- **Production**: LocMemCache or DatabaseCache (configurable)

For more information, see `CACHING_AND_RATE_LIMITING.md`.

### Static Files Collection

For production or to test static file serving:

```bash
python manage.py collectstatic
```

This collects all static files from apps into the `staticfiles` directory.

---

## Verify Installation

### 1. Check Django Version

```bash
python manage.py version
```

Should show: `5.0` or higher

### 2. Check Installed Apps

```bash
python manage.py check
```

This validates your project configuration and should show: `System check identified no issues (0 silenced).`

### 3. List Available Commands

```bash
python manage.py help
```

### 4. Access Admin Panel

1. Navigate to: http://localhost:8000/admin/
2. Login with the superuser credentials you created
3. You should see the Django admin interface

---

## Common Development Workflow

### Daily Development

1. **Activate virtual environment:**
   ```bash
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

2. **Start services (if using Docker):**
   ```bash
   docker-compose up -d
   ```

3. **Run migrations (if needed):**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

4. **Start development server:**
   ```bash
   python manage.py runserver
   ```

### Making Model Changes

When you modify models:

1. Create migrations:
   ```bash
   python manage.py makemigrations
   ```

2. Apply migrations:
   ```bash
   python manage.py migrate
   ```

### Loading Initial Data

If you have fixtures or seed data:

```bash
python manage.py loaddata fixtures/initial_data.json
```

---

## Troubleshooting

### Database Connection Errors

**Error:** `django.db.utils.OperationalError: (2003, "Can't connect to MySQL server")`

**Solutions:**
1. Verify MySQL is running:
   ```bash
   # Docker
   docker-compose ps
   
   # Local
   # Windows: Check Services or Task Manager
   # macOS: brew services list
   # Linux: sudo systemctl status mysql
   ```

2. Check database credentials in `.env` file

3. Verify DATABASE_URL format:
   ```
   mysql://username:password@host:port/database
   ```

4. Try connecting manually:
   ```bash
   # Docker
   docker-compose exec db mysql -u nicecommerce -pnicecommerce nicecommerce
   
   # Local
   mysql -u nicecommerce -pnicecommerce nicecommerce
   ```

### Migration Errors

**Error:** `django.db.migrations.exceptions.InconsistentMigrationHistory`

**Solution:**
```bash
# If you're starting fresh, you can reset migrations (WARNING: Deletes all data)
python manage.py migrate --fake-initial
```

Or drop and recreate the MySQL database:
```bash
# Docker
docker-compose down -v  # WARNING: Deletes all data
docker-compose up -d
python manage.py migrate
```

### Port Already in Use

**Error:** `Error: That port is already in use.`

**Solution:**
```bash
# Use a different port
python manage.py runserver 8001

# Or find and kill the process using port 8000
# Windows:
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# macOS/Linux:
lsof -ti:8000 | xargs kill -9
```

### Import Errors

**Error:** `ModuleNotFoundError: No module named '...'`

**Solution:**
1. Ensure virtual environment is activated
2. Verify dependencies are installed:
   ```bash
   pip list
   ```
3. Reinstall requirements:
   ```bash
   pip install -r requirements.txt
   ```

### Static Files Not Loading

**Solution:**
1. Ensure `DEBUG=True` in development (static files served automatically)
2. Run `python manage.py collectstatic` if needed
3. Check `STATIC_URL` and `STATIC_ROOT` in settings
4. Verify `STATICFILES_DIRS` includes your static directory

### Permission Errors (macOS/Linux)

**Error:** Permission denied errors

**Solution:**
```bash
# Fix file permissions
chmod +x manage.py
```

---

## Next Steps

Now that your local environment is set up:

1. **Explore the Admin Panel:** http://localhost:8000/admin/
2. **Read the README:** See `README.md` for project overview
3. **Check Migration Guide:** See `MIGRATION_GUIDE.md` for development roadmap
4. **Set up Payment Integration:** See `MERCADOPAGO_SETUP.md` if needed
5. **Configure Email:** Update email settings in `.env` for production

---

## Additional Resources

- **Django Documentation:** https://docs.djangoproject.com/
- **PostgreSQL Documentation:** https://www.postgresql.org/docs/
- **Docker Documentation:** https://docs.docker.com/

---

## Getting Help

If you encounter issues:

1. Check the [Troubleshooting](#troubleshooting) section above
2. Review Django logs in the console output
3. Check database connection with `python manage.py dbshell`
4. Verify environment variables are correctly set
5. Ensure MySQL is running (Redis is optional)

---

## Quick Reference

### Essential Commands

```bash
# Activate virtual environment
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS/Linux

# Start services
docker-compose up -d

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run server
python manage.py runserver

# Stop services
docker-compose down
```

### Important URLs (Local)

- **Home:** http://localhost:8000/
- **Admin:** http://localhost:8000/admin/
- **API Root:** http://localhost:8000/api/ (if configured)
- **Debug Toolbar:** Visible on pages when DEBUG=True

---

**Happy Coding! 🚀**

