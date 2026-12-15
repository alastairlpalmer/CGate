"""Capture feed type, step 2: the old text column goes (see 0005)."""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('messaging', '0005_capture_feed_type_table'),
        ('billing', '0034_feed_types_table_finish'),
    ]

    operations = [
        migrations.RemoveField(model_name='capture', name='feed_type'),
        migrations.RenameField(model_name='capture', old_name='feed_kind', new_name='feed_type'),
    ]
