"""Tables with no yard manager, read for one yard (wave 1, step 4).

The yard manager (organisations/managers.py) filters the yard models. Some
tables that a yard reads have no yard manager:

- the history tables (django-simple-history: ``Horse.history``). Each one
  copies the ``organisation`` key of its model, but its manager is
  simple-history's own. ``horse.history.all()`` is for one row, which the
  yard manager found: it needs nothing. A list across rows (the audit log)
  does;
- ``AuditEvent`` and ``FailedTask`` (registry group ``platform_with_yard``):
  a row can have no yard;
- the history of ``UserRole``, which has no yard key: a role assignment
  is for a person, so it is read for the yard's members.

``for_current_yard(queryset)`` adds the right condition. Like the yard
manager, it reads the yard when the query runs. A row with no yard
(``organisation`` empty) is not for any yard: only the platform sees it.
"""

from django.db.models import F

from . import registry
from .managers import CurrentOrganisation
from .people import MemberOfCurrentOrganisation


def for_current_yard(queryset):
    """``queryset`` with only the current yard's rows (see the module text)."""
    model = queryset.model
    names = {field.name for field in model._meta.concrete_fields}
    if registry.KEY_FIELD in names:
        return queryset.filter(CurrentOrganisation())
    if 'user' in names:
        return queryset.filter(MemberOfCurrentOrganisation(F('user')))
    raise ValueError(f'{model._meta.label} has no yard key and no person: it is not for one yard.')
