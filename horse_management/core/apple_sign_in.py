"""Sign in with Apple: the protocol steps (docs/APPLE_SIGN_IN.md).

Two ways to get a code from Apple, one way to use it:

* On the website, ``authorization_url`` sends the browser to Apple, and
  Apple sends it back to /accounts/apple/callback/ with a code. The client
  ID is the website's Services ID.
* In the iPhone app, Apple's own sheet (Face ID) gives the code to the app
  (ios-app/, CgateAuth.appleSignIn), and the app's web view posts it. The
  client ID is the app's bundle ID.

Either way ``sign_in`` swaps the code for tokens at Apple's token endpoint
and reads who signed in from the ID token in that answer. Apple makes the
code for one client ID, and swaps it only with a client secret for that
client ID, which only this server can make: so a code that was copied is
of no use to anybody else.

No scope is asked for. Apple gives no name and no email address, only its
ID for the person in this app (``sub``). That is enough: Sign in with Apple
never makes a user, and the person is already known here.

The refresh token in Apple's answer is kept (encrypted) for ``revoke``
only: when a person disconnects Apple or deletes their account, Apple is
told to end the link. Apple asks apps to do that.

The client secret is a short token signed with our Apple key (ES256),
made again for each request. Nothing here reads the session: the views in
``core/views/apple.py`` keep ``state`` and ``nonce``.
"""

from __future__ import annotations

import base64
import json
import logging
import secrets
import time
from dataclasses import dataclass
from urllib.parse import urlencode

import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from django.conf import settings
from django.db import transaction

logger = logging.getLogger(__name__)

ISSUER = 'https://appleid.apple.com'
AUTHORIZE_URL = f'{ISSUER}/auth/authorize'
TOKEN_URL = f'{ISSUER}/auth/token'
REVOKE_URL = f'{ISSUER}/auth/revoke'
TIMEOUT = 10
# Apple allows up to six months. One request needs a few seconds.
CLIENT_SECRET_SECONDS = 5 * 60
# Allowance for a small difference between this server's clock and Apple's.
CLOCK_LEEWAY = 60
# models.AppleIdentity.sub
SUB_MAX_LENGTH = 255
# Apple's error when the person selects Cancel on its page.
CANCELLED_ERRORS = {'user_cancelled_authorize'}


class AppleSignInError(Exception):
    """A step failed. ``reason`` is a short code for the log and the
    audit trail; it is never shown to the person signing in."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class AppleSignIn:
    """Who signed in, from a checked ID token, and the refresh token
    that Apple gave with it."""

    sub: str
    client_id: str
    refresh_token: str = ''


def app_enabled() -> bool:
    """The key, its ID and the team are set: the iPhone app can use it."""
    return bool(getattr(settings, 'APPLE_SIGN_IN_APP', False))


def web_enabled() -> bool:
    """The Services ID is set too: the website can use it."""
    return bool(getattr(settings, 'APPLE_SIGN_IN_WEB', False))


def web_client_id() -> str:
    return settings.APPLE_SIGN_IN_SERVICES_ID


def app_client_id() -> str:
    return settings.APPLE_BUNDLE_ID


def new_flow() -> dict:
    """The secrets for one attempt. Kept in the session, used once."""
    return {
        'state': secrets.token_urlsafe(32),
        'nonce': secrets.token_urlsafe(32),
    }


def authorization_url(*, redirect_uri: str, state: str, nonce: str) -> str:
    """Where to send the browser so that the person signs in at Apple.

    With no scope, Apple can answer in the address of a GET
    (``response_mode=query``). The session cookie comes with a GET from
    another site, so the callback can check ``state``. A POST from Apple
    (``form_post``, which Apple needs for a name or an email address)
    would come without it.
    """
    params = {
        'client_id': web_client_id(),
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        'response_mode': 'query',
        'state': state,
        'nonce': nonce,
    }
    return f'{AUTHORIZE_URL}?{urlencode(params)}'


# ── The client secret ───────────────────────────────────────────────────────

def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def _private_key():
    text = str(getattr(settings, 'APPLE_SIGN_IN_PRIVATE_KEY', '')).strip().replace('\\n', '\n')
    try:
        key = serialization.load_pem_private_key(text.encode(), password=None)
    except (ValueError, TypeError):
        logger.error('APPLE_SIGN_IN_PRIVATE_KEY is not the text of a .p8 key file from Apple.')
        raise AppleSignInError('key_unreadable') from None
    if not isinstance(key, ec.EllipticCurvePrivateKey) or key.curve.name != 'secp256r1':
        logger.error('APPLE_SIGN_IN_PRIVATE_KEY is not an Apple key (an EC P-256 key).')
        raise AppleSignInError('key_unreadable')
    return key


def client_secret(client_id: str, *, now: float | None = None) -> str:
    """The client secret for ``client_id``: a token signed with our key."""
    now = int(time.time() if now is None else now)
    key = _private_key()
    head = _b64url(json.dumps(
        {'alg': 'ES256', 'kid': settings.APPLE_SIGN_IN_KEY_ID}, separators=(',', ':')).encode())
    body = _b64url(json.dumps({
        'iss': settings.APPLE_TEAM_ID,
        'iat': now,
        'exp': now + CLIENT_SECRET_SECONDS,
        'aud': ISSUER,
        'sub': client_id,
    }, separators=(',', ':')).encode())
    r, s = decode_dss_signature(key.sign(f'{head}.{body}'.encode(), ec.ECDSA(hashes.SHA256())))
    return f'{head}.{body}.{_b64url(r.to_bytes(32, "big") + s.to_bytes(32, "big"))}'


# ── The code, the tokens and the ID token ───────────────────────────────────

def exchange_code(*, code: str, client_id: str, redirect_uri: str = '') -> dict:
    """Swap the code for Apple's tokens. Returns Apple's answer.

    ``redirect_uri`` only for a code from the website: Apple wants it when
    the request for the code had one. A code from the app's sheet had none.
    """
    data = {
        'client_id': client_id,
        'client_secret': client_secret(client_id),
        'code': code,
        'grant_type': 'authorization_code',
    }
    if redirect_uri:
        data['redirect_uri'] = redirect_uri
    try:
        response = requests.post(TOKEN_URL, data=data, timeout=TIMEOUT)
    except requests.RequestException as exc:
        # The exception text can hold the request, client secret included.
        logger.warning('Apple token request failed: %s', type(exc).__name__)
        raise AppleSignInError('token_request_failed') from None
    if response.status_code != 200:
        logger.warning(
            'Apple token request refused: HTTP %s %s', response.status_code, _error_code(response),
        )
        raise AppleSignInError('token_request_refused')
    try:
        answer = response.json()
    except ValueError:
        answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get('id_token'), str) or not answer['id_token']:
        raise AppleSignInError('no_id_token')
    return answer


def _error_code(response) -> str:
    """Apple's short OAuth error code (``invalid_grant``...), nothing else."""
    try:
        code = response.json().get('error')
    except (ValueError, AttributeError):
        return ''
    return code[:60] if isinstance(code, str) else ''


def decode_id_token(id_token: str) -> dict:
    """The claims of an ID token.

    The signature is not checked. OpenID Connect Core (section 3.1.3.7)
    allows that for a token that comes straight from the token endpoint
    over TLS, which is the only place this module gets one: ``requests``
    has already checked Apple's certificate. Never call this on a token
    that came from the browser or from the app.
    """
    parts = id_token.split('.')
    if len(parts) != 3:
        raise AppleSignInError('malformed_id_token')
    payload = parts[1]
    try:
        raw = base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4))
        claims = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise AppleSignInError('malformed_id_token') from None
    if not isinstance(claims, dict):
        raise AppleSignInError('malformed_id_token')
    return claims


def check_claims(claims: dict, *, client_id: str, nonce: str, now: float | None = None) -> str:
    """Check an ID token's claims. Returns Apple's ID for the person.

    The token is from Apple, it was made for this client ID, and it has
    not expired. The nonce: Apple's pages do not say that the token from
    the token endpoint always has one. When it has one, it must be the
    nonce of this session's attempt. The token comes from Apple over TLS,
    so nobody can take the claim out on the way.
    """
    now = time.time() if now is None else now

    if claims.get('iss') != ISSUER:
        raise AppleSignInError('wrong_issuer')

    audience = claims.get('aud')
    if isinstance(audience, list):
        if client_id not in audience:
            raise AppleSignInError('wrong_audience')
    elif audience != client_id:
        raise AppleSignInError('wrong_audience')

    expires = claims.get('exp')
    if isinstance(expires, bool) or not isinstance(expires, (int, float)):
        raise AppleSignInError('no_expiry')
    if expires + CLOCK_LEEWAY < now:
        raise AppleSignInError('expired')

    if 'nonce' in claims:
        token_nonce = claims.get('nonce')
        if not isinstance(token_nonce, str) or not nonce or not secrets.compare_digest(
            token_nonce.encode('utf-8'), nonce.encode('utf-8'),
        ):
            raise AppleSignInError('wrong_nonce')

    sub = claims.get('sub')
    if not isinstance(sub, str) or not sub or len(sub) > SUB_MAX_LENGTH:
        raise AppleSignInError('no_subject')
    return sub


def sign_in(*, code: str, client_id: str, nonce: str, redirect_uri: str = '') -> AppleSignIn:
    """Swap the code and check the answer. Returns who signed in."""
    if not code or not isinstance(code, str) or len(code) > 2000:
        raise AppleSignInError('no_code')
    answer = exchange_code(code=code, client_id=client_id, redirect_uri=redirect_uri)
    sub = check_claims(decode_id_token(answer['id_token']), client_id=client_id, nonce=nonce)
    refresh_token = answer.get('refresh_token')
    return AppleSignIn(
        sub=sub, client_id=client_id,
        refresh_token=refresh_token if isinstance(refresh_token, str) else '',
    )


# ── End the link at Apple ───────────────────────────────────────────────────

def revoke(*, client_id: str, refresh_token: str) -> bool:
    """Tell Apple to end this link. True when Apple says it is done.

    Apple then removes the app from the person's list of apps that use
    Sign in with Apple. A failure is logged, not raised: the link here is
    gone already, and a token that nobody holds signs nobody in.
    """
    if not client_id or not refresh_token:
        return False
    try:
        secret = client_secret(client_id)
    except AppleSignInError:
        return False
    try:
        response = requests.post(REVOKE_URL, data={
            'client_id': client_id,
            'client_secret': secret,
            'token': refresh_token,
            'token_type_hint': 'refresh_token',
        }, timeout=TIMEOUT)
    except requests.RequestException as exc:
        logger.warning('Apple revoke request failed: %s', type(exc).__name__)
        return False
    if response.status_code != 200:
        logger.warning('Apple revoke request refused: HTTP %s %s', response.status_code, _error_code(response))
        return False
    return True


def revoke_after_commit(client_id: str, refresh_token: str) -> None:
    """``revoke``, once the transaction that removed the link is saved.

    Outside a transaction it runs at once. If the transaction is rolled
    back, the link stays and Apple is not told.
    """
    if client_id and refresh_token:
        transaction.on_commit(lambda: revoke(client_id=client_id, refresh_token=refresh_token))
