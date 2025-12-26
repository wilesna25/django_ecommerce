# Cloud-Free Setup Guide

This Django backend is configured to work **100% without cloud services**. All core functionality uses in-house solutions.

## ✅ What's In-House

### Core Services (All In-House)

1. **File Storage** ✅
   - Uses Django's `FileSystemStorage`
   - Files stored in local `media/` directory
   - No cloud storage dependencies

2. **Database** ✅
   - MySQL 8.0+ (self-hosted)
   - All data stored locally
   - No cloud database dependencies

3. **Authentication** ✅
   - Django's built-in auth system
   - Session-based authentication
   - No external auth providers

4. **Image Processing** ✅
   - Pillow (PIL) for local processing
   - Image optimization done on server
   - WebP conversion handled locally

5. **Caching** ✅
   - Redis (self-hosted)
   - Can run on same server or separate server
   - No cloud cache dependencies

6. **Email** ✅
   - **Default**: SMTP backend (Django built-in)
   - Works with any SMTP provider (Gmail, SendGrid, Mailgun, etc.)
   - No cloud dependencies required
   - `django-ses` package is optional (only if using AWS SES)

## 🚫 Removed Cloud Dependencies

### Google Cloud Storage
- **Removed**: `google-cloud-storage` package
- **Replaced**: Local file storage
- **Impact**: Files now stored in `media/` directory

### AWS SES (Email)
- **Status**: Optional - `django-ses` package is commented out in requirements.txt
- **Default**: Uses SMTP backend (no AWS dependency)
- **Impact**: Can use any SMTP provider (Gmail, SendGrid, Mailgun, etc.)
- **Note**: If you need AWS SES, uncomment `django-ses` in requirements.txt and configure it

## ⚠️ Optional External Services

These can be disabled or replaced:

1. **AI Chat (Google Gemini)**
   - **Status**: Optional
   - **Disable**: Leave `GEMINI_API_KEY` empty
   - **Alternative**: Use local LLM (Ollama, LocalAI)

2. **Payment Gateway (MercadoPago)**
   - **Status**: Required for payments
   - **Note**: This is a payment API, not cloud storage
   - **Alternative**: Can use any payment provider

3. **Slack Notifications**
   - **Status**: Optional
   - **Disable**: Leave `SLACK_WEBHOOK_URL` empty
   - **Alternative**: Use email notifications only

## 📋 Quick Setup

### 1. Install Dependencies

```bash
cd django_nicecommerce
pip install -r requirements.txt
```

**Note**: `google-cloud-storage` has been removed. If you see it in old requirements, ignore it.

### 2. Configure Environment

Create `.env` file:

```env
# Database (In-house MySQL)
DATABASE_URL=mysql://user:password@localhost:3306/nicecommerce

# Redis Cache (In-house)
REDIS_URL=redis://localhost:6379/1

# Email (In-house SMTP)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=localhost
EMAIL_PORT=587
EMAIL_HOST_USER=your_email@example.com
EMAIL_HOST_PASSWORD=your_password

# Media Storage (Local - automatic)
# No configuration needed - files go to media/ directory

# Optional: Disable AI Chat
GEMINI_API_KEY=

# Optional: Disable Slack
SLACK_WEBHOOK_URL=
```

### 3. Run Migrations

```bash
python manage.py migrate
```

### 4. Collect Static Files

```bash
python manage.py collectstatic
```

### 5. Create Media Directory

```bash
mkdir -p media/products
```

## 🗂️ File Storage Structure

```
django_nicecommerce/
├── media/              # User-uploaded files (in-house)
│   ├── products/      # Product images
│   └── ...
├── staticfiles/        # Collected static files
└── static/            # Static file sources
```

## 🔒 Security & Permissions

### Media Files

```bash
# Set proper permissions
chmod 755 media/
chmod 644 media/products/*
```

### Nginx Configuration (Production)

```nginx
# Serve media files
location /media/ {
    alias /path/to/django_nicecommerce/media/;
    expires 30d;
    add_header Cache-Control "public, immutable";
}
```

## 📦 Backup Strategy

Since everything is local, implement proper backups:

### Database Backup

```bash
# Daily backup script
pg_dump nicecommerce > backups/db_$(date +%Y%m%d).sql
```

### Media Files Backup

```bash
# Daily backup script
tar -czf backups/media_$(date +%Y%m%d).tar.gz media/
```

## 🚀 Production Deployment

### Option 1: Single Server
- MySQL on same server
- Redis on same server
- All files on same server
- SMTP on same server or external provider

### Option 2: Multi-Server
- Application server (Django)
- Database server (MySQL)
- Cache server (Redis)
- File server (NFS or network storage)
- Mail server (SMTP)

## ✅ Verification Checklist

- [ ] No `google-cloud-storage` in requirements.txt
- [ ] `DEFAULT_FILE_STORAGE` set to `FileSystemStorage`
- [ ] `MEDIA_ROOT` points to local directory
- [ ] Database is MySQL (local or self-hosted)
- [ ] Redis is self-hosted
- [ ] Email uses SMTP (not cloud service)
- [ ] AI chat disabled or using local LLM
- [ ] All files stored in `media/` directory

## 🔍 Verify No Cloud Dependencies

```bash
# Check for cloud imports
grep -r "google.cloud\|firebase\|aws" django_nicecommerce/ --exclude-dir=__pycache__

# Should return no results (except in comments/docs)
```

## 📝 Notes

- **Frontend**: The Next.js frontend may use Firebase, but that's separate from Django backend
- **AI Chat**: Can be completely disabled by not setting `GEMINI_API_KEY`
- **Payments**: MercadoPago is a payment gateway API, not cloud storage
- **Slack**: Optional notification service, can be disabled

## 🆘 Troubleshooting

### Media files not serving
- Check `MEDIA_ROOT` and `MEDIA_URL` in settings
- Ensure media directory exists and has proper permissions
- Configure web server (nginx/apache) to serve media files

### Database connection issues
- Verify MySQL is running
- Check `DATABASE_URL` format (mysql://user:pass@host:3306/dbname)
- Ensure database exists and user has permissions

### Redis connection issues
- Verify Redis is running
- Check `REDIS_URL` format
- Test connection: `redis-cli ping`

## 📚 Additional Resources

- [Django File Storage](https://docs.djangoproject.com/en/stable/topics/files/)
- [MySQL Setup](https://dev.mysql.com/doc/refman/8.0/en/installing.html)
- [Redis Setup](https://redis.io/docs/getting-started/)
- [SMTP Configuration](https://docs.djangoproject.com/en/stable/topics/email/)

