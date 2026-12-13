"""The role of a person in a yard (multi-tenancy wave 2, step 4).

A person has one role in each yard: ``Membership.role``. Access is read
from the role in the current yard (``core.permissions.access_map``); with
no current yard, from organisation 1, as every row is in waves 0 to 2
(organisations/fields.py). A superuser gets no access by itself (plan,
wave 2, decision 1): platform staff use support login to open a yard.

Give or change a role with ``set_role``. Find people by their role with
``with_role``:

    set_role(user, role)                    # the role's yard
    set_role(user, None)                    # no role in the current yard
    with_role(members(), is_system=True)    # the Administrators here

``core.UserRole`` is a copy of the role in organisation 1 until wave 3,
so the code of before this step still works if a deploy goes back.
``set_role`` writes it. A row written to it directly (a test, an older
script) is copied onto the membership (organisations.signals). No code
reads it.
"""

from django.db import transaction
from django.db.models import OuterRef, Subquery

from .fields import current_or_default_organisation_id
from .models import DEFAULT_ORGANISATION_ID, Membership


def _yard(organisation_id):
    return organisation_id if organisation_id is not None else current_or_default_organisation_id()


def role_in_yard(user, organisation_id=None):
    """The ``Role`` of ``user`` in that yard (the current yard if None), or None."""
    from core.permissions import role_for

    if organisation_id is None:
        return role_for(user)  # kept on the user with the access map
    membership = (
        Membership.objects.select_related('role')
        .filter(user_id=user.pk, organisation_id=organisation_id)
        .first()
    )
    return membership.role if membership else None


def set_role(user, role, organisation_id=None):
    """Give ``user`` ``role`` in the role's yard, and return the membership.

    With ``role`` None, ``user`` has no role in ``organisation_id`` (the
    current yard if None): they stay a member, with no access.
    """
    from core.permissions import forget_access

    if role is not None:
        if organisation_id is not None and organisation_id != role.organisation_id:
            raise ValueError(
                f"Role {role.pk} is of organisation {role.organisation_id}, "
                f"not of organisation {organisation_id}."
            )
        yard = role.organisation_id
    else:
        yard = _yard(organisation_id)
    with transaction.atomic():
        membership, _ = Membership.objects.get_or_create(user_id=user.pk, organisation_id=yard)
        if membership.role_id != getattr(role, 'pk', None):
            membership.role = role
            membership.save(update_fields=['role'])
        if yard == DEFAULT_ORGANISATION_ID:
            _copy_to_user_role(user, role)
    forget_access(user)
    return membership


def remove_from_yard(user, organisation_id=None):
    """``user`` is no longer a member of that yard (the current yard if None).

    For a person who is also in another yard: they keep their sign-in.
    """
    from core.permissions import forget_access

    yard = _yard(organisation_id)
    with transaction.atomic():
        if yard == DEFAULT_ORGANISATION_ID:
            _copy_to_user_role(user, None)
        Membership.objects.filter(user_id=user.pk, organisation_id=yard).delete()
    forget_access(user)


def _copy_to_user_role(user, role):
    from core.models import UserRole

    if role is None:
        UserRole.objects.filter(user_id=user.pk).delete()
    else:
        UserRole.objects.update_or_create(user_id=user.pk, defaults={'role': role})
    # A role_assignment kept on the user object is now old.
    user._state.fields_cache.pop('role_assignment', None)


def make_first_administrator(user, organisation_id=None):
    """Give ``user`` the Administrator role if the yard has no active one.

    For a superuser made with ``createsuperuser``: in a new install, or in
    a yard whose Administrators have all gone, that person can then sign
    in and give the roles. A yard with an active Administrator is not
    changed: the superuser needs a role like everyone else (wave 2,
    decision 1). Migration ``organisations 0004`` does the same for the
    superusers of before. Returns True if it gave the role.
    """
    from core.models import Role

    yard = _yard(organisation_id)
    has_one = (
        Membership.objects.filter(
            organisation_id=yard, role__is_system=True, user__is_active=True,
        )
        .exclude(user_id=user.pk)
        .exists()
    )
    if has_one or not user.is_active:
        return False
    role = Role._base_manager.filter(organisation_id=yard, is_system=True).order_by('pk').first()
    if role is None:
        return False  # a database with no starting roles (the tests)
    set_role(user, role)
    return True


def with_role(queryset, organisation_id=None, **role_lookups):
    """People of ``queryset`` with a role in that yard (the current yard if
    None) that matches ``role_lookups``: fields of ``Role``, such as
    ``is_system=True`` or ``pk__in=[...]``.

    One membership for each person and yard, so no person comes twice.
    """
    lookups = {f'memberships__role__{key}': value for key, value in role_lookups.items()}
    return queryset.filter(
        memberships__organisation_id=_yard(organisation_id),
        memberships__role__isnull=False,
        **lookups,
    )


def with_role_name(queryset, organisation_id=None):
    """``queryset`` of people, each with ``yard_role_name``: the name of
    their role in that yard (the current yard if None), or None."""
    names = Membership.objects.filter(
        user_id=OuterRef('pk'), organisation_id=_yard(organisation_id),
    ).values('role__name')[:1]
    return queryset.annotate(yard_role_name=Subquery(names))


def remember_roles(users, organisation_id=None):
    """Find the role of each of ``users`` in that yard with one query, and
    keep it on each user, so ``access_map`` does not ask again for each."""
    from core.permissions import remember_role

    yard = _yard(organisation_id)
    users = list(users)
    roles = {
        membership.user_id: membership.role
        for membership in Membership.objects.select_related('role').filter(
            user_id__in=[user.pk for user in users], organisation_id=yard,
        )
    }
    for user in users:
        remember_role(user, roles.get(user.pk), yard)
    return users


_moved_at = []


def roles_moved_at():
    """When migration organisations 0004 moved the roles onto the
    memberships, or None (a test database, made with no migrations)."""
    if not _moved_at:
        from django.db import connection
        from django.db.migrations.recorder import MigrationRecorder

        recorder = MigrationRecorder(connection)
        _moved_at.append(
            recorder.migration_qs
            .filter(app='organisations', name='0004_role_in_each_yard')
            .values_list('applied', flat=True)
            .first()
            if recorder.has_table() else None
        )
    return _moved_at[0]
