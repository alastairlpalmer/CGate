"""Wave 2, step 2: each yard claims its own run of a scheduled task
(core/jobs.py, organisations/background.py).

The rows there are now get yard 1 (the only yard). The runs of the
install-wide tasks then lose it: those tasks run once, with no yard.
"""

import django.db.models.deletion
import organisations.fields
from django.db import migrations, models


# organisations.background.INSTALL_WIDE_TASKS on 13 December 2026. A
# migration keeps its own copy: it must do the same thing later.
INSTALL_WIDE_TASKS = [
    'core.tasks.run_nightly_backup',
    'core.tasks.purge_soft_deleted',
    'marketing.tasks.delete_old_enquiries',
]


def install_wide_runs_have_no_yard(apps, schema_editor):
    ScheduledRun = apps.get_model('core', 'ScheduledRun')
    ScheduledRun.objects.filter(task_name__in=INSTALL_WIDE_TASKS).update(organisation=None)


def no_row_security_after_going_back(apps, schema_editor):
    """Back: with ORGANISATION_RLS on, the table has row-level security
    (organisations/rls.py). Dropping the yard key drops its policy, and a
    table with row-level security and no policy refuses every row."""
    if schema_editor.connection.vendor != 'postgresql':
        return
    table = schema_editor.quote_name('core_scheduledrun')
    schema_editor.execute(f'DROP POLICY IF EXISTS organisation_isolation ON {table}')
    schema_editor.execute(f'ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY')
    schema_editor.execute(f'ALTER TABLE {table} DISABLE ROW LEVEL SECURITY')


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0084_unique_rules_in_yard"),
        ("organisations", "0003_every_user_is_a_member"),
    ]

    operations = [
        # First, so that going back runs it last.
        migrations.RunPython(migrations.RunPython.noop, no_row_security_after_going_back),
        migrations.RemoveConstraint(
            model_name="scheduledrun",
            name="one_scheduled_run_per_day",
        ),
        migrations.AddField(
            model_name="scheduledrun",
            name="organisation",
            field=models.ForeignKey(
                db_default=1,
                default=organisations.fields.current_or_default_organisation_id,
                editable=False,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="organisations.organisation",
                verbose_name="organisation",
            ),
        ),
        migrations.AddConstraint(
            model_name="scheduledrun",
            constraint=models.UniqueConstraint(
                fields=("organisation", "task_name", "run_key"),
                name="one_scheduled_run_per_day_in_yard",
            ),
        ),
        migrations.AddConstraint(
            model_name="scheduledrun",
            constraint=models.UniqueConstraint(
                condition=models.Q(("organisation__isnull", True)),
                fields=("task_name", "run_key"),
                name="one_install_wide_run_per_day",
            ),
        ),
        # After the rules are added: an ALTER TABLE after an UPDATE in one
        # transaction can fail on Postgres (pending trigger events). Back:
        # nothing to do, as the column goes.
        migrations.RunPython(install_wide_runs_have_no_yard, migrations.RunPython.noop),
    ]
