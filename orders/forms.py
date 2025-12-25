"""
Forms for orders app.
"""

from django import forms


class CheckoutForm(forms.Form):
    """Form for checkout shipping address."""
    
    full_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Full Name'
        }),
        label='Full Name'
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'your.email@example.com'
        }),
        label='Email'
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+1 234 567 8900'
        }),
        label='Phone Number (Optional)'
    )
    street = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Street Address'
        }),
        label='Street Address'
    )
    city = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'City'
        }),
        label='City'
    )
    state = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'State/Province'
        }),
        label='State/Province (Optional)'
    )
    zip_code = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'ZIP/Postal Code'
        }),
        label='ZIP/Postal Code'
    )
    country = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Country'
        }),
        initial='Argentina',
        label='Country'
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Special delivery instructions (optional)'
        }),
        label='Delivery Notes (Optional)'
    )
    
    def clean(self):
        """Validate form data."""
        cleaned_data = super().clean()
        return cleaned_data
    
    def to_shipping_address_dict(self):
        """Convert form data to shipping address dictionary."""
        return {
            'full_name': self.cleaned_data['full_name'],
            'email': self.cleaned_data['email'],
            'phone': self.cleaned_data.get('phone', ''),
            'street': self.cleaned_data['street'],
            'city': self.cleaned_data['city'],
            'state': self.cleaned_data.get('state', ''),
            'zip_code': self.cleaned_data['zip_code'],
            'country': self.cleaned_data['country'],
            'notes': self.cleaned_data.get('notes', ''),
        }

