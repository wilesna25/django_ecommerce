# User Management System

Complete user management system for super admins to create and manage admin users and customer users.

## Routes

### User List
- **URL**: `/admin-panel/users/`
- **Method**: GET
- **Access**: Super Admin only
- **Features**:
  - List all users (admin and customers)
  - Search by email or name
  - Filter by role (admin/customer)
  - Filter by staff role (for admin users)
  - Toggle user active/inactive status
  - Edit user details
  - Delete users

### Create Admin User
- **URL**: `/admin-panel/users/create-admin/`
- **Method**: GET, POST
- **Access**: Super Admin only
- **Fields**:
  - Email (required)
  - Display Name
  - Phone Number
  - Password (required, min 8 characters)
  - Confirm Password (required)
  - Role (admin)
  - Staff Role (required: super_admin, sales_manager, support_agent, logistics_coordinator)
  - Is Staff (checkbox)
  - Is Superuser (checkbox, only super admins can set)
  - Is Active (checkbox)
  - Email Verified (checkbox)

### Create Customer User
- **URL**: `/admin-panel/users/create-customer/`
- **Method**: GET, POST
- **Access**: Super Admin only
- **Fields**:
  - Email (required)
  - Display Name
  - Phone Number
  - Password (required, min 8 characters)
  - Confirm Password (required)
  - Is Active (checkbox)
  - Email Verified (checkbox)

### Update User
- **URL**: `/admin-panel/users/<user_id>/update/`
- **Method**: GET, POST
- **Access**: Super Admin only
- **Features**:
  - Update user information
  - Change role (admin/customer)
  - Change staff role
  - Modify permissions
  - Cannot edit your own account (unless superuser)
  - Password is not required for updates

### Delete User
- **URL**: `/admin-panel/users/<user_id>/delete/`
- **Method**: POST
- **Access**: Super Admin only
- **Features**:
  - Delete user account
  - Cannot delete your own account
  - Cannot delete the last superuser
  - Logs activity

### Toggle User Active Status
- **URL**: `/admin-panel/users/<user_id>/toggle-active/`
- **Method**: POST
- **Access**: Super Admin only
- **Features**:
  - Activate/deactivate user account
  - Cannot deactivate your own account
  - Logs activity

## User Roles

### Customer Role
- Default role for regular users
- Can browse and purchase products
- No admin panel access

### Admin Role
- Staff members with admin panel access
- Must have a staff role assigned:
  - **Super Admin**: Full access, can create other admins
  - **Sales Manager**: Manage products, orders, customers
  - **Support Agent**: Handle customer support, messages
  - **Logistics Coordinator**: Manage orders, shipping, tracking

## Security Features

1. **RBAC (Role-Based Access Control)**
   - Only super admins can access user management
   - Staff roles determine permissions
   - Cannot modify your own account (unless superuser)

2. **Audit Logging**
   - All user creation, updates, and deletions are logged
   - Role changes are tracked separately
   - Activity logs show who did what and when

3. **Validation**
   - Email must be unique
   - Password must be at least 8 characters
   - Passwords must match on creation
   - Staff role required for admin users

4. **Protection Rules**
   - Cannot delete your own account
   - Cannot delete the last superuser
   - Cannot deactivate your own account

## Usage Examples

### Create a Sales Manager
1. Navigate to `/admin-panel/users/`
2. Click "Create Admin"
3. Fill in:
   - Email: `sales@example.com`
   - Display Name: `Sales Manager`
   - Password: `securepassword123`
   - Role: `Admin`
   - Staff Role: `Sales Manager`
   - Check "Is Staff"
   - Check "Is Active"
   - Check "Email Verified"
4. Click "Create User"

### Create a Customer
1. Navigate to `/admin-panel/users/`
2. Click "Create Customer"
3. Fill in:
   - Email: `customer@example.com`
   - Display Name: `John Doe`
   - Password: `customerpass123`
   - Check "Is Active"
   - Check "Email Verified"
4. Click "Create User"

### Update User Role
1. Navigate to `/admin-panel/users/`
2. Click edit icon on the user
3. Change role or staff role
4. Click "Update User"
5. Activity is logged in audit logs

### Deactivate User
1. Navigate to `/admin-panel/users/`
2. Toggle the status switch
3. User is immediately deactivated
4. Activity is logged

## Integration with Admin Panel

- User Management link appears in sidebar (super admins only)
- Global search includes admin users
- All actions are logged in audit logs
- User creation/updates appear in recent activity on dashboard

## API Endpoints

All endpoints return JSON responses for AJAX operations:

- `POST /admin-panel/users/<id>/delete/` - Returns `{success: true, message: "..."}`
- `POST /admin-panel/users/<id>/toggle-active/` - Returns `{success: true, is_active: true/false}`

## Notes

- Password is only required when creating new users
- Updating a user does not require password
- Email verification status can be set manually
- Staff role is required for admin users
- Superuser status can only be set by existing superusers

