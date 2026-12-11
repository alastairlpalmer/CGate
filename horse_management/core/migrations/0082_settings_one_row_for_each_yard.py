"""BusinessSettings: one row for each yard (multi-tenancy wave 1, step 3).

Before, ``save()`` gave every row the id 1, so the table has at most one
row, for organisation 1. A database rule now allows one row for each
organisation (organisations/yard_settings.py).

PostgreSQL does not move a table's id counter when a row is saved with an
explicit id. The counter of this table is still at 1, so the next yard's
row would get the id 1, which is in use. ``move_id_counter`` moves it
past the highest id.
"""

from django.core.management.color import no_style
from django.db import migrations, models


def move_id_counter(apps, schema_editor):
    model = apps.get_model('core', 'BusinessSettings')
    for sql in schema_editor.connection.ops.sequence_reset_sql(no_style(), [model]):
        schema_editor.execute(sql)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0081_organisation_key"),
        ("organisations", "0003_every_user_is_a_member"),
    ]

    operations = [
        migrations.RunPython(move_id_counter, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="businesssettings",
            constraint=models.UniqueConstraint(
                fields=("organisation",),
                name="businesssettings_one_row_for_each_organisation",
            ),
        ),
    ]
