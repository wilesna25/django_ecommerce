"""
Financial Control & Investment Tracking Models
Comprehensive data models for managing expenditures and capital investments.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.conf import settings
from decimal import Decimal
from core.models import TimeStampedModel


class Currency(models.Model):
    """Currency model for multi-currency support."""
    
    code = models.CharField(max_length=3, unique=True, db_index=True, help_text="ISO 4217 currency code (e.g., USD, EUR)")
    name = models.CharField(max_length=100, help_text="Full currency name")
    symbol = models.CharField(max_length=10, help_text="Currency symbol (e.g., $, €)")
    exchange_rate = models.DecimalField(
        max_digits=12,
        decimal_places=6,
        default=Decimal('1.000000'),
        validators=[MinValueValidator(Decimal('0.000001'))],
        help_text="Exchange rate to base currency"
    )
    is_base = models.BooleanField(default=False, help_text="Is this the base currency?")
    is_active = models.BooleanField(default=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'currencies'
        verbose_name = 'Currency'
        verbose_name_plural = 'Currencies'
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} ({self.symbol})"
    
    def save(self, *args, **kwargs):
        # Ensure only one base currency exists
        if self.is_base:
            Currency.objects.filter(is_base=True).exclude(pk=self.pk).update(is_base=False)
        super().save(*args, **kwargs)


class CostCategory(TimeStampedModel):
    """Categories for organizing expenditures."""
    
    name = models.CharField(max_length=200, unique=True, db_index=True)
    code = models.CharField(max_length=50, unique=True, db_index=True, help_text="Category code for reporting")
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subcategories',
        help_text="Parent category for hierarchical organization"
    )
    budget_limit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0'))],
        help_text="Budget limit for this category (in base currency)"
    )
    department = models.CharField(max_length=100, blank=True, db_index=True, help_text="Department or cost center")
    is_active = models.BooleanField(default=True, db_index=True)
    
    class Meta:
        db_table = 'cost_categories'
        verbose_name = 'Cost Category'
        verbose_name_plural = 'Cost Categories'
        ordering = ['name']
        indexes = [
            models.Index(fields=['department', 'is_active']),
            models.Index(fields=['parent', 'is_active']),
        ]
    
    def __str__(self):
        return self.name
    
    @property
    def full_path(self):
        """Return the full category path (e.g., 'Parent > Child > Subchild')."""
        path = [self.name]
        parent = self.parent
        while parent:
            path.insert(0, parent.name)
            parent = parent.parent
        return ' > '.join(path)


class Expenditure(TimeStampedModel):
    """Model for tracking company expenditures (costs)."""
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bank_transfer', 'Bank Transfer'),
        ('check', 'Check'),
        ('credit_card', 'Credit Card'),
        ('debit_card', 'Debit Card'),
        ('other', 'Other'),
    ]
    
    # Basic Information
    reference_number = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text="Unique reference number (e.g., EXP-2024-001)"
    )
    description = models.TextField()
    category = models.ForeignKey(
        CostCategory,
        on_delete=models.PROTECT,
        related_name='expenditures',
        db_index=True
    )
    
    # Financial Details
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Amount before tax"
    )
    currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        related_name='expenditures',
        null=True,  # Will be set in save() if not provided
        blank=True
    )
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0')), MaxValueValidator(Decimal('100'))],
        help_text="Tax/VAT rate as percentage (e.g., 21.00 for 21%)"
    )
    tax_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0'))],
        help_text="Calculated tax amount"
    )
    total_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Total amount including tax"
    )
    
    # Dates
    expense_date = models.DateField(db_index=True, help_text="Date when expense was incurred")
    payment_date = models.DateField(null=True, blank=True, db_index=True, help_text="Date when payment was made")
    due_date = models.DateField(null=True, blank=True, help_text="Due date for payment")
    
    # Status and Payment
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', db_index=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, blank=True)
    invoice_number = models.CharField(max_length=100, blank=True, db_index=True)
    receipt_number = models.CharField(max_length=100, blank=True, db_index=True)
    
    # Accountability
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='expenditures_created',
        help_text="User who created this expenditure"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expenditures_approved',
        help_text="User who approved this expenditure"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Additional Information
    vendor = models.CharField(max_length=200, blank=True, db_index=True, help_text="Vendor or supplier name")
    department = models.CharField(max_length=100, blank=True, db_index=True, help_text="Department or cost center")
    notes = models.TextField(blank=True)
    attachments = models.JSONField(
        default=list,
        blank=True,
        help_text="List of attachment file paths or URLs"
    )
    
    # Financial Period
    financial_period = models.CharField(
        max_length=20,
        blank=True,
        db_index=True,
        help_text="Financial period (e.g., '2024-Q1', '2024-12')"
    )
    is_closed = models.BooleanField(default=False, db_index=True, help_text="Is this period closed?")
    
    class Meta:
        db_table = 'expenditures'
        verbose_name = 'Expenditure'
        verbose_name_plural = 'Expenditures'
        ordering = ['-expense_date', '-created_at']
        indexes = [
            models.Index(fields=['status', 'expense_date']),
            models.Index(fields=['category', 'expense_date']),
            models.Index(fields=['department', 'expense_date']),
            models.Index(fields=['financial_period', 'is_closed']),
            models.Index(fields=['created_by', 'expense_date']),
        ]
        permissions = [
            ('approve_expenditure', 'Can approve expenditures'),
            ('view_financial_reports', 'Can view financial reports'),
        ]
    
    def __str__(self):
        return f"{self.reference_number} - {self.description[:50]}"
    
    def save(self, *args, **kwargs):
        # Set default currency to base currency if not provided
        if not self.currency_id:
            base_currency = Currency.objects.filter(is_base=True).first()
            if base_currency:
                self.currency = base_currency
        
        # Calculate tax amount
        if self.tax_rate and self.amount:
            self.tax_amount = (self.amount * self.tax_rate) / Decimal('100')
        else:
            self.tax_amount = Decimal('0.00')
        
        # Calculate total amount
        self.total_amount = self.amount + self.tax_amount
        
        # Auto-generate reference number if not provided
        if not self.reference_number:
            year = timezone.now().year
            last_exp = Expenditure.objects.filter(
                reference_number__startswith=f'EXP-{year}-'
            ).order_by('-reference_number').first()
            
            if last_exp:
                try:
                    last_num = int(last_exp.reference_number.split('-')[-1])
                    new_num = last_num + 1
                except (ValueError, IndexError):
                    new_num = 1
            else:
                new_num = 1
            
            self.reference_number = f'EXP-{year}-{new_num:04d}'
        
        # Set financial period if not provided
        if not self.financial_period and self.expense_date:
            year = self.expense_date.year
            month = self.expense_date.month
            quarter = ((month - 1) // 3) + 1
            self.financial_period = f'{year}-Q{quarter}'
        
        super().save(*args, **kwargs)
    
    @property
    def total_in_base_currency(self):
        """Convert total amount to base currency."""
        if self.currency.is_base:
            return self.total_amount
        return self.total_amount * self.currency.exchange_rate
    
    @property
    def days_overdue(self):
        """Calculate days overdue if payment is past due."""
        if self.due_date and self.status != 'paid':
            today = timezone.now().date()
            if self.due_date < today:
                return (today - self.due_date).days
        return 0


class CapitalInvestment(TimeStampedModel):
    """Model for tracking capital investments (inversiones)."""
    
    STATUS_CHOICES = [
        ('planned', 'Planned'),
        ('approved', 'Approved'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    DEPRECIATION_METHOD_CHOICES = [
        ('straight_line', 'Straight Line'),
        ('declining_balance', 'Declining Balance'),
        ('units_of_production', 'Units of Production'),
        ('sum_of_years', 'Sum of Years Digits'),
    ]
    
    # Basic Information
    reference_number = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text="Unique reference number (e.g., INV-2024-001)"
    )
    name = models.CharField(max_length=200, db_index=True)
    description = models.TextField()
    category = models.ForeignKey(
        CostCategory,
        on_delete=models.PROTECT,
        related_name='investments',
        db_index=True,
        help_text="Investment category"
    )
    
    # Financial Details
    initial_cost = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Initial investment cost"
    )
    currency = models.ForeignKey(
        Currency,
        on_delete=models.PROTECT,
        related_name='investments',
        null=True,  # Will be set in save() if not provided
        blank=True
    )
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0')), MaxValueValidator(Decimal('100'))]
    )
    tax_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0'))]
    )
    total_cost = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Total cost including tax"
    )
    
    # Depreciation
    depreciation_method = models.CharField(
        max_length=30,
        choices=DEPRECIATION_METHOD_CHOICES,
        default='straight_line',
        help_text="Depreciation calculation method"
    )
    useful_life_years = models.PositiveIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text="Expected useful life in years"
    )
    residual_value = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0'))],
        help_text="Expected residual value at end of useful life"
    )
    depreciation_start_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date when depreciation begins"
    )
    annual_depreciation = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Calculated annual depreciation amount"
    )
    
    # Dates
    investment_date = models.DateField(db_index=True, help_text="Date when investment was made")
    completion_date = models.DateField(null=True, blank=True, help_text="Date when investment was completed")
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned', db_index=True)
    
    # Accountability
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='investments_created',
        help_text="User who created this investment"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='investments_approved',
        help_text="User who approved this investment"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Additional Information
    vendor = models.CharField(max_length=200, blank=True, db_index=True)
    department = models.CharField(max_length=100, blank=True, db_index=True)
    notes = models.TextField(blank=True)
    attachments = models.JSONField(default=list, blank=True)
    
    # Financial Period
    financial_period = models.CharField(max_length=20, blank=True, db_index=True)
    is_closed = models.BooleanField(default=False, db_index=True)
    
    class Meta:
        db_table = 'capital_investments'
        verbose_name = 'Capital Investment'
        verbose_name_plural = 'Capital Investments'
        ordering = ['-investment_date', '-created_at']
        indexes = [
            models.Index(fields=['status', 'investment_date']),
            models.Index(fields=['category', 'investment_date']),
            models.Index(fields=['department', 'investment_date']),
            models.Index(fields=['financial_period', 'is_closed']),
        ]
        permissions = [
            ('approve_investment', 'Can approve capital investments'),
            ('view_investment_reports', 'Can view investment reports'),
        ]
    
    def __str__(self):
        return f"{self.reference_number} - {self.name}"
    
    def save(self, *args, **kwargs):
        # Set default currency to base currency if not provided
        if not self.currency_id:
            base_currency = Currency.objects.filter(is_base=True).first()
            if base_currency:
                self.currency = base_currency
        
        # Calculate tax amount
        if self.tax_rate and self.initial_cost:
            self.tax_amount = (self.initial_cost * self.tax_rate) / Decimal('100')
        else:
            self.tax_amount = Decimal('0.00')
        
        # Calculate total cost
        self.total_cost = self.initial_cost + self.tax_amount
        
        # Calculate annual depreciation (straight line method)
        if self.depreciation_method == 'straight_line' and self.useful_life_years > 0:
            depreciable_amount = self.total_cost - self.residual_value
            self.annual_depreciation = depreciable_amount / Decimal(str(self.useful_life_years))
        else:
            self.annual_depreciation = Decimal('0.00')
        
        # Auto-generate reference number
        if not self.reference_number:
            year = timezone.now().year
            last_inv = CapitalInvestment.objects.filter(
                reference_number__startswith=f'INV-{year}-'
            ).order_by('-reference_number').first()
            
            if last_inv:
                try:
                    last_num = int(last_inv.reference_number.split('-')[-1])
                    new_num = last_num + 1
                except (ValueError, IndexError):
                    new_num = 1
            else:
                new_num = 1
            
            self.reference_number = f'INV-{year}-{new_num:04d}'
        
        # Set financial period
        if not self.financial_period and self.investment_date:
            year = self.investment_date.year
            month = self.investment_date.month
            quarter = ((month - 1) // 3) + 1
            self.financial_period = f'{year}-Q{quarter}'
        
        super().save(*args, **kwargs)
    
    @property
    def total_in_base_currency(self):
        """Convert total cost to base currency."""
        if self.currency.is_base:
            return self.total_cost
        return self.total_cost * self.currency.exchange_rate
    
    @property
    def accumulated_depreciation(self):
        """Calculate accumulated depreciation based on years since start date."""
        if not self.depreciation_start_date or not self.annual_depreciation:
            return Decimal('0.00')
        
        today = timezone.now().date()
        years_elapsed = (today.year - self.depreciation_start_date.year)
        
        if today.month < self.depreciation_start_date.month or (
            today.month == self.depreciation_start_date.month and
            today.day < self.depreciation_start_date.day
        ):
            years_elapsed -= 1
        
        years_elapsed = max(0, min(years_elapsed, self.useful_life_years))
        return self.annual_depreciation * Decimal(str(years_elapsed))
    
    @property
    def book_value(self):
        """Calculate current book value (cost - accumulated depreciation)."""
        return self.total_cost - self.accumulated_depreciation


class DepreciationSchedule(TimeStampedModel):
    """Schedule for tracking depreciation entries over time."""
    
    investment = models.ForeignKey(
        CapitalInvestment,
        on_delete=models.CASCADE,
        related_name='depreciation_schedules',
        db_index=True
    )
    period_start = models.DateField(db_index=True)
    period_end = models.DateField(db_index=True)
    depreciation_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))]
    )
    accumulated_depreciation = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))]
    )
    book_value = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0'))]
    )
    is_posted = models.BooleanField(default=False, db_index=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='depreciation_schedules_posted'
    )
    
    class Meta:
        db_table = 'depreciation_schedules'
        verbose_name = 'Depreciation Schedule'
        verbose_name_plural = 'Depreciation Schedules'
        ordering = ['-period_start']
        unique_together = [['investment', 'period_start', 'period_end']]
        indexes = [
            models.Index(fields=['investment', 'period_start']),
            models.Index(fields=['is_posted', 'period_start']),
        ]
    
    def __str__(self):
        return f"{self.investment.reference_number} - {self.period_start} to {self.period_end}"

