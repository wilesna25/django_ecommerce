"""
URL patterns for cart app.
"""

from django.urls import path
from . import views

app_name = 'cart'

urlpatterns = [
    path('', views.cart_view, name='view'),
    path('add/', views.add_to_cart, name='add'),
    path('remove/', views.remove_from_cart, name='remove'),
    path('update/', views.update_cart, name='update'),
    path('clear/', views.clear_cart, name='clear'),
]

