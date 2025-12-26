"""
Management command to extract translatable strings and prepare translation files.

Usage:
    python manage.py extract_translations
    python manage.py extract_translations --language es
"""

from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.conf import settings
import os


class Command(BaseCommand):
    help = 'Extract translatable strings for all configured languages'

    def add_arguments(self, parser):
        parser.add_argument(
            '--language',
            type=str,
            help='Extract translations for a specific language (e.g., es)',
        )
        parser.add_argument(
            '--compile',
            action='store_true',
            help='Also compile messages after extraction',
        )

    def handle(self, *args, **options):
        """Extract translatable strings for configured languages."""
        languages = dict(settings.LANGUAGES)
        
        if options['language']:
            lang_code = options['language']
            if lang_code not in languages:
                self.stdout.write(
                    self.style.ERROR(
                        f'Language "{lang_code}" is not in LANGUAGES setting. '
                        f'Available languages: {", ".join(languages.keys())}'
                    )
                )
                return
            languages = {lang_code: languages[lang_code]}
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Extracting translatable strings for: {", ".join(languages.keys())}'
            )
        )
        
        for lang_code, lang_name in languages.items():
            self.stdout.write(f'\nProcessing {lang_name} ({lang_code})...')
            
            try:
                call_command('makemessages', '-l', lang_code, verbosity=1)
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Successfully extracted messages for {lang_name}'
                    )
                )
                self.stdout.write(
                    self.style.WARNING(
                        f'  → Edit locale/{lang_code}/LC_MESSAGES/django.po '
                        f'to add translations'
                    )
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Error extracting messages: {e}')
                )
        
        if options['compile']:
            self.stdout.write('\nCompiling messages...')
            try:
                call_command('compilemessages', verbosity=1)
                self.stdout.write(
                    self.style.SUCCESS('✓ Messages compiled successfully')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Error compiling messages: {e}')
                )
        else:
            self.stdout.write(
                self.style.WARNING(
                    '\nAfter editing .po files, run: python manage.py compilemessages'
                )
            )

