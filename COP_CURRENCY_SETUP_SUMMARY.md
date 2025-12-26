# COP Currency Setup - Summary

## Changes Made

### 1. Management Command Created
- **File**: `financial_control/management/commands/setup_cop_currency.py`
- **Purpose**: Automatically sets up COP (Colombian Pesos) as the base currency
- **Usage**: `python manage.py setup_cop_currency`

### 2. Model Updates
- **File**: `financial_control/models.py`
- **Changes**:
  - `Expenditure.currency`: Changed from `default=1` to `null=True, blank=True` with automatic default in `save()` method
  - `CapitalInvestment.currency`: Changed from `default=1` to `null=True, blank=True` with automatic default in `save()` method
  - Both models now automatically set the base currency (COP) if no currency is provided

### 3. Form Updates
- **File**: `admin_panel/forms.py`
- **Changes**:
  - `ExpenditureForm`: Currency field defaults to base currency (COP) for new records
  - `CapitalInvestmentForm`: Currency field defaults to base currency (COP) for new records
  - Both forms now explicitly set `currency.required = True`

### 4. Documentation Updates
- **File**: `FINANCIAL_CONTROL_SETUP.md`: Updated to use COP instead of USD
- **File**: `SETUP_COP_CURRENCY.md`: New comprehensive guide for COP setup

## Next Steps

### 1. Run the Setup Command

Activate your virtual environment and run:

```bash
# Activate virtual environment (Windows)
venv\Scripts\activate

# Run the setup command
python manage.py setup_cop_currency
```

This will:
- Set COP as the base currency (exchange_rate = 1.0)
- Create/update COP with symbol "$"
- Optionally create USD and EUR with example exchange rates

### 2. Create Migration (if needed)

If you need to migrate existing data:

```bash
python manage.py makemigrations financial_control
python manage.py migrate financial_control
```

**Note**: The currency fields are now nullable, so existing records without a currency will automatically get COP assigned when saved.

### 3. Verify Setup

Check that COP is set as base currency:

```python
from financial_control.models import Currency

base_currency = Currency.objects.filter(is_base=True).first()
print(f"Base currency: {base_currency.code} ({base_currency.name})")
```

## How It Works

1. **Base Currency**: COP is set with `is_base=True` and `exchange_rate=1.0`
2. **Automatic Defaults**: When creating expenditures/investments:
   - Forms default to COP for new records
   - Models automatically assign COP if currency is not provided
3. **Exchange Rates**: Other currencies have exchange rates relative to COP
   - Example: 1 USD = 0.000240 COP (meaning 1 USD ≈ 4167 COP)

## Important Notes

- **Symbol**: COP uses "$" symbol (same as USD). You may want to use "COP$" or "Col$" for clarity
- **Exchange Rates**: The example rates in the command are approximate. Update them with current market rates
- **Only One Base**: The system ensures only one currency can be `is_base=True`
- **Existing Data**: Existing records will get COP assigned automatically when saved

## Testing

After setup, test by:
1. Creating a new expenditure - should default to COP
2. Creating a new investment - should default to COP
3. Verifying base currency is COP in admin panel

