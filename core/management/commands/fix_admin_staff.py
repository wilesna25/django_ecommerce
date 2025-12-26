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

