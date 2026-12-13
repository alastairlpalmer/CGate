"""Make a new yard, with its starting data and its first Administrator.

    python manage.py create_yard "Hill Farm Livery" --admin-email sam@hillfarm.example

The yard starts in its trial. A new Administrator gets no email from this
command: it prints their invitation link, to send to them. (In the Django
admin, Organisations, Add, the invitation is emailed.)
"""

from django.core.management.base import BaseCommand, CommandError

from organisations.models import Organisation
from organisations.new_yard import create_yard, invite_link


class Command(BaseCommand):
    help = 'Make a new yard, with its starting roles, service items and work types.'

    def add_arguments(self, parser):
        parser.add_argument('name', help="The yard's business name.")
        parser.add_argument('--slug', default='', help='For links and support. Made from the name if left out.')
        parser.add_argument(
            '--status', default=Organisation.Status.TRIAL, choices=Organisation.Status.values,
        )
        parser.add_argument('--admin-email', default='', help='The first Administrator.')
        parser.add_argument('--admin-first-name', default='')
        parser.add_argument('--admin-last-name', default='')

    def handle(self, *args, **options):
        slug = options['slug'] or None
        if slug and Organisation.objects.filter(slug=slug).exists():
            raise CommandError(f'A yard has the slug {slug}.')
        try:
            yard, person, made = create_yard(
                options['name'].strip(), slug=slug, status=options['status'],
                administrator_email=options['admin_email'],
                first_name=options['admin_first_name'], last_name=options['admin_last_name'],
            )
        except ValueError as error:
            raise CommandError(str(error)) from error
        self.stdout.write(self.style.SUCCESS(f'Made yard {yard.pk}: {yard.name} ({yard.slug}), {yard.status}.'))
        if person is None:
            self.stdout.write('It has no Administrator yet: run it with --admin-email, or use the Django admin.')
        elif made:
            self.stdout.write(f'{person.email} is its Administrator. Send them this link to set a password:')
            self.stdout.write(invite_link(person))
        else:
            self.stdout.write(f'{person.email} already had a sign-in: they are now its Administrator too.')
