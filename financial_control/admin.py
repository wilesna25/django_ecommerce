"""
Django Admin Configuration for Financial Control & Investment Tracking
Comprehensive admin interface with advanced features.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from django.db.models import Sum, Q, Count
from django.db import transaction
from django.contrib import messages
from django.http import HttpResponseRedirect
from decimal import Decimal
import logging

from .models import (
    Currency, CostCategory, Expenditure, CapitalInvestment, DepreciationSchedule
)

logger = logging.getLogger(__name__)


# ============================================================================
# CURRENCY ADMIN
# ============================================================================

@admin.register(Currency)
class CurrencyAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'symbol', 'exchange_rate', 'is_base', 'is_active', 'updated_at']
    list_filter = ['is_base', 'is_active']
    search_fields = ['code', 'name']
    list_editable = ['exchange_rate', 'is_active']
    ordering = ['code']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'name', 'symbol')
        }),
        ('Exchange Rate', {
            'fields': ('exchange_rate', 'is_base')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
    )


# ============================================================================
# COST CATEGORY ADMIN
# ============================================================================

@admin.register(CostCategory)
class CostCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'full_path_display', 'department', 'budget_limit', 'expenditure_count', 'is_active']
    list_filter = ['is_active', 'department', ('parent', admin.RelatedOnlyFieldListFilter)]
    search_fields = ['name', 'code', 'description', 'department']
    list_editable = ['is_active']
    raw_id_fields = ['parent']
    ordering = ['name']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'code', 'description', 'parent')
        }),
        ('Budget & Organization', {
            'fields': ('budget_limit', 'department')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
    )
    
    def full_path_display(self, obj):
        """Display the full category path."""
        return obj.full_path
    full_path_display.short_description = 'Full Path'
    
    def expenditure_count(self, obj):
        """Count of expenditures in this category."""
        count = obj.expenditures.count()
        if count > 0:
            url = reverse('admin:financial_control_expenditure_changelist')
            return format_html(
                '<a href="{}?category__id__exact={}">{}</a>',
                url, obj.id, count
            )
        return count
    expenditure_count.short_description = 'Expenditures'


# ============================================================================
# EXPENDITURE ADMIN - WITH ADVANCED FEATURES
# ============================================================================

class DateRangeFilter(admin.SimpleListFilter):
    """Custom filter for date ranges."""
    title = 'Expense Date'
    parameter_name = 'expense_date_range'
    
    def lookups(self, request, model_admin):
        return (
            ('today', 'Today'),
            ('this_week', 'This Week'),
            ('this_month', 'This Month'),
            ('this_quarter', 'This Quarter'),
            ('this_year', 'This Year'),
            ('last_month', 'Last Month'),
            ('last_quarter', 'Last Quarter'),
            ('last_year', 'Last Year'),
        )
    
    def queryset(self, request, queryset):
        today = timezone.now().date()
        
        if self.value() == 'today':
            return queryset.filter(expense_date=today)
        elif self.value() == 'this_week':
            week_start = today - timezone.timedelta(days=today.weekday())
            return queryset.filter(expense_date__gte=week_start)
        elif self.value() == 'this_month':
            return queryset.filter(expense_date__year=today.year, expense_date__month=today.month)
        elif self.value() == 'this_quarter':
            quarter = ((today.month - 1) // 3) + 1
            return queryset.filter(
                expense_date__year=today.year,
                expense_date__month__gte=(quarter - 1) * 3 + 1,
                expense_date__month__lte=quarter * 3
            )
        elif self.value() == 'this_year':
            return queryset.filter(expense_date__year=today.year)
        elif self.value() == 'last_month':
            last_month = today - timezone.timedelta(days=32)
            return queryset.filter(expense_date__year=last_month.year, expense_date__month=last_month.month)
        elif self.value() == 'last_quarter':
            quarter = ((today.month - 1) // 3) + 1
            if quarter == 1:
                return queryset.filter(expense_date__year=today.year - 1, expense_date__month__gte=10)
            else:
                quarter_start_month = (quarter - 2) * 3 + 1
                return queryset.filter(
                    expense_date__year=today.year,
                    expense_date__month__gte=quarter_start_month,
                    expense_date__month__lte=(quarter - 1) * 3
                )
        elif self.value() == 'last_year':
            return queryset.filter(expense_date__year=today.year - 1)


class DepartmentFilter(admin.SimpleListFilter):
    """Filter by department."""
    title = 'Department'
    parameter_name = 'department'
    
    def lookups(self, request, model_admin):
        departments = Expenditure.objects.exclude(department='').values_list('department', flat=True).distinct()
        return [(dept, dept) for dept in sorted(departments) if dept]
    
    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(department=self.value())


@admin.register(Expenditure)
class ExpenditureAdmin(admin.ModelAdmin):
    # List Display
    list_display = [
        'reference_number',
        'description_short',
        'category',
        'total_with_tax',
        'currency',
        'expense_date',
        'status',
        'department',
        'created_by',
        'days_overdue_display',
        'financial_period'
    ]
    
    # List Filters
    list_filter = [
        'status',
        'currency',
        DateRangeFilter,
        DepartmentFilter,
        ('category', admin.RelatedOnlyFieldListFilter),
        ('created_by', admin.RelatedOnlyFieldListFilter),
        'payment_method',
        'is_closed',
        'financial_period',
    ]
    
    # Quick Edits
    list_editable = ['status']
    
    # Search
    search_fields = [
        'reference_number',
        'description',
        'vendor',
        'invoice_number',
        'receipt_number',
        'department'
    ]
    
    # Performance Optimization
    raw_id_fields = ['category', 'created_by', 'approved_by']
    
    # Date Hierarchy
    date_hierarchy = 'expense_date'
    
    # Pagination
    list_per_page = 50
    
    # Fieldsets for Add/Edit Form
    fieldsets = (
        ('Basic Information', {
            'fields': ('reference_number', 'description', 'category', 'department')
        }),
        ('Financial Details', {
            'fields': (
                'amount',
                'currency',
                'tax_rate',
                'tax_amount',
                'total_amount',
            )
        }),
        ('Dates', {
            'fields': ('expense_date', 'payment_date', 'due_date')
        }),
        ('Status & Payment', {
            'fields': ('status', 'payment_method', 'invoice_number', 'receipt_number')
        }),
        ('Vendor & Accountability', {
            'fields': ('vendor', 'created_by', 'approved_by', 'approved_at')
        }),
        ('Additional Information', {
            'fields': ('notes', 'attachments', 'financial_period', 'is_closed'),
            'classes': ('collapse',)
        }),
    )
    
    # Readonly fields (will be overridden based on is_closed)
    readonly_fields = ['reference_number', 'tax_amount', 'total_amount', 'financial_period']
    
    # Actions
    actions = ['approve_expenditures', 'mark_as_paid', 'export_to_csv']
    
    def get_readonly_fields(self, request, obj=None):
        """Make fields readonly if period is closed."""
        readonly = list(self.readonly_fields)
        
        if obj and obj.is_closed:
            # If period is closed, make most fields readonly
            readonly.extend([
                'description', 'category', 'amount', 'currency', 'tax_rate',
                'expense_date', 'status', 'payment_method', 'vendor',
                'department', 'notes'
            ])
        
        return readonly
    
    def save_model(self, request, obj, form, change):
        """Override save to trigger budget alerts via Celery."""
        # Set created_by if new object
        if not change:
            obj.created_by = request.user
        
        # Handle approval
        if 'status' in form.changed_data and obj.status == 'approved' and not obj.approved_by:
            obj.approved_by = request.user
            obj.approved_at = timezone.now()
        
        # Save the object
        super().save_model(request, obj, form, change)
        
        # Trigger Celery task for budget alerts (if Celery is configured)
        if obj.status in ['approved', 'paid']:
            try:
                from financial_control.tasks import check_budget_threshold
                # Trigger async task
                check_budget_threshold.delay(obj.id)
                logger.info(f"Budget check task triggered for expenditure {obj.id}")
            except ImportError:
                # Celery not configured, check synchronously
                logger.warning("Celery not available, checking budget synchronously")
                self._check_budget_threshold(obj)
            except Exception as e:
                logger.error(f"Error triggering budget check: {e}")
    
    def _check_budget_threshold(self, obj):
        """Synchronous budget check (fallback if Celery not available)."""
        if obj.category and obj.category.budget_limit:
            # Get total expenditures for this category in the same period
            period_total = Expenditure.objects.filter(
                category=obj.category,
                financial_period=obj.financial_period,
                status__in=['approved', 'paid']
            ).aggregate(total=Sum('total_in_base_currency'))['total'] or Decimal('0.00')
            
            # Convert to base currency if needed
            if not obj.currency.is_base:
                period_total += obj.total_in_base_currency
            else:
                period_total += obj.total_amount
            
            # Check if threshold exceeded (80% of budget)
            threshold = obj.category.budget_limit * Decimal('0.80')
            if period_total >= threshold:
                logger.warning(
                    f"Budget threshold warning: Category {obj.category.name} "
                    f"has reached {period_total} of {obj.category.budget_limit}"
                )
    
    # Calculated Fields for List Display
    def total_with_tax(self, obj):
        """Display total amount including tax with currency symbol."""
        return format_html(
            '<strong>{}{:,.2f}</strong>',
            obj.currency.symbol,
            obj.total_amount
        )
    total_with_tax.short_description = 'Total (with Tax)'
    total_with_tax.admin_order_field = 'total_amount'
    
    def description_short(self, obj):
        """Truncated description for list view."""
        return obj.description[:60] + '...' if len(obj.description) > 60 else obj.description
    description_short.short_description = 'Description'
    
    def days_overdue_display(self, obj):
        """Display days overdue with color coding."""
        days = obj.days_overdue
        if days > 0:
            color = 'red' if days > 30 else 'orange'
            return format_html(
                '<span style="color: {}; font-weight: bold;">{} days</span>',
                color, days
            )
        return '-'
    days_overdue_display.short_description = 'Overdue'
    days_overdue_display.admin_order_field = 'due_date'
    
    # Admin Actions
    def approve_expenditures(self, request, queryset):
        """Bulk approve expenditures."""
        updated = queryset.filter(status='pending').update(
            status='approved',
            approved_by=request.user,
            approved_at=timezone.now()
        )
        self.message_user(
            request,
            f'{updated} expenditure(s) approved successfully.',
            messages.SUCCESS
        )
    approve_expenditures.short_description = 'Approve selected expenditures'
    
    def mark_as_paid(self, request, queryset):
        """Mark expenditures as paid."""
        updated = queryset.filter(status='approved').update(
            status='paid',
            payment_date=timezone.now().date()
        )
        self.message_user(
            request,
            f'{updated} expenditure(s) marked as paid.',
            messages.SUCCESS
        )
    mark_as_paid.short_description = 'Mark selected as paid'
    
    def export_to_csv(self, request, queryset):
        """Export selected expenditures to CSV."""
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="expenditures.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Reference', 'Description', 'Category', 'Amount', 'Tax', 'Total',
            'Currency', 'Date', 'Status', 'Vendor', 'Department'
        ])
        
        for obj in queryset:
            writer.writerow([
                obj.reference_number,
                obj.description,
                obj.category.name,
                obj.amount,
                obj.tax_amount,
                obj.total_amount,
                obj.currency.code,
                obj.expense_date,
                obj.status,
                obj.vendor,
                obj.department
            ])
        
        return response
    export_to_csv.short_description = 'Export selected to CSV'
    
    # Custom Change List Template with Summary
    def changelist_view(self, request, extra_context=None):
        """Add summary statistics to the changelist view."""
        response = super().changelist_view(request, extra_context)
        
        try:
            qs = response.context_data['cl'].queryset
        except (AttributeError, KeyError):
            return response
        
        # Calculate summary statistics
        summary = qs.aggregate(
            total_count=Count('id'),
            total_amount=Sum('total_amount'),
            approved_count=Count('id', filter=Q(status='approved')),
            paid_count=Count('id', filter=Q(status='paid')),
        )
        
        # Add to context
        if extra_context is None:
            extra_context = {}
        extra_context['summary'] = summary
        
        response.context_data.update(extra_context)
        return response


# ============================================================================
# CAPITAL INVESTMENT ADMIN - WITH PERMISSION-BASED ACCESS
# ============================================================================

@admin.register(CapitalInvestment)
class CapitalInvestmentAdmin(admin.ModelAdmin):
    list_display = [
        'reference_number',
        'name',
        'category',
        'total_cost_display',
        'currency',
        'investment_date',
        'status',
        'book_value_display',
        'department',
        'created_by'
    ]
    
    list_filter = [
        'status',
        'currency',
        ('category', admin.RelatedOnlyFieldListFilter),
        ('created_by', admin.RelatedOnlyFieldListFilter),
        'depreciation_method',
        'is_closed',
        'financial_period',
        DepartmentFilter,
    ]
    
    list_editable = ['status']
    
    search_fields = [
        'reference_number',
        'name',
        'description',
        'vendor',
        'department'
    ]
    
    raw_id_fields = ['category', 'created_by', 'approved_by']
    
    date_hierarchy = 'investment_date'
    list_per_page = 50
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('reference_number', 'name', 'description', 'category', 'department')
        }),
        ('Financial Details', {
            'fields': (
                'initial_cost',
                'currency',
                'tax_rate',
                'tax_amount',
                'total_cost',
            )
        }),
        ('Depreciation', {
            'fields': (
                'depreciation_method',
                'useful_life_years',
                'residual_value',
                'depreciation_start_date',
                'annual_depreciation',
            )
        }),
        ('Dates', {
            'fields': ('investment_date', 'completion_date')
        }),
        ('Status', {
            'fields': ('status',)
        }),
        ('Accountability', {
            'fields': ('created_by', 'approved_by', 'approved_at')
        }),
        ('Additional Information', {
            'fields': ('vendor', 'notes', 'attachments', 'financial_period', 'is_closed'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = [
        'reference_number',
        'tax_amount',
        'total_cost',
        'annual_depreciation',
        'financial_period'
    ]
    
    actions = ['approve_investments', 'mark_as_completed']
    
    def get_readonly_fields(self, request, obj=None):
        """Make fields readonly if period is closed."""
        readonly = list(self.readonly_fields)
        
        if obj and obj.is_closed:
            readonly.extend([
                'name', 'description', 'category', 'initial_cost', 'currency',
                'tax_rate', 'investment_date', 'status', 'department', 'notes'
            ])
        
        return readonly
    
    def has_module_permission(self, request):
        """Only show to admin group."""
        return request.user.is_superuser or request.user.groups.filter(name='admin').exists()
    
    def has_view_permission(self, request, obj=None):
        """Check view permission."""
        return self.has_module_permission(request)
    
    def has_add_permission(self, request):
        """Check add permission."""
        return self.has_module_permission(request)
    
    def has_change_permission(self, request, obj=None):
        """Check change permission."""
        return self.has_module_permission(request)
    
    def has_delete_permission(self, request, obj=None):
        """Check delete permission."""
        return self.has_module_permission(request)
    
    def save_model(self, request, obj, form, change):
        """Override save to trigger budget alerts."""
        if not change:
            obj.created_by = request.user
        
        if 'status' in form.changed_data and obj.status == 'approved' and not obj.approved_by:
            obj.approved_by = request.user
            obj.approved_at = timezone.now()
        
        super().save_model(request, obj, form, change)
        
        # Trigger budget check
        if obj.status in ['approved', 'completed']:
            try:
                from financial_control.tasks import check_budget_threshold
                check_budget_threshold.delay(obj.id, 'investment')
            except (ImportError, Exception) as e:
                logger.warning(f"Could not trigger budget check: {e}")
    
    def total_cost_display(self, obj):
        """Display total cost with currency."""
        return format_html(
            '<strong>{}{:,.2f}</strong>',
            obj.currency.symbol,
            obj.total_cost
        )
    total_cost_display.short_description = 'Total Cost'
    total_cost_display.admin_order_field = 'total_cost'
    
    def book_value_display(self, obj):
        """Display current book value."""
        return format_html(
            '<strong>{}{:,.2f}</strong>',
            obj.currency.symbol,
            obj.book_value
        )
    book_value_display.short_description = 'Book Value'
    
    def approve_investments(self, request, queryset):
        """Bulk approve investments."""
        updated = queryset.filter(status='planned').update(
            status='approved',
            approved_by=request.user,
            approved_at=timezone.now()
        )
        self.message_user(request, f'{updated} investment(s) approved.', messages.SUCCESS)
    approve_investments.short_description = 'Approve selected investments'
    
    def mark_as_completed(self, request, queryset):
        """Mark investments as completed."""
        updated = queryset.filter(status='in_progress').update(
            status='completed',
            completion_date=timezone.now().date()
        )
        self.message_user(request, f'{updated} investment(s) marked as completed.', messages.SUCCESS)
    mark_as_completed.short_description = 'Mark selected as completed'
    
    def changelist_view(self, request, extra_context=None):
        """Add summary to changelist."""
        response = super().changelist_view(request, extra_context)
        
        try:
            qs = response.context_data['cl'].queryset
        except (AttributeError, KeyError):
            return response
        
        summary = qs.aggregate(
            total_count=Count('id'),
            total_investment=Sum('total_cost'),
            approved_count=Count('id', filter=Q(status='approved')),
            completed_count=Count('id', filter=Q(status='completed')),
        )
        
        if extra_context is None:
            extra_context = {}
        extra_context['summary'] = summary
        
        response.context_data.update(extra_context)
        return response


# ============================================================================
# DEPRECIATION SCHEDULE ADMIN
# ============================================================================

@admin.register(DepreciationSchedule)
class DepreciationScheduleAdmin(admin.ModelAdmin):
    list_display = [
        'investment',
        'period_start',
        'period_end',
        'depreciation_amount',
        'accumulated_depreciation',
        'book_value',
        'is_posted'
    ]
    
    list_filter = ['is_posted', 'period_start', ('investment', admin.RelatedOnlyFieldListFilter)]
    search_fields = ['investment__reference_number', 'investment__name']
    raw_id_fields = ['investment', 'posted_by']
    date_hierarchy = 'period_start'
    readonly_fields = ['investment', 'period_start', 'period_end', 'depreciation_amount',
                      'accumulated_depreciation', 'book_value', 'posted_at', 'posted_by']
    
    def has_add_permission(self, request):
        """Depreciation schedules are auto-generated."""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of posted schedules."""
        if obj and obj.is_posted:
            return False
        return super().has_delete_permission(request, obj)


# ============================================================================
# ADMIN SITE CUSTOMIZATION
# ============================================================================

# Customize admin site header
admin.site.site_header = "Financial Control & Investment Administration"
admin.site.site_title = "Financial Control Admin"
admin.site.index_title = "Financial Control & Investment Management"

