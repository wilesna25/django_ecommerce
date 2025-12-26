"""
Generate placeholder product images for testing.

This script creates colorful placeholder images for all products
mentioned in populate_test_data.sql.

Requirements:
    pip install Pillow

Usage:
    python generate_product_images.py
"""

import os
from PIL import Image, ImageDraw, ImageFont
import random
from pathlib import Path

# Base directory (project root)
BASE_DIR = Path(__file__).resolve().parent
MEDIA_DIR = BASE_DIR / 'media' / 'products'

# Create media/products directory if it doesn't exist
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

# Image dimensions
IMAGE_WIDTH = 800
IMAGE_HEIGHT = 1000

# Color palettes for different product types
COLOR_PALETTES = {
    'tshirt': {
        'white': [(255, 255, 255), (240, 240, 240), (220, 220, 220)],
        'black': [(30, 30, 30), (50, 50, 50), (70, 70, 70)],
        'graphic': [(100, 150, 200), (150, 100, 200), (200, 150, 100)]
    },
    'hoodie': {
        'gray': [(120, 120, 120), (140, 140, 140), (100, 100, 100)],
        'black': [(20, 20, 20), (40, 40, 40), (60, 60, 60)],
        'red': [(180, 50, 50), (200, 70, 70), (160, 30, 30)]
    },
    'jeans': {
        'blue': [(50, 80, 150), (60, 90, 160), (40, 70, 140)],
        'black': [(30, 30, 30), (40, 40, 40), (50, 50, 50)],
        'vintage': [(80, 100, 120), (90, 110, 130), (70, 90, 110)]
    },
    'sneakers': {
        'white': [(250, 250, 250), (240, 240, 240), (230, 230, 230)],
        'running': [(100, 150, 200), (120, 170, 220), (80, 130, 180)],
        'retro': [(200, 150, 100), (220, 170, 120), (180, 130, 80)]
    },
    'jacket': {
        'denim': [(60, 90, 140), (70, 100, 150), (50, 80, 130)],
        'bomber': [(80, 100, 120), (90, 110, 130), (70, 90, 110)]
    },
    'accessories': {
        'cap': [(150, 100, 50), (170, 120, 70), (130, 80, 30)],
        'backpack': [(100, 120, 140), (110, 130, 150), (90, 110, 130)]
    },
    'shorts': {
        'athletic': [(50, 100, 150), (60, 110, 160), (40, 90, 140)],
        'cargo': [(80, 100, 80), (90, 110, 90), (70, 90, 70)]
    },
    'dress': {
        'floral': [(200, 150, 180), (220, 170, 200), (180, 130, 160)],
        'black': [(30, 30, 30), (40, 40, 40), (50, 50, 50)]
    }
}


def generate_gradient_background(width, height, colors):
    """Generate a gradient background with given colors."""
    img = Image.new('RGB', (width, height), colors[0])
    draw = ImageDraw.Draw(img)
    
    # Create gradient effect
    steps = height
    for i in range(steps):
        # Interpolate between colors
        ratio = i / steps
        if len(colors) == 2:
            r = int(colors[0][0] * (1 - ratio) + colors[1][0] * ratio)
            g = int(colors[0][1] * (1 - ratio) + colors[1][1] * ratio)
            b = int(colors[0][2] * (1 - ratio) + colors[1][2] * ratio)
        else:
            # Use middle color for gradient
            mid = len(colors) // 2
            if ratio < 0.5:
                r = int(colors[0][0] * (1 - ratio * 2) + colors[mid][0] * ratio * 2)
                g = int(colors[0][1] * (1 - ratio * 2) + colors[mid][1] * ratio * 2)
                b = int(colors[0][2] * (1 - ratio * 2) + colors[mid][2] * ratio * 2)
            else:
                r = int(colors[mid][0] * (1 - (ratio - 0.5) * 2) + colors[-1][0] * (ratio - 0.5) * 2)
                g = int(colors[mid][1] * (1 - (ratio - 0.5) * 2) + colors[-1][1] * (ratio - 0.5) * 2)
                b = int(colors[mid][2] * (1 - (ratio - 0.5) * 2) + colors[-1][2] * (ratio - 0.5) * 2)
        
        draw.rectangle([(0, i), (width, i + 1)], fill=(r, g, b))
    
    return img


def add_product_shape(draw, width, height, product_type, filename=''):
    """Add a simple shape representing the product."""
    center_x = width // 2
    center_y = height // 2
    
    if product_type in ['tshirt', 'hoodie']:
        # T-shirt/hoodie shape
        # Body
        draw.ellipse([center_x - 200, center_y - 150, center_x + 200, center_y + 300], 
                    fill=(255, 255, 255, 180), outline=(200, 200, 200))
        # Sleeves
        draw.ellipse([center_x - 280, center_y - 50, center_x - 200, center_y + 100], 
                    fill=(255, 255, 255, 180), outline=(200, 200, 200))
        draw.ellipse([center_x + 200, center_y - 50, center_x + 280, center_y + 100], 
                    fill=(255, 255, 255, 180), outline=(200, 200, 200))
        # Neck
        if product_type == 'hoodie':
            draw.ellipse([center_x - 60, center_y - 150, center_x + 60, center_y - 50], 
                        fill=(255, 255, 255, 200), outline=(200, 200, 200))
            # Hood
            draw.arc([center_x - 100, center_y - 250, center_x + 100, center_y - 150], 
                     start=180, end=0, fill=(255, 255, 255, 200))
    
    elif product_type in ['jeans', 'shorts']:
        # Pants/shorts shape
        # Waist
        draw.rectangle([center_x - 150, center_y - 200, center_x + 150, center_y - 100], 
                      fill=(255, 255, 255, 180), outline=(200, 200, 200))
        # Legs
        leg_length = 400 if product_type == 'jeans' else 200
        draw.rectangle([center_x - 80, center_y - 100, center_x - 20, center_y + leg_length], 
                      fill=(255, 255, 255, 180), outline=(200, 200, 200))
        draw.rectangle([center_x + 20, center_y - 100, center_x + 80, center_y + leg_length], 
                      fill=(255, 255, 255, 180), outline=(200, 200, 200))
    
    elif product_type == 'sneakers':
        # Shoe shape
        draw.ellipse([center_x - 200, center_y, center_x + 200, center_y + 200], 
                    fill=(255, 255, 255, 180), outline=(200, 200, 200))
        # Sole
        draw.ellipse([center_x - 180, center_y + 150, center_x + 180, center_y + 220], 
                    fill=(150, 150, 150, 200), outline=(100, 100, 100))
    
    elif product_type == 'jacket':
        # Jacket shape
        draw.ellipse([center_x - 220, center_y - 100, center_x + 220, center_y + 350], 
                    fill=(255, 255, 255, 180), outline=(200, 200, 200))
        # Collar
        draw.polygon([(center_x - 100, center_y - 100), (center_x, center_y - 150), 
                     (center_x + 100, center_y - 100)], 
                    fill=(255, 255, 255, 200), outline=(200, 200, 200))
    
    elif product_type == 'accessories':
        if 'cap' in filename.lower():
            # Cap shape
            draw.arc([center_x - 150, center_y - 50, center_x + 150, center_y + 100], 
                    start=0, end=180, fill=(255, 255, 255, 200))
            draw.rectangle([center_x - 150, center_y, center_x + 150, center_y + 150], 
                          fill=(255, 255, 255, 180), outline=(200, 200, 200))
        else:
            # Backpack shape
            draw.rectangle([center_x - 120, center_y - 100, center_x + 120, center_y + 250], 
                          fill=(255, 255, 255, 180), outline=(200, 200, 200))
            # Straps
            draw.rectangle([center_x - 140, center_y - 120, center_x - 120, center_y + 50], 
                          fill=(200, 200, 200, 200), outline=(150, 150, 150))
            draw.rectangle([center_x + 120, center_y - 120, center_x + 140, center_y + 50], 
                          fill=(200, 200, 200, 200), outline=(150, 150, 150))
    
    elif product_type == 'dress':
        # Dress shape
        # Top
        draw.ellipse([center_x - 120, center_y - 200, center_x + 120, center_y], 
                    fill=(255, 255, 255, 180), outline=(200, 200, 200))
        # Skirt
        draw.polygon([(center_x - 120, center_y), (center_x - 180, center_y + 300), 
                     (center_x + 180, center_y + 300), (center_x + 120, center_y)], 
                    fill=(255, 255, 255, 180), outline=(200, 200, 200))


def create_product_image(filename, product_name, product_type, color_key):
    """Create a placeholder product image."""
    # Get color palette
    palette_key = product_type
    if product_type == 'tshirt' and 'white' in filename.lower():
        color_key = 'white'
    elif product_type == 'tshirt' and 'black' in filename.lower():
        color_key = 'black'
    elif product_type == 'tshirt':
        color_key = 'graphic'
    elif product_type == 'hoodie' and 'gray' in filename.lower():
        color_key = 'gray'
    elif product_type == 'hoodie' and 'red' in filename.lower():
        color_key = 'red'
    elif product_type == 'hoodie':
        color_key = 'black'
    elif product_type == 'jeans' and 'vintage' in filename.lower():
        color_key = 'vintage'
    elif product_type == 'jeans' and 'black' in filename.lower():
        color_key = 'black'
    elif product_type == 'jeans':
        color_key = 'blue'
    elif product_type == 'sneakers' and 'retro' in filename.lower():
        color_key = 'retro'
    elif product_type == 'sneakers' and 'running' in filename.lower():
        color_key = 'running'
    elif product_type == 'sneakers':
        color_key = 'white'
    elif product_type == 'jacket' and 'denim' in filename.lower():
        color_key = 'denim'
    elif product_type == 'jacket':
        color_key = 'bomber'
    elif product_type == 'accessories' and 'cap' in filename.lower():
        palette_key = 'accessories'
        color_key = 'cap'
    elif product_type == 'accessories':
        palette_key = 'accessories'
        color_key = 'backpack'
    elif product_type == 'shorts' and 'athletic' in filename.lower():
        color_key = 'athletic'
    elif product_type == 'shorts':
        color_key = 'cargo'
    elif product_type == 'dress' and 'floral' in filename.lower():
        color_key = 'floral'
    elif product_type == 'dress':
        color_key = 'black'
    
    colors = COLOR_PALETTES.get(palette_key, {}).get(color_key, [(100, 150, 200), (120, 170, 220)])
    
    # Create gradient background
    img = generate_gradient_background(IMAGE_WIDTH, IMAGE_HEIGHT, colors)
    draw = ImageDraw.Draw(img, 'RGBA')
    
    # Add product shape
    add_product_shape(draw, IMAGE_WIDTH, IMAGE_HEIGHT, product_type, filename)
    
    # Add text label
    try:
        # Try to use a default font (Windows)
        font = ImageFont.truetype("arial.ttf", 40)
    except:
        try:
            # Try macOS font
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 40)
        except:
            try:
                # Try Linux font
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
            except:
                # Fallback to default
                font = ImageFont.load_default()
    
    # Add product name text
    text_color = (255, 255, 255) if sum(colors[0]) < 400 else (30, 30, 30)
    try:
        text_bbox = draw.textbbox((0, 0), product_name, font=font)
        text_width = text_bbox[2] - text_bbox[0]
    except:
        # Fallback for older PIL versions
        text_width = len(product_name) * 20
    text_x = (IMAGE_WIDTH - text_width) // 2
    text_y = IMAGE_HEIGHT - 100
    
    # Add text shadow
    try:
        draw.text((text_x + 2, text_y + 2), product_name, fill=(0, 0, 0, 150), font=font)
        draw.text((text_x, text_y), product_name, fill=text_color, font=font)
    except:
        # Fallback without font
        draw.text((text_x, text_y), product_name, fill=text_color)
    
    # Save image
    output_path = MEDIA_DIR / filename
    img.save(output_path, 'JPEG', quality=85)
    print(f"Created: {output_path}")


def main():
    """Generate all product images."""
    print("Generating product placeholder images...")
    print(f"Output directory: {MEDIA_DIR}\n")
    
    # Define all products and their image files
    products = [
        # T-Shirts
        ('white-tshirt-1.jpg', 'Classic White T-Shirt', 'tshirt', 'white'),
        ('white-tshirt-2.jpg', 'Classic White T-Shirt', 'tshirt', 'white'),
        ('black-tshirt-1.jpg', 'Premium Black T-Shirt', 'tshirt', 'black'),
        ('graphic-tshirt-1.jpg', 'Graphic Print T-Shirt', 'tshirt', 'graphic'),
        ('graphic-tshirt-2.jpg', 'Graphic Print T-Shirt', 'tshirt', 'graphic'),
        
        # Hoodies
        ('gray-hoodie-1.jpg', 'Classic Gray Hoodie', 'hoodie', 'gray'),
        ('gray-hoodie-2.jpg', 'Classic Gray Hoodie', 'hoodie', 'gray'),
        ('black-hoodie-1.jpg', 'Premium Black Hoodie', 'hoodie', 'black'),
        ('red-hoodie-1.jpg', 'Limited Edition Red Hoodie', 'hoodie', 'red'),
        ('red-hoodie-2.jpg', 'Limited Edition Red Hoodie', 'hoodie', 'red'),
        
        # Jeans
        ('blue-jeans-1.jpg', 'Classic Blue Jeans', 'jeans', 'blue'),
        ('blue-jeans-2.jpg', 'Classic Blue Jeans', 'jeans', 'blue'),
        ('black-jeans-1.jpg', 'Slim Fit Black Jeans', 'jeans', 'black'),
        ('vintage-jeans-1.jpg', 'Vintage Wash Jeans', 'jeans', 'vintage'),
        ('vintage-jeans-2.jpg', 'Vintage Wash Jeans', 'jeans', 'vintage'),
        
        # Sneakers
        ('white-sneakers-1.jpg', 'Classic White Sneakers', 'sneakers', 'white'),
        ('white-sneakers-2.jpg', 'Classic White Sneakers', 'sneakers', 'white'),
        ('running-shoes-1.jpg', 'Running Shoes', 'sneakers', 'running'),
        ('retro-sneakers-1.jpg', 'Limited Edition Retro Sneakers', 'sneakers', 'retro'),
        ('retro-sneakers-2.jpg', 'Limited Edition Retro Sneakers', 'sneakers', 'retro'),
        
        # Jackets
        ('denim-jacket-1.jpg', 'Denim Jacket', 'jacket', 'denim'),
        ('bomber-jacket-1.jpg', 'Bomber Jacket', 'jacket', 'bomber'),
        ('bomber-jacket-2.jpg', 'Bomber Jacket', 'jacket', 'bomber'),
        
        # Accessories
        ('baseball-cap-1.jpg', 'Baseball Cap', 'accessories', 'cap'),
        ('backpack-1.jpg', 'Canvas Backpack', 'accessories', 'backpack'),
        ('backpack-2.jpg', 'Canvas Backpack', 'accessories', 'backpack'),
        
        # Shorts
        ('athletic-shorts-1.jpg', 'Athletic Shorts', 'shorts', 'athletic'),
        ('cargo-shorts-1.jpg', 'Cargo Shorts', 'shorts', 'cargo'),
        
        # Dresses
        ('floral-dress-1.jpg', 'Summer Floral Dress', 'dress', 'floral'),
        ('floral-dress-2.jpg', 'Summer Floral Dress', 'dress', 'floral'),
        ('black-dress-1.jpg', 'Elegant Black Dress', 'dress', 'black'),
    ]
    
    # Generate all images
    for filename, product_name, product_type, color_key in products:
        create_product_image(filename, product_name, product_type, color_key)
    
    print(f"\n✅ Successfully generated {len(products)} product images!")
    print(f"Images saved to: {MEDIA_DIR}")


if __name__ == '__main__':
    main()

