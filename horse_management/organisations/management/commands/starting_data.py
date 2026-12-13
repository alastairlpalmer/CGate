"""Check or write organisations/starting_data.json (organisations/new_yard.py).

    python manage.py starting_data --check   (CI, after the migrations of an empty database)
    python manage.py starting_data --write   (after a migration that seeds rows)

It compares the file with the rows of organisation 1, so run it on a
database that has only had its migrations.
"""

import json

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError

from organisations.context import all_organisations
from organisations.models import DEFAULT_ORGANISATION_ID
from organisations.new_yard import STARTING_DATA_FILE, STARTING_MODELS, rows_of, starting_data


def yard_models_with_rows():
    """The labels of the yard models that have rows in this database."""
    labels = []
    with all_organisations():
        for model in apps.get_models():
            if not any(field.name == 'organisation' for field in model._meta.concrete_fields):
                continue
            if model._meta.label == 'core.BusinessSettings' or model._meta.app_label == 'organisations':
                continue  # made for each yard by set_up_yard, or the yard itself
            if model._meta.model_name.startswith('historical'):
                continue  # the history of the rows above
            if model._base_manager.exists():
                labels.append(model._meta.label)
    return sorted(labels)


class Command(BaseCommand):
    help = 'Check (or write) the starting data that a new yard gets.'

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--check', action='store_true')
        group.add_argument('--write', action='store_true')

    def handle(self, *args, **options):
        unknown = [label for label in yard_models_with_rows() if label not in STARTING_MODELS]
        if unknown:
            raise CommandError(
                'The migrations make rows of ' + ', '.join(unknown) + ', which a new yard does not get. '
                'Add them to STARTING_MODELS in organisations/new_yard.py.'
            )
        with all_organisations():
            rows = rows_of(DEFAULT_ORGANISATION_ID)
        if options['write']:
            STARTING_DATA_FILE.write_text(json.dumps(rows, indent=1) + '\n', encoding='utf-8')
            self.stdout.write(f'Wrote {STARTING_DATA_FILE.name}.')
            return
        if rows != starting_data():
            raise CommandError(
                f'{STARTING_DATA_FILE.name} is not the same as the rows that the migrations make. '
                'Run "manage.py starting_data --write" on a database that has only had its migrations.'
            )
        self.stdout.write(self.style.SUCCESS('The starting data of a new yard is up to date.'))
