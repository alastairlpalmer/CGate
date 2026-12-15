"""Management commands that work on one yard's data (wave 2, step 2).

A command class that starts with ``YardCommandMixin`` takes
``--organisation`` (the yard's id or slug) and runs with that yard
current (organisations/context.py), so it reads and makes only that
yard's rows. With one yard on the platform, the option can be left out.

``organisations/tests/test_background.py`` checks that each project
command is a yard command or is in ``INSTALL_WIDE_COMMANDS``.
"""

from django.core.management.base import CommandError

from .context import organisation_context

# Commands for the whole platform: no yard data, or all of it.
INSTALL_WIDE_COMMANDS = frozenset({
    'backup',  # the whole database
    'check_analytics',
    'create_sample_yard',  # makes a yard
    'create_yard',  # makes a yard
    'mfa_reset',  # a person, who can be in more than one yard
    'migrate',  # every yard's rows: a data migration changes them all
    'migrate_media_to_s3',  # every file
    'restore_test',
    'schema_check',
    'setup_review_login',  # a login in a demo yard, for Apple's reviewer
    'setup_staging',  # makes the sample yard and a demo login (staging only)
    'start_audit_trail',  # runs on each deploy: the history of every yard
    'starting_data',  # compares organisation 1 with the starting data of a new yard
    'telegram_webhook',  # one bot for the platform
    'wait_for_migrations',
})


def find_yard(value):
    """The Organisation for ``--organisation`` (an id or a slug).

    With no value: the only yard, or an error when there is more than one,
    so that a command never works on the wrong yard by default.
    """
    from .models import Organisation

    if value in (None, ''):
        yards = list(Organisation.objects.order_by('pk')[:2])
        if len(yards) == 1:
            return yards[0]
        if not yards:
            raise CommandError('There is no yard (organisation). Run migrate first.')
        raise CommandError('There is more than one yard. Name one with --organisation (its id or slug).')
    value = str(value).strip()
    lookup = {'pk': int(value)} if value.isdigit() else {'slug': value}
    try:
        return Organisation.objects.get(**lookup)
    except Organisation.DoesNotExist:
        raise CommandError(f'No yard has the id or slug {value!r}.') from None


class YardCommandMixin:
    """Put first in a command's bases: ``class Command(YardCommandMixin, BaseCommand)``."""

    def create_parser(self, prog_name, subcommand, **kwargs):
        parser = super().create_parser(prog_name, subcommand, **kwargs)
        parser.add_argument(
            '--organisation',
            help='The yard to work on: its id or slug. Needed when there is more than one yard.',
        )
        return parser

    def execute(self, *args, **options):
        self.organisation = find_yard(options.get('organisation'))
        with organisation_context(self.organisation):
            return super().execute(*args, **options)
