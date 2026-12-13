"""Membership: each new person belongs to a yard (wave 1, step 2).

A person made in a request (Settings, Users; a farrier's sign-in; an
owner's portal sign-in) belongs to the request's yard. A person made with
no current yard (``createsuperuser``, a command, a test) belongs to
organisation 1, as every row does in waves 0 to 2 (organisations/fields.py).
Wave 2 makes each sign-up choose its yard, and removes the fall-back.

A membership gives no access by itself: the role does
(core.permissions.access_map). So a person keeps their membership when
their role is removed, and the yard still lists them in Settings, Users.
"""

from django.conf import settings
from django.db import DEFAULT_DB_ALIAS, router
from django.db.models.signals import post_save
from django.dispatch import receiver

from .fields import current_or_default_organisation_id
from .models import Membership, make_default_organisation


def add_membership(user_id):
    """Make ``user_id`` a member of the current yard (else organisation 1)."""
    Membership.objects.get_or_create(
        user_id=user_id,
        organisation_id=current_or_default_organisation_id(),
    )


@receiver(post_save, sender=settings.AUTH_USER_MODEL, dispatch_uid='organisations_membership_for_user')
def add_membership_for_user(sender, instance, created, raw=False, **kwargs):
    # raw: a fixture is being loaded; it carries its own rows.
    if raw or not created:
        return
    add_membership(instance.pk)


@receiver(post_save, sender='core.UserRole', dispatch_uid='organisations_membership_for_role')
def add_membership_for_role(sender, instance, created, raw=False, **kwargs):
    # A role is for the yard where it is given.
    if raw or not created:
        return
    add_membership(instance.user_id)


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
