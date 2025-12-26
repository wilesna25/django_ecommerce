"""
Simple script to compile .po files to .mo using polib (pure Python).
Install polib first: pip install polib
"""

import sys
from pathlib import Path

try:
    import polib
except ImportError:
    print("Error: polib is not installed.")
    print("Install it with: pip install polib")
    sys.exit(1)

BASE_DIR = Path(__file__).resolve().parent.parent

def compile_translation(lang_code):
    """Compile .po file to .mo file for a given language."""
    po_file = BASE_DIR / 'locale' / lang_code / 'LC_MESSAGES' / 'django.po'
    mo_file = BASE_DIR / 'locale' / lang_code / 'LC_MESSAGES' / 'django.mo'
    
    if not po_file.exists():
        print(f"Error: {po_file} does not exist")
        return False
    
    try:
        # Read .po file
        po = polib.pofile(str(po_file))
        
        # Save as .mo file
        po.save_as_mofile(str(mo_file))
        
        print(f"✓ Compiled {po_file.name} → {mo_file.name}")
        return True
    except Exception as e:
        print(f"Error compiling {lang_code}: {e}")
        return False

if __name__ == '__main__':
    # Compile Spanish translations
    print("Compiling Spanish translations...")
    if compile_translation('es'):
        print("\n✓ Success! Translations compiled successfully.")
        print("Next step: Restart your Django server for translations to take effect!")
    else:
        print("\n✗ Failed to compile translations")
        sys.exit(1)

