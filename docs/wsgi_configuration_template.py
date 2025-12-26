"""
WSGI Configuration Template for PythonAnywhere

This file serves as a template for the WSGI configuration on PythonAnywhere.
Copy this content to your PythonAnywhere WSGI file:
/var/www/yourusername_pythonanywhere_com_wsgi.py

Instructions:
1. Replace 'yourusername' with your actual PythonAnywhere username
2. Replace 'django_nicecommerce' with your actual project directory name if different
3. Go to Web tab → Click "WSGI configuration file"
4. Replace the entire content with the updated version below
"""

import os
import sys

# Add your project directory to the path
# Replace 'yourusername' with your PythonAnywhere username
# Replace 'django_nicecommerce' with your project directory name if different
path = '/home/yourusername/django_nicecommerce'
if path not in sys.path:
    sys.path.insert(0, path)

# Set the Django settings module
os.environ['DJANGO_SETTINGS_MODULE'] = 'nicecommerce.settings.production'

# Activate virtual environment
# Replace 'yourusername' with your PythonAnywhere username
# Replace 'django_nicecommerce' with your project directory name if different
activate_this = '/home/yourusername/django_nicecommerce/venv/bin/activate_this.py'
with open(activate_this) as file_:
    exec(file_.read(), dict(__file__=activate_this))

# Import Django WSGI application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()

