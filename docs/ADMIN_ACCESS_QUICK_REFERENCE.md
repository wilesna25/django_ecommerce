# Admin Access Fix - Quick Reference

## 🚨 Quick Fix for "Admin Can't Access Dashboard"

### Step 1: Check User Status
```bash
python manage.py shell
```

```python
from accounts.models import User
user = User.objects.get(email='user@example.com')
print(f"Role: {user.role}, is_staff: {user.is_staff}, is_active: {user.is_active}")
```

### Step 2: Fix the User
```bash
# Fix all users with role='admin' but is_staff=False
python manage.py fix_admin_staff

# Or fix specific user
python manage.py fix_admin_staff --email user@example.com
```

### Step 3: Verify
- User should now be able to access `/admin-panel/`
- Check: `user.is_staff` should be `True` if `user.role == 'admin'`

---

## 📋 Files That Need Updates

If you're applying this fix to a new codebase, update these files:

### 1. `core/decorators.py` - `staff_required` decorator
```python
def staff_required(view_func):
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

### 2. `core/middleware.py` - `AdminRequiredMiddleware`
```python
# Check staff/admin role
has_staff_access = (
    request.user.is_staff or 
    request.user.is_superuser or 
    (hasattr(request.user, 'role') and request.user.role == 'admin')
)

if not has_staff_access:
    from django.contrib import messages
    messages.error(request, "You do not have permission to access this area.")
    return redirect('/')
```

### 3. `accounts/models.py` - `User.save()` method
```python
def save(self, *args, **kwargs):
    if not self.display_name:
        self.display_name = self.email.split('@')[0]
    
    # Auto-sync is_staff with role
    if self.role == 'admin':
        self.is_staff = True
    elif self.role == 'customer' and not self.is_superuser:
        self.is_staff = False
    
    super().save(*args, **kwargs)
```

---

## 🔍 Diagnosis Checklist

- [ ] User has `role='admin'` OR `is_staff=True` OR `is_superuser=True`
- [ ] User has `is_active=True`
- [ ] Decorator checks `role == 'admin'`
- [ ] Middleware checks `role == 'admin'`
- [ ] User model syncs `is_staff` with `role`

---

## 🛠️ Management Command

**File:** `core/management/commands/fix_admin_staff.py`

**Usage:**
```bash
# Check what would be fixed (dry run)
python manage.py fix_admin_staff --dry-run

# Fix all users
python manage.py fix_admin_staff

# Fix specific user
python manage.py fix_admin_staff --email user@example.com
```

---

## ✅ Verification

```python
# In Django shell
from accounts.models import User

user = User.objects.get(email='user@example.com')

# Should be True for admin access
has_access = (
    user.is_active and 
    (user.role == 'admin' or user.is_staff or user.is_superuser)
)

assert has_access, "User should have admin access"
```

---

## 📚 Full Documentation

For detailed information, see:
- **[ADMIN_ACCESS_TROUBLESHOOTING_GUIDE.md](ADMIN_ACCESS_TROUBLESHOOTING_GUIDE.md)** - Complete troubleshooting guide
- **[ADMIN_ACCESS_FIX.md](../ADMIN_ACCESS_FIX.md)** - Original fix documentation

---

**Quick Tip:** If a user has `role='admin'` but can't access, run:
```bash
python manage.py fix_admin_staff --email their@email.com
```

