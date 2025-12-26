"""
Views for inventory management (admin-only access).
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q
from django.db import transaction
import json

from core.decorators import admin_required
from products.models import Product
from .models import StockMovement, InventorySettings, InventoryAlert
from .forms import StockAdjustmentForm, BulkStockAdjustmentForm, InventorySettingsForm
from .services import adjust_stock, bulk_adjust_stock, get_stock_history, get_inventory_summary
from admin_panel.utils import log_activity


@admin_required
def inventory_list(request):
    """
    List all products with their stock information.
    Only accessible by administrators.
    """
    products = Product.objects.filter(is_active=True).select_related('category')
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(slug__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )
    
    # Filter by stock status
    stock_filter = request.GET.get('stock', '')
    if stock_filter == 'low':
        # Filter products with low stock
        settings = InventorySettings.get_settings()
        low_stock_products = []
        for product in products:
            if product.total_stock < settings.low_stock_threshold:
                low_stock_products.append(product.id)
        products = products.filter(id__in=low_stock_products)
    elif stock_filter == 'out':
        # Filter out of stock products
        out_of_stock_products = []
        for product in products:
            if product.total_stock == 0:
                out_of_stock_products.append(product.id)
        products = products.filter(id__in=out_of_stock_products)
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        products = products.filter(category_id=category_filter)
    
    # Pagination
    paginator = Paginator(products, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get inventory summary
    summary = get_inventory_summary()
    
    # Get categories for filter
    from products.models import Category
    categories = Category.objects.all()
    
    context = {
        'products': page_obj,
        'search_query': search_query,
        'stock_filter': stock_filter,
        'category_filter': category_filter,
        'categories': categories,
        'summary': summary,
    }
    
    return render(request, 'inventory/list.html', context)


@admin_required
def inventory_detail(request, product_id):
    """
    Detail view for product inventory with stock history.
    Only accessible by administrators.
    """
    product = get_object_or_404(Product, id=product_id)
    
    # Get stock history
    size_filter = request.GET.get('size', '')
    stock_history = get_stock_history(product, size=size_filter if size_filter else None, limit=100)
    
    # Get active alerts for this product
    alerts = InventoryAlert.objects.filter(
        product=product,
        status='active'
    ).order_by('-created_at')
    
    # Get available sizes
    available_sizes = list(product.sizes.keys()) if product.sizes else []
    
    context = {
        'product': product,
        'stock_history': stock_history,
        'alerts': alerts,
        'available_sizes': available_sizes,
        'size_filter': size_filter,
    }
    
    return render(request, 'inventory/detail.html', context)


@admin_required
def inventory_adjust(request, product_id=None):
    """
    Form view for adjusting stock.
    Only accessible by administrators.
    """
    product = None
    size = None
    
    if product_id:
        product = get_object_or_404(Product, id=product_id)
        size = request.GET.get('size', '')
    
    if request.method == 'POST':
        form = StockAdjustmentForm(request.POST, product_id=product_id, size=size)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Check if user wants to set absolute value or adjust
                    set_absolute = form.cleaned_data.get('set_absolute_value', False)
                    quantity = form.cleaned_data['quantity']
                    product = form.cleaned_data['product']
                    size_value = form.cleaned_data['size']
                    
                    # If setting absolute value, calculate the adjustment needed
                    if set_absolute:
                        current_stock = product.get_stock_for_size(size_value)
                        # Calculate adjustment needed to reach the target quantity
                        quantity = quantity - current_stock
                    
                    movement = adjust_stock(
                        product=product,
                        size=size_value,
                        quantity=quantity,
                        movement_type=form.cleaned_data['movement_type'],
                        reason=form.cleaned_data.get('reason', ''),
                        notes=form.cleaned_data.get('notes', ''),
                        user=request.user
                    )
                    action_type = "set to" if set_absolute else "adjusted"
                    messages.success(
                        request,
                        f'Stock {action_type} successfully. New stock for {size_value}: '
                        f'{movement.quantity_after}'
                    )
                    return redirect('inventory:detail', product_id=form.cleaned_data['product'].id)
            except Exception as e:
                messages.error(request, f'Error adjusting stock: {str(e)}')
    else:
        form = StockAdjustmentForm(product_id=product_id, size=size)
    
    # Get products for dropdown
    products = Product.objects.filter(is_active=True).order_by('name')
    
    context = {
        'form': form,
        'product': product,
        'size': size,
        'products': products,
    }
    
    return render(request, 'inventory/adjust.html', context)


@admin_required
@require_http_methods(["POST"])
def inventory_adjust_ajax(request):
    """
    AJAX endpoint for quick stock adjustments.
    Only accessible by administrators.
    """
    try:
        data = json.loads(request.body)
        product_id = data.get('product_id')
        size = data.get('size')
        quantity = int(data.get('quantity', 0))
        movement_type = data.get('movement_type', 'adjustment')
        reason = data.get('reason', 'inventory_check')
        notes = data.get('notes', '')
        
        if not all([product_id, size, quantity != 0]):
            return JsonResponse({'error': 'Missing required fields'}, status=400)
        
        product = get_object_or_404(Product, id=product_id)
        
        with transaction.atomic():
            movement = adjust_stock(
                product=product,
                size=size,
                quantity=quantity,
                movement_type=movement_type,
                reason=reason,
                notes=notes,
                user=request.user
            )
            
            return JsonResponse({
                'success': True,
                'message': f'Stock adjusted successfully',
                'stock_before': movement.quantity_before,
                'stock_after': movement.quantity_after,
                'quantity': movement.quantity,
            })
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@admin_required
def get_product_sizes(request, product_id):
    """
    AJAX endpoint to get available sizes for a product.
    Only accessible by administrators.
    """
    try:
        product = get_object_or_404(Product, id=product_id)
        sizes = []
        
        # Check if product has sizes
        if product.sizes and isinstance(product.sizes, dict):
            for size in product.sizes.keys():
                stock = product.sizes.get(size, 0)
                sizes.append({
                    'size': size,
                    'stock': stock,
                    'display': f"{size} (Stock: {stock})"
                })
        
        return JsonResponse({
            'success': True,
            'sizes': sizes,
            'product_id': product_id,
            'product_name': product.name
        })
    except Product.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': f'Product with id {product_id} not found'
        }, status=404)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.exception(f"Error fetching sizes for product {product_id}: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@admin_required
def inventory_bulk_adjust(request):
    """
    Bulk stock adjustment form.
    Only accessible by administrators.
    """
    if request.method == 'POST':
        form = BulkStockAdjustmentForm(request.POST)
        if form.is_valid():
            try:
                products = form.cleaned_data['products']
                quantity = form.cleaned_data['quantity']
                movement_type = form.cleaned_data['movement_type']
                reason = form.cleaned_data.get('reason', '')
                notes = form.cleaned_data.get('notes', '')
                
                # Prepare adjustments
                adjustments = []
                for product in products:
                    # Apply to all sizes
                    for size in product.sizes.keys():
                        adjustments.append({
                            'product': product,
                            'size': size,
                            'quantity': quantity,
                            'movement_type': movement_type,
                            'reason': reason,
                            'notes': notes,
                        })
                
                # Perform bulk adjustments
                movements = bulk_adjust_stock(adjustments, user=request.user)
                
                messages.success(
                    request,
                    f'Bulk stock adjustment completed. {len(movements)} adjustments made.'
                )
                return redirect('inventory:list')
            
            except Exception as e:
                messages.error(request, f'Error performing bulk adjustment: {str(e)}')
    else:
        form = BulkStockAdjustmentForm()
    
    context = {
        'form': form,
    }
    
    return render(request, 'inventory/bulk_adjust.html', context)


@admin_required
def inventory_alerts(request):
    """
    List all inventory alerts.
    Only accessible by administrators.
    """
    alerts = InventoryAlert.objects.select_related('product', 'resolved_by').filter(
        status='active'
    ).order_by('-severity', '-created_at')
    
    # Filter by alert type
    alert_type_filter = request.GET.get('type', '')
    if alert_type_filter:
        alerts = alerts.filter(alert_type=alert_type_filter)
    
    # Pagination
    paginator = Paginator(alerts, 50)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'alerts': page_obj,
        'alert_type_filter': alert_type_filter,
        'alert_types': InventoryAlert.ALERT_TYPES,
    }
    
    return render(request, 'inventory/alerts.html', context)


@admin_required
@require_http_methods(["POST"])
def inventory_alert_resolve(request, alert_id):
    """
    Resolve an inventory alert.
    Only accessible by administrators.
    """
    alert = get_object_or_404(InventoryAlert, id=alert_id)
    alert.resolve(user=request.user)
    
    messages.success(request, 'Alert resolved successfully.')
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'message': 'Alert resolved'})
    
    return redirect('inventory:alerts')


@admin_required
def inventory_settings(request):
    """
    View and update inventory settings.
    Only accessible by administrators.
    """
    settings_obj = InventorySettings.get_settings()
    
    if request.method == 'POST':
        form = InventorySettingsForm(request.POST, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Inventory settings updated successfully.')
            
            log_activity(
                user=request.user,
                activity_type='product_stock_changed',
                title='Inventory Settings Updated',
                description='Inventory settings were updated',
                object_type='InventorySettings',
                object_id=settings_obj.id,
                new_values=form.cleaned_data
            )
            
            return redirect('inventory:settings')
    else:
        form = InventorySettingsForm(instance=settings_obj)
    
    context = {
        'form': form,
        'settings': settings_obj,
    }
    
    return render(request, 'inventory/settings.html', context)


@admin_required
def inventory_summary(request):
    """
    Inventory summary dashboard (JSON API for AJAX requests).
    Only accessible by administrators.
    """
    summary = get_inventory_summary()
    return JsonResponse(summary)

