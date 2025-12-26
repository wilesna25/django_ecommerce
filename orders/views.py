"""
Views for orders app.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.db import transaction

from .models import Order
from .services import OrderService
from .forms import CheckoutForm
from cart.models import Cart
from cart.views import get_or_create_cart
from core.decorators import rate_limit_by_user
from django.conf import settings


@login_required
@rate_limit_by_user(
    requests=getattr(settings, 'RATELIMIT_CHECKOUT_ATTEMPTS', 10),
    period=getattr(settings, 'RATELIMIT_CHECKOUT_PERIOD', 60),
    block=True
)
@require_http_methods(["GET", "POST"])
def checkout_view(request):
    """View for checkout process."""
    cart = get_or_create_cart(request)
    
    # Validate cart
    if not cart.items:
        messages.error(request, 'Your cart is empty.')
        return redirect('cart:view')
    
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Create order (pass form object - service will handle conversion)
                    order = OrderService.create_order(
                        user=request.user,
                        cart=cart,
                        shipping_address=form
                    )
                    
                    # Redirect to payment
                    messages.success(request, 'Order created successfully! Redirecting to payment...')
                    return redirect('payments:create', order_id=order.id)
                    
            except ValueError as e:
                messages.error(request, str(e))
                return redirect('cart:view')
            except Exception as e:
                messages.error(request, 'An error occurred. Please try again.')
                # Log error in production
                return redirect('cart:view')
    else:
        # Pre-fill form with user data if available
        initial = {}
        if request.user.email:
            initial['email'] = request.user.email
        if request.user.display_name:
            initial['full_name'] = request.user.display_name
        
        form = CheckoutForm(initial=initial)
    
    # Get cart items for display
    cart_items = []
    for item in cart.items:
        from products.models import Product
        try:
            product = Product.objects.get(id=item['product_id'], is_active=True)
            cart_items.append({
                'product': product,
                'size': item.get('size', ''),
                'quantity': item.get('quantity', 1),
                'subtotal': float(product.price) * item.get('quantity', 1),
            })
        except Product.DoesNotExist:
            continue
    
    context = {
        'form': form,
        'cart': cart,
        'cart_items': cart_items,
        'subtotal': cart.get_total_price(),
        'shipping': 0,  # Free shipping
        'tax': 0,
        'total': cart.get_total_price(),
    }
    
    return render(request, 'orders/checkout.html', context)


@login_required
@require_http_methods(["GET"])
def order_history_view(request):
    """View for displaying user's order history."""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    
    context = {
        'orders': orders,
    }
    
    return render(request, 'orders/history.html', context)


@login_required
@require_http_methods(["GET"])
def order_detail_view(request, order_id):
    """View for displaying order details."""
    # Allow staff/admin to view any order, regular users can only view their own
    if request.user.is_staff or request.user.is_superuser or (hasattr(request.user, 'role') and request.user.role == 'admin'):
        order = get_object_or_404(Order, id=order_id)
    else:
        order = get_object_or_404(Order, id=order_id, user=request.user)
    
    # Parse order items from JSON
    order_items = []
    for item in order.items:
        order_items.append({
            'product_name': item.get('product_name', 'Unknown'),
            'size': item.get('size', ''),
            'quantity': item.get('quantity', 1),
            'price': item.get('price', '0'),
            'subtotal': float(item.get('price', 0)) * item.get('quantity', 1),
            'image_url': item.get('image_url', ''),
        })
    
    context = {
        'order': order,
        'order_items': order_items,
    }
    
    return render(request, 'orders/detail.html', context)

