"""
Custom template tags for Financial Control module.
Dashboard widgets and summary displays.
"""

from django import template
from django.db.models import Sum, Count, Q
from django.utils import timezone
from decimal import Decimal

register = template.Library()


@register.inclusion_tag('admin/financial_control/summary_widget.html')
def financial_summary_widget(period=None, department=None):
    """
    Display summary widget with total spend, count, etc.
    
    Usage: {% financial_summary_widget period="2024-Q1" department="IT" %}
    """
    from financial_control.models import Expenditure, CapitalInvestment
    
    # Build filters
    filters = {}
    if period:
        filters['financial_period'] = period
    if department:
        filters['department'] = department
    
    # Expenditure stats
    expenditure_qs = Expenditure.objects.filter(**filters)
    expenditure_stats = {
        'total': expenditure_qs.aggregate(
            total=Sum('total_amount')
        )['total'] or Decimal('0.00'),
        'count': expenditure_qs.count(),
        'approved': expenditure_qs.filter(status__in=['approved', 'paid']).count(),
        'pending': expenditure_qs.filter(status='pending').count(),
    }
    
    # Investment stats
    investment_qs = CapitalInvestment.objects.filter(**filters)
    investment_stats = {
        'total': investment_qs.aggregate(
            total=Sum('total_cost')
        )['total'] or Decimal('0.00'),
        'count': investment_qs.count(),
        'approved': investment_qs.filter(status__in=['approved', 'completed']).count(),
    }
    
    return {
        'expenditure_stats': expenditure_stats,
        'investment_stats': investment_stats,
        'period': period,
        'department': department,
    }


@register.simple_tag
def period_total_spend(period):
    """
    Calculate total spend for a financial period.
    
    Usage: {% period_total_spend "2024-Q1" %}
    """
    from financial_control.models import Expenditure
    
    total = Expenditure.objects.filter(
        financial_period=period,
        status__in=['approved', 'paid']
    ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    
    return f"{total:,.2f}"


@register.simple_tag
def category_budget_usage(category_id):
    """
    Calculate budget usage percentage for a category.
    
    Usage: {% category_budget_usage category.id %}
    """
    from financial_control.models import CostCategory, Expenditure
    
    try:
        category = CostCategory.objects.get(id=category_id)
        if not category.budget_limit:
            return "N/A"
        
        current_period = timezone.now()
        year = current_period.year
        quarter = ((current_period.month - 1) // 3) + 1
        period = f"{year}-Q{quarter}"
        
        total = Expenditure.objects.filter(
            category=category,
            financial_period=period,
            status__in=['approved', 'paid']
        ).aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
        
        percentage = (total / category.budget_limit * 100) if category.budget_limit > 0 else 0
        
        return f"{percentage:.1f}%"
    except CostCategory.DoesNotExist:
        return "N/A"

