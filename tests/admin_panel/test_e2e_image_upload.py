"""
End-to-End tests for image upload functionality.

These tests simulate real user interactions with the image upload feature
in the Quick Add Product form.
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from io import BytesIO

from products.models import Product, Category, ProductImage

User = get_user_model()


class ImageUploadE2ETestCase(TestCase):
    """End-to-end tests for image upload workflow."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = Client()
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
    
    def create_test_image(self, format='JPEG', size=(800, 600), color='red'):
        """Helper to create a test image file."""
        img = Image.new('RGB', size, color=color)
        buffer = BytesIO()
        img.save(buffer, format=format)
        buffer.seek(0)
        return SimpleUploadedFile(
            'test.jpg',
            buffer.read(),
            content_type=f'image/{format.lower()}'
        )
    
    def test_complete_product_creation_with_image_flow(self):
        """
        Test complete workflow: 
        1. Navigate to products page
        2. Open Quick Add modal
        3. Fill form with image
        4. Submit form
        5. Verify product and image are created
        """
        # Step 1: Navigate to products page
        response = self.client.get('/admin-panel/products/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Quick Add Product')
        
        # Step 2-4: Submit form with image via POST
        image_file = self.create_test_image()
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'E2E Test Product',
                'category_id': self.category.id,
                'price': '129.99',
                'stock_level': '15',
                'description': 'This is an E2E test product',
                'is_published': 'on',
                'image': image_file
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        # Step 5: Verify response
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        
        # Verify product exists
        product = Product.objects.get(name='E2E Test Product')
        self.assertEqual(str(product.price), '129.99')
        self.assertEqual(product.category, self.category)
        self.assertTrue(product.is_active)
        
        # Verify image was created
        product_images = ProductImage.objects.filter(product=product)
        self.assertEqual(product_images.count(), 1)
        product_image = product_images.first()
        self.assertTrue(product_image.is_primary)
        self.assertEqual(product_image.alt_text, product.name)
        self.assertTrue(product_image.image)
        
        # Verify product.images JSONField was updated
        product.refresh_from_db()
        self.assertIn(product_image.image.url, product.images)
    
    def test_product_creation_without_image_flow(self):
        """Test product creation without image (optional field)."""
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Product Without Image',
                'category_id': self.category.id,
                'price': '49.99',
                'stock_level': '20',
                'description': 'Product without image',
                'is_published': 'on'
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertFalse(data['product']['has_image'])
        
        # Verify product exists but no images
        product = Product.objects.get(name='Product Without Image')
        product_images = ProductImage.objects.filter(product=product)
        self.assertEqual(product_images.count(), 0)
    
    def test_image_validation_in_workflow(self):
        """Test that invalid images are rejected in the workflow."""
        # Try to upload a text file as image
        invalid_file = SimpleUploadedFile(
            'fake_image.txt',
            b'This is not an image',
            content_type='text/plain'
        )
        
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Product With Invalid Image',
                'category_id': self.category.id,
                'price': '99.99',
                'stock_level': '10',
                'image': invalid_file
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        # Should still create product (image processing fails gracefully)
        # but image won't be saved
        self.assertEqual(response.status_code, 200)
        data = response.json()
        # Product is created, but image processing may fail
        product = Product.objects.get(name='Product With Invalid Image')
        # Image should not be created
        product_images = ProductImage.objects.filter(product=product)
        self.assertEqual(product_images.count(), 0)
    
    def test_multiple_products_with_images(self):
        """Test creating multiple products with images."""
        products_data = [
            {
                'name': 'Product 1',
                'price': '19.99',
                'image_color': 'red'
            },
            {
                'name': 'Product 2',
                'price': '29.99',
                'image_color': 'blue'
            },
            {
                'name': 'Product 3',
                'price': '39.99',
                'image_color': 'green'
            }
        ]
        
        created_products = []
        for product_data in products_data:
            image_file = self.create_test_image(color=product_data['image_color'])
            response = self.client.post(
                '/admin-panel/products/quick-add/',
                {
                    'name': product_data['name'],
                    'category_id': self.category.id,
                    'price': product_data['price'],
                    'stock_level': '10',
                    'image': image_file
                },
                HTTP_X_REQUESTED_WITH='XMLHttpRequest'
            )
            
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertTrue(data['success'])
            created_products.append(data['product']['id'])
        
        # Verify all products and images were created
        self.assertEqual(len(created_products), 3)
        for product_id in created_products:
            product = Product.objects.get(id=product_id)
            product_images = ProductImage.objects.filter(product=product)
            self.assertEqual(product_images.count(), 1)
    
    def test_image_optimization_in_workflow(self):
        """Test that large images are optimized during upload."""
        # Create a large image (3000x2000)
        large_image = self.create_test_image(size=(3000, 2000))
        
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Product With Large Image',
                'category_id': self.category.id,
                'price': '199.99',
                'stock_level': '5',
                'image': large_image
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        
        # Verify product and image were created
        product = Product.objects.get(name='Product With Large Image')
        product_image = ProductImage.objects.filter(product=product).first()
        self.assertIsNotNone(product_image)
        
        # Verify image was optimized (should be resized to max 1200px width)
        # Note: This is a simplified check - in real scenario you'd verify file size
        self.assertTrue(product_image.image.width <= 1200 or product_image.image.height <= 1200)
    
    def test_product_with_special_characters_and_image(self):
        """Test product creation with special characters in name and image."""
        image_file = self.create_test_image()
        
        response = self.client.post(
            '/admin-panel/products/quick-add/',
            {
                'name': 'Product & Co. (Special) - 50% Off!',
                'category_id': self.category.id,
                'price': '149.99',
                'stock_level': '8',
                'description': 'Product with special characters',
                'is_published': 'on',
                'image': image_file
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        
        # Verify product was created with correct slug
        product = Product.objects.get(name='Product & Co. (Special) - 50% Off!')
        self.assertIn('special', product.slug.lower())
        
        # Verify image was created
        product_images = ProductImage.objects.filter(product=product)
        self.assertEqual(product_images.count(), 1)

