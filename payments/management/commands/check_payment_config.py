"""
Django management command to check payment service configuration.

Usage:
    python manage.py check_payment_config
    python manage.py check_payment_config --verbose
    python manage.py check_payment_config --fix
"""

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from payments.validators import PaymentConfigurationValidator, PaymentHealthChecker
from payments.services import MercadoPagoService
import sys


class Command(BaseCommand):
    """Command to check payment service configuration."""
    
    help = 'Check payment service configuration and health'
    
    def add_arguments(self, parser):
        """Add command line arguments."""
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed configuration information',
        )
        parser.add_argument(
            '--health-check',
            action='store_true',
            help='Perform full health check including service connectivity',
        )
        parser.add_argument(
            '--json',
            action='store_true',
            help='Output results in JSON format',
        )
    
    def handle(self, *args, **options):
        """Handle the command execution."""
        verbose = options['verbose']
        health_check = options['health_check']
        json_output = options['json']
        
        # Initialize validator
        validator = PaymentConfigurationValidator()
        is_valid, errors, warnings = validator.validate_all()
        status = validator.get_configuration_status()
        
        if json_output:
            import json as json_module
            output = {
                'is_valid': is_valid,
                'is_configured': status['is_configured'],
                'errors': errors,
                'warnings': warnings,
                'required_settings': status['required_settings'],
                'optional_settings': status['optional_settings'],
            }
            
            if health_check:
                try:
                    service = MercadoPagoService(validate_config=False)
                    health = PaymentHealthChecker(service).check_health()
                    output['health'] = health
                except Exception as e:
                    output['health'] = {
                        'error': str(e),
                        'available': False,
                    }
            
            self.stdout.write(json_module.dumps(output, indent=2))
            return
        
        # Text output
        self.stdout.write(self.style.SUCCESS('\n=== Payment Service Configuration Check ===\n'))
        
        # Configuration status
        if is_valid:
            self.stdout.write(self.style.SUCCESS('✓ Configuration is valid'))
        else:
            self.stdout.write(self.style.ERROR('✗ Configuration is invalid'))
        
        self.stdout.write(f'\nConfigured: {status["is_configured"]}')
        
        # Required settings
        self.stdout.write('\n--- Required Settings ---')
        for setting, status_icon in status['required_settings'].items():
            if status_icon == '✓':
                self.stdout.write(self.style.SUCCESS(f'  {status_icon} {setting}'))
            else:
                self.stdout.write(self.style.ERROR(f'  {status_icon} {setting}'))
                if verbose:
                    value = getattr(settings, setting, None)
                    self.stdout.write(f'    Current value: {value}')
        
        # Optional settings
        if verbose:
            self.stdout.write('\n--- Optional Settings ---')
            for setting, status_icon in status['optional_settings'].items():
                if status_icon == '✓':
                    self.stdout.write(self.style.SUCCESS(f'  {status_icon} {setting}'))
                else:
                    self.stdout.write(self.style.WARNING(f'  {status_icon} {setting}'))
                    value = getattr(settings, setting, None)
                    self.stdout.write(f'    Current value: {value or "(not set)"}')
        
        # Errors
        if errors:
            self.stdout.write(self.style.ERROR('\n--- Errors ---'))
            for error in errors:
                self.stdout.write(self.style.ERROR(f'  ✗ {error}'))
        
        # Warnings
        if warnings:
            self.stdout.write(self.style.WARNING('\n--- Warnings ---'))
            for warning in warnings:
                self.stdout.write(self.style.WARNING(f'  ⚠ {warning}'))
        
        # Health check
        if health_check:
            self.stdout.write('\n--- Health Check ---')
            try:
                service = MercadoPagoService(validate_config=False)
                checker = PaymentHealthChecker(service)
                health = checker.check_health()
                
                if health['configuration_valid']:
                    self.stdout.write(self.style.SUCCESS('  ✓ Configuration valid'))
                else:
                    self.stdout.write(self.style.ERROR('  ✗ Configuration invalid'))
                
                if health['service_available']:
                    self.stdout.write(self.style.SUCCESS('  ✓ Service available'))
                else:
                    self.stdout.write(self.style.ERROR('  ✗ Service unavailable'))
                
                if health['connectivity_ok']:
                    self.stdout.write(self.style.SUCCESS('  ✓ Connectivity OK'))
                else:
                    self.stdout.write(self.style.ERROR('  ✗ Connectivity issues'))
                
                if health.get('errors'):
                    self.stdout.write(self.style.ERROR('\n  Health Check Errors:'))
                    for error in health['errors']:
                        self.stdout.write(self.style.ERROR(f'    - {error}'))
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  ✗ Health check failed: {str(e)}'))
        
        # Summary
        self.stdout.write('\n--- Summary ---')
        if is_valid and status['is_configured']:
            self.stdout.write(self.style.SUCCESS(
                '✓ Payment service is properly configured and ready to use.'
            ))
            if warnings:
                self.stdout.write(self.style.WARNING(
                    '⚠ Some optional settings are missing but not critical.'
                ))
        else:
            self.stdout.write(self.style.ERROR(
                '✗ Payment service is not properly configured.'
            ))
            self.stdout.write('\nTo fix this issue:')
            self.stdout.write('1. Set MERCADOPAGO_ACCESS_TOKEN in your environment variables')
            self.stdout.write('2. For local development, add it to your .env file:')
            self.stdout.write('   MERCADOPAGO_ACCESS_TOKEN=your_token_here')
            self.stdout.write('3. For PythonAnywhere, add it in the Web tab under Environment variables')
            self.stdout.write('4. Restart your application after setting the variable')
            sys.exit(1)
        
        self.stdout.write('')

