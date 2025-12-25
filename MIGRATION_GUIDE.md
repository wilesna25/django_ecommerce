# Django Migration Guide

This document provides a comprehensive guide for completing the migration from Next.js to Django.

## Current Status

### ✅ Completed Components

1. **Project Structure**
   - Django project setup with proper app organization
   - Settings split by environment (dev/prod/test)
   - Docker Compose for local development

2. **Core App**
   - Base models (TimeStampedModel, SoftDeleteModel)
   - Custom middleware (AuthenticationRequiredMiddleware, AdminRequiredMiddleware)
   - Decorators (staff_required, admin_required, role_required)
   - DRF permissions
   - Utility functions

3. **Accounts App**
   - Custom User model with email authentication
   - Authentication views (login, signup, logout)
   - Password reset flow
   - Profile management
   - Forms and admin interface

4. **Products App**
   - Product model with JSON fields for sizes/images
   - Category model
   - Waitlist model
   - Admin interface

5. **Cart App**
   - Cart model supporting authenticated and anonymous users
   - Context processor for cart in templates
   - Cart operations (add, remove, update)

6. **Orders App**
   - Order model with status tracking
   - OrderService for business logic
   - Order item model

7. **Stub Apps**
   - Payments app structure
   - Admin panel app structure
   - AI chat app structure

## Next Steps - Implementation Order

### Step 1: Fix Missing Imports and Create Migrations

```bash
cd django_nicecommerce
python manage.py makemigrations
python manage.py migrate
```

Fix any import errors that arise.

### Step 2: Complete Products App

**Files to create:**

1. `products/views.py`:
   - ProductListView (paginated)
   - ProductDetailView
   - ProductSearchView
   - CategoryView

2. `products/templates/products/`:
   - `list.html` - Product grid/list
   - `detail.html` - Product detail page
   - `category.html` - Category page
   - `search.html` - Search results

3. `products/forms.py`:
   - ProductSearchForm

4. Update `products/urls.py` with actual views

### Step 3: Complete Cart App

**Files to create:**

1. `cart/views.py`:
   - CartView (view cart)
   - AddToCartView (AJAX)
   - RemoveFromCartView (AJAX)
   - UpdateCartView (AJAX)

2. `cart/templates/cart/`:
   - `view.html` - Cart page

3. Update `cart/urls.py`

### Step 4: Complete Orders App

**Files to create:**

1. `orders/views.py`:
   - CheckoutView
   - OrderHistoryView
   - OrderDetailView

2. `orders/forms.py`:
   - CheckoutForm (shipping address)
   - OrderStatusForm (admin)

3. `orders/templates/orders/`:
   - `checkout.html` - Checkout page
   - `history.html` - Order history
   - `detail.html` - Order detail

4. Update `orders/urls.py`

### Step 5: Implement Payments App

**Files to create:**

1. `payments/services.py`:
   - MercadoPagoService class
   - create_preference()
   - verify_webhook()
   - get_payment_status()

2. `payments/views.py`:
   - create_payment_preference_view
   - mercadopago_webhook_view

3. Update `payments/urls.py`

**Integration:**
- Add MercadoPago Python SDK to requirements
- Configure webhook URL in MercadoPago dashboard
- Test payment flow end-to-end

### Step 6: Create Templates

**Base Templates:**

1. `templates/base.html` - Main base template
2. `templates/includes/` - Reusable components:
   - `header.html` - Navigation
   - `footer.html` - Footer
   - `product_card.html` - Product card component
   - `cart_summary.html` - Cart summary widget

**Account Templates:**

1. `templates/accounts/login.html`
2. `templates/accounts/signup.html`
3. `templates/accounts/profile.html`
4. `templates/accounts/password_reset_request.html`
5. `templates/accounts/password_reset_confirm.html`

### Step 7: Implement Admin Panel

**Files to create:**

1. `admin_panel/views.py`:
   - DashboardView
   - AnalyticsView
   - OrdersManagementView
   - CustomersView

2. `admin_panel/templates/admin_panel/`:
   - `dashboard.html`
   - `analytics.html`
   - `orders.html`

3. `admin_panel/services.py`:
   - AnalyticsService
   - ActivityLogService

4. Update `admin_panel/urls.py`

### Step 8: Implement AI Chat

**Files to create:**

1. `ai_chat/services.py`:
   - GeminiChatService
   - ChatMessageService

2. `ai_chat/views.py`:
   - ChatAPIView (DRF ViewSet)
   - Streaming response handler

3. `ai_chat/models.py`:
   - ChatMessage model (optional, for history)

4. Update `ai_chat/urls.py`

### Step 9: Data Migration Scripts

**Create management commands:**

1. `core/management/commands/export_from_nextjs.py`:
   - Export users from lowdb JSON
   - Export products from Firebase
   - Export orders from admin-db.json

2. `core/management/commands/import_to_django.py`:
   - Import users
   - Import products
   - Import orders
   - Validate data integrity

3. `core/management/commands/migrate_passwords.py`:
   - Migrate bcrypt password hashes
   - Test authentication after migration

### Step 10: Testing

**Create test files:**

1. `tests/conftest.py` - Pytest configuration and fixtures

2. **Unit Tests:**
   - `tests/accounts/test_models.py`
   - `tests/accounts/test_views.py`
   - `tests/products/test_models.py`
   - `tests/products/test_views.py`
   - `tests/cart/test_models.py`
   - `tests/orders/test_services.py`
   - `tests/payments/test_services.py`

3. **Integration Tests:**
   - `tests/integration/test_auth_flow.py`
   - `tests/integration/test_checkout_flow.py`
   - `tests/integration/test_payment_flow.py`

4. **E2E Tests (Playwright):**
   - `tests/e2e/test_user_journey.py`
   - `tests/e2e/test_checkout.py`

### Step 11: Frontend Assets

**Migrate static files:**

1. Copy CSS from Next.js to `static/css/`
2. Copy JavaScript from Next.js to `static/js/`
3. Configure Tailwind CSS (or use django-tailwind)
4. Optimize images
5. Set up static file serving in production

### Step 12: Production Deployment

**Configure for Google Cloud:**

1. Update `settings/production.py` with GCS configuration
2. Set up Cloud SQL PostgreSQL instance
3. Configure Cloud Storage bucket
4. Set up Cloud Run or Compute Engine
5. Configure domain and SSL
6. Set up CI/CD pipeline

## Key Differences from Next.js

### Authentication

**Next.js:**
- Custom JWT tokens in httpOnly cookies
- Middleware for route protection
- Manual session management

**Django:**
- Django's built-in session framework
- `@login_required` decorator
- Automatic session management

### Database

**Next.js:**
- lowdb (JSON files) for users
- Firebase Firestore for products
- Vercel Blob for persistence

**Django:**
- PostgreSQL for all data
- Django ORM for queries
- Database migrations for schema changes

### Frontend

**Next.js:**
- React components
- Server-side rendering with Next.js
- Client-side state (Zustand)

**Django:**
- Django templates
- Server-side rendering
- Session-based state

### API Routes

**Next.js:**
- `/api/*` routes
- Server Actions

**Django:**
- URL patterns in `urls.py`
- Django REST Framework for API endpoints
- View functions/classes

## Testing Checklist

- [ ] User registration
- [ ] User login/logout
- [ ] Password reset
- [ ] Product listing
- [ ] Product search
- [ ] Product detail
- [ ] Add to cart
- [ ] Remove from cart
- [ ] Update cart
- [ ] Checkout flow
- [ ] Payment processing
- [ ] Webhook handling
- [ ] Order history
- [ ] Admin dashboard
- [ ] Admin operations

## Deployment Checklist

- [ ] Set up PostgreSQL database
- [ ] Configure environment variables
- [ ] Run migrations
- [ ] Collect static files
- [ ] Set up media file storage
- [ ] Configure email service
- [ ] Set up payment webhooks
- [ ] Configure domain
- [ ] Set up SSL certificates
- [ ] Configure monitoring
- [ ] Set up backups

## Notes

- Keep the Next.js app running during migration for reference
- Test each component thoroughly before moving to the next
- Maintain feature parity checklist
- Document any deviations from the original design
- Keep security best practices in mind throughout

