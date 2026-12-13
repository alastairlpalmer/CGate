"""A new yard: its starting data and its first Administrator (onboarding)."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from billing.models import ServiceItem
from core.models import BusinessSettings, Role
from core.roles_testutils import make_admin
from organisations.context import organisation_context
from organisations.models import DEFAULT_ORGANISATION_ID, Membership, Organisation
from organisations.new_yard import (
    add_starting_data,
    create_yard,
    invite_link,
    rows_of,
    starting_data,
    unique_slug,
)
from organisations.roles import role_in_yard
from training.models import WorkType

User = get_user_model()


class StartingDataTests(TestCase):

    def test_a_new_yard_gets_the_starting_rows(self):
        yard, _person, _made = create_yard('Hill Farm')
        self.assertEqual(rows_of(yard.pk), starting_data())
        self.assertEqual(yard.status, Organisation.Status.TRIAL)
        with organisation_context(yard):
            self.assertEqual(BusinessSettings.get_settings().business_name, 'Hill Farm')
            self.assertTrue(Role.objects.filter(name='Administrator', is_system=True).exists())

    def test_the_rows_are_the_yard_s_own(self):
        yard_b, _p, _m = create_yard('Yard B')
        yard_c, _p, _m = create_yard('Yard C')
        with organisation_context(yard_b):
            WorkType.objects.filter(name='Canter').update(name='Gallop')
        with organisation_context(yard_c):
            self.assertTrue(WorkType.objects.filter(name='Canter').exists())
            self.assertEqual(ServiceItem.objects.count(), len(starting_data()['billing.ServiceItem']))

    def test_running_it_again_changes_nothing(self):
        yard, _p, _m = create_yard('Hill Farm')
        self.assertEqual(add_starting_data(yard), 0)
        self.assertEqual(rows_of(yard.pk), starting_data())

    def test_a_slug_is_made_once(self):
        create_yard('Hill Farm')
        self.assertEqual(unique_slug('Hill Farm'), 'hill-farm-2')


class FirstAdministratorTests(TestCase):

    def test_a_new_person_is_a_member_of_the_new_yard_only(self):
        yard, person, made = create_yard('Hill Farm', administrator_email='Sam@HillFarm.example')
        self.assertTrue(made)
        self.assertEqual(person.email, 'sam@hillfarm.example')
        self.assertFalse(person.has_usable_password())
        self.assertEqual(
            list(Membership.objects.filter(user=person).values_list('organisation_id', flat=True)),
            [yard.pk],
        )
        self.assertTrue(role_in_yard(person, yard.pk).is_system)
        self.assertIn('/accounts/invite/', invite_link(person))

    def test_a_person_of_another_yard_keeps_their_role_there(self):
        ann = make_admin('ann', email='ann@example.com')
        yard, person, made = create_yard('Hill Farm', administrator_email='ann@example.com')
        self.assertEqual((person, made), (ann, False))
        self.assertTrue(role_in_yard(ann, DEFAULT_ORGANISATION_ID).is_system)
        self.assertTrue(role_in_yard(ann, yard.pk).is_system)
        ann.refresh_from_db()
        self.assertTrue(ann.check_password('pw'))


class CommandTests(TestCase):

    def test_create_yard_prints_the_invitation_link(self):
        out = StringIO()
        call_command('create_yard', 'Hill Farm', '--admin-email', 'sam@hillfarm.example', stdout=out)
        self.assertIn('Made yard', out.getvalue())
        self.assertIn('/accounts/invite/', out.getvalue())
        self.assertTrue(Organisation.objects.filter(slug='hill-farm').exists())

    def test_a_slug_in_use_is_refused(self):
        create_yard('Hill Farm')
        with self.assertRaises(CommandError):
            call_command('create_yard', 'Other', '--slug', 'hill-farm', stdout=StringIO())

    def test_starting_data_check_reads_organisation_1(self):
        # The test database has no migrations: organisation 1 has no rows.
        with self.assertRaises(CommandError):
            call_command('starting_data', '--check', stdout=StringIO())
        add_starting_data(Organisation.objects.default())
        call_command('starting_data', '--check', stdout=StringIO())


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class AdminTests(TestCase):

    def setUp(self):
        self.root = User.objects.create_superuser('root', 'root@example.com', 'pw')
        self.client.force_login(self.root)

    def test_adding_a_yard_sets_it_up_and_invites_its_administrator(self):
        response = self.client.post(reverse('admin:organisations_organisation_add'), {
            'name': 'Hill Farm', 'slug': 'hill-farm', 'status': 'trial', 'plan': '', 'data_region': '',
            'administrator_email': 'sam@hillfarm.example',
            'administrator_first_name': 'Sam', 'administrator_last_name': 'Carter',
        })
        self.assertEqual(response.status_code, 302, getattr(response, 'context', None) and response.context.get('errors'))
        yard = Organisation.objects.get(slug='hill-farm')
        self.assertEqual(rows_of(yard.pk), starting_data())
        sam = User.objects.get(email='sam@hillfarm.example')
        self.assertTrue(role_in_yard(sam, yard.pk).is_system)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['sam@hillfarm.example'])


class SampleYardTests(TestCase):

    def test_the_sample_yard_has_its_own_data(self):
        from core.models import Horse, Owner
        from organisations.sample_yard import HORSES, OWNERS, create_sample_yard

        ann = make_admin('ann', email='ann@example.com')
        yard, person, made = create_sample_yard(administrator_email='ann@example.com')
        self.assertEqual((person, made), (ann, False))
        with organisation_context(yard):
            self.assertEqual(Horse.objects.count(), len(HORSES))
            self.assertEqual(Owner.objects.count(), len(OWNERS))
        with organisation_context(DEFAULT_ORGANISATION_ID):
            self.assertEqual(Horse.objects.count(), 0)
        self.assertTrue(role_in_yard(ann, yard.pk).is_system)

    def test_the_command(self):
        out = StringIO()
        call_command('create_sample_yard', '--admin-email', 'new@example.com', stdout=out)
        self.assertIn('Made the sample yard', out.getvalue())
        self.assertIn('/accounts/invite/', out.getvalue())
