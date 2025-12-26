-- =====================================================
-- Test Data Population Script for NiceCommerce
-- =====================================================
-- This script populates categories and products with
-- common test data for development and testing.
-- =====================================================

-- Clear existing test data (optional - comment out if you want to keep existing data)
-- DELETE FROM products WHERE category_id IN (SELECT id FROM categories);
-- DELETE FROM categories;

-- =====================================================
-- CATEGORIES
-- =====================================================

INSERT INTO categories (name, slug, description, created_at) VALUES
('T-Shirts', 't-shirts', 'Comfortable and stylish t-shirts for everyday wear. Made from premium cotton blends.', NOW()),
('Hoodies', 'hoodies', 'Warm and cozy hoodies perfect for casual wear. Available in various colors and styles.', NOW()),
('Jeans', 'jeans', 'Classic and modern jeans in different fits and washes. Durable denim for all occasions.', NOW()),
('Sneakers', 'sneakers', 'Comfortable sneakers for daily wear and sports activities. Various brands and styles.', NOW()),
('Jackets', 'jackets', 'Stylish jackets for all seasons. From lightweight windbreakers to warm winter coats.', NOW()),
('Accessories', 'accessories', 'Complete your look with our collection of accessories including hats, bags, and more.', NOW()),
('Shorts', 'shorts', 'Comfortable shorts for summer and active wear. Available in various lengths and styles.', NOW()),
('Dresses', 'dresses', 'Elegant and casual dresses for every occasion. From day wear to evening events.', NOW());

-- =====================================================
-- PRODUCTS
-- =====================================================

-- T-Shirts
INSERT INTO products (name, slug, description, price, category_id, images, sizes, material, size_guide, occasions_of_use, is_drop, release_date, is_active, created_at, updated_at) VALUES
(
    'Classic White T-Shirt',
    'classic-white-t-shirt',
    'A timeless classic white t-shirt made from 100% organic cotton. Perfect for layering or wearing on its own. Comfortable fit with a modern cut.',
    29.99,
    (SELECT id FROM categories WHERE slug = 't-shirts'),
    '["/media/products/white-tshirt-1.jpg", "/media/products/white-tshirt-2.jpg"]',
    '{"XS": 15, "S": 25, "M": 30, "L": 20, "XL": 10}',
    '100% Organic Cotton',
    '{"XS": {"chest": "34", "length": "26"}, "S": {"chest": "36", "length": "27"}, "M": {"chest": "38", "length": "28"}, "L": {"chest": "40", "length": "29"}, "XL": {"chest": "42", "length": "30"}}',
    '["casual", "everyday"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Premium Black T-Shirt',
    'premium-black-t-shirt',
    'High-quality black t-shirt with a soft finish. Made from premium cotton blend for ultimate comfort. Perfect for casual and semi-formal occasions.',
    34.99,
    (SELECT id FROM categories WHERE slug = 't-shirts'),
    '["/media/products/black-tshirt-1.jpg"]',
    '95% Cotton, 5% Elastane',
    '{"S": {"chest": "36", "length": "27"}, "M": {"chest": "38", "length": "28"}, "L": {"chest": "40", "length": "29"}, "XL": {"chest": "42", "length": "30"}}',
    '["casual", "semi-formal"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Graphic Print T-Shirt',
    'graphic-print-t-shirt',
    'Stylish t-shirt featuring a unique graphic print design. Made from soft cotton with vibrant colors that won\'t fade.',
    39.99,
    (SELECT id FROM categories WHERE slug = 't-shirts'),
    '["/media/products/graphic-tshirt-1.jpg", "/media/products/graphic-tshirt-2.jpg"]',
    '{"S": 20, "M": 25, "L": 18, "XL": 12}',
    '100% Cotton',
    '{"S": {"chest": "36", "length": "27"}, "M": {"chest": "38", "length": "28"}, "L": {"chest": "40", "length": "29"}, "XL": {"chest": "42", "length": "30"}}',
    '["casual", "streetwear"]',
    TRUE,
    DATE_ADD(NOW(), INTERVAL 7 DAY),
    TRUE,
    NOW(),
    NOW()
);

-- Hoodies
INSERT INTO products (name, slug, description, price, category_id, images, sizes, material, size_guide, occasions_of_use, is_drop, release_date, is_active, created_at, updated_at) VALUES
(
    'Classic Gray Hoodie',
    'classic-gray-hoodie',
    'Comfortable and warm gray hoodie with a soft fleece interior. Features a drawstring hood and front pocket. Perfect for cool weather.',
    59.99,
    (SELECT id FROM categories WHERE slug = 'hoodies'),
    '["/media/products/gray-hoodie-1.jpg", "/media/products/gray-hoodie-2.jpg"]',
    '{"S": 15, "M": 20, "L": 18, "XL": 12}',
    '80% Cotton, 20% Polyester',
    '{"S": {"chest": "40", "length": "28"}, "M": {"chest": "42", "length": "29"}, "L": {"chest": "44", "length": "30"}, "XL": {"chest": "46", "length": "31"}}',
    '["casual", "athletic", "lounge"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Premium Black Hoodie',
    'premium-black-hoodie',
    'Sleek black hoodie with premium quality fabric. Features ribbed cuffs and hem for a perfect fit. Ideal for streetwear style.',
    69.99,
    (SELECT id FROM categories WHERE slug = 'hoodies'),
    '["/media/products/black-hoodie-1.jpg"]',
    '{"M": 22, "L": 25, "XL": 15, "XXL": 8}',
    '70% Cotton, 30% Polyester',
    '{"M": {"chest": "42", "length": "29"}, "L": {"chest": "44", "length": "30"}, "XL": {"chest": "46", "length": "31"}, "XXL": {"chest": "48", "length": "32"}}',
    '["casual", "streetwear"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Limited Edition Red Hoodie',
    'limited-edition-red-hoodie',
    'Exclusive limited edition red hoodie with special embroidery. Only available for a limited time. Get yours before they\'re gone!',
    79.99,
    (SELECT id FROM categories WHERE slug = 'hoodies'),
    '["/media/products/red-hoodie-1.jpg", "/media/products/red-hoodie-2.jpg"]',
    '{"S": 5, "M": 8, "L": 6, "XL": 4}',
    '85% Cotton, 15% Polyester',
    '{"S": {"chest": "40", "length": "28"}, "M": {"chest": "42", "length": "29"}, "L": {"chest": "44", "length": "30"}, "XL": {"chest": "46", "length": "31"}}',
    '["casual", "limited"]',
    TRUE,
    DATE_ADD(NOW(), INTERVAL 3 DAY),
    TRUE,
    NOW(),
    NOW()
);

-- Jeans
INSERT INTO products (name, slug, description, price, category_id, images, sizes, material, size_guide, occasions_of_use, is_drop, release_date, is_active, created_at, updated_at) VALUES
(
    'Classic Blue Jeans',
    'classic-blue-jeans',
    'Timeless blue jeans with a classic straight fit. Made from premium denim that gets better with age. Perfect for everyday wear.',
    89.99,
    (SELECT id FROM categories WHERE slug = 'jeans'),
    '["/media/products/blue-jeans-1.jpg", "/media/products/blue-jeans-2.jpg"]',
    '{"28": 10, "30": 15, "32": 20, "34": 18, "36": 12}',
    '98% Cotton, 2% Elastane',
    '{"28": {"waist": "28", "inseam": "32"}, "30": {"waist": "30", "inseam": "32"}, "32": {"waist": "32", "inseam": "32"}, "34": {"waist": "34", "inseam": "32"}, "36": {"waist": "36", "inseam": "32"}}',
    '["casual", "everyday"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Slim Fit Black Jeans',
    'slim-fit-black-jeans',
    'Modern slim fit black jeans with a contemporary cut. Stretchy denim for comfort and style. Perfect for a sleek look.',
    94.99,
    (SELECT id FROM categories WHERE slug = 'jeans'),
    '["/media/products/black-jeans-1.jpg"]',
    '{"30": 12, "32": 16, "34": 14, "36": 10}',
    '95% Cotton, 5% Elastane',
    '{"30": {"waist": "30", "inseam": "32"}, "32": {"waist": "32", "inseam": "32"}, "34": {"waist": "34", "inseam": "32"}, "36": {"waist": "36", "inseam": "32"}}',
    '["casual", "semi-formal"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Vintage Wash Jeans',
    'vintage-wash-jeans',
    'Distressed vintage wash jeans with a relaxed fit. Authentic vintage look with modern comfort. Limited stock available.',
    99.99,
    (SELECT id FROM categories WHERE slug = 'jeans'),
    '["/media/products/vintage-jeans-1.jpg", "/media/products/vintage-jeans-2.jpg"]',
    '{"30": 8, "32": 10, "34": 7, "36": 5}',
    '100% Cotton',
    '{"30": {"waist": "30", "inseam": "32"}, "32": {"waist": "32", "inseam": "32"}, "34": {"waist": "34", "inseam": "32"}, "36": {"waist": "36", "inseam": "32"}}',
    '["casual", "vintage"]',
    TRUE,
    DATE_ADD(NOW(), INTERVAL 5 DAY),
    TRUE,
    NOW(),
    NOW()
);

-- Sneakers
INSERT INTO products (name, slug, description, price, category_id, images, sizes, material, size_guide, occasions_of_use, is_drop, release_date, is_active, created_at, updated_at) VALUES
(
    'Classic White Sneakers',
    'classic-white-sneakers',
    'Iconic white sneakers with a clean, minimalist design. Comfortable cushioning and durable construction. Perfect for everyday wear.',
    79.99,
    (SELECT id FROM categories WHERE slug = 'sneakers'),
    '["/media/products/white-sneakers-1.jpg", "/media/products/white-sneakers-2.jpg"]',
    '{"7": 8, "8": 12, "9": 15, "10": 18, "11": 10, "12": 6}',
    'Canvas Upper, Rubber Sole',
    '{"7": {"us": "7", "eu": "40"}, "8": {"us": "8", "eu": "41"}, "9": {"us": "9", "eu": "42"}, "10": {"us": "10", "eu": "43"}, "11": {"us": "11", "eu": "44"}, "12": {"us": "12", "eu": "45"}}',
    '["casual", "athletic", "everyday"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Running Shoes',
    'running-shoes',
    'High-performance running shoes with advanced cushioning technology. Lightweight design for maximum comfort during workouts.',
    119.99,
    (SELECT id FROM categories WHERE slug = 'sneakers'),
    '["/media/products/running-shoes-1.jpg"]',
    '{"8": 10, "9": 14, "10": 16, "11": 12, "12": 8}',
    'Mesh Upper, EVA Midsole',
    '{"8": {"us": "8", "eu": "41"}, "9": {"us": "9", "eu": "42"}, "10": {"us": "10", "eu": "43"}, "11": {"us": "11", "eu": "44"}, "12": {"us": "12", "eu": "45"}}',
    '["athletic", "sports"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Limited Edition Retro Sneakers',
    'limited-edition-retro-sneakers',
    'Exclusive retro-inspired sneakers with vintage colorway. Limited release - only 100 pairs available worldwide.',
    149.99,
    (SELECT id FROM categories WHERE slug = 'sneakers'),
    '["/media/products/retro-sneakers-1.jpg", "/media/products/retro-sneakers-2.jpg"]',
    '{"8": 3, "9": 5, "10": 4, "11": 3}',
    'Premium Leather, Rubber Sole',
    '{"8": {"us": "8", "eu": "41"}, "9": {"us": "9", "eu": "42"}, "10": {"us": "10", "eu": "43"}, "11": {"us": "11", "eu": "44"}}',
    '["limited", "collectible"]',
    TRUE,
    DATE_ADD(NOW(), INTERVAL 2 DAY),
    TRUE,
    NOW(),
    NOW()
);

-- Jackets
INSERT INTO products (name, slug, description, price, category_id, images, sizes, material, size_guide, occasions_of_use, is_drop, release_date, is_active, created_at, updated_at) VALUES
(
    'Denim Jacket',
    'denim-jacket',
    'Classic denim jacket with a timeless design. Versatile piece that works for all seasons. Perfect for layering.',
    89.99,
    (SELECT id FROM categories WHERE slug = 'jackets'),
    '["/media/products/denim-jacket-1.jpg"]',
    '{"S": 12, "M": 15, "L": 13, "XL": 10}',
    '100% Cotton Denim',
    '{"S": {"chest": "40", "length": "26"}, "M": {"chest": "42", "length": "27"}, "L": {"chest": "44", "length": "28"}, "XL": {"chest": "46", "length": "29"}}',
    '["casual", "everyday"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Bomber Jacket',
    'bomber-jacket',
    'Stylish bomber jacket with a modern silhouette. Lightweight yet warm, perfect for transitional weather.',
    109.99,
    (SELECT id FROM categories WHERE slug = 'jackets'),
    '["/media/products/bomber-jacket-1.jpg", "/media/products/bomber-jacket-2.jpg"]',
    '{"M": 10, "L": 12, "XL": 8}',
    'Polyester Outer, Cotton Lining',
    '{"M": {"chest": "42", "length": "27"}, "L": {"chest": "44", "length": "28"}, "XL": {"chest": "46", "length": "29"}}',
    '["casual", "streetwear"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
);

-- Accessories
INSERT INTO products (name, slug, description, price, category_id, images, sizes, material, size_guide, occasions_of_use, is_drop, release_date, is_active, created_at, updated_at) VALUES
(
    'Baseball Cap',
    'baseball-cap',
    'Classic baseball cap with adjustable strap. Embroidered logo and premium quality construction.',
    24.99,
    (SELECT id FROM categories WHERE slug = 'accessories'),
    '["/media/products/baseball-cap-1.jpg"]',
    '{"One Size": 30}',
    'Cotton Twill',
    '{"One Size": {"circumference": "22-24"}}',
    '["casual", "sports"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Canvas Backpack',
    'canvas-backpack',
    'Durable canvas backpack with multiple compartments. Perfect for school, work, or travel.',
    49.99,
    (SELECT id FROM categories WHERE slug = 'accessories'),
    '["/media/products/backpack-1.jpg", "/media/products/backpack-2.jpg"]',
    '{"One Size": 20}',
    'Canvas, Leather Accents',
    '{"One Size": {"height": "18", "width": "12", "depth": "6"}}',
    '["casual", "travel", "school"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
);

-- Shorts
INSERT INTO products (name, slug, description, price, category_id, images, sizes, material, size_guide, occasions_of_use, is_drop, release_date, is_active, created_at, updated_at) VALUES
(
    'Athletic Shorts',
    'athletic-shorts',
    'Comfortable athletic shorts perfect for workouts and casual wear. Moisture-wicking fabric keeps you cool.',
    34.99,
    (SELECT id FROM categories WHERE slug = 'shorts'),
    '["/media/products/athletic-shorts-1.jpg"]',
    '{"S": 15, "M": 20, "L": 18, "XL": 12}',
    'Polyester Blend',
    '{"S": {"waist": "30", "inseam": "5"}, "M": {"waist": "32", "inseam": "5"}, "L": {"waist": "34", "inseam": "5"}, "XL": {"waist": "36", "inseam": "5"}}',
    '["athletic", "casual"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Cargo Shorts',
    'cargo-shorts',
    'Functional cargo shorts with multiple pockets. Durable fabric perfect for outdoor activities.',
    44.99,
    (SELECT id FROM categories WHERE slug = 'shorts'),
    '["/media/products/cargo-shorts-1.jpg"]',
    '{"30": 10, "32": 14, "34": 12, "36": 8}',
    'Cotton Twill',
    '{"30": {"waist": "30", "inseam": "9"}, "32": {"waist": "32", "inseam": "9"}, "34": {"waist": "34", "inseam": "9"}, "36": {"waist": "36", "inseam": "9"}}',
    '["casual", "outdoor"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
);

-- Dresses
INSERT INTO products (name, slug, description, price, category_id, images, sizes, material, size_guide, occasions_of_use, is_drop, release_date, is_active, created_at, updated_at) VALUES
(
    'Summer Floral Dress',
    'summer-floral-dress',
    'Beautiful floral print dress perfect for summer. Lightweight fabric with a flattering fit.',
    69.99,
    (SELECT id FROM categories WHERE slug = 'dresses'),
    '["/media/products/floral-dress-1.jpg", "/media/products/floral-dress-2.jpg"]',
    '{"XS": 8, "S": 12, "M": 15, "L": 10}',
    '100% Cotton',
    '{"XS": {"bust": "32", "waist": "26", "length": "36"}, "S": {"bust": "34", "waist": "28", "length": "37"}, "M": {"bust": "36", "waist": "30", "length": "38"}, "L": {"bust": "38", "waist": "32", "length": "39"}}',
    '["casual", "summer", "formal"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
),
(
    'Elegant Black Dress',
    'elegant-black-dress',
    'Sophisticated black dress perfect for evening events. Classic design that never goes out of style.',
    89.99,
    (SELECT id FROM categories WHERE slug = 'dresses'),
    '["/media/products/black-dress-1.jpg"]',
    '{"S": 10, "M": 12, "L": 8}',
    'Polyester Blend',
    '{"S": {"bust": "34", "waist": "28", "length": "40"}, "M": {"bust": "36", "waist": "30", "length": "41"}, "L": {"bust": "38", "waist": "32", "length": "42"}}',
    '["formal", "evening"]',
    FALSE,
    NULL,
    TRUE,
    NOW(),
    NOW()
);

-- =====================================================
-- SUMMARY
-- =====================================================
-- This script creates:
-- - 8 Categories
-- - 20 Products across different categories
-- - Products include various sizes, stock levels, and details
-- - Some products marked as "drops" with future release dates
-- =====================================================

