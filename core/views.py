"""
Core views for the nicecommerce application.
"""

from django.shortcuts import redirect
from django.utils import translation
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.http import JsonResponse, Http404
from django.views.decorators.http import require_POST


@require_POST
def set_language(request):
    """
    Set the user's language preference.
    
    This view processes language change requests. It validates the language code,
    activates it for the current session, and redirects back to the referring page.
    
    Best Practices:
    - Uses POST method to prevent CSRF attacks via GET requests
    - Validates language code against LANGUAGES setting
    - Preserves the user's current page after language change
    - Sets language in session for persistence
    
    Returns:
        HttpResponseRedirect: Redirects to the referring page or homepage
        JsonResponse: If request is AJAX, returns JSON success response
    """
    language_code = request.POST.get('language')
    
    # Validate language code
    if language_code and language_code in dict(settings.LANGUAGES):
        # Activate language for this session
        translation.activate(language_code)
        # Store language preference in session (using the same key as LocaleMiddleware)
        request.session[getattr(settings, 'LANGUAGE_COOKIE_NAME', 'django_language')] = language_code
        
        # Set response language
        response_language = language_code
    else:
        # Invalid language code, use default
        language_code = settings.LANGUAGE_CODE
        response_language = language_code
    
    # For AJAX requests, return JSON response
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'language': language_code,
            'message': _('Language changed successfully')
        })
    
    # Get redirect URL (next parameter or referer or homepage)
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER', '/')
    
    # Prevent redirect to external sites
    if not next_url.startswith('/'):
        next_url = '/'
    
    # Create redirect response
    response = redirect(next_url)
    
    # Set language cookie (optional, for client-side language preference)
    response.set_cookie(
        getattr(settings, 'LANGUAGE_COOKIE_NAME', 'django_language'),
        language_code,
        max_age=getattr(settings, 'LANGUAGE_COOKIE_AGE', 60 * 60 * 24 * 365),
        path=getattr(settings, 'LANGUAGE_COOKIE_PATH', '/'),
        domain=getattr(settings, 'LANGUAGE_COOKIE_DOMAIN', None),
        samesite=getattr(settings, 'LANGUAGE_COOKIE_SAMESITE', 'Lax'),
        secure=getattr(settings, 'LANGUAGE_COOKIE_SECURE', False),
    )
    
    return response


def get_current_language(request):
    """
    Get the current language for the request.
    
    This is a utility function that can be used in views or context processors
    to determine the current language.
    
    Returns:
        str: Language code (e.g., 'en', 'es')
    """
    return translation.get_language()


def get_language_info(request):
    """
    Get detailed language information for the current request.
    
    Returns:
        dict: Dictionary containing language code, name, and direction
    """
    language_code = translation.get_language()
    languages_dict = dict(settings.LANGUAGES)
    
    return {
        'code': language_code,
        'name': languages_dict.get(language_code, language_code),
        'direction': 'rtl' if language_code in ['ar', 'he', 'fa'] else 'ltr',
        'available_languages': [
            {
                'code': code,
                'name': name,
                'active': code == language_code
            }
            for code, name in settings.LANGUAGES
        ]
    }

