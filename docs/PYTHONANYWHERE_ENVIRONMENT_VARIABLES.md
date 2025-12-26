# PythonAnywhere Environment Variables Reference

This document lists all environment variables that need to be configured in PythonAnywhere for the Django NiceCommerce application.

## How to Set Environment Variables

1. Go to **Web** tab in PythonAnywhere dashboard
2. Scroll down to **Environment variables** section
3. Add each variable with its value
4. Click **Save** and reload your web app

## Required Variables

### Django Core Configuration

```
SECRET_KEY=<generate-secure-key>
```
- **Description**: Django secret key for cryptographic signing
- **How to generate**: Use `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`
- **Required**: Yes

```
DEBUG=False
```
- **Description**: Set to False for production
- **Required**: Yes

```
ALLOWED_HOSTS=yourusername.pythonanywhere.com
```
- **Description**: Comma-separated list of allowed hostnames
- **Example**: `yourusername.pythonanywhere.com,www.yourdomain.com`
- **Required**: Yes

### Database Configuration

**Option 1: Using DATABASE_URL (Recommended if you prefer single variable)**
```
DATABASE_URL=mysql://yourusername:password@yourusername.mysql.pythonanywhere-services.com:3306/yourusername$nicecommerce
```

**Option 2: Using Individual Variables (Recommended for PythonAnywhere)**
```
DB_NAME=yourusername$nicecommerce
DB_USER=yourusername
DB_PASSWORD=<database-password-from-pythonanywhere>
DB_HOST=yourusername.mysql.pythonanywhere-services.com
DB_PORT=3306
```

- **Description**: Database connection settings
- **Where to get**: PythonAnywhere **Databases** tab
- **Note**: Database name format must be `yourusername$database_name`
- **Required**: Yes

### Email Configuration (SMTP)

```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
DEFAULT_FROM_EMAIL=noreply@nicecommerce.com
```

- **Description**: SMTP email configuration
- **Popular Providers**:
  - **Gmail**: `smtp.gmail.com:587` (requires App Password)
  - **SendGrid**: `smtp.sendgrid.net:587` (USER: `apikey`, PASSWORD: your API key)
  - **Mailgun**: `smtp.mailgun.org:587`
  - **Outlook**: `smtp.office365.com:587`
- **Required**: Yes (for production email sending)

### Payment Configuration

```
MERCADOPAGO_ACCESS_TOKEN=APP_USR-your-token-here
APP_URL=https://yourusername.pythonanywhere.com
MERCADOPAGO_WEBHOOK_SECRET=your-webhook-secret
```

- **Description**: MercadoPago payment gateway configuration
- **Where to get**: MercadoPago Developer Panel
- **Required**: Yes (if using payment features)

### Security Configuration

```
CSRF_TRUSTED_ORIGINS=https://yourusername.pythonanywhere.com
```

- **Description**: Comma-separated list of trusted origins for CSRF protection
- **Example**: `https://yourusername.pythonanywhere.com,https://www.yourdomain.com`
- **Required**: Yes (for HTTPS sites)

```
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

- **Description**: Enable secure cookies for HTTPS
- **Note**: These are boolean values, but PythonAnywhere environment variables are strings
- **Required**: Yes (for HTTPS)

## Optional Variables

### AI Chat (Google Gemini)

```
GEMINI_API_KEY=your_gemini_api_key
```

- **Description**: Google Gemini API key for AI chat feature
- **To disable**: Leave empty or omit the variable
- **Required**: No

### Error Tracking (Sentry)

```
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
```

- **Description**: Sentry DSN for error tracking
- **To disable**: Leave empty or omit the variable
- **Required**: No

### Slack Notifications

```
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

- **Description**: Slack webhook URL for notifications
- **To disable**: Leave empty or omit the variable
- **Required**: No

### Logging

```
LOG_FILE_PATH=/home/yourusername/django_nicecommerce/logs/django.log
```

- **Description**: Custom log file path (optional)
- **Default**: `{BASE_DIR}/logs/django.log`
- **Required**: No

## Complete Example

Here's a complete example of all environment variables for a typical PythonAnywhere deployment:

```
SECRET_KEY=django-insecure-change-this-to-a-secure-random-key
DEBUG=False
ALLOWED_HOSTS=yourusername.pythonanywhere.com
DB_NAME=yourusername$nicecommerce
DB_USER=yourusername
DB_PASSWORD=your_db_password_here
DB_HOST=yourusername.mysql.pythonanywhere-services.com
DB_PORT=3306
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
DEFAULT_FROM_EMAIL=noreply@nicecommerce.com
MERCADOPAGO_ACCESS_TOKEN=APP_USR-your-token-here
APP_URL=https://yourusername.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://yourusername.pythonanywhere.com
GEMINI_API_KEY=
SENTRY_DSN=
SLACK_WEBHOOK_URL=
```

## Security Notes

1. **Never commit environment variables to version control**
2. **Use PythonAnywhere's Environment Variables feature** (recommended) instead of `.env` files
3. **Generate a strong SECRET_KEY** - never use the default
4. **Keep database passwords secure** - they're shown only once in PythonAnywhere
5. **Use App Passwords for Gmail** - regular passwords won't work

## Verification

After setting environment variables:

1. Reload your web app in PythonAnywhere
2. Check the error log for any configuration errors
3. Test database connection: `python manage.py dbshell`
4. Test email sending: Use Django shell or admin panel

## Troubleshooting

### Variables Not Loading

- Ensure variables are set in **Web** tab → **Environment variables** (not in `.env` file)
- Reload web app after adding/modifying variables
- Check variable names match exactly (case-sensitive)

### Database Connection Fails

- Verify database name format: `yourusername$database_name`
- Check database credentials in **Databases** tab
- Ensure database is created and active

### Email Not Sending

- Verify SMTP credentials are correct
- For Gmail, use App Password (not regular password)
- Check PythonAnywhere's outbound email restrictions

