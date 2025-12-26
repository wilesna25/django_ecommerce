# NiceCommerce Django Migration

This is the Django version of NiceCommerce, migrated from Next.js.

## Project Status

This migration is in progress. The following components have been created:

### ✅ Completed (Phase 1 - Foundation)

- [x] Django project structure
- [x] Settings configuration (base, development, production, testing)
- [x] Core app with base models, middleware, decorators, permissions
- [x] Accounts app with User model, authentication views, forms
- [x] Products app with Product, Category, Waitlist models
- [x] Cart app with Cart model and context processor
- [x] Orders app with Order model and OrderService
- [x] Docker Compose configuration for MySQL (Redis optional)
- [x] Requirements files (production and development)
- [x] Basic URL routing

### 🚧 In Progress

- [ ] Products views and templates
- [ ] Cart views and templates
- [ ] Orders views and checkout flow
- [ ] Payments app integration
- [ ] Admin panel customization
- [ ] AI Chat integration
- [ ] Frontend templates migration
- [ ] Data migration scripts
- [ ] Comprehensive testing

### 📋 To Do

See `plan.plan.md` for the complete migration plan.

## Setup Instructions

### Prerequisites

- Python 3.10+
- MySQL 8.0+ (or MariaDB 10.5+)
- Redis (optional, not required - uses Django's built-in cache)
- Docker and Docker Compose (optional)

### Installation

1. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies:**
```bash
cd django_nicecommerce
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

3. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Start MySQL (using Docker, Redis optional):**
```bash
docker-compose up -d
```

5. **Run migrations:**
```bash
python manage.py makemigrations
python manage.py migrate
```

6. **Create superuser:**
```bash
python manage.py createsuperuser
```

7. **Run development server:**
```bash
python manage.py runserver
```

## Project Structure

```
django_nicecommerce/
├── manage.py
├── requirements.txt
├── requirements-dev.txt
├── docker-compose.yml
├── nicecommerce/          # Main project settings
│   ├── settings/
│   │   ├── base.py
│   │   ├── development.py
│   │   ├── production.py
│   │   └── testing.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── core/                  # Shared utilities
│   ├── models.py
│   ├── middleware.py
│   ├── decorators.py
│   ├── permissions.py
│   └── utils.py
├── accounts/              # User authentication
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   ├── urls.py
│   └── admin.py
├── products/              # Product management
│   └── models.py
├── cart/                  # Shopping cart
│   ├── models.py
│   └── context_processors.py
├── orders/                # Order management
│   ├── models.py
│   └── services.py
├── payments/              # Payment integration (TODO)
├── admin_panel/           # Admin dashboard (TODO)
├── ai_chat/               # AI chat widget (TODO)
├── templates/             # Django templates (TODO)
├── static/                # Static files (TODO)
└── tests/                 # Tests (TODO)
```

## Next Steps

1. **Complete Products App:**
   - Create views (list, detail, search)
   - Create templates
   - Add admin interface

2. **Complete Cart App:**
   - Create views (add, remove, update)
   - Create templates

3. **Complete Orders App:**
   - Create checkout views
   - Create order history views
   - Create templates

4. **Create Payments App:**
   - MercadoPago service integration
   - Webhook handlers
   - Payment status tracking

5. **Create Data Migration Scripts:**
   - Export from Next.js (lowdb, Firebase)
   - Import to Django/PostgreSQL

6. **Create Templates:**
   - Base template
   - Product templates
   - Cart templates
   - Checkout templates
   - Account templates

7. **Create Tests:**
   - Unit tests
   - Integration tests
   - E2E tests

## Development Notes

- Django 5.0+ with Python 3.10+
- MySQL 8.0+ for production database (self-hosted)
- Django's built-in cache (LocMemCache/DatabaseCache) - no Redis required
- Local file storage for media files (in-house solution)
- MercadoPago for payments
- Google Gemini for AI chat (optional - can be disabled)

## Deployment to PythonAnywhere

### Prerequisites

- PythonAnywhere account (free or paid)
- Git repository with your code (or ability to upload files)
- MercadoPago developer account

### Step-by-Step Deployment

1. **Create a PythonAnywhere Account**
   - Go to [PythonAnywhere](https://www.pythonanywhere.com/)
   - Sign up for a free account or upgrade to paid for better performance

2. **Upload Your Code**

   **Option A: Using Git (Recommended)**
   ```bash
   # In PythonAnywhere Bash console
   git clone https://github.com/yourusername/nicecommerce.git
   cd nicecommerce/django_nicecommerce
   ```

   **Option B: Upload via Files Tab**
   - Compress your `django_nicecommerce` folder locally
   - Go to Files tab in PythonAnywhere
   - Upload the ZIP file
   - Extract in Bash console:
     ```bash
     cd ~
     unzip django_nicecommerce.zip
     ```

3. **Create Virtual Environment**
   ```bash
   # In PythonAnywhere Bash console
   mkvirtualenv --python=/usr/bin/python3.10 nicecommerce-env
   workon nicecommerce-env
   ```

4. **Install Dependencies**
   ```bash
   cd ~/nicecommerce/django_nicecommerce  # Adjust path as needed
   pip install --user -r requirements.txt
   ```

5. **Configure Web App in PythonAnywhere**

   - Go to **Web** tab in PythonAnywhere dashboard
   - Click **"Add a new web app"**
   - Select **"Manual configuration"**
   - Choose **Python 3.10** (or your preferred version)
   - Click **Next**

6. **Configure WSGI File**

   - In the Web tab, click on **WSGI configuration file** link
   - Replace the entire file content with:
     ```python
     # This file contains the WSGI configuration required to serve up your
     # web application at http://yourusername.pythonanywhere.com/
     # It works by setting the variable 'application' to a WSGI application object.
     
     import os
     import sys
     
     # Add your project directory to the sys.path
     project_home = '/home/yourusername/nicecommerce/django_nicecommerce'
     if project_home not in sys.path:
         sys.path.insert(0, project_home)
     
     # Set environment variable to tell Django where settings are
     os.environ['DJANGO_SETTINGS_MODULE'] = 'nicecommerce.settings.production'
     
     # Import Django WSGI application
     from django.core.wsgi import get_wsgi_application
     application = get_wsgi_application()
     ```
   
   **Important**: Replace `yourusername` with your actual PythonAnywhere username and adjust the path to your project.

7. **Set Up Static Files**

   - In your `settings/production.py`, ensure:
     ```python
     STATIC_ROOT = BASE_DIR / 'staticfiles'
     ```
   
   - In PythonAnywhere Bash console:
     ```bash
     python manage.py collectstatic --noinput
     ```
   
   - In Web tab, under **Static files** section:
     - URL: `/static/`
     - Directory: `/home/yourusername/nicecommerce/django_nicecommerce/staticfiles`
     - Click **Add**

8. **Set Up Media Files** (if using file uploads)

   - In Web tab, under **Static files**:
     - URL: `/media/`
     - Directory: `/home/yourusername/nicecommerce/django_nicecommerce/media`
     - Click **Add**

9. **Configure Database**

   - PythonAnywhere provides MySQL by default (free accounts)
   - MySQL is the default database for this project
   
   **Using MySQL (Free):**
   ```python
   # Update settings/production.py
   DATABASES = {
       'default': {
           'ENGINE': 'django.db.backends.mysql',
           'NAME': 'yourusername$nicecommerce',
           'USER': 'yourusername',
           'PASSWORD': 'your_db_password',
           'HOST': 'yourusername.mysql.pythonanywhere-services.com',
           'OPTIONS': {
               'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
           },
       }
   }
   ```
   
   - Get database credentials from **Databases** tab
   - Run migrations:
     ```bash
     python manage.py migrate
     ```

10. **Configure Environment Variables**

    - In PythonAnywhere Web tab, find **Environment variables** section
    - Add these variables:
      ```
      SECRET_KEY=your-secret-key-here
      DEBUG=False
      ALLOWED_HOSTS=yourusername.pythonanywhere.com
      DATABASE_URL=mysql://user:pass@host/dbname
      MERCADOPAGO_ACCESS_TOKEN=your_mercadopago_token
      GEMINI_API_KEY=your_gemini_key
      APP_URL=https://yourusername.pythonanywhere.com
      ```
    
    - Or create a `.env` file in your project and load it:
      ```python
      # In settings/production.py
      from pathlib import Path
      import os
      from dotenv import load_dotenv
      
      env_path = Path(__file__).resolve().parent.parent.parent / '.env'
      load_dotenv(dotenv_path=env_path)
      ```

11. **Update ALLOWED_HOSTS**

    In `settings/production.py`:
    ```python
    ALLOWED_HOSTS = ['yourusername.pythonanywhere.com']
    ```

12. **Create Superuser**

    ```bash
    python manage.py createsuperuser
    ```

13. **Reload Web App**

    - Go to **Web** tab
    - Click the green **Reload** button
    - Your app should now be live at `https://yourusername.pythonanywhere.com`

### Troubleshooting PythonAnywhere

- **500 Error**: Check error logs in Web tab → Error log link
- **Static files not loading**: Verify Static files configuration and run `collectstatic`
- **Database connection errors**: Verify credentials in Databases tab
- **Import errors**: Ensure virtualenv is correct in Web tab configuration

---

## MercadoPago Integration Setup

> **For detailed MercadoPago setup instructions, see [MERCADOPAGO_SETUP.md](MERCADOPAGO_SETUP.md)**

### Quick Start

### Prerequisites

- MercadoPago account: Sign up at [MercadoPago](https://www.mercadopago.com.ar/)
- Developer credentials from [MercadoPago Developers](https://www.mercadopago.com.ar/developers/panel)

### Step 1: Get Your Credentials

1. Go to [MercadoPago Developers Panel](https://www.mercadopago.com.ar/developers/panel)
2. Select your application or create a new one
3. Navigate to **Credentials** section
4. Copy your **Access Token** (Production or Test)

   **Test Credentials** (for development):
   - Test Access Token: Available in "Test credentials" section
   
   **Production Credentials** (for production):
   - Production Access Token: Available in "Production credentials" section

### Step 2: Configure Environment Variables

Add to your `.env` file or PythonAnywhere environment variables:

```bash
MERCADOPAGO_ACCESS_TOKEN=your_access_token_here
MERCADOPAGO_WEBHOOK_SECRET=your_webhook_secret_here  # Optional but recommended
```

### Step 3: Install MercadoPago SDK

The SDK is already in `requirements.txt`, but if needed:

```bash
pip install mercadopago
```

### Step 4: Configure in Django Settings

The settings are already configured in `settings/base.py`:

```python
MERCADOPAGO_ACCESS_TOKEN = env('MERCADOPAGO_ACCESS_TOKEN', default='')
MERCADOPAGO_WEBHOOK_SECRET = env('MERCADOPAGO_WEBHOOK_SECRET', default='')
```

### Step 5: Create Payment Preference (Implementation)

Create `payments/services.py`:

```python
from mercadopago import SDK
from django.conf import settings

class MercadoPagoService:
    """Service for MercadoPago payment operations."""
    
    def __init__(self):
        self.sdk = SDK(settings.MERCADOPAGO_ACCESS_TOKEN)
    
    def create_preference(self, order, items, base_url):
        """
        Create a payment preference for MercadoPago.
        
        Args:
            order: Order instance
            items: List of order items
            base_url: Base URL for redirect URLs
        
        Returns:
            Dictionary with preference data
        """
        preference_data = {
            "items": [
                {
                    "id": str(item['product_id']),
                    "title": f"{item['product_name']} - {item['size']}",
                    "quantity": item['quantity'],
                    "unit_price": float(item['price']),
                    "currency_id": "ARS",
                }
                for item in items
            ],
            "external_reference": order.order_number,
            "payer": {
                "email": order.user.email,
            },
            "back_urls": {
                "success": f"{base_url}/orders/{order.id}/success/",
                "failure": f"{base_url}/orders/{order.id}/failure/",
                "pending": f"{base_url}/orders/{order.id}/pending/",
            },
            "auto_return": "approved",
            "notification_url": f"{base_url}/payments/webhooks/mercadopago/",
            "statement_descriptor": "NICECOMMERCE",
        }
        
        preference_response = self.sdk.preference().create(preference_data)
        
        if preference_response["status"] == 201:
            return preference_response["response"]
        else:
            raise Exception(f"Error creating preference: {preference_response}")
    
    def get_payment(self, payment_id):
        """Get payment information by ID."""
        payment_response = self.sdk.payment().get(payment_id)
        return payment_response["response"] if payment_response["status"] == 200 else None
```

### Step 6: Configure Webhook URL

1. In MercadoPago Developers Panel → Your Application
2. Go to **Webhooks** section
3. Add webhook URL: `https://yourusername.pythonanywhere.com/payments/webhooks/mercadopago/`
4. Select events to listen:
   - `payment`
   - `merchant_order`

### Step 7: Test Integration

**Using Test Credentials:**

1. Use test Access Token from MercadoPago panel
2. Use test cards:
   - Approved: `5031 7557 3453 0604` (Visa)
   - CVV: `123`
   - Expiry: Any future date
   - Name: `APRO`
   
   - Rejected: `5031 4332 1540 6351` (Visa)
   - CVV: `123`
   - Name: `OTHE`

### Step 8: Frontend Integration (in Templates)

In your checkout template (`templates/orders/checkout.html`):

```html
<!-- After order creation, redirect to MercadoPago -->
<script src="https://sdk.mercadopago.com/js/v2"></script>

<div id="wallet_container"></div>

<script>
    const mp = new MercadoPago('{{ MERCADOPAGO_PUBLIC_KEY }}', {
        locale: 'es-AR'
    });

    // If preference is created
    {% if preference_id %}
    mp.checkout({
        preference: {
            id: '{{ preference_id }}'
        },
        render: {
            container: '#wallet_container',
            label: 'Pagar',
        }
    });
    {% endif %}
</script>
```

**Note**: For production, you may need to use MercadoPago's Checkout Pro or Custom Checkout. The above example uses Custom Checkout.

### Documentation

- **Complete Setup Guide**: See [MERCADOPAGO_SETUP.md](MERCADOPAGO_SETUP.md) for detailed instructions
- **Official Documentation**: https://www.mercadopago.com.ar/developers/es/docs

### Security Best Practices

1. **Never expose Access Token**: Keep it in environment variables, never in code
2. **Use HTTPS**: Always use HTTPS for webhook URLs
3. **Verify Webhooks**: Always verify webhook signatures:
   ```python
   import hmac
   import hashlib
   
   def verify_webhook_signature(x_signature, request_id, data_id, secret):
       """Verify MercadoPago webhook signature."""
       m = hmac.new(secret.encode(), f"{request_id}{data_id}".encode(), hashlib.sha256)
       return m.hexdigest() == x_signature
   ```
4. **Use Production Credentials**: Only in production environment
5. **Handle Errors**: Always handle payment failures gracefully

### Payment Status Handling

Payment statuses from MercadoPago:
- `pending`: Payment is pending approval
- `approved`: Payment approved
- `authorized`: Payment authorized but not captured
- `in_process`: Payment in process
- `in_mediation`: Payment in dispute
- `rejected`: Payment rejected
- `cancelled`: Payment cancelled
- `refunded`: Payment refunded
- `charged_back`: Payment charged back

Update your order status accordingly in the webhook handler.

---

## Contributing

This is a migration project. Follow the plan in `plan.plan.md` for implementation order.

