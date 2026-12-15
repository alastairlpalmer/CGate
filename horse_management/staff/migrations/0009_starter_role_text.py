"""The starter roles' text without the section pages
(docs/SECTION_DASHBOARDS_PLAN.md 11, C9).

"Opens on the Yard page" and "Opens on the Office page" are no longer
true: every role with the Dashboard opens on the Dashboard. Only a text
that the yard did not change is changed.
"""

from django.db import migrations

TEXT = {
    'Yard staff': (
        'Grooms and yard staff. Opens on the Yard page. A cost they put in goes to the Office to approve.',
        'Grooms and yard staff. A cost they put in goes to the Office to approve.',
    ),
    'Office': (
        'The office: owners, invoices, charges, costs, the finances, Xero and staff. Opens on the Office page.',
        'The office: owners, invoices, charges, costs, the finances, Xero and staff.',
    ),
}


def _change(apps, old_index, new_index):
    Role = apps.get_model('core', 'Role')
    for name, texts in TEXT.items():
        Role.objects.filter(name=name, description=texts[old_index]).update(description=texts[new_index])


def forwards(apps, schema_editor):
    _change(apps, 0, 1)


def backwards(apps, schema_editor):
    _change(apps, 1, 0)


class Migration(migrations.Migration):

    dependencies = [
        ('staff', '0008_files_in_yard_folder'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
