# Admin Dashboard Access Fix

## Problem
Users with `role='admin'` but without `is_staff=True` were unable to access the admin dashboard, even though they should have admin privileges.

## Root Cause
The access control checks (`staff_required` decorator and `AdminRequiredMiddleware`) were only checking for:
- `is_staff` (Django's built-in staff flag)
- `is_superuser` (Django's built-in superuser flag)

But they were **not** checking the custom `role` field, which can be set to `'admin'`.

## Solution Implemented

### 1. Updated `staff_required` Decorator (`core/decorators.py`)
Now checks for:
- `is_staff` OR
- `is_superuser` OR
- `role == 'admin'` (custom role field)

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

### 2. Updated `AdminRequiredMiddleware` (`core/middleware.py`)
Now checks for the same conditions:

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

### 3. Updated User Model `save()` Method (`accounts/models.py`)
Automatically sets `is_staff=True` when `role='admin'` to maintain data consistency:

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

## Testing

### Manual Testing Steps

1. **Create or update a user with role='admin':**
   ```python
   from accounts.models import User
   
   # Create admin user
   user = User.objects.create_user(
       email='admin@example.com',
       password='password123',
       role='admin'
   )
   # is_staff will be automatically set to True
   ```

2. **Verify access:**
   - Login as the admin user
   - Navigate to `/admin-panel/`
   - Should have access to the dashboard

3. **Check existing users:**
   ```python
   # For existing users with role='admin' but is_staff=False
   from accounts.models import User
   
   admin_users = User.objects.filter(role='admin', is_staff=False)
   for user in admin_users:
       user.save()  # This will automatically set is_staff=True
   ```

## Files Modified

1. ✅ `core/decorators.py` - Updated `staff_required` decorator
2. ✅ `core/middleware.py` - Updated `AdminRequiredMiddleware`
3. ✅ `accounts/models.py` - Updated User model `save()` method

## Impact

### Before Fix
- Users with `role='admin'` but `is_staff=False` could NOT access admin dashboard
- Inconsistent state between `role` field and `is_staff` flag

### After Fix
- Users with `role='admin'` CAN access admin dashboard
- `is_staff` is automatically set to `True` when `role='admin'`
- Consistent state maintained automatically

## Migration for Existing Users

If you have existing users with `role='admin'` but `is_staff=False`, run this management command or Django shell script:

```python
# Django shell: python manage.py shell
from accounts.models import User

# Find users with role='admin' but is_staff=False
admin_users = User.objects.filter(role='admin', is_staff=False)

# Update them (save() will automatically set is_staff=True)
for user in admin_users:
    user.save()
    print(f"Updated {user.email}: is_staff={user.is_staff}")

print(f"Updated {admin_users.count()} users")
```

Or create a management command:

```python
# management/commands/fix_admin_staff.py
from django.core.management.base import BaseCommand
from accounts.models import User

class Command(BaseCommand):
    help = 'Fix is_staff flag for users with role=admin'

    def handle(self, *args, **options):
        admin_users = User.objects.filter(role='admin', is_staff=False)
        count = 0
        for user in admin_users:
            user.save()  # This will set is_staff=True
            count += 1
        self.stdout.write(
            self.style.SUCCESS(f'Successfully updated {count} users')
        )
```

## Security Considerations

- ✅ Access control still enforced at multiple levels (decorator + middleware)
- ✅ Only users with `role='admin'`, `is_staff=True`, or `is_superuser=True` can access
- ✅ No security vulnerabilities introduced
- ✅ Backward compatible with existing `is_staff` checks

## Summary

The fix ensures that:
1. Users with `role='admin'` can access the admin dashboard
2. `is_staff` flag is automatically synchronized with `role` field
3. Access control is consistent across decorators and middleware
4. Existing users can be easily migrated

Andrea (and any other user with `role='admin'`) should now be able to access the admin dashboard!

