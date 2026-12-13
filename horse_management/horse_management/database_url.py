"""Which database URL a command uses (settings.DATABASES).

Wave 3 (docs/MULTI_YARD_GO_LIVE.md, part 3): the app connects as a
database user that cannot bypass row-level security (organisations/rls.py)
and does not own the tables. ``migrate`` makes and changes tables, so it
must connect as the owner: MIGRATE_DATABASE_URL, when it is set, is used
for ``migrate`` only. Each other command, and the web app, uses
DATABASE_URL.
"""


def database_url_for(argv, database_url, migrate_database_url=''):
    """The database URL for the command in ``argv`` (``sys.argv``)."""
    if migrate_database_url and argv[1:2] == ['migrate']:
        return migrate_database_url
    return database_url
