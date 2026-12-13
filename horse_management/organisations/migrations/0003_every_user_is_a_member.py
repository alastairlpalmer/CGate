"""Every person of the install belongs to organisation 1.

Wave 0 made a membership only for each person with a role (UserRole).
Wave 1, step 2 shows a yard only its own people (organisations/people.py),
so each person who has a sign-in today must be a member of the one yard:
people with no role, an owner's portal sign-in, a superuser. A membership
gives no access by itself: the role does (core.permissions.access_map).
"""

from django.conf import settings
from django.db import migrations

DEFAULT_ORGANISATION_ID = 1


def add_every_user(apps, schema_editor):
    Membership = apps.get_model('organisations', 'Membership')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    db = schema_editor.connection.alias

    existing = set(
        Membership.objects.using(db)
        .filter(organisation_id=DEFAULT_ORGANISATION_ID)
        .values_list('user_id', flat=True)
    )
    Membership.objects.using(db).bulk_create([
        Membership(user_id=user_id, organisation_id=DEFAULT_ORGANISATION_ID)
        for user_id in User.objects.using(db).values_list('pk', flat=True)
        if user_id not in existing
    ])


class Migration(migrations.Migration):

    dependencies = [
        ('organisations', '0002_default_organisation'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # Going back keeps the rows: a membership with no role gives no access.
        migrations.RunPython(add_every_user, migrations.RunPython.noop),
    ]
