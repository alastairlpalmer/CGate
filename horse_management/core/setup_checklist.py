"""The setup checklist of a new yard, on the dashboard (plan, section 5.1).

The steps of a yard that is new to EquiTab, each with a done flag. The
checks are counts of the yard's rows: there is no new model. Only a person
who can change Settings sees it (an Administrator, and support in support
login). It shows while the yard is in its trial, and goes away when each
step is done, or when they hide it. A yard that is already active (the
yards of before the platform) never sees it.
"""

from django.urls import reverse


def steps(request):
    """The steps, or None when the list is not shown."""
    from organisations.models import Organisation

    from .models import BusinessSettings
    from .permissions import LEVEL_FULL, has_feature_access

    # The middleware keeps the request's yard (organisations/middleware.py):
    # no query for a yard that is not in its trial.
    organisation = getattr(request, 'organisation', None)
    if organisation is None or organisation.status != Organisation.Status.TRIAL:
        return None
    if not has_feature_access(request.user, 'settings', LEVEL_FULL):
        return None
    business = BusinessSettings.get_settings()
    if business.setup_checklist_hidden:
        return None
    result = yard_steps(organisation, business)
    if all(step['done'] for step in result):
        return None
    return result


def yard_steps(organisation, business=None):
    """Each step of ``organisation``, done or not, with no access check.

    Run with the yard current (``organisation_context``). Also for the
    platform's view of a yard (organisations/overview.py).
    """
    from organisations.models import Membership

    from .models import BusinessSettings, Horse, Location, Owner, Placement, RateType

    if business is None:
        business = BusinessSettings.get_settings()
    settings_url = reverse('app_settings')
    result = [
        {'key': 'business', 'label': 'Add your business details: address, email, VAT',
         'done': bool(business.address and business.email),
         'url': f'{settings_url}#business', 'action': 'Open Settings'},
        {'key': 'locations', 'label': 'Add your sites, fields and barns',
         'done': Location.objects.exists(), 'url': reverse('location_create'), 'action': 'Add a place'},
        {'key': 'rates', 'label': 'Add your livery rates',
         'done': RateType.objects.exists(), 'url': reverse('rate_type_create'), 'action': 'Add a rate'},
        {'key': 'owners', 'label': 'Add the owners',
         'done': Owner.objects.exists(), 'url': reverse('owner_create'), 'action': 'Add an owner'},
        {'key': 'horses', 'label': 'Add the horses',
         'done': Horse.objects.exists(), 'url': reverse('horse_create'), 'action': 'Add a horse'},
        {'key': 'placements', 'label': 'Put each horse in its place, with its rate',
         'done': Placement.objects.filter(end_date__isnull=True).exists(),
         'url': reverse('horse_list'), 'action': 'Open Horses'},
        {'key': 'xero', 'label': 'Connect Xero (if you use it)',
         'done': _xero_connected(), 'url': reverse('xero_settings'), 'action': 'Open Xero'},
        {'key': 'staff', 'label': 'Invite your staff',
         'done': Membership.objects.filter(organisation_id=organisation.pk).count() > 1,
         'url': reverse('user_create'), 'action': 'Add a user'},
    ]
    return result


def _xero_connected():
    from xero_integration.models import XeroConnection

    return XeroConnection.objects.filter(is_active=True).exists()
