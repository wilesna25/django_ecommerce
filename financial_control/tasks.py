"""
Celery tasks for Financial Control module.
Background tasks for budget alerts and notifications.
"""

from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Sum, Q
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def check_budget_threshold(self, expenditure_id, model_type='expenditure'):
    """
    Check if expenditure/investment exceeds budget threshold and send alerts.
    
    Args:
        expenditure_id: ID of the expenditure or investment
        model_type: 'expenditure' or 'investment'
    """
    try:
        if model_type == 'expenditure':
            from .models import Expenditure
            obj = Expenditure.objects.select_related('category', 'currency').get(id=expenditure_id)
        else:
            from .models import CapitalInvestment
            obj = CapitalInvestment.objects.select_related('category', 'currency').get(id=expenditure_id)
        
        if not obj.category or not obj.category.budget_limit:
            logger.info(f"No budget limit set for {obj.category}")
            return
        
        # Get total for this category in the same financial period
        if model_type == 'expenditure':
            queryset = Expenditure.objects.filter(
                category=obj.category,
                financial_period=obj.financial_period,
                status__in=['approved', 'paid']
            )
        else:
            queryset = CapitalInvestment.objects.filter(
                category=obj.category,
                financial_period=obj.financial_period,
                status__in=['approved', 'completed']
            )
        
        # Calculate total in base currency
        total = Decimal('0.00')
        for item in queryset:
            if item.currency.is_base:
                if model_type == 'expenditure':
                    total += item.total_amount
                else:
                    total += item.total_cost
            else:
                if model_type == 'expenditure':
                    total += item.total_in_base_currency
                else:
                    total += item.total_in_base_currency
        
        # Check thresholds
        budget_limit = obj.category.budget_limit
        percentage_used = (total / budget_limit * 100) if budget_limit > 0 else 0
        
        # Alert thresholds
        warning_threshold = budget_limit * Decimal('0.80')  # 80%
        critical_threshold = budget_limit * Decimal('0.95')  # 95%
        
        if total >= critical_threshold:
            # Critical alert - over 95%
            send_budget_alert.delay(
                obj.category.id,
                total,
                budget_limit,
                percentage_used,
                'critical'
            )
            logger.warning(
                f"CRITICAL: Budget exceeded for {obj.category.name}: "
                f"{total} of {budget_limit} ({percentage_used:.2f}%)"
            )
        elif total >= warning_threshold:
            # Warning alert - over 80%
            send_budget_alert.delay(
                obj.category.id,
                total,
                budget_limit,
                percentage_used,
                'warning'
            )
            logger.warning(
                f"WARNING: Budget threshold reached for {obj.category.name}: "
                f"{total} of {budget_limit} ({percentage_used:.2f}%)"
            )
        
    except Exception as exc:
        logger.error(f"Error checking budget threshold: {exc}")
        # Retry the task
        raise self.retry(exc=exc, countdown=60)


@shared_task
def send_budget_alert(category_id, current_total, budget_limit, percentage, severity):
    """
    Send email alert when budget threshold is reached.
    
    Args:
        category_id: ID of the cost category
        current_total: Current total spent
        budget_limit: Budget limit
        percentage: Percentage of budget used
        severity: 'warning' or 'critical'
    """
    try:
        from .models import CostCategory
        
        category = CostCategory.objects.get(id=category_id)
        
        # Get admin users
        from django.contrib.auth.models import User
        admin_users = User.objects.filter(
            Q(is_superuser=True) | Q(groups__name='admin')
        ).distinct()
        
        admin_emails = [user.email for user in admin_users if user.email]
        
        if not admin_emails:
            logger.warning("No admin emails found for budget alert")
            return
        
        subject = f"[{severity.upper()}] Budget Alert: {category.name}"
        
        message = f"""
Budget Alert Notification

Category: {category.name}
Current Total: {current_total:,.2f}
Budget Limit: {budget_limit:,.2f}
Percentage Used: {percentage:.2f}%

Status: {'CRITICAL - Budget nearly exhausted!' if severity == 'critical' else 'WARNING - Approaching budget limit'}

Please review and take appropriate action.

This is an automated message from the Financial Control System.
        """
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=admin_emails,
            fail_silently=False,
        )
        
        logger.info(f"Budget alert sent to {len(admin_emails)} admin(s)")
        
    except Exception as e:
        logger.error(f"Error sending budget alert: {e}")


@shared_task
def generate_depreciation_schedules(investment_id):
    """
    Generate depreciation schedule entries for an investment.
    
    Args:
        investment_id: ID of the capital investment
    """
    try:
        from .models import CapitalInvestment, DepreciationSchedule
        from datetime import datetime, timedelta
        try:
            from dateutil.relativedelta import relativedelta
        except ImportError:
            # Fallback if dateutil not installed
            from calendar import monthrange
            def relativedelta(**kwargs):
                """Simple relativedelta replacement."""
                class Delta:
                    def __init__(self, **kwargs):
                        self.years = kwargs.get('years', 0)
                        self.months = kwargs.get('months', 0)
                return Delta(**kwargs)
        
        investment = CapitalInvestment.objects.get(id=investment_id)
        
        if not investment.depreciation_start_date or not investment.annual_depreciation:
            logger.warning(f"Cannot generate schedule for investment {investment_id}: missing depreciation data")
            return
        
        # Clear existing unposted schedules
        DepreciationSchedule.objects.filter(
            investment=investment,
            is_posted=False
        ).delete()
        
        # Generate monthly schedules
        start_date = investment.depreciation_start_date
        end_date = start_date + relativedelta(years=investment.useful_life_years)
        
        current_date = start_date
        accumulated = Decimal('0.00')
        monthly_depreciation = investment.annual_depreciation / Decimal('12')
        
        while current_date < end_date:
            period_end = min(
                current_date + relativedelta(months=1) - timedelta(days=1),
                end_date - timedelta(days=1)
            )
            
            accumulated += monthly_depreciation
            book_value = investment.total_cost - accumulated
            
            DepreciationSchedule.objects.create(
                investment=investment,
                period_start=current_date,
                period_end=period_end,
                depreciation_amount=monthly_depreciation,
                accumulated_depreciation=accumulated,
                book_value=book_value
            )
            
            current_date = period_end + timedelta(days=1)
        
        logger.info(f"Generated depreciation schedule for investment {investment_id}")
        
    except Exception as e:
        logger.error(f"Error generating depreciation schedules: {e}")

