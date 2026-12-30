"""Membership.two_step_excused: each yard decides who is excused from
two-step sign-in (core.mfa.mfa_required).

Before, an excuse (``core.MFAExemption``) was for the person, in every yard.
Each one is copied to the yard that gave it: the account events say which
yard that was. With no such event, it is the person's first yard. Another
yard of the person did not excuse them, so an Administrator there sets up
two-step sign-in at their next request. The old rows stay: they are what
the code of before reads.
"""

from django.db import migrations, models


def copy_excuses(apps, schema_editor):
    from organisations.context import all_organisations

    AuditEvent = apps.get_model('core', 'AuditEvent')
    MFAExemption = apps.get_model('core', 'MFAExemption')
    Membership = apps.get_model('organisations', 'Membership')
    db = schema_editor.connection.alias

    # all_organisations: with row-level security, a yard's account events are
    # found only in that yard, or with all yards.
    with all_organisations():
        for user_id in MFAExemption.objects.using(db).values_list('user_id', flat=True):
            memberships = Membership.objects.using(db).filter(user_id=user_id)
            yard_id = (
                AuditEvent.objects.using(db)
                .filter(target_user_id=user_id, action='mfa_exempted', organisation_id__isnull=False)
                .order_by('-created_at', '-pk').values_list('organisation_id', flat=True).first()
            )
            membership = memberships.filter(organisation_id=yard_id).first() if yard_id else None
            if yard_id is None:
                membership = memberships.order_by('pk').first()
            if membership is not None:
                memberships.filter(pk=membership.pk).update(two_step_excused=True)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0108_sign_in_phone'),
        ('organisations', '0007_demo_yard'),
    ]

    operations = [
        migrations.AddField(
            model_name=model,
            name='two_step_excused',
            field=models.BooleanField(
                db_default=False, default=False, verbose_name='excused from two-step sign-in',
            ),
        )
        for model in ('historicalmembership', 'membership')
    ] + [
        migrations.RunPython(copy_excuses, migrations.RunPython.noop),
    ]
