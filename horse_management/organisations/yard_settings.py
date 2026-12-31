"""One row of settings for each yard (registry group ``yard_settings``).

Multi-tenancy wave 1, step 3 (docs/MULTI_TENANCY_PLAN.md, section 2.2,
part 7). ``BusinessSettings``, ``XeroConnection`` and ``TrainingSettings``
had one row for the whole install: ``save()`` gave every copy the id 1.
Now each yard has its own row:

- a database rule allows one row for each organisation
  (``one_row_for_each_organisation``);
- ``save()`` of a new copy (``TrainingSettings(...).save()``) updates the
  yard's row if it has one, as the id 1 did for the one yard;
- ``XeroConnection`` also has a row for each further business of the yard
  (``core.BillingBusiness``): its main row is the one with no business;
- ``current()`` reads the current yard's row, and makes it with the
  defaults if the yard has none. With no current yard (a Celery task, a
  command) it reads organisation 1's row, as every row does in waves 0
  to 2 (organisations/fields.py). Wave 2 runs each task in its yard.

The existing helpers (``BusinessSettings.get_settings()``,
``XeroConnection.get_connection()``, ``TrainingSettings.load()``) keep
their names, so their callers do not change.
"""

from django.db import models

from .fields import yard_or_default_id


def one_row_for_each_organisation(model_name):
    """The database rule: one settings row for each organisation."""
    return models.UniqueConstraint(
        fields=['organisation'], name=f'{model_name}_one_row_for_each_organisation',
    )


class OneRowForEachYard:
    """Put it first in the bases: ``class BusinessSettings(OneRowForEachYard, models.Model)``."""

    def save(self, *args, **kwargs):
        # ``objects.create()`` asks for an insert: no look-up, and the
        # database rule refuses a second row.
        if self.pk is None and not kwargs.get('force_insert'):
            # A new copy replaces the yard's row, as the id 1 did before.
            self.pk = (
                type(self)._base_manager
                .filter(organisation_id=self.organisation_id)
                .values_list('pk', flat=True).first()
            )
        super().save(*args, **kwargs)

    @classmethod
    def current(cls):
        """The current yard's row (organisation 1's with no current yard)."""
        row, _ = cls._default_manager.get_or_create(
            organisation_id=yard_or_default_id())
        return row

    @classmethod
    def current_or_defaults(cls):
        """The current yard's row, or an unsaved row with the defaults. Never writes."""
        organisation_id = yard_or_default_id()
        return (
            cls._default_manager.filter(organisation_id=organisation_id).first()
            or cls(organisation_id=organisation_id)
        )
