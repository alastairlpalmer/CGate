# A worming treatment can be for an egg count
# (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.12). One column that can be
# empty: the code before this migration works while it runs.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("health", "0020_vaccination_vet_visit"),
    ]

    operations = [
        migrations.AddField(
            model_name="wormingtreatment",
            name="egg_count",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="treatments",
                to="health.wormeggcount",
                verbose_name="For an egg count",
            ),
        ),
    ]
