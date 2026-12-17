"""Model forms and the unique rules of one yard (wave 2, step 1).

A unique rule of a yard model has the yard in it (``unique_in_yard``,
organisations/fields.py): two yards can each have a lot called "1st lot".
Django's model form does not check such a rule: the ``organisation``
field is never on the form, and the form leaves out each rule that has a
field not on it. The database still refuses the row, but the person would
see a server error, not a message.

``UniqueInYardFormMixin`` checks each such rule in the current yard (the
yard manager finds only its rows) and puts the message on the field, as
Django did for a field with ``unique=True``.
"""

from django.db.models import UniqueConstraint
from django.utils.text import capfirst, get_text_list

from .registry import KEY_FIELD


def unique_in_yard_rules(model):
    """Each unique rule of ``model`` that has the yard, as the other field names."""
    return [
        tuple(name for name in constraint.fields if name != KEY_FIELD)
        for constraint in model._meta.constraints
        if isinstance(constraint, UniqueConstraint)
        and KEY_FIELD in (constraint.fields or ())
        and len(constraint.fields) > 1  # not "one row for each yard" (yard_settings.py)
        and constraint.condition is None
    ]


class UniqueInYardFormMixin:
    """Put it first in a model form's bases."""

    def validate_unique(self):
        super().validate_unique()
        model = self._meta.model
        for names in unique_in_yard_rules(model):
            if any(name not in self.fields or name in self._errors for name in names):
                continue
            values = {name: getattr(self.instance, model._meta.get_field(name).attname) for name in names}
            if any(value is None for value in values.values()):
                # The database takes many rows with no value (NULL is never
                # equal to NULL): a member of staff with no login.
                continue
            rows = model._default_manager.filter(**values)
            if self.instance.pk is not None:
                rows = rows.exclude(pk=self.instance.pk)
            if rows.exists():
                # Django's own words for a field with unique=True.
                labels = get_text_list([capfirst(model._meta.get_field(name).verbose_name) for name in names], 'and')
                message = f'{capfirst(model._meta.verbose_name)} with this {labels} already exists.'
                self.add_error(names[0] if len(names) == 1 else None, message)
