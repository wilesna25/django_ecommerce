"""
Management command to set up COP (Colombian Pesos) as the base currency.
"""

from django.core.management.base import BaseCommand
from financial_control.models import Currency
from decimal import Decimal


class Command(BaseCommand):
    help = 'Set up COP (Colombian Pesos) as the base currency for the project'

    def handle(self, *args, **options):
        # Remove any existing base currency
        Currency.objects.filter(is_base=True).update(is_base=False)
        
        # Create or update COP as base currency
        cop_currency, created = Currency.objects.get_or_create(
            code='COP',
            defaults={
                'name': 'Colombian Peso',
                'symbol': '$',
                'exchange_rate': Decimal('1.000000'),
                'is_base': True,
                'is_active': True
            }
        )
        
        if not created:
            # Update existing COP currency
            cop_currency.name = 'Colombian Peso'
            cop_currency.symbol = '$'
            cop_currency.exchange_rate = Decimal('1.000000')
            cop_currency.is_base = True
            cop_currency.is_active = True
            cop_currency.save()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully set up COP (Colombian Peso) as the base currency. '
                f'Currency ID: {cop_currency.id}'
            )
        )
        
        # Optionally create other common currencies with exchange rates to COP
        other_currencies = [
            {
                'code': 'USD',
                'name': 'US Dollar',
                'symbol': 'US$',
                'exchange_rate': Decimal('0.000240'),  # Example: 1 USD ≈ 4167 COP (approximate)
            },
            {
                'code': 'EUR',
                'name': 'Euro',
                'symbol': '€',
                'exchange_rate': Decimal('0.000220'),  # Example: 1 EUR ≈ 4545 COP (approximate)
            },
        ]
        
        for curr_data in other_currencies:
            currency, created = Currency.objects.get_or_create(
                code=curr_data['code'],
                defaults={
                    'name': curr_data['name'],
                    'symbol': curr_data['symbol'],
                    'exchange_rate': curr_data['exchange_rate'],
                    'is_base': False,
                    'is_active': True
                }
            )
            
            if not created:
                currency.exchange_rate = curr_data['exchange_rate']
                currency.is_active = True
                currency.save()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Updated {currency.code} with exchange rate: '
                    f'1 {currency.code} = {currency.exchange_rate} COP'
                )
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                '\nNote: Exchange rates are approximate examples. '
                'Please update them with current market rates.'
            )
        )

