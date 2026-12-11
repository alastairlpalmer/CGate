"""Keeps Membership in step with core.UserRole until wave 2.

Each person with a role belongs to organisation 1, and only they do. Then
when wave 2 moves the role onto Membership, no one loses access and no one
gains it.
"""

from django.db import DEFAULT_DB_ALIAS, router
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import DEFAULT_ORGANISATION_ID, Membership, Organisation, make_default_organisation


@receiver(post_save, sender='core.UserRole', dispatch_uid='organisations_membership_for_role')
def add_membership_for_role(sender, instance, created, raw=False, **kwargs):
    # raw: a fixture is being loaded; it carries its own rows.
    if raw or not created:
        return
    Membership.objects.get_or_create(
        user_id=instance.user_id,
        organisation=Organisation.objects.default(),
    )


@receiver(post_delete, sender='core.UserRole', dispatch_uid='organisations_membership_end_with_role')
def remove_membership_with_role(sender, instance, **kwargs):
    Membership.objects.filter(
        user_id=instance.user_id,
        organisation_id=DEFAULT_ORGANISATION_ID,
    ).delete()


def ensure_default_organisation(sender, using=DEFAULT_DB_ALIAS, apps=None, **kwargs):
    """post_migrate: organisation 1 exists after ``migrate`` and ``flush``.

    Each yard row points to organisation 1 in wave 0 (organisations.fields),
    so a database without it refuses every new row. Production has it from
    migration 0002; this makes it in a test database (built without
    migrations) and again after a TransactionTestCase empties the tables.
    Connected in OrganisationsConfig.ready, for this app only.
    """
    if apps is None:
        from django.apps import apps
    try:
        organisation_model = apps.get_model('organisations', 'Organisation')
    except LookupError:
        return  # migrated back to before organisations 0001
    if not router.allow_migrate_model(using, organisation_model):
        return
    try:
        business_settings_model = apps.get_model('core', 'BusinessSettings')
    except LookupError:
        business_settings_model = None
    make_default_organisation(organisation_model, business_settings_model, using=using)
