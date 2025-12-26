"""
Template tags for additional i18n functionality.
"""

from django import template
from django.utils.translation import gettext, gettext_lazy as _

register = template.Library()


@register.filter(name='translate_category')
def translate_category(value):
    """
    Translate category name using Django's translation system.
    This filter looks up the category name in the translation catalog.
    
    Usage in template:
        {{ category.name|translate_category }}
    """
    if not value:
        return value
    
    # Use Django's gettext to translate the category name
    # This will look up the translation in the .po/.mo files
    translated = gettext(value)
    
    # If translation found (different from original), return it
    # Otherwise return original (fallback)
    return translated

