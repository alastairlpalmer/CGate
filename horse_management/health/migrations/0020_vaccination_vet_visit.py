# A vaccination can be given at a vet visit
# (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.11). One column that can be
# empty: the code before this migration works while it runs.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("health", "0019_vet_visit_condition"),
    ]

    operations = [
        migrations.AddField(
            model_name="vaccination",
            name="vet_visit",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="vaccinations",
                to="health.vetvisit",
            ),
        ),
    ]
