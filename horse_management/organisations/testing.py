"""Test tools for two yards (multi-tenancy wave 1, step 4).

``fill_yard(marker)`` makes one row of each yard model in the current yard
(organisations.context), and puts ``marker`` in each text field. A page of
another yard that shows the marker shows this yard's data: a leak.

The rows are made from the fields alone, with no knowledge of each model:
a model's own rules (``clean()``, a check in the database) can refuse a
row. Such a model is left out, and ``fill_yard`` returns what it made and
what it left out, so a test can check how much it covers.
"""

import datetime
import decimal
import uuid

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import models, transaction
from django.utils import timezone

from . import registry
from .managers import is_scoped


def _text(marker, model, field):
    value = f'{marker} {model._meta.model_name} {field.name}'
    return value[: field.max_length] if field.max_length else value


def _value(field, model, marker, made, user):
    """A value for ``field``, or ``NOT_SET`` to leave the field as it is."""
    if field.choices:
        return field.choices[0][0] if not isinstance(field.choices[0][1], (list, tuple)) \
            else field.choices[0][1][0][0]
    if isinstance(field, models.ForeignKey):
        related = field.related_model
        if related is get_user_model():
            return user
        if related is ContentType:
            return ContentType.objects.get_for_model(made.get('core.Horse') or user)
        return made.get(related._meta.label, NOT_SET if field.null else MISSING)
    if isinstance(field, models.EmailField):
        return f'{marker}-{model._meta.model_name}@example.com'.lower()
    if isinstance(field, models.URLField):
        return f'https://{marker}.example.com/'.lower()
    if isinstance(field, models.SlugField):
        return f'{marker}-{model._meta.model_name}'.lower()[: field.max_length]
    if isinstance(field, models.FileField):
        # Only when required: a file name with no file makes the code log errors.
        return NOT_SET if field.blank else f'{marker.lower()}/{model._meta.model_name}.jpg'
    if isinstance(field, models.UUIDField):
        return uuid.uuid4()
    if isinstance(field, (models.CharField, models.TextField)):
        return _text(marker, model, field)
    if field.has_default() or field.db_default is not models.NOT_PROVIDED:
        return NOT_SET
    if isinstance(field, models.BooleanField):
        return False
    if isinstance(field, models.DecimalField):
        return decimal.Decimal('1')
    if isinstance(field, (models.IntegerField, models.FloatField)):
        return 1
    if isinstance(field, models.DateTimeField):
        return timezone.now()
    if isinstance(field, models.DateField):
        return timezone.localdate()
    if isinstance(field, models.TimeField):
        return datetime.time(9, 0)
    if isinstance(field, models.DurationField):
        return datetime.timedelta(hours=1)
    if isinstance(field, models.JSONField):
        return {}
    return NOT_SET


NOT_SET = object()
MISSING = object()


def _skip(field):
    """True for a field that ``fill_yard`` leaves to the model."""
    if field.primary_key or field.name == registry.KEY_FIELD:
        return True
    if getattr(field, 'auto_now', False) or getattr(field, 'auto_now_add', False):
        return True
    has_default = field.has_default() or field.db_default is not models.NOT_PROVIDED
    # A value the code sets (a token, a count): only when nothing else does.
    return not field.editable and (has_default or field.null)


# Values that meet a model's own rules (its checks in the database).
VALID = {
    'core.Location': {'location_type': 'barn'},
    'training.WorkType': {'kind': 'ridden', 'effort': 2},
    'pedigree.PedigreeHorse': {'horse': None},  # a horse's own record is made with it
    'training.Activity': {'status': 'not_done'},  # with a reason (the marker)
    'health.BreedingRecord': {'ehv_reminders_sent': ''},  # a list of months, not text
    'core.FailedTask': {'resolved_at': None},  # open, so Settings lists it
    'core.HorsePhoto': {'thumb': 'photos/leak-test-thumb.jpg'},  # no thumbnail to make
    'owner_updates.OwnerUpdate': {'owner': None},  # a horse's update: only a note has an owner
}


def _try_make(model, marker, made, user):
    """A saved row of ``model``, None if a link it needs is not made yet,
    or the error that refused it."""
    values = {}
    for field in model._meta.concrete_fields:
        if _skip(field):
            continue
        value = _value(field, model, marker, made, user)
        if value is MISSING:
            return None
        if value is not NOT_SET:
            values[field.name] = value
    values.update(VALID.get(model._meta.label, {}))
    try:
        with transaction.atomic():
            row = model(**values)
            row.save()
    except Exception as error:  # a model's own rule refused the row
        return error
    return row


def fill_yard(marker, user):
    """One row of each yard model in the current yard, and of each other
    model that one needs. Returns (made, refused): dicts by model label."""
    yard_models = [
        model for model in registry.project_models()
        if not getattr(model, 'instance_type', None)
        and not model._meta.proxy
        and (is_scoped(model) or registry.group_of(model) in registry.OPTIONAL_KEY_GROUPS)
    ]
    # A row of another group that a yard row needs (a C-vet practice).
    needed = {
        field.related_model
        for model in yard_models
        for field in model._meta.concrete_fields
        if (field.many_to_one or field.one_to_one) and not field.null
        and field.name != registry.KEY_FIELD
        and registry.is_project_app(field.related_model._meta.app_config)
        and field.related_model not in yard_models
    }
    targets = sorted(needed, key=lambda m: m._meta.label) + yard_models
    made, refused = {}, {}
    progress = True
    while progress:
        progress = False
        for model in targets:
            label = model._meta.label
            if label in made:
                continue
            result = _try_make(model, marker, made, user)
            if isinstance(result, models.Model):
                made[label] = result
                refused.pop(label, None)
                progress = True
            elif result is not None:
                refused[label] = result
    for model in yard_models:
        if model._meta.label not in made and model._meta.label not in refused:
            refused[model._meta.label] = 'needs a row of a model that was not made'
    return made, refused

