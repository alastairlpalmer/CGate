"""Demo yards, their email, and the sign-in for Apple's reviewer
(organisations/demo.py, core/outbound.py, setup_review_login;
docs/MULTI_YARD_GO_LIVE.md, part 8)."""

import unittest
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage, EmailMultiAlternatives, get_connection, send_mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings

from core import outbound
from core.mfa import mfa_required
from core.models import Role
from notifications.mail import email_is_set_up, message
from organisations import rls
from organisations.context import organisation_context
from organisations.demo import DEMO_ROLE, demo_role, make_login, role_problems
from organisations.models import Membership, Organisation
from organisations.new_yard import create_yard
from organisations.roles import role_in_yard
from organisations.sample_yard import SAMPLE_NAME, create_sample_yard

User = get_user_model()
LOCMEM = 'django.core.mail.backends.locmem.EmailBackend'
# The live platform: every email through core/outbound.py.
LIVE = {
    'STAGING': False,
    'EMAIL_BACKEND': 'core.outbound.EmailBackend',
    'OUTBOUND_EMAIL_BACKEND': LOCMEM,
    'EMAIL_TO_TEST_DOMAINS': False,
    'PLATFORM_SUPPORT_EMAIL': 'help@c-gate.app',
}


def demo_yard(name='Demo Yard', **kwargs):
    yard, _, _ = create_yard(name, **kwargs)
    yard.is_demo = True
    yard.save(update_fields=['is_demo'])
    return yard


class TestDomainTests(SimpleTestCase):
    def test_the_domains_kept_for_tests(self):
        for address in (
            'owner@example.com', 'a@mail.example.com', 'a@example.net', 'a@example.org', 'a@yard.example',
            'a@yard.test', 'a@yard.invalid', 'a@localhost', 'a@box.local', 'Sam <sam@example.com>',
            'A@EXAMPLE.COM', 'a@example.com.',
        ):
            with self.subTest(address):
                self.assertTrue(outbound.is_test_address(address))

    def test_real_domains(self):
        for address in ('sam@gmail.com', 'a@example.co.uk', 'a@notexample.com', 'a@example.com.au', 'a@testing.com'):
            with self.subTest(address):
                self.assertFalse(outbound.is_test_address(address))


@override_settings(**LIVE)
class LiveEmailTests(SimpleTestCase):
    def test_a_test_domain_does_not_get_it(self):
        sent = send_mail('Invoice', 'Text', 'office@c-gate.app', ['owner@example.com', 'sam@gmail.com'])
        self.assertEqual(sent, 1)
        self.assertEqual(mail.outbox[0].to, ['sam@gmail.com'])
        self.assertEqual(mail.outbox[0].subject, 'Invoice')  # no "[Staging]"

    def test_only_test_domains_left_means_no_email(self):
        message = EmailMessage('Note', 'Text', 'office@c-gate.app', ['a@example.com'], cc=['b@yard.test'])
        self.assertEqual(message.send(), 0)
        self.assertEqual(mail.outbox, [])

    @override_settings(EMAIL_TO_TEST_DOMAINS=True)
    def test_test_domains_on_a_developer_s_machine(self):
        send_mail('Invoice', 'Text', 'office@c-gate.app', ['owner@example.com'])
        self.assertEqual(mail.outbox[0].to, ['owner@example.com'])

    def test_the_email_is_as_it_was(self):
        email = EmailMultiAlternatives('Invoice', 'Text', 'office@c-gate.app', ['sam@gmail.com', 'a@example.com'],
                                       reply_to=['office@yard.co.uk'], headers={'X-Tag': 'invoice'})
        email.attach_alternative('<p>Text</p>', 'text/html')
        email.attach('invoice.pdf', b'%PDF-1.4', 'application/pdf')
        email.send()
        sent = mail.outbox[0]
        self.assertEqual(sent.to, ['sam@gmail.com'])
        self.assertEqual(sent.alternatives[0][0], '<p>Text</p>')
        self.assertEqual(sent.attachments[0][0], 'invoice.pdf')
        self.assertEqual(sent.reply_to, ['office@yard.co.uk'])
        self.assertEqual(sent.extra_headers['X-Tag'], 'invoice')

    def test_the_log_gives_the_number_not_the_address(self):
        with self.assertLogs('core.outbound', 'INFO') as logs:
            send_mail('Invoice', 'Text', 'office@c-gate.app', ['owner@example.com', 'sam@gmail.com'])
        self.assertIn('1 address(es) taken off (1 a test domain)', logs.output[0])
        self.assertNotIn('owner@example.com', logs.output[0])

    def test_one_connection_for_many_emails(self):
        with get_connection() as connection_:
            sent = connection_.send_messages([
                EmailMessage('A', 'Text', 'office@c-gate.app', ['sam@gmail.com']),
                EmailMessage('B', 'Text', 'office@c-gate.app', ['a@example.com']),
                EmailMessage('C', 'Text', 'office@c-gate.app', ['jo@gmail.com']),
            ])
        self.assertEqual(sent, 2)
        self.assertEqual([email.subject for email in mail.outbox], ['A', 'C'])

    @override_settings(OUTBOUND_EMAIL_BACKEND='core.outbound.EmailBackend')
    def test_the_real_backend_cannot_be_this_one(self):
        with self.assertRaises(ImproperlyConfigured):
            get_connection()


class EmailIsSetUpTests(SimpleTestCase):
    @override_settings(DEBUG=False, EMAIL_BACKEND='core.outbound.EmailBackend',
                       OUTBOUND_EMAIL_BACKEND='django.core.mail.backends.console.EmailBackend')
    def test_the_console_behind_the_check(self):
        self.assertFalse(email_is_set_up())

    @override_settings(DEBUG=False, EMAIL_BACKEND='core.outbound.EmailBackend',
                       OUTBOUND_EMAIL_BACKEND='django.core.mail.backends.smtp.EmailBackend')
    def test_smtp_behind_the_check(self):
        self.assertTrue(email_is_set_up())


@override_settings(**LIVE)
class DemoYardEmailTests(TestCase):
    def setUp(self):
        self.yard = demo_yard()
        make_login(self.yard, 'review@c-gate.app', demo_role(self.yard), new_password=True)

    def send(self, *to):
        return send_mail('Owner update', 'Text', 'office@c-gate.app', list(to))

    def test_only_its_own_people_and_the_platform(self):
        with organisation_context(self.yard):
            self.send('review@c-gate.app', 'someone@gmail.com', 'help@c-gate.app', 'Review <REVIEW@c-gate.app>')
        self.assertEqual(mail.outbox[0].to, ['review@c-gate.app', 'help@c-gate.app', 'Review <REVIEW@c-gate.app>'])

    def test_an_address_typed_by_the_reviewer_gets_nothing(self):
        with organisation_context(self.yard), self.assertLogs('core.outbound', 'INFO') as logs:
            self.assertEqual(self.send('someone@gmail.com'), 0)
        self.assertEqual(mail.outbox, [])
        self.assertIn('not a person of the demo yard', logs.output[0])

    def test_a_person_turned_off_gets_nothing(self):
        User.objects.filter(email='review@c-gate.app').update(is_active=False)
        with organisation_context(self.yard):
            self.assertEqual(self.send('review@c-gate.app'), 0)

    def test_a_person_of_another_yard_gets_nothing(self):
        other, _, _ = create_yard('Hill Farm', administrator_email='sam@hillfarm.co.uk')
        with organisation_context(self.yard):
            self.assertEqual(self.send('sam@hillfarm.co.uk'), 0)
        with organisation_context(other):
            self.assertEqual(self.send('sam@hillfarm.co.uk', 'someone@gmail.com'), 1)
        self.assertEqual(mail.outbox[0].to, ['sam@hillfarm.co.uk', 'someone@gmail.com'])

    def test_no_yard_is_as_before(self):
        self.assertEqual(self.send('someone@gmail.com'), 1)

    def test_the_app_s_own_emails(self):
        with organisation_context(self.yard):
            message('Reminder', '<p>Text</p>', ['someone@gmail.com']).send()
            message('Reminder', '<p>Text</p>', ['review@c-gate.app']).send()
        self.assertEqual([email.to for email in mail.outbox], [['review@c-gate.app']])

    @override_settings(STAGING=True, STAGING_EMAIL_ALLOWED=('@c-gate.app',))
    def test_with_staging_too(self):
        with organisation_context(self.yard):
            self.send('review@c-gate.app', 'someone@gmail.com')
        self.assertEqual(mail.outbox[0].to, ['review@c-gate.app'])
        self.assertEqual(mail.outbox[0].subject, '[Staging] Owner update')

    def test_the_sample_yard_is_a_demo_yard(self):
        yard, _, _ = create_sample_yard()
        self.assertTrue(yard.is_demo)
        self.assertFalse(Organisation.objects.default().is_demo)
        with organisation_context(yard):
            self.assertEqual(self.send('someone@gmail.com'), 0)


class RoleTests(TestCase):
    def setUp(self):
        self.yard, _, _ = create_yard('Demo Yard')

    def role(self, name):
        with organisation_context(self.yard):
            return Role.objects.get(name=name)

    def test_the_yard_manager_is_safe(self):
        self.assertEqual(role_problems(self.role(DEMO_ROLE)), [])
        self.assertEqual(demo_role(self.yard).name, DEMO_ROLE)

    def test_the_administrator_is_not(self):
        administrator = Role._base_manager.get(organisation=self.yard, is_system=True)
        self.assertIn('the Administrator role', ' '.join(role_problems(administrator)))

    def test_a_role_that_sends_invoices_is_not(self):
        role = self.role(DEMO_ROLE)
        role.access = {**role.access, 'invoices': 'full'}
        self.assertEqual(role_problems(role), [f'"{DEMO_ROLE}" has full access to invoices.'])

    def test_a_role_that_opens_the_people_is_not(self):
        role = self.role(DEMO_ROLE)
        role.access = {**role.access, 'users': 'full', 'owners': 'full'}
        self.assertEqual(
            role_problems(role), [f'"{DEMO_ROLE}" opens users.', f'"{DEMO_ROLE}" has full access to owners.'],
        )

    def test_demo_role_refuses(self):
        with self.assertRaisesMessage(CommandError, 'has no "Groom" role'):
            demo_role(self.yard, 'Groom')
        with self.assertRaisesMessage(CommandError, 'Choose a role with less access'):
            demo_role(self.yard, 'Office')


class MakeLoginTests(TestCase):
    def setUp(self):
        self.yard = demo_yard()
        self.role = demo_role(self.yard)

    def test_a_person_of_the_demo_yard_only(self):
        password = make_login(self.yard, 'review@c-gate.app', self.role, new_password=False)
        person = User.objects.get(email='review@c-gate.app')
        self.assertTrue(person.check_password(password))
        self.assertEqual(list(Membership.objects.filter(user=person).values_list('organisation_id', flat=True)),
                         [self.yard.pk])
        self.assertEqual(role_in_yard(person, self.yard.pk), self.role)
        self.assertFalse(person.is_staff)
        self.assertFalse(mfa_required(person))
        self.assertEqual(make_login(self.yard, 'review@c-gate.app', self.role, new_password=False), '')

    def test_not_a_person_of_another_yard(self):
        User.objects.create_user('sam', 'sam@yard.co.uk', 'pw')  # organisation 1 (signals)
        with self.assertRaisesMessage(CommandError, 'is a person of another yard'):
            make_login(self.yard, 'sam@yard.co.uk', self.role, new_password=True)
        self.assertTrue(User.objects.get(email='sam@yard.co.uk').check_password('pw'))

    def test_not_platform_staff(self):
        with organisation_context(self.yard):
            User.objects.create_user('boss', 'boss@c-gate.app', 'pw', is_staff=True)
        with self.assertRaisesMessage(CommandError, 'is platform staff'):
            make_login(self.yard, 'boss@c-gate.app', self.role, new_password=True)
        self.assertTrue(User.objects.get(email='boss@c-gate.app').check_password('pw'))


@mock.patch('organisations.rls.problems', return_value=[])  # the database guard: the Postgres tests below
@override_settings(STAGING=False)
class ReviewLoginCommandTests(TestCase):
    def run_command(self, *args):
        out = StringIO()
        call_command('setup_review_login', *args, stdout=out)
        return out.getvalue()

    def password_in(self, out):
        return out.split('Password: ')[1].split()[0]

    def test_the_login(self, problems):
        yard = demo_yard()
        out = self.run_command('--email', 'Review@C-Gate.app')
        password = self.password_in(out)
        self.assertIn('App Store Connect', out)
        person = User.objects.get(email='review@c-gate.app')
        self.assertTrue(self.client.login(username='review@c-gate.app', password=password))
        self.assertEqual(role_in_yard(person, yard.pk).name, DEMO_ROLE)
        self.assertEqual(list(person.memberships.values_list('organisation_id', flat=True)), [yard.pk])
        self.assertFalse(mfa_required(person))

        again = self.run_command('--email', 'review@c-gate.app')
        self.assertIn('is there', again)
        self.assertNotIn('Password:', again)

        new = self.password_in(self.run_command('--email', 'review@c-gate.app', '--new-password'))
        self.assertFalse(self.client.login(username='review@c-gate.app', password=password))
        self.assertTrue(self.client.login(username='review@c-gate.app', password=new))

    def test_off_after_the_review(self, problems):
        demo_yard()
        password = self.password_in(self.run_command('--email', 'review@c-gate.app'))
        self.assertTrue(self.client.login(username='review@c-gate.app', password=password))
        out = self.run_command('--email', 'review@c-gate.app', '--off')
        self.assertIn('is off', out)
        self.assertFalse(self.client.login(username='review@c-gate.app', password=password))
        response = self.client.get('/')
        self.assertNotEqual(response.status_code, 200)  # the session of before ends
        self.assertIn('already off', self.run_command('--email', 'review@c-gate.app', '--off'))

        with self.assertRaisesMessage(CommandError, 'is off. Add --new-password'):
            self.run_command('--email', 'review@c-gate.app')
        new = self.password_in(self.run_command('--email', 'review@c-gate.app', '--new-password'))
        self.assertTrue(self.client.login(username='review@c-gate.app', password=new))

    def test_off_is_not_for_a_real_person(self, problems):
        demo_yard()
        User.objects.create_user('sam', 'sam@yard.co.uk', 'pw')  # organisation 1
        with self.assertRaisesMessage(CommandError, 'not a person of demo yards only'):
            self.run_command('--email', 'sam@yard.co.uk', '--off')
        self.assertTrue(User.objects.get(email='sam@yard.co.uk').is_active)
        with self.assertRaisesMessage(CommandError, 'Nobody has the sign-in'):
            self.run_command('--email', 'nobody@c-gate.app', '--off')

    def test_not_until_the_database_keeps_the_yards_apart(self, problems):
        demo_yard()
        problems.return_value = ['The database user has BYPASSRLS, so RLS does not check it.']
        with self.assertRaisesMessage(CommandError, 'BYPASSRLS'):
            self.run_command('--email', 'review@c-gate.app')
        self.assertFalse(User.objects.filter(email='review@c-gate.app').exists())

    def test_on_staging_the_guard_is_not_needed(self, problems):
        demo_yard()
        problems.return_value = ['The database is not PostgreSQL.']
        with self.settings(STAGING=True):
            self.assertIn('Password:', self.run_command('--email', 'review@c-gate.app'))

    def test_no_demo_yard(self, problems):
        with self.assertRaisesMessage(CommandError, 'There is no demo yard. Make one with'):
            self.run_command('--email', 'review@c-gate.app')

    def test_two_demo_yards(self, problems):
        demo_yard('Demo A')
        second = demo_yard('Demo B')
        with self.assertRaisesMessage(CommandError, 'more than one demo yard'):
            self.run_command('--email', 'review@c-gate.app')
        self.run_command('--email', 'review@c-gate.app', '--yard', second.slug)
        self.assertEqual(role_in_yard(User.objects.get(email='review@c-gate.app'), second.pk).name, DEMO_ROLE)

    def test_not_a_real_yard(self, problems):
        demo_yard()
        real, _, _ = create_yard('Hill Farm')
        with self.assertRaisesMessage(CommandError, 'Hill Farm is not a demo yard'):
            self.run_command('--email', 'review@c-gate.app', '--yard', real.slug)

    def test_a_suspended_demo_yard(self, problems):
        demo_yard(status=Organisation.Status.SUSPENDED)
        with self.assertRaisesMessage(CommandError, 'nobody can sign in to it'):
            self.run_command('--email', 'review@c-gate.app')

    def test_a_role_with_too_much_access(self, problems):
        demo_yard()
        with self.assertRaisesMessage(CommandError, 'Choose a role with less access'):
            self.run_command('--email', 'review@c-gate.app', '--role', 'Office')
        self.assertFalse(User.objects.filter(email='review@c-gate.app').exists())

    def test_mark_a_sample_yard_of_before(self, problems):
        yard, _, _ = create_yard(SAMPLE_NAME)  # as create_sample_yard made it before demo yards
        with self.assertRaisesMessage(CommandError, 'There is no demo yard'):
            self.run_command('--email', 'review@c-gate.app')
        out = self.run_command('--email', 'review@c-gate.app', '--mark-demo')
        self.assertIn('is now a demo yard', out)
        yard.refresh_from_db()
        self.assertTrue(yard.is_demo)
        self.assertEqual(yard.history.first().is_demo, True)

    def test_never_mark_the_first_yard(self, problems):
        with self.assertRaisesMessage(CommandError, 'the first real yard'):
            self.run_command('--email', 'review@c-gate.app', '--mark-demo', '--yard', '1')
        self.assertFalse(Organisation.objects.default().is_demo)

    def test_mark_needs_one_sample_yard(self, problems):
        with self.assertRaisesMessage(CommandError, f'0 yards have the name "{SAMPLE_NAME}"'):
            self.run_command('--email', 'review@c-gate.app', '--mark-demo')

    def test_not_an_email_address(self, problems):
        with self.assertRaisesMessage(CommandError, 'is not an email address'):
            self.run_command('--email', 'review')


class DatabaseGuardTests(TestCase):
    @unittest.skipIf(connection.vendor == 'postgresql', 'SQLite only')
    def test_not_postgres(self):
        self.assertEqual(rls.problems(), ['The database is not PostgreSQL.'])

    @override_settings(STAGING=False)
    @unittest.skipIf(connection.vendor == 'postgresql', 'SQLite only')
    def test_the_command_refuses_on_sqlite(self):
        demo_yard()
        with self.assertRaisesMessage(CommandError, 'The database is not PostgreSQL.'):
            call_command('setup_review_login', '--email', 'review@c-gate.app', stdout=StringIO())
