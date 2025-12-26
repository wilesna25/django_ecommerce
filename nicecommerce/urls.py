"""
URL configuration for nicecommerce project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.i18n import set_language as django_set_language

from core import views as core_views

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Language switcher (custom implementation)
    path('i18n/setlang/', core_views.set_language, name='set_language'),
    
    # Accounts (authentication)
    path('accounts/', include('accounts.urls')),
    
    # Admin Panel (must come before root pattern to avoid slug conflicts)
    path('admin-panel/', include('admin_panel.urls')),
    
    # Inventory Management (Admin only)
    path('admin-panel/inventory/', include('inventory.urls')),
    
    # Cart
    path('cart/', include('cart.urls')),
    
    # Orders
    path('orders/', include('orders.urls')),
    path('checkout/', include('orders.urls')),
    
    # Payments
    path('payments/', include('payments.urls')),
    
    # Products (home page is product list)
    path('products/', include('products.urls')),
    path('', include('products.urls')),  # Root also shows products
    
    # AI Chat API
    path('api/chat/', include('ai_chat.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
    # Debug toolbar
    if 'debug_toolbar' in settings.INSTALLED_APPS:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns

# Customize admin site
admin.site.site_header = "NiceCommerce Administration"
admin.site.site_title = "NiceCommerce Admin"
admin.site.index_title = "Welcome to NiceCommerce Administration"

