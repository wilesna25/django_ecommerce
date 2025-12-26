# Test Data Population Guide

This guide explains how to populate your NiceCommerce database with test data for development and testing.

## SQL Script Method

### Using the SQL Script

1. **Make sure your database is set up and migrations are applied:**
   ```bash
   python manage.py migrate
   ```

2. **Run the SQL script:**
   
   **Option A: Using Python script (Recommended for Windows/PowerShell):**
   ```bash
   # Activate virtual environment first
   .\venv\Scripts\Activate.ps1  # PowerShell
   # or
   venv\Scripts\activate.bat     # CMD
   
   # Run the script
   python run_sql_script.py
   ```
   
   **Option B: Using MySQL command line (Linux/macOS/Git Bash):**
   ```bash
   mysql -u nicecommerce -pnicecommerce nicecommerce < populate_test_data.sql
   ```
   
   **Option C: Using PowerShell (Windows):**
   ```powershell
   Get-Content populate_test_data.sql | mysql -u nicecommerce -pnicecommerce nicecommerce
   ```
   (Note: Requires mysql to be in PATH)
   
   **Option D: Using Docker (if using docker-compose):**
   ```bash
   docker-compose exec db mysql -u nicecommerce -pnicecommerce nicecommerce < populate_test_data.sql
   ```
   
   **Option E: Using MySQL client interactively:**
   ```bash
   mysql -u nicecommerce -pnicecommerce nicecommerce
   ```
   Then in MySQL:
   ```sql
   source populate_test_data.sql;
   ```

3. **Verify the data:**
   ```bash
   python manage.py shell
   ```
   ```python
   from products.models import Category, Product
   print(f"Categories: {Category.objects.count()}")
   print(f"Products: {Product.objects.count()}")
   ```

## What's Included

The script creates:

- **8 Categories:**
  - T-Shirts
  - Hoodies
  - Jeans
  - Sneakers
  - Jackets
  - Accessories
  - Shorts
  - Dresses

- **20 Products** with:
  - Realistic names, descriptions, and prices
  - Multiple size options with stock quantities
  - JSON fields properly formatted (images, sizes, size_guide, occasions_of_use)
  - Some products marked as "drops" with future release dates
  - Mix of active products and limited editions

## Alternative: Django Management Command

If you prefer using Django's ORM instead of raw SQL, you can create a management command:

```bash
python manage.py shell
```

Then run:
```python
from products.models import Category, Product
from django.utils import timezone
from datetime import timedelta
import json

# Create categories
categories_data = [
    {'name': 'T-Shirts', 'slug': 't-shirts', 'description': 'Comfortable t-shirts'},
    {'name': 'Hoodies', 'slug': 'hoodies', 'description': 'Warm hoodies'},
    # ... add more
]

for cat_data in categories_data:
    Category.objects.get_or_create(**cat_data)

# Create products
# ... (similar pattern)
```

## Notes

- The script uses `NOW()` for timestamps, which will use the current server time
- JSON fields are properly formatted for MySQL
- Foreign keys are resolved using subqueries to ensure data integrity
- Some products have limited stock to test inventory features
- Some products are marked as "drops" with future release dates

## Troubleshooting

If you encounter errors:

1. **Check database connection:**
   ```bash
   python manage.py dbshell
   ```

2. **Verify table names:**
   - Categories table: `categories`
   - Products table: `products`

3. **Check JSON syntax:** MySQL 5.7+ supports JSON fields. Ensure your MySQL version is compatible.

4. **Clear existing data (if needed):**
   ```sql
   DELETE FROM products;
   DELETE FROM categories;
   ```

## Customization

You can modify the script to:
- Add more categories or products
- Change prices, stock levels, or descriptions
- Adjust release dates for drop products
- Add more image URLs (update the JSON arrays)

