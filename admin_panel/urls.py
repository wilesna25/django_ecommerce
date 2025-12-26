"""
URL patterns for admin_panel app.
"""

from django.urls import path
from . import views

app_name = 'admin_panel'

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Products
    path('products/', views.products_list, name='products'),
    path('products/quick-add/', views.product_quick_add, name='product_quick_add'),
    path('products/<int:product_id>/update/', views.product_inline_update, name='product_inline_update'),
    path('products/bulk-delete/', views.product_bulk_delete, name='product_bulk_delete'),
    
    # Orders
    path('orders/', views.orders_list, name='orders'),
    path('orders/<int:order_id>/update/', views.order_update, name='order_update'),
    
    # Customers
    path('customers/', views.customers_list, name='customers'),
    
    # Analytics
    path('analytics/', views.analytics, name='analytics'),
    
    # Audit Logs
    path('audit-logs/', views.audit_logs, name='audit_logs'),
    
    # Global Search (Command Palette)
    path('search/', views.global_search, name='global_search'),
    
    # User Management
    path('users/', views.users_list, name='users'),
    path('users/create-admin/', views.user_create_admin, name='user_create_admin'),
    path('users/create-customer/', views.user_create_customer, name='user_create_customer'),
    path('users/<int:user_id>/update/', views.user_update, name='user_update'),
    path('users/<int:user_id>/delete/', views.user_delete, name='user_delete'),
    path('users/<int:user_id>/toggle-active/', views.user_toggle_active, name='user_toggle_active'),
    
    # Financial Control
    path('financial-control/', views.financial_control_dashboard, name='financial_control_dashboard'),
    path('financial-control/expenditures/', views.expenditures_list, name='financial_control_expenditures'),
    path('financial-control/expenditures/add/', views.expenditure_add, name='financial_control_expenditure_add'),
    path('financial-control/expenditures/<int:expenditure_id>/edit/', views.expenditure_edit, name='financial_control_expenditure_edit'),
    path('financial-control/investments/', views.investments_list, name='financial_control_investments'),
    path('financial-control/investments/add/', views.investment_add, name='financial_control_investment_add'),
    path('financial-control/investments/<int:investment_id>/edit/', views.investment_edit, name='financial_control_investment_edit'),
]

