"""Feed types, step 2: the old text column goes, the new key takes its name.

Step 1 (0033) made the table and moved the data, in its own transaction.
"""

import django.db.models.deletion
from django.db import migrations, models

# The old choices, so that going back can add the old column again.
OLD_CHOICES = [
    ('hay', 'Hay'), ('haylage', 'Haylage'), ('straw', 'Straw'),
    ('hard_feed', 'Hard Feed'), ('supplements', 'Supplements'), ('other', 'Other'),
]


class Migration(migrations.Migration):

    dependencies = [
        ('billing', '0033_feed_types_table'),
    ]

    operations = [
        migrations.RemoveIndex(model_name='feedstock', name='feedstock_type_date'),
        # A default for the old column, so that going back can add it again
        # to the rows that exist (to_keys then fills it).
        migrations.AlterField(
            model_name='feedout', name='feed_type',
            field=models.CharField(choices=OLD_CHOICES, default='other', max_length=20),
        ),
        migrations.AlterField(
            model_name='feedstock', name='feed_type',
            field=models.CharField(choices=OLD_CHOICES, default='other', max_length=20),
        ),
        migrations.RemoveField(model_name='feedout', name='feed_type'),
        migrations.RemoveField(model_name='feedstock', name='feed_type'),
        migrations.RenameField(model_name='feedout', old_name='feed_kind', new_name='feed_type'),
        migrations.RenameField(model_name='feedstock', old_name='feed_kind', new_name='feed_type'),
        migrations.AlterField(
            model_name='feedout',
            name='feed_type',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name='feed_outs', to='billing.feedtype'),
        ),
        migrations.AlterField(
            model_name='feedstock',
            name='feed_type',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name='stock_entries', to='billing.feedtype'),
        ),
        migrations.AddIndex(
            model_name='feedstock',
            index=models.Index(fields=['feed_type', 'date'], name='feedstock_type_date'),
        ),
    ]
