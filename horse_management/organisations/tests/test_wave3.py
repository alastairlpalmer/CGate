"""Wave 3 deploy settings (docs/MULTI_YARD_GO_LIVE.md, part 5).

- MIGRATE_DATABASE_URL: the table owner, for ``migrate`` only.
- ``migrate`` runs with all yards current, also in strict mode.
"""

from unittest import mock

from django.core.management import call_command, get_commands
from django.core.management.commands.migrate import Command as DjangoMigrate
from django.test import SimpleTestCase, TestCase, override_settings

from horse_management.database_url import database_url_for
from organisations.context import all_organisations, reads_all_organisations

APP = 'postgres://cgate_app.ref:app@pooler:6543/postgres'
OWNER = 'postgres://postgres.ref:owner@pooler:5432/postgres'


class DatabaseUrlForTests(SimpleTestCase):

    def test_migrate_uses_the_owner(self):
        self.assertEqual(
            database_url_for(['manage.py', 'migrate', '--noinput'], APP, OWNER), OWNER,
        )

    def test_each_other_command_uses_the_app_user(self):
        for argv in (
            ['manage.py', 'start_audit_trail'],
            ['manage.py', 'wait_for_migrations'],
            ['manage.py', 'shell', '-c', 'migrate'],
            ['gunicorn', 'horse_management.wsgi:application'],
            ['celery', '-A', 'horse_management', 'worker'],
            ['manage.py'],
        ):
            with self.subTest(argv=argv):
                self.assertEqual(database_url_for(argv, APP, OWNER), APP)

    def test_no_owner_url_so_migrate_uses_the_app_url(self):
        self.assertEqual(database_url_for(['manage.py', 'migrate'], APP, ''), APP)
        self.assertIsNone(database_url_for(['manage.py', 'migrate'], None, ''))


class MigrateCommandTests(SimpleTestCase):

    def test_migrate_is_the_project_command(self):
        self.assertEqual(get_commands()['migrate'], 'organisations')

    def test_migrate_runs_with_all_yards(self):
        seen = []

        def handle(command, *args, **options):
            seen.append(reads_all_organisations())

        with mock.patch.object(DjangoMigrate, 'handle', handle):
            call_command('migrate', verbosity=0)
        self.assertEqual(seen, [True])
        self.assertFalse(reads_all_organisations())  # only while it runs


class PurgeInStrictModeTests(TestCase):
    """The nightly purge (an install-wide task) in strict mode."""

    def test_it_purges_old_rows_of_each_yard_in_that_yard(self):
        from datetime import date, timedelta
        from decimal import Decimal

        from django.utils import timezone

        from billing.models import ExtraCharge
        from core.models import Horse, Owner
        from core.tasks import purge_soft_deleted
        from organisations.context import organisation_context
        from organisations.models import Organisation

        old = timezone.now() - timedelta(days=400)
        charges = []
        for slug in ('east', 'west'):
            yard = Organisation.objects.create(name=slug.title(), slug=slug)
            with organisation_context(yard):
                charge = ExtraCharge.objects.create(
                    horse=Horse.objects.create(name=f'{slug} horse'),
                    owner=Owner.objects.create(name=f'{slug} owner'),
                    charge_type='vet', date=date(2026, 5, 20), description='Callout',
                    amount=Decimal('80.00'), split_by_ownership=False,
                )
                charge.soft_delete()
                ExtraCharge.all_objects.filter(pk=charge.pk).update(deleted_at=old)
                charges.append(charge.pk)

        with override_settings(ORGANISATION_SCOPE='strict'):
            counts = purge_soft_deleted()

        self.assertEqual(counts['ExtraCharge'], 2)
        with all_organisations():
            self.assertFalse(ExtraCharge.all_objects.filter(pk__in=charges).exists())


class NewRowWithNoYardTests(TestCase):
    """The yard of a new row that names no yard (organisations/fields.py)."""

    def test_the_current_yard(self):
        from core.models import Owner
        from organisations.context import organisation_context
        from organisations.models import Organisation

        yard = Organisation.objects.create(name='East', slug='east')
        with override_settings(ORGANISATION_SCOPE='strict'), organisation_context(yard):
            self.assertEqual(Owner(name='Cat').organisation_id, yard.pk)

    def test_strict_mode_refuses_a_new_row_with_no_yard(self):
        from core.models import Owner
        from organisations.managers import OrganisationNotSet

        with override_settings(ORGANISATION_SCOPE='strict'):
            with self.assertRaisesMessage(OrganisationNotSet, 'A new core.Owner row'):
                Owner(name='Cat')

    def test_all_yards_and_quiet_mode_give_organisation_1(self):
        from core.models import Owner

        with override_settings(ORGANISATION_SCOPE='strict'), all_organisations():
            self.assertEqual(Owner(name='Cat').organisation_id, 1)
        with override_settings(ORGANISATION_SCOPE='quiet'):
            self.assertEqual(Owner(name='Cat').organisation_id, 1)

    def test_warn_mode_logs_the_place_once(self):
        from core.models import Owner
        from organisations import managers

        managers._logged_call_sites.clear()
        with override_settings(ORGANISATION_SCOPE='warn'):
            with self.assertLogs('organisations.scope', 'WARNING') as logs:
                for _ in range(2):
                    Owner(name='Cat')
        self.assertEqual(len(logs.output), 1)
        self.assertIn('No current organisation: a new core.Owner row at organisations/tests/test_wave3.py:', logs.output[0])

    def test_reads_that_need_a_yard_do_not_warn(self):
        from organisations.fields import yard_or_default_id

        with override_settings(ORGANISATION_SCOPE='strict'):
            self.assertEqual(yard_or_default_id(), 1)
