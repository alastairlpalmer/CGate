"""Feed types become a table: each yard adds, renames and removes its own.

Before, a feed record stored a fixed key ('hay', 'straw' ...). This
migration gives every yard the starting types, then points each feed out
and each stock entry at the type of its own yard with that key. No record
is lost or changed in any other way.
"""

import django.db.models.deletion
import django.db.models.functions.text
from django.db import migrations, models

import organisations.fields

# (old key, name, cost category): billing.models.DEFAULT_FEED_TYPES on the
# day of this migration. Copied, so a later change there does not change
# what this migration does.
DEFAULTS = (
    ('hay', 'Hay', 'hay'),
    ('haylage', 'Haylage', 'hay'),
    ('straw', 'Straw', 'straw'),
    ('hard_feed', 'Hard Feed', 'feed'),
    ('supplements', 'Supplements', 'supplements'),
    ('other', 'Other', 'feed'),
)
NAMES = {key: name for key, name, _category in DEFAULTS}
OLD_CHOICES = [(key, name) for key, name, _category in DEFAULTS]


def _types_of(FeedType, organisation_id, db):
    """{old key: type id} for one yard, made where missing."""
    found = {}
    for key, name, category in DEFAULTS:
        feed_type = FeedType.objects.using(db).filter(organisation_id=organisation_id, name=name).first()
        if feed_type is None:
            feed_type = FeedType.objects.using(db).create(
                organisation_id=organisation_id, name=name, cost_category=category)
        found[key] = feed_type.pk
    return found


def to_table(apps, schema_editor):
    db = schema_editor.connection.alias
    Organisation = apps.get_model('organisations', 'Organisation')
    FeedType = apps.get_model('billing', 'FeedType')
    FeedOut = apps.get_model('billing', 'FeedOut')
    FeedStock = apps.get_model('billing', 'FeedStock')
    for organisation_id in Organisation.objects.using(db).values_list('pk', flat=True):
        types = _types_of(FeedType, organisation_id, db)
        for model in (FeedOut, FeedStock):
            rows = model.objects.using(db).filter(organisation_id=organisation_id)
            # order_by(): with the model's ordering ('-date') in the query,
            # distinct() gives a key once for each date, and the same rows
            # are then updated again. On PostgreSQL, a row updated twice in
            # one transaction queues the checks of its deferred foreign
            # keys, and the ALTER TABLE below then fails ("pending trigger
            # events").
            for key in rows.order_by().values_list('feed_type', flat=True).distinct():
                if key not in types:
                    # Not a key that the app ever had: keep it as its own type.
                    made = FeedType.objects.using(db).create(
                        organisation_id=organisation_id, name=(key or 'Other').replace('_', ' ').title()[:60])
                    types[key] = made.pk
                rows.filter(feed_type=key).update(feed_kind_id=types[key])
    _run_deferred_checks(schema_editor)


def _run_deferred_checks(schema_editor):
    """Run now the foreign key checks that wait for the end of the transaction.

    PostgreSQL does not let this migration alter a table that has checks
    still waiting, and the schema changes come after the data changes.
    """
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


def to_keys(apps, schema_editor):
    """Back: each record gets the old key of its type's name ('other' if none)."""
    db = schema_editor.connection.alias
    FeedOut = apps.get_model('billing', 'FeedOut')
    FeedStock = apps.get_model('billing', 'FeedStock')
    keys = {name.lower(): key for key, name in NAMES.items()}
    for model in (FeedOut, FeedStock):
        for row in model.objects.using(db).select_related('feed_kind').iterator():
            key = keys.get(row.feed_kind.name.lower(), 'other') if row.feed_kind_id else 'other'
            model.objects.using(db).filter(pk=row.pk).update(feed_type=key)
    _run_deferred_checks(schema_editor)


class Migration(migrations.Migration):

    dependencies = [
        ('billing', '0032_feed_type_straw'),
        ('organisations', '0002_default_organisation'),
    ]

    operations = [
        migrations.CreateModel(
            name='FeedType',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=60)),
                ('cost_category', models.CharField(
                    choices=[
                        ('hay', 'Hay'), ('straw', 'Straw/Bedding'), ('feed', 'Feed'), ('supplements', 'Supplements'),
                        ('staff', 'Staff/Wages'), ('rent', 'Rent/Lease'), ('fuel', 'Fuel'), ('utilities', 'Utilities'),
                        ('repairs', 'Repairs/Maintenance'), ('insurance', 'Insurance'), ('equipment', 'Equipment'),
                        ('professional', 'Professional Services'), ('other', 'Other'),
                    ],
                    default='feed', max_length=20, verbose_name='costs go to')),
                ('is_active', models.BooleanField(default=True, verbose_name='in use')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('organisation', models.ForeignKey(
                    db_default=1,
                    default=organisations.fields.current_or_default_organisation_id,
                    editable=False,
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='+',
                    to='organisations.organisation',
                    verbose_name='organisation',
                )),
            ],
            options={
                'ordering': ['name'],
                'constraints': [
                    models.UniqueConstraint(
                        django.db.models.functions.text.Lower('name'), models.F('organisation'),
                        name='feedtype_one_name_in_yard',
                        violation_error_message='Your yard has a feed type with this name.',
                    ),
                ],
            },
        ),
        migrations.AddField(
            model_name='feedout',
            name='feed_kind',
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='billing.feedtype'),
        ),
        migrations.AddField(
            model_name='feedstock',
            name='feed_kind',
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.PROTECT, related_name='+', to='billing.feedtype'),
        ),
        migrations.RunPython(to_table, to_keys),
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
