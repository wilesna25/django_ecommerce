"""
End-to-end tests for inventory management UI using Playwright.
"""

import pytest
from django.contrib.auth import get_user_model
from products.models import Product, Category
from inventory.models import InventorySettings

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.playwright
class TestInventoryE2E:
    """E2E tests for inventory management."""
    
    @pytest.fixture
    def setup_test_data(self, db):
        """Set up test data for E2E tests."""
        # Create admin user
        admin = User.objects.create_superuser(
            email='admin@test.com',
            password='testpass123',
            display_name='Admin User',
            role='admin',
            staff_role='super_admin',
            is_staff=True,
            is_superuser=True,
        )
        
        # Create category and product
        category = Category.objects.create(
            name='Test Category',
            slug='test-category',
        )
        
        product = Product.objects.create(
            name='Test Product',
            slug='test-product',
            description='Test product',
            price=99.99,
            category=category,
            sizes={'S': 10, 'M': 20, 'L': 15},
            is_active=True,
        )
        
        # Create inventory settings
        InventorySettings.get_settings()
        
        return {
            'admin': admin,
            'category': category,
            'product': product,
        }
    
    @pytest.mark.asyncio
    async def test_inventory_list_page_access(self, page, live_server, setup_test_data):
        """Test that inventory list page is accessible to admin."""
        admin = setup_test_data['admin']
        
        # Login as admin
        await page.goto(f"{live_server.url}/accounts/login/")
        await page.fill('input[name="email"]', admin.email)
        await page.fill('input[name="password"]', 'testpass123')
        await page.click('button[type="submit"]')
        
        # Navigate to inventory list
        await page.goto(f"{live_server.url}/admin-panel/inventory/")
        
        # Check that page loaded
        assert await page.locator('text=Inventory Management').is_visible()
        assert await page.locator('text=Test Product').is_visible()
    
    @pytest.mark.asyncio
    async def test_inventory_list_shows_stock_info(self, page, live_server, setup_test_data):
        """Test that inventory list displays stock information."""
        admin = setup_test_data['admin']
        product = setup_test_data['product']
        
        # Login as admin
        await page.goto(f"{live_server.url}/accounts/login/")
        await page.fill('input[name="email"]', admin.email)
        await page.fill('input[name="password"]', 'testpass123')
        await page.click('button[type="submit"]')
        
        # Navigate to inventory list
        await page.goto(f"{live_server.url}/admin-panel/inventory/")
        
        # Check that stock information is displayed
        assert await page.locator(f'text={product.name}').is_visible()
        assert await page.locator('text=Total Stock').is_visible()
    
    @pytest.mark.asyncio
    async def test_inventory_detail_page(self, page, live_server, setup_test_data):
        """Test inventory detail page functionality."""
        admin = setup_test_data['admin']
        product = setup_test_data['product']
        
        # Login as admin
        await page.goto(f"{live_server.url}/accounts/login/")
        await page.fill('input[name="email"]', admin.email)
        await page.fill('input[name="password"]', 'testpass123')
        await page.click('button[type="submit"]')
        
        # Navigate to inventory detail
        await page.goto(f"{live_server.url}/admin-panel/inventory/product/{product.id}/")
        
        # Check that product details are displayed
        assert await page.locator(f'text={product.name}').is_visible()
        assert await page.locator('text=Stock by Size').is_visible()
        assert await page.locator('text=Stock Movement History').is_visible()
    
    @pytest.mark.asyncio
    async def test_inventory_adjust_stock(self, page, live_server, setup_test_data):
        """Test adjusting stock through the UI."""
        admin = setup_test_data['admin']
        product = setup_test_data['product']
        
        # Login as admin
        await page.goto(f"{live_server.url}/accounts/login/")
        await page.fill('input[name="email"]', admin.email)
        await page.fill('input[name="password"]', 'testpass123')
        await page.click('button[type="submit"]')
        
        # Navigate to adjust stock page
        await page.goto(f"{live_server.url}/admin-panel/inventory/adjust/{product.id}/")
        
        # Fill in adjustment form
        await page.fill('input[name="size"]', 'M')
        await page.fill('input[name="quantity"]', '10')
        await page.select_option('select[name="movement_type"]', 'restock')
        await page.select_option('select[name="reason"]', 'received_shipment')
        
        # Submit form
        await page.click('button[type="submit"]')
        
        # Check that we're redirected and stock was updated
        await page.wait_for_url(f"**/admin-panel/inventory/product/{product.id}/")
        product.refresh_from_db()
        assert product.get_stock_for_size('M') == 30  # 20 + 10
    
    @pytest.mark.asyncio
    async def test_inventory_settings_page(self, page, live_server, setup_test_data):
        """Test inventory settings page."""
        admin = setup_test_data['admin']
        
        # Login as admin
        await page.goto(f"{live_server.url}/accounts/login/")
        await page.fill('input[name="email"]', admin.email)
        await page.fill('input[name="password"]', 'testpass123')
        await page.click('button[type="submit"]')
        
        # Navigate to settings
        await page.goto(f"{live_server.url}/admin-panel/inventory/settings/")
        
        # Check that settings form is displayed
        assert await page.locator('text=Inventory Settings').is_visible()
        assert await page.locator('input[name="low_stock_threshold"]').is_visible()
        assert await page.locator('input[name="critical_stock_threshold"]').is_visible()
        
        # Update settings
        await page.fill('input[name="low_stock_threshold"]', '15')
        await page.fill('input[name="critical_stock_threshold"]', '8')
        await page.click('button[type="submit"]')
        
        # Verify settings were saved
        settings = InventorySettings.get_settings()
        assert settings.low_stock_threshold == 15
        assert settings.critical_stock_threshold == 8
    
    @pytest.mark.asyncio
    async def test_regular_user_cannot_access_inventory(self, page, live_server, db):
        """Test that regular users cannot access inventory pages."""
        # Create regular user
        user = User.objects.create_user(
            email='user@test.com',
            password='testpass123',
            role='customer',
            is_staff=False,
            is_superuser=False,
        )
        
        # Login as regular user
        await page.goto(f"{live_server.url}/accounts/login/")
        await page.fill('input[name="email"]', user.email)
        await page.fill('input[name="password"]', 'testpass123')
        await page.click('button[type="submit"]')
        
        # Try to access inventory list
        await page.goto(f"{live_server.url}/admin-panel/inventory/")
        
        # Should be redirected (status code 302) or show error
        # The page should not show inventory content
        assert not await page.locator('text=Inventory Management').is_visible(timeout=2000)

