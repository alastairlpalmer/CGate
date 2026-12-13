"""The role of each person moves onto their membership (wave 2, step 4).

A person then has one role in each yard. Access is read from the role in
the current yard (core.permissions.access_map). ``core.UserRole`` stays as
a copy of the role in organisation 1 until wave 3, so the code of before
this step still works if a deploy goes back.

A superuser no longer gets full access by itself (plan, wave 2, decision
1). So that no one loses access with this step, a superuser with no role
gets the Administrator role of organisation 1. If after that the yard has
no active Administrator, each active superuser becomes one.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

DEFAULT_ORGANISATION_ID = 1


def copy_roles(apps, schema_editor):
    Membership = apps.get_model('organisations', 'Membership')
    Role = apps.get_model('core', 'Role')
    UserRole = apps.get_model('core', 'UserRole')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    db = schema_editor.connection.alias

    def give(user_id, role):
        membership, _ = Membership.objects.using(db).get_or_create(
            user_id=user_id, organisation_id=role.organisation_id,
        )
        if membership.role_id != role.pk:
            membership.role_id = role.pk
            membership.save(update_fields=['role'])

    for assignment in UserRole.objects.using(db).select_related('role'):
        give(assignment.user_id, assignment.role)

    administrator = (
        Role.objects.using(db)
        .filter(organisation_id=DEFAULT_ORGANISATION_ID, is_system=True)
        .order_by('pk')
        .first()
    )
    if administrator is None:
        return  # a database with no seeded roles: nothing to give

    def make_administrator(user_ids):
        for user_id in user_ids:
            UserRole.objects.using(db).update_or_create(
                user_id=user_id, defaults={'role_id': administrator.pk},
            )
            give(user_id, administrator)

    superusers = User.objects.using(db).filter(is_superuser=True)
    with_role = UserRole.objects.using(db).values('user_id')
    make_administrator(superusers.exclude(pk__in=with_role).values_list('pk', flat=True))

    has_administrator = Membership.objects.using(db).filter(
        organisation_id=DEFAULT_ORGANISATION_ID,
        role__is_system=True,
        user__is_active=True,
    ).exists()
    if not has_administrator:
        make_administrator(superusers.filter(is_active=True).values_list('pk', flat=True))


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0086_files_in_yard_folder"),
        ("organisations", "0003_every_user_is_a_member"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="historicalmembership",
            name="role",
            field=models.ForeignKey(
                blank=True,
                db_constraint=False,
                null=True,
                on_delete=django.db.models.deletion.DO_NOTHING,
                related_name="+",
                to="core.role",
            ),
        ),
        migrations.AddField(
            model_name="membership",
            name="role",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="memberships",
                to="core.role",
            ),
        ),
        # Going back keeps the UserRole rows: they are the roles of before.
        migrations.RunPython(copy_roles, migrations.RunPython.noop),
    ]
