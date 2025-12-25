"""
URL patterns for orders app.
"""

from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('', views.order_history_view, name='history'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('<int:order_id>/', views.order_detail_view, name='detail'),
]

