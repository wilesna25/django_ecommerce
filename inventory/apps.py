"""
App configuration for inventory app.
"""

from django.apps import AppConfig


class InventoryConfig(AppConfig):
    """Configuration for inventory app."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'inventory'
    verbose_name = 'Inventory Management'
    
    def ready(self):
        """Import signals when app is ready."""
        try:
            import inventory.signals  # noqa: F401
        except ImportError:
            pass

