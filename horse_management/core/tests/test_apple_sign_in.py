"""Sign in with Apple (docs/APPLE_SIGN_IN.md).

Apple is never called. ``requests.post`` in ``core.apple_sign_in`` is
replaced with ``FakeApple``, which answers as Apple's token and revoke
endpoints do. So the tests cover this app's half: the secrets it keeps in
the session, the client secret it signs, the checks on Apple's answer, who
is let in, and when Apple is told to end a link.
"""

import base64
import json
import time
from unittest import mock
from urllib.parse import parse_qs, urlparse

import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, get_user_model
from django.core import mail
from django.core.cache import cache
from django.db import connection
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core import apple_sign_in, mfa
from core.apple_sign_in import AppleSignInError
from core.models import AppleIdentity, AuditEvent, GoogleIdentity
from core.roles_testutils import make_admin, make_user_with_access
from core.views.apple import SESSION_KEY

User = get_user_model()
PW = 'correct-horse-battery-staple'
SUB = '001234.5f6e7d8c9b0a.1234'
WEB_ID = 'app.cgate.yard.web'
APP_ID = 'app.cgate.yard'
TEAM = 'TEAM123456'
KEY_ID = 'KEY1234567'
_KEY = ec.generate_private_key(ec.SECP256R1())
KEY_PEM = _KEY.private_bytes(Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
ON = dict(
    APPLE_TEAM_ID=TEAM, APPLE_SIGN_IN_KEY_ID=KEY_ID, APPLE_SIGN_IN_PRIVATE_KEY=KEY_PEM,
    APPLE_SIGN_IN_SERVICES_ID=WEB_ID, APPLE_BUNDLE_ID=APP_ID,
    APPLE_SIGN_IN_APP=True, APPLE_SIGN_IN_WEB=True,
)
APP_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 CgateApp/1.0'


def _b64(data):
    return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b'=').decode()


def _unb64(text):
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


def id_token(**claims):
    """An ID token as Apple's token endpoint returns it. Not signed: the
    app does not check the signature of a token that it fetched itself."""
    return f"{_b64({'alg': 'RS256', 'kid': 'k'})}.{_b64(claims)}.c2lnbmF0dXJl"


def claims_for(nonce, /, **changes):
    claims = {
        'iss': 'https://appleid.apple.com',
        'aud': WEB_ID,
        'sub': SUB,
        'nonce': nonce,
        'iat': int(time.time()),
        'exp': int(time.time()) + 600,
        'auth_time': int(time.time()),
    }
    claims.update(changes)
    return {k: v for k, v in claims.items() if v is not None}


class FakeApple:
    """Apple's token and revoke endpoints. Records each request."""

    def __init__(self, claims=None, *, status=200, refresh_token='new-refresh-token', revoke_status=200):
        self.claims = claims or {}
        self.status = status
        self.refresh_token = refresh_token
        self.revoke_status = revoke_status
        self.calls = []

    def __call__(self, url, data=None, timeout=None):
        self.calls.append((url, dict(data or {})))
        response = mock.Mock()
        if url == apple_sign_in.REVOKE_URL:
            response.status_code = self.revoke_status
            response.json.return_value = {} if self.revoke_status == 200 else {'error': 'invalid_client'}
            return response
        response.status_code = self.status
        if self.status != 200:
            response.json.return_value = {'error': 'invalid_grant'}
        else:
            body = {'access_token': 'unused', 'token_type': 'Bearer', 'expires_in': 3600,
                    'id_token': id_token(**self.claims)}
            if self.refresh_token:
                body['refresh_token'] = self.refresh_token
            response.json.return_value = body
        return response

    def requests_to(self, url):
        return [data for to, data in self.calls if to == url]

    @property
    def token_requests(self):
        return self.requests_to(apple_sign_in.TOKEN_URL)

    @property
    def revoked(self):
        return [data['token'] for data in self.requests_to(apple_sign_in.REVOKE_URL)]


def verify_client_secret(token, public_key):
    """The header and claims of a client secret whose signature is good."""
    head, body, signature = token.split('.')
    raw = _unb64(signature)
    der = encode_dss_signature(int.from_bytes(raw[:32], 'big'), int.from_bytes(raw[32:], 'big'))
    public_key.verify(der, f'{head}.{body}'.encode(), ec.ECDSA(hashes.SHA256()))
    return json.loads(_unb64(head)), json.loads(_unb64(body))


# ── The protocol module ──────────────────────────────────────────────────────

@override_settings(**ON)
class ClientSecretTests(SimpleTestCase):
    def test_the_secret_is_signed_with_our_key_for_one_client_id(self):
        head, claims = verify_client_secret(
            apple_sign_in.client_secret(APP_ID, now=1_800_000_000), _KEY.public_key())
        self.assertEqual(head, {'alg': 'ES256', 'kid': KEY_ID})
        self.assertEqual(claims, {
            'iss': TEAM, 'iat': 1_800_000_000, 'exp': 1_800_000_300,
            'aud': 'https://appleid.apple.com', 'sub': APP_ID,
        })

    def test_a_key_with_escaped_line_breaks_works(self):
        with self.settings(APPLE_SIGN_IN_PRIVATE_KEY=KEY_PEM.replace('\n', '\\n')):
            verify_client_secret(apple_sign_in.client_secret(WEB_ID), _KEY.public_key())

    def test_a_key_that_is_not_an_apple_key_is_refused(self):
        rsa_pem = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(
            Encoding.PEM, PrivateFormat.PKCS8, NoEncryption()).decode()
        for text in ('', 'not a key', rsa_pem):
            with self.settings(APPLE_SIGN_IN_PRIVATE_KEY=text), self.assertLogs('core.apple_sign_in', 'ERROR'):
                with self.assertRaises(AppleSignInError) as caught:
                    apple_sign_in.client_secret(WEB_ID)
            self.assertEqual(caught.exception.reason, 'key_unreadable')


@override_settings(**ON)
class AuthorizationUrlTests(SimpleTestCase):
    def test_the_address_asks_for_a_code_and_no_name_or_email(self):
        url = apple_sign_in.authorization_url(redirect_uri='https://x.test/cb/', state='s-1', nonce='n-1')
        parts = urlparse(url)
        self.assertEqual(f'{parts.scheme}://{parts.netloc}{parts.path}', 'https://appleid.apple.com/auth/authorize')
        query = parse_qs(parts.query)
        self.assertEqual(query, {
            'client_id': [WEB_ID], 'redirect_uri': ['https://x.test/cb/'], 'response_type': ['code'],
            'response_mode': ['query'], 'state': ['s-1'], 'nonce': ['n-1'],
        })
        self.assertNotIn('scope', query)


@override_settings(**ON)
class ClaimCheckTests(SimpleTestCase):
    def _check(self, nonce='n-1', client_id=WEB_ID, **changes):
        return apple_sign_in.check_claims(claims_for('n-1', **changes), client_id=client_id, nonce=nonce)

    def _refused(self, reason, **kwargs):
        with self.assertRaises(AppleSignInError) as caught:
            self._check(**kwargs)
        self.assertEqual(caught.exception.reason, reason)

    def test_good_claims_give_apples_id_for_the_person(self):
        self.assertEqual(self._check(), SUB)

    def test_another_issuer_is_refused(self):
        self._refused('wrong_issuer', iss='https://accounts.google.com')

    def test_a_token_for_another_client_is_refused(self):
        self._refused('wrong_audience', aud=APP_ID)
        self._refused('wrong_audience', client_id=APP_ID)

    def test_a_list_of_audiences_must_name_this_client(self):
        self._check(aud=[WEB_ID, 'other'])
        self._refused('wrong_audience', aud=['other'])

    def test_an_expired_token_is_refused(self):
        self._refused('expired', exp=int(time.time()) - 600)

    def test_a_token_without_an_expiry_is_refused(self):
        self._refused('no_expiry', exp=None)
        self._refused('no_expiry', exp='soon')
        self._refused('no_expiry', exp=True)

    def test_another_attempts_nonce_is_refused(self):
        self._refused('wrong_nonce', nonce='n-2')
        self._refused('wrong_nonce', nonce='')
        with self.assertRaises(AppleSignInError) as caught:
            apple_sign_in.check_claims(claims_for(7), client_id=WEB_ID, nonce='n-1')
        self.assertEqual(caught.exception.reason, 'wrong_nonce')

    def test_a_token_with_no_nonce_is_accepted(self):
        # Apple's pages do not say that the token endpoint always sends one.
        claims = claims_for('n-1')
        del claims['nonce']
        self.assertEqual(apple_sign_in.check_claims(claims, client_id=WEB_ID, nonce='n-1'), SUB)

    def test_a_token_without_a_good_subject_is_refused(self):
        self._refused('no_subject', sub=None)
        self._refused('no_subject', sub='')
        self._refused('no_subject', sub='x' * 256)

    def test_a_malformed_token_is_refused(self):
        for token in ('abc', 'a.b', f"{_b64({})}.bm90IGpzb24.c2ln", f"{_b64({})}.{_b64([1])}.c2ln"):
            with self.assertRaises(AppleSignInError) as caught:
                apple_sign_in.decode_id_token(token)
            self.assertEqual(caught.exception.reason, 'malformed_id_token')


@override_settings(**ON)
class TokenRequestTests(SimpleTestCase):
    def _sign_in(self, apple, **kwargs):
        kwargs = {'code': 'c-1', 'client_id': WEB_ID, 'nonce': 'n-1', **kwargs}
        with mock.patch('core.apple_sign_in.requests.post', side_effect=apple):
            return apple_sign_in.sign_in(**kwargs)

    def test_a_web_code_is_swapped_with_the_return_address(self):
        apple = FakeApple(claims_for('n-1'))
        person = self._sign_in(apple, redirect_uri='https://x.test/cb/')
        self.assertEqual(person, apple_sign_in.AppleSignIn(SUB, WEB_ID, 'new-refresh-token'))
        sent = apple.token_requests[0]
        self.assertEqual(sent['grant_type'], 'authorization_code')
        self.assertEqual(sent['code'], 'c-1')
        self.assertEqual(sent['client_id'], WEB_ID)
        self.assertEqual(sent['redirect_uri'], 'https://x.test/cb/')
        _, claims = verify_client_secret(sent['client_secret'], _KEY.public_key())
        self.assertEqual(claims['sub'], WEB_ID)

    def test_an_app_code_is_swapped_with_the_bundle_id_and_no_return_address(self):
        apple = FakeApple(claims_for('n-1', aud=APP_ID))
        self.assertEqual(self._sign_in(apple, client_id=APP_ID).client_id, APP_ID)
        self.assertNotIn('redirect_uri', apple.token_requests[0])

    def test_an_answer_with_no_refresh_token_still_signs_in(self):
        self.assertEqual(self._sign_in(FakeApple(claims_for('n-1'), refresh_token='')).refresh_token, '')

    def test_refusals_and_faults(self):
        def raises(*args, **kwargs):
            raise requests.ConnectionError('secret text')

        cases = [
            ('token_request_refused', FakeApple(claims_for('n-1'), status=400)),
            ('token_request_failed', raises),
        ]
        for reason, apple in cases:
            with self.assertLogs('core.apple_sign_in', 'WARNING') as logs, self.assertRaises(AppleSignInError) as caught:
                self._sign_in(apple)
            self.assertEqual(caught.exception.reason, reason)
            self.assertNotIn('secret text', '\n'.join(logs.output))

    def test_an_answer_without_an_id_token_is_refused(self):
        response = mock.Mock(status_code=200)
        response.json.return_value = {'access_token': 'x'}
        with mock.patch('core.apple_sign_in.requests.post', return_value=response):
            with self.assertRaises(AppleSignInError) as caught:
                apple_sign_in.sign_in(code='c', client_id=WEB_ID, nonce='n')
        self.assertEqual(caught.exception.reason, 'no_id_token')

    def test_no_code_is_not_sent(self):
        apple = FakeApple(claims_for('n-1'))
        for code in ('', None, 'x' * 2001):
            with self.assertRaises(AppleSignInError):
                self._sign_in(apple, code=code)
        self.assertEqual(apple.calls, [])


@override_settings(**ON)
class RevokeTests(SimpleTestCase):
    def _revoke(self, apple, **kwargs):
        kwargs = {'client_id': APP_ID, 'refresh_token': 'r-1', **kwargs}
        with mock.patch('core.apple_sign_in.requests.post', side_effect=apple):
            return apple_sign_in.revoke(**kwargs)

    def test_revoke_sends_the_refresh_token_for_its_client_id(self):
        apple = FakeApple()
        self.assertTrue(self._revoke(apple))
        sent = apple.requests_to(apple_sign_in.REVOKE_URL)[0]
        self.assertEqual(sent['client_id'], APP_ID)
        self.assertEqual(sent['token'], 'r-1')
        self.assertEqual(sent['token_type_hint'], 'refresh_token')
        _, claims = verify_client_secret(sent['client_secret'], _KEY.public_key())
        self.assertEqual(claims['sub'], APP_ID)

    def test_a_refusal_or_a_fault_is_logged_not_raised(self):
        with self.assertLogs('core.apple_sign_in', 'WARNING'):
            self.assertFalse(self._revoke(FakeApple(revoke_status=400)))

        def raises(*args, **kwargs):
            raise requests.Timeout()

        with self.assertLogs('core.apple_sign_in', 'WARNING'):
            self.assertFalse(self._revoke(raises))

    def test_nothing_is_sent_without_a_token(self):
        apple = FakeApple()
        self.assertFalse(self._revoke(apple, refresh_token=''))
        self.assertFalse(self._revoke(apple, client_id=''))
        self.assertEqual(apple.calls, [])


# ── The flows ────────────────────────────────────────────────────────────────

class AppleFlowMixin:
    """Drive the flows the way a browser and the app do, with Apple faked."""

    def setUp(self):
        super().setUp()
        cache.clear()  # the start views are rate limited through the cache
        self.user = make_user_with_access('jo@example.com', password=PW, horses='view')
        self.user.email = 'jo@example.com'
        self.user.save(update_fields=['email'])
        self.apple = None

    def link(self, user=None, sub=SUB, client_id=WEB_ID, token='old-refresh-token'):
        return AppleIdentity.objects.create(
            user=user or self.user, sub=sub, client_id=client_id, refresh_token=token)

    def flow(self, client=None):
        return (client or self.client).session[SESSION_KEY]

    def _with_apple(self, apple, call):
        """Run ``call`` with Apple faked, and run what waits for the commit
        (the revoke) while Apple is still faked."""
        self.apple = apple
        with mock.patch('core.apple_sign_in.requests.post', side_effect=apple):
            with self.captureOnCommitCallbacks(execute=True):
                return call()

    def start(self, client=None, mode='login', **extra):
        return (client or self.client).post(reverse('apple_start'), {'mode': mode, **extra})

    def callback(self, client=None, claims=None, state=None, code='auth-code', apple=None, **params):
        """Come back from Apple. ``claims`` change the ID token."""
        client = client or self.client
        flow = client.session.get(SESSION_KEY) or {}
        query = {'state': flow.get('state', '') if state is None else state, **params}
        if code is not None:
            query['code'] = code
        apple = apple or FakeApple(claims_for(flow.get('nonce', ''), **(claims or {})))
        return self._with_apple(apple, lambda: client.get(reverse('apple_callback'), query))

    def sign_in(self, client=None, **kwargs):
        self.start(client)
        return self.callback(client, **kwargs)

    def app_start(self, client=None, mode='login', **extra):
        return (client or self.client).post(
            reverse('apple_app_start'), {'mode': mode, **extra}, HTTP_USER_AGENT=APP_UA)

    def app_finish(self, client=None, claims=None, code='device-code', error='', apple=None):
        client = client or self.client
        flow = client.session.get(SESSION_KEY) or {}
        apple = apple or FakeApple(claims_for(flow.get('nonce', ''), **{'aud': APP_ID, **(claims or {})}))
        return self._with_apple(apple, lambda: client.post(
            reverse('apple_app_finish'), {'code': code, 'error': error}, HTTP_USER_AGENT=APP_UA))

    def signed_in_as(self, client=None):
        return (client or self.client).session.get('_auth_user_id')

    def messages_of(self, response):
        return [str(m) for m in response.wsgi_request._messages]


@override_settings(APPLE_SIGN_IN_APP=False, APPLE_SIGN_IN_WEB=False)
class FeatureOffTests(AppleFlowMixin, TestCase):
    def test_no_address_answers(self):
        self.assertEqual(self.client.post(reverse('apple_start')).status_code, 404)
        self.assertEqual(self.client.get(reverse('apple_callback')).status_code, 404)
        self.assertEqual(self.client.post(reverse('apple_app_start')).status_code, 404)
        self.assertEqual(self.client.post(reverse('apple_app_finish')).status_code, 404)

    def test_no_button_in_a_browser_or_in_the_app(self):
        self.assertNotContains(self.client.get(reverse('login')), 'data-apple-start')
        self.assertNotContains(self.client.get(reverse('login'), HTTP_USER_AGENT=APP_UA), 'data-apple-start')

    @override_settings(APPLE_SIGN_IN_APP=True)
    def test_without_the_services_id_only_the_app_has_the_button(self):
        self.assertNotContains(self.client.get(reverse('login')), 'data-apple-start')
        page = self.client.get(reverse('login'), HTTP_USER_AGENT=APP_UA)
        self.assertContains(page, 'Sign in with Apple')
        self.assertEqual(self.client.post(reverse('apple_start')).status_code, 404)
        self.assertEqual(self.app_start().status_code, 200)


@override_settings(**ON)
class WebSignInTests(AppleFlowMixin, TestCase):
    def test_sign_in_page_offers_apple(self):
        page = self.client.get(reverse('login'))
        self.assertContains(page, 'Sign in with Apple')
        self.assertContains(page, f'action="{reverse("apple_start")}" hx-boost="false" data-apple-start')
        self.assertContains(page, 'name="mode" value="login"')
        self.assertContains(page, 'js/apple_app.js')

    def test_start_needs_a_post(self):
        self.assertEqual(self.client.get(reverse('apple_start')).status_code, 405)

    def test_start_sends_the_browser_to_apple_and_keeps_the_attempt(self):
        response = self.start()
        self.assertEqual(response.status_code, 302)
        query = parse_qs(urlparse(response.url).query)
        flow = self.flow()
        self.assertEqual(query['state'], [flow['state']])
        self.assertEqual(query['nonce'], [flow['nonce']])
        self.assertEqual(query['redirect_uri'], ['http://testserver/accounts/apple/callback/'])
        self.assertEqual(flow['mode'], 'login')

    def test_a_linked_apple_id_signs_in(self):
        self.link()
        response = self.sign_in()
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(int(self.signed_in_as()), self.user.pk)
        self.assertEqual(self.client.session[BACKEND_SESSION_KEY], 'core.auth_backends.AppleBackend')
        self.assertEqual(self.apple.token_requests[0]['redirect_uri'], 'http://testserver/accounts/apple/callback/')
        identity = AppleIdentity.objects.get()
        self.assertIsNotNone(identity.last_used_at)
        # Apple's newest token is kept, for the revoke, and encrypted.
        self.assertEqual(identity.refresh_token, 'new-refresh-token')
        with connection.cursor() as cursor:
            cursor.execute('SELECT refresh_token FROM core_appleidentity')
            self.assertTrue(cursor.fetchone()[0].startswith('enc$'))
        self.assertEqual(self.apple.revoked, [])
        event = AuditEvent.objects.filter(action=AuditEvent.Action.SIGNED_IN).latest('pk')
        self.assertEqual(event.detail, 'Apple')

    def test_the_page_from_before_is_kept(self):
        self.link()
        self.start(next='/horses/')
        self.assertRedirects(self.callback(), '/horses/', fetch_redirect_response=False)

    def test_an_apple_id_linked_to_nobody_is_refused_and_let_go(self):
        response = self.sign_in()
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertIsNone(self.signed_in_as())
        self.assertIn('No EquiTab account uses that Apple ID', ' '.join(self.messages_of(response)))
        self.assertEqual(AuditEvent.objects.get(action=AuditEvent.Action.APPLE_SIGN_IN_REFUSED).detail,
                         'No user is linked to this Apple ID')
        # Apple is told to end the link it just made for a stranger.
        self.assertEqual(self.apple.revoked, ['new-refresh-token'])

    def test_a_deactivated_user_is_refused_and_the_link_stays(self):
        self.link()
        self.user.is_active = False
        self.user.save(update_fields=['is_active'])
        self.sign_in()
        self.assertIsNone(self.signed_in_as())
        self.assertEqual(self.apple.revoked, [])
        self.assertTrue(AppleIdentity.objects.exists())

    def test_the_stored_refresh_token_is_encrypted(self):
        self.link(token='plain-token')
        with connection.cursor() as cursor:
            cursor.execute('SELECT refresh_token FROM core_appleidentity')
            (raw,) = cursor.fetchone()
        self.assertTrue(raw.startswith('enc$'))
        self.assertNotIn('plain-token', raw)
        self.assertEqual(AppleIdentity.objects.get().refresh_token, 'plain-token')

    def test_a_signed_in_person_who_starts_again_goes_on(self):
        self.client.force_login(self.user)
        response = self.start()
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)


@override_settings(**ON)
class CallbackRefusalTests(AppleFlowMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.link()

    def assertFailed(self, response):
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertIsNone(self.signed_in_as())

    def test_another_state_is_refused(self):
        self.start()
        with self.assertLogs('core.views.apple', 'WARNING'):
            self.assertFailed(self.callback(state='other'))
        self.assertEqual(self.apple.calls, [])

    def test_no_attempt_in_the_session_is_refused(self):
        self.assertFailed(self.callback(state='x'))
        self.assertEqual(self.apple.calls, [])

    def test_an_attempt_is_answered_once(self):
        self.start()
        flow = self.flow()
        self.callback()
        self.client.post(reverse('logout'))
        session = self.client.session
        session[SESSION_KEY] = None
        session.save()
        self.assertFailed(self.callback(state=flow['state']))

    def test_an_old_attempt_is_refused(self):
        self.start()
        session = self.client.session
        flow = session[SESSION_KEY]
        flow['started'] -= 11 * 60
        session[SESSION_KEY] = flow
        session.save()
        self.assertFailed(self.callback())

    def test_cancel_at_apple_says_so(self):
        self.start()
        response = self.callback(code=None, error='user_cancelled_authorize')
        self.assertFailed(response)
        self.assertEqual(self.messages_of(response), ['Sign in with Apple was cancelled.'])

    def test_another_error_from_apple_fails(self):
        self.start()
        with self.assertLogs('core.views.apple', 'WARNING'):
            response = self.callback(code=None, error='invalid_request')
        self.assertFailed(response)
        self.assertEqual(self.messages_of(response), ['Sign in with Apple did not finish. Please try again.'])

    def test_a_code_that_apple_refuses_fails(self):
        self.start()
        with self.assertLogs('core.views.apple', 'WARNING'):
            self.assertFailed(self.callback(apple=FakeApple(status=400)))

    def test_a_token_for_another_attempt_fails(self):
        self.start()
        with self.assertLogs('core.views.apple', 'WARNING'):
            self.assertFailed(self.callback(claims={'nonce': 'another'}))

    def test_a_token_for_the_app_is_refused_on_the_website(self):
        self.start()
        with self.assertLogs('core.views.apple', 'WARNING'):
            self.assertFailed(self.callback(claims={'aud': APP_ID}))


@override_settings(**ON)
class TwoStepTests(AppleFlowMixin, TestCase):
    """Apple's check counts as the second step, as Google's does."""

    def setUp(self):
        super().setUp()
        from core.tests.test_account_security import enrol

        enrol(self.user)
        self.link()

    def test_no_code_is_asked_after_apple(self):
        self.sign_in()
        self.assertEqual(int(self.signed_in_as()), self.user.pk)
        self.assertEqual(self.client.get(reverse('account_security')).status_code, 200)
        # The code page has nothing to ask, so it sends the person on.
        response = self.client.get(reverse('mfa_verify'))
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    @override_settings(APPLE_SIGN_IN_SKIPS_TWO_STEP=False)
    def test_the_code_is_asked_when_the_setting_is_off(self):
        self.sign_in()
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('mfa_verify'), response.url)

    @override_settings(MFA_REQUIRED_FOR_ADMINS=True)
    def test_an_administrator_signing_in_with_apple_need_not_set_up_two_step(self):
        admin = make_admin('boss', email='boss@example.com')
        self.link(user=admin, sub='admin-sub')
        self.sign_in(claims={'sub': 'admin-sub'})
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)

    def test_a_password_sign_in_still_asks_for_the_code(self):
        request = mock.Mock(session={BACKEND_SESSION_KEY: 'core.auth_backends.EmailOrUsernameBackend'})
        self.assertFalse(mfa.passed_by_provider(request))
        request.session = {BACKEND_SESSION_KEY: 'core.auth_backends.AppleBackend'}
        self.assertTrue(mfa.passed_by_apple(request))
        self.assertTrue(mfa.passed_by_provider(request))


@override_settings(**ON)
class ConnectTests(AppleFlowMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def connect(self, **kwargs):
        self.start(mode='connect')
        return self.callback(**kwargs)

    def test_account_security_offers_apple(self):
        page = self.client.get(reverse('account_security'))
        self.assertContains(page, 'Sign In with Apple')
        self.assertContains(page, 'Continue with Apple')
        self.assertContains(page, 'name="mode" value="connect"')

    def test_connect_links_the_apple_id(self):
        response = self.connect()
        self.assertRedirects(response, reverse('account_security'), fetch_redirect_response=False)
        identity = AppleIdentity.objects.get(user=self.user)
        self.assertEqual((identity.sub, identity.client_id, identity.refresh_token),
                         (SUB, WEB_ID, 'new-refresh-token'))
        self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.APPLE_LINKED,
                                                  target_user=self.user).exists())
        page = self.client.get(reverse('account_security'))
        self.assertContains(page, 'You can sign in with your Apple ID.')

        # And then it signs in.
        self.client.post(reverse('logout'))
        self.sign_in()
        self.assertEqual(int(self.signed_in_as()), self.user.pk)

    def test_connect_needs_a_recent_confirm(self):
        session = self.client.session
        from core.middleware import SESSION_STARTED_KEY
        session[SESSION_STARTED_KEY] = int(time.time()) - 3600
        session.save()
        response = self.start(mode='connect')
        self.assertTrue(response['Location'].startswith(reverse('reauth')))
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_an_apple_id_of_another_user_is_refused(self):
        other = make_user_with_access('sam@example.com', password=PW, horses='view')
        self.link(user=other)
        response = self.connect()
        self.assertEqual(self.messages_of(response), ['That Apple ID is connected to another EquiTab user.'])
        self.assertFalse(AppleIdentity.objects.filter(user=self.user).exists())
        # Not let go: the Apple ID is linked here, to the other user.
        self.assertEqual(self.apple.revoked, [])

    def test_a_second_apple_id_is_refused_and_let_go(self):
        self.link(sub='first-sub')
        response = self.connect()
        self.assertIn('Disconnect it first', self.messages_of(response)[0])
        self.assertEqual(AppleIdentity.objects.get(user=self.user).sub, 'first-sub')
        self.assertEqual(self.apple.revoked, ['new-refresh-token'])

    def test_signed_in_as_someone_else_at_the_end_fails(self):
        self.start(mode='connect')
        session = self.client.session
        flow = session[SESSION_KEY]
        flow['user_id'] = self.user.pk + 999
        session[SESSION_KEY] = flow
        session.save()
        self.assertRedirects(self.callback(), reverse('login'), fetch_redirect_response=False)
        self.assertFalse(AppleIdentity.objects.exists())

    def test_disconnect_removes_the_link_and_tells_apple(self):
        self.link(client_id=APP_ID, token='stored-token')
        response = self._with_apple(FakeApple(), lambda: self.client.post(reverse('apple_disconnect')))
        self.assertRedirects(response, reverse('account_security'), fetch_redirect_response=False)
        self.assertFalse(AppleIdentity.objects.exists())
        self.assertEqual(self.apple.revoked, ['stored-token'])
        self.assertEqual(self.apple.requests_to(apple_sign_in.REVOKE_URL)[0]['client_id'], APP_ID)
        self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.APPLE_UNLINKED).exists())

    def test_disconnect_is_refused_when_apple_is_the_only_way_in(self):
        self.user.set_unusable_password()
        self.user.save()
        self.client.force_login(self.user)
        self.link()
        self._with_apple(FakeApple(), lambda: self.client.post(reverse('apple_disconnect')))
        self.assertTrue(AppleIdentity.objects.exists())
        self.assertEqual(self.apple.revoked, [])
        self.assertContains(self.client.get(reverse('account_security')), 'Apple is your only way to sign in')

    def test_with_google_and_no_password_either_can_go_but_not_both(self):
        self.user.set_unusable_password()
        self.user.save()
        self.client.force_login(self.user)
        self.link()
        GoogleIdentity.objects.create(user=self.user, sub='g-sub', email='jo@example.com')
        self._with_apple(FakeApple(), lambda: self.client.post(reverse('apple_disconnect')))
        self.assertFalse(AppleIdentity.objects.exists())
        self.client.post(reverse('google_disconnect'))
        self.assertTrue(GoogleIdentity.objects.exists())

    def test_google_can_go_when_apple_stays(self):
        self.user.set_unusable_password()
        self.user.save()
        self.client.force_login(self.user)
        self.link()
        GoogleIdentity.objects.create(user=self.user, sub='g-sub', email='jo@example.com')
        self.client.post(reverse('google_disconnect'))
        self.assertFalse(GoogleIdentity.objects.exists())

    def test_disconnect_needs_post_and_a_signed_in_user(self):
        self.link()
        self.assertEqual(self.client.get(reverse('apple_disconnect')).status_code, 405)
        anonymous = Client()
        self.assertEqual(anonymous.post(reverse('apple_disconnect')).status_code, 302)
        self.assertTrue(AppleIdentity.objects.exists())


@override_settings(**ON)
class InviteTests(AppleFlowMixin, TestCase):
    """The invitation link proves the mailbox; Apple proves the Apple ID."""

    def setUp(self):
        super().setUp()
        import re

        from core.models import Role

        self.admin = make_admin('inviter', email='inviter@example.com', first_name='Ada')
        role = Role.objects.create(name='Groom', access={'horses': 'view'})
        admin_client = Client()
        admin_client.force_login(self.admin)
        admin_client.post(reverse('user_create'), {
            'first_name': 'Nina', 'last_name': '', 'email': 'new@example.com',
            'role': role.pk, 'password1': '', 'password2': '',
        })
        self.invited = User.objects.get(email='new@example.com')
        match = re.search(r'https?://[^/]+(/accounts/invite/\S+)', mail.outbox[-1].body)
        self.link_url = match.group(1)
        self.uidb64 = self.link_url.split('/')[3]

    def open_invitation(self, client=None):
        client = client or self.client
        response = client.get(self.link_url)
        self.assertEqual(response.status_code, 302)
        return client.get(response.url)

    def accept(self, client=None, **kwargs):
        client = client or self.client
        self.open_invitation(client)
        self.start(client, mode='invite', uidb64=self.uidb64)
        return self.callback(client, **kwargs)

    def test_invitation_page_offers_apple_and_a_password(self):
        page = self.open_invitation()
        self.assertContains(page, 'Continue with Apple')
        self.assertContains(page, f'name="uidb64" value="{self.uidb64}"')
        self.assertContains(page, 'name="new_password1"')

    def test_accepting_with_apple_links_and_signs_in(self):
        response = self.accept(claims={'sub': 'nina-sub'})
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(int(self.signed_in_as()), self.invited.pk)
        self.assertEqual(AppleIdentity.objects.get(user=self.invited).sub, 'nina-sub')
        accepted = AuditEvent.objects.get(action=AuditEvent.Action.INVITE_ACCEPTED)
        self.assertEqual(accepted.detail, 'Apple')
        self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.APPLE_LINKED).exists())

    def test_the_invitation_works_once(self):
        self.accept(claims={'sub': 'nina-sub'})
        other = Client()
        page = other.get(self.link_url, follow=True)
        self.assertNotContains(page, 'Continue with Apple')

    def test_an_apple_id_of_another_user_is_refused(self):
        self.link(sub='taken-sub')
        response = self.accept(claims={'sub': 'taken-sub'})
        self.assertIsNone(self.signed_in_as())
        self.assertIn('/accounts/invite/', response['Location'])
        self.assertFalse(AppleIdentity.objects.filter(user=self.invited).exists())
        self.assertEqual(self.apple.revoked, [])

    def test_an_invitation_that_expired_while_at_apple_is_refused_and_let_go(self):
        self.open_invitation()
        self.start(mode='invite', uidb64=self.uidb64)
        self.invited.set_password('now-has-one-123')
        self.invited.save()
        response = self.callback(claims={'sub': 'nina-sub'})
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertFalse(AppleIdentity.objects.exists())
        self.assertEqual(self.apple.revoked, ['new-refresh-token'])

    def test_start_without_the_invitation_in_the_session_is_refused(self):
        response = self.start(mode='invite', uidb64=self.uidb64)
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_an_invited_person_with_apple_needs_no_new_invitation(self):
        self.accept(claims={'sub': 'nina-sub'})
        page = self.admin_page()
        self.assertContains(page, 'Signs in with Apple')
        self.assertNotContains(page, 'No password yet')

    def admin_page(self):
        admin = Client()
        admin.force_login(self.admin)
        return admin.get(reverse('user_update', args=[self.invited.pk]))


@override_settings(**ON)
class AppFlowTests(AppleFlowMixin, TestCase):
    def test_the_app_sees_the_button(self):
        page = self.client.get(reverse('login'), HTTP_USER_AGENT=APP_UA)
        self.assertContains(page, f'data-app-start="{reverse("apple_app_start")}"')
        self.assertContains(page, f'data-app-finish="{reverse("apple_app_finish")}"')

    def test_start_answers_the_nonce_of_a_new_attempt(self):
        response = self.app_start()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'nonce': self.flow()['nonce']})
        self.assertEqual(self.app_start(mode='nonsense').json()['nonce'], self.flow()['nonce'])

    def test_start_needs_a_post(self):
        self.assertEqual(self.client.get(reverse('apple_app_start')).status_code, 405)

    def test_start_that_cannot_go_on_answers_where_to_go(self):
        response = self.app_start(mode='connect')
        self.assertEqual(response.json(), {'redirect': reverse('login')})

    def test_a_linked_apple_id_signs_in_with_the_bundle_id(self):
        self.link(client_id=WEB_ID, token='old')
        self.app_start()
        response = self.app_finish()
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(int(self.signed_in_as()), self.user.pk)
        sent = self.apple.token_requests[0]
        self.assertEqual((sent['client_id'], sent['code']), (APP_ID, 'device-code'))
        self.assertNotIn('redirect_uri', sent)
        identity = AppleIdentity.objects.get()
        self.assertEqual((identity.client_id, identity.refresh_token), (APP_ID, 'new-refresh-token'))

    def test_the_app_can_connect_and_accept_too(self):
        self.client.force_login(self.user)
        self.app_start(mode='connect')
        self.app_finish()
        self.assertEqual(AppleIdentity.objects.get().client_id, APP_ID)

    def test_closing_the_sheet_ends_the_attempt_quietly(self):
        self.app_start()
        response = self.app_finish(code='', error='cancelled')
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertEqual(self.messages_of(response), ['Sign in with Apple was cancelled.'])
        self.assertEqual(self.apple.calls, [])
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_a_failure_in_the_app_says_so(self):
        self.app_start()
        response = self.app_finish(code='', error='failed')
        self.assertEqual(self.messages_of(response), ['Sign in with Apple did not finish. Please try again.'])

    def test_no_attempt_in_the_session_fails(self):
        self.link()
        response = self.app_finish()
        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)
        self.assertEqual(self.apple.calls, [])
        self.assertIsNone(self.signed_in_as())

    def test_a_token_for_the_website_is_refused_in_the_app(self):
        self.link()
        self.app_start()
        with self.assertLogs('core.views.apple', 'WARNING'):
            self.app_finish(claims={'aud': WEB_ID})
        self.assertIsNone(self.signed_in_as())

    def test_the_app_files_ask_apple_for_the_sheet(self):
        ios = settings.BASE_DIR.parent / 'ios-app' / 'ios' / 'App' / 'App'
        entitlements = (ios / 'App.entitlements').read_text()
        self.assertIn('<key>com.apple.developer.applesignin</key>', entitlements)
        plugin = (ios / 'CgateAuthPlugin.swift').read_text()
        self.assertIn('CAPPluginMethod(name: "appleSignIn"', plugin)
        # No name and no email address.
        self.assertIn('request.requestedScopes = []', plugin)
        self.assertIn('request.nonce = nonce', plugin)


@override_settings(**ON)
class AdminControlTests(AppleFlowMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.admin = make_admin('boss', email='boss@example.com')
        self.client.force_login(self.admin)
        self.url = reverse('user_update', args=[self.user.pk])

    def test_the_user_page_shows_apple(self):
        self.link()
        page = self.client.get(self.url)
        self.assertContains(page, 'Signs in with Apple or a password')
        self.assertContains(page, 'Disconnect Apple')

    def test_disconnect_removes_the_link_ends_sessions_and_tells_apple(self):
        self.link(token='stored-token')
        jo = Client()
        jo.force_login(self.user)
        self._with_apple(FakeApple(), lambda: self.client.post(self.url, {'apple_disconnect': '1'}))
        self.assertFalse(AppleIdentity.objects.exists())
        self.assertIsNone(jo.session.get('_auth_user_id'))
        self.assertEqual(self.apple.revoked, ['stored-token'])
        event = AuditEvent.objects.get(action=AuditEvent.Action.APPLE_UNLINKED)
        self.assertEqual((event.target_user, event.actor), (self.user, self.admin))

    def test_own_apple_id_is_not_disconnected_here(self):
        self.link(user=self.admin)
        self.client.post(reverse('user_update', args=[self.admin.pk]), {'apple_disconnect': '1'})
        self.assertTrue(AppleIdentity.objects.exists())


@override_settings(**ON)
class AccountDeletionTests(AppleFlowMixin, TestCase):
    def test_deleting_the_account_removes_the_link_and_tells_apple(self):
        from core.account_deletion import delete_account

        self.link(client_id=APP_ID, token='stored-token')
        self._with_apple(FakeApple(), lambda: delete_account(self.user))
        self.assertFalse(AppleIdentity.objects.exists())
        self.assertEqual(self.apple.revoked, ['stored-token'])

    def test_a_refused_deletion_keeps_the_link_and_tells_apple_nothing(self):
        from core.account_deletion import DeletionRefused, delete_account

        self.user.is_superuser = True
        self.user.save(update_fields=['is_superuser'])
        self.link()
        with self.assertRaises(DeletionRefused):
            self._with_apple(FakeApple(), lambda: delete_account(self.user))
        self.assertTrue(AppleIdentity.objects.exists())
        self.assertEqual(self.apple.revoked, [])


class ContentSecurityPolicyTests(SimpleTestCase):
    def test_form_action_allows_apple_only_when_the_website_has_it(self):
        allowed = 'https://appleid.apple.com' in settings.CSP_POLICY['DIRECTIVES']['form-action']
        self.assertEqual(allowed, settings.APPLE_SIGN_IN_WEB)
