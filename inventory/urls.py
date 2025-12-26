"""
URL patterns for inventory app.
"""

from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    # Inventory list
    path('', views.inventory_list, name='list'),
    
    # Product inventory detail
    path('product/<int:product_id>/', views.inventory_detail, name='detail'),
    
    # Stock adjustment
    path('adjust/', views.inventory_adjust, name='adjust'),
    path('adjust/<int:product_id>/', views.inventory_adjust, name='adjust_product'),
    path('adjust/ajax/', views.inventory_adjust_ajax, name='adjust_ajax'),
    path('product/<int:product_id>/sizes/', views.get_product_sizes, name='product_sizes'),
    
    # Bulk operations
    path('bulk-adjust/', views.inventory_bulk_adjust, name='bulk_adjust'),
    
    # Alerts
    path('alerts/', views.inventory_alerts, name='alerts'),
    path('alerts/<int:alert_id>/resolve/', views.inventory_alert_resolve, name='alert_resolve'),
    
    # Settings
    path('settings/', views.inventory_settings, name='settings'),
    
    # API endpoints
    path('summary/', views.inventory_summary, name='summary'),
]

