"""The ``organisation`` key on each yard model (organisations/registry.py).

Each yard model has the same field:

    organisation = organisation_key()

and a platform model whose rows can belong to no yard has
``organisation_key(null=True)``.

Wave 0 has two fall-backs to organisation 1, because the install serves
one yard:

- ``default``: a row made with no current organisation (a Celery task, a
  command, a test) is organisation 1's.
- ``db_default``: the database fills in organisation 1 when an insert has no
  value. The release that adds the key runs its migrations while the old
  code still serves requests, and the old code does not know the column.

Wave 3 removes both: a row made with no current organisation is refused
(docs/MULTI_TENANCY_PLAN.md, section 2.2, part 6).
"""

from django.db import models

from .context import current_organisation_id
from .models import DEFAULT_ORGANISATION_ID


def current_or_default_organisation_id():
    """The current organisation's id, else organisation 1 (wave 0 only)."""
    return current_organisation_id() or DEFAULT_ORGANISATION_ID


def unique_in_yard(*fields, name):
    """A unique rule inside one yard: yard B can use a value that yard A
    has (wave 2, step 1). ``organisations/tests/test_unique_rules.py``
    checks that each unique rule on a yard model has the yard or a link
    to a yard row."""
    return models.UniqueConstraint(fields=['organisation', *fields], name=name)


def organisation_key(null=False):
    """The ``organisation`` key of a yard model.

    ``editable=False``: no form, and no page of the Django admin, shows it
    or takes it from what a person sends. The yard of a row comes from the
    signed-in person, never from a form.

    ``related_name='+'``: an organisation has no list of each kind of row.
    Code reads a yard's rows through the model, filtered by the yard.

    ``on_delete=PROTECT``: an organisation with rows is not deleted. A yard
    that leaves is closed, and its data deleted by a reviewed command.
    """
    return models.ForeignKey(
        'organisations.Organisation',
        on_delete=models.PROTECT,
        related_name='+',
        editable=False,
        null=null,
        default=current_or_default_organisation_id,
        db_default=DEFAULT_ORGANISATION_ID,
        verbose_name='organisation',
    )
