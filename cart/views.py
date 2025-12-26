"""
Views for cart app.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from django.contrib import messages
from django.db import transaction

from .models import Cart
from .services import CartService
from products.models import Product


def get_or_create_cart(request):
    """
    Helper to get or create cart for user or session.
    
    This function uses CartService for consistency across the application.
    """
    if request.user.is_authenticated:
        cart = CartService.get_or_create_user_cart(request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart = CartService.get_or_create_session_cart(request.session.session_key)
    return cart


@require_http_methods(["GET"])
def cart_view(request):
    """View for displaying cart."""
    cart = get_or_create_cart(request)
    
    # Get full product details for cart items
    cart_items = []
    for item in cart.items:
        try:
            product = Product.objects.get(id=item['product_id'], is_active=True)
            cart_items.append({
                'product': product,
                'size': item.get('size', ''),
                'quantity': item.get('quantity', 1),
                'subtotal': float(product.price) * item.get('quantity', 1),
            })
        except Product.DoesNotExist:
            # Remove invalid items
            cart.remove_item(item['product_id'], item.get('size', ''))
    
    context = {
        'cart': cart,
        'cart_items': cart_items,
        'total': cart.get_total_price(),
    }
    
    return render(request, 'cart/view.html', context)


@require_http_methods(["POST"])
def add_to_cart(request):
    """Add item to cart."""
    cart = get_or_create_cart(request)
    
    product_id = request.POST.get('product_id')
    size = request.POST.get('size', '').strip()
    quantity = int(request.POST.get('quantity', 1))
    
    if not product_id or not size:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Product ID and size are required'}, status=400)
        messages.error(request, 'Product ID and size are required.')
        return redirect('cart:view')
    
    try:
        product = Product.objects.get(id=product_id, is_active=True)
        
        # Check stock availability
        available_stock = product.get_stock_for_size(size)
        if available_stock < quantity:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'error': f'Only {available_stock} items available in size {size}'
                }, status=400)
            messages.error(request, f'Only {available_stock} items available in size {size}')
            return redirect('products:detail', slug=product.slug)
        
        # Add to cart
        cart.add_item(product_id, size, quantity)
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'{product.name} added to cart',
                'cart_count': cart.get_item_count(),
                'cart_total': str(cart.get_total_price())
            })
        
        messages.success(request, f'{product.name} added to cart!')
        return redirect('cart:view')
        
    except Product.DoesNotExist:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Product not found'}, status=404)
        messages.error(request, 'Product not found.')
        return redirect('products:list')
    except ValueError as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': str(e)}, status=400)
        messages.error(request, str(e))
        return redirect('products:list')


@require_http_methods(["POST"])
def remove_from_cart(request):
    """Remove item from cart."""
    cart = get_or_create_cart(request)
    
    product_id = request.POST.get('product_id')
    size = request.POST.get('size', '').strip()
    
    if not product_id or not size:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Product ID and size are required'}, status=400)
        messages.error(request, 'Product ID and size are required.')
        return redirect('cart:view')
    
    try:
        product = Product.objects.get(id=product_id)
        product_name = product.name
    except Product.DoesNotExist:
        product_name = 'Product'
    
    cart.remove_item(product_id, size)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': f'{product_name} removed from cart',
            'cart_count': cart.get_item_count(),
            'cart_total': str(cart.get_total_price())
        })
    
    messages.success(request, f'{product_name} removed from cart.')
    return redirect('cart:view')


@require_http_methods(["POST"])
def update_cart(request):
    """Update item quantity in cart."""
    cart = get_or_create_cart(request)
    
    product_id = request.POST.get('product_id')
    size = request.POST.get('size', '').strip()
    quantity = int(request.POST.get('quantity', 1))
    
    if not product_id or not size:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Product ID and size are required'}, status=400)
        messages.error(request, 'Product ID and size are required.')
        return redirect('cart:view')
    
    try:
        product = Product.objects.get(id=product_id, is_active=True)
        
        # Check stock availability
        if quantity > 0:
            available_stock = product.get_stock_for_size(size)
            if available_stock < quantity:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'error': f'Only {available_stock} items available in size {size}'
                    }, status=400)
                messages.error(request, f'Only {available_stock} items available in size {size}')
                return redirect('cart:view')
        
        cart.update_item_quantity(product_id, size, quantity)
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': 'Cart updated',
                'cart_count': cart.get_item_count(),
                'cart_total': str(cart.get_total_price())
            })
        
        messages.success(request, 'Cart updated.')
        return redirect('cart:view')
        
    except Product.DoesNotExist:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Product not found'}, status=404)
        messages.error(request, 'Product not found.')
        return redirect('cart:view')


@require_http_methods(["POST"])
def clear_cart(request):
    """Clear all items from cart."""
    cart = get_or_create_cart(request)
    cart.clear()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': 'Cart cleared',
            'cart_count': 0,
            'cart_total': '0.00'
        })
    
    messages.success(request, 'Cart cleared.')
    return redirect('cart:view')

