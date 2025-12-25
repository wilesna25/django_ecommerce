"""
URL patterns for products app.
"""

from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.ProductListView.as_view(), name='list'),
    path('search/', views.search_products, name='search'),
    path('<slug:slug>/', views.ProductDetailView.as_view(), name='detail'),
    path('<int:product_id>/waitlist/', views.join_waitlist, name='waitlist'),
]

