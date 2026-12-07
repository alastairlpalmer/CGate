# A barn's capacity is its number of stables in use
# (core.stables.sync_barn_capacity). A stable taken out of use from the
# admin, or by a script, left the number behind: a barn could show "0/8"
# beside "0 of 7 stables". The models now keep the two in step; this
# puts right the barns saved before that. A barn with no stables keeps
# the number it was given.

from django.db import migrations
from django.db.models import Count, Q


def sync_capacity(apps, schema_editor):
    Location = apps.get_model('core', 'Location')
    barns = (
        Location.objects.filter(location_type='barn')
        .annotate(
            stables_total=Count('stables', filter=Q(stables__is_gap=False)),
            stables_in_use=Count('stables', filter=Q(stables__is_gap=False, stables__in_use=True)),
        )
        .filter(stables_total__gt=0)
    )
    for barn in barns:
        if barn.capacity != barn.stables_in_use:
            Location.objects.filter(pk=barn.pk).update(capacity=barn.stables_in_use)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0077_horse_photo_vet_category"),
    ]

    operations = [
        migrations.RunPython(sync_capacity, migrations.RunPython.noop),
    ]
