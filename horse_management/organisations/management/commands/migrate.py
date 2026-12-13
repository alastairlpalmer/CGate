"""``migrate``, with all yards current (wave 3).

A data migration reads and changes the rows of every yard. In strict mode
(``ORGANISATION_SCOPE``), and with row-level security on
(``ORGANISATION_RLS``, organisations/rls.py), a statement with no current
yard finds no row. Django's own ``migrate`` sets no yard, so a data
migration would then change nothing. This command is Django's ``migrate``,
run inside ``all_organisations()``: the same as in warn mode, where a
query with no yard reads every yard.
"""

from django.core.management.commands.migrate import Command as MigrateCommand

from organisations.context import all_organisations


class Command(MigrateCommand):

    def handle(self, *args, **options):
        with all_organisations():
            return super().handle(*args, **options)
