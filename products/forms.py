"""
Forms for products app.
"""

from django import forms


class ProductSearchForm(forms.Form):
    """Form for product search."""
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search products...',
            'autocomplete': 'off'
        }),
        label=''
    )
    category = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )
    ordering = forms.ChoiceField(
        required=False,
        choices=[
            ('-created_at', 'Newest'),
            ('name', 'Name A-Z'),
            ('-name', 'Name Z-A'),
            ('price', 'Price: Low to High'),
            ('-price', 'Price: High to Low'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='-created_at'
    )


class WaitlistForm(forms.Form):
    """Form for joining product waitlist."""
    
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'your.email@example.com'
        })
    )
    size = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )

