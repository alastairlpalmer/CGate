"""The web app inside the iPhone app (docs/TESTFLIGHT_PLAN.md, step A).

The app adds ``CgateApp/<version>`` to its user agent
(ios-app/ios/App/App/CgateBridgeViewController.swift). A page then hides
what does not work in the app: web push (N2), the service worker (N3),
the install card (N4) and the Xero sign-in (N9). The person's phone
choices are kept for their other devices.
"""

import plistlib
from pathlib import Path
from unittest import skipUnless

from django.conf import settings
from django.contrib.messages import get_messages
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.native_app import app_version, is_native_app
from core.roles_testutils import make_admin
from notifications import centre

SAFARI = (
    'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 '
    '(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
)
# What the app's web view sends: WebKit's own text, then the app's mark.
APP = (
    'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 '
    '(KHTML, like Gecko) Mobile/15E148 CgateApp/1.0'
)


class MarkTests(SimpleTestCase):
    """core/native_app.py reads the mark, and nothing like it."""

    def ask(self, agent):
        return RequestFactory().get('/', HTTP_USER_AGENT=agent)

    def test_the_app(self):
        self.assertTrue(is_native_app(self.ask(APP)))
        self.assertEqual(app_version(self.ask(APP)), '1.0')

    def test_a_version_with_three_parts(self):
        self.assertEqual(app_version(self.ask('Mozilla/5.0 Mobile/15E148 CgateApp/1.2.3')), '1.2.3')

    def test_browsers_and_look_alikes_are_not_the_app(self):
        for agent in (
            SAFARI,
            '',
            'Mozilla/5.0 NotCgateApp/1.0',
            'Mozilla/5.0 CgateApp/',
            'Mozilla/5.0 CgateApp/beta',
            'Mozilla/5.0 CgateApp/1.0x',
            'Mozilla/5.0 cgateapp/1.0',
        ):
            with self.subTest(agent=agent):
                self.assertFalse(is_native_app(self.ask(agent)))

    def test_no_user_agent(self):
        request = RequestFactory().get('/')
        request.META.pop('HTTP_USER_AGENT', None)
        self.assertFalse(is_native_app(request))


class AppTestCase(TestCase):
    def setUp(self):
        self.user = make_admin('boss', email='boss@example.com')
        self.client.force_login(self.user)

    def get(self, url, agent):
        return self.client.get(url, HTTP_USER_AGENT=agent)


@override_settings(APP_WORKER_ENABLED=True)
class WorkerAndCardTests(AppTestCase):
    """N3 and N4: no service worker and no install card in the app."""

    def test_the_browser_gets_the_worker_and_the_card(self):
        html = self.get(reverse('dashboard'), SAFARI).content.decode()
        self.assertIn(f'<meta name="app-worker" content="{reverse("service_worker")}">', html)
        self.assertIn('data-install-card', html)

    def test_the_app_gets_neither(self):
        html = self.get(reverse('dashboard'), APP).content.decode()
        self.assertIn('<meta name="app-worker" content="">', html)
        self.assertNotIn('data-install-card', html)


@override_settings(WEB_PUSH_ENABLED=True, APNS_KEY_ID='')
class NotificationTabTests(AppTestCase):
    """N2: the app cannot get web push. With no Apple key on the server
    (notifications/apns.py), its form has no Phone part, and a save there
    keeps the Phone choices for the person's other devices. With the key:
    notifications/test_apns.py."""

    def page(self, agent):
        return self.get(reverse('profile') + '?tab=notifications', agent).content.decode()

    def test_the_browser_has_the_phone_part(self):
        html = self.page(SAFARI)
        self.assertIn('data-push-device', html)
        self.assertIn('data-channel="push"', html)
        self.assertNotIn('name="keep_push"', html)
        self.assertNotIn('data-testid="push-not-in-app"', html)

    def test_the_app_has_no_phone_part_and_says_why(self):
        html = self.page(APP)
        self.assertNotIn('data-push-device', html)
        self.assertNotIn('data-channel="push"', html)
        self.assertNotIn('name="summary_hour"', html)
        self.assertIn('<input type="hidden" name="keep_push" value="1">', html)
        self.assertIn('data-testid="push-not-in-app"', html)

    def topic(self):
        group = centre.preference_groups(self.user)[0]
        return group['rows'][0]['key']

    def test_a_save_in_the_app_keeps_the_phone_choice(self):
        key = self.topic()
        centre.save_preferences(self.user, {f'{key}_in_app': 'on', f'{key}_push': 'on'})
        self.assertTrue(centre.preferences(self.user)[key]['push'])

        response = self.client.post(
            reverse('profile'),
            {'action': 'notifications', 'keep_push': '1', f'{key}_email': 'on'},
            HTTP_USER_AGENT=APP,
        )
        self.assertEqual(response.status_code, 302)
        saved = centre.preferences(self.user)[key]
        self.assertEqual((saved['in_app'], saved['email'], saved['push']), (False, True, True))

    def test_a_save_in_the_browser_still_saves_the_phone_choice(self):
        key = self.topic()
        centre.save_preferences(self.user, {f'{key}_in_app': 'on', f'{key}_push': 'on'})
        self.client.post(reverse('profile'), {'action': 'notifications', f'{key}_in_app': 'on'}, HTTP_USER_AGENT=SAFARI)
        self.assertFalse(centre.preferences(self.user)[key]['push'])


class XeroTests(AppTestCase):
    """N9: Xero's sign-in would open in Safari, which does not have the
    app's sign-in. So the app says to use a computer."""

    def test_settings_show_connect_in_the_browser_only(self):
        browser = self.get(reverse('app_settings'), SAFARI).content.decode()
        self.assertIn(f'href="{reverse("xero_connect")}"', browser)
        self.assertNotIn('data-testid="xero-connect-computer"', browser)

        app = self.get(reverse('app_settings'), APP).content.decode()
        self.assertNotIn(f'href="{reverse("xero_connect")}"', app)
        self.assertIn('data-testid="xero-connect-computer"', app)

    def test_connect_in_the_app_goes_back_with_a_message_and_starts_nothing(self):
        from organisations.context import all_organisations
        from xero_integration.models import XeroConnection

        response = self.get(reverse('xero_connect'), APP)
        self.assertRedirects(response, reverse('app_settings'), fetch_redirect_response=False)
        self.assertEqual(
            [str(m) for m in get_messages(response.wsgi_request)],
            ['To connect Xero, open EquiTab on a computer.'],
        )
        # No Xero sign-in was started: no row holds a state for its callback.
        with all_organisations():
            self.assertFalse(XeroConnection.objects.exclude(oauth_state='').exclude(oauth_state__isnull=True).exists())

    def test_connect_in_the_browser_still_goes_to_xero(self):
        response = self.get(reverse('xero_connect'), SAFARI)
        self.assertEqual(response.status_code, 302)
        self.assertNotEqual(response['Location'], reverse('app_settings'))


class HelpInTheAppTests(AppTestCase):
    """Review item R6: Help does not tell a person in the app to add
    EquiTab to the Home Screen (docs/TESTFLIGHT_READINESS_REVIEW.md)."""

    def test_install_says_that_the_app_is_open(self):
        url = reverse('help_article', args=['install-the-app'])
        self.assertContains(self.get(url, APP), 'data-testid="in-app-note"')
        self.assertNotContains(self.get(url, SAFARI), 'data-testid="in-app-note"')

    def test_notifications_have_no_home_screen_step_in_the_app(self):
        url = reverse('help_article', args=['notifications'])
        step = 'first put EquiTab on the Home Screen'
        app = self.get(url, APP)
        self.assertNotContains(app, step)
        self.assertNotContains(app, 'An iPhone gives notifications only to an app on the Home Screen')
        self.assertNotContains(app, 'The number on the icon of the app')
        self.assertContains(app, 'Tell your yard')
        self.assertContains(self.get(url, SAFARI), step)


IOS_APP = Path(settings.BASE_DIR).parent / 'ios-app'


@skipUnless(IOS_APP.is_dir(), 'ios-app/ is not in this checkout')
class ShellSettingsTests(SimpleTestCase):
    """Review items R3 and R4: what iOS and Apple read in Info.plist."""

    def setUp(self):
        with open(IOS_APP / 'ios' / 'App' / 'App' / 'Info.plist', 'rb') as f:
            self.plist = plistlib.load(f)

    def test_the_permission_texts_use_the_name_of_the_app(self):
        name = self.plist['CFBundleDisplayName']
        self.assertEqual(name, 'EquiTab')
        for key in ('NSCameraUsageDescription', 'NSLocationWhenInUseUsageDescription',
                    'NSMicrophoneUsageDescription', 'NSPhotoLibraryUsageDescription'):
            with self.subTest(key=key):
                self.assertTrue(self.plist[key].startswith(f'{name} '), self.plist[key])
                self.assertNotIn('C-Gate', self.plist[key])

    def test_every_phone_of_ios_16_is_arm64(self):
        self.assertEqual(self.plist['UIRequiredDeviceCapabilities'], ['arm64'])
