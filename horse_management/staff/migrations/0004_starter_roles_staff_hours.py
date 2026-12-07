"""Staff hours and pay in the starter roles (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md,
section 7 and phase S2).

The feature ``staff_hours`` comes with S2. The starter Office role gets it
at Full; Yard staff and Yard manager get it as Hidden, so that each map
names every feature. Only a starter role that is unchanged since
0002_starter_roles gets it: a role the yard changed, or its own role of
that name, stays as it is (a key that is not there is Hidden).
"""

from importlib import import_module

from django.db import migrations

STAFF_HOURS = {
    'Yard staff': 'hidden',
    'Yard manager': 'hidden',
    'Office': 'full',
}


def _starter_maps():
    starter = import_module('staff.migrations.0002_starter_roles')
    return {name: access for name, _description, access in starter.STARTER_ROLES}


def add_staff_hours(apps, schema_editor):
    Role = apps.get_model('core', 'Role')
    maps = _starter_maps()
    for name, level in STAFF_HOURS.items():
        for role in Role.objects.filter(name=name):
            if role.access == maps[name]:
                role.access = {**role.access, 'staff_hours': level}
                role.save(update_fields=['access'])


def remove_staff_hours(apps, schema_editor):
    Role = apps.get_model('core', 'Role')
    maps = _starter_maps()
    for name, level in STAFF_HOURS.items():
        for role in Role.objects.filter(name=name):
            if role.access == {**maps[name], 'staff_hours': level}:
                role.access = maps[name]
                role.save(update_fields=['access'])


class Migration(migrations.Migration):

    dependencies = [
        ('staff', '0003_hours'),
    ]

    operations = [
        migrations.RunPython(add_staff_hours, remove_staff_hours),
    ]
