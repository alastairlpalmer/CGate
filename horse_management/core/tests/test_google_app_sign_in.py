"""Sign in with Google in the iPhone app (docs/TESTFLIGHT_PLAN.md, N1).

The system sign-in sheet and the app's web view are two clients with two
cookie jars: ``self.sheet`` and ``self.app``. Google is mocked as in
test_google_sign_in.py.
"""

import secrets
from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import BACKEND_SESSION_KEY
from django.core import signing
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from core.models import AuditEvent, GoogleIdentity
from core.views import google as google_views
from core.views.google import SESSION_KEY, challenge_of

from .test_google_sign_in import ON, PW, GoogleFlowMixin, User

APP = 'app.cgate.yard'


def answer(response):
    """The query of the app address that closed the sheet."""
    location = response['Location']
    parsed = urlparse(location)
    assert (parsed.scheme, parsed.netloc) == (APP, 'google-sign-in'), location
    return {key: values[0] for key, values in parse_qs(parsed.query).items()}


@override_settings(**ON)
class AppSignInTests(GoogleFlowMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.sheet = Client()   # the system sign-in sheet (Safari's cookies)
        self.app = Client()     # the app's own web view
        self.verifier = secrets.token_urlsafe(32)
        self.challenge = challenge_of(self.verifier)

    def start_in_sheet(self, challenge=None):
        return self.sheet.get(reverse('google_app_start'), {'challenge': challenge or self.challenge})

    def back_from_google(self, **kwargs):
        return self.callback(self.sheet, **kwargs)

    def finish_in_app(self, code=None, verifier=None, **fields):
        data = {'verifier': self.verifier if verifier is None else verifier, **fields}
        if code is not None:
            data['code'] = code
        return self.app.post(reverse('google_app_finish'), data)

    def code_for_the_app(self):
        self.start_in_sheet()
        return answer(self.back_from_google())['code']

    # ── The steps ──────────────────────────────────────────────────────────

    def test_the_sheet_goes_to_google_with_the_web_redirect_address(self):
        response = self.start_in_sheet()
        url = urlparse(response['Location'])
        self.assertEqual(url.netloc, 'accounts.google.com')
        query = parse_qs(url.query)
        self.assertEqual(query['redirect_uri'], ['http://testserver/accounts/google/callback/'])
        self.assertEqual(self.sheet.session[SESSION_KEY]['app_challenge'], self.challenge)

    def test_the_app_is_signed_in_and_the_sheet_is_not(self):
        self.link()
        code = self.code_for_the_app()
        self.assertIsNone(self.signed_in_as(self.sheet))
        response = self.finish_in_app(code)
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(int(self.signed_in_as(self.app)), self.user.pk)
        self.assertEqual(self.app.session[BACKEND_SESSION_KEY], google_views.BACKEND)
        self.assertIsNotNone(GoogleIdentity.objects.get(user=self.user).last_used_at)
        event = AuditEvent.objects.get(action=AuditEvent.Action.SIGNED_IN, target_user=self.user)
        self.assertEqual(event.detail, 'Google')

    def test_the_app_goes_to_next(self):
        self.link()
        response = self.finish_in_app(self.code_for_the_app(), next='/horses/')
        self.assertRedirects(response, '/horses/', fetch_redirect_response=False)
        response = self.finish_in_app(self._fresh_code(), next='https://evil.example/')
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def _fresh_code(self):
        self.app.logout()
        self.sheet = Client()
        return self.code_for_the_app()

    # ── The code ───────────────────────────────────────────────────────────

    def test_a_code_works_once(self):
        self.link()
        code = self.code_for_the_app()
        self.finish_in_app(code)
        other = Client()
        response = other.post(reverse('google_app_finish'), {'code': code, 'verifier': self.verifier})
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertIsNone(self.signed_in_as(other))

    def test_a_code_needs_the_app_s_verifier(self):
        self.link()
        code = self.code_for_the_app()
        for verifier in (secrets.token_urlsafe(32), '', 'short', 'x' * 200, self.challenge):
            with self.subTest(verifier=verifier):
                self.finish_in_app(code, verifier=verifier)
                self.assertIsNone(self.signed_in_as(self.app))

    def test_a_code_expires(self):
        self.link()
        code = self.code_for_the_app()
        with mock.patch.object(google_views, 'APP_CODE_MAX_AGE', -1):
            self.finish_in_app(code)
        self.assertIsNone(self.signed_in_as(self.app))

    def test_a_made_up_or_changed_code_is_refused(self):
        self.link()
        made_up = signing.dumps({'u': self.user.pk, 'c': self.challenge, 'l': ''}, salt='another-salt')
        for code in ('', 'not-a-code', made_up, self.code_for_the_app()[:-2] + 'xx'):
            with self.subTest(code=code[:20]):
                response = self.finish_in_app(code)
                self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
                self.assertIsNone(self.signed_in_as(self.app))

    def test_a_user_deactivated_or_unlinked_after_the_sheet_is_refused(self):
        identity = self.link()
        code = self.code_for_the_app()
        identity.delete()
        self.finish_in_app(code)
        self.assertIsNone(self.signed_in_as(self.app))
        self.link()
        code = self._fresh_code()
        User.objects.filter(pk=self.user.pk).update(is_active=False)
        self.finish_in_app(code)
        self.assertIsNone(self.signed_in_as(self.app))

    def test_the_finish_needs_the_csrf_token(self):
        self.link()
        code = self.code_for_the_app()
        strict = Client(enforce_csrf_checks=True)
        response = strict.post(reverse('google_app_finish'), {'code': code, 'verifier': self.verifier})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.app.get(reverse('google_app_finish')).status_code, 405)

    # ── What goes wrong ─────────────────────────────────────────────────────

    def test_no_linked_user_closes_the_sheet_with_refused(self):
        self.start_in_sheet()
        response = self.back_from_google()
        self.assertEqual(answer(response), {'error': 'refused'})
        self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.GOOGLE_SIGN_IN_REFUSED).exists())
        response = self.finish_in_app(error='refused')
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertContains(self.app.get(reverse('login')), 'No EquiTab account uses that Google account')

    def test_cancel_at_google_closes_the_sheet(self):
        self.start_in_sheet()
        response = self.back_from_google(code=None, error='access_denied')
        self.assertEqual(answer(response), {'error': 'cancelled'})
        self.finish_in_app(error='cancelled')
        self.assertContains(self.app.get(reverse('login')), 'Google sign-in was cancelled.')

    def test_a_failed_check_closes_the_sheet_with_failed(self):
        self.link()
        self.start_in_sheet()
        response = self.back_from_google(state='wrong')
        self.assertEqual(answer(response), {'error': 'failed'})

    def test_a_bad_challenge_closes_the_sheet(self):
        for challenge in ('short', 'x' * 44, 'a' * 42 + '+'):
            with self.subTest(challenge=challenge):
                self.assertEqual(answer(self.start_in_sheet(challenge)), {'error': 'failed'})
        self.assertNotIn(SESSION_KEY, self.sheet.session)

    def test_too_many_starts_close_the_sheet_with_busy(self):
        cache.clear()
        with override_settings(GOOGLE_SIGN_IN_LIMIT_PER_IP=1):
            self.start_in_sheet()
            self.assertEqual(answer(self.start_in_sheet()), {'error': 'busy'})

    def test_the_web_sign_in_is_not_changed(self):
        self.link()
        response = self.sign_in()
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(int(self.signed_in_as()), self.user.pk)

    def test_a_password_sign_in_does_not_spend_the_code_of_another_person(self):
        # The code holds the last sign-in of its own person only.
        self.link()
        code = self.code_for_the_app()
        other = User.objects.create_user('sam@example.com', 'sam@example.com', PW)
        Client().post(reverse('login'), {'username': other.username, 'password': PW})
        self.finish_in_app(code)
        self.assertEqual(int(self.signed_in_as(self.app)), self.user.pk)


@override_settings(GOOGLE_SIGN_IN_ENABLED=False)
class AppSignInOffTests(TestCase):

    def test_404_while_google_sign_in_is_off(self):
        self.assertEqual(self.client.get(reverse('google_app_start'), {'challenge': 'a' * 43}).status_code, 404)
        self.assertEqual(self.client.post(reverse('google_app_finish'), {'code': 'x'}).status_code, 404)


@override_settings(**ON)
class AppPagesTests(TestCase):

    def test_the_sign_in_page_gives_the_app_its_addresses(self):
        html = self.client.get(reverse('login')).content.decode()
        self.assertIn('data-google-start', html)
        self.assertIn(f'data-app-start="{reverse("google_app_start")}"', html)
        self.assertIn(f'data-app-finish="{reverse("google_app_finish")}"', html)
        self.assertIn('js/google_app.js', html)

    def test_the_security_page_loads_the_script_for_the_connect_button(self):
        # In the app the script hides "Connect Google": Google refuses an
        # app's web view. It is not in app.bundle.js (every page loads that).
        user = User.objects.create_user('kim@example.com', 'kim@example.com', PW)
        self.client.force_login(user)
        html = self.client.get(reverse('account_security')).content.decode()
        self.assertIn('data-google-start', html)
        self.assertIn('js/google_app.js', html)

    def test_challenge_of_is_rfc_7636(self):
        # RFC 7636, appendix B.
        self.assertEqual(
            challenge_of('dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk'),
            'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM',
        )
