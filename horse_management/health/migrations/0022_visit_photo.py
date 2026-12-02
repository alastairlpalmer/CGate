# A photo can belong to a vet visit
# (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.13). One new table: the code
# before this migration does not read it, so it works while this runs.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0077_horse_photo_vet_category"),
        ("health", "0021_worming_egg_count"),
    ]

    operations = [
        migrations.CreateModel(
            name="VisitPhoto",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "photo",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="visit_link",
                        to="core.horsephoto",
                    ),
                ),
                (
                    "visit",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="photo_links",
                        to="health.vetvisit",
                    ),
                ),
            ],
            options={
                "ordering": ["pk"],
            },
        ),
    ]
