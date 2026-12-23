"""Cookies, privacy and measurement on the public pages
(docs/MARKETING_SITE_PLAN.md, section 4: C1, C3 and C4)."""

import json
import re
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse

from core import analytics
from core.roles_testutils import make_user_with_access

PAGES = ('/', '/pricing/', '/contact/')
SCRIPT = 'js/site_measure.js'
CONFIG = re.compile(r'<script id="site-measure-config" type="application/json">(.*?)</script>', re.S)
MAIN = 'c-gate.app'
PREVIEW = 'c-gate-git-branch.vercel.app'

MEASURED = override_settings(
    MARKETING_SITE_ENABLED=True, POSTHOG_API_KEY='phc_test', POSTHOG_PROXY=True,
    SITE_URL='https://c-gate.app/', ALLOWED_HOSTS=[MAIN, PREVIEW, 'testserver'],
)


def config(html):
    """The settings the page gives static/js/site_measure.js, or None."""
    found = CONFIG.search(html)
    return json.loads(found.group(1)) if found else None


class NoKeyTests(TestCase):
    """Without POSTHOG_API_KEY, the public pages load no measurement at all."""

    @override_settings(MARKETING_SITE_ENABLED=True, POSTHOG_API_KEY='')
    def test_no_script_and_no_control(self):
        for path in PAGES:
            with self.subTest(path=path):
                html = self.client.get(path).content.decode()
                self.assertNotIn(SCRIPT, html)
                self.assertNotIn('site-measure-config', html)
                self.assertNotIn('data-measure-control', html)
                self.assertNotIn('posthog', html.lower())
                # The footer always links to the cookie list.
                self.assertIn('href="/privacy/#cookies"', html)


@MEASURED
class VisitorTests(TestCase):
    """C1: a visitor who is not signed in, on the main address."""

    def get(self, path, **extra):
        return self.client.get(path, HTTP_HOST=MAIN, **extra)

    def test_each_page_has_the_script_and_its_settings(self):
        for path in PAGES:
            with self.subTest(path=path):
                html = self.get(path).content.decode()
                self.assertIn(SCRIPT, html)
                self.assertEqual(config(html), {
                    'api_key': 'phc_test', 'api_host': '/ingest', 'asset_host': '/ingest',
                    'debug': False, 'form_sent': False,
                })
                # Not the app's snippet: that one keeps cookies and can record sessions.
                self.assertNotIn('posthog-config', html)
                self.assertNotIn('localStorage+cookie', html)

    def test_the_script_keeps_nothing_and_records_no_session(self):
        source = (Path(settings.BASE_DIR) / 'static' / SCRIPT).read_text()
        for option in ("persistence: 'memory'", 'disable_session_recording: true', 'autocapture: false',
                       'capture_pageleave: false', "person_profiles: 'never'", 'advanced_disable_flags: true',
                       'disable_external_dependency_loading: true', 'globalPrivacyControl === true'):
            with self.subTest(option=option):
                self.assertIn(option, source)
        for absent in ('localStorage', 'sessionStorage', 'localStorage+cookie'):
            with self.subTest(absent=absent):
                self.assertNotIn(absent, source)

    def test_the_pages_set_no_cookie(self):
        for path in ('/', '/pricing/'):
            with self.subTest(path=path):
                self.assertEqual(dict(self.get(path).cookies), {})

    def test_a_sent_contact_form_is_counted(self):
        self.assertTrue(config(self.get('/contact/?sent=1').content.decode())['form_sent'])
        self.assertFalse(config(self.get('/contact/').content.decode())['form_sent'])
        # The Pricing page with ?sent=1 is not a sent form.
        self.assertFalse(config(self.get('/pricing/?sent=1').content.decode())['form_sent'])

    def test_the_footer_has_the_control_and_the_cookie_link(self):
        html = self.get('/').content.decode()
        self.assertIn('data-measure-control hidden', html)
        self.assertIn('data-measure-off', html)
        self.assertIn('>Do not measure me</button>', html)
        self.assertIn('>Measure my visits again</button>', html)
        self.assertIn('Global Privacy Control', html)
        self.assertIn('href="/privacy/#cookies"', html)

    def test_the_footer_has_the_company_details(self):
        # UK law asks for the name, the number, where it is registered and the registered office.
        for path in ('/', '/pricing/', '/contact/', '/privacy/'):
            html = self.get(path).content.decode()
            for words in ('EquiTab Limited', 'egistered in England and Wales', 'company number 17651927',
                          'Registered office: Colgate Farm, Ham Road, Cheltenham, England, GL54 4EZ.'):
                self.assertIn(words, html, path)

    def test_do_not_measure_me_leaves_out_the_settings(self):
        self.client.cookies['cgate_no_measure'] = '1'
        html = self.get('/').content.decode()
        self.assertIsNone(config(html))
        # The script still loads: it runs the control, to turn measurement on again.
        self.assertIn(SCRIPT, html)
        self.assertIn('data-measure-control', html)

    def test_global_privacy_control_leaves_out_the_settings(self):
        html = self.get('/pricing/', HTTP_SEC_GPC='1').content.decode()
        self.assertIsNone(config(html))

    def test_another_cookie_value_is_not_a_refusal(self):
        self.client.cookies['cgate_no_measure'] = '0'
        self.assertIsNotNone(config(self.get('/').content.decode()))

    def test_no_measurement_on_a_preview_host(self):
        html = self.client.get('/pricing/', HTTP_HOST=PREVIEW).content.decode()
        self.assertNotIn(SCRIPT, html)
        self.assertNotIn('data-measure-control', html)

    @override_settings(POSTHOG_PROXY=False, POSTHOG_HOST='https://eu.i.posthog.com',
                       POSTHOG_ASSET_HOST='https://eu-assets.i.posthog.com')
    def test_without_the_proxy_the_script_talks_to_posthog(self):
        found = config(self.get('/').content.decode())
        self.assertEqual(found['api_host'], 'https://eu.i.posthog.com')
        self.assertEqual(found['asset_host'], 'https://eu-assets.i.posthog.com')

    def test_the_proxy_takes_a_visitor_and_sends_no_cookie(self):
        upstream = MagicMock(status_code=200, content=b'{}', headers={'Content-Type': 'application/json'})
        self.client.cookies['cgate_no_measure'] = '0'
        with patch('requests.request', return_value=upstream) as sent:
            response = self.client.post('/ingest/i/v0/e/', data=b'{}', content_type='application/json',
                                        HTTP_HOST=MAIN)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('Cookie', sent.call_args.kwargs['headers'])


@MEASURED
class SignedInTests(TestCase):
    """A signed-in user keeps the app's own PostHog; the public pages add nothing."""

    def setUp(self):
        analytics._client = None
        patcher = patch.object(analytics, 'get_client', return_value=MagicMock())
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(lambda: setattr(analytics, '_client', None))
        self.client.force_login(make_user_with_access('yard', dashboard='full'))

    def test_no_measurement_script_or_control(self):
        for path in ('/pricing/', '/contact/'):
            with self.subTest(path=path):
                html = self.client.get(path, HTTP_HOST=MAIN).content.decode()
                self.assertNotIn(SCRIPT, html)
                self.assertNotIn('site-measure-config', html)
                self.assertNotIn('data-measure-control', html)

    def test_the_app_keeps_its_own_snippet(self):
        html = self.client.get('/', HTTP_HOST=MAIN).content.decode()
        self.assertIn('posthog-config', html)
        self.assertNotIn(SCRIPT, html)


class PrivacyPageTests(TestCase):
    """C3 and C4: the cookie list and the section on website enquiries."""

    def setUp(self):
        self.html = self.client.get(reverse('privacy_policy')).content.decode()

    def test_the_cookie_list(self):
        self.assertIn('<section id="cookies">', self.html)
        for name in ('csrftoken', 'sessionid', 'two_step_remembered', 'messages', 'cgate_no_measure',
                     'ph_…_posthog', 'cgate-form-draft', 'yardway:sidebar', 'app-shell-'):
            with self.subTest(name=name):
                self.assertIn(f'<code>{name}', self.html)
        self.assertIn('This measurement keeps nothing in your browser: no cookie and no local storage.', self.html)
        self.assertIn('Do not measure me', self.html)
        self.assertIn('Global Privacy Control', self.html)

    def test_the_names_match_the_code(self):
        from core import mfa

        from . import measurement

        self.assertIn(f'<code>{mfa.REMEMBER_COOKIE}</code>', self.html)
        self.assertIn(f'<code>{measurement.OPT_OUT_COOKIE}</code>', self.html)
        self.assertIn(f'<code>{settings.SESSION_COOKIE_NAME}</code>', self.html)
        self.assertIn(f'<code>{settings.CSRF_COOKIE_NAME}</code>', self.html)

    def test_the_section_on_website_enquiries(self):
        self.assertIn('<section id="enquiries">', self.html)
        self.assertIn('7. Website enquiries', self.html)
        self.assertIn('2 years after you send it. Then we delete it automatically.', self.html)
        self.assertIn('We do not keep your IP address with your message.', self.html)

    def test_the_sections_are_in_order(self):
        numbers = [int(n) for n in re.findall(r'<h2>(\d+)\. ', self.html)]
        self.assertEqual(numbers, list(range(1, 13)))
