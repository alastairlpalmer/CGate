"""Role Suite helpers for tests.

Tests run with migrations disabled (see ``horse_management.test_settings``),
so the seed data migration never executes — tests create the roles they
need through these helpers instead.
"""

from django.contrib.auth import get_user_model

from organisations.fields import current_or_default_organisation_id
from organisations.roles import set_role

from .features import DEFAULT_LEVELS
from .models import Role

# Mirrors core/migrations/0026_seed_roles.py as amended by
# 0027_viewer_restore_read_access (charges/xero readable again) and
# training/migrations/0003_seed_trainer_role (training readable).
VIEWER_ACCESS = {
    "dashboard": "full",
    "horses": "view",
    "owners": "view",
    "locations": "view",
    "health": "full",
    "breeding": "full",
    "feed": "view",
    "training": "view",
    "finances": "full",
    "invoices": "view",
    "costs": "hidden",
    "charges": "view",
    "xero": "view",
    "settings": "hidden",
    "users": "hidden",
}


def administrator_role():
    """The Administrator role of the current yard (or yard 1)."""
    role, _ = Role.objects.get_or_create(
        name="Administrator",
        organisation_id=current_or_default_organisation_id(),
        defaults={"is_system": True},
    )
    return role


def viewer_role():
    """The Viewer role of the current yard (or yard 1)."""
    role, _ = Role.objects.get_or_create(
        name="Viewer",
        organisation_id=current_or_default_organisation_id(),
        defaults={"access": VIEWER_ACCESS},
    )
    return role


def assign_role(user, role):
    """Give ``user`` ``role`` in the role's yard (organisations/roles.py).

    It also forgets the access kept on the user object, in case a test
    uses the same object again.
    """
    set_role(user, role)
    return user


def make_admin(username="admin", password="pw", **kwargs):
    """A user with the Administrator role (full access everywhere)."""
    user = get_user_model().objects.create_user(
        username=username, password=password, **kwargs
    )
    return assign_role(user, administrator_role())


def make_superuser(username="root", email="", password="pw"):
    """A superuser with the Administrator role of the current yard.

    Since wave 2, step 4 a superuser gets access in a yard only through a
    role, like everyone else (organisations/roles.py). The Django admin
    needs no role.
    """
    user = get_user_model().objects.create_superuser(username, email, password)
    return assign_role(user, administrator_role())


def make_viewer(username="viewer", password="pw", **kwargs):
    """A user with the seeded Viewer role (view + health/breeding writes)."""
    user = get_user_model().objects.create_user(
        username=username, password=password, **kwargs
    )
    return assign_role(user, viewer_role())


def make_user_with_access(username="user", password="pw", **levels):
    """A user with a throwaway role granting exactly ``levels``.

    Usage: ``make_user_with_access(invoices='full', horses='view')`` —
    unnamed features default to hidden.
    """
    unknown = set(levels) - set(DEFAULT_LEVELS)
    if unknown:
        raise ValueError(f"Unknown feature keys: {sorted(unknown)}")
    role = Role.objects.create(name=f"test-role-{username}", access=levels)
    user = get_user_model().objects.create_user(username=username, password=password)
    return assign_role(user, role)
