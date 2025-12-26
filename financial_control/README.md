# Financial Control & Investment Tracking Module

A comprehensive Django Admin module for managing company expenditures (costs) and capital investments (inversiones) with advanced features including multi-currency support, tax/VAT handling, depreciation schedules, and budget alerts.

## Features

### Core Functionality
- **Expenditure Management**: Track all company costs with full audit trail
- **Capital Investment Tracking**: Manage capital investments with depreciation schedules
- **Multi-Currency Support**: Handle transactions in multiple currencies with exchange rates
- **Tax/VAT Handling**: Automatic tax calculation and tracking
- **Depreciation Schedules**: Automatic generation of depreciation entries
- **Budget Alerts**: Real-time budget threshold monitoring via Celery

### Admin Features
- **Advanced List Filters**: Date ranges, departments, cost centers
- **Quick Edits**: `list_editable` for status updates
- **Calculated Fields**: Total with tax, book value, days overdue
- **Performance Optimization**: `raw_id_fields` for high-volume foreign keys
- **Read-Only Periods**: Automatic read-only mode for closed financial periods
- **Summary Dashboard**: Period totals and statistics
- **Permission-Based Access**: Strict access control for investments

## Installation

### 1. Add to INSTALLED_APPS

Add `financial_control` to your `settings.py`:

```python
INSTALLED_APPS = [
    # ... other apps
    'financial_control',
]
```

### 2. Run Migrations

```bash
python manage.py makemigrations financial_control
python manage.py migrate financial_control
```

### 3. Create Initial Data

Create base currency and admin group:

```python
# In Django shell or management command
from financial_control.models import Currency
from django.contrib.auth.models import Group

# Create base currency
Currency.objects.create(
    code='USD',
    name='US Dollar',
    symbol='$',
    exchange_rate=1.0,
    is_base=True
)

# Create admin group (if not exists)
Group.objects.get_or_create(name='admin')
```

### 4. Configure Celery (Optional but Recommended)

Add to your `celery.py`:

```python
from celery import Celery

app = Celery('your_project')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
```

Install Celery:
```bash
pip install celery
```

## Usage

### Creating Expenditures

1. Navigate to **Financial Control > Expenditures**
2. Click **Add Expenditure**
3. Fill in required fields:
   - Description
   - Category
   - Amount
   - Currency
   - Tax Rate
   - Expense Date
   - Status

The system will automatically:
- Generate a unique reference number (EXP-YYYY-NNNN)
- Calculate tax amount
- Calculate total amount (amount + tax)
- Set financial period based on expense date

### Creating Capital Investments

1. Navigate to **Financial Control > Capital Investments** (admin only)
2. Click **Add Capital Investment**
3. Fill in investment details including:
   - Depreciation method
   - Useful life (years)
   - Residual value

The system will automatically:
- Generate reference number (INV-YYYY-NNNN)
- Calculate annual depreciation
- Generate depreciation schedules

### Budget Alerts

When an expenditure or investment is approved/paid, the system automatically:
1. Checks if category has a budget limit
2. Calculates total spend for the period
3. Triggers Celery task to check thresholds:
   - **Warning**: 80% of budget
   - **Critical**: 95% of budget
4. Sends email alerts to admin users

### Financial Periods

Financial periods are automatically set based on dates:
- Format: `YYYY-QN` (e.g., `2024-Q1`)
- Quarters: Q1 (Jan-Mar), Q2 (Apr-Jun), Q3 (Jul-Sep), Q4 (Oct-Dec)

To close a period:
1. Set `is_closed = True` on expenditures/investments
2. All fields become read-only
3. Prevents accidental modifications

## Admin Customization

### List Filters

The module includes custom filters:
- **Date Range Filter**: Today, This Week, This Month, This Quarter, This Year, Last Month, Last Quarter, Last Year
- **Department Filter**: Filter by department/cost center
- **Status Filter**: Filter by approval/payment status

### Calculated Fields

Display fields include:
- `total_with_tax`: Total amount with currency symbol
- `book_value`: Current book value for investments
- `days_overdue`: Days past due date (color-coded)

### Quick Actions

Bulk actions available:
- **Approve Expenditures**: Bulk approve pending items
- **Mark as Paid**: Bulk mark approved items as paid
- **Export to CSV**: Export selected records

## Security & Permissions

### Permission Structure

- **Expenditures**: All staff can view, only admins can approve
- **Capital Investments**: Only admin group can access
- **Depreciation Schedules**: Auto-generated, read-only

### Custom Permissions

```python
# In models.py
permissions = [
    ('approve_expenditure', 'Can approve expenditures'),
    ('view_financial_reports', 'Can view financial reports'),
    ('approve_investment', 'Can approve capital investments'),
]
```

### Access Control

The `CapitalInvestmentAdmin` implements strict access control:
- Only superusers or users in 'admin' group can access
- All CRUD operations are permission-checked

## API & Integration

### Celery Tasks

```python
from financial_control.tasks import check_budget_threshold, generate_depreciation_schedules

# Check budget (async)
check_budget_threshold.delay(expenditure_id)

# Generate depreciation schedules
generate_depreciation_schedules.delay(investment_id)
```

### Template Tags

```django
{% load financial_tags %}

{# Summary widget #}
{% financial_summary_widget period="2024-Q1" department="IT" %}

{# Period total #}
{% period_total_spend "2024-Q1" %}

{# Budget usage #}
{% category_budget_usage category.id %}
```

## Models Reference

### Currency
- Multi-currency support with exchange rates
- Base currency designation
- Active/inactive status

### CostCategory
- Hierarchical categories (parent/child)
- Budget limits per category
- Department assignment

### Expenditure
- Full expense tracking
- Status workflow: Draft → Pending → Approved → Paid
- Tax calculation
- Vendor tracking
- Accountability (created_by, approved_by)

### CapitalInvestment
- Investment tracking
- Depreciation methods:
  - Straight Line (default)
  - Declining Balance
  - Units of Production
  - Sum of Years Digits
- Book value calculation
- Accumulated depreciation

### DepreciationSchedule
- Monthly depreciation entries
- Auto-generated from investment
- Posted status tracking

## Best Practices

1. **Always set budget limits** on categories for budget alerts
2. **Use financial periods** consistently for reporting
3. **Close periods** after reconciliation to prevent modifications
4. **Set depreciation start dates** for accurate book values
5. **Use raw_id_fields** for better performance with large datasets
6. **Configure Celery** for async budget checks

## Troubleshooting

### Budget Alerts Not Sending

1. Check Celery is running: `celery -A your_project worker -l info`
2. Verify email settings in `settings.py`
3. Check admin users have email addresses
4. Review logs: `logger.warning()` messages

### Depreciation Not Calculating

1. Ensure `depreciation_start_date` is set
2. Verify `useful_life_years` > 0
3. Check `depreciation_method` is valid
4. Run `generate_depreciation_schedules` task manually

### Performance Issues

1. Use `raw_id_fields` for foreign keys
2. Add database indexes (already included in models)
3. Use `select_related()` in custom queries
4. Consider pagination for large lists

## Support

For issues or questions, check:
- Model docstrings for field descriptions
- Admin class docstrings for customization options
- Task functions for async operations

## License

This module is part of the Django e-commerce project.

