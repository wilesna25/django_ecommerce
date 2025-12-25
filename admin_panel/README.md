# Modern Admin Dashboard for NiceCommerce

A comprehensive, modern admin dashboard built with Django, featuring all essential e-commerce management tools.

## Features

### 1. **Dynamic Inventory Management**
- **Products Table** with inline editing for name, price, and stock
- **Quick Add Modal** for rapid product creation with validation
- **Bulk Delete** with confirmation popover
- **Live/Draft Status** badges with toggle switches
- **Category Filtering** and search functionality

### 2. **Data Synchronization**
- Visual indicators showing **Live** vs **Draft** status
- Real-time stock level monitoring
- Database-to-UI consistency with immediate updates

### 3. **Navigation**
- Persistent sidebar with icons for:
  - Dashboard
  - Products (Inventory)
  - Orders
  - Customers
  - Analytics
  - Audit Logs

### 4. **Modern UI/UX**
- High-contrast color palette (Slate & Emerald)
- Responsive data tables with pagination
- Clean, minimalist design (Vercel/Stripe-inspired)
- Tailwind CSS for styling

### 5. **Audit Logs & RBAC**
- Comprehensive activity logging for:
  - Product changes (create, update, delete, price changes)
  - Stock level changes
  - User actions
  - Order modifications
- Role-Based Access Control (RBAC) with decorators:
  - `@staff_required` - Staff members only
  - `@admin_required` - Superusers only
  - `@role_required` - Specific staff roles

### 6. **Low-Stock Automated Alerts**
- Automatic detection when stock falls below threshold (default: 10)
- Visual badges on product listings
- Email notifications (configurable)
- Slack integration (optional)
- Alert resolution tracking

### 7. **Batch Image Processing & Optimization**
- Image optimization utilities in `utils.py`
- Automatic compression and WebP conversion
- Batch processing for multiple product images
- PIL/Pillow integration

### 8. **Revenue & Conversion Analytics**
- Real-time dashboard metrics:
  - Total revenue
  - Daily/weekly/monthly trends
  - Conversion rates
  - Average order value
- Interactive charts using Chart.js:
  - Sales trend line charts
  - Monthly revenue bar charts
- Top products by revenue
- Sparkline visualizations

### 9. **Global Search (Command Palette)**
- **Ctrl+K** (or Cmd+K) keyboard shortcut
- Search across:
  - Products (by name, SKU)
  - Orders (by order number)
  - Customers (by email, name)
- Instant results with click-to-navigate
- Overlay interface

## Database Schema Mapping

| UI Element | Database Column | Data Type |
|------------|----------------|-----------|
| Product Title | `name` | VARCHAR(255) |
| Price Tag | `price` | DECIMAL(10,2) |
| Stock Badge | `sizes` (JSON) | INTEGER (sum) |
| Category Chip | `category_id` | FOREIGN KEY |
| Toggle Switch | `is_active` | BOOLEAN |

## Installation & Setup

### 1. Run Migrations
```bash
python manage.py makemigrations admin_panel
python manage.py migrate
```

### 2. Configure Settings
Add to your `.env` file:
```env
# Low Stock Alerts
LOW_STOCK_THRESHOLD=10
LOW_STOCK_EMAIL_ENABLED=True
LOW_STOCK_EMAIL_RECIPIENTS=admin@example.com,procurement@example.com

# Optional: Slack Integration
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

### 3. Access the Dashboard
Navigate to: `/admin-panel/`

**Note:** You must be a staff member or superuser to access.

## API Endpoints

### Products
- `GET /admin-panel/products/` - List products with filters
- `POST /admin-panel/products/quick-add/` - Quick add product
- `POST /admin-panel/products/<id>/update/` - Inline update
- `POST /admin-panel/products/bulk-delete/` - Bulk delete

### Search
- `GET /admin-panel/search/?q=<query>` - Global search

### Other
- `GET /admin-panel/` - Dashboard
- `GET /admin-panel/orders/` - Orders list
- `GET /admin-panel/customers/` - Customers list
- `GET /admin-panel/analytics/` - Analytics dashboard
- `GET /admin-panel/audit-logs/` - Audit logs

## Usage Examples

### Inline Editing
Click on any editable field (name, price, stock) in the products table to edit inline. Press Enter or click outside to save.

### Quick Add Product
1. Click "Quick Add Product" button
2. Fill in required fields (Name, Category, Price)
3. Optionally set stock level and description
4. Toggle "Publish immediately" if needed
5. Click "Add Product"

### Bulk Delete
1. Select products using checkboxes
2. Click "Delete Selected" button
3. Confirm deletion

### Global Search
1. Press `Ctrl+K` (or `Cmd+K` on Mac)
2. Type your search query
3. Click on a result to navigate

## Customization

### Changing Low Stock Threshold
Update in settings or `.env`:
```python
LOW_STOCK_THRESHOLD = 20  # Default is 10
```

### Adding Custom Activity Logs
```python
from admin_panel.utils import log_activity

log_activity(
    user=request.user,
    activity_type='product_price_changed',
    title='Price Updated',
    description='Product price changed from $10 to $15',
    object_type='Product',
    object_id=product.id,
    old_values={'price': '10.00'},
    new_values={'price': '15.00'}
)
```

### Image Processing
```python
from admin_panel.utils import optimize_image, batch_process_images

# Optimize single image
optimized_jpeg, optimized_webp = optimize_image(image_file, max_width=1200, quality=85)

# Batch process
urls = batch_process_images(product, image_files)
```

## Security

- All views require authentication
- Staff-only access enforced via decorators
- CSRF protection on all POST requests
- Audit logging for all critical actions
- Permission checks before bulk operations

## Performance

- Pagination on all list views (20 items per page)
- Database indexes on frequently queried fields
- Efficient queryset optimization with `select_related`
- Cached analytics data (via AnalyticsCache model)

## Future Enhancements

- [ ] Real-time notifications via WebSockets
- [ ] Advanced filtering and sorting
- [ ] Export functionality (CSV, Excel)
- [ ] Product image drag-and-drop upload
- [ ] Advanced analytics with date range picker
- [ ] Custom dashboard widgets
- [ ] Multi-language support

## Troubleshooting

### Images not optimizing
- Ensure Pillow is installed: `pip install Pillow`

### Low stock alerts not sending
- Check email configuration in settings
- Verify `LOW_STOCK_EMAIL_ENABLED=True`
- Check email backend configuration

### Command palette not working
- Ensure JavaScript is enabled
- Check browser console for errors
- Verify CSRF token is present

## Support

For issues or questions, please refer to the main project documentation or create an issue in the repository.

