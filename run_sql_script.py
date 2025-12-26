"""
Execute SQL script using Django's database connection.

This script reads populate_test_data.sql and executes it using Django's
database connection, which works regardless of whether mysql is in PATH.

Usage:
    python run_sql_script.py
"""

import os
import sys
import django
from pathlib import Path

# Setup Django
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nicecommerce.settings.development')
django.setup()

from django.db import connection
from django.db.utils import IntegrityError


def execute_sql_file(file_path):
    """Execute SQL statements from a file using MySQL's multi-statement support."""
    print(f"Reading SQL file: {file_path}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    # Remove commented DELETE statements
    lines = sql_content.split('\n')
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        # Skip DELETE statements (even if commented)
        if stripped.upper().startswith('DELETE'):
            continue
        # Skip full-line comments
        if stripped.startswith('--') and not any(c in stripped for c in ['INSERT', 'VALUES', 'SELECT']):
            continue
        cleaned_lines.append(line)
    
    sql_content = '\n'.join(cleaned_lines)
    
    # Use MySQL's ability to execute multiple statements
    # Split by semicolon that's not inside quotes, but preserve multi-row INSERTs
    print(f"\nExecuting SQL statements...\n")
    
    with connection.cursor() as cursor:
        # MySQL allows multiple statements if we enable it
        # Execute the entire content, letting MySQL handle it
        try:
            # Split into individual statements more carefully
            statements = []
            current = []
            in_string = False
            quote_char = None
            paren_depth = 0
            
            i = 0
            while i < len(sql_content):
                char = sql_content[i]
                next_char = sql_content[i+1] if i+1 < len(sql_content) else ''
                
                # Track string boundaries
                if char in ("'", '"') and (i == 0 or sql_content[i-1] != '\\'):
                    if not in_string:
                        in_string = True
                        quote_char = char
                    elif char == quote_char:
                        in_string = False
                        quote_char = None
                
                # Track parentheses depth (for subqueries and JSON)
                if not in_string:
                    if char == '(':
                        paren_depth += 1
                    elif char == ')':
                        paren_depth -= 1
                
                current.append(char)
                
                # End of statement: semicolon outside string and at base paren level
                if char == ';' and not in_string and paren_depth == 0:
                    statement = ''.join(current).strip()
                    if statement and not statement.upper().startswith('DELETE'):
                        statements.append(statement)
                    current = []
                
                i += 1
            
            # Execute each statement
            executed = 0
            skipped = 0
            errors = 0
            
            for i, statement in enumerate(statements, 1):
                try:
                    cursor.execute(statement)
                    executed += 1
                    if executed % 3 == 0:
                        print(f"  Executed {executed} statements...")
                except IntegrityError as e:
                    # Duplicate entry - data already exists
                    skipped += 1
                    if skipped <= 2:
                        print(f"  ⚠️  Statement {i}: Data already exists, skipping...")
                except Exception as e:
                    errors += 1
                    error_msg = str(e)
                    print(f"\n❌ Error executing statement {i}:")
                    print(f"   {error_msg[:200]}")
                    if errors <= 2:
                        # Show a preview
                        preview = statement.replace('\n', ' ')[:150]
                        print(f"   Preview: {preview}...")
            
            print(f"\n✅ Successfully executed {executed} SQL statements!")
            if skipped > 0:
                print(f"ℹ️  Skipped {skipped} statement(s) (data already exists)")
            if errors > 0:
                print(f"❌ {errors} statement(s) had errors")
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("   Try using MySQL command line directly:")
            print("   Get-Content populate_test_data.sql | mysql -u nicecommerce -pnicecommerce nicecommerce")


if __name__ == '__main__':
    sql_file = BASE_DIR / 'populate_test_data.sql'
    
    if not sql_file.exists():
        print(f"❌ Error: {sql_file} not found!")
        sys.exit(1)
    
    try:
        execute_sql_file(sql_file)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

