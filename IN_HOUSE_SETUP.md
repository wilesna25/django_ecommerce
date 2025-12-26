# In-House Solutions Configuration

This project is configured to use **100% in-house solutions** with no cloud service dependencies for core functionality.

## ✅ In-House Components

### 1. **File Storage**
- **Status**: ✅ Fully in-house
- **Implementation**: Django's built-in `FileSystemStorage`
- **Location**: Local `media/` directory
- **Configuration**: Set in `settings/base.py`
  ```python
  MEDIA_ROOT = BASE_DIR / 'media'
  MEDIA_URL = '/media/'
  DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'
  ```

### 2. **Database**
- **Status**: ✅ Fully in-house
- **Implementation**: MySQL 8.0+ (self-hosted)
- **Configuration**: Set via `DATABASE_URL` environment variable
- **Default**: Local MySQL instance

### 3. **Authentication**
- **Status**: ✅ Fully in-house
- **Implementation**: Django's built-in authentication system
- **Features**:
  - Custom User model
  - Session-based authentication
  - Password reset tokens stored in database
  - No external auth providers required

### 4. **Image Processing**
- **Status**: ✅ Fully in-house
- **Implementation**: Pillow (PIL) for local image processing
- **Features**:
  - Image optimization
  - WebP conversion
  - Resizing and compression
  - All processing done locally

### 5. **Caching**
- **Status**: ✅ Fully in-house (Django built-in)
- **Implementation**: Django's built-in cache backends
  - **LocMemCache**: In-memory cache (default, single server)
  - **DatabaseCache**: Database-backed cache (multi-server)
  - **FileBasedCache**: File-based cache (alternative)
- **Configuration**: Set in `settings/base.py` (no external dependencies)
- **Note**: No Redis required - uses Django's native cache framework
- **Rate Limiting**: Custom implementation using Django cache (no external deps)

### 6. **Email**
- **Status**: ✅ In-house (SMTP) - **Default Configuration**
- **Implementation**: Django's built-in SMTP backend
- **Default**: Uses SMTP (no cloud dependencies)
- **Options**:
  - Gmail, SendGrid, Mailgun, Outlook (any SMTP provider)
  - Local SMTP server
  - Self-hosted mail server
- **Configuration**: Set via email settings in `.env`
- **Note**: `django-ses` package is optional - only needed if using AWS SES instead of SMTP

## ⚠️ Optional External Services

### 1. **AI Chat (Google Gemini)**
- **Status**: ⚠️ Optional
- **Current**: Uses Google Gemini API
- **Can be disabled**: Set `GEMINI_API_KEY` to empty or remove from settings
- **Alternative**: Can be replaced with:
  - Local LLM (Ollama, LocalAI)
  - Self-hosted LLM server
  - Disable AI chat feature entirely
- **Location**: `ai_chat/` app

### 2. **Payment Processing (MercadoPago)**
- **Status**: ⚠️ Required for payments
- **Note**: This is a payment gateway, not a cloud storage/service
- **Alternative**: Can be replaced with any payment provider API

### 3. **Slack Notifications**
- **Status**: ⚠️ Optional
- **Implementation**: HTTP webhook (not a cloud dependency)
- **Can be disabled**: Leave `SLACK_WEBHOOK_URL` empty
- **Alternative**: Email notifications (in-house SMTP)

## 🚫 Removed Cloud Dependencies

### Google Cloud Storage
- **Status**: ❌ Removed
- **Previous**: Used for media file storage
- **Replaced with**: Local file storage (`FileSystemStorage`)
- **Files updated**:
  - `settings/base.py` - Removed GCS configuration
  - `requirements.txt` - Removed `google-cloud-storage`

## 📁 File Storage Structure

```
django_nicecommerce/
├── media/                    # User-uploaded files (in-house)
│   ├── products/            # Product images
│   └── ...
├── staticfiles/              # Collected static files
└── static/                     # Static file source files
```

## 🔧 Configuration

### Environment Variables

```env
# Database (In-house MySQL)
DATABASE_URL=mysql://user:password@localhost:3306/nicecommerce

# Cache Configuration (Django built-in - no Redis needed)
# Uses LocMemCache by default (in-memory, fast)
# For multi-server: switch to DatabaseCache in production.py
# REDIS_URL is optional - only needed if you want to use Redis specifically

# Email (In-house SMTP)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=localhost  # Your SMTP server
EMAIL_PORT=587
EMAIL_HOST_USER=your_email@example.com
EMAIL_HOST_PASSWORD=your_password

# Media Storage (Local - no config needed)
# Files automatically stored in MEDIA_ROOT

# Optional: AI Chat (can be disabled)
GEMINI_API_KEY=  # Leave empty to disable

# Optional: Slack Notifications (can be disabled)
SLACK_WEBHOOK_URL=  # Leave empty to disable
```

## 🚀 Deployment Options

### Option 1: Fully Self-Hosted
- MySQL on your server
- Django's built-in cache (no Redis needed)
- SMTP server on your server
- All files stored locally
- No cloud dependencies

### Option 2: Hybrid (Recommended)
- MySQL: Self-hosted or managed database
- Redis: Self-hosted or managed cache
- SMTP: Your mail server or any SMTP provider
- Storage: Local filesystem or network storage
- AI: Disabled or local LLM

## 📝 Migration from Cloud Services

If you were previously using cloud services:

1. **Google Cloud Storage → Local Storage**
   - Files are now stored in `media/` directory
   - Ensure `MEDIA_ROOT` is properly configured
   - Set up proper backup strategy for media files

2. **Firebase → Django Database**
   - All data now in MySQL
   - No Firebase dependencies in Django backend
   - Frontend may still use Firebase (separate concern)

## 🔒 Security Considerations

1. **File Storage**
   - Ensure `MEDIA_ROOT` has proper permissions
   - Use nginx/apache to serve media files securely
   - Implement file size limits

2. **Backup Strategy**
   - Regular database backups
   - Regular media file backups
   - Store backups on separate storage

3. **Access Control**
   - Use Django's authentication system
   - Implement proper file access controls
   - Secure media file serving

## ✅ Verification

To verify no cloud dependencies:

```bash
# Check for cloud imports
grep -r "google.cloud\|firebase\|aws" django_nicecommerce/ --exclude-dir=__pycache__

# Check requirements
cat requirements.txt | grep -i "cloud\|firebase\|aws"
```

## 📚 Additional Resources

- [Django File Storage Documentation](https://docs.djangoproject.com/en/stable/topics/files/)
- [Django Static Files](https://docs.djangoproject.com/en/stable/howto/static-files/)
- [Django Cache Framework](https://docs.djangoproject.com/en/stable/topics/cache/)
- [MySQL Documentation](https://dev.mysql.com/doc/)
- [MariaDB Documentation](https://mariadb.com/kb/en/documentation/)

