"""Who added a record: the ``created_by`` of the horse Timeline.

Each row of the horse Timeline shows who added it: a person of the yard or
a supplier (docs/TIMELINE_ADDED_BY_PLAN.md). The records that had no
"who" field get it from ``AddedBy``. ``save()`` fills it on a new row with
the signed-in person of the request, as ``ExtraCharge`` does. Code that
runs with no request (C-vet, an import) sets it itself or leaves it empty.
"""

from django.conf import settings
from django.db import models


class AddedBy(models.Model):
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', editable=False,
    )

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self._state.adding and self.created_by_id is None:
            from core.audit import request_user
            self.created_by = request_user()
        super().save(*args, **kwargs)
