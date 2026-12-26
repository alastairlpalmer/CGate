"""Public legal pages. No sign-in is needed: app stores and Google's
sign-in review need a privacy policy link that anyone can open."""

from django.conf import settings
from django.shortcuts import render
from django.views.decorators.http import require_GET

from core import passport_scan
from core.models import BusinessSettings

# Change this date each time the policy text changes.
PRIVACY_LAST_UPDATED = '26 December 2026'


@require_GET
def privacy_policy(request):
    """A signed-in person sees their own yard as the data controller.

    A visitor with no yard (an owner from an email, an app store
    reviewer) sees the platform text: each yard is the controller of its
    own data. Before, such a visitor saw organisation 1's name, address
    and email as the controller of every yard's data.
    """
    from organisations.context import current_organisation_id

    business = BusinessSettings.get_settings() if current_organisation_id() else None
    return render(request, 'core/privacy.html', {
        # Who reads passport photos: named only when the server can send them.
        'passport_reader': passport_scan.company(),
        'business': business,
        'support_email': settings.PLATFORM_SUPPORT_EMAIL,
        'last_updated': PRIVACY_LAST_UPDATED,
    })
