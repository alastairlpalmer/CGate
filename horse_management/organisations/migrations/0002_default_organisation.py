"""Organisation 1: the yard that the install served before multi-tenancy.

Its name comes from BusinessSettings. Each person with a role (UserRole)
becomes a member of it, as organisations.signals does for a new role.
"""

from django.core.management.color import no_style
from django.db import migrations
from django.utils.text import slugify

DEFAULT_ORGANISATION_ID = 1
FALLBACK_NAME = 'My yard'


def create_default_organisation(apps, schema_editor):
    Organisation = apps.get_model('organisations', 'Organisation')
    Membership = apps.get_model('organisations', 'Membership')
    BusinessSettings = apps.get_model('core', 'BusinessSettings')
    UserRole = apps.get_model('core', 'UserRole')
    db = schema_editor.connection.alias

    organisation = Organisation.objects.using(db).filter(pk=DEFAULT_ORGANISATION_ID).first()
    if organisation is None:
        name = (
            BusinessSettings.objects.using(db).filter(pk=1)
            .values_list('business_name', flat=True).first()
            or FALLBACK_NAME
        )
        organisation = Organisation.objects.using(db).create(
            pk=DEFAULT_ORGANISATION_ID,
            name=name,
            slug=slugify(name)[:60].strip('-') or 'yard',
            status='active',
        )
        # PostgreSQL does not move the id counter for a row saved with an
        # explicit id. Without this, the next organisation would get id 1.
        statements = schema_editor.connection.ops.sequence_reset_sql(no_style(), [Organisation])
        for sql in statements:
            schema_editor.execute(sql)

    user_ids = UserRole.objects.using(db).values_list('user_id', flat=True)
    existing = set(
        Membership.objects.using(db).filter(organisation=organisation).values_list('user_id', flat=True)
    )
    Membership.objects.using(db).bulk_create([
        Membership(user_id=user_id, organisation=organisation)
        for user_id in user_ids
        if user_id not in existing
    ])


class Migration(migrations.Migration):

    dependencies = [
        ('organisations', '0001_initial'),
        ('core', '0080_owner_contact_and_sign_in'),
    ]

    operations = [
        # Going back removes the tables (0001), so this needs no undo.
        migrations.RunPython(create_default_organisation, migrations.RunPython.noop),
    ]
