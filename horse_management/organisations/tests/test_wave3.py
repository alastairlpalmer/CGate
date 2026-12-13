"""Wave 3 deploy settings (docs/MULTI_YARD_GO_LIVE.md, part 5).

- MIGRATE_DATABASE_URL: the table owner, for ``migrate`` only.
- ``migrate`` runs with all yards current, also in strict mode.
"""

from unittest import mock

from django.core.management import call_command, get_commands
from django.core.management.commands.migrate import Command as DjangoMigrate
from django.test import SimpleTestCase

from horse_management.database_url import database_url_for
from organisations.context import reads_all_organisations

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
