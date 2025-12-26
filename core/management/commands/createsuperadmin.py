"""
Django management command to create a super admin user.

Usage:
    python manage.py createsuperadmin
    python manage.py createsuperadmin --email admin@example.com --password securepass123
    python manage.py createsuperadmin --email admin@example.com --password securepass123 --display-name "Admin User"
"""

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
import getpass

User = get_user_model()


class Command(BaseCommand):
    """Command to create a super admin user."""
    
    help = 'Create a super admin user for the Django application'
    
    def add_arguments(self, parser):
        """Add command line arguments."""
        parser.add_argument(
            '--email',
            type=str,
            help='Email address for the super admin user',
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Password for the super admin user',
        )
        parser.add_argument(
            '--display-name',
            type=str,
            help='Display name for the super admin user',
        )
        parser.add_argument(
            '--noinput',
            action='store_true',
            help='Do not prompt for input (requires --email and --password)',
        )
    
    def handle(self, *args, **options):
        """Handle the command execution."""
        email = options.get('email')
        password = options.get('password')
        display_name = options.get('display_name')
        noinput = options.get('noinput', False)
        
        # Collect email if not provided
        if not email:
            if noinput:
                raise CommandError('--email is required when using --noinput')
            email = input('Email address: ').strip()
            if not email:
                raise CommandError('Email address is required')
        
        # Validate email format
        try:
            User._meta.get_field('email').clean(email, None)
        except ValidationError as e:
            raise CommandError(f'Invalid email address: {", ".join(e.messages)}')
        
        # Check if user already exists
        if User.objects.filter(email=email).exists():
            raise CommandError(f'User with email {email} already exists')
        
        # Collect password if not provided
        if not password:
            if noinput:
                raise CommandError('--password is required when using --noinput')
            password = getpass.getpass('Password: ')
            if not password:
                raise CommandError('Password is required')
            
            password_confirm = getpass.getpass('Password (again): ')
            if password != password_confirm:
                raise CommandError('Passwords do not match')
        
        # Validate password
        if len(password) < 8:
            raise CommandError('Password must be at least 8 characters long')
        
        # Collect display name if not provided
        if not display_name:
            if not noinput:
                display_name = input('Display name (optional, press Enter to skip): ').strip()
        
        # Create super admin user
        try:
            user = User.objects.create_superuser(
                email=email,
                password=password,
                display_name=display_name or email.split('@')[0],
                role='admin',
                staff_role='super_admin',
                is_staff=True,
                is_superuser=True,
                is_active=True,
                email_verified=True,
            )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully created super admin user: {user.email}\n'
                    f'  - Display Name: {user.display_name}\n'
                    f'  - Role: {user.role}\n'
                    f'  - Staff Role: {user.staff_role}\n'
                    f'  - Is Staff: {user.is_staff}\n'
                    f'  - Is Superuser: {user.is_superuser}'
                )
            )
        except Exception as e:
            raise CommandError(f'Error creating super admin user: {str(e)}')

