"""
Admin panel views for modern e-commerce dashboard.
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Sum, Count, Avg, F, DecimalField
from django.db.models.functions import TruncDate, TruncMonth
from django.db import transaction
from django.utils import timezone
from django.core.paginator import Paginator
from django.conf import settings
from datetime import timedelta
import json

from core.decorators import staff_required, admin_required
from products.models import Product, Category
from orders.models import Order, OrderItem
from accounts.models import User
from .models import ActivityLog, LowStockAlert, AnalyticsCache
from .utils import log_activity, check_low_stock, send_low_stock_notification
from .forms import AdminUserCreateForm, CustomerUserCreateForm, UserUpdateForm
from orders.forms import OrderStatusUpdateForm
from orders.services import OrderService

# Financial Control imports
try:
    from financial_control.models import Expenditure, CapitalInvestment, CostCategory, Currency
    FINANCIAL_CONTROL_AVAILABLE = True
except ImportError:
    FINANCIAL_CONTROL_AVAILABLE = False


@login_required
@staff_required
def dashboard(request):
    """Main admin dashboard with overview metrics."""
    
    # Date ranges
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    # Revenue metrics
    total_revenue = Order.objects.filter(
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).aggregate(total=Sum('total'))['total'] or 0
    
    revenue_today = Order.objects.filter(
        created_at__date=today,
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).aggregate(total=Sum('total'))['total'] or 0
    
    revenue_week = Order.objects.filter(
        created_at__date__gte=week_ago,
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).aggregate(total=Sum('total'))['total'] or 0
    
    revenue_month = Order.objects.filter(
        created_at__date__gte=month_ago,
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).aggregate(total=Sum('total'))['total'] or 0
    
    # Order metrics
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='pending').count()
    processing_orders = Order.objects.filter(status='processing').count()
    
    # Product metrics
    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    low_stock_count = LowStockAlert.objects.filter(resolved=False).count()
    
    # Customer metrics
    total_customers = User.objects.filter(role='customer').count()
    new_customers_week = User.objects.filter(
        role='customer',
        created_at__date__gte=week_ago
    ).count()
    
    # Recent activity
    recent_activities = ActivityLog.objects.select_related('user')[:10]
    
    # Sales trend (last 7 days)
    sales_trend = Order.objects.filter(
        created_at__date__gte=week_ago,
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        revenue=Sum('total'),
        orders=Count('id')
    ).order_by('date')
    
    # Top products (by revenue) - using Order items JSONField
    # Note: This is a simplified version. For better performance, consider using OrderItem model
    top_products = Product.objects.all()[:5]  # Placeholder - will be calculated in template
    
    context = {
        'total_revenue': total_revenue,
        'revenue_today': revenue_today,
        'revenue_week': revenue_week,
        'revenue_month': revenue_month,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'processing_orders': processing_orders,
        'total_products': total_products,
        'active_products': active_products,
        'low_stock_count': low_stock_count,
        'total_customers': total_customers,
        'new_customers_week': new_customers_week,
        'recent_activities': recent_activities,
        'sales_trend': json.dumps(list(sales_trend)),
        'top_products': top_products,
    }
    
    return render(request, 'admin_panel/dashboard.html', context)


@login_required
@staff_required
def products_list(request):
    """Products management page with inline editing."""
    
    products = Product.objects.select_related('category').all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(slug__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter == 'active':
        products = products.filter(is_active=True)
    elif status_filter == 'inactive':
        products = products.filter(is_active=False)
    # Note: low_stock filter will be handled after pagination in template
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        products = products.filter(category_id=category_filter)
    
    # Pagination
    paginator = Paginator(products, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    categories = Category.objects.all()
    
    context = {
        'products': page_obj,
        'categories': categories,
        'search_query': search_query,
        'status_filter': status_filter,
        'category_filter': category_filter,
    }
    
    return render(request, 'admin_panel/products.html', context)


@login_required
@staff_required
@require_http_methods(["POST"])
def product_quick_add(request):
    """
    Quick add product via AJAX with image upload support.
    
    Accepts multipart/form-data with the following fields:
    - name (required): Product name
    - category_id (required): Category ID
    - price (required): Product price
    - stock_level (optional): Initial stock level (default: 0)
    - description (optional): Product description
    - is_published (optional): Boolean, whether to publish immediately
    - image (optional): Product image file
    """
    
    try:
        # Handle both JSON (for backward compatibility) and FormData
        if request.content_type == 'application/json':
            data = json.loads(request.body)
            name = data.get('name')
            category_id = data.get('category_id')
            price = data.get('price')
            stock_level = data.get('stock_level', 0)
            description = data.get('description', '')
            is_published = data.get('is_published', True)
            image_file = None
        else:
            # Handle multipart/form-data
            name = request.POST.get('name')
            category_id = request.POST.get('category_id')
            price = request.POST.get('price')
            stock_level = int(request.POST.get('stock_level', 0) or 0)
            description = request.POST.get('description', '')
            is_published = request.POST.get('is_published') == 'on'
            image_file = request.FILES.get('image')
        
        # Validate required fields
        if not all([name, category_id, price]):
            return JsonResponse({'error': 'Missing required fields: name, category_id, and price are required'}, status=400)
        
        try:
            price = float(price)
            if price < 0:
                return JsonResponse({'error': 'Price must be a positive number'}, status=400)
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Invalid price format'}, status=400)
        
        category = get_object_or_404(Category, id=category_id)
        
        # Generate unique slug
        from django.utils.text import slugify
        base_slug = slugify(name)
        slug = base_slug
        counter = 1
        while Product.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        
        # Use transaction to ensure atomicity - product creation and image processing happen atomically
        with transaction.atomic():
            # Create product with initial stock
            product = Product.objects.create(
                name=name,
                slug=slug,
                description=description,
                price=price,
                category=category,
                sizes={'M': stock_level},  # Default size
                is_active=is_published
            )
            
            # Process image if provided (within transaction)
            if image_file:
                from .utils import process_product_image
                process_product_image(product, image_file)
            
            # Log activity (within transaction)
            log_activity(
                user=request.user,
                activity_type='product_created',
                title=f'Product Created: {product.name}',
                description=f'Product {product.name} was created via quick add',
                object_type='Product',
                object_id=product.id,
                new_values={
                    'name': product.name,
                    'price': str(product.price),
                    'category': category.name,
                    'stock': stock_level,
                    'has_image': bool(image_file)
                }
            )
            
            # Check low stock (within transaction)
            check_low_stock(product)
        
        return JsonResponse({
            'success': True,
            'product': {
                'id': product.id,
                'name': product.name,
                'price': str(product.price),
                'category': category.name,
                'stock': product.total_stock,
                'is_active': product.is_active,
                'has_image': bool(image_file)
            }
        })
        
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.exception("Error in product_quick_add")
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@staff_required
@require_http_methods(["POST"])
def product_inline_update(request, product_id):
    """Update product fields via inline editing."""
    
    product = get_object_or_404(Product, id=product_id)
    
    try:
        data = json.loads(request.body)
        field = data.get('field')
        value = data.get('value')
        
        old_values = {}
        new_values = {}
        
        if field == 'name':
            old_values['name'] = product.name
            product.name = value
            new_values['name'] = value
        elif field == 'price':
            old_values['price'] = str(product.price)
            product.price = value
            new_values['price'] = str(value)
        elif field == 'stock':
            # Update default size stock
            if 'M' in product.sizes:
                old_values['stock'] = product.sizes['M']
                # Create a new dictionary to ensure Django detects the change in JSONField
                new_sizes = dict(product.sizes)
                new_sizes['M'] = int(value)
                product.sizes = new_sizes
                new_values['stock'] = int(value)
        elif field == 'is_active':
            old_values['is_active'] = product.is_active
            product.is_active = value == 'true' or value is True
            new_values['is_active'] = product.is_active
        
        product.save()
        
        # Log activity
        activity_type = 'product_price_changed' if field == 'price' else 'product_updated'
        log_activity(
            user=request.user,
            activity_type=activity_type,
            title=f'Product Updated: {product.name}',
            description=f'Field {field} was updated',
            object_type='Product',
            object_id=product.id,
            old_values=old_values,
            new_values=new_values
        )
        
        # Check low stock if stock was updated
        if field == 'stock':
            check_low_stock(product)
        
        return JsonResponse({
            'success': True,
            'product': {
                'id': product.id,
                field: value if field != 'is_active' else product.is_active
            }
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@admin_required
@require_http_methods(["POST"])
def product_bulk_delete(request):
    """Bulk delete products."""
    
    try:
        data = json.loads(request.body)
        product_ids = data.get('product_ids', [])
        
        if not product_ids:
            return JsonResponse({'error': 'No products selected'}, status=400)
        
        products = Product.objects.filter(id__in=product_ids)
        product_names = [p.name for p in products]
        
        # Log activity before deletion
        log_activity(
            user=request.user,
            activity_type='product_bulk_delete',
            title=f'Bulk Delete: {len(product_ids)} products',
            description=f'Products deleted: {", ".join(product_names)}',
            object_type='Product',
            metadata={'product_ids': product_ids, 'count': len(product_ids)}
        )
        
        products.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'{len(product_ids)} products deleted successfully'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@staff_required
def orders_list(request):
    """Orders management page."""
    
    orders = Order.objects.select_related('user').all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        orders = orders.filter(
            Q(order_number__icontains=search_query) |
            Q(user__email__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # Pagination
    paginator = Paginator(orders, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'orders': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'status_choices': Order.STATUS_CHOICES,
    }
    
    return render(request, 'admin_panel/orders.html', context)


@login_required
@staff_required
@require_http_methods(["GET", "POST"])
def order_update(request, order_id):
    """Update order status with pending reason."""
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        form = OrderStatusUpdateForm(request.POST, instance=order)
        if form.is_valid():
            old_status = order.status
            new_status = form.cleaned_data['status']
            pending_reason = form.cleaned_data.get('pending_reason', '').strip()
            tracking_number = form.cleaned_data.get('tracking_number', '').strip()
            
            # Update order status using service
            OrderService.update_order_status(
                order=order,
                new_status=new_status,
                tracking_number=tracking_number if tracking_number else None,
                pending_reason=pending_reason if pending_reason else None
            )
            
            # Log activity
            log_activity(
                user=request.user,
                activity_type='order_status_update',
                title=f'Order {order.order_number} status updated',
                description=f'Status changed from {old_status} to {new_status}',
                related_object=order
            )
            
            messages.success(request, f'Order {order.order_number} status updated successfully.')
            return redirect('admin_panel:orders')
    else:
        form = OrderStatusUpdateForm(instance=order)
    
    context = {
        'order': order,
        'form': form,
    }
    
    return render(request, 'admin_panel/order_update.html', context)


@login_required
@staff_required
def customers_list(request):
    """Customers management page."""
    
    customers = User.objects.filter(role='customer')
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        customers = customers.filter(
            Q(email__icontains=search_query) |
            Q(display_name__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(customers, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'customers': page_obj,
        'search_query': search_query,
    }
    
    return render(request, 'admin_panel/customers.html', context)


@login_required
@staff_required
def analytics(request):
    """Analytics dashboard with real-time metrics."""
    
    # Revenue analytics
    today = timezone.now().date()
    month_ago = today - timedelta(days=30)
    
    # Daily revenue (last 30 days)
    daily_revenue = Order.objects.filter(
        created_at__date__gte=month_ago,
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        revenue=Sum('total'),
        orders=Count('id')
    ).order_by('date')
    
    # Monthly revenue (last 12 months)
    monthly_revenue = Order.objects.filter(
        created_at__date__gte=timezone.now().date() - timedelta(days=365),
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        revenue=Sum('total'),
        orders=Count('id')
    ).order_by('month')
    
    # Top products by revenue - calculate from order items JSON
    # Note: Since orders use JSONField for items, we'll calculate this differently
    top_products = Product.objects.all()[:10]  # Placeholder
    
    # Conversion metrics
    total_orders = Order.objects.count()
    completed_orders = Order.objects.filter(
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).count()
    conversion_rate = (completed_orders / total_orders * 100) if total_orders > 0 else 0
    
    # Average order value
    avg_order_value = Order.objects.filter(
        status__in=['paid', 'processing', 'shipped', 'delivered']
    ).aggregate(avg=Avg('total'))['avg'] or 0
    
    context = {
        'daily_revenue': json.dumps(list(daily_revenue)),
        'monthly_revenue': json.dumps(list(monthly_revenue)),
        'top_products': top_products,
        'conversion_rate': conversion_rate,
        'avg_order_value': avg_order_value,
        'total_orders': total_orders,
        'completed_orders': completed_orders,
    }
    
    return render(request, 'admin_panel/analytics.html', context)


@login_required
@staff_required
def audit_logs(request):
    """Audit logs page showing all activity."""
    
    logs = ActivityLog.objects.select_related('user').all()
    
    # Filter by type
    type_filter = request.GET.get('type', '')
    if type_filter:
        logs = logs.filter(type=type_filter)
    
    # Filter by user
    user_filter = request.GET.get('user', '')
    if user_filter:
        logs = logs.filter(user_id=user_filter)
    
    # Pagination
    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'logs': page_obj,
        'type_filter': type_filter,
        'user_filter': user_filter,
        'activity_types': ActivityLog.ACTIVITY_TYPES,
        'staff_users': User.objects.filter(is_staff=True),
    }
    
    return render(request, 'admin_panel/audit_logs.html', context)


@login_required
@staff_required
@require_http_methods(["GET"])
def global_search(request):
    """Global search API (Command Palette)."""
    
    query = request.GET.get('q', '').strip()
    
    if not query or len(query) < 2:
        return JsonResponse({'results': []})
    
    results = []
    
    # Search products
    products = Product.objects.filter(
        Q(name__icontains=query) |
        Q(slug__icontains=query)
    )[:5]
    for product in products:
        results.append({
            'type': 'product',
            'id': product.id,
            'title': product.name,
            'subtitle': f"${product.price} - {product.category.name}",
            'url': f'/admin-panel/products/?search={product.id}'
        })
    
    # Search orders
    orders = Order.objects.filter(
        Q(order_number__icontains=query)
    )[:5]
    for order in orders:
        results.append({
            'type': 'order',
            'id': order.id,
            'title': order.order_number,
            'subtitle': f"{order.user.email} - ${order.total}",
            'url': f'/admin-panel/orders/?search={order.order_number}'
        })
    
    # Search customers
    customers = User.objects.filter(
        Q(email__icontains=query) |
        Q(display_name__icontains=query)
    )[:5]
    for customer in customers:
        results.append({
            'type': 'customer',
            'id': customer.id,
            'title': customer.email,
            'subtitle': customer.display_name or 'No name',
            'url': f'/admin-panel/customers/?search={customer.email}'
        })
    
    # Search admin users (only if superuser)
    if request.user.is_superuser:
        admin_users = User.objects.filter(
            Q(role='admin') &
            (Q(email__icontains=query) | Q(display_name__icontains=query))
        )[:5]
        for admin_user in admin_users:
            results.append({
                'type': 'admin_user',
                'id': admin_user.id,
                'title': admin_user.email,
                'subtitle': f"{admin_user.get_staff_role_display() or 'Admin'} - {admin_user.display_name or 'No name'}",
                'url': f'/admin-panel/users/?search={admin_user.email}'
            })
    
    return JsonResponse({'results': results})


# User Management Views

@login_required
@admin_required
def users_list(request):
    """List all users (admin and customers)."""
    
    users = User.objects.all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        users = users.filter(
            Q(email__icontains=search_query) |
            Q(display_name__icontains=search_query)
        )
    
    # Filter by role
    role_filter = request.GET.get('role', '')
    if role_filter:
        users = users.filter(role=role_filter)
    
    # Filter by staff role
    staff_role_filter = request.GET.get('staff_role', '')
    if staff_role_filter:
        users = users.filter(staff_role=staff_role_filter)
    
    # Pagination
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'users': page_obj,
        'search_query': search_query,
        'role_filter': role_filter,
        'staff_role_filter': staff_role_filter,
        'role_choices': User.ROLE_CHOICES,
        'staff_role_choices': User.STAFF_ROLE_CHOICES,
    }
    
    return render(request, 'admin_panel/users.html', context)


@login_required
@admin_required
def user_create_admin(request):
    """Create a new admin user."""
    
    if request.method == 'POST':
        form = AdminUserCreateForm(request.POST, request=request)
        if form.is_valid():
            user = form.save()
            
            # Log activity
            log_activity(
                user=request.user,
                activity_type='user_created',
                title=f'Admin User Created: {user.email}',
                description=f'Admin user {user.email} was created with role {user.get_staff_role_display()}',
                object_type='User',
                object_id=user.id,
                new_values={
                    'email': user.email,
                    'role': user.role,
                    'staff_role': user.staff_role or '',
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser
                }
            )
            
            messages.success(request, f'Admin user {user.email} created successfully.')
            return redirect('admin_panel:users')
    else:
        form = AdminUserCreateForm(request=request)
    
    context = {
        'form': form,
        'form_title': 'Create Admin User',
        'user_type': 'admin'
    }
    
    return render(request, 'admin_panel/user_form.html', context)


@login_required
@admin_required
def user_create_customer(request):
    """Create a new customer user."""
    
    if request.method == 'POST':
        form = CustomerUserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Log activity
            log_activity(
                user=request.user,
                activity_type='user_created',
                title=f'Customer User Created: {user.email}',
                description=f'Customer user {user.email} was created',
                object_type='User',
                object_id=user.id,
                new_values={
                    'email': user.email,
                    'role': user.role
                }
            )
            
            messages.success(request, f'Customer user {user.email} created successfully.')
            return redirect('admin_panel:users')
    else:
        form = CustomerUserCreateForm()
    
    context = {
        'form': form,
        'form_title': 'Create Customer User',
        'user_type': 'customer'
    }
    
    return render(request, 'admin_panel/user_form.html', context)


@login_required
@admin_required
def user_update(request, user_id):
    """Update an existing user."""
    
    user = get_object_or_404(User, id=user_id)
    
    # Prevent editing yourself if you're not a superuser
    if user == request.user and not request.user.is_superuser:
        messages.error(request, 'You cannot edit your own account from here.')
        return redirect('admin_panel:users')
    
    if request.method == 'POST':
        # Use UserUpdateForm for updates (no password required)
        form = UserUpdateForm(request.POST, instance=user, request=request)
        
        if form.is_valid():
            old_values = {
                'email': user.email,
                'role': user.role,
                'staff_role': user.staff_role or '',
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'is_active': user.is_active
            }
            
            user = form.save()
            
            new_values = {
                'email': user.email,
                'role': user.role,
                'staff_role': user.staff_role or '',
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'is_active': user.is_active
            }
            
            # Check if role changed
            activity_type = 'user_updated'
            if old_values.get('role') != new_values.get('role') or old_values.get('staff_role') != new_values.get('staff_role'):
                activity_type = 'user_role_changed'
            
            # Log activity
            log_activity(
                user=request.user,
                activity_type=activity_type,
                title=f'User Updated: {user.email}',
                description=f'User {user.email} was updated',
                object_type='User',
                object_id=user.id,
                old_values=old_values,
                new_values=new_values
            )
            
            messages.success(request, f'User {user.email} updated successfully.')
            return redirect('admin_panel:users')
    else:
        # Use UserUpdateForm for updates
        form = UserUpdateForm(instance=user, request=request)
    
    context = {
        'form': form,
        'form_title': f'Update User: {user.email}',
        'user': user,
        'user_type': user.role
    }
    
    return render(request, 'admin_panel/user_form.html', context)


@login_required
@admin_required
@require_http_methods(["POST"])
def user_delete(request, user_id):
    """Delete a user."""
    
    user = get_object_or_404(User, id=user_id)
    
    # Prevent deleting yourself
    if user == request.user:
        messages.error(request, 'You cannot delete your own account.')
        return JsonResponse({'error': 'Cannot delete your own account'}, status=400)
    
    # Prevent deleting the last superuser
    if user.is_superuser and User.objects.filter(is_superuser=True).count() == 1:
        messages.error(request, 'Cannot delete the last superuser.')
        return JsonResponse({'error': 'Cannot delete the last superuser'}, status=400)
    
    user_email = user.email
    
    # Log activity before deletion
    log_activity(
        user=request.user,
        activity_type='user_deleted',
        title=f'User Deleted: {user_email}',
        description=f'User {user_email} was deleted',
        object_type='User',
        object_id=user.id,
        old_values={
            'email': user.email,
            'role': user.role,
            'staff_role': user.staff_role or ''
        }
    )
    
    user.delete()
    
    messages.success(request, f'User {user_email} deleted successfully.')
    return JsonResponse({'success': True, 'message': f'User {user_email} deleted successfully'})


@login_required
@admin_required
@require_http_methods(["POST"])
def user_toggle_active(request, user_id):
    """Toggle user active status."""
    
    user = get_object_or_404(User, id=user_id)
    
    # Prevent deactivating yourself
    if user == request.user:
        return JsonResponse({'error': 'Cannot deactivate your own account'}, status=400)
    
    old_status = user.is_active
    user.is_active = not user.is_active
    user.save()
    
    # Log activity
    log_activity(
        user=request.user,
        activity_type='user_updated',
        title=f'User Status Changed: {user.email}',
        description=f'User {user.email} status changed to {"Active" if user.is_active else "Inactive"}',
        object_type='User',
        object_id=user.id,
        old_values={'is_active': old_status},
        new_values={'is_active': user.is_active}
    )
    
    return JsonResponse({
        'success': True,
        'is_active': user.is_active,
        'message': f'User {user.email} is now {"active" if user.is_active else "inactive"}'
    })


# ============================================================================
# Financial Control Views
# ============================================================================

@login_required
@staff_required
def financial_control_dashboard(request):
    """Financial Control Dashboard - Overview."""
    if not FINANCIAL_CONTROL_AVAILABLE:
        messages.error(request, 'Financial Control module is not available.')
        return redirect('admin_panel:dashboard')
    
    from decimal import Decimal
    from datetime import timedelta
    
    today = timezone.now().date()
    this_month_start = today.replace(day=1)
    last_month_start = (this_month_start - timedelta(days=1)).replace(day=1)
    last_month_end = this_month_start - timedelta(days=1)
    
    # Expenditure stats
    expenditures_this_month = Expenditure.objects.filter(
        expense_date__gte=this_month_start,
        status__in=['approved', 'paid']
    )
    total_expenditures = expenditures_this_month.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0.00')
    expenditure_count = expenditures_this_month.count()
    
    # Investment stats
    investments_this_month = CapitalInvestment.objects.filter(
        investment_date__gte=this_month_start,
        status__in=['approved', 'completed']
    )
    total_investments = investments_this_month.aggregate(
        total=Sum('total_cost')
    )['total'] or Decimal('0.00')
    investment_count = investments_this_month.count()
    
    # Recent expenditures
    recent_expenditures = Expenditure.objects.select_related(
        'category', 'currency', 'created_by'
    ).order_by('-created_at')[:10]
    
    # Recent investments
    recent_investments = CapitalInvestment.objects.select_related(
        'category', 'currency', 'created_by'
    ).order_by('-created_at')[:10]
    
    # Calculate total financial activity
    total_financial_activity = total_expenditures + total_investments
    
    context = {
        'total_expenditures': total_expenditures,
        'expenditure_count': expenditure_count,
        'total_investments': total_investments,
        'investment_count': investment_count,
        'total_financial_activity': total_financial_activity,
        'recent_expenditures': recent_expenditures,
        'recent_investments': recent_investments,
    }
    
    return render(request, 'admin_panel/financial_control/dashboard.html', context)


@login_required
@staff_required
def expenditures_list(request):
    """List all expenditures."""
    if not FINANCIAL_CONTROL_AVAILABLE:
        messages.error(request, 'Financial Control module is not available.')
        return redirect('admin_panel:dashboard')
    
    expenditures = Expenditure.objects.select_related(
        'category', 'currency', 'created_by', 'approved_by'
    ).all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        expenditures = expenditures.filter(
            Q(reference_number__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(vendor__icontains=search_query) |
            Q(invoice_number__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        expenditures = expenditures.filter(status=status_filter)
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        expenditures = expenditures.filter(category_id=category_filter)
    
    # Filter by department
    department_filter = request.GET.get('department', '')
    if department_filter:
        expenditures = expenditures.filter(department=department_filter)
    
    # Date range filter
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    if date_from:
        expenditures = expenditures.filter(expense_date__gte=date_from)
    if date_to:
        expenditures = expenditures.filter(expense_date__lte=date_to)
    
    # Pagination
    paginator = Paginator(expenditures, 25)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    categories = CostCategory.objects.filter(is_active=True).order_by('name')
    departments = Expenditure.objects.exclude(
        department=''
    ).values_list('department', flat=True).distinct().order_by('department')
    
    context = {
        'expenditures': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'department_filter': department_filter,
        'date_from': date_from,
        'date_to': date_to,
        'categories': categories,
        'departments': departments,
        'status_choices': Expenditure.STATUS_CHOICES,
    }
    
    return render(request, 'admin_panel/financial_control/expenditures.html', context)


@login_required
@admin_required
def investments_list(request):
    """List all capital investments (admin only)."""
    if not FINANCIAL_CONTROL_AVAILABLE:
        messages.error(request, 'Financial Control module is not available.')
        return redirect('admin_panel:dashboard')
    
    investments = CapitalInvestment.objects.select_related(
        'category', 'currency', 'created_by', 'approved_by'
    ).all()
    
    # Search
    search_query = request.GET.get('search', '')
    if search_query:
        investments = investments.filter(
            Q(reference_number__icontains=search_query) |
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(vendor__icontains=search_query)
        )
    
    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        investments = investments.filter(status=status_filter)
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        investments = investments.filter(category_id=category_filter)
    
    # Pagination
    paginator = Paginator(investments, 25)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    categories = CostCategory.objects.filter(is_active=True).order_by('name')
    
    context = {
        'investments': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'categories': categories,
        'status_choices': CapitalInvestment.STATUS_CHOICES,
    }
    
    return render(request, 'admin_panel/financial_control/investments.html', context)


@login_required
@staff_required
def expenditure_add(request):
    """Add a new expenditure."""
    if not FINANCIAL_CONTROL_AVAILABLE:
        messages.error(request, 'Financial Control module is not available.')
        return redirect('admin_panel:dashboard')
    
    from admin_panel.forms import ExpenditureForm
    
    if request.method == 'POST':
        form = ExpenditureForm(request.POST)
        if form.is_valid():
            expenditure = form.save(commit=False)
            expenditure.created_by = request.user
            expenditure.save()
            
            # Log activity
            log_activity(
                user=request.user,
                activity_type='expenditure_created',
                title=f'Expenditure Created: {expenditure.reference_number}',
                description=f'Expenditure {expenditure.reference_number} was created',
                object_type='Expenditure',
                object_id=expenditure.id,
                new_values={
                    'reference_number': expenditure.reference_number,
                    'amount': str(expenditure.amount),
                    'total_amount': str(expenditure.total_amount),
                    'status': expenditure.status
                }
            )
            
            messages.success(request, f'Expenditure {expenditure.reference_number} created successfully.')
            return redirect('admin_panel:financial_control_expenditures')
    else:
        form = ExpenditureForm()
    
    context = {
        'form': form,
        'form_title': 'Add Expenditure',
        'back_url': 'admin_panel:financial_control_expenditures',
    }
    
    return render(request, 'admin_panel/financial_control/expenditure_form.html', context)


@login_required
@staff_required
def expenditure_edit(request, expenditure_id):
    """Edit an expenditure."""
    if not FINANCIAL_CONTROL_AVAILABLE:
        messages.error(request, 'Financial Control module is not available.')
        return redirect('admin_panel:dashboard')
    
    from admin_panel.forms import ExpenditureForm
    
    expenditure = get_object_or_404(Expenditure, id=expenditure_id)
    
    # Check if period is closed
    if expenditure.is_closed:
        messages.error(request, 'Cannot edit expenditure in a closed financial period.')
        return redirect('admin_panel:financial_control_expenditures')
    
    if request.method == 'POST':
        form = ExpenditureForm(request.POST, instance=expenditure)
        if form.is_valid():
            old_status = expenditure.status
            expenditure = form.save()
            
            # Handle approval
            if expenditure.status == 'approved' and not expenditure.approved_by:
                expenditure.approved_by = request.user
                expenditure.approved_at = timezone.now()
                expenditure.save()
            
            # Log activity
            log_activity(
                user=request.user,
                activity_type='expenditure_updated',
                title=f'Expenditure Updated: {expenditure.reference_number}',
                description=f'Expenditure {expenditure.reference_number} was updated',
                object_type='Expenditure',
                object_id=expenditure.id,
                old_values={'status': old_status},
                new_values={'status': expenditure.status}
            )
            
            messages.success(request, f'Expenditure {expenditure.reference_number} updated successfully.')
            return redirect('admin_panel:financial_control_expenditures')
    else:
        form = ExpenditureForm(instance=expenditure)
    
    context = {
        'form': form,
        'expenditure': expenditure,
        'form_title': f'Edit Expenditure: {expenditure.reference_number}',
        'back_url': 'admin_panel:financial_control_expenditures',
    }
    
    return render(request, 'admin_panel/financial_control/expenditure_form.html', context)


@login_required
@admin_required
def investment_add(request):
    """Add a new capital investment."""
    if not FINANCIAL_CONTROL_AVAILABLE:
        messages.error(request, 'Financial Control module is not available.')
        return redirect('admin_panel:dashboard')
    
    from admin_panel.forms import CapitalInvestmentForm
    
    if request.method == 'POST':
        form = CapitalInvestmentForm(request.POST)
        if form.is_valid():
            investment = form.save(commit=False)
            investment.created_by = request.user
            investment.save()
            
            # Log activity
            log_activity(
                user=request.user,
                activity_type='investment_created',
                title=f'Investment Created: {investment.reference_number}',
                description=f'Investment {investment.reference_number} was created',
                object_type='CapitalInvestment',
                object_id=investment.id,
                new_values={
                    'reference_number': investment.reference_number,
                    'initial_cost': str(investment.initial_cost),
                    'total_cost': str(investment.total_cost),
                    'status': investment.status
                }
            )
            
            messages.success(request, f'Investment {investment.reference_number} created successfully.')
            return redirect('admin_panel:financial_control_investments')
    else:
        form = CapitalInvestmentForm()
    
    context = {
        'form': form,
        'form_title': 'Add Capital Investment',
        'back_url': 'admin_panel:financial_control_investments',
    }
    
    return render(request, 'admin_panel/financial_control/investment_form.html', context)


@login_required
@admin_required
def investment_edit(request, investment_id):
    """Edit a capital investment."""
    if not FINANCIAL_CONTROL_AVAILABLE:
        messages.error(request, 'Financial Control module is not available.')
        return redirect('admin_panel:dashboard')
    
    from admin_panel.forms import CapitalInvestmentForm
    
    investment = get_object_or_404(CapitalInvestment, id=investment_id)
    
    # Check if period is closed
    if investment.is_closed:
        messages.error(request, 'Cannot edit investment in a closed financial period.')
        return redirect('admin_panel:financial_control_investments')
    
    if request.method == 'POST':
        form = CapitalInvestmentForm(request.POST, instance=investment)
        if form.is_valid():
            old_status = investment.status
            investment = form.save()
            
            # Handle approval
            if investment.status == 'approved' and not investment.approved_by:
                investment.approved_by = request.user
                investment.approved_at = timezone.now()
                investment.save()
            
            # Log activity
            log_activity(
                user=request.user,
                activity_type='investment_updated',
                title=f'Investment Updated: {investment.reference_number}',
                description=f'Investment {investment.reference_number} was updated',
                object_type='CapitalInvestment',
                object_id=investment.id,
                old_values={'status': old_status},
                new_values={'status': investment.status}
            )
            
            messages.success(request, f'Investment {investment.reference_number} updated successfully.')
            return redirect('admin_panel:financial_control_investments')
    else:
        form = CapitalInvestmentForm(instance=investment)
    
    context = {
        'form': form,
        'investment': investment,
        'form_title': f'Edit Investment: {investment.reference_number}',
        'back_url': 'admin_panel:financial_control_investments',
    }
    
    return render(request, 'admin_panel/financial_control/investment_form.html', context)

