"""Moving from Yardman: where "Import from Yardman" shows, and when it goes.

A yard that is moving to EquiTab sees the import where it looks first: a card
on the dashboard, an item in the Horses page's Add menu, a button on the
Owners page. A yard that has moved, or that never used Yardman, does not:
the page stays in Settings, Data.

The stages (Administrators only):

- ``start``: no import yet, and the yard is new (in its trial, or no horses
  yet). An established yard that never used Yardman never sees it.
- ``finish``: an import was made in the last ``FINISH_DAYS`` days. The card
  lists what is left to do, and has the button "Finish".
- Nothing: an Administrator pressed "Finish" (or "We do not use Yardman"),
  or the last import is older than ``FINISH_DAYS`` days.

``BusinessSettings.yardman_switch`` keeps the Administrator's choice: ''
(the rules above), ``SHOWN`` (Settings, "Show": the rules of age and of a
new yard do not hide it) or ``DONE`` (hidden).
"""

from datetime import timedelta

from django.utils import timezone

FINISH_DAYS = 60
START = 'start'
FINISH = 'finish'
SHOWN = 'shown'
DONE = 'done'


def state(request):
    """The Yardman stage of the yard for this person, or None. Kept on the
    request: a page asks more than one time."""
    cached = getattr(request, '_cgate_yardman_switch', False)
    if cached is not False:
        return cached
    result = _state(request)
    request._cgate_yardman_switch = result
    return result


def _state(request):
    from django.db.models import Exists, OuterRef, Subquery

    from organisations.fields import yard_or_default_id
    from organisations.models import Organisation

    from . import mfa
    from .models import BusinessSettings, Horse, Owner, YardmanImport

    user = getattr(request, 'user', None)
    if not mfa.is_administrator(user):
        return None
    # One query for the usual case: the choice, the last import, and
    # whether the yard has a horse (the pages that ask have a query limit).
    imports = YardmanImport.objects.filter(status=YardmanImport.Status.IMPORTED).order_by('-imported_at')
    row = (
        BusinessSettings._default_manager.filter(organisation_id=yard_or_default_id())
        .annotate(
            last_import=Subquery(imports.values('pk')[:1]),
            has_horse=Exists(Horse.objects.filter(organisation_id=OuterRef('organisation_id'))),
        )
        .values('yardman_switch', 'last_import', 'has_horse')
        .first()
    ) or {'yardman_switch': '', 'last_import': imports.values_list('pk', flat=True).first(),
          'has_horse': Horse.objects.exists()}
    choice = row['yardman_switch']
    if choice == DONE:
        return None
    last = YardmanImport.objects.get(pk=row['last_import']) if row['last_import'] else None
    if last is not None and timezone.now() - last.imported_at > timedelta(days=FINISH_DAYS):
        if choice != SHOWN:
            return None
        last = None
    if last is not None:
        return {
            'stage': FINISH,
            'batch': last,
            'horses': Horse.objects.filter(pk__in=last.made.get('horses', [])).count(),
            'to_check': len(last.made.get('to_check', [])),
            'owners_without_email': (
                Owner.objects.filter(pk__in=last.made.get('owners', []), email='').count()
            ),
            'ends': (last.imported_at + timedelta(days=FINISH_DAYS)).date(),
        }
    organisation = getattr(request, 'organisation', None)
    in_trial = organisation is not None and organisation.status == Organisation.Status.TRIAL
    if choice == SHOWN or in_trial or not row['has_horse']:
        return {'stage': START}
    return None


def choose(choice):
    """DONE: the yard has moved, hide the import everywhere but Settings.
    SHOWN: show it again."""
    from .models import BusinessSettings

    business = BusinessSettings.get_settings()
    business.yardman_switch = choice
    business.save(update_fields=['yardman_switch'])


def is_hidden():
    """For Settings: True when an Administrator chose to hide it."""
    from .models import BusinessSettings

    return BusinessSettings.get_settings().yardman_switch == DONE
