"""Yard staff can add notes and photos to a horse.

ALP asked for this on 30 December 2026. The feature ``horse_notes`` ("Add
horse notes and photos") is for a role with View only on Horses.

- A role matches when its name, trimmed and in lower case, is "yard staff"
  (the starter role) or "stable staff" (a role that a yard made: see
  training/migrations/0009), and it is not a system role.
- It gets ``horse_notes`` at Full only when it can see Horses and has no
  value for ``horse_notes``. A value an administrator chose stays.
- Yard manager and Office get the key only while they have none, so that
  the starter maps name every feature. It changes nothing that they can do:
  Yard manager has Full on Horses, and Office does not see Horses.
- The reverse removes the key from these roles.
"""

from django.db import migrations

STAFF = ('yard staff', 'stable staff')
OTHERS = {'Yard manager': 'full', 'Office': 'hidden'}


def _staff_roles(Role):
    return [role for role in Role.objects.filter(is_system=False) if (role.name or '').strip().lower() in STAFF]


def _give(role, level):
    access = dict(role.access or {})
    if 'horse_notes' in access:
        return
    access['horse_notes'] = level
    role.access = access
    role.save(update_fields=['access'])


def add_horse_notes(apps, schema_editor):
    Role = apps.get_model('core', 'Role')
    for role in _staff_roles(Role):
        if (role.access or {}).get('horses', 'hidden') != 'hidden':
            _give(role, 'full')
    for name, level in OTHERS.items():
        for role in Role.objects.filter(name=name, is_system=False):
            # A yard's own role of that name can have another level on
            # Horses: the key must never give it more.
            if level == 'full' and (role.access or {}).get('horses') != 'full':
                continue
            _give(role, level)


def remove_horse_notes(apps, schema_editor):
    Role = apps.get_model('core', 'Role')
    for role in [*_staff_roles(Role), *Role.objects.filter(name__in=OTHERS, is_system=False)]:
        if 'horse_notes' in (role.access or {}):
            role.access = {key: level for key, level in role.access.items() if key != 'horse_notes'}
            role.save(update_fields=['access'])


class Migration(migrations.Migration):

    dependencies = [
        ('staff', '0012_pay_type_and_month_note'),
    ]

    operations = [
        migrations.RunPython(add_horse_notes, remove_horse_notes),
    ]
