"""
Views for products app.
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.contrib import messages
from django.urls import reverse
from urllib.parse import urlencode

from .models import Product, Category, Waitlist
from .forms import ProductSearchForm
from cart.models import Cart
from core.decorators import rate_limit_by_ip
from django.conf import settings


class ProductListView(ListView):
    """View for displaying list of products."""
    
    model = Product
    template_name = 'products/list.html'
    context_object_name = 'products'
    paginate_by = 20
    
    @classmethod
    def as_view(cls, **initkwargs):
        """Apply rate limiting to the view."""
        view = super().as_view(**initkwargs)
        return rate_limit_by_ip(
            requests=getattr(settings, 'RATELIMIT_PUBLIC_PAGES', 100),
            period=getattr(settings, 'RATELIMIT_PUBLIC_PAGES_PERIOD', 60),
            block=True
        )(view)
    
    def get_queryset(self):
        """Filter active products and handle search/category filtering."""
        queryset = Product.objects.filter(is_active=True).select_related('category')
        
        # Filter by category if provided
        category_slug = self.request.GET.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        
        # Search functionality
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(category__name__icontains=search_query)
            )
        
        # Filter drops
        is_drop = self.request.GET.get('is_drop')
        if is_drop == 'true':
            queryset = queryset.filter(is_drop=True)
        
        # Ordering
        ordering = self.request.GET.get('ordering', '-created_at')
        valid_ordering = ['name', '-name', 'price', '-price', '-created_at']
        if ordering in valid_ordering:
            queryset = queryset.order_by(ordering)
        
        return queryset
    
    def build_query_string(self, **override_params):
        """
        Build a query string preserving current filters.
        Override specific params by passing them as keyword arguments.
        """
        params = {}
        
        # Get current filters
        if self.request.GET.get('category'):
            params['category'] = self.request.GET.get('category')
        if self.request.GET.get('search'):
            params['search'] = self.request.GET.get('search')
        if self.request.GET.get('is_drop') == 'true':
            params['is_drop'] = 'true'
        ordering = self.request.GET.get('ordering', '-created_at')
        if ordering != '-created_at':
            params['ordering'] = ordering
        
        # Override with new params
        params.update(override_params)
        
        # Remove None values and empty strings
        params = {k: v for k, v in params.items() if v is not None and v != ''}
        
        return urlencode(params) if params else ''
    
    def get_context_data(self, **kwargs):
        """Add additional context data."""
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['selected_category'] = self.request.GET.get('category')
        context['search_query'] = self.request.GET.get('search', '')
        context['search_form'] = ProductSearchForm(self.request.GET or None)
        context['is_drop'] = self.request.GET.get('is_drop') == 'true'
        context['current_ordering'] = self.request.GET.get('ordering', '-created_at')
        
        # Build URLs for filter links that preserve other filters
        base_url = reverse('products:list')
        
        # All categories link (preserves search, ordering, but removes category and is_drop)
        all_params = {}
        if context['search_query']:
            all_params['search'] = context['search_query']
        if context['current_ordering'] != '-created_at':
            all_params['ordering'] = context['current_ordering']
        if all_params:
            context['all_categories_url'] = base_url + '?' + urlencode(all_params)
        else:
            context['all_categories_url'] = base_url
        
        # Build category URLs - create list with URLs
        category_list = []
        for category in context['categories']:
            cat_params = {'category': category.slug}
            if context['search_query']:
                cat_params['search'] = context['search_query']
            if context['is_drop']:
                cat_params['is_drop'] = 'true'
            if context['current_ordering'] != '-created_at':
                cat_params['ordering'] = context['current_ordering']
            category_list.append({
                'slug': category.slug,
                'name': category.name,
                'url': base_url + '?' + urlencode(cat_params)
            })
        context['category_list'] = category_list
        
        # Drops filter URL
        if context['is_drop']:
            # Link to clear drops filter
            drop_params = {}
            if context['selected_category']:
                drop_params['category'] = context['selected_category']
            if context['search_query']:
                drop_params['search'] = context['search_query']
            if context['current_ordering'] != '-created_at':
                drop_params['ordering'] = context['current_ordering']
            context['drops_url'] = base_url + ('?' + urlencode(drop_params) if drop_params else '')
        else:
            # Link to enable drops filter
            drop_params = {'is_drop': 'true'}
            if context['selected_category']:
                drop_params['category'] = context['selected_category']
            if context['search_query']:
                drop_params['search'] = context['search_query']
            if context['current_ordering'] != '-created_at':
                drop_params['ordering'] = context['current_ordering']
            context['drops_url'] = base_url + '?' + urlencode(drop_params)
        
        # Build pagination base URL
        pagination_params = {}
        if context['selected_category']:
            pagination_params['category'] = context['selected_category']
        if context['search_query']:
            pagination_params['search'] = context['search_query']
        if context['is_drop']:
            pagination_params['is_drop'] = 'true'
        if context['current_ordering'] != '-created_at':
            pagination_params['ordering'] = context['current_ordering']
        context['pagination_query'] = urlencode(pagination_params) if pagination_params else ''
        
        return context


class ProductDetailView(DetailView):
    """View for displaying product details."""
    
    model = Product
    template_name = 'products/detail.html'
    context_object_name = 'product'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'
    
    @classmethod
    def as_view(cls, **initkwargs):
        """Apply rate limiting to the view."""
        view = super().as_view(**initkwargs)
        return rate_limit_by_ip(
            requests=getattr(settings, 'RATELIMIT_PUBLIC_PAGES', 100),
            period=getattr(settings, 'RATELIMIT_PUBLIC_PAGES_PERIOD', 60),
            block=True
        )(view)
    
    def get_queryset(self):
        """Only show active products."""
        return Product.objects.filter(is_active=True).select_related('category')
    
    def get_context_data(self, **kwargs):
        """Add additional context data."""
        context = super().get_context_data(**kwargs)
        product = self.get_object()
        
        # Get related products (same category)
        context['related_products'] = Product.objects.filter(
            category=product.category,
            is_active=True
        ).exclude(id=product.id)[:4]
        
        # Check if user is on waitlist
        if self.request.user.is_authenticated:
            context['on_waitlist'] = Waitlist.objects.filter(
                product=product,
                email=self.request.user.email,
                notified=False
            ).exists()
        else:
            context['on_waitlist'] = False
        
        # Available sizes (with stock > 0)
        context['available_sizes'] = [
            size for size, stock in product.sizes.items()
            if isinstance(stock, (int, float)) and stock > 0
        ]
        
        # All sizes (from size_guide if available, otherwise from sizes)
        # This ensures we can show size selection even if stock is 0
        if product.size_guide:
            context['all_sizes'] = list(product.size_guide.keys())
        elif product.sizes:
            context['all_sizes'] = list(product.sizes.keys())
        else:
            context['all_sizes'] = []
        
        # Create a list of size info dicts for easier template access
        # This includes size, stock, and whether it's available
        context['size_info_list'] = []
        for size in context['all_sizes']:
            stock = 0
            if product.sizes and size in product.sizes:
                stock_value = product.sizes[size]
                if isinstance(stock_value, (int, float)):
                    stock = int(stock_value)
            context['size_info_list'].append({
                'size': size,
                'stock': stock,
                'available': stock > 0
            })
        
        return context


def search_products(request):
    """AJAX endpoint for product search."""
    if request.method == 'GET':
        query = request.GET.get('q', '')
        if len(query) < 2:
            return JsonResponse({'products': []})
        
        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query),
            is_active=True
        )[:10]
        
        results = [
            {
                'id': p.id,
                'name': p.name,
                'slug': p.slug,
                'price': str(p.price),
                'image': p.images[0] if p.images else '',
            }
            for p in products
        ]
        
        return JsonResponse({'products': results})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


def join_waitlist(request, product_id):
    """Add user to product waitlist."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    product = get_object_or_404(Product, id=product_id, is_active=True)
    email = request.POST.get('email', '').strip().lower()
    size = request.POST.get('size', '').strip()
    
    if not email:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Email is required'}, status=400)
        messages.error(request, 'Email is required.')
        return redirect('products:detail', slug=product.slug)
    
    # Use authenticated user's email if available
    if request.user.is_authenticated:
        email = request.user.email
    
    # Create or get waitlist entry
    waitlist, created = Waitlist.objects.get_or_create(
        product=product,
        email=email,
        size=size,
        defaults={'user': request.user if request.user.is_authenticated else None}
    )
    
    if created:
        message = f'You have been added to the waitlist for {product.name}!'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'message': message})
        messages.success(request, message)
    else:
        message = f'You are already on the waitlist for {product.name}.'
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': message})
        messages.info(request, message)
    
    return redirect('products:detail', slug=product.slug)

