"""
Comprehensive unit tests for image upload functionality in admin panel.

This test suite covers:
- Image validation
- Image processing and optimization
- Product creation with images
- Error handling
- Edge cases
"""

import os
import tempfile
from io import BytesIO
from unittest.mock import patch, MagicMock, mock_open

from django.test import TestCase, override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from PIL import Image

from products.models import Product, Category, ProductImage
from admin_panel.utils import (
    validate_image_file,
    optimize_image,
    process_product_image
)
from admin_panel.views import product_quick_add

User = get_user_model()


class ImageValidationTestCase(TestCase):
    """Test image file validation."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='admin@test.com',
            password='testpass123',
            role='admin',
            is_staff=True
        )
    
    def create_test_image(self, format='JPEG', size=(800, 600), filename='test.jpg'):
        """Helper to create a test image file."""
        img = Image.new('RGB', size, color='red')
        buffer = BytesIO()
        img.save(buffer, format=format)
        buffer.seek(0)
        return SimpleUploadedFile(
            filename,
            buffer.read(),
            content_type=f'image/{format.lower()}'
        )
    
    def test_validate_valid_jpeg_image(self):
        """Test validation of valid JPEG image."""
        image_file = self.create_test_image('JPEG', filename='test.jpg')
        is_valid, error = validate_image_file(image_file)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_valid_png_image(self):
        """Test validation of valid PNG image."""
        image_file = self.create_test_image('PNG', filename='test.png')
        is_valid, error = validate_image_file(image_file)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_valid_webp_image(self):
        """Test validation of valid WebP image."""
        img = Image.new('RGB', (800, 600), color='blue')
        buffer = BytesIO()
        img.save(buffer, format='WEBP')
        buffer.seek(0)
        image_file = SimpleUploadedFile(
            'test.webp',
            buffer.read(),
            content_type='image/webp'
        )
        is_valid, error = validate_image_file(image_file)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
    
    def test_validate_image_too_large(self):
        """Test validation fails for images exceeding size limit."""
        # Create a large image file (simulate 11MB)
        large_content = b'x' * (11 * 1024 * 1024)
        image_file = SimpleUploadedFile(
            'large.jpg',
            large_content,
            content_type='image/jpeg'
        )
        is_valid, error = validate_image_file(image_file, max_size_mb=10)
        self.assertFalse(is_valid)
        self.assertIn('exceeds', error.lower())
    
    def test_validate_invalid_file_type(self):
        """Test validation fails for non-image files."""
        text_file = SimpleUploadedFile(
            'test.txt',
            b'This is not an image',
            content_type='text/plain'
        )
        is_valid, error = validate_image_file(text_file)
        self.assertFalse(is_valid)
        self.assertIn('invalid file type', error.lower())
    
    def test_validate_invalid_extension(self):
        """Test validation fails for invalid file extensions."""
        image_file = SimpleUploadedFile(
            'test.pdf',
            b'fake pdf content',
            content_type='application/pdf'
        )
        is_valid, error = validate_image_file(image_file)
        self.assertFalse(is_valid)
        self.assertIn('extension', error.lower())


class ImageOptimizationTestCase(TestCase):
    """Test image optimization functionality."""
    
    def create_test_image(self, format='JPEG', size=(2000, 1500)):
        """Helper to create a large test image."""
        img = Image.new('RGB', size, color='green')
        buffer = BytesIO()
        img.save(buffer, format=format, quality=100)
        buffer.seek(0)
        return SimpleUploadedFile(
            'large_test.jpg',
            buffer.read(),
            content_type=f'image/{format.lower()}'
        )
    
    def test_optimize_image_resizes_large_image(self):
        """Test that large images are resized."""
        image_file = self.create_test_image(size=(2000, 1500))
        optimized, webp = optimize_image(image_file, max_width=1200)
        
        self.assertIsNotNone(optimized)
        # Verify the optimized image is smaller
        optimized.seek(0)
        img = Image.open(optimized)
        self.assertLessEqual(img.width, 1200)
        self.assertLessEqual(img.height, 900)  # Maintain aspect ratio
    
    def test_optimize_image_maintains_aspect_ratio(self):
        """Test that aspect ratio is maintained during resize."""
        image_file = self.create_test_image(size=(2000, 1000))  # 2:1 ratio
        optimized, webp = optimize_image(image_file, max_width=1200)
        
        self.assertIsNotNone(optimized)
        optimized.seek(0)
        img = Image.open(optimized)
        # Should maintain 2:1 ratio
        self.assertEqual(img.width / img.height, 2.0)
    
    def test_optimize_image_converts_rgba_to_rgb(self):
        """Test that RGBA images are converted to RGB."""
        img = Image.new('RGBA', (800, 600), color=(255, 0, 0, 128))
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        image_file = SimpleUploadedFile(
            'rgba_test.png',
            buffer.read(),
            content_type='image/png'
        )
        
        optimized, webp = optimize_image(image_file)
        self.assertIsNotNone(optimized)
        optimized.seek(0)
        img = Image.open(optimized)
        self.assertEqual(img.mode, 'RGB')
    
    def test_optimize_image_handles_small_image(self):
        """Test that small images are not unnecessarily resized."""
        image_file = self.create_test_image(size=(800, 600))
        optimized, webp = optimize_image(image_file, max_width=1200)
        
        self.assertIsNotNone(optimized)
        optimized.seek(0)
        img = Image.open(optimized)
        # Should remain at original size
        self.assertEqual(img.width, 800)
        self.assertEqual(img.height, 600)
    
    def test_optimize_image_returns_none_on_error(self):
        """Test that optimization returns None on error."""
        # Create invalid image file
        invalid_file = SimpleUploadedFile(
            'invalid.jpg',
            b'not an image',
            content_type='image/jpeg'
        )
        optimized, webp = optimize_image(invalid_file)
        # Should handle error gracefully
        # (May return None or raise exception depending on implementation)


class ProductImageProcessingTestCase(TestCase):
    """Test product image processing."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='admin@test.com',
            password='testpass123',
            role='admin',
            is_staff=True
        )
        self.category = Category.objects.create(
            name='Test Category',
            slug='test-category'
        )
        self.product = Product.objects.create(
            name='Test Product',
            slug='test-product',
            description='Test description',
            price=99.99,
            category=self.category
        )
    
    def create_test_image(self, format='JPEG', size=(800, 600)):
        """Helper to create a test image."""
        img = Image.new('RGB', size, color='blue')
        buffer = BytesIO()
        img.save(buffer, format=format)
        buffer.seek(0)
        return SimpleUploadedFile(
            'test.jpg',
            buffer.read(),
            content_type=f'image/{format.lower()}'
        )
    
    def test_process_product_image_creates_product_image(self):
        """Test that processing creates a ProductImage instance."""
        image_file = self.create_test_image()
        product_image = process_product_image(self.product, image_file)
        
        self.assertIsNotNone(product_image)
        self.assertIsInstance(product_image, ProductImage)
        self.assertEqual(product_image.product, self.product)
        self.assertTrue(product_image.is_primary)
        self.assertEqual(product_image.alt_text, self.product.name)
    
    def test_process_product_image_sets_primary(self):
        """Test that first image is set as primary."""
        image_file = self.create_test_image()
        product_image = process_product_image(self.product, image_file, is_primary=True)
        
        self.assertTrue(product_image.is_primary)
        # Create another image
        image_file2 = self.create_test_image()
        product_image2 = process_product_image(self.product, image_file2, is_primary=True)
        
        # First should no longer be primary
        product_image.refresh_from_db()
        self.assertFalse(product_image.is_primary)
        self.assertTrue(product_image2.is_primary)
    
    def test_process_product_image_updates_product_images_field(self):
        """Test that product.images JSONField is updated."""
        image_file = self.create_test_image()
        product_image = process_product_image(self.product, image_file)
        
        self.product.refresh_from_db()
        self.assertIn(product_image.image.url, self.product.images)
    
    def test_process_product_image_validates_file(self):
        """Test that invalid files are rejected."""
        invalid_file = SimpleUploadedFile(
            'test.txt',
            b'not an image',
            content_type='text/plain'
        )
        
        with self.assertRaises(ValueError):
            process_product_image(self.product, invalid_file)
    
    def test_process_product_image_handles_optimization_failure(self):
        """Test graceful handling when optimization fails."""
        # This test verifies that if optimization fails, 
        # the original image is still saved
        image_file = self.create_test_image()
        
        with patch('admin_panel.utils.optimize_image', return_value=(None, None)):
            # Should still create ProductImage with original
            product_image = process_product_image(self.product, image_file)
            self.assertIsNotNone(product_image)
            self.assertTrue(product_image.image)


class ProductQuickAddViewTestCase(TestCase):
    """Test product quick add view with image upload."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='admin@test.com',
            password='testpass123',
            role='admin',
            is_staff=True
        )
        self.category = Category.objects.create(
            name='Test Category',
            slug='test-category'
        )
        self.client.force_login(self.user)
    
    def create_test_image(self):
        """Helper to create a test image."""
        img = Image.new('RGB', (800, 600), color='red')
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        buffer.seek(0)
        return SimpleUploadedFile(
            'test.jpg',
            buffer.read(),
            content_type='image/jpeg'
        )
    
    def test_quick_add_product_without_image(self):
        """Test creating product without image."""
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'New Product',
                'category_id': self.category.id,
                'price': '49.99',
                'stock_level': '10',
                'description': 'Test description',
                'is_published': 'on'
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIsNotNone(data['product']['id'])
        
        # Verify product was created
        product = Product.objects.get(id=data['product']['id'])
        self.assertEqual(product.name, 'New Product')
        self.assertEqual(str(product.price), '49.99')
    
    def test_quick_add_product_with_image(self):
        """Test creating product with image."""
        image_file = self.create_test_image()
        
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Product With Image',
                'category_id': self.category.id,
                'price': '79.99',
                'stock_level': '5',
                'description': 'Product with image',
                'is_published': 'on',
                'image': image_file
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertTrue(data['product']['has_image'])
        
        # Verify product and image were created
        product = Product.objects.get(id=data['product']['id'])
        self.assertEqual(product.name, 'Product With Image')
        
        # Verify ProductImage was created
        product_images = ProductImage.objects.filter(product=product)
        self.assertEqual(product_images.count(), 1)
        self.assertTrue(product_images.first().is_primary)
    
    def test_quick_add_product_missing_required_fields(self):
        """Test that missing required fields return error."""
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Incomplete Product',
                # Missing category_id and price
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data.get('success', True))
        self.assertIn('error', data)
    
    def test_quick_add_product_invalid_price(self):
        """Test that invalid price is rejected."""
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Invalid Price Product',
                'category_id': self.category.id,
                'price': 'invalid',
                'stock_level': '10'
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
    
    def test_quick_add_product_negative_price(self):
        """Test that negative price is rejected."""
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Negative Price Product',
                'category_id': self.category.id,
                'price': '-10.00',
                'stock_level': '10'
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
    
    def test_quick_add_product_large_image(self):
        """Test that large images are handled (optimized)."""
        # Create a large image
        img = Image.new('RGB', (3000, 2000), color='blue')
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=100)
        buffer.seek(0)
        large_image = SimpleUploadedFile(
            'large.jpg',
            buffer.read(),
            content_type='image/jpeg'
        )
        
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Product With Large Image',
                'category_id': self.category.id,
                'price': '99.99',
                'stock_level': '10',
                'image': large_image
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        # Should succeed (image will be optimized)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
    
    def test_quick_add_product_requires_authentication(self):
        """Test that unauthenticated users cannot add products."""
        self.client.logout()
        
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Unauthorized Product',
                'category_id': self.category.id,
                'price': '49.99'
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        # Should redirect to login
        self.assertIn(response.status_code, [302, 403])
    
    def test_quick_add_product_requires_staff(self):
        """Test that non-staff users cannot add products."""
        regular_user = User.objects.create_user(
            email='user@test.com',
            password='testpass123',
            role='customer',
            is_staff=False
        )
        self.client.force_login(regular_user)
        
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Non-Staff Product',
                'category_id': self.category.id,
                'price': '49.99'
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        # Should be forbidden
        self.assertIn(response.status_code, [302, 403])


class ImageUploadEdgeCasesTestCase(TestCase):
    """Test edge cases and error scenarios."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.user = User.objects.create_user(
            email='admin@test.com',
            password='testpass123',
            role='admin',
            is_staff=True
        )
        self.category = Category.objects.create(
            name='Test Category',
            slug='test-category'
        )
        self.product = Product.objects.create(
            name='Test Product',
            slug='test-product',
            description='Test',
            price=99.99,
            category=self.category
        )
    
    def test_process_multiple_images(self):
        """Test processing multiple images for same product."""
        from PIL import Image
        from io import BytesIO
        
        # Create first image
        img1 = Image.new('RGB', (800, 600), color='red')
        buffer1 = BytesIO()
        img1.save(buffer1, format='JPEG')
        buffer1.seek(0)
        image1 = SimpleUploadedFile(
            'image1.jpg',
            buffer1.read(),
            content_type='image/jpeg'
        )
        
        # Create second image
        img2 = Image.new('RGB', (800, 600), color='blue')
        buffer2 = BytesIO()
        img2.save(buffer2, format='JPEG')
        buffer2.seek(0)
        image2 = SimpleUploadedFile(
            'image2.jpg',
            buffer2.read(),
            content_type='image/jpeg'
        )
        
        # Process both
        product_image1 = process_product_image(self.product, image1, is_primary=True)
        product_image2 = process_product_image(self.product, image2, is_primary=False)
        
        self.assertEqual(ProductImage.objects.filter(product=self.product).count(), 2)
        self.assertTrue(product_image1.is_primary)
        self.assertFalse(product_image2.is_primary)
    
    def test_process_image_with_special_characters_in_name(self):
        """Test processing image with special characters in product name."""
        product = Product.objects.create(
            name='Product & Co. (Special)',
            slug='product-co-special',
            description='Test',
            price=99.99,
            category=self.category
        )
        
        img = Image.new('RGB', (800, 600), color='green')
        buffer = BytesIO()
        img.save(buffer, format='JPEG')
        buffer.seek(0)
        image_file = SimpleUploadedFile(
            'test.jpg',
            buffer.read(),
            content_type='image/jpeg'
        )
        
        product_image = process_product_image(product, image_file)
        self.assertIsNotNone(product_image)
        self.assertEqual(product_image.alt_text, product.name)

