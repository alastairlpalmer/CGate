"""Membership: each new person belongs to a yard (wave 1, step 2).

A person made in a request (Settings, Users; a farrier's sign-in; an
owner's portal sign-in) belongs to the request's yard. A person made with
no current yard (``createsuperuser``, a command, a test) belongs to
organisation 1, as every row does in waves 0 to 2 (organisations/fields.py).
Wave 2 makes each sign-up choose its yard, and removes the fall-back.

A membership gives no access by itself: its role does
(core.permissions.access_map). So a person keeps their membership when
their role is removed, and the yard still lists them in Settings, Users.

A superuser made when the yard has no active Administrator becomes its
Administrator, so a new install has someone who can give the roles.

A ``core.UserRole`` row written directly (a test, an older script) is
copied onto the membership in the role's yard (organisations/roles.py).

A saved yard clears its cached modules (organisations/modules.py).
"""

from django.conf import settings
from django.db import DEFAULT_DB_ALIAS, router
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .fields import yard_or_default_id
from .models import Membership, make_default_organisation


def add_membership(user_id):
    """Make ``user_id`` a member of the current yard (else organisation 1)."""
    Membership.objects.get_or_create(
        user_id=user_id,
        organisation_id=yard_or_default_id(),
    )


@receiver(post_save, sender=settings.AUTH_USER_MODEL, dispatch_uid='organisations_membership_for_user')
def add_membership_for_user(sender, instance, created, raw=False, **kwargs):
    # raw: a fixture is being loaded; it carries its own rows.
    if raw or not created:
        return
    add_membership(instance.pk)
    if instance.is_superuser:
        # createsuperuser in a new install: someone must be able to give
        # the roles (organisations/roles.py, make_first_administrator).
        from .roles import make_first_administrator

        make_first_administrator(instance)


@receiver(post_save, sender='core.UserRole', dispatch_uid='organisations_membership_for_role')
def copy_user_role(sender, instance, raw=False, **kwargs):
    """A UserRole saved: the person has that role in the role's yard."""
    if raw:
        return
    role_yard = instance.role.organisation_id
    membership, _ = Membership.objects.get_or_create(
        user_id=instance.user_id, organisation_id=role_yard,
    )
    if membership.role_id != instance.role_id:
        membership.role_id = instance.role_id
        membership.save(update_fields=['role'])


@receiver(post_save, sender='organisations.Organisation', dispatch_uid='organisations_clear_module_cache')
def clear_module_cache(sender, instance, **kwargs):
    """A yard saved: its modules (organisations/modules.py) are read again.

    Cleared now, and again after the commit: a request that read the old
    value before the commit does not keep it for the whole cache time.
    """
    from django.db import transaction

    from .modules import clear_cache

    clear_cache(instance.pk)
    transaction.on_commit(lambda: clear_cache(instance.pk))


@receiver(post_delete, sender='core.UserRole', dispatch_uid='organisations_membership_role_removed')
def remove_user_role(sender, instance, **kwargs):
    """A UserRole deleted: the person has no role in the role's yard."""
    # One save for each row (not update()), so the change is in its history.
    for membership in Membership.objects.filter(
        user_id=instance.user_id,
        organisation_id=instance.role.organisation_id,
        role_id=instance.role_id,
    ):
        membership.role = None
        membership.save(update_fields=['role'])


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
