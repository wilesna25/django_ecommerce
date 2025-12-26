"""
Cart service for handling cart operations and merging logic.

This service provides business logic for cart operations, especially
for merging session-based carts with user carts during authentication.
"""

from typing import Optional, List, Dict, Any
from django.db import transaction
from django.conf import settings
from .models import Cart


class CartService:
    """
    Service class for cart operations.
    
    Provides methods for cart merging, which is essential for maintaining
    cart consistency when users log in or sign up.
    
    Best Practices:
    - All cart operations are transactional to ensure data consistency
    - Merging preserves all items from both carts (session and user)
    - Duplicate items (same product_id + size) are consolidated with quantities summed
    - Session carts are cleaned up after successful merge
    """
    
    @staticmethod
    @transaction.atomic
    def merge_carts(
        user_cart: Cart,
        session_cart: Optional[Cart] = None,
        session_key: Optional[str] = None
    ) -> Cart:
        """
        Merge a session cart into a user cart.
        
        This method combines items from both carts:
        1. If an item exists in both carts (same product_id + size), quantities are summed
        2. Items unique to each cart are preserved
        3. After merge, session cart is deleted to prevent duplicates
        
        Args:
            user_cart: The cart belonging to an authenticated user
            session_cart: Optional cart object to merge. If None, will try to find by session_key
            session_key: Optional session key to find session cart if session_cart not provided
            
        Returns:
            Cart: The merged user cart
            
        Example:
            >>> user_cart = Cart.objects.get(user=user)
            >>> session_cart = Cart.objects.get(session_key=session_key)
            >>> merged_cart = CartService.merge_carts(user_cart, session_cart)
            >>> print(merged_cart.get_item_count())  # Combined item count
        """
        # If no session cart provided, try to get it by session_key
        if session_cart is None and session_key:
            try:
                session_cart = Cart.objects.get(session_key=session_key, user__isnull=True)
            except Cart.DoesNotExist:
                session_cart = None
        
        # If still no session cart, return user cart as-is
        if session_cart is None or not session_cart.items:
            return user_cart
        
        # If user cart has no items, just copy session cart items
        if not user_cart.items:
            user_cart.items = session_cart.items.copy()
            user_cart.save(update_fields=['items', 'updated_at'])
            session_cart.delete()
            return user_cart
        
        # Merge items from both carts
        merged_items = CartService._merge_items(user_cart.items, session_cart.items)
        
        # Update user cart with merged items
        user_cart.items = merged_items
        user_cart.save(update_fields=['items', 'updated_at'])
        
        # Delete session cart after successful merge
        session_cart.delete()
        
        return user_cart
    
    @staticmethod
    def _merge_items(user_items: List[Dict[str, Any]], session_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Merge two lists of cart items.
        
        Items are identified by product_id + size combination.
        If an item exists in both lists, quantities are summed.
        
        Args:
            user_items: List of items from user cart
            session_items: List of items from session cart
            
        Returns:
            List[Dict]: Merged list of items
        """
        # Create a dictionary to track items by (product_id, size)
        merged_dict: Dict[tuple, Dict[str, Any]] = {}
        
        # Add items from user cart first (user cart takes precedence in case of conflicts)
        for item in user_items:
            key = (str(item['product_id']), item.get('size', ''))
            merged_dict[key] = item.copy()
        
        # Add items from session cart, merging quantities if duplicate
        for item in session_items:
            key = (str(item['product_id']), item.get('size', ''))
            if key in merged_dict:
                # Item exists in both carts - sum the quantities
                existing_quantity = merged_dict[key].get('quantity', 1)
                new_quantity = item.get('quantity', 1)
                merged_dict[key]['quantity'] = existing_quantity + new_quantity
            else:
                # New item from session cart
                merged_dict[key] = item.copy()
        
        # Convert back to list
        return list(merged_dict.values())
    
    @staticmethod
    @transaction.atomic
    def get_or_create_user_cart(user) -> Cart:
        """
        Get or create a cart for an authenticated user.
        
        Args:
            user: Authenticated user instance
            
        Returns:
            Cart: User's cart
        """
        cart, created = Cart.objects.get_or_create(user=user)
        return cart
    
    @staticmethod
    @transaction.atomic
    def get_or_create_session_cart(session_key: str) -> Cart:
        """
        Get or create a cart for an anonymous session.
        
        Args:
            session_key: Django session key
            
        Returns:
            Cart: Session cart
        """
        cart, created = Cart.objects.get_or_create(
            session_key=session_key,
            user__isnull=True
        )
        return cart
    
    @staticmethod
    def merge_cart_on_login(user, session_key: str) -> Cart:
        """
        Merge session cart into user cart when user logs in.
        
        This is the main method called during login/signup flow.
        
        Args:
            user: The user who just logged in
            session_key: The session key before login
            
        Returns:
            Cart: The merged user cart
            
        Example:
            >>> # In LoginView.form_valid()
            >>> cart = CartService.merge_cart_on_login(user, request.session.session_key)
        """
        # Get or create user cart
        user_cart = CartService.get_or_create_user_cart(user)
        
        # Try to find and merge session cart
        try:
            session_cart = Cart.objects.get(session_key=session_key, user__isnull=True)
            return CartService.merge_carts(user_cart, session_cart)
        except Cart.DoesNotExist:
            # No session cart exists, return user cart
            return user_cart
        except Cart.MultipleObjectsReturned:
            # Edge case: multiple session carts exist (shouldn't happen, but handle gracefully)
            # Merge all session carts
            session_carts = Cart.objects.filter(session_key=session_key, user__isnull=True)
            merged_cart = user_cart
            for session_cart in session_carts:
                merged_cart = CartService.merge_carts(merged_cart, session_cart)
            return merged_cart

