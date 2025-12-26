# Admin Access Troubleshooting Guide

## Overview

This guide helps you diagnose and fix admin dashboard access issues in the NiceCommerce Django application. It covers common scenarios where users with admin roles cannot access the admin panel.

## Table of Contents

1. [Quick Diagnosis](#quick-diagnosis)
2. [Common Issues](#common-issues)
3. [Step-by-Step Fix Guide](#step-by-step-fix-guide)
4. [Verification Steps](#verification-steps)
5. [Prevention Best Practices](#prevention-best-practices)
6. [Troubleshooting Checklist](#troubleshooting-checklist)

---

## Quick Diagnosis

### Symptoms

- User reports: "I have admin role but can't access admin dashboard"
- User is redirected to home page when trying to access `/admin-panel/`
- Error message: "You do not have permission to access this area"
- User can see "Admin Panel" link but clicking it redirects them

### Quick Check Commands

```bash
# Check user's current status
python manage.py shell
```

```python
from accounts.models import User

# Find the user
user = User.objects.get(email='user@example.com')

# Check their status
print(f"Email: {user.email}")
print(f"Role: {user.role}")
print(f"is_staff: {user.is_staff}")
print(f"is_superuser: {user.is_superuser}")
print(f"is_active: {user.is_active}")
```

**Expected values for admin access:**
- `role='admin'` OR `is_staff=True` OR `is_superuser=True`
- `is_active=True`

---

## Common Issues

### Issue 1: User has `role='admin'` but `is_staff=False`

**Problem:** The user was created with `role='admin'` but the `is_staff` flag was not set to `True`.

**Solution:** Use the management command to fix:

```bash
python manage.py fix_admin_staff --email user@example.com
```

### Issue 2: Inconsistent Role and Staff Status

**Problem:** User's `role` field and `is_staff` flag are out of sync.

**Solution:** The User model's `save()` method should automatically sync these, but you can force it:

```python
# Django shell
from accounts.models import User

user = User.objects.get(email='user@example.com')
user.save()  # This will automatically set is_staff=True if role='admin'
```

### Issue 3: Access Control Not Checking Role Field

**Problem:** Decorators or middleware only check `is_staff` and `is_superuser`, not the `role` field.

**Solution:** Update the access control logic (see Step-by-Step Fix Guide below).

---

## Step-by-Step Fix Guide

### Fix 1: Update Access Control Decorators

**File:** `core/decorators.py`

**Current Code (Problematic):**
```python
def staff_required(view_func):
    return user_passes_test(
        lambda u: u.is_active and (u.is_staff or u.is_superuser),
        login_url='/accounts/login/',
        redirect_field_name='next'
    )(view_func)
```

**Fixed Code:**
```python
def staff_required(view_func):
    """
    Decorator that requires user to be staff, superuser, or have admin role.
    
    Checks:
    - is_staff (Django's built-in staff flag)
    - is_superuser (Django's built-in superuser flag)
    - role == 'admin' (custom role field)
    """
    return user_passes_test(
        lambda u: u.is_active and (
            u.is_staff or 
            u.is_superuser or 
            (hasattr(u, 'role') and u.role == 'admin')
        ),
        login_url='/accounts/login/',
        redirect_field_name='next'
    )(view_func)
```

**Key Changes:**
- Added check for `hasattr(u, 'role') and u.role == 'admin'`
- Updated docstring to document all checks

### Fix 2: Update Middleware Access Control

**File:** `core/middleware.py`

**Current Code (Problematic):**
```python
# Check staff/admin role
if not request.user.is_staff and not request.user.is_superuser:
    # Redirect to home with error message
    from django.contrib import messages
    messages.error(request, "You do not have permission to access this area.")
    return redirect('/')
```

**Fixed Code:**
```python
# Check staff/admin role
# Allow access if user is staff, superuser, or has admin role
has_staff_access = (
    request.user.is_staff or 
    request.user.is_superuser or 
    (hasattr(request.user, 'role') and request.user.role == 'admin')
)

if not has_staff_access:
    # Redirect to home with error message
    from django.contrib import messages
    messages.error(request, "You do not have permission to access this area.")
    return redirect('/')
```

**Key Changes:**
- Created `has_staff_access` variable for clarity
- Added check for `role == 'admin'`
- More readable and maintainable code

### Fix 3: Auto-Sync Role and is_staff in User Model

**File:** `accounts/models.py`

**Current Code (Problematic):**
```python
def save(self, *args, **kwargs):
    """Override save to update last_login_at."""
    if not self.display_name:
        self.display_name = self.email.split('@')[0]
    super().save(*args, **kwargs)
```

**Fixed Code:**
```python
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
```

**Key Changes:**
- Automatically sets `is_staff=True` when `role='admin'`
- Sets `is_staff=False` for customers (unless superuser)
- Maintains data consistency automatically

### Fix 4: Create Management Command for Existing Users

**File:** `core/management/commands/fix_admin_staff.py`

Create this file with the following content:

```python
"""
Management command to fix is_staff flag for users with role='admin'.

This command updates all users with role='admin' but is_staff=False
to have is_staff=True, ensuring they can access the admin dashboard.
"""

from django.core.management.base import BaseCommand
from accounts.models import User


class Command(BaseCommand):
    help = 'Fix is_staff flag for users with role=admin'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without making changes',
        )
        parser.add_argument(
            '--email',
            type=str,
            help='Fix a specific user by email',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        email = options.get('email')
        
        if email:
            # Fix specific user
            try:
                user = User.objects.get(email=email)
                if user.role == 'admin' and not user.is_staff:
                    if dry_run:
                        self.stdout.write(
                            self.style.WARNING(
                                f'[DRY RUN] Would update {user.email}: '
                                f'role={user.role}, is_staff={user.is_staff} -> is_staff=True'
                            )
                        )
                    else:
                        user.save()  # This will automatically set is_staff=True
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'Successfully updated {user.email}: is_staff={user.is_staff}'
                            )
                        )
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            f'User {user.email} does not need updating: '
                            f'role={user.role}, is_staff={user.is_staff}'
                        )
                    )
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'User with email {email} not found')
                )
        else:
            # Fix all users with role='admin' but is_staff=False
            admin_users = User.objects.filter(role='admin', is_staff=False)
            count = admin_users.count()
            
            if count == 0:
                self.stdout.write(
                    self.style.SUCCESS('No users need updating. All admin users have is_staff=True.')
                )
                return
            
            if dry_run:
                self.stdout.write(
                    self.style.WARNING(f'[DRY RUN] Would update {count} user(s):')
                )
                for user in admin_users:
                    self.stdout.write(
                        f'  - {user.email}: role={user.role}, is_staff={user.is_staff} -> is_staff=True'
                    )
            else:
                updated_count = 0
                for user in admin_users:
                    user.save()  # This will automatically set is_staff=True
                    updated_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Updated {user.email}: is_staff={user.is_staff}'
                        )
                    )
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'\nSuccessfully updated {updated_count} user(s)'
                    )
                )
```

**Usage:**
```bash
# Check what would be updated (dry run)
python manage.py fix_admin_staff --dry-run

# Fix all users
python manage.py fix_admin_staff

# Fix specific user
python manage.py fix_admin_staff --email user@example.com
```

---

## Verification Steps

### Step 1: Verify Code Changes

Check that all three files have been updated:

```bash
# Check decorator
grep -A 5 "def staff_required" core/decorators.py

# Check middleware
grep -A 10 "has_staff_access" core/middleware.py

# Check User model save method
grep -A 15 "def save" accounts/models.py
```

### Step 2: Fix Existing Users

```bash
# First, check what needs fixing
python manage.py fix_admin_staff --dry-run

# Then apply the fix
python manage.py fix_admin_staff
```

### Step 3: Test Access

1. **Login as the affected user:**
   ```bash
   # Start server
   python manage.py runserver
   ```

2. **Navigate to admin panel:**
   - Go to `http://localhost:8000/admin-panel/`
   - Should NOT redirect to home page
   - Should show admin dashboard

3. **Verify in Django shell:**
   ```python
   from accounts.models import User
   
   user = User.objects.get(email='user@example.com')
   assert user.role == 'admin' or user.is_staff or user.is_superuser
   assert user.is_active
   print("✓ User has admin access")
   ```

### Step 4: Test Edge Cases

```python
# Django shell tests
from accounts.models import User

# Test 1: User with role='admin' should have is_staff=True
user1 = User.objects.create_user(
    email='test1@example.com',
    password='pass123',
    role='admin'
)
assert user1.is_staff == True, "Admin role should set is_staff=True"
print("✓ Test 1 passed")

# Test 2: User with role='customer' should have is_staff=False
user2 = User.objects.create_user(
    email='test2@example.com',
    password='pass123',
    role='customer'
)
assert user2.is_staff == False, "Customer role should set is_staff=False"
print("✓ Test 2 passed")

# Test 3: Superuser should keep is_staff=True even if role='customer'
user3 = User.objects.create_superuser(
    email='test3@example.com',
    password='pass123'
)
user3.role = 'customer'
user3.save()
assert user3.is_staff == True, "Superuser should keep is_staff=True"
print("✓ Test 3 passed")
```

---

## Prevention Best Practices

### 1. Always Use the User Model's Save Method

When creating or updating users, always use the model's `save()` method rather than direct database updates:

```python
# ✅ GOOD: Uses save() which auto-syncs is_staff
user = User.objects.get(email='user@example.com')
user.role = 'admin'
user.save()  # is_staff will be automatically set to True

# ❌ BAD: Direct database update bypasses save() logic
User.objects.filter(email='user@example.com').update(role='admin')
# is_staff won't be updated!
```

### 2. Use Management Commands for Bulk Updates

When updating multiple users, use management commands or scripts that call `save()`:

```python
# ✅ GOOD: Uses save() for each user
admin_users = User.objects.filter(role='admin', is_staff=False)
for user in admin_users:
    user.save()  # Auto-syncs is_staff

# ❌ BAD: Bulk update bypasses save() logic
User.objects.filter(role='admin').update(is_staff=True)
```

### 3. Test Access Control After User Creation

After creating admin users, always verify they can access the admin panel:

```python
# Create admin user
user = User.objects.create_user(
    email='admin@example.com',
    password='pass123',
    role='admin'
)

# Verify access
assert user.is_staff == True
assert user.role == 'admin'
```

### 4. Document Access Requirements

When documenting user creation or management, always mention:
- `role='admin'` automatically sets `is_staff=True`
- Access requires: `role='admin'` OR `is_staff=True` OR `is_superuser=True`
- Users must also have `is_active=True`

### 5. Regular Audits

Periodically check for inconsistencies:

```python
# Find users with role='admin' but is_staff=False
inconsistent = User.objects.filter(role='admin', is_staff=False)
if inconsistent.exists():
    print(f"Found {inconsistent.count()} inconsistent users")
    for user in inconsistent:
        user.save()  # Fix them
```

---

## Troubleshooting Checklist

Use this checklist when diagnosing admin access issues:

### Initial Diagnosis

- [ ] User is authenticated (`user.is_authenticated == True`)
- [ ] User is active (`user.is_active == True`)
- [ ] User has admin role OR is_staff OR is_superuser
- [ ] User can access other protected pages (like profile)

### Code Verification

- [ ] `staff_required` decorator checks `role == 'admin'`
- [ ] `AdminRequiredMiddleware` checks `role == 'admin'`
- [ ] User model `save()` method syncs `is_staff` with `role`
- [ ] All files have been saved and server restarted

### User Data Verification

- [ ] Check user's role: `user.role`
- [ ] Check user's is_staff: `user.is_staff`
- [ ] Check user's is_superuser: `user.is_superuser`
- [ ] Check user's is_active: `user.is_active`

### Fix Application

- [ ] Run `fix_admin_staff` command if needed
- [ ] Verify user data after fix
- [ ] Test access to `/admin-panel/`
- [ ] Test access to other admin views

### Testing

- [ ] User can access admin dashboard
- [ ] User can access admin product list
- [ ] User can access admin user list
- [ ] User can access admin order list
- [ ] No permission errors in logs

---

## Common Scenarios

### Scenario 1: New Admin User Can't Access

**Problem:** Just created a new user with `role='admin'` but they can't access admin panel.

**Solution:**
```python
# The save() method should have set is_staff=True automatically
# But verify:
user = User.objects.get(email='newadmin@example.com')
print(f"Role: {user.role}, is_staff: {user.is_staff}")

# If is_staff is False, save again:
if user.role == 'admin' and not user.is_staff:
    user.save()
```

### Scenario 2: Existing Admin User Lost Access

**Problem:** User who previously had access can no longer access admin panel.

**Solution:**
```bash
# Check their status
python manage.py shell
```

```python
from accounts.models import User
user = User.objects.get(email='user@example.com')

# Check all relevant fields
print(f"Role: {user.role}")
print(f"is_staff: {user.is_staff}")
print(f"is_superuser: {user.is_superuser}")
print(f"is_active: {user.is_active}")

# Fix if needed
if user.role == 'admin' and not user.is_staff:
    user.save()
```

### Scenario 3: Bulk User Import Issue

**Problem:** Imported users from another system have `role='admin'` but `is_staff=False`.

**Solution:**
```bash
# Use the management command
python manage.py fix_admin_staff

# Or in a script:
from accounts.models import User

admin_users = User.objects.filter(role='admin', is_staff=False)
for user in admin_users:
    user.save()
```

### Scenario 4: Role Changed But Access Not Updated

**Problem:** User's role was changed to 'admin' but they still can't access.

**Solution:**
```python
# The save() method should handle this automatically
user = User.objects.get(email='user@example.com')
user.role = 'admin'
user.save()  # This will set is_staff=True

# Verify
assert user.is_staff == True
```

---

## Quick Reference

### Files to Check/Modify

1. **`core/decorators.py`** - `staff_required` decorator
2. **`core/middleware.py`** - `AdminRequiredMiddleware` class
3. **`accounts/models.py`** - `User.save()` method
4. **`core/management/commands/fix_admin_staff.py`** - Management command

### Key Commands

```bash
# Fix all users
python manage.py fix_admin_staff

# Fix specific user
python manage.py fix_admin_staff --email user@example.com

# Dry run (check without making changes)
python manage.py fix_admin_staff --dry-run
```

### Key Checks

```python
# In Django shell
from accounts.models import User

user = User.objects.get(email='user@example.com')

# Required for admin access:
has_access = (
    user.is_active and 
    (user.role == 'admin' or user.is_staff or user.is_superuser)
)
```

---

## Summary

This guide provides a comprehensive approach to fixing admin access issues:

1. **Diagnose** the problem using the quick check commands
2. **Apply fixes** to decorators, middleware, and User model
3. **Fix existing users** using the management command
4. **Verify** access works correctly
5. **Prevent** future issues by following best practices

Remember: The key is ensuring that `role='admin'` is recognized as a valid admin credential alongside `is_staff` and `is_superuser`.

---

## Additional Resources

- [Django Authentication Documentation](https://docs.djangoproject.com/en/stable/topics/auth/)
- [Django User Model Documentation](https://docs.djangoproject.com/en/stable/topics/auth/customizing/)
- [ADMIN_ACCESS_FIX.md](../ADMIN_ACCESS_FIX.md) - Original fix documentation

---

**Last Updated:** 2024-12-25  
**Version:** 1.0

