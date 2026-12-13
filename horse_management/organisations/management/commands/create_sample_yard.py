"""Make the sample yard: a yard with made-up data (organisations/sample_yard.py).

    python manage.py create_sample_yard --admin-email you@example.com

The person with that email gets the Administrator role in it. A new person
gets an invitation link, printed here. Use the yard switcher to open it.
"""

from django.core.management.base import BaseCommand, CommandError

from organisations.new_yard import invite_link
from organisations.sample_yard import SAMPLE_NAME, create_sample_yard


class Command(BaseCommand):
    help = 'Make a yard with made-up horses, owners and records, to show and to learn the app.'

    def add_arguments(self, parser):
        parser.add_argument('--name', default=SAMPLE_NAME)
        parser.add_argument('--admin-email', default='', help='Who gets the Administrator role in it.')

    def handle(self, *args, **options):
        try:
            yard, person, made = create_sample_yard(
                name=options['name'], administrator_email=options['admin_email'],
            )
        except ValueError as error:
            raise CommandError(str(error)) from error
        self.stdout.write(self.style.SUCCESS(f'Made the sample yard {yard.pk}: {yard.name} ({yard.slug}).'))
        if person is not None and made:
            self.stdout.write(f'Send {person.email} this link to set a password: {invite_link(person)}')
        elif person is not None:
            self.stdout.write(f'{person.email} can open it with the yard switcher.')
