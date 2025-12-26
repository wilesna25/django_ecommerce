"""
Context processors for cart app.
"""

from .services import CartService


def cart(request):
    """
    Add cart to template context.
    
    Usage in template:
    {{ cart.get_item_count }}
    {{ cart.get_total_price }}
    """
    if request.user.is_authenticated:
        cart_obj = CartService.get_or_create_user_cart(request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart_obj = CartService.get_or_create_session_cart(request.session.session_key)
    
    return {
        'cart': cart_obj
    }

