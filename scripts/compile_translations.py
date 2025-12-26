"""
Compile Django .po translation files to .mo format using pure Python.
This script doesn't require gettext tools to be installed.

Usage:
    python scripts/compile_translations.py
    python scripts/compile_translations.py --language es
"""

import os
import sys
import argparse
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

try:
    from django.core.management import call_command
    from django.conf import settings
    
    # Configure Django settings
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nicecommerce.settings.development')
    
    # Try to use Django's compilemessages, but if it fails, use pure Python approach
    def compile_with_django(lang_code):
        """Try to compile using Django's built-in method."""
        try:
            call_command('compilemessages', '-l', lang_code, verbosity=1)
            return True
        except Exception as e:
            print(f"Django compilemessages failed: {e}")
            return False
    
    def compile_with_python(lang_code):
        """Compile .po to .mo using Python's gettext module."""
        from babel.messages import catalog, mofile
        
        po_file = BASE_DIR / 'locale' / lang_code / 'LC_MESSAGES' / 'django.po'
        mo_file = BASE_DIR / 'locale' / lang_code / 'LC_MESSAGES' / 'django.mo'
        
        if not po_file.exists():
            print(f"Error: {po_file} does not exist")
            return False
        
        try:
            # Read .po file
            with open(po_file, 'rb') as f:
                cat = catalog.read_po(f)
            
            # Write .mo file
            with open(mo_file, 'wb') as f:
                mofile.write_mo(f, cat)
            
            print(f"✓ Compiled {po_file.name} → {mo_file.name}")
            return True
        except ImportError:
            # If babel is not available, try alternative method
            return compile_with_python_alt(lang_code)
        except Exception as e:
            print(f"Error compiling {lang_code}: {e}")
            return False
    
    def compile_with_python_alt(lang_code):
        """Alternative compilation using gettext module (if available)."""
        import gettext
        
        po_file = BASE_DIR / 'locale' / lang_code / 'LC_MESSAGES' / 'django.po'
        mo_file = BASE_DIR / 'locale' / lang_code / 'LC_MESSAGES' / 'django.mo'
        
        if not po_file.exists():
            print(f"Error: {po_file} does not exist")
            return False
        
        try:
            # Use polib if available (more reliable)
            try:
                import polib
                
                # Read .po file
                po = polib.pofile(str(po_file))
                
                # Save as .mo file
                po.save_as_mofile(str(mo_file))
                
                print(f"✓ Compiled {po_file.name} → {mo_file.name} (using polib)")
                return True
            except ImportError:
                pass
            
            # Fallback: Use subprocess to call msgfmt if available
            import subprocess
            try:
                result = subprocess.run(
                    ['msgfmt', '-o', str(mo_file), str(po_file)],
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0:
                    print(f"✓ Compiled {po_file.name} → {mo_file.name} (using msgfmt)")
                    return True
            except FileNotFoundError:
                pass
            
            print("Error: No suitable method found to compile translations.")
            print("Please install one of:")
            print("  - Babel: pip install Babel")
            print("  - polib: pip install polib")
            print("  - Or install gettext tools")
            return False
            
        except Exception as e:
            print(f"Error: {e}")
            return False

    if __name__ == '__main__':
        parser = argparse.ArgumentParser(description='Compile Django translation files')
        parser.add_argument('--language', '-l', type=str, help='Language code (e.g., es)')
        args = parser.parse_args()
        
        # Get languages from settings or use provided
        try:
            if args.language:
                languages = [args.language]
            else:
                languages = [code for code, _ in settings.LANGUAGES]
        except:
            languages = ['es', 'en'] if not args.language else [args.language]
        
        success_count = 0
        for lang_code in languages:
            print(f"\nCompiling translations for {lang_code}...")
            
            # Try Django method first
            if compile_with_django(lang_code):
                success_count += 1
            # Then try Python methods
            elif compile_with_python(lang_code):
                success_count += 1
            else:
                print(f"✗ Failed to compile {lang_code}")
        
        if success_count == len(languages):
            print(f"\n✓ Successfully compiled {success_count} language(s)")
            print("\nNext step: Restart your Django server for translations to take effect!")
        else:
            print(f"\n⚠ Compiled {success_count}/{len(languages)} language(s)")
            sys.exit(1)

except ImportError as e:
    print(f"Error: Could not import Django. Make sure you're in a virtual environment.")
    print(f"Error details: {e}")
    sys.exit(1)

