"""
Forms for admin panel user management.
"""

from django import forms
from django.core.exceptions import ValidationError
from accounts.models import User


class AdminUserCreateForm(forms.ModelForm):
    """Form for creating admin users."""
    
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
            'placeholder': 'Password (min 8 characters)'
        }),
        min_length=8,
        help_text="Password must be at least 8 characters long."
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
            'placeholder': 'Confirm Password'
        }),
        label='Confirm Password'
    )
    
    class Meta:
        model = User
        fields = ['email', 'display_name', 'phone_number', 'role', 'staff_role', 'is_staff', 'is_superuser', 'is_active', 'email_verified']
        widgets = {
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
                'placeholder': 'admin@example.com'
            }),
            'display_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
                'placeholder': 'Full Name'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
                'placeholder': '+1 234 567 8900'
            }),
            'role': forms.Select(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'staff_role': forms.Select(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'is_staff': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
            'is_superuser': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
            'email_verified': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set defaults for admin users
        self.fields['role'].initial = 'admin'
        self.fields['is_staff'].initial = True
        self.fields['is_active'].initial = True
        self.fields['email_verified'].initial = True
        # Only super admins can create superusers
        self.request = kwargs.pop('request', None)
        if self.request and not self.request.user.is_superuser:
            self.fields['is_superuser'].widget = forms.HiddenInput()
    
    def clean_email(self):
        """Validate email is unique."""
        email = self.cleaned_data.get('email')
        if self.instance.pk:
            # Updating existing user
            if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                raise ValidationError("A user with this email already exists.")
        else:
            # Creating new user
            if User.objects.filter(email=email).exists():
                raise ValidationError("A user with this email already exists.")
        return email
    
    def clean_password_confirm(self):
        """Validate passwords match."""
        password = self.cleaned_data.get('password')
        password_confirm = self.cleaned_data.get('password_confirm')
        if password and password_confirm and password != password_confirm:
            raise ValidationError("Passwords do not match.")
        return password_confirm
    
    def clean(self):
        """Additional validation."""
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        staff_role = cleaned_data.get('staff_role')
        is_staff = cleaned_data.get('is_staff')
        
        # If role is admin, staff_role should be set
        if role == 'admin' and not staff_role:
            raise ValidationError("Staff role is required for admin users.")
        
        # If staff_role is set, role should be admin
        if staff_role and role != 'admin':
            raise ValidationError("Staff role can only be set for admin users.")
        
        return cleaned_data
    
    def save(self, commit=True):
        """Save user with hashed password."""
        user = super().save(commit=False)
        password = self.cleaned_data.get('password')
        if password:
            user.set_password(password)
        if commit:
            user.save()
        return user


class CustomerUserCreateForm(forms.ModelForm):
    """Form for creating customer users."""
    
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
            'placeholder': 'Password (min 8 characters)'
        }),
        min_length=8,
        help_text="Password must be at least 8 characters long."
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
            'placeholder': 'Confirm Password'
        }),
        label='Confirm Password'
    )
    
    class Meta:
        model = User
        fields = ['email', 'display_name', 'phone_number', 'is_active', 'email_verified']
        widgets = {
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
                'placeholder': 'customer@example.com'
            }),
            'display_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
                'placeholder': 'Full Name'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500',
                'placeholder': '+1 234 567 8900'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
            'email_verified': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set defaults for customer users
        self.fields['is_active'].initial = True
    
    def clean_email(self):
        """Validate email is unique."""
        email = self.cleaned_data.get('email')
        if self.instance.pk:
            if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                raise ValidationError("A user with this email already exists.")
        else:
            if User.objects.filter(email=email).exists():
                raise ValidationError("A user with this email already exists.")
        return email
    
    def clean_password_confirm(self):
        """Validate passwords match."""
        password = self.cleaned_data.get('password')
        password_confirm = self.cleaned_data.get('password_confirm')
        if password and password_confirm and password != password_confirm:
            raise ValidationError("Passwords do not match.")
        return password_confirm
    
    def save(self, commit=True):
        """Save user with hashed password."""
        user = super().save(commit=False)
        user.role = 'customer'  # Always set to customer
        password = self.cleaned_data.get('password')
        if password:
            user.set_password(password)
        if commit:
            user.save()
        return user


class UserUpdateForm(forms.ModelForm):
    """Form for updating user information."""
    
    class Meta:
        model = User
        fields = ['email', 'display_name', 'phone_number', 'role', 'staff_role', 'is_staff', 'is_superuser', 'is_active', 'email_verified']
        widgets = {
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'display_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'role': forms.Select(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'staff_role': forms.Select(attrs={
                'class': 'w-full px-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-emerald-500'
            }),
            'is_staff': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
            'is_superuser': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
            'email_verified': forms.CheckboxInput(attrs={
                'class': 'w-4 h-4 text-emerald-600 border-slate-300 rounded focus:ring-emerald-500'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        # Only super admins can modify superuser status
        if self.request and not self.request.user.is_superuser:
            self.fields['is_superuser'].widget = forms.HiddenInput()
            self.fields['is_superuser'].required = False
    
    def clean_email(self):
        """Validate email is unique."""
        email = self.cleaned_data.get('email')
        if self.instance.pk:
            if User.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                raise ValidationError("A user with this email already exists.")
        return email
    
    def clean(self):
        """Additional validation."""
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        staff_role = cleaned_data.get('staff_role')
        
        # If role is admin, staff_role should be set
        if role == 'admin' and not staff_role:
            raise ValidationError("Staff role is required for admin users.")
        
        # If staff_role is set, role should be admin
        if staff_role and role != 'admin':
            raise ValidationError("Staff role can only be set for admin users.")
        
        return cleaned_data

