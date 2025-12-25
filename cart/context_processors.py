"""
Context processors for cart app.
"""

from .models import Cart


def cart(request):
    """
    Add cart to template context.
    
    Usage in template:
    {{ cart.get_item_count }}
    {{ cart.get_total_price }}
    """
    if request.user.is_authenticated:
        cart_obj, _ = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart_obj, _ = Cart.objects.get_or_create(session_key=request.session.session_key)
    
    return {
        'cart': cart_obj
    }

