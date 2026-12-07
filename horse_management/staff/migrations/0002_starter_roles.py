"""Starter roles: Yard staff, Yard manager and Office
(docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, section 7 and phase R).

Examples for a yard to use, change or delete. A role is added only when no
role of that name exists: a yard that already has a role called "Office"
keeps its own, and nothing else changes.

The access maps are written out literally (not imported from
core.features), so this migration stays frozen as the registry changes.
A key that is not here is Hidden (Role.resolved_access).
"""

from django.db import migrations

HIDDEN = {
    "dashboard": "hidden",
    "horses": "hidden",
    "owners": "hidden",
    "locations": "hidden",
    "health": "hidden",
    "breeding": "hidden",
    "feed": "hidden",
    "training": "hidden",
    "farrier_portal": "hidden",
    "cvet": "hidden",
    "staff": "hidden",
    "finances": "hidden",
    "invoices": "hidden",
    "costs": "hidden",
    "charges": "hidden",
    "charge_requests": "hidden",
    "xero": "hidden",
    "settings": "hidden",
    "users": "hidden",
}

STARTER_ROLES = (
    (
        "Yard staff",
        "Grooms and yard staff. Opens on the Yard page. A cost they put in goes to the Office to approve.",
        {**HIDDEN, "dashboard": "full", "horses": "view", "locations": "view", "health": "full",
         "feed": "full", "charge_requests": "full"},
    ),
    (
        "Yard manager",
        "Runs the yard: all of the Yard, Training and Breeding; sees Owners and Staff. "
        "A cost they put in goes to the Office to approve.",
        {**HIDDEN, "dashboard": "full", "horses": "full", "locations": "full", "health": "full",
         "feed": "full", "training": "full", "breeding": "full", "staff": "view", "owners": "view",
         "charge_requests": "full"},
    ),
    (
        "Office",
        "The office: owners, invoices, charges, costs, the finances, Xero and staff. Opens on the Office page.",
        {**HIDDEN, "dashboard": "full", "owners": "full", "invoices": "full", "charges": "full",
         "costs": "full", "finances": "full", "xero": "full", "staff": "full"},
    ),
)


def add_starter_roles(apps, schema_editor):
    Role = apps.get_model('core', 'Role')
    for name, description, access in STARTER_ROLES:
        if not Role.objects.filter(name__iexact=name).exists():
            Role.objects.create(name=name, description=description, access=access)


def remove_starter_roles(apps, schema_editor):
    Role = apps.get_model('core', 'Role')
    # Only a role this migration made, unchanged, and that nobody holds.
    for name, _description, access in STARTER_ROLES:
        Role.objects.filter(name=name, access=access, assignments__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('staff', '0001_initial'),
        ('core', '0079_calendar_entry_section'),
    ]

    operations = [
        migrations.RunPython(add_starter_roles, remove_starter_roles),
    ]
