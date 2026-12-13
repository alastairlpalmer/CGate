"""The save guard: a yard's row is saved only in its own yard.

Multi-tenancy wave 1, step 1 (docs/MULTI_TENANCY_PLAN.md, section 2.2,
part 6). The yard manager (organisations/managers.py) stops a person
reading another yard's rows. This guard stops code writing them:

1. A row is saved only while its own yard is current. With no current
   yard (a Celery task, a command) the row's yard is not checked here.
2. A link from a yard row to another yard row (a foreign key, or a
   many-to-many link) stays inside one yard. A foreign key is checked
   when the row it points to is already loaded (``placement.horse = horse``,
   a form's choice): no extra query. A key set by its id alone
   (``placement.horse_id = 5``) is not checked here; the row was found
   through the yard manager, which finds only the current yard's rows.

The guard raises ``OrganisationMismatch``: it never saves the row and
never moves it to another yard. ``bulk_create`` and ``queryset.update()``
send no signals, so they are not checked.
"""

from functools import cache

from django.db.models.signals import m2m_changed, pre_save

from .context import current_organisation_id
from .managers import is_scoped


class OrganisationMismatch(RuntimeError):
    """A write that would put one yard's data into another yard."""


@cache
def _links_to_yard_rows(model):
    """The foreign keys (and one-to-one keys) of ``model`` to a yard model."""
    return tuple(
        field
        for field in model._meta.concrete_fields
        if field.is_relation
        and (field.many_to_one or field.one_to_one)
        and field.name != 'organisation'
        and is_scoped(field.related_model)
    )


def check_save(sender, instance, raw=False, **kwargs):
    """pre_save of each yard model (connected in OrganisationsConfig.ready)."""
    if raw:  # loaddata: the fixture is the record as it was
        return
    organisation_id = instance.organisation_id
    current = current_organisation_id()
    if current is not None and organisation_id != current:
        raise OrganisationMismatch(
            f'{sender._meta.label} {instance.pk or "(new)"} is in organisation '
            f'{organisation_id}, not in the current organisation {current}.'
        )
    for field in _links_to_yard_rows(sender):
        if not field.is_cached(instance):
            continue
        related = field.get_cached_value(instance)
        if related is not None and related.organisation_id != organisation_id:
            raise OrganisationMismatch(
                f'{sender._meta.label}.{field.name} links organisation '
                f'{organisation_id} to a {related._meta.label} of organisation '
                f'{related.organisation_id}.'
            )


def check_many_to_many(sender, instance, action, reverse, model, pk_set, **kwargs):
    """m2m_changed of each link between two yard models."""
    if action != 'pre_add' or not pk_set:
        return
    # Each new link must be to a row of the same yard. Count the rows found
    # in that yard; do not look for rows of another yard: row-level
    # security (organisations/rls.py) hides those, so none would be found.
    same_yard = model._base_manager.filter(
        pk__in=pk_set, organisation_id=instance.organisation_id).count()
    if same_yard != len(pk_set):
        raise OrganisationMismatch(
            f'A link from a {type(instance)._meta.label} of organisation '
            f'{instance.organisation_id} to a {model._meta.label} of another organisation.'
        )


def connect(models):
    """Connect the guard to each yard model in ``models`` (history tables excluded)."""
    for model in models:
        if getattr(model, 'instance_type', None) or not is_scoped(model):
            continue
        pre_save.connect(
            check_save, sender=model,
            dispatch_uid=f'organisations_check_save_{model._meta.label_lower}')
        for field in model._meta.local_many_to_many:
            if is_scoped(field.related_model):
                m2m_changed.connect(
                    check_many_to_many, sender=field.remote_field.through,
                    dispatch_uid=f'organisations_check_m2m_{model._meta.label_lower}_{field.name}')
