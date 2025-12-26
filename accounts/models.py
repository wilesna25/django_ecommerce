"""
User models for authentication and user management.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone
from core.models import TimeStampedModel


class UserManager(BaseUserManager):
    """Custom user manager."""
    
    def create_user(self, email, password=None, **extra_fields):
        """Create and return a regular user."""
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        """Create and return a superuser."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('email_verified', True)
        extra_fields.setdefault('role', 'admin')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser, TimeStampedModel):
    """
    Custom User model that extends Django's AbstractUser.
    
    Additional fields:
    - email (unique, used as username)
    - display_name
    - phone_number
    - email_verified
    - role (customer/admin)
    - staff_role (for staff users)
    """
    
    ROLE_CHOICES = [
        ('customer', 'Customer'),
        ('admin', 'Admin'),
    ]
    
    STAFF_ROLE_CHOICES = [
        ('super_admin', 'Super Admin'),
        ('sales_manager', 'Sales Manager'),
        ('support_agent', 'Support Agent'),
        ('logistics_coordinator', 'Logistics Coordinator'),
    ]
    
    username = None  # Remove username, use email instead
    email = models.EmailField(unique=True, db_index=True)
    display_name = models.CharField(max_length=255, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    email_verified = models.BooleanField(default=False)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer', db_index=True)
    staff_role = models.CharField(
        max_length=30,
        choices=STAFF_ROLE_CHOICES,
        blank=True,
        null=True,
        db_index=True
    )
    is_active = models.BooleanField(default=True)
    last_login_at = models.DateTimeField(null=True, blank=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # Email is already in USERNAME_FIELD
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
            models.Index(fields=['staff_role']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return self.email
    
    @property
    def is_staff_member(self):
        """Check if user is a staff member."""
        return self.role == 'admin' or self.is_staff or bool(self.staff_role)
    
    def save(self, *args, **kwargs):
        """
        Override save to:
        - Set display_name if not provided
        - Automatically set is_staff=True when role='admin'
        """
        if not self.display_name:
            self.display_name = self.email.split('@')[0]
        
        # Automatically set is_staff=True when role is 'admin'
        # This ensures consistency between role field and is_staff flag
        if self.role == 'admin':
            self.is_staff = True
        elif self.role == 'customer' and not self.is_superuser:
            # Only set is_staff=False for customers (not superusers)
            # Superusers should keep is_staff=True even if role is customer
            self.is_staff = False
        
        super().save(*args, **kwargs)


class PasswordResetToken(TimeStampedModel):
    """
    Model for storing password reset tokens.
    """
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_tokens')
    token = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    used = models.BooleanField(default=False, db_index=True)
    
    class Meta:
        db_table = 'password_reset_tokens'
        verbose_name = 'Password Reset Token'
        verbose_name_plural = 'Password Reset Tokens'
        indexes = [
            models.Index(fields=['token']),
            models.Index(fields=['expires_at']),
            models.Index(fields=['used']),
        ]
    
    def __str__(self):
        return f"Reset token for {self.user.email}"
    
    def is_valid(self):
        """Check if token is still valid."""
        return not self.used and timezone.now() < self.expires_at

