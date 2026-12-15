"""A sign-in for Apple's reviewer, in a demo yard (docs/MULTI_YARD_GO_LIVE.md, part 8).

    python manage.py setup_review_login --email review@your-domain

Apple's reviewer signs in to the live platform from the TestFlight build.
The login is a person of a demo yard only (``Organisation.is_demo``: the
Sample Yard), with a role that cannot add people or send invoices
(organisations/demo.py). The demo yard's email goes only to its own people
(core/outbound.py).

The command refuses to make the login until the database itself keeps the
yards apart: row-level security on, with an app database user that it
checks (wave 3, part 5 of the guide; organisations.rls.problems). Run it in
the shell of the web service, which uses that user.

- ``--new-password``: a new password for the login (the old one stops).
- ``--mark-demo``: mark the Sample Yard as a demo yard. For a Sample Yard
  made before demo yards were added.
- ``--off``: turn the login off after the review. Run it again without
  ``--off`` (and with ``--new-password``) to turn it on.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from organisations import rls
from organisations.commands import find_yard
from organisations.demo import DEMO_ROLE, demo_role, make_login
from organisations.models import DEFAULT_ORGANISATION_ID, Organisation
from organisations.sample_yard import SAMPLE_NAME


class Command(BaseCommand):
    help = "Make a sign-in in a demo yard for Apple's reviewer, or turn it off."

    def add_arguments(self, parser):
        parser.add_argument('--email', required=True, help='The sign-in. Use an address of your own domain.')
        parser.add_argument('--role', default=DEMO_ROLE, help=f'A role of the demo yard (default "{DEMO_ROLE}").')
        parser.add_argument('--yard', default='', help='The demo yard (id or slug), when there is more than one.')
        parser.add_argument('--new-password', action='store_true', help='Give the login a new password.')
        parser.add_argument(
            '--mark-demo', action='store_true',
            help=f'Mark the yard ("{SAMPLE_NAME}", or --yard) as a demo yard first.',
        )
        parser.add_argument('--off', action='store_true', help='Turn the login off (after the review).')

    def handle(self, *args, **options):
        email = options['email'].strip().lower()
        if '@' not in email:
            raise CommandError(f'"{email}" is not an email address.')
        if options['off']:
            self.turn_off(email)
            return

        self.check_the_database()
        yard = self.find_demo_yard(options['yard'], mark=options['mark_demo'])
        role = demo_role(yard, options['role'])
        person = get_user_model().objects.filter(email__iexact=email).first()
        if person is not None and not person.is_active and not options['new_password']:
            raise CommandError(f'The login {email} is off. Add --new-password to turn it on with a new password.')
        password = make_login(
            yard, email, role, new_password=options['new_password'],
            first_name='App', last_name='Review',
        )
        if not password:
            self.stdout.write(
                f'The login {email} is there, in {yard.name}. '
                '--new-password gives it a new password.'
            )
            return
        self.stdout.write(self.style.SUCCESS(f'The review login, in {yard.name} ({yard.slug}), role "{role.name}":'))
        self.stdout.write(f'  Email:    {email}')
        self.stdout.write(f'  Password: {password}')
        self.stdout.write(
            'Put both in App Store Connect: TestFlight, Test Information, Sign-in required. '
            'Keep them in your password manager. The password is not shown again.'
        )

    def check_the_database(self):
        """Refuse unless RLS keeps the yards apart. A staging copy has only
        made-up yards (docs/STAGING.md): there it is not needed."""
        if getattr(settings, 'STAGING', False):
            return
        found = rls.problems()
        if found:
            raise CommandError(
                'The database does not keep the yards apart yet, so a person from outside must not '
                'sign in to it: ' + ' '.join(found) + ' Do part 5 of docs/MULTI_YARD_GO_LIVE.md first '
                '(wave 3), then run this in the shell of the web service. Nothing was changed.'
            )

    def find_demo_yard(self, value, *, mark):
        if mark:
            yard = self.mark_demo(value)
        elif value:
            yard = find_yard(value)
            if not yard.is_demo:
                raise CommandError(
                    f'{yard.name} is not a demo yard. Only a demo yard has made-up data. '
                    'Nothing was changed.'
                )
        else:
            yards = list(Organisation.objects.filter(is_demo=True).order_by('pk')[:2])
            if not yards:
                raise CommandError(
                    'There is no demo yard. Make one with: python manage.py create_sample_yard '
                    f'--admin-email <your email>. For a "{SAMPLE_NAME}" made before demo yards, '
                    'add --mark-demo. Nothing was changed.'
                )
            if len(yards) > 1:
                raise CommandError('There is more than one demo yard. Name one with --yard (its id or slug).')
            yard = yards[0]
        if yard.status not in Organisation.OPEN_STATUSES:
            raise CommandError(
                f'{yard.name} is {yard.get_status_display().lower()}: nobody can sign in to it. '
                'Start it again first (part 7 of the guide). Nothing was changed.'
            )
        return yard

    def mark_demo(self, value):
        """Mark the Sample Yard (or the yard ``value``) as a demo yard. Its
        email then goes only to its own people, so never a real yard."""
        if value:
            yard = find_yard(value)
        else:
            yards = list(Organisation.objects.filter(name=SAMPLE_NAME).order_by('pk')[:2])
            if len(yards) != 1:
                raise CommandError(
                    f'{len(yards)} yards have the name "{SAMPLE_NAME}". Name the yard with --yard. '
                    'Nothing was changed.'
                )
            yard = yards[0]
        if yard.pk == DEFAULT_ORGANISATION_ID:
            raise CommandError(f'{yard.name} is yard {yard.pk}, the first real yard. It cannot be a demo yard.')
        if not yard.is_demo:
            yard.is_demo = True
            yard.save(update_fields=['is_demo', 'updated_at'])  # the history keeps who and when
            self.stdout.write(f'{yard.name} ({yard.slug}) is now a demo yard: its email goes only to its own people.')
        return yard

    def turn_off(self, email):
        """Turn the login off. Only a person of demo yards only: this is
        not the way to turn off a real person."""
        person = get_user_model().objects.filter(email__iexact=email).first()
        if person is None:
            raise CommandError(f'Nobody has the sign-in {email}.')
        if person.memberships.exclude(organisation__is_demo=True).exists() or not person.memberships.exists():
            raise CommandError(f'{email} is not a person of demo yards only. Nothing was changed.')
        if not person.is_active:
            self.stdout.write(f'The login {email} is already off.')
            return
        person.is_active = False
        person.save(update_fields=['is_active'])
        self.stdout.write(self.style.SUCCESS(
            f'The login {email} is off. It cannot sign in, and its open sessions end. '
            'To turn it on again: the same command without --off, with --new-password.'
        ))
