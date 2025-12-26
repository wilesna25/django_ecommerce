# Financial Control Module - Quick Setup Guide

## Installation Steps

### 1. Add to Settings

Edit `nicecommerce/settings/base.py`:

```python
INSTALLED_APPS = [
    # ... existing apps
    'financial_control',
]

# Optional: Celery Configuration (for budget alerts)
CELERY_BROKER_URL = 'redis://localhost:6379/0'  # or your broker URL
CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'
```

### 2. Install Dependencies

```bash
# Required
pip install django

# Optional but recommended for depreciation calculations
pip install python-dateutil

# Optional for async budget alerts
pip install celery redis
```

### 3. Run Migrations

```bash
python manage.py makemigrations financial_control
python manage.py migrate financial_control
```

### 4. Create Initial Data

Run this in Django shell (`python manage.py shell`):

```python
from financial_control.models import Currency
from django.contrib.auth.models import Group, User

# Create base currency (COP - Colombian Pesos)
Currency.objects.get_or_create(
    code='COP',
    defaults={
        'name': 'Colombian Peso',
        'symbol': '$',
        'exchange_rate': 1.0,
        'is_base': True,
        'is_active': True
    }
)

# Create additional currencies (example)
Currency.objects.get_or_create(
    code='USD',
    defaults={
        'name': 'US Dollar',
        'symbol': 'US$',
        'exchange_rate': 0.000240,  # Example: 1 USD ≈ 4167 COP
        'is_base': False,
        'is_active': True
    }
)

Currency.objects.get_or_create(
    code='EUR',
    defaults={
        'name': 'Euro',
        'symbol': '€',
        'exchange_rate': 0.000220,  # Example: 1 EUR ≈ 4545 COP
        'is_base': False,
        'is_active': True
    }
)

# Create admin group
admin_group, created = Group.objects.get_or_create(name='admin')
if created:
    print("Admin group created. Add users to this group for investment access.")

# Create sample cost categories
from financial_control.models import CostCategory

categories = [
    {'name': 'Office Supplies', 'code': 'OFF-SUP', 'department': 'Administration'},
    {'name': 'IT Equipment', 'code': 'IT-EQP', 'department': 'IT'},
    {'name': 'Marketing', 'code': 'MKT', 'department': 'Marketing'},
    {'name': 'Travel', 'code': 'TRV', 'department': 'Operations'},
]

for cat_data in categories:
    CostCategory.objects.get_or_create(
        code=cat_data['code'],
        defaults=cat_data
    )

print("Initial setup complete!")
```

### 5. Configure Celery (Optional)

If you want async budget alerts, create/update `celery.py` in your project root:

```python
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nicecommerce.settings.base')

app = Celery('nicecommerce')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
```

Start Celery worker:
```bash
celery -A nicecommerce worker -l info
```

### 6. Access Admin

1. Navigate to `/admin/`
2. You'll see:
   - **Currencies**: Manage currencies and exchange rates
   - **Cost Categories**: Organize expenditures
   - **Expenditures**: Track all costs
   - **Capital Investments**: Manage investments (admin only)
   - **Depreciation Schedules**: View depreciation entries

## Quick Start Examples

### Create an Expenditure

```python
from financial_control.models import Expenditure, CostCategory, Currency
from django.contrib.auth.models import User
from decimal import Decimal

category = CostCategory.objects.first()
currency = Currency.objects.get(code='USD')
user = User.objects.first()

expenditure = Expenditure.objects.create(
    description='Office supplies purchase',
    category=category,
    amount=Decimal('500.00'),
    currency=currency,
    tax_rate=Decimal('21.00'),  # 21% VAT
    expense_date=timezone.now().date(),
    status='pending',
    department='Administration',
    created_by=user,
    vendor='Office Depot'
)

print(f"Created: {expenditure.reference_number}")
print(f"Total with tax: {expenditure.total_amount}")
```

### Create a Capital Investment

```python
from financial_control.models import CapitalInvestment

investment = CapitalInvestment.objects.create(
    name='New Server Equipment',
    description='Dell PowerEdge server for production',
    category=category,
    initial_cost=Decimal('5000.00'),
    currency=currency,
    tax_rate=Decimal('21.00'),
    depreciation_method='straight_line',
    useful_life_years=5,
    residual_value=Decimal('500.00'),
    depreciation_start_date=timezone.now().date(),
    investment_date=timezone.now().date(),
    status='approved',
    department='IT',
    created_by=user,
    approved_by=user
)

print(f"Created: {investment.reference_number}")
print(f"Annual depreciation: {investment.annual_depreciation}")
print(f"Book value: {investment.book_value}")
```

## Testing

Run tests (if you create them):

```bash
python manage.py test financial_control
```

## Troubleshooting

### "No module named 'financial_control'"
- Ensure app is in `INSTALLED_APPS`
- Check app directory structure is correct

### "Table doesn't exist"
- Run migrations: `python manage.py migrate`

### Budget alerts not working
- Check Celery is running
- Verify email settings in settings.py
- Check admin users have email addresses

### Permission denied for investments
- Add user to 'admin' group
- Or make user a superuser

## Next Steps

1. **Customize Categories**: Create your own cost categories
2. **Set Budget Limits**: Add budget limits to categories for alerts
3. **Configure Email**: Set up email backend for budget alerts
4. **Create Reports**: Use template tags for custom reports
5. **Integrate**: Connect with other modules (orders, inventory, etc.)

For detailed documentation, see `financial_control/README.md`.

