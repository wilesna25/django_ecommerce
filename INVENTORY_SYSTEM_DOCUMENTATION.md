# Inventory Management System Documentation

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Database Schema](#database-schema)
4. [URL Structure](#url-structure)
5. [Permissions & Security](#permissions--security)
6. [Usage Guide](#usage-guide)
7. [Best Practices](#best-practices)
8. [Testing Guide](#testing-guide)
9. [API Reference](#api-reference)
10. [Troubleshooting](#troubleshooting)

---

## Overview

The Inventory Management System is a comprehensive solution for tracking and managing product stock levels in the Django NiceCommerce application. It provides:

- **Real-time stock tracking** with audit trails
- **Low stock alerts** with configurable thresholds
- **Bulk operations** for efficient stock management
- **Complete audit history** of all stock movements
- **Admin-only access** for security

### Key Features

✅ Admin-only access control  
✅ Stock movement tracking with audit trail  
✅ Low stock and critical stock alerts  
✅ Bulk stock adjustments  
✅ Stock history and reporting  
✅ Configurable thresholds and settings  
✅ Integration with order system  

---

## Architecture

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                     Django NiceCommerce                         │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │              Inventory Management App                     │ │
│  │                                                           │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │ │
│  │  │   Models     │  │    Views     │  │   Services   │  │ │
│  │  │              │  │              │  │              │  │ │
│  │  │ • StockMove  │  │ • List       │  │ • adjust_    │  │ │
│  │  │ • Inventory  │  │ • Detail     │  │   stock()    │  │ │
│  │  │   Settings   │  │ • Adjust     │  │ • check_     │  │ │
│  │  │ • Inventory  │  │ • Alerts     │  │   alerts()   │  │ │
│  │  │   Alert      │  │ • Settings   │  │ • get_       │  │ │
│  │  │              │  │ • Bulk Adj   │  │   history()  │  │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘  │ │
│  │                                                           │ │
│  └──────────────────────────────────────────────────────────┘ │
│                              │                                 │
│                              ▼                                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │              Products App                                 │ │
│  │  • Product Model (with sizes JSONField)                  │ │
│  │  • Stock levels stored in product.sizes                  │ │
│  └──────────────────────────────────────────────────────────┘ │
│                              │                                 │
│                              ▼                                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │              Orders App                                   │ │
│  │  • Automatic stock deduction on order payment            │ │
│  │  • Stock restoration on order cancellation               │ │
│  └──────────────────────────────────────────────────────────┘ │
│                              │                                 │
│                              ▼                                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │              Database (MySQL/PostgreSQL)                  │ │
│  │  • stock_movements table                                 │ │
│  │  • inventory_settings table                              │ │
│  │  • inventory_alerts table                                │ │
│  └──────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Request Flow Diagram

```
User Request (Admin)
    │
    ▼
┌─────────────────────┐
│  Authentication     │  ← Check if user is admin
│  Middleware         │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  Permission Check   │  ← @admin_required decorator
│  (Decorator)        │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  View Function      │
│  (inventory/views)  │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  Service Layer      │  ← Business logic
│  (inventory/        │
│   services.py)      │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  Model Layer        │  ← Database operations
│  (inventory/models) │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  Database           │
│  (MySQL/PostgreSQL) │
└─────────────────────┘
```

### Stock Adjustment Flow

```
User initiates stock adjustment
    │
    ▼
┌─────────────────────┐
│  1. Validate Input  │  ← Check product, size, quantity
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  2. Get Current     │  ← product.get_stock_for_size(size)
│     Stock Level     │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  3. Validate        │  ← Prevent negative stock (unless correction)
│     Adjustment      │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  4. Update Product  │  ← product.sizes[size] = new_stock
│     Stock           │     product.save()
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  5. Create Stock    │  ← StockMovement.objects.create()
│     Movement Record │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  6. Check Alerts    │  ← check_stock_alerts(product, size)
│     (if needed)     │
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  7. Log Activity    │  ← ActivityLog (audit trail)
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  8. Return Success  │  ← Redirect or JSON response
└─────────────────────┘
```

---

## Database Schema

### Entity Relationship Diagram

```
┌─────────────────┐
│     Product     │
│  (products app) │
│                 │
│ • id            │
│ • name          │
│ • sizes (JSON)  │◄──┐
│ • price         │   │
│ • category      │   │
└─────────────────┘   │
       │              │
       │ 1            │ N
       │              │
       │         ┌──────────────────────────┐
       │         │   StockMovement          │
       │         │                          │
       │         │ • id                     │
       │         │ • product (FK)           │
       │         │ • size                   │
       │         │ • movement_type          │
       │         │ • quantity               │
       │         │ • quantity_before        │
       │         │ • quantity_after         │
       │         │ • reason                 │
       │         │ • notes                  │
       │         │ • user (FK)              │
       │         │ • order (FK, nullable)   │
       │         │ • created_at             │
       │         └──────────────────────────┘
       │
       │ 1            │ N
       │              │
       │         ┌──────────────────────────┐
       │         │   InventoryAlert         │
       │         │                          │
       │         │ • id                     │
       │         │ • product (FK)           │
       │         │ • size                   │
       │         │ • alert_type             │
       │         │ • severity               │
       │         │ • status                 │
       │         │ • current_stock          │
       │         │ • threshold              │
       │         │ • message                │
       │         │ • resolved_by (FK)       │
       │         │ • resolved_at            │
       │         └──────────────────────────┘
       │
       └──────────────┘

┌─────────────────┐
│     User        │
│  (accounts app) │
│                 │
│ • id            │
│ • email         │
│ • is_staff      │
│ • is_superuser  │
└─────────────────┘
       │
       │ 1            │ N
       │              │
       └──────────────┘

┌──────────────────────────┐
│   InventorySettings      │
│   (Singleton)            │
│                          │
│ • id (always 1)          │
│ • low_stock_threshold    │
│ • critical_stock_        │
│   threshold              │
│ • enable_low_stock_      │
│   alerts                 │
│ • auto_reorder_enabled   │
│ • default_reorder_       │
│   quantity               │
└──────────────────────────┘
```

### Table Structures

#### stock_movements

| Column | Type | Description |
|--------|------|-------------|
| id | BigInt | Primary key |
| product_id | BigInt (FK) | Reference to Product |
| size | Char(20) | Size identifier (S, M, L, etc.) |
| movement_type | Char(20) | Type: adjustment, restock, sale, return, etc. |
| quantity | Integer | Quantity change (positive/negative) |
| quantity_before | Integer | Stock level before movement |
| quantity_after | Integer | Stock level after movement |
| reason | Char(30) | Reason for movement |
| notes | Text | Additional notes |
| user_id | BigInt (FK, nullable) | User who performed the action |
| order_id | BigInt (FK, nullable) | Related order (if applicable) |
| created_at | DateTime | Timestamp |
| updated_at | DateTime | Last update timestamp |

**Indexes:**
- `product_id, size`
- `movement_type`
- `created_at`
- `user_id`

#### inventory_settings

| Column | Type | Description |
|--------|------|-------------|
| id | Integer (PK) | Always 1 (singleton) |
| low_stock_threshold | Integer | Threshold for low stock alerts |
| critical_stock_threshold | Integer | Threshold for critical alerts |
| enable_low_stock_alerts | Boolean | Enable/disable alerts |
| auto_reorder_enabled | Boolean | Enable auto reorder suggestions |
| default_reorder_quantity | Integer | Default reorder quantity |
| created_at | DateTime | Timestamp |
| updated_at | DateTime | Last update timestamp |

#### inventory_alerts

| Column | Type | Description |
|--------|------|-------------|
| id | BigInt | Primary key |
| product_id | BigInt (FK) | Reference to Product |
| size | Char(20) | Size (or empty for all sizes) |
| alert_type | Char(20) | low_stock, out_of_stock, critical_stock, etc. |
| severity | Char(20) | info, warning, critical, error |
| status | Char(20) | active, acknowledged, resolved, dismissed |
| current_stock | Integer | Stock level when alert was created |
| threshold | Integer | Threshold that triggered alert |
| message | Text | Alert message |
| resolved_by_id | BigInt (FK, nullable) | User who resolved alert |
| resolved_at | DateTime (nullable) | Resolution timestamp |
| created_at | DateTime | Timestamp |
| updated_at | DateTime | Last update timestamp |

**Indexes:**
- `status`
- `alert_type`
- `severity`
- `product_id, size`

---

## URL Structure

### Inventory URLs

All inventory URLs are prefixed with `/admin-panel/inventory/` and require admin authentication.

```
/admin-panel/inventory/
    ├── ''                          → inventory:list (List all products with stock)
    ├── 'product/<int:product_id>/' → inventory:detail (Product inventory details)
    ├── 'adjust/'                   → inventory:adjust (Adjust stock form)
    ├── 'adjust/<int:product_id>/'  → inventory:adjust (Adjust stock for specific product)
    ├── 'adjust/ajax/'              → inventory:adjust_ajax (AJAX endpoint)
    ├── 'bulk-adjust/'              → inventory:bulk_adjust (Bulk adjustment form)
    ├── 'alerts/'                   → inventory:alerts (List all alerts)
    ├── 'alerts/<int:alert_id>/     → inventory:alert_resolve (Resolve alert)
    │   resolve/'
    ├── 'settings/'                 → inventory:settings (Inventory settings)
    └── 'summary/'                  → inventory:summary (JSON API summary)
```

### URL Access Matrix

| URL | Admin | Staff | Customer | Anonymous |
|-----|-------|-------|----------|-----------|
| `/admin-panel/inventory/` | ✅ | ❌ | ❌ | ❌ |
| `/admin-panel/inventory/product/<id>/` | ✅ | ❌ | ❌ | ❌ |
| `/admin-panel/inventory/adjust/` | ✅ | ❌ | ❌ | ❌ |
| `/admin-panel/inventory/alerts/` | ✅ | ❌ | ❌ | ❌ |
| `/admin-panel/inventory/settings/` | ✅ | ❌ | ❌ | ❌ |

---

## Permissions & Security

### Permission Model

```
┌─────────────────────────────────────────┐
│         Permission Hierarchy            │
│                                         │
│  Super Admin (is_superuser=True)       │
│  ├─ Full access to inventory           │
│  ├─ Can adjust stock                   │
│  ├─ Can view alerts                    │
│  ├─ Can modify settings                │
│  └─ Can perform bulk operations        │
│                                         │
│  Admin (is_staff=True, role='admin')   │
│  ├─ NO ACCESS to inventory             │
│  └─ Must be superuser                  │
│                                         │
│  Staff (is_staff=True)                 │
│  ├─ NO ACCESS to inventory             │
│  └─ Inventory is admin-only            │
│                                         │
│  Customer (role='customer')            │
│  └─ NO ACCESS to inventory             │
│                                         │
└─────────────────────────────────────────┘
```

### Security Measures

1. **Decorator-based Access Control**
   - All views use `@admin_required` decorator
   - Checks `user.is_active and user.is_superuser`

2. **Middleware Protection**
   - `AdminRequiredMiddleware` protects `/admin-panel/*` routes
   - Redirects non-admin users to login

3. **Form Validation**
   - Server-side validation of all inputs
   - Prevents negative stock (except corrections)
   - Validates product and size existence

4. **Audit Trail**
   - All stock movements are logged with user
   - Complete history in `StockMovement` model
   - Activity logs in `ActivityLog` model

5. **CSRF Protection**
   - All forms include CSRF tokens
   - AJAX requests validate CSRF

---

## Usage Guide

### Creating a Super Admin User

Use the management command to create a super admin user:

```bash
# Interactive mode
python manage.py createsuperadmin

# Non-interactive mode (for scripts)
python manage.py createsuperadmin \
    --email admin@example.com \
    --password SecurePass123! \
    --display-name "Admin User"
```

**Example Output:**
```
Successfully created super admin user: admin@example.com
  - Display Name: Admin User
  - Role: admin
  - Staff Role: super_admin
  - Is Staff: True
  - Is Superuser: True
```

### Adjusting Stock for a Single Product

**Via Web UI:**

1. Navigate to `/admin-panel/inventory/`
2. Click "View Details" on a product
3. Click "Adjust Stock" button
4. Fill in the form:
   - Size: Select size (e.g., M)
   - Quantity: Enter adjustment (+10 to add, -5 to remove)
   - Movement Type: Select type (adjustment, restock, sale, etc.)
   - Reason: Select reason
   - Notes: Optional notes
5. Click "Adjust Stock"

**Via Code/Service:**

```python
from inventory.services import adjust_stock
from products.models import Product

product = Product.objects.get(id=1)
user = request.user

# Add stock
movement = adjust_stock(
    product=product,
    size='M',
    quantity=10,
    movement_type='restock',
    reason='received_shipment',
    notes='Received new shipment',
    user=user,
)

# Remove stock
movement = adjust_stock(
    product=product,
    size='M',
    quantity=-5,
    movement_type='sale',
    reason='customer_order',
    user=user,
)
```

### Bulk Stock Adjustment

**Via Web UI:**

1. Navigate to `/admin-panel/inventory/`
2. Click "Bulk Adjust" button
3. Select multiple products
4. Enter adjustment quantity
5. Select movement type and reason
6. Click "Apply Bulk Adjustment"

**Via Code:**

```python
from inventory.services import bulk_adjust_stock
from products.models import Product

products = Product.objects.filter(is_active=True)
adjustments = [
    {
        'product': product,
        'size': 'M',
        'quantity': 20,
        'movement_type': 'restock',
        'reason': 'received_shipment',
        'notes': 'Monthly restock',
    }
    for product in products
]

movements = bulk_adjust_stock(adjustments, user=request.user)
```

### Configuring Inventory Settings

1. Navigate to `/admin-panel/inventory/settings/`
2. Configure thresholds:
   - **Low Stock Threshold**: Stock level below which alerts trigger
   - **Critical Stock Threshold**: Stock level for critical alerts (must be < low threshold)
3. Enable/disable features:
   - Enable Low Stock Alerts
   - Enable Automatic Reorder Suggestions
4. Set default reorder quantity
5. Click "Save Settings"

**Example Settings:**
- Low Stock Threshold: 10 units
- Critical Stock Threshold: 5 units
- Enable Low Stock Alerts: ✅
- Auto Reorder: ❌
- Default Reorder Quantity: 50 units

### Viewing Stock History

1. Navigate to `/admin-panel/inventory/`
2. Click "View Details" on a product
3. Scroll to "Stock Movement History" section
4. Filter by size (optional)
5. View all movements with:
   - Date and time
   - Movement type
   - Quantity change
   - Before/after stock levels
   - User who performed action
   - Notes

### Managing Alerts

1. Navigate to `/admin-panel/inventory/alerts/`
2. View all active alerts
3. Filter by alert type (optional)
4. Click "View" to see product details
5. Click "Resolve" to mark alert as resolved

---

## Best Practices

### 1. Stock Adjustment Best Practices

✅ **DO:**
- Always document the reason for adjustment
- Use appropriate movement types (restock, sale, adjustment, etc.)
- Add notes for important adjustments
- Review stock history regularly
- Use bulk adjustments for efficiency when appropriate

❌ **DON'T:**
- Adjust stock without a reason
- Use corrections for routine adjustments
- Skip notes for significant changes
- Adjust stock without reviewing current levels
- Make manual adjustments for orders (let system handle it)

### 2. Alert Management

✅ **DO:**
- Set realistic thresholds based on your business
- Regularly review and resolve alerts
- Investigate patterns in alerts (e.g., certain products always low)
- Use alerts to plan restocking

❌ **DON'T:**
- Set thresholds too high (too many false positives)
- Set thresholds too low (miss real issues)
- Ignore alerts
- Delete alerts (they auto-resolve when stock increases)

### 3. Security Best Practices

✅ **DO:**
- Only grant super admin access to trusted users
- Use strong passwords for admin accounts
- Review audit logs regularly
- Monitor for unusual stock adjustments

❌ **DON'T:**
- Share admin credentials
- Create unnecessary super admin users
- Skip audit log reviews
- Allow staff users to access inventory (by design, they can't)

### 4. Performance Considerations

✅ **DO:**
- Use bulk adjustments for multiple products
- Index frequently queried fields (already implemented)
- Use pagination for large lists
- Cache inventory summary if needed

❌ **DON'T:**
- Make many individual adjustments in loops
- Query all stock movements without pagination
- Load entire stock history without limits
- Ignore database indexes

---

## Testing Guide

### Running Tests

```bash
# Run all inventory tests
pytest tests/inventory/

# Run specific test file
pytest tests/inventory/test_models.py

# Run with coverage
pytest tests/inventory/ --cov=inventory --cov-report=html

# Run E2E tests (requires Playwright)
pytest tests/e2e/test_inventory.py --browser chromium
```

### Test Structure

```
tests/
├── conftest.py                 # Pytest fixtures
├── inventory/
│   ├── test_models.py          # Model unit tests
│   ├── test_views.py           # View and permission tests
│   ├── test_services.py        # Service function tests
│   └── test_integration.py     # Integration tests
└── e2e/
    └── test_inventory.py       # E2E tests (Playwright)
```

### Test Coverage

The test suite covers:

- ✅ Model creation and validation
- ✅ View permissions (admin-only access)
- ✅ Service functions (adjust_stock, check_alerts, etc.)
- ✅ Integration workflows
- ✅ E2E UI testing
- ✅ Error handling
- ✅ Edge cases (negative stock, corrections, etc.)

### Writing New Tests

**Example: Testing a new service function**

```python
# tests/inventory/test_services.py

def test_new_service_function(product, admin_user):
    """Test new service function."""
    # Arrange
    initial_stock = product.get_stock_for_size('M')
    
    # Act
    result = new_service_function(
        product=product,
        size='M',
        user=admin_user,
    )
    
    # Assert
    product.refresh_from_db()
    assert product.get_stock_for_size('M') == expected_stock
    assert result.success is True
```

---

## API Reference

### Service Functions

#### `adjust_stock()`

Adjust stock for a product and size.

**Signature:**
```python
adjust_stock(
    product: Product,
    size: str,
    quantity: int,
    movement_type: str = 'adjustment',
    reason: str = '',
    notes: str = '',
    user: User = None,
    order: Order = None,
) -> StockMovement
```

**Parameters:**
- `product`: Product instance
- `size`: Size string (e.g., 'S', 'M', 'L')
- `quantity`: Quantity to adjust (positive to add, negative to remove)
- `movement_type`: Type of movement (adjustment, restock, sale, return, etc.)
- `reason`: Reason for movement
- `notes`: Additional notes
- `user`: User performing the adjustment
- `order`: Related order (optional)

**Returns:** `StockMovement` instance

**Raises:** `ValidationError` if adjustment would result in negative stock (unless correction)

**Example:**
```python
movement = adjust_stock(
    product=product,
    size='M',
    quantity=10,
    movement_type='restock',
    reason='received_shipment',
    user=request.user,
)
```

#### `check_stock_alerts()`

Check stock levels and create alerts if necessary.

**Signature:**
```python
check_stock_alerts(product: Product, size: str = None) -> None
```

**Parameters:**
- `product`: Product instance
- `size`: Optional size to check (if None, checks all sizes)

**Returns:** None (creates alerts as side effect)

#### `get_stock_history()`

Get stock movement history for a product.

**Signature:**
```python
get_stock_history(
    product: Product,
    size: str = None,
    limit: int = 50,
) -> QuerySet[StockMovement]
```

**Parameters:**
- `product`: Product instance
- `size`: Optional size filter
- `limit`: Maximum number of records

**Returns:** QuerySet of StockMovement instances

#### `get_inventory_summary()`

Get inventory summary statistics.

**Signature:**
```python
get_inventory_summary() -> dict
```

**Returns:** Dictionary with keys:
- `total_products`: Total number of active products
- `products_low_stock`: Number of products with low stock
- `products_out_of_stock`: Number of out-of-stock products
- `total_stock_value`: Total value of all stock
- `movements_today`: Number of stock movements today
- `active_alerts`: Number of active alerts

---

## Troubleshooting

### Common Issues

#### 1. "Permission Denied" when accessing inventory

**Problem:** Regular users or staff cannot access inventory pages.

**Solution:** This is by design. Only super admin users (`is_superuser=True`) can access inventory. Use the `createsuperadmin` command to create a super admin user.

#### 2. Stock adjustment results in negative stock error

**Problem:** Adjustment fails with "Cannot adjust stock. Current stock is X, adjustment of Y would result in negative stock."

**Solution:** 
- Check current stock level
- Use smaller adjustment quantity
- If this is a correction, use `movement_type='correction'` (will set to 0 instead of negative)

#### 3. Alerts not being created

**Problem:** Low stock alerts are not being created.

**Solution:**
- Check `InventorySettings.enable_low_stock_alerts` is `True`
- Verify stock is below `low_stock_threshold`
- Check that `check_stock_alerts()` is being called after stock adjustments
- Verify alerts aren't already active for the product/size

#### 4. Stock movements not appearing in history

**Problem:** Stock adjustments are made but don't appear in history.

**Solution:**
- Verify `StockMovement` records are being created in the database
- Check that you're viewing the correct product and size
- Verify the `created_at` date is within the time range you're viewing

#### 5. Bulk adjustment not working

**Problem:** Bulk adjustment form submits but no changes occur.

**Solution:**
- Check that products are selected
- Verify quantity is not zero
- Check server logs for errors
- Ensure all selected products have the sizes being adjusted

### Debug Mode

To enable debug logging for inventory operations:

```python
# settings.py
LOGGING = {
    'loggers': {
        'inventory': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}
```

### Database Queries

**Check stock movements:**
```sql
SELECT * FROM stock_movements 
WHERE product_id = 1 
ORDER BY created_at DESC 
LIMIT 10;
```

**Check active alerts:**
```sql
SELECT * FROM inventory_alerts 
WHERE status = 'active' 
ORDER BY created_at DESC;
```

**Check inventory settings:**
```sql
SELECT * FROM inventory_settings WHERE id = 1;
```

---

## Additional Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Django Testing Guide](https://docs.djangoproject.com/en/stable/topics/testing/)
- [Pytest Django](https://pytest-django.readthedocs.io/)
- [Playwright Python](https://playwright.dev/python/)

---

## Changelog

### Version 1.0.0 (Initial Release)

- ✅ Complete inventory management system
- ✅ Stock movement tracking with audit trail
- ✅ Low stock alerts with configurable thresholds
- ✅ Bulk stock adjustments
- ✅ Admin-only access control
- ✅ Comprehensive test suite (unit, integration, E2E)
- ✅ Management command for super admin creation
- ✅ Complete documentation with diagrams

---

**Last Updated:** December 2024  
**Maintained by:** Django NiceCommerce Team

