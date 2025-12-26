# Generate Product Images

This script generates placeholder product images for testing your NiceCommerce application.

## Prerequisites

1. **Install Pillow** (if not already installed):
   ```bash
   pip install Pillow
   ```
   
   Or if using a virtual environment:
   ```bash
   pip install -r requirements.txt
   ```
   (Pillow is already in requirements.txt)

## Usage

1. **Run the script:**
   ```bash
   python generate_product_images.py
   ```

2. **The script will:**
   - Create `media/products/` directory if it doesn't exist
   - Generate 30 placeholder images (800x1000 pixels)
   - Save all images as JPEG files

3. **Output location:**
   ```
   media/products/
   ├── white-tshirt-1.jpg
   ├── white-tshirt-2.jpg
   ├── black-tshirt-1.jpg
   └── ... (all product images)
   ```

## What Gets Generated

The script creates colorful placeholder images with:
- **Gradient backgrounds** matching product colors
- **Simple product shapes** (T-shirts, jeans, sneakers, etc.)
- **Product name labels** at the bottom
- **Realistic dimensions** (800x1000px) suitable for product displays

## Image List

The script generates images for all products in `populate_test_data.sql`:

- **T-Shirts**: 5 images (white, black, graphic)
- **Hoodies**: 5 images (gray, black, red)
- **Jeans**: 5 images (blue, black, vintage)
- **Sneakers**: 5 images (white, running, retro)
- **Jackets**: 3 images (denim, bomber)
- **Accessories**: 3 images (cap, backpack)
- **Shorts**: 2 images (athletic, cargo)
- **Dresses**: 3 images (floral, black)

**Total: 30 images**

## Troubleshooting

### "ModuleNotFoundError: No module named 'PIL'"

**Solution:** Install Pillow:
```bash
pip install Pillow
```

### "Permission denied" when creating media directory

**Solution:** Ensure you have write permissions in the project directory, or create the directory manually:
```bash
mkdir -p media/products
```

### Images look different on different systems

The script tries to use system fonts, but falls back to default fonts if not available. The images will still be generated, but text appearance may vary.

## Next Steps

After generating images:

1. **Run the SQL script** to populate the database:
   ```bash
   mysql -u nicecommerce -pnicecommerce nicecommerce < populate_test_data.sql
   ```

2. **Verify images are accessible:**
   - Start your Django development server
   - Check that images load at `/media/products/[filename].jpg`

3. **Test your application:**
   - Browse products in the frontend
   - Check product detail pages
   - Verify images display correctly in the admin panel

## Customization

You can modify the script to:
- Change image dimensions (edit `IMAGE_WIDTH` and `IMAGE_HEIGHT`)
- Adjust colors (edit `COLOR_PALETTES`)
- Add more product types
- Change image quality (edit the `quality=85` parameter)

