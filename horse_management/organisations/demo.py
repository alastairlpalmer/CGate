"""Demo yards and their logins (the Sample Yard; docs/MULTI_YARD_GO_LIVE.md, part 8).

A demo yard (``Organisation.is_demo``) has made-up data. Its email goes
only to its own people with a sign-in (core/outbound.py). A demo login is
a person of a demo yard only, with a role that cannot add people or
addresses, or send email out of the yard (``role_problems``). Two commands
make one:

- ``setup_staging``: on a staging copy (docs/STAGING.md);
- ``setup_review_login``: on the live platform, for Apple's reviewer.
"""

import string

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from django.db import transaction
from django.utils.crypto import get_random_string

from core.features import LEVEL_FULL, LEVEL_HIDDEN

from .context import organisation_context
from .roles import set_role

DEMO_ROLE = 'Yard manager'

# Letters and digits, but not 0, 1, i, l, o, I, L or O: the password is read
# from a screen and typed.
PASSWORD_CHARACTERS = ''.join(c for c in string.ascii_letters + string.digits if c not in '01ilIoOL')
PASSWORD_LENGTH = 16

# A demo login must not open these: they add people (and so addresses that
# the yard's email may go to), or change the yard.
MUST_BE_HIDDEN = ('users', 'settings')
# Nor have full access to these: they add or change owners' and staff's
# addresses, or send invoices and statements out.
MUST_NOT_BE_FULL = ('owners', 'staff', 'invoices', 'xero')


def role_problems(role):
    """Why ``role`` is not safe for a demo login, or [] when it is."""
    if role.is_system:
        return [f'"{role.name}" is the Administrator role.']
    levels = role.resolved_access()
    problems = [
        f'"{role.name}" opens {feature}.' for feature in MUST_BE_HIDDEN
        if levels.get(feature, LEVEL_HIDDEN) != LEVEL_HIDDEN
    ]
    problems += [
        f'"{role.name}" has full access to {feature}.' for feature in MUST_NOT_BE_FULL
        if levels.get(feature, LEVEL_HIDDEN) == LEVEL_FULL
    ]
    return problems


def demo_role(yard, name=DEMO_ROLE):
    """The role ``name`` of ``yard``, checked with ``role_problems``."""
    from core.models import Role

    with organisation_context(yard):  # with RLS in strict mode, no yard finds no role
        role = Role._base_manager.filter(organisation_id=yard.pk, name=name).first()
    if role is None:
        raise CommandError(f'{yard.name} has no "{name}" role.')
    problems = role_problems(role)
    if problems:
        raise CommandError(' '.join(problems) + ' Choose a role with less access.')
    return role


def make_login(yard, email, role, *, new_password, first_name='Demo', last_name='Login'):
    """Make the login ``email`` in ``yard`` with ``role``, or give it a new
    password. Returns the new password, or '' when the person is there and
    ``new_password`` is False (nothing changes).

    Refused for a person of another yard, and for platform staff: a demo
    login is a person of the demo yard only, with no Django admin.
    """
    User = get_user_model()
    person = User.objects.filter(email__iexact=email).first()
    if person is not None and person.memberships.exclude(organisation_id=yard.pk).exists():
        raise CommandError(f'{email} is a person of another yard. Choose another email address.')
    if person is not None and (person.is_staff or person.is_superuser):
        raise CommandError(f'{email} is platform staff (Django admin). Choose another email address.')
    if person is not None and not new_password:
        return ''
    password = get_random_string(PASSWORD_LENGTH, PASSWORD_CHARACTERS)
    with transaction.atomic(), organisation_context(yard):
        if person is None:
            # In the demo yard's context: the new person is a member of it
            # only (organisations/signals.py).
            person = User(username=email, email=email, first_name=first_name, last_name=last_name)
        person.set_password(password)
        person.is_active = True
        person.save()
        set_role(person, role)
    return password
