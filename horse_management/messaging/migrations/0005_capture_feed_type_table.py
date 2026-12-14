"""A feed out from a message keeps its feed type as a key to the yard's
feed type (billing 0033), not as a fixed word."""

import django.db.models.deletion
from django.db import migrations, models

NAMES = {
    'hay': 'Hay', 'haylage': 'Haylage', 'straw': 'Straw', 'hard_feed': 'Hard Feed',
    'supplements': 'Supplements', 'other': 'Other',
}


def to_table(apps, schema_editor):
    db = schema_editor.connection.alias
    Capture = apps.get_model('messaging', 'Capture')
    FeedType = apps.get_model('billing', 'FeedType')
    rows = Capture.objects.using(db).exclude(feed_type='')
    for organisation_id, key in rows.values_list('organisation_id', 'feed_type').distinct():
        feed_type = FeedType.objects.using(db).filter(
            organisation_id=organisation_id, name=NAMES.get(key, '')).first()
        if feed_type is not None:
            rows.filter(organisation_id=organisation_id, feed_type=key).update(feed_kind_id=feed_type.pk)


def to_keys(apps, schema_editor):
    db = schema_editor.connection.alias
    Capture = apps.get_model('messaging', 'Capture')
    keys = {name.lower(): key for key, name in NAMES.items()}
    for row in Capture.objects.using(db).exclude(feed_kind=None).select_related('feed_kind').iterator():
        Capture.objects.using(db).filter(pk=row.pk).update(
            feed_type=keys.get(row.feed_kind.name.lower(), 'other'))


class Migration(migrations.Migration):

    dependencies = [
        ('messaging', '0004_notify_and_commands'),
        ('billing', '0033_feed_types_table'),
    ]

    operations = [
        migrations.AddField(
            model_name='capture',
            name='feed_kind',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='+', to='billing.feedtype'),
        ),
        migrations.RunPython(to_table, to_keys),
        migrations.RemoveField(model_name='capture', name='feed_type'),
        migrations.RenameField(model_name='capture', old_name='feed_kind', new_name='feed_type'),
    ]
