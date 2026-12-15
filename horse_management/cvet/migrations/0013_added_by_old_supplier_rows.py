"""Who added the old records that a supplier made (docs/TIMELINE_ADDED_BY_PLAN.md).

health 0025 gave the records a ``created_by``, empty on each old row. Two kinds
of old row show who made them in other data:

* A farrier record with a ``provider_visit`` came from the farrier page.
  Only the farrier page opens a visit, with the farrier's login as its
  ``created_by``.
* A vaccination or a vet visit in a C-vet note's ``yard_records`` came
  from C-vet. The note's ``author`` is the vet's login.

All other old rows stay empty: the app does not know who added them.
The rows change in this migration, the tables in health 0025 (on
Postgres, a table cannot change in the transaction that updated its rows).

It is a cvet migration because only the cvet app may read the clinical
notes (docs/C_VET_PLAN.md, section 3). The farrier rows are here too, so
that one migration fills all the old supplier rows.
"""

from django.db import migrations
from django.db.models import OuterRef, Subquery


def fill(apps, schema_editor):
    db = schema_editor.connection.alias
    FarrierVisit = apps.get_model('health', 'FarrierVisit')
    ProviderVisit = apps.get_model('health', 'ProviderVisit')
    Vaccination = apps.get_model('health', 'Vaccination')
    VetVisit = apps.get_model('health', 'VetVisit')
    ClinicalNote = apps.get_model('cvet', 'ClinicalNote')

    FarrierVisit.objects.using(db).filter(
        created_by__isnull=True, provider_visit__isnull=False,
    ).update(created_by=Subquery(
        ProviderVisit.objects.using(db).filter(pk=OuterRef('provider_visit_id')).values('created_by')[:1]
    ))

    notes = ClinicalNote.objects.using(db).filter(author__isnull=False).exclude(yard_records={})
    for note in notes.only('author_id', 'yard_records').iterator():
        records = note.yard_records or {}
        visit = records.get('vet_visit')
        if visit:
            VetVisit.objects.using(db).filter(pk=visit, created_by__isnull=True).update(
                created_by_id=note.author_id)
        vaccinations = [pk for pk in records.get('vaccinations') or [] if pk]
        if vaccinations:
            Vaccination.objects.using(db).filter(pk__in=vaccinations, created_by__isnull=True).update(
                created_by_id=note.author_id)

    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('SET CONSTRAINTS ALL IMMEDIATE')


class Migration(migrations.Migration):

    dependencies = [
        ('cvet', '0012_organisation_key'),
        ('health', '0025_added_by'),
    ]

    operations = [
        # Going back leaves the rows as they are: health 0025 going back drops the field.
        migrations.RunPython(fill, migrations.RunPython.noop),
    ]
