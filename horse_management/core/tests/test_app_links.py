"""Links that open the iPhone app (docs/TESTFLIGHT_PLAN.md, item N10).

The file /.well-known/apple-app-site-association (core/views/well_known.py)
says which paths of this site open the C-Gate app. The app says which site
it opens for (ios-app/ios/App/App/App.entitlements).
"""

import json
import plistlib
import re
from fnmatch import fnmatchcase
from pathlib import Path
from unittest import skipUnless
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from marketing.search import PUBLIC_PATHS

URL = '/.well-known/apple-app-site-association'
IOS_APP = Path(settings.BASE_DIR).parent / 'ios-app'
APPLE = {'APPLE_TEAM_ID': 'ABCDE12345', 'APPLE_BUNDLE_ID': 'app.cgate.yard', 'SITE_URL': ''}


def opens_app(path, components):
    """Apple's rule: the first pattern that matches the path decides. A
    pattern's "*" is any text, "/" included; "?" is one character."""
    for component in components:
        if fnmatchcase(path, component['/']):
            return not component.get('exclude', False)
    return False


@override_settings(**APPLE)
class FileTests(TestCase):
    def get(self, **extra):
        return self.client.get(URL, **extra)

    def components(self):
        return json.loads(self.get().content)['applinks']['details'][0]['components']

    @override_settings(APPLE_TEAM_ID='')
    def test_no_file_without_the_team(self):
        self.assertEqual(self.get().status_code, 404)

    def test_the_file_names_the_app(self):
        response = self.get()
        # Apple reads JSON, at this address, with no redirect.
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        data = json.loads(response.content)
        self.assertEqual(data['applinks']['details'][0]['appIDs'], ['ABCDE12345.app.cgate.yard'])
        self.assertEqual(data['webcredentials']['apps'], ['ABCDE12345.app.cgate.yard'])
        # Apple refuses a file over 128 KB.
        self.assertLess(len(response.content), 128 * 1024)

    def test_signed_in_the_same(self):
        self.client.force_login(get_user_model().objects.create_user('kim', 'kim@example.com', 'pw-pw-pw-pw-12'))
        self.assertEqual(self.get().status_code, 200)

    @override_settings(SITE_URL='https://c-gate.app', ALLOWED_HOSTS=['c-gate.app', 'cgate.up.railway.app'])
    def test_only_on_the_main_address(self):
        self.assertEqual(self.get(HTTP_HOST='c-gate.app').status_code, 200)
        # A Railway address: the links in emails do not use it.
        self.assertEqual(self.get(HTTP_HOST='cgate.up.railway.app').status_code, 404)

    def test_the_pages_in_emails_open_the_app(self):
        components = self.components()
        for path in (
            reverse('dashboard'),
            reverse('invite_confirm', args=['MQ', 'set-password']),
            reverse('password_reset_confirm', args=['MQ', 'set-password']),
            reverse('notification_open', args=[5]),
            reverse('profile'),
            reverse('horse_list'),
            reverse('help_index'),
        ):
            with self.subTest(path=path):
                self.assertTrue(opens_app(path, components))

    def test_these_stay_in_safari(self):
        components = self.components()
        paths = [
            *(path for path in PUBLIC_PATHS if path != '/'),
            reverse('marketing:robots_txt'),
            reverse('marketing:sitemap_xml'),
            '/0123456789abcdef.txt',
            reverse('google_callback'),
            reverse('google_start'),
            reverse('google_app_start'),
            reverse('xero_connect'),
            reverse('xero_callback'),
            '/o/an-owner-key/',
            reverse('email_unsubscribe', args=['token']),
            '/static/css/styles.css',
            URL,
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertFalse(opens_app(path, components))

    def test_the_admin_address_is_not_in_the_file(self):
        # ADMIN_URL is meant to be hard to guess. The file is public.
        admin = settings.ADMIN_URL.strip('/')
        self.assertNotIn(admin, self.get().content.decode())
        self.assertTrue(opens_app(f'/{admin}/', self.components()))


@skipUnless(IOS_APP.is_dir(), 'ios-app/ is not in this checkout')
class AppSideTests(SimpleTestCase):
    def test_the_app_names_the_host_that_it_opens(self):
        config = (IOS_APP / 'capacitor.config.js').read_text()
        address = re.search(r"const DEFAULT_ADDRESS = '([^']+)';", config).group(1)
        host = urlsplit(address).hostname
        with (IOS_APP / 'ios/App/App/App.entitlements').open('rb') as file:
            domains = plistlib.load(file)['com.apple.developer.associated-domains']
        # Change DEFAULT_ADDRESS and the entitlement together (go-live).
        self.assertEqual(domains, [f'applinks:{host}', f'webcredentials:{host}'])
