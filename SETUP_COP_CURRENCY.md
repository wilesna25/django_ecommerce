# Setup COP (Colombian Pesos) as Base Currency

This guide explains how to set up COP (Colombian Pesos) as the base currency for the entire project.

## Quick Setup

Run the management command to automatically set up COP:

```bash
python manage.py setup_cop_currency
```

This command will:
1. Set COP as the base currency (exchange_rate = 1.0)
2. Create or update COP currency with symbol "$"
3. Optionally create USD and EUR with example exchange rates
4. Ensure only one base currency exists

## Manual Setup

If you prefer to set it up manually, run this in Django shell:

```python
from financial_control.models import Currency
from decimal import Decimal

# Remove any existing base currency
Currency.objects.filter(is_base=True).update(is_base=False)

# Create or update COP as base currency
cop_currency, created = Currency.objects.get_or_create(
    code='COP',
    defaults={
        'name': 'Colombian Peso',
        'symbol': '$',
        'exchange_rate': Decimal('1.000000'),
        'is_base': True,
        'is_active': True
    }
)

if not created:
    # Update existing COP
    cop_currency.name = 'Colombian Peso'
    cop_currency.symbol = '$'
    cop_currency.exchange_rate = Decimal('1.000000')
    cop_currency.is_base = True
    cop_currency.is_active = True
    cop_currency.save()

print(f"COP currency set up successfully. ID: {cop_currency.id}")
```

## Exchange Rates

After setting up COP, you can add other currencies with their exchange rates to COP:

```python
# Example: USD
Currency.objects.get_or_create(
    code='USD',
    defaults={
        'name': 'US Dollar',
        'symbol': 'US$',
        'exchange_rate': Decimal('0.000240'),  # 1 USD = 0.000240 COP (example: 1 USD ≈ 4167 COP)
        'is_base': False,
        'is_active': True
    }
)

# Example: EUR
Currency.objects.get_or_create(
    code='EUR',
    defaults={
        'name': 'Euro',
        'symbol': '€',
        'exchange_rate': Decimal('0.000220'),  # 1 EUR = 0.000220 COP (example: 1 EUR ≈ 4545 COP)
        'is_base': False,
        'is_active': True
    }
)
```

**Note:** Exchange rates are examples. Update them with current market rates.

## How It Works

- **Base Currency**: COP is set as `is_base=True` with `exchange_rate=1.0`
- **Other Currencies**: Exchange rates are relative to COP (e.g., 1 USD = X COP)
- **Automatic Defaults**: When creating expenditures/investments, COP is automatically selected if no currency is specified
- **Conversion**: All amounts are stored in their original currency, but can be converted to COP using `total_in_base_currency` property

## Verification

To verify COP is set up correctly:

```python
from financial_control.models import Currency

base_currency = Currency.objects.filter(is_base=True).first()
if base_currency:
    print(f"Base currency: {base_currency.code} ({base_currency.name})")
    print(f"Symbol: {base_currency.symbol}")
    print(f"Exchange rate: {base_currency.exchange_rate}")
else:
    print("No base currency found. Run setup_cop_currency command.")
```

## Updating Exchange Rates

To update exchange rates for other currencies:

```python
from financial_control.models import Currency
from decimal import Decimal

# Update USD rate (example: current rate might be different)
usd = Currency.objects.get(code='USD')
usd.exchange_rate = Decimal('0.000250')  # Update with current rate
usd.save()
```

## Important Notes

1. **Only one base currency**: The system ensures only one currency can be `is_base=True`
2. **Exchange rates**: Should be updated regularly to reflect current market rates
3. **Symbol**: COP uses "$" symbol (same as USD). Consider using "COP$" or "Col$" if needed for clarity
4. **All new records**: Will default to COP if no currency is specified

