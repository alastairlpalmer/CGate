# A photo of a vet visit has its own category: Vet visit
# (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.13). Only the list of choices
# changes: the column stays as it is.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0076_placement_payer"),
    ]

    operations = [
        migrations.AlterField(
            model_name="horsephoto",
            name="category",
            field=models.CharField(
                choices=[
                    ("condition", "Condition"),
                    ("markings", "Markings"),
                    ("injury", "Injury"),
                    ("vet", "Vet visit"),
                    ("arrival", "Arrival / check-in"),
                    ("foaling", "Foaling"),
                    ("other", "Other"),
                ],
                default="condition",
                max_length=20,
            ),
        ),
    ]
