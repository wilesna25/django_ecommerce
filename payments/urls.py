"""
URL patterns for payments app.
"""

from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    # Create payment preference
    path('create/<int:order_id>/', views.create_payment_preference, name='create'),
    
    # Payment return URLs
    path('success/<int:order_id>/', views.payment_success, name='success'),
    path('failure/<int:order_id>/', views.payment_failure, name='failure'),
    path('pending/<int:order_id>/', views.payment_pending, name='pending'),
    
    # Webhook
    path('webhooks/mercadopago/', views.mercadopago_webhook, name='webhook'),
]

