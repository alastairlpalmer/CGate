"""The yard manager: every query on a yard model is for the current yard.

Multi-tenancy (docs/MULTI_TENANCY_PLAN.md, section 2.2, part 4). Each yard
model (organisations/registry.py, groups ``yard_data`` and
``yard_settings``) uses a manager with ``OrgScopedManagerMixin``:

    objects = OrgScopedManager()
    objects = OrgScopedManager.from_queryset(HorseQuerySet)()   # with its own methods

The manager adds one condition to each query: ``CurrentOrganisation``.
The condition reads the current organisation (organisations.context: the
request's yard) **when the query runs**, not when Python makes the
queryset (wave 1, step 1). So a list that Python makes when it imports a
module, for example a form's

    horse = forms.ModelChoiceField(queryset=Horse.objects.filter(is_active=True))

shows only the yard of the request that uses the form. Related managers
(``horse.placements``) and the Django admin use the manager too.

The other side: a queryset must run while its yard is current. A query
that runs after ``organisation_context`` ends, for example in the body of
a streaming response, has no yard. The middleware keeps the yard current
for a streaming response's body (organisations/middleware.py).

With no current organisation when the query runs (a Celery task, a
command), ``settings.ORGANISATION_SCOPE`` decides:

- ``warn`` (production in waves 0 to 2): the query is not filtered, and
  the first such query from each place in the code is logged (logger
  ``organisations.scope``). These lines are the work list for wave 2.
- ``quiet`` (the tests): the same, with no log.
- ``strict`` (wave 3): the query is refused with ``OrganisationNotSet``.
  The manager then fails closed: it never returns every yard's rows.

What the manager cannot do on its own:

- A join from another model (``filter(placements__rate=...)``,
  ``Sum('extra_charges__amount')``) does not go through this manager. The
  rows it joins belong to a row of the current yard, and the save guard
  (organisations/guards.py) keeps a link inside one yard.
- A foreign key read (``placement.horse``) and ``save()`` use the plain
  base manager.
- Raw SQL (``Model.objects.raw()``, ``connection.cursor()``) has no
  condition. It must filter by ``organisation_id`` itself.
"""

import logging
import sys
from pathlib import Path

from django.conf import settings
from django.core.exceptions import FullResultSet
from django.db import models
from django.db.models import F
from django.db.models.lookups import Lookup

from .context import current_organisation_id, reads_all_organisations

logger = logging.getLogger('organisations.scope')

SCOPE_MODES = ('warn', 'quiet', 'strict')

# Each place in the code (model, file, line) logged once in each process.
_logged_call_sites = set()


class OrganisationNotSet(RuntimeError):
    """A query on yard data with no current organisation (``strict`` mode)."""


def call_site(skip=()):
    """'path/to/file.py:123' of the first project code that led to the query,
    or '' if there is none. Skips Django and other installed packages, and
    the code of a manager or a queryset (this module, core/softdelete.py,
    a model's own queryset methods), and the files in ``skip``."""
    base = str(settings.BASE_DIR)
    frame = sys._getframe(1)
    while frame is not None:
        filename = frame.f_code.co_filename
        if (
            filename.startswith(base)
            and filename != __file__
            and filename not in skip
            and 'site-packages' not in filename
            and not isinstance(frame.f_locals.get('self'), (models.Manager, models.QuerySet))
        ):
            return f'{Path(filename).relative_to(base)}:{frame.f_lineno}'
        frame = frame.f_back
    return ''


def logged_call_sites():
    """The (model, place) pairs this process has logged."""
    return frozenset(_logged_call_sites)


def no_current_organisation(model):
    if reads_all_organisations():
        return  # organisations.context.all_organisations: reviewed code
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


def _model_of_new_row():
    """The label of the model whose new row asks for its yard, or 'yard'."""
    frame = sys._getframe(1)
    while frame is not None:
        instance = frame.f_locals.get('self')
        if isinstance(instance, models.Model):
            return instance._meta.label
        frame = frame.f_back
    return 'yard'


def no_yard_for_new_row(skip=()):
    """A new yard row with no current organisation, outside
    ``all_organisations()`` (organisations/fields.py). ``warn``: log the
    place once; it goes to organisation 1. ``strict`` (wave 3): refuse."""
    mode = settings.ORGANISATION_SCOPE
    label = _model_of_new_row()
    if mode == 'strict':
        raise OrganisationNotSet(
            f'A new {label} row with no current organisation. Make it inside '
            'organisations.context.organisation_context(<organisation>).'
        )
    if mode == 'warn':
        site = call_site(skip=skip)
        if (label, site) not in _logged_call_sites:
            _logged_call_sites.add((label, site))
            logger.warning(
                'No current organisation: a new %s row at %s goes to organisation 1. '
                'Wave 3 refuses it (organisations/fields.py).',
                label, site or 'an unknown place',
            )


class CurrentOrganisation(Lookup):
    """``WHERE <table>.organisation_id = <the current organisation>``.

    Django makes the SQL of a query each time the query runs, so the
    current organisation is read then. With none, ``ORGANISATION_SCOPE``
    decides (see the module text): no condition, or ``OrganisationNotSet``.
    """

    lookup_name = 'current_organisation'
    prepare_rhs = False

    def __init__(self, lhs=None, rhs=None):
        # Always the model's own key: no join.
        super().__init__(F('organisation') if lhs is None else lhs, None)

    def as_sql(self, compiler, connection):
        organisation_id = current_organisation_id()
        if organisation_id is None:
            no_current_organisation(self.lhs.target.model)
            raise FullResultSet  # no condition: every row
        lhs_sql, params = self.process_lhs(compiler, connection)
        return f'{lhs_sql} = %s', (*params, organisation_id)


def scope_to_current_organisation(queryset):
    """``queryset`` with the yard condition (see ``CurrentOrganisation``)."""
    return queryset.filter(CurrentOrganisation())


def is_scoped(model):
    """True if ``model``'s queries are for the current yard: a yard model."""
    return isinstance(model._default_manager, OrgScopedManagerMixin)


class OrgScopedManagerMixin:
    """Put it first in a manager's bases: ``class M(OrgScopedManagerMixin, X)``."""

    def get_queryset(self):
        return scope_to_current_organisation(super().get_queryset())


class OrgScopedManager(OrgScopedManagerMixin, models.Manager):
    """The yard manager. ``OrgScopedManager.from_queryset(Q)()`` keeps Q's methods."""
