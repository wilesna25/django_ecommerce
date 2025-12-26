# Inventory Management App

Complete inventory management system for Django NiceCommerce.

## Features

- ✅ Admin-only access control
- ✅ Real-time stock tracking
- ✅ Stock movement audit trail
- ✅ Low stock alerts
- ✅ Bulk stock adjustments
- ✅ Stock history and reporting
- ✅ Configurable thresholds

## Quick Start

1. **Create migrations:**
   ```bash
   python manage.py makemigrations inventory
   python manage.py migrate
   ```

2. **Create a super admin user:**
   ```bash
   python manage.py createsuperadmin
   ```

3. **Access inventory management:**
   - Navigate to `/admin-panel/inventory/`
   - Login as super admin

## Documentation

See [INVENTORY_SYSTEM_DOCUMENTATION.md](../INVENTORY_SYSTEM_DOCUMENTATION.md) for complete documentation.

## Testing

```bash
# Run all inventory tests
pytest tests/inventory/

# Run with coverage
pytest tests/inventory/ --cov=inventory --cov-report=html

# Run E2E tests
pytest tests/e2e/test_inventory.py --browser chromium
```

## Models

- `StockMovement`: Tracks all stock movements
- `InventorySettings`: Global inventory settings (singleton)
- `InventoryAlert`: Low stock and other alerts

## Views

All views require `@admin_required` decorator (super admin only).

- `inventory_list`: List all products with stock
- `inventory_detail`: Product inventory details with history
- `inventory_adjust`: Adjust stock for a product
- `inventory_bulk_adjust`: Bulk stock adjustments
- `inventory_alerts`: View and manage alerts
- `inventory_settings`: Configure inventory settings

## Services

- `adjust_stock()`: Adjust stock and create movement record
- `bulk_adjust_stock()`: Bulk stock adjustments
- `check_stock_alerts()`: Check and create alerts
- `get_stock_history()`: Get movement history
- `get_inventory_summary()`: Get summary statistics

## Signals

- Automatically creates stock movements when orders are paid
- Automatically restores stock when orders are cancelled

## License

Part of Django NiceCommerce project.

