"""Postgres row-level security (organisations/rls.py).

These tests run on Postgres with ORGANISATION_RLS on (test_settings_pg, the
CI job test-postgres). Each one goes around the yard manager
(``_base_manager``, raw SQL), so that only Postgres can keep the yards
apart. On SQLite they are skipped: the yard manager's own tests
(test_managers.py, test_leaks.py) cover it there.
"""

import unittest

from django.conf import settings
from django.db import DatabaseError, connection, transaction
from django.test import TestCase, override_settings

from core.models import Horse, Location
from organisations import rls
from organisations.context import organisation_context
from organisations.models import Organisation

ON = connection.vendor == 'postgresql' and getattr(settings, 'ORGANISATION_RLS', False)


def _count(table):
    with connection.cursor() as cursor:
        cursor.execute(f'SELECT count(*) FROM {connection.ops.quote_name(table)}')  # nosec B608 - a table name of the app, quoted
        return cursor.fetchone()[0]


@unittest.skipUnless(ON, 'Row-level security: Postgres with ORGANISATION_RLS on only.')
class RowLevelSecurityTests(TestCase):

    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        with organisation_context(self.yard_a):
            Horse.objects.create(name='Comet')
            Horse.objects.create(name='Dancer')
        with organisation_context(self.yard_b):
            Horse.objects.create(name='Vixen')

    def test_the_test_user_cannot_bypass_it(self):
        # A superuser, or a user with BYPASSRLS, is never checked: then each
        # test below would pass for the wrong reason.
        with connection.cursor() as cursor:
            cursor.execute('SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user')
            self.assertEqual(cursor.fetchone(), (False, False))

    def test_each_yard_table_has_it_on_with_the_policy(self):
        tables = rls.yard_tables()
        self.assertGreater(len(tables), 100)  # the yard models and their history tables
        with connection.cursor() as cursor:
            cursor.execute(
                'SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace '
                "WHERE n.nspname = current_schema() AND c.relrowsecurity AND c.relforcerowsecurity"
            )
            forced = {row[0] for row in cursor.fetchall()}
            cursor.execute('SELECT tablename FROM pg_policies WHERE policyname = %s', [rls.POLICY])
            with_policy = {row[0] for row in cursor.fetchall()}
        names = {table for table, _ in tables}
        self.assertEqual(names - forced, set())
        self.assertEqual(names - with_policy, set())
        self.assertIn('core_horse', names)
        self.assertIn('core_historicalhorse', names)
        self.assertIn('core_auditevent', names)
        self.assertNotIn('organisations_membership', names)

    def test_a_second_run_changes_nothing(self):
        self.assertEqual(rls.ensure_policies(), [])

    def test_the_check_before_a_reviewer_login_passes(self):
        # setup_review_login: the database keeps the yards apart.
        self.assertEqual(rls.problems(), [])
        with override_settings(ORGANISATION_RLS=False):
            self.assertEqual(rls.problems(), ['ORGANISATION_RLS is not True.'])

    def test_raw_sql_sees_only_the_current_yard(self):
        with organisation_context(self.yard_b):
            self.assertEqual(_count('core_horse'), 1)
        with organisation_context(self.yard_a):
            self.assertEqual(_count('core_horse'), 2)

    def test_the_base_manager_sees_only_the_current_yard(self):
        with organisation_context(self.yard_b):
            self.assertEqual(list(Horse._base_manager.values_list('name', flat=True)), ['Vixen'])

    def test_a_history_table_sees_only_the_current_yard(self):
        with organisation_context(self.yard_b):
            self.assertEqual(
                sorted(Horse.history.values_list('name', flat=True)), ['Vixen'])

    def test_with_no_current_yard_it_sees_every_yard(self):
        # As the yard manager in its warn and quiet modes (waves 0 to 2).
        self.assertEqual(_count('core_horse'), 3)

    @override_settings(ORGANISATION_SCOPE='strict')
    def test_in_strict_mode_with_no_current_yard_it_sees_none(self):
        self.assertEqual(_count('core_horse'), 0)

    def test_a_write_to_another_yard_is_refused(self):
        # bulk_create sends no signal: the save guard does not see it.
        with organisation_context(self.yard_b), self.assertRaises(DatabaseError), transaction.atomic():
            Location.objects.bulk_create([Location(name='Taken', site='A', organisation=self.yard_a)])
        self.assertFalse(Location._base_manager.filter(name='Taken').exists())

    def test_an_update_of_another_yard_s_rows_changes_none(self):
        with organisation_context(self.yard_b):
            changed = Horse._base_manager.filter(name='Comet').update(name='Taken')
        self.assertEqual(changed, 0)
        self.assertTrue(Horse._base_manager.filter(name='Comet').exists())

    def test_the_yard_is_read_for_each_statement_in_a_transaction(self):
        with transaction.atomic():
            with organisation_context(self.yard_b):
                self.assertEqual(_count('core_horse'), 1)
            with organisation_context(self.yard_a):
                self.assertEqual(_count('core_horse'), 2)
            self.assertEqual(_count('core_horse'), 3)

    def test_a_savepoint_rolls_back_after_an_error(self):
        # ROLLBACK TO SAVEPOINT runs in a failed transaction: nothing may be
        # sent in front of it.
        with organisation_context(self.yard_b):
            with self.assertRaises(DatabaseError), transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute('SELECT 1 / 0')
            self.assertEqual(Horse.objects.count(), 1)


class RowLevelSecurityRulesTests(unittest.TestCase):
    """The parts that need no database."""

    def test_the_yard_is_set_only_in_front_of_row_statements(self):
        sent = []

        def execute(sql, params, many, context):
            sent.append(sql)

        for sql in ('SELECT 1', ' (SELECT 1) UNION (SELECT 2)', 'WITH x AS (SELECT 1) SELECT * FROM x',
                    'insert into t values (1)', 'UPDATE t SET a = 1', 'DELETE FROM t'):
            rls.with_current_yard(execute, sql, None, False, {})
            self.assertTrue(sent[-1].startswith("SELECT set_config('app.current_organisation'"), sql)
            self.assertTrue(sent[-1].endswith(sql))
        for sql in ('SAVEPOINT "s1"', 'ROLLBACK TO SAVEPOINT "s1"', 'RELEASE SAVEPOINT "s1"',
                    'SET TIME ZONE UTC', 'CREATE TABLE t (a int)', 'EXPLAIN SELECT 1'):
            rls.with_current_yard(execute, sql, None, False, {})
            self.assertEqual(sent[-1], sql)

    def test_the_value_for_each_case(self):
        with organisation_context(7):
            self.assertIn("'app.current_organisation', '7', true", rls._setting_sql())
            self.assertIn("'app.all_organisations', 'off', true", rls._setting_sql())
        self.assertIn("'app.all_organisations', 'on', true", rls._setting_sql())
        with override_settings(ORGANISATION_SCOPE='strict'):
            self.assertIn("'app.all_organisations', 'off', true", rls._setting_sql())
