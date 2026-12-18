"""Support login: EquiTab staff open a yard to help it (plan, section 5.4).

- Only a superuser (EquiTab staff, with two-step sign-in) can start it.
- Each use needs a reason, and lasts at most 60 minutes.
- The yard's audit log shows when support opened and closed the yard,
  who it was and why. Each change support makes has their name, as any
  change has.
- Support sees the yard as its Administrator, but the money records
  (invoices, costs, charges, Xero) are view only, and the finance pages
  are hidden: support never changes money records (section 5.4).
- A banner shows on each page while it lasts.

It is kept in the person's session, not as a membership: when it ends,
nothing is left that gives access to the yard.
"""

from datetime import datetime, timedelta

from django.utils import timezone

SESSION_KEY = 'cgate_support'
MAX_MINUTES = 60
MIN_REASON_LENGTH = 10


def support_access():
    """The access of support: the Administrator's, money records view only."""
    from core.features import FEATURES, LEVEL_FULL, LEVEL_HIDDEN, LEVEL_VIEW

    access = {}
    for feature in FEATURES:
        if feature['group'] != 'Finance':
            access[feature['key']] = LEVEL_FULL
        else:
            access[feature['key']] = LEVEL_VIEW if feature['supports_view'] else LEVEL_HIDDEN
    return access


def can_give_support(user):
    return bool(getattr(user, 'is_authenticated', False) and user.is_active and user.is_superuser)


def _yard_label(organisation):
    return f'{organisation.name} (yard {organisation.pk})'


def start(request, organisation, reason, minutes):
    """Open ``organisation`` for support for ``minutes`` (at most 60)."""
    from core import audit
    from core.models import AuditEvent

    from .context import organisation_context

    if not can_give_support(request.user):
        raise PermissionError('Only EquiTab staff can use support login.')
    reason = (reason or '').strip()
    if len(reason) < MIN_REASON_LENGTH:
        raise ValueError(f'Give a reason of at least {MIN_REASON_LENGTH} characters.')
    minutes = max(1, min(int(minutes), MAX_MINUTES))
    if active(request) is not None:
        end(request, why='Another yard was opened.')
    until = timezone.now() + timedelta(minutes=minutes)
    request.session[SESSION_KEY] = {
        'user_id': request.user.pk,
        'organisation_id': organisation.pk,
        'until': until.isoformat(),
        'reason': reason[:300],
    }
    with organisation_context(organisation):
        audit.record(
            AuditEvent.Action.SUPPORT_STARTED, request=request,
            detail=f'For {minutes} minutes. Reason: {reason}',
        )


def active(request):
    """The support session of this request, or None. A session that has
    run out, or that is not this person's, is ended here."""
    session = getattr(request, 'session', None)
    data = session.get(SESSION_KEY) if session is not None else None
    if not data:
        return None
    user = getattr(request, 'user', None)
    try:
        until = datetime.fromisoformat(data['until'])
        mine = can_give_support(user) and data['user_id'] == user.pk
    except (KeyError, TypeError, ValueError):
        mine, until = False, None
    if not mine:
        session.pop(SESSION_KEY, None)
        return None
    if until <= timezone.now():
        end(request, why='The time ran out.')
        return None
    return data


def end(request, *, why='Closed by support.'):
    """Close the support session (if any), and record it in that yard."""
    from core import audit
    from core.models import AuditEvent

    from .context import organisation_context

    data = request.session.pop(SESSION_KEY, None)
    if not data or 'organisation_id' not in data:
        return False
    with organisation_context(data['organisation_id']):
        audit.record(AuditEvent.Action.SUPPORT_ENDED, request=request, detail=why)
    return True


def use_support(request, data):
    """Make the support yard current for this request, with support's
    access. Returns its id."""
    from core.models import Role
    from core.permissions import remember_access

    from .context import organisation_context
    from .models import Organisation

    organisation_id = data['organisation_id']
    organisation = Organisation.objects.filter(pk=organisation_id).first()
    if organisation is None:
        request.session.pop(SESSION_KEY, None)
        return None
    # Read in that yard: row-level security (organisations/rls.py) shows
    # a yard's roles only in that yard, or with all yards current.
    with organisation_context(organisation_id):
        administrator = (
            Role._base_manager.filter(organisation_id=organisation_id, is_system=True)
            .order_by('pk').first()
        )
    remember_access(request.user, organisation_id, support_access(), 'EquiTab support', administrator)
    request.organisation = organisation
    request._cgate_support = {
        'yard': organisation.name,
        'until': datetime.fromisoformat(data['until']),
        'reason': data['reason'],
    }
    return organisation_id
