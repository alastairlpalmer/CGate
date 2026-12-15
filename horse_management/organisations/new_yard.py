"""A new yard: the organisation, its starting data and its first Administrator.

A new install gets its starting roles, service items and work types from
data migrations (core 0026, 0027 and 0053, staff 0002 and 0004, training
0002 and 0003, billing). A yard made later gets the same rows from
``starting_data.json``. ``manage.py starting_data --check`` runs in CI
after the migrations of an empty database: it fails when a migration
seeds rows that the file does not have. ``--write`` makes the file again.

Each yard then changes its own copy: a role that one yard edits does not
change in another yard.
"""

import json
from decimal import Decimal
from pathlib import Path

from django.apps import apps
from django.db import transaction

from .context import organisation_context
from .models import Organisation, slug_for

STARTING_DATA_FILE = Path(__file__).with_name('starting_data.json')

# The yard models that a new install has rows of, the field that names a
# row, and the fields that are copied.
STARTING_MODELS = {
    'core.Role': ('name', ('name', 'description', 'is_system', 'access')),
    'billing.FeedType': ('name', ('name', 'cost_category', 'is_active')),
    'billing.ServiceItem': ('name', ('name', 'category', 'farrier_work', 'price', 'sort_order', 'is_active')),
    'training.WorkType': (
        'name', ('name', 'kind', 'effort', 'position', 'default_minutes', 'price', 'is_active'),
    ),
}


def _plain(value):
    return str(value) if isinstance(value, Decimal) else value


def rows_of(organisation_id):
    """The starting-data rows that ``organisation_id`` has, as in the file."""
    data = {}
    for label, (_key, fields) in STARTING_MODELS.items():
        model = apps.get_model(label)
        rows = model._base_manager.filter(organisation_id=organisation_id).order_by('pk')
        data[label] = [{field: _plain(getattr(row, field)) for field in fields} for row in rows]
    return data


def starting_data():
    with STARTING_DATA_FILE.open(encoding='utf-8') as handle:
        return json.load(handle)


def add_starting_data(organisation):
    """Give ``organisation`` the starting rows it does not have (by name).

    A row with the same name is left as it is, so running it again changes
    nothing.
    """
    made = 0
    with organisation_context(organisation):
        for label, rows in starting_data().items():
            model = apps.get_model(label)
            key = STARTING_MODELS[label][0]
            for row in rows:
                values = dict(row)
                _obj, created = model._base_manager.get_or_create(
                    organisation_id=organisation.pk,
                    **{key: values.pop(key)},
                    defaults=values,
                )
                made += created
    return made


def unique_slug(name):
    base = slug_for(name)
    slug, number = base, 2
    while Organisation.objects.filter(slug=slug).exists():
        suffix = f'-{number}'
        slug = f'{base[:60 - len(suffix)]}{suffix}'
        number += 1
    return slug


def administrator_role(organisation):
    from core.models import Role

    return (
        Role._base_manager.filter(organisation_id=organisation.pk, is_system=True)
        .order_by('pk')
        .first()
    )


def set_up_yard(organisation, *, administrator_email='', first_name='', last_name=''):
    """Give a new yard (saved) its starting data, its business name and,
    with ``administrator_email``, its first Administrator.

    Returns (person, made): the Administrator, and True if they are a new
    person, who sets a password from an invitation (``invite_link``). A
    person of another yard keeps their sign-in and their role there.
    Returns (None, False) with no email.
    """
    from core.models import BusinessSettings

    from .roles import set_role

    with transaction.atomic():
        add_starting_data(organisation)
        with organisation_context(organisation):
            settings = BusinessSettings.get_settings()
            if settings.business_name != organisation.name:
                settings.business_name = organisation.name
                settings.save()
            if not administrator_email:
                return None, False
            # In the new yard's context: a new person is a member of it
            # only (organisations/signals.py).
            person, made = first_administrator(
                administrator_email, first_name=first_name, last_name=last_name,
            )
            # Also in the new yard's context: from the Django admin, the
            # request's yard is the staff member's own yard, and row-level
            # security (organisations/rls.py) hides the new yard's roles.
            role = administrator_role(organisation)
            if role is None:  # add_starting_data makes it: never expected
                raise ValueError(f'The yard {organisation.pk} has no Administrator role.')
            set_role(person, role)
    return person, made


def create_yard(name, *, slug=None, status=Organisation.Status.TRIAL, **administrator):
    """Make a yard with its starting data. Returns (yard, person, made);
    ``administrator``: the keywords of ``set_up_yard``."""
    with transaction.atomic():
        organisation = Organisation.objects.create(
            name=name, slug=slug or unique_slug(name), status=status,
        )
        person, made = set_up_yard(organisation, **administrator)
    return organisation, person, made


def first_administrator(email, *, first_name='', last_name=''):
    """The person with ``email``, or a new person with no password yet.

    Returns (person, made).
    """
    from django.contrib.auth import get_user_model

    User = get_user_model()
    email = email.strip().lower()
    people = list(User.objects.filter(email__iexact=email)[:2])
    if len(people) > 1:
        raise ValueError(f'More than one person has the email {email}.')
    if people:
        return people[0], False
    if User.objects.filter(username__iexact=email).exists():
        raise ValueError(f'A person has the username {email}.')
    person = User(username=email, email=email, first_name=first_name, last_name=last_name)
    person.set_unusable_password()
    person.save()
    return person, True


def invite_link(person):
    """The link with which a new person sets their password (the same
    link as an invitation from Settings, Users)."""
    from django.urls import reverse
    from django.utils.encoding import force_bytes
    from django.utils.http import urlsafe_base64_encode

    from core.views.account import invite_token_generator
    from notifications.mail import absolute_url

    path = reverse('invite_confirm', kwargs={
        'uidb64': urlsafe_base64_encode(force_bytes(person.pk)),
        'token': invite_token_generator.make_token(person),
    })
    return absolute_url(path) or path
