"""
Pytest configuration and fixtures for Django NiceCommerce tests.
"""

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from products.models import Product, Category
from inventory.models import InventorySettings

User = get_user_model()


@pytest.fixture
def admin_user(db):
    """Create a super admin user for testing."""
    return User.objects.create_superuser(
        email='admin@test.com',
        password='testpass123',
        display_name='Admin User',
        role='admin',
        staff_role='super_admin',
        is_staff=True,
        is_superuser=True,
        is_active=True,
        email_verified=True,
    )


@pytest.fixture
def staff_user(db):
    """Create a staff user for testing."""
    return User.objects.create_user(
        email='staff@test.com',
        password='testpass123',
        display_name='Staff User',
        role='admin',
        staff_role='sales_manager',
        is_staff=True,
        is_superuser=False,
        is_active=True,
    )


@pytest.fixture
def regular_user(db):
    """Create a regular customer user for testing."""
    return User.objects.create_user(
        email='customer@test.com',
        password='testpass123',
        display_name='Customer User',
        role='customer',
        is_staff=False,
        is_superuser=False,
        is_active=True,
    )


@pytest.fixture
def admin_client(admin_user):
    """Create a test client logged in as admin."""
    client = Client()
    client.force_login(admin_user)
    return client


@pytest.fixture
def staff_client(staff_user):
    """Create a test client logged in as staff."""
    client = Client()
    client.force_login(staff_user)
    return client


@pytest.fixture
def regular_client(regular_user):
    """Create a test client logged in as regular user."""
    client = Client()
    client.force_login(regular_user)
    return client


@pytest.fixture
def category(db):
    """Create a test category."""
    return Category.objects.create(
        name='Test Category',
        slug='test-category',
        description='Test category description'
    )


@pytest.fixture
def product(db, category):
    """Create a test product with stock."""
    return Product.objects.create(
        name='Test Product',
        slug='test-product',
        description='Test product description',
        price=99.99,
        category=category,
        sizes={'S': 10, 'M': 20, 'L': 15, 'XL': 5},
        is_active=True,
    )


@pytest.fixture
def inventory_settings(db):
    """Create or get inventory settings."""
    return InventorySettings.get_settings()

