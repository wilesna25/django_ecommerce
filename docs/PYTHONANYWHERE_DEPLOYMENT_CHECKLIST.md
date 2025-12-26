# PythonAnywhere Deployment Checklist

Quick reference checklist for deploying Django NiceCommerce to PythonAnywhere.

## Pre-Deployment

- [ ] PythonAnywhere account created
- [ ] Git repository ready (or files prepared for upload)
- [ ] SMTP email credentials ready (Gmail, SendGrid, etc.)
- [ ] MercadoPago access token obtained
- [ ] PythonAnywhere username noted

## Phase 1: Code Upload

- [ ] Code uploaded to PythonAnywhere (Git or Files tab)
- [ ] Project located at `/home/yourusername/django_nicecommerce`
- [ ] Virtual environment created: `python3.10 -m venv venv`
- [ ] Virtual environment activated: `source venv/bin/activate`
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] All packages installed without errors (especially `mysqlclient` and `Pillow`)

## Phase 2: Database Setup

- [ ] MySQL database created in PythonAnywhere **Databases** tab
- [ ] Database name noted: `yourusername$nicecommerce`
- [ ] Database password saved securely
- [ ] Database credentials added to environment variables
- [ ] Migrations run: `python manage.py migrate`
- [ ] Superuser created: `python manage.py createsuperuser`

## Phase 3: Environment Variables

- [ ] `SECRET_KEY` set (strong, randomly generated)
- [ ] `DEBUG=False` set
- [ ] `ALLOWED_HOSTS` set to your domain
- [ ] Database variables set (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`)
- [ ] Email variables set (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, etc.)
- [ ] `MERCADOPAGO_ACCESS_TOKEN` set
- [ ] `APP_URL` set to your PythonAnywhere URL
- [ ] `CSRF_TRUSTED_ORIGINS` set to your domain
- [ ] Optional variables configured or left empty (GEMINI_API_KEY, SENTRY_DSN, etc.)

**Reference**: See `docs/PYTHONANYWHERE_ENVIRONMENT_VARIABLES.md` for complete list

## Phase 4: Static and Media Files

- [ ] `media/products` directory created: `mkdir -p media/products`
- [ ] `staticfiles` directory created: `mkdir -p staticfiles`
- [ ] Permissions set: `chmod 755 media media/products`
- [ ] Static files collected: `python manage.py collectstatic --noinput`
- [ ] Static files mapping configured in **Web** tab:
  - [ ] `/static/` → `/home/yourusername/django_nicecommerce/staticfiles/`
  - [ ] `/media/` → `/home/yourusername/django_nicecommerce/media/`

## Phase 5: WSGI Configuration

- [ ] WSGI file edited in **Web** tab
- [ ] Project path updated: `/home/yourusername/django_nicecommerce`
- [ ] Virtual environment path updated
- [ ] Settings module set: `nicecommerce.settings.production`
- [ ] WSGI file saved

**Reference**: See `docs/wsgi_configuration_template.py` for template

## Phase 6: Production Settings

- [ ] `nicecommerce/settings/production.py` verified
- [ ] Database configuration uses environment variables
- [ ] Logging path set to user-accessible location
- [ ] CSRF_TRUSTED_ORIGINS configured
- [ ] Security settings enabled (SESSION_COOKIE_SECURE, CSRF_COOKIE_SECURE)

## Phase 7: Deployment

- [ ] Web app reloaded in PythonAnywhere **Web** tab
- [ ] Reload completed successfully (green checkmark)
- [ ] Site accessible: `https://yourusername.pythonanywhere.com`
- [ ] No errors in **Error log**

## Phase 8: Verification

- [ ] Homepage loads correctly
- [ ] Admin panel accessible: `/admin/`
- [ ] Admin login works
- [ ] Static files load (CSS, JavaScript)
- [ ] Media files display (product images)
- [ ] Image upload works in admin panel
- [ ] User registration/login works
- [ ] Product browsing works
- [ ] Cart functionality works
- [ ] Payment flow works (if configured)

## Post-Deployment

- [ ] Error logs monitored
- [ ] Application logs checked: `~/django_nicecommerce/logs/django.log`
- [ ] Backup strategy implemented
- [ ] Scheduled tasks configured (if needed)

## Troubleshooting

If issues occur, check:

1. **Error Log**: **Web** tab → **Error log**
2. **Application Log**: `~/django_nicecommerce/logs/django.log`
3. **Database Connection**: `python manage.py dbshell`
4. **Environment Variables**: Verify all are set correctly
5. **File Permissions**: `ls -la ~/django_nicecommerce/media`
6. **Static Files**: Verify mappings in **Web** tab

## Quick Commands Reference

```bash
# Activate virtual environment
source ~/django_nicecommerce/venv/bin/activate

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Create superuser
python manage.py createsuperuser

# Check disk usage
du -sh ~/django_nicecommerce

# Test database connection
python manage.py dbshell
```

## Important Notes

- **Database name format**: Must be `yourusername$database_name`
- **Media files**: Must be mapped as static files in PythonAnywhere
- **Environment variables**: Set in **Web** tab, not `.env` file
- **Logging**: Uses user-accessible path (`~/django_nicecommerce/logs/`)
- **HTTPS**: PythonAnywhere uses HTTPS by default - ensure secure cookies enabled

## Support Resources

- Main deployment guide: `docs/PYTHONANYWHERE_DEPLOYMENT.md`
- Environment variables: `docs/PYTHONANYWHERE_ENVIRONMENT_VARIABLES.md`
- WSGI template: `docs/wsgi_configuration_template.py`
- Compatibility verification: `PYTHONANYWHERE_COMPATIBILITY_VERIFICATION.md`

