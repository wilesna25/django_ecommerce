"""
Forms for inventory management.
"""

from django import forms
from django.core.validators import MinValueValidator
from .models import StockMovement, InventorySettings


class StockAdjustmentForm(forms.ModelForm):
    """Form for manual stock adjustments."""
    
    set_absolute_value = forms.BooleanField(
        required=False,
        initial=False,
        label="Set absolute stock value",
        help_text="If checked, the quantity will set the stock to this exact value. If unchecked, it will adjust (add/subtract) from current stock.",
        widget=forms.CheckboxInput(attrs={
            'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500',
            'id': 'id_set_absolute_value'
        })
    )
    
    quantity = forms.IntegerField(
        label="Quantity",
        help_text="Enter the quantity (will adjust or set based on mode selected)",
        widget=forms.NumberInput(attrs={
            'class': 'w-full px-4 py-2.5 border border-slate-300 rounded-lg text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-transparent',
            'step': '1',
            'min': '0',
            'id': 'id_quantity'
        })
    )
    
    class Meta:
        model = StockMovement
        fields = ['product', 'size', 'quantity', 'movement_type', 'reason', 'notes']
        # Note: set_absolute_value is not a model field, it's a form-only field
        widgets = {
            'product': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 border border-slate-300 rounded-lg text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-transparent appearance-none bg-white cursor-pointer',
                'id': 'id_product'
            }),
            'size': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 border border-slate-300 rounded-lg text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-transparent appearance-none bg-white cursor-pointer',
                'id': 'id_size'
            }),
            'movement_type': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 border border-slate-300 rounded-lg text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-transparent appearance-none bg-white cursor-pointer'
            }),
            'reason': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 border border-slate-300 rounded-lg text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-transparent appearance-none bg-white cursor-pointer'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'w-full px-4 py-2.5 border border-slate-300 rounded-lg text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-transparent resize-y',
                'rows': 3
            }),
        }
    
    def __init__(self, *args, **kwargs):
        """Initialize form with product and size pre-filled if provided."""
        product_id = kwargs.pop('product_id', None)
        size = kwargs.pop('size', None)
        super().__init__(*args, **kwargs)
        
        # Set default movement type
        self.fields['movement_type'].initial = 'adjustment'
        self.fields['reason'].initial = 'inventory_check'
        
        # Pre-fill product if provided
        if product_id:
            self.fields['product'].initial = product_id
            # Populate size choices based on product
            try:
                from products.models import Product
                product = Product.objects.get(id=product_id)
                size_choices = [(s, f"{s} (Stock: {product.sizes.get(s, 0)})") for s in product.sizes.keys()]
                self.fields['size'].choices = size_choices
                if size and size in product.sizes:
                    self.fields['size'].initial = size
            except Product.DoesNotExist:
                self.fields['size'].choices = []
        else:
            # If no product selected, size field will be empty (will be populated via AJAX)
            self.fields['size'].choices = []
            if size:
                self.fields['size'].initial = size
        
        # Make product field required
        self.fields['product'].required = True
        self.fields['size'].required = True
        self.fields['quantity'].required = True
    
    def clean(self):
        """Validate form data."""
        cleaned_data = super().clean()
        set_absolute = cleaned_data.get('set_absolute_value', False)
        quantity = cleaned_data.get('quantity')
        
        # If setting absolute value, quantity must be non-negative
        if set_absolute and quantity is not None and quantity < 0:
            raise forms.ValidationError({
                'quantity': 'Quantity must be 0 or greater when setting absolute stock value.'
            })
        
        return cleaned_data


class BulkStockAdjustmentForm(forms.Form):
    """Form for bulk stock adjustments across multiple products/sizes."""
    
    products = forms.ModelMultipleChoiceField(
        queryset=None,  # Will be set in __init__
        widget=forms.SelectMultiple(attrs={'class': 'form-control', 'size': '10'}),
        help_text="Select products to adjust"
    )
    quantity = forms.IntegerField(
        label="Adjustment Quantity",
        help_text="Enter positive number to add stock, negative to remove stock",
        validators=[MinValueValidator(-999999)],
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '1'})
    )
    movement_type = forms.ChoiceField(
        choices=StockMovement.MOVEMENT_TYPES,
        initial='adjustment',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    reason = forms.ChoiceField(
        choices=StockMovement.REASON_CHOICES,
        initial='inventory_check',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        help_text="Optional notes for all adjustments"
    )
    
    def __init__(self, *args, **kwargs):
        """Initialize form with products queryset."""
        super().__init__(*args, **kwargs)
        from products.models import Product
        self.fields['products'].queryset = Product.objects.filter(is_active=True).order_by('name')


class InventorySettingsForm(forms.ModelForm):
    """Form for inventory settings."""
    
    class Meta:
        model = InventorySettings
        fields = [
            'low_stock_threshold',
            'critical_stock_threshold',
            'enable_low_stock_alerts',
            'auto_reorder_enabled',
            'default_reorder_quantity',
        ]
        widgets = {
            'low_stock_threshold': forms.NumberInput(attrs={'class': 'form-control'}),
            'critical_stock_threshold': forms.NumberInput(attrs={'class': 'form-control'}),
            'enable_low_stock_alerts': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'auto_reorder_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'default_reorder_quantity': forms.NumberInput(attrs={'class': 'form-control'}),
        }
    
    def clean(self):
        """Validate that critical threshold is less than low threshold."""
        cleaned_data = super().clean()
        low_threshold = cleaned_data.get('low_stock_threshold')
        critical_threshold = cleaned_data.get('critical_stock_threshold')
        
        if low_threshold and critical_threshold:
            if critical_threshold >= low_threshold:
                raise forms.ValidationError(
                    "Critical stock threshold must be less than low stock threshold."
                )
        
        return cleaned_data

