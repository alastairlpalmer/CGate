"""Fill a staging copy with made-up data (docs/STAGING.md).

    python manage.py setup_staging --admin-email you@example.com

Only with STAGING=True. It makes the sample yard (organisations/sample_yard.py)
if there is none, with you as its Administrator, and a demo login: a person
with the "Yard manager" role in the sample yard only, with a password that
this command prints. Give the demo login to a tester or a reviewer. It
needs no two-step code (only Administrators do).

Run it again: it changes nothing, and says what is there.
A database with horses in another yard is refused: in a new staging copy,
only the sample yard has horses, so it can be the live database.
``--other-yards-ok`` is for a staging copy where the other yards are also
made up.
``--new-password`` gives the demo login a new password (the old one stops).
"""

import string

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.crypto import get_random_string

from organisations.context import organisation_context
from organisations.models import Organisation
from organisations.new_yard import invite_link
from organisations.roles import set_role
from organisations.sample_yard import SAMPLE_NAME, create_sample_yard

DEMO_ROLE = 'Yard manager'
# Letters and digits, but not 0, 1, i, l, o, I, L or O: the password is read
# from a screen and typed.
PASSWORD_CHARACTERS = ''.join(c for c in string.ascii_letters + string.digits if c not in '01ilIoOL')


class Command(BaseCommand):
    help = 'Fill a staging copy (STAGING=True) with the sample yard and a demo login.'

    def add_arguments(self, parser):
        parser.add_argument('--admin-email', default='', help='Who gets the Administrator role in the sample yard.')
        parser.add_argument('--demo-email', default='demo@example.com', help='The sign-in of the demo login.')
        parser.add_argument('--new-password', action='store_true', help='Give the demo login a new password.')
        parser.add_argument(
            '--other-yards-ok', action='store_true',
            help='Go on when the database has yards other than the sample yard (made-up yards only).',
        )

    def handle(self, *args, **options):
        if not getattr(settings, 'STAGING', False):
            raise CommandError('This is not a staging copy (STAGING is not True). Nothing was changed.')

        others = self.yards_with_horses()
        if others and not options['other_yards_ok']:
            names = ', '.join(others[:5]) + (' and more' if len(others) > 5 else '')
            raise CommandError(
                f'This database has horses in {len(others)} yard(s) that are not the sample yard: {names}. '
                'In a new staging copy, only the sample yard has horses. Check that DATABASE_URL is the '
                'staging database. If these yards are made up too, add --other-yards-ok. Nothing was changed.'
            )

        yard = Organisation.objects.filter(name=SAMPLE_NAME).order_by('pk').first()
        if yard is None:
            try:
                yard, person, made = create_sample_yard(administrator_email=options['admin_email'])
            except ValueError as error:
                raise CommandError(str(error)) from error
            self.stdout.write(self.style.SUCCESS(f'Made the sample yard {yard.pk}: {yard.name} ({yard.slug}).'))
            if person is not None and made:
                self.stdout.write(f'Send {person.email} this link to set a password: {invite_link(person)}')
        else:
            self.stdout.write(f'The sample yard is there: {yard.pk}, {yard.name} ({yard.slug}).')

        email = options['demo_email'].strip().lower()
        password = self.demo_login(yard, email, new_password=options['new_password'])
        if password:
            self.stdout.write(self.style.SUCCESS('The demo login:'))
            self.stdout.write(f'  Email:    {email}')
            self.stdout.write(f'  Password: {password}')
            self.stdout.write('Keep it in your password manager. It is not shown again.')
        else:
            self.stdout.write(f'The demo login {email} is there. --new-password gives it a new password.')

    @staticmethod
    def yards_with_horses():
        """The names of the yards, other than the sample yard, with horses."""
        from core.models import Horse

        ids = (
            Horse._base_manager.exclude(organisation__name=SAMPLE_NAME)
            .values_list('organisation_id', flat=True).distinct()
        )
        return list(Organisation.objects.filter(pk__in=ids).order_by('pk').values_list('name', flat=True))

    def demo_login(self, yard, email, *, new_password):
        """Make the demo login, or give it a new password. Returns the new
        password, or '' when nothing changed."""
        from core.models import Role

        role = Role._base_manager.filter(organisation_id=yard.pk, name=DEMO_ROLE).first()
        if role is None:
            raise CommandError(f'The sample yard has no "{DEMO_ROLE}" role.')
        User = get_user_model()
        person = User.objects.filter(email__iexact=email).first()
        if person is not None and person.memberships.exclude(organisation_id=yard.pk).exists():
            raise CommandError(f'{email} is a person of another yard. Choose another --demo-email.')
        if person is not None and not new_password:
            return ''
        password = get_random_string(16, PASSWORD_CHARACTERS)
        with transaction.atomic(), organisation_context(yard):
            if person is None:
                # In the sample yard's context: the new person is a member
                # of it only (organisations/signals.py).
                person = User(username=email, email=email, first_name='Demo', last_name='Login')
            person.set_password(password)
            person.is_active = True
            person.save()
            set_role(person, role)
        return password
