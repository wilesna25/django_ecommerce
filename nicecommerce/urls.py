"""
URL configuration for nicecommerce project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Accounts (authentication)
    path('accounts/', include('accounts.urls')),
    
    # Products (home page is product list)
    path('products/', include('products.urls')),
    path('', include('products.urls')),  # Root also shows products
    
    # Cart
    path('cart/', include('cart.urls')),
    
    # Orders
    path('orders/', include('orders.urls')),
    path('checkout/', include('orders.urls')),
    
    # Payments
    path('payments/', include('payments.urls')),
    
    # Admin Panel
    path('admin-panel/', include('admin_panel.urls')),
    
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

