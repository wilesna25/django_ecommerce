"""
Context processors for the nicecommerce application.
"""

from django.conf import settings
from django.utils import translation


def language_info(request):
    """
    Context processor to add language information to all templates.
    
    This processor makes the following available in all templates:
    - current_language: Current language code (e.g., 'en', 'es')
    - available_languages: List of all available languages with metadata
    - is_rtl: Boolean indicating if current language is right-to-left
    
    Usage in templates:
        {{ current_language }}  # 'en' or 'es'
        {{ available_languages }}  # [{'code': 'en', 'name': 'English', 'active': True}, ...]
    """
    language_code = translation.get_language()
    languages_dict = dict(settings.LANGUAGES)
    
    available_languages = [
        {
            'code': code,
            'name': name,
            'active': code == language_code,
            'native_name': {
                'en': 'English',
                'es': 'Español',
            }.get(code, name)
        }
        for code, name in settings.LANGUAGES
    ]
    
    return {
        'current_language': language_code,
        'available_languages': available_languages,
        'is_rtl': language_code in ['ar', 'he', 'fa'],  # Right-to-left languages
        'LANGUAGES': settings.LANGUAGES,  # Raw LANGUAGES setting
    }

