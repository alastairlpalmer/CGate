"""The yard manager: every query on a yard model is for the current yard.

Multi-tenancy wave 0, step 3 (docs/MULTI_TENANCY_PLAN.md, section 2.2,
part 4). Each yard model (organisations/registry.py, groups ``yard_data``
and ``yard_settings``) uses a manager with ``OrgScopedManagerMixin``:

    objects = OrgScopedManager()
    objects = OrgScopedManager.from_queryset(HorseQuerySet)()   # with its own methods

With a current organisation (organisations.context: the request's yard),
the manager adds ``organisation_id = <current>`` to the query. Related
managers (``horse.placements``) and the Django admin use it too.

With no current organisation (a Celery task, a command, a form's list of
choices built when Python imports the module), ``settings.ORGANISATION_SCOPE``
decides:

- ``warn`` (wave 0, production): the query is not filtered, and the first
  such query from each place in the code is logged (logger
  ``organisations.scope``). These lines are the work list for waves 1 and 2.
- ``quiet`` (the tests): the same, with no log.
- ``strict`` (wave 3): the query is refused with ``OrganisationNotSet``.
  The manager then fails closed: it never returns every yard's rows.

What the manager cannot do on its own (wave 1 checks each one):

- A join from another model (``filter(placements__rate=...)``,
  ``Sum('extra_charges__amount')``) does not go through this manager.
- A foreign key read (``placement.horse``) and ``save()`` use the plain
  base manager. Wave 1 adds the save guard (section 2.2, part 6).
- A queryset made with no current organisation stays unfiltered when it is
  used later: for example ``ModelChoiceField(queryset=Horse.objects.all())``
  at class level. The ``warn`` log names these places.
"""

import logging
import sys
from pathlib import Path

from django.conf import settings
from django.db import models

from .context import current_organisation_id

logger = logging.getLogger('organisations.scope')

SCOPE_MODES = ('warn', 'quiet', 'strict')

# Each place in the code (model, file, line) logged once in each process.
_logged_call_sites = set()


class OrganisationNotSet(RuntimeError):
    """A query on yard data with no current organisation (``strict`` mode)."""


def call_site():
    """'path/to/file.py:123' of the first project code that led to the query,
    or '' if there is none. Skips Django and other installed packages, and
    the code of a manager (this module, core/softdelete.py)."""
    base = str(settings.BASE_DIR)
    frame = sys._getframe(1)
    while frame is not None:
        filename = frame.f_code.co_filename
        if (
            filename.startswith(base)
            and filename != __file__
            and 'site-packages' not in filename
            and not isinstance(frame.f_locals.get('self'), models.Manager)
        ):
            return f'{Path(filename).relative_to(base)}:{frame.f_lineno}'
        frame = frame.f_back
    return ''


def logged_call_sites():
    """The (model, place) pairs this process has logged."""
    return frozenset(_logged_call_sites)


def _no_current_organisation(model):
    mode = settings.ORGANISATION_SCOPE
    label = model._meta.label
    if mode == 'strict':
        raise OrganisationNotSet(
            f'A query on {label} with no current organisation. Run it inside '
            'organisations.context.organisation_context(<organisation>).'
        )
    if mode == 'warn':
        site = call_site()
        if (label, site) not in _logged_call_sites:
            _logged_call_sites.add((label, site))
            logger.warning(
                'No current organisation: a query on %s at %s is not filtered by yard. '
                'Wave 3 refuses it (organisations/managers.py).',
                label, site or 'an unknown place',
            )


def scope_to_current_organisation(queryset):
    """``queryset`` filtered by the current organisation (see the module text)."""
    organisation_id = current_organisation_id()
    if organisation_id is None:
        _no_current_organisation(queryset.model)
        return queryset
    return queryset.filter(organisation_id=organisation_id)


class OrgScopedManagerMixin:
    """Put it first in a manager's bases: ``class M(OrgScopedManagerMixin, X)``."""

    def get_queryset(self):
        return scope_to_current_organisation(super().get_queryset())


class OrgScopedManager(OrgScopedManagerMixin, models.Manager):
    """The yard manager. ``OrgScopedManager.from_queryset(Q)()`` keeps Q's methods."""
