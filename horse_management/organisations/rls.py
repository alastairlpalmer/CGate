"""Postgres row-level security (RLS) on each yard table (wave 1, step 5).

The second guard, under the yard manager (organisations/managers.py). The
yard manager adds the yard to each query that Django makes. RLS makes
Postgres itself refuse another yard's rows: a query that skips the yard
manager (``_base_manager``, raw SQL, a history table) then finds no row
of another yard, and a write of another yard's row fails.

Each table with an ``organisation`` key (the yard models, their history
tables, ``AuditEvent`` and ``FailedTask``) gets:

- RLS on, and forced: the table's owner is checked too. (A superuser, or
  a user with BYPASSRLS, is never checked: the app must not use one.)
- One policy, ``organisation_isolation``: a row is seen, and written, only
  when its ``organisation`` is the current yard, or when the app reads all
  yards (``app.all_organisations`` is ``on``).

Each statement that the app sends sets the two values first, in the same
transaction (``set_config(..., true)``), from the current yard of
organisations.context:

- a current yard: that yard only;
- no current yard: all yards, as the yard manager reads them in its
  ``warn`` and ``quiet`` modes (waves 0 to 2). In ``strict`` mode
  (wave 3): no yard, so no row.

The value is set for each statement, not for each connection: the
Supabase pooler gives each transaction to any client, so a value kept on
the connection would reach another request.

``ORGANISATION_RLS`` (settings) turns all of this on. It is off in
production until wave 3, which gives the app a database user that cannot
bypass RLS; CI runs the Postgres tests with it on and with such a user
(test_settings_pg). Turned on, it stays: a later ``migrate`` with the
setting off does not remove the policies.
"""

from django.conf import settings
from django.core import checks
from django.core.exceptions import FieldDoesNotExist
from django.db import DEFAULT_DB_ALIAS, connections

from . import registry
from .context import current_organisation_id, reads_all_organisations

POLICY = 'organisation_isolation'
CURRENT = 'app.current_organisation'
ALL = 'app.all_organisations'

# The statements that read or write rows. Others (SAVEPOINT, ROLLBACK TO
# SAVEPOINT, SET, DDL) need no yard, and one of them runs after an error,
# when the transaction refuses any other statement.
_ROW_STATEMENTS = frozenset({'SELECT', 'INSERT', 'UPDATE', 'DELETE', 'WITH'})

_ONE_YARD = (
    f"SELECT set_config('{CURRENT}', '{{}}', true), set_config('{ALL}', 'off', true); "
)
_ALL_YARDS = f"SELECT set_config('{CURRENT}', '', true), set_config('{ALL}', 'on', true); "
_NO_YARD = f"SELECT set_config('{CURRENT}', '', true), set_config('{ALL}', 'off', true); "


def is_on(connection):
    return connection.vendor == 'postgresql' and getattr(settings, 'ORGANISATION_RLS', False)


def condition(column):
    """The policy's rule for a table whose yard key is ``column``."""
    return (
        f"current_setting('{ALL}', true) = 'on' OR "
        f"{column} = nullif(current_setting('{CURRENT}', true), '')::bigint"
    )


def yard_tables():
    """(table, yard key column) of each project model with an ``organisation`` key."""
    tables = set()
    for model in registry.project_models():
        if model._meta.proxy or not model._meta.managed:
            continue
        if registry.group_of(model) not in registry.KEY_GROUPS:
            continue
        try:
            field = model._meta.get_field(registry.KEY_FIELD)
        except FieldDoesNotExist:
            continue
        tables.add((model._meta.db_table, field.column))
    return sorted(tables)


def _setting_sql():
    organisation_id = current_organisation_id()
    if organisation_id is not None:
        return _ONE_YARD.format(int(organisation_id))
    if reads_all_organisations():
        return _ALL_YARDS  # organisations.context.all_organisations
    if getattr(settings, 'ORGANISATION_SCOPE', 'warn') == 'strict':
        return _NO_YARD
    return _ALL_YARDS


def _first_word(sql):
    words = sql[:30].lstrip(' \t\r\n(').split(None, 1)
    return words[0].upper() if words else ''


def with_current_yard(execute, sql, params, many, context):
    """A database execute wrapper: the yard is set in front of each statement
    that reads or writes rows.

    psycopg2 sends the two statements as one message; Postgres runs them as
    one transaction (or inside the open one), so the value holds for the
    statement and ends with its transaction.
    """
    if isinstance(sql, str) and _first_word(sql) in _ROW_STATEMENTS:
        sql = _setting_sql() + sql
    return execute(sql, params, many, context)


def install(sender, connection, **kwargs):
    """connection_created: add the wrapper to each new Postgres connection."""
    if is_on(connection) and with_current_yard not in connection.execute_wrappers:
        connection.execute_wrappers.append(with_current_yard)


def ensure_policies(using=DEFAULT_DB_ALIAS):
    """RLS on, forced, with the policy, for each yard table that lacks it.

    Only what is missing is changed, so a ``migrate`` with nothing new
    takes no table lock.
    """
    connection = connections[using]
    if not is_on(connection):
        return []
    quote = connection.ops.quote_name
    changed = []
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity FROM pg_class c "
            "JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = current_schema() AND c.relkind = 'r'"
        )
        state = {name: (on, forced) for name, on, forced in cursor.fetchall()}
        cursor.execute(
            "SELECT tablename FROM pg_policies WHERE schemaname = current_schema() AND policyname = %s",
            [POLICY],
        )
        with_policy = {row[0] for row in cursor.fetchall()}
        cursor.execute(
            "SELECT table_name, column_name FROM information_schema.columns "
            "WHERE table_schema = current_schema()"
        )
        columns = set(cursor.fetchall())
        for table, column in yard_tables():
            if table not in state or (table, column) not in columns:
                # Not made in this database, or migrated back to before
                # its yard key.
                continue
            on, forced = state[table]
            if table not in with_policy:
                cursor.execute(
                    f'CREATE POLICY {POLICY} ON {quote(table)} '
                    f'USING ({condition(quote(column))}) WITH CHECK ({condition(quote(column))})'
                )
            if not on:
                cursor.execute(f'ALTER TABLE {quote(table)} ENABLE ROW LEVEL SECURITY')
            if not forced:
                cursor.execute(f'ALTER TABLE {quote(table)} FORCE ROW LEVEL SECURITY')
            if table not in with_policy or not on or not forced:
                changed.append(table)
    return changed


def ensure_policies_after_migrate(sender, using=DEFAULT_DB_ALIAS, **kwargs):
    """post_migrate (organisations app): after ``migrate`` and ``flush``."""
    ensure_policies(using)


@checks.register()
def check_server_side_cursors(app_configs, **kwargs):
    """A server-side cursor (``.iterator()``) sends its query inside
    ``DECLARE``, where the yard cannot be set in front of it."""
    if not getattr(settings, 'ORGANISATION_RLS', False):
        return []
    errors = []
    for alias, database in settings.DATABASES.items():
        if 'postgresql' in database.get('ENGINE', '') and not database.get('DISABLE_SERVER_SIDE_CURSORS'):
            errors.append(checks.Error(
                f'ORGANISATION_RLS needs DISABLE_SERVER_SIDE_CURSORS on the {alias!r} database.',
                id='organisations.E001',
            ))
    return errors
