"""Staging: a test copy that cannot reach the real people of a yard
(core/staging.py, docs/STAGING.md)."""

import gzip
import json
import os
import subprocess
import sys
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.mail import EmailMessage, send_mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings

from core import staging
from core.mfa import mfa_required
from core.models import Horse
from organisations.models import Membership, Organisation
from organisations.roles import role_in_yard
from organisations.sample_yard import SAMPLE_NAME

User = get_user_model()
ALLOWED = ('tester@yard.example', '@c-gate.app')
STAGING = {
    'STAGING': True,
    'STAGING_EMAIL_ALLOWED': ALLOWED,
    'EMAIL_BACKEND': 'core.outbound.EmailBackend',
    'OUTBOUND_EMAIL_BACKEND': 'django.core.mail.backends.locmem.EmailBackend',
    # The test addresses here are at test domains (.example).
    'EMAIL_TO_TEST_DOMAINS': True,
}
PROJECT = Path(settings.BASE_DIR)


class AddressTests(SimpleTestCase):
    @override_settings(STAGING=False)
    def test_every_address_when_not_staging(self):
        self.assertTrue(staging.email_allowed('owner@gmail.example'))

    @override_settings(**STAGING)
    def test_the_list_on_staging(self):
        self.assertTrue(staging.email_allowed('tester@yard.example'))
        self.assertTrue(staging.email_allowed('Tester@Yard.Example'))
        self.assertTrue(staging.email_allowed('Sam <sam@c-gate.app>'))
        self.assertFalse(staging.email_allowed('owner@gmail.example'))
        self.assertFalse(staging.email_allowed('sam@c-gate.app.evil.example'))
        self.assertFalse(staging.email_allowed('tester@yard.example.evil.example'))
        self.assertFalse(staging.email_allowed(''))

    @override_settings(STAGING=True, STAGING_EMAIL_ALLOWED=())
    def test_an_empty_list_allows_nobody(self):
        self.assertFalse(staging.email_allowed('tester@yard.example'))


@override_settings(**STAGING)
class EmailTests(SimpleTestCase):
    def test_only_the_allowed_addresses_get_it(self):
        sent = send_mail('Invoice', 'Text', 'office@c-gate.app', ['owner@gmail.example', 'tester@yard.example'])
        self.assertEqual(sent, 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['tester@yard.example'])
        self.assertEqual(mail.outbox[0].subject, '[Staging] Invoice')

    def test_an_email_with_no_allowed_address_does_not_go(self):
        message = EmailMessage('Invoice', 'Text', 'office@c-gate.app', ['owner@gmail.example'],
                               cc=['vet@practice.example'], bcc=['other@gmail.example'])
        self.assertEqual(message.send(), 0)
        self.assertEqual(mail.outbox, [])

    def test_cc_and_bcc_too(self):
        EmailMessage('Note', 'Text', 'office@c-gate.app', ['sam@c-gate.app'],
                     cc=['owner@gmail.example'], bcc=['tester@yard.example', 'x@gmail.example']).send()
        self.assertEqual(mail.outbox[0].cc, [])
        self.assertEqual(mail.outbox[0].bcc, ['tester@yard.example'])

    def test_the_app_s_own_emails_go_through_it(self):
        from notifications.mail import message

        message('Reminder', '<p>Text</p>', ['owner@gmail.example']).send()
        self.assertEqual(mail.outbox, [])


class SettingsTests(SimpleTestCase):
    """The settings module, read by a new Python with these variables."""

    def settings_with(self, **variables):
        env = {
            **os.environ,
            'DJANGO_SETTINGS_MODULE': 'horse_management.settings',
            'SECRET_KEY': 'staging-test-only-not-a-real-secret-key-0123456789',
            'DEBUG': 'False',
            'DATABASE_URL': 'sqlite:///:memory:',
            'ALLOWED_HOSTS': 'staging.example',
            'EMAIL_BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
            'BACKUP_ENABLED': 'True',
            'CRON_HEARTBEAT_URL': 'https://hc.example/{task}',
            'POSTHOG_API_KEY': 'phc_live',
            'XERO_CLIENT_ID': 'live-id',
            'XERO_CLIENT_SECRET': 'live-secret',
            'MEDIA_S3_BUCKET': '',
            'SENTRY_ENVIRONMENT': '',
            'TELEGRAM_BOT_TOKEN': '123:live-bot',
            'TELEGRAM_WEBHOOK_SECRET': 'live-secret',
            **variables,
        }
        code = (
            'import json\n'
            'from django.conf import settings as s\n'
            'names = ["STAGING", "EMAIL_BACKEND", "OUTBOUND_EMAIL_BACKEND", "EMAIL_TO_TEST_DOMAINS",'
            ' "BACKUP_ENABLED", "CRON_HEARTBEAT_URL", "POSTHOG_API_KEY", "XERO_CLIENT_ID",'
            ' "SENTRY_ENVIRONMENT", "STAGING_EMAIL_ALLOWED", "TELEGRAM_BOT_TOKEN"]\n'
            'print(json.dumps({n: getattr(s, n, None) for n in names}))\n'
        )
        return subprocess.run(
            [sys.executable, '-c', code], cwd=PROJECT, env=env, capture_output=True, text=True, timeout=60,
        )

    def test_staging_turns_off_what_reaches_outside(self):
        run = self.settings_with(STAGING='True', STAGING_EMAIL_ALLOWED='Tester@Yard.Example, @c-gate.app')
        self.assertEqual(run.returncode, 0, run.stderr)
        values = json.loads(run.stdout.strip().splitlines()[-1])
        self.assertEqual(values['EMAIL_BACKEND'], 'core.outbound.EmailBackend')
        self.assertEqual(values['OUTBOUND_EMAIL_BACKEND'], 'django.core.mail.backends.smtp.EmailBackend')
        self.assertFalse(values['BACKUP_ENABLED'])
        self.assertEqual(values['CRON_HEARTBEAT_URL'], '')
        self.assertEqual(values['POSTHOG_API_KEY'], '')
        self.assertEqual(values['XERO_CLIENT_ID'], '')
        self.assertEqual(values['SENTRY_ENVIRONMENT'], 'staging')
        self.assertEqual(values['STAGING_EMAIL_ALLOWED'], ['tester@yard.example', '@c-gate.app'])
        self.assertEqual(values['TELEGRAM_BOT_TOKEN'], '')

    def test_a_second_bot_on_staging(self):
        run = self.settings_with(STAGING='True', STAGING_TELEGRAM='True', TELEGRAM_BOT_TOKEN='456:test-bot')
        self.assertEqual(run.returncode, 0, run.stderr)
        values = json.loads(run.stdout.strip().splitlines()[-1])
        self.assertEqual(values['TELEGRAM_BOT_TOKEN'], '456:test-bot')

    def test_the_live_app_is_as_before(self):
        run = self.settings_with()
        self.assertEqual(run.returncode, 0, run.stderr)
        values = json.loads(run.stdout.strip().splitlines()[-1])
        self.assertFalse(values['STAGING'])
        # Every email goes through core/outbound.py, then the backend of the variable.
        self.assertEqual(values['EMAIL_BACKEND'], 'core.outbound.EmailBackend')
        self.assertEqual(values['OUTBOUND_EMAIL_BACKEND'], 'django.core.mail.backends.smtp.EmailBackend')
        self.assertFalse(values['EMAIL_TO_TEST_DOMAINS'])
        self.assertTrue(values['BACKUP_ENABLED'])
        self.assertEqual(values['XERO_CLIENT_ID'], 'live-id')
        self.assertEqual(values['TELEGRAM_BOT_TOKEN'], '123:live-bot')

    def test_the_variable_cannot_be_the_check_itself(self):
        run = self.settings_with(EMAIL_BACKEND='core.outbound.EmailBackend')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('Set it to the backend that sends', run.stderr)

    def test_email_to_test_domains_on_a_developer_s_machine(self):
        run = self.settings_with(DEBUG='True')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(json.loads(run.stdout.strip().splitlines()[-1])['EMAIL_TO_TEST_DOMAINS'])

    def test_staging_refuses_the_live_bucket(self):
        run = self.settings_with(
            STAGING='True', MEDIA_S3_BUCKET='cgate-media', MEDIA_S3_ACCESS_KEY='a', MEDIA_S3_SECRET_KEY='b',
            MEDIA_S3_ENDPOINT='https://s3.example',
        )
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('own bucket, with "staging" in its name', run.stderr)

    def test_staging_takes_its_own_bucket(self):
        run = self.settings_with(
            STAGING='True', MEDIA_S3_BUCKET='cgate-staging-media', MEDIA_S3_ACCESS_KEY='a',
            MEDIA_S3_SECRET_KEY='b', MEDIA_S3_ENDPOINT='https://s3.example',
        )
        self.assertEqual(run.returncode, 0, run.stderr)


@override_settings(**STAGING)
class PhoneTests(TestCase):
    def setUp(self):
        self.tester = User.objects.create_user('tester', 'tester@yard.example', 'pw')
        self.groom = User.objects.create_user('groom', 'groom@gmail.example', 'pw')

    def test_who_may_get_a_notification(self):
        self.assertTrue(staging.may_contact(self.tester))
        self.assertFalse(staging.may_contact(self.groom))
        with self.settings(STAGING=False):
            self.assertTrue(staging.may_contact(self.groom))

    @override_settings(APNS_KEY_ID='ABC', APNS_TEAM_ID='TEAM', APNS_PRIVATE_KEY='key', APNS_BUNDLE_ID='app.cgate.yard')
    def test_the_iphone_app(self):
        from notifications import apns
        from notifications.models import AppPushDevice

        AppPushDevice.objects.create(user=self.groom, token='a' * 64)
        with mock.patch.object(apns, 'new_client', side_effect=AssertionError('no request on staging')):
            self.assertEqual(apns.send_to_user(self.groom, {'title': 'Task', 'body': 'x', 'url': '/'}), 0)

    def test_web_push(self):
        from notifications import push
        from notifications.models import PushSubscription

        PushSubscription.objects.create(user=self.groom, endpoint='https://fcm.googleapis.com/fcm/send/x',
                                        p256dh='k', auth='a')
        with mock.patch.object(push, 'send', side_effect=AssertionError('no request on staging')):
            self.assertEqual(push.send_to_user(self.groom, {'title': 'Task', 'body': 'x', 'url': '/'}), 0)

    def test_telegram(self):
        from messaging import notify

        with mock.patch.object(notify, 'enabled', return_value=True), \
                mock.patch.object(notify, '_link', side_effect=AssertionError('no message on staging')):
            self.assertFalse(notify.send_to_user(self.groom, {'title': 'Task', 'body': 'x', 'url': '/'}))


class BandTests(TestCase):
    URL = '/accounts/login/'

    @override_settings(STAGING=False)
    def test_no_band_on_the_live_app(self):
        self.assertNotContains(self.client.get(self.URL), 'data-staging-band')

    @override_settings(STAGING=True)
    def test_the_band_on_each_page(self):
        response = self.client.get(self.URL)
        body = response.content.decode()
        self.assertIn('data-staging-band', body)
        self.assertLess(body.index('<body'), body.index('data-staging-band'))
        self.assertEqual(body.count('<div role="note" data-staging-band'), 1)

    @override_settings(STAGING=True)
    def test_the_body_tag_stays_whole(self):
        """The app's <body> has ">" in its values ("() => {...}"). The band
        goes after the whole tag, not into it."""
        from html.parser import HTMLParser

        out = StringIO()
        call_command('setup_staging', '--admin-email', 'you@yard.example', stdout=out)
        password = out.getvalue().split('Password: ')[1].split()[0]
        self.assertTrue(self.client.login(username='demo@example.com', password=password))
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

        class Tags(HTMLParser):
            def __init__(self):
                super().__init__()
                self.tags = []

            def handle_starttag(self, tag, attrs):
                self.tags.append((tag, dict(attrs)))

        parser = Tags()
        parser.feed(response.content.decode())
        names = [tag for tag, _ in parser.tags]
        body = names.index('body')
        self.assertEqual(parser.tags[body][1].get('hx-boost'), 'true')
        self.assertIn('x-data', parser.tags[body][1])
        tag, attrs = parser.tags[body + 1]
        self.assertEqual(tag, 'div')
        self.assertIn('data-staging-band', attrs)

    @override_settings(STAGING=True)
    def test_the_band_in_a_compressed_page(self):
        response = self.client.get(self.URL, HTTP_ACCEPT_ENCODING='gzip')
        if response.get('Content-Encoding') == 'gzip':
            self.assertIn(b'data-staging-band', gzip.decompress(response.content))
        else:
            self.assertContains(response, 'data-staging-band')

    @override_settings(STAGING=True, SECURITY_CONTACT='security@example.com')
    def test_not_in_a_text_file(self):
        response = self.client.get('/.well-known/security.txt')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'data-staging-band', response.content)

    @override_settings(STAGING=True)
    def test_not_in_a_part_of_a_page(self):
        from django.http import HttpResponse
        from django.test import RequestFactory

        from core.staging import BandMiddleware

        part = '<div id="list"><p>One horse</p></div>'
        middleware = BandMiddleware(lambda request: HttpResponse(part))
        response = middleware(RequestFactory().get('/', HTTP_HX_REQUEST='true'))
        self.assertEqual(response.content.decode(), part)


@override_settings(STAGING=True, SITE_URL='https://staging.c-gate.app', ALLOWED_HOSTS=['staging.c-gate.app'])
class SearchTests(TestCase):
    def test_search_engines_keep_out(self):
        robots = self.client.get('/robots.txt', HTTP_HOST='staging.c-gate.app')
        self.assertEqual(robots.content.decode(), 'User-agent: *\nDisallow: /\n')
        page = self.client.get('/accounts/login/', HTTP_HOST='staging.c-gate.app')
        self.assertEqual(page['X-Robots-Tag'], 'noindex, nofollow')


class XeroTests(SimpleTestCase):
    @override_settings(STAGING=True, STAGING_XERO=False)
    def test_no_request_to_xero(self):
        from xero_integration.client import XeroAPIError, XeroClient

        client = XeroClient.__new__(XeroClient)
        with mock.patch('xero_integration.client.requests.request') as request:
            with self.assertRaisesMessage(XeroAPIError, 'Xero is off on staging'):
                client._api_request('GET', 'Invoices')
        request.assert_not_called()


class SetupCommandTests(TestCase):
    def run_command(self, *args):
        out = StringIO()
        call_command('setup_staging', *args, stdout=out)
        return out.getvalue()

    @override_settings(STAGING=False)
    def test_only_on_staging(self):
        with self.assertRaisesMessage(CommandError, 'This is not a staging copy'):
            self.run_command('--admin-email', 'you@yard.example')
        self.assertFalse(Organisation.objects.filter(name=SAMPLE_NAME).exists())

    @override_settings(STAGING=True)
    def test_the_sample_yard_and_the_demo_login(self):
        out = self.run_command('--admin-email', 'you@yard.example')
        self.assertIn('Made the sample yard', out)
        yard = Organisation.objects.get(name=SAMPLE_NAME)
        self.assertTrue(yard.is_demo)
        password = out.split('Password: ')[1].split()[0]
        self.assertEqual(len(password), 16)

        demo = User.objects.get(email='demo@example.com')
        self.assertTrue(self.client.login(username='demo@example.com', password=password))
        self.assertEqual(role_in_yard(demo, yard.pk).name, 'Yard manager')
        self.assertEqual(list(Membership.objects.filter(user=demo).values_list('organisation_id', flat=True)),
                         [yard.pk])
        # No two-step code: Apple's reviewer cannot get one.
        self.assertFalse(mfa_required(demo))

        again = self.run_command()
        self.assertIn('The sample yard is there', again)
        self.assertIn('is there. --new-password', again)
        self.assertNotIn('Password:', again)
        self.assertEqual(Organisation.objects.filter(name=SAMPLE_NAME).count(), 1)

        renewed = self.run_command('--new-password')
        new = renewed.split('Password: ')[1].split()[0]
        self.assertNotEqual(new, password)
        self.assertFalse(self.client.login(username='demo@example.com', password=password))
        self.assertTrue(self.client.login(username='demo@example.com', password=new))

    @override_settings(STAGING=True)
    def test_not_on_a_database_with_real_yards(self):
        Horse._base_manager.create(name='Real Horse', organisation_id=1)
        with self.assertRaisesMessage(CommandError, 'Check that DATABASE_URL is the staging database'):
            self.run_command('--admin-email', 'you@yard.example')
        self.assertFalse(Organisation.objects.filter(name=SAMPLE_NAME).exists())
        self.assertFalse(User.objects.filter(email='demo@example.com').exists())

        out = self.run_command('--admin-email', 'you@yard.example', '--other-yards-ok')
        self.assertIn('The demo login:', out)

    @override_settings(STAGING=True)
    def test_a_sample_yard_of_before_becomes_a_demo_yard(self):
        self.run_command('--admin-email', 'you@yard.example')
        Organisation.objects.filter(name=SAMPLE_NAME).update(is_demo=False)
        self.run_command()
        self.assertTrue(Organisation.objects.get(name=SAMPLE_NAME).is_demo)

    @override_settings(STAGING=True)
    def test_not_a_person_of_another_yard(self):
        User.objects.create_user('sam', 'sam@yard.example', 'pw')  # organisation 1 (signals)
        with self.assertRaisesMessage(CommandError, 'is a person of another yard'):
            self.run_command('--demo-email', 'sam@yard.example')
        self.assertTrue(User.objects.get(email='sam@yard.example').check_password('pw'))
