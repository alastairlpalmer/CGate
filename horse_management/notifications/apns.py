"""Send a notification to the iPhone app: Apple Push Notification service.

docs/TESTFLIGHT_PLAN.md, item N2.

Why. The web app's notifications to a phone (web push, notifications/push.py)
do not work in the iPhone app: its web view gets no service worker and no
web push. The app asks Apple for a token instead (ios-app/, the plugin
@capacitor/push-notifications) and gives it to us
(push_views.app_subscribe, static/js/native_push.js). To notify the phone,
this module posts the message for that token to Apple, and Apple delivers
it.

How Apple knows that we may send (token-based authentication):

* settings.APNS_PRIVATE_KEY is a key that Apple made for our team (a .p8
  file). Each request carries a short token, signed with that key (ES256),
  that names the key (APNS_KEY_ID) and the team (APPLE_TEAM_ID). Apple
  refuses a token older than one hour, and a new token more often than
  each 20 minutes, so one token is kept for 40 minutes.
* settings.APNS_BUNDLE_ID (APPLE_BUNDLE_ID) is the app. Apple sends to
  that app only.

Apple takes HTTP/2 only. requests does not speak it, so this module uses
httpx (with h2). One connection serves all the sends to one person.

What is sent leaves our servers: a title, a line of text and the page to
open. It is the same text as the web push message. Apple can read it.

What counts against a device: only Apple's answer about that token.
"Unregistered" (410): the app is gone from the phone, or notifications are
off; the device is deleted. "BadDeviceToken" (400): counted; after
push.MAX_FAILURES in a row the device is deleted. A fault on our side (the
key, Apple's service, the network) is logged and not counted.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from django.conf import settings
from django.utils import timezone

from . import push

logger = logging.getLogger(__name__)

HOST = 'api.push.apple.com'
SANDBOX_HOST = 'api.sandbox.push.apple.com'
TIMEOUT_SECONDS = 10
# Apple: a token is good for one hour, and a new one is refused if it
# comes less than 20 minutes after the last.
TOKEN_SECONDS = 40 * 60
# Apple takes at most 4096 bytes. Some room is kept.
MAX_PAYLOAD_BYTES = 4000
# apns-collapse-id: at most 64 bytes.
MAX_COLLAPSE_ID = 64
# A device token is hexadecimal. Apple says not to count on its length
# (32 bytes, 64 characters, today).
TOKEN_RE = re.compile(r'^[0-9a-f]{32,200}$')

SENT = push.SENT
GONE = push.GONE
FAILED = push.FAILED

# Apple's reasons (the JSON body of a refusal) that are about the token.
DEVICE_REASONS = {'BadDeviceToken', 'DeviceTokenNotForTopic'}
# Apple's reasons that are about our signed token: make a new one.
PROVIDER_TOKEN_REASONS = {'ExpiredProviderToken', 'InvalidProviderToken', 'MissingProviderToken'}


def configured() -> bool:
    """Are the key, the key ID, the team and the app set?"""
    return all(getattr(settings, name, '') for name in (
        'APNS_KEY_ID', 'APNS_TEAM_ID', 'APNS_PRIVATE_KEY', 'APNS_BUNDLE_ID',
    ))


def enabled() -> bool:
    """Notifications to the iPhone app are on. WEB_PUSH_ENABLED=False
    turns off every notification to a phone, these too."""
    return push.enabled() and configured()


def clean_token(text) -> str:
    """The device token as we keep it (small letters), or '' if the text
    is not a token."""
    token = str(text or '').strip().lower()
    return token if TOKEN_RE.match(token) else ''


def host() -> str:
    return SANDBOX_HOST if getattr(settings, 'APNS_SANDBOX', False) else HOST


# ── Our signed token (the "provider token") ──────────────────────────────────

class KeyUnreadable(Exception):
    """APNS_PRIVATE_KEY is not the text of an Apple push key."""


_lock = threading.Lock()
_cache = {'for': None, 'token': '', 'made': 0.0}


def _private_key():
    text = str(getattr(settings, 'APNS_PRIVATE_KEY', '')).strip().replace('\\n', '\n')
    try:
        key = serialization.load_pem_private_key(text.encode(), password=None)
    except (ValueError, TypeError) as exc:
        raise KeyUnreadable('APNS_PRIVATE_KEY is not the text of a .p8 key file from Apple.') from exc
    if not isinstance(key, ec.EllipticCurvePrivateKey) or key.curve.name != 'secp256r1':
        raise KeyUnreadable('APNS_PRIVATE_KEY is not an Apple push key (an EC P-256 key).')
    return key


def _settings_mark() -> str:
    """Changes when the key, the key ID or the team changes. Not the key."""
    raw = '\x00'.join(str(getattr(settings, name, '')) for name in (
        'APNS_KEY_ID', 'APNS_TEAM_ID', 'APNS_PRIVATE_KEY',
    ))
    return hashlib.sha256(raw.encode()).hexdigest()


def provider_token(*, now: float | None = None) -> str:
    """The signed token for the ``authorization`` header. Made again after
    TOKEN_SECONDS, or when the settings change."""
    now = time.time() if now is None else now
    mark = _settings_mark()
    with _lock:
        if _cache['token'] and _cache['for'] == mark and 0 <= now - _cache['made'] < TOKEN_SECONDS:
            return _cache['token']
        key = _private_key()
        head = push.b64url(json.dumps(
            {'alg': 'ES256', 'kid': settings.APNS_KEY_ID}, separators=(',', ':')).encode())
        body = push.b64url(json.dumps(
            {'iss': settings.APNS_TEAM_ID, 'iat': int(now)}, separators=(',', ':')).encode())
        r, s = decode_dss_signature(key.sign(f'{head}.{body}'.encode(), ec.ECDSA(hashes.SHA256())))
        token = f'{head}.{body}.{push.b64url(r.to_bytes(32, "big") + s.to_bytes(32, "big"))}'
        _cache.update({'for': mark, 'token': token, 'made': now})
        return token


def forget_token():
    """Apple refused our token: the next send makes a new one."""
    with _lock:
        _cache.update({'for': None, 'token': '', 'made': 0.0})


# ── The message ──────────────────────────────────────────────────────────────

def message_bytes(payload: dict) -> bytes:
    """The message as Apple wants it. ``url`` is the page that a tap
    opens (static/js/native_push.js). Long text is cut.

    No ``badge``: the app cannot yet set the number on its icon back when
    the person reads their notifications, so a number would stay wrong.
    """
    alert = {
        'title': str(payload.get('title') or 'EquiTab')[:120],
        'body': str(payload.get('body') or '')[:300],
    }
    data = {
        'aps': {'alert': alert, 'sound': 'default'},
        'url': str(payload.get('url') or '/')[:500],
    }
    raw = json.dumps(data, separators=(',', ':'), ensure_ascii=False).encode()
    if len(raw) > MAX_PAYLOAD_BYTES:
        alert['body'] = ''
        raw = json.dumps(data, separators=(',', ':'), ensure_ascii=False).encode()
    return raw


def collapse_id(payload: dict, topic: str = '') -> str:
    """A newer message with the same id takes the place of an older one
    on the phone: the topic (the day's summary), else the tag."""
    text = str(topic or payload.get('tag') or '')
    return text.encode()[:MAX_COLLAPSE_ID].decode(errors='ignore')


# ── Send ─────────────────────────────────────────────────────────────────────

def new_client() -> httpx.Client:
    return httpx.Client(http2=True, timeout=TIMEOUT_SECONDS, follow_redirects=False)


def _ok(device):
    type(device).objects.filter(pk=device.pk).update(last_ok_at=timezone.now(), failures=0)


def _reason(response) -> str:
    try:
        return str(response.json().get('reason') or '')
    except (ValueError, AttributeError):
        return ''


def send(device, payload: dict, *, ttl: int = push.TTL_EVENT, topic: str = '', client=None) -> str:
    """Send ``payload`` to one iPhone (an AppPushDevice). Returns SENT,
    GONE or FAILED. GONE: Apple says that the token is not there any more;
    the device is deleted. Never raises."""
    if not enabled():
        return FAILED
    token = clean_token(device.token)
    if not token:
        device.delete()
        return GONE
    try:
        headers = {
            'authorization': f'bearer {provider_token()}',
            'apns-topic': settings.APNS_BUNDLE_ID,
            'apns-push-type': 'alert',
            'apns-priority': '10',
            'apns-expiration': str(int(time.time()) + int(ttl)),
        }
    except KeyUnreadable as exc:
        # Not the device's fault: it is not counted against the device.
        logger.error('Push to the iPhone app not sent: %s', exc)
        return FAILED
    collapse = collapse_id(payload, topic)
    if collapse:
        headers['apns-collapse-id'] = collapse
    body = message_bytes(payload)
    if getattr(settings, 'WEB_PUSH_DRY_RUN', False):
        # Everything but the request: for a developer's computer and the
        # browser tests, which must reach no push service.
        logger.info('Push to iPhone %s not sent (WEB_PUSH_DRY_RUN): %d bytes ready.', device.pk, len(body))
        _ok(device)
        return SENT

    own = client is None
    client = client or new_client()
    try:
        response = client.post(f'https://{host()}/3/device/{token}', content=body, headers=headers)
    except httpx.HTTPError as exc:
        logger.warning('Push to iPhone %s failed: %s', device.pk, type(exc).__name__)
        return FAILED
    finally:
        if own:
            client.close()

    if response.status_code == 200:
        _ok(device)
        return SENT
    reason = _reason(response)
    if response.status_code == 410:
        device.delete()
        return GONE
    if response.status_code == 400 and reason in DEVICE_REASONS:
        logger.warning('Apple refused the token of iPhone %s: %s', device.pk, reason)
        # The same rule as web push (push.MAX_FAILURES).
        return push._failed(device)
    if response.status_code == 403 and reason in PROVIDER_TOKEN_REASONS:
        forget_token()
    logger.warning('Push to iPhone %s was refused: HTTP %s %s', device.pk, response.status_code, reason)
    return FAILED


def send_to_user(user, payload: dict, *, ttl: int = push.TTL_EVENT, topic: str = '') -> int:
    """Send to each iPhone of one person. Returns how many took it."""
    from core.staging import may_contact

    from .models import AppPushDevice

    # A staging copy reaches the testers only (core/staging.py).
    if not may_contact(user):
        return 0
    devices = list(AppPushDevice.objects.filter(user=user))
    if not devices or not enabled():
        return 0
    with new_client() as client:
        return sum(1 for device in devices
                   if send(device, payload, ttl=ttl, topic=topic, client=client) == SENT)


def has_device(user) -> bool:
    from .models import AppPushDevice
    return AppPushDevice.objects.filter(user=user).exists()


def user_ids() -> set:
    """The people with at least one iPhone that gets notifications."""
    from .models import AppPushDevice
    return set(AppPushDevice.objects.values_list('user_id', flat=True).distinct())
