"""Send a notification to a phone: web push.

docs/MOBILE_APP_PLAN.md, item D5.

How it works. A browser (or the installed app) that says yes to
notifications gives the app an address at its maker's push service
(Google for Android, Apple for an iPhone, Mozilla, Microsoft) and two
keys. That is a PushSubscription. To notify the device, this module
encrypts a small message with the two keys, signs the request with the
yard's private key, and posts it to the address. The push service
delivers it; the app's service worker shows it (static/js/app_worker.js).

Three standards, and no library but ``cryptography`` and ``requests``:

* RFC 8291: the encryption of the message (``encrypt``). The push
  service cannot read it.
* RFC 8188: the ``aes128gcm`` layout of the encrypted body.
* RFC 8292 (VAPID): the signed ``Authorization`` header that says who
  sends (``vapid_header``). A subscription made with our public key
  accepts no other sender.

The key pair is made the first time it is needed and kept in the
database (PushKey), the private half encrypted. Nothing is set on the
server. If the stored key cannot be read (the encryption key changed),
a new pair is made and the subscriptions go: each was made for the old
key and would refuse the new one. People then turn notifications on
again.

What is sent leaves the app: a title, a line of text and a link. It is
encrypted to the device, so only the device reads it.
"""

from __future__ import annotations

import base64
import json
import logging
import os
import time
from email.utils import parseaddr
from urllib.parse import urlsplit

import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

# The push services of the browsers people use. An address anywhere else
# is refused: the app posts to the address, and it must not be made to
# post to a server of somebody's choice.
PUSH_HOSTS = (
    'fcm.googleapis.com',                   # Chrome, Edge on Android, Samsung Internet, Brave
    'android.googleapis.com',               # Chrome, the old address
    'updates.push.services.mozilla.com',    # Firefox
)
PUSH_HOST_SUFFIXES = (
    '.push.apple.com',                      # Safari, and the installed app on an iPhone
    '.notify.windows.com',                  # Edge on Windows
    '.push.services.mozilla.com',
)

# A service gives up on a message that it could not deliver in this time.
TTL_EVENT = 4 * 60 * 60
TTL_SUMMARY = 12 * 60 * 60
TIMEOUT_SECONDS = 10
# The signed header says it is good until this long from now (24 h is
# the most a push service takes).
VAPID_SECONDS = 12 * 60 * 60
# The body must fit one record of 4096 bytes with its header.
MAX_PAYLOAD_BYTES = 3000
# This many failed sends one after the other, and the device is forgotten.
MAX_FAILURES = 8

SENT = 'sent'
GONE = 'gone'
FAILED = 'failed'


def enabled():
    return bool(getattr(settings, 'WEB_PUSH_ENABLED', True))


# ── Small tools ──────────────────────────────────────────────────────────────

def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()


def unb64url(text: str) -> bytes:
    text = (text or '').strip().replace('+', '-').replace('/', '_')
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


def allowed_endpoint(url: str) -> bool:
    """Is ``url`` an address at a push service we know?"""
    try:
        parts = urlsplit(url or '')
        port = parts.port
    except ValueError:
        return False
    if parts.scheme != 'https' or parts.username or parts.password or port not in (None, 443):
        return False
    host = (parts.hostname or '').lower()
    if host in PUSH_HOSTS or host in getattr(settings, 'WEB_PUSH_EXTRA_HOSTS', ()):
        return True
    return any(host.endswith(suffix) for suffix in PUSH_HOST_SUFFIXES)


def valid_keys(p256dh: str, auth: str) -> bool:
    """Are these the two keys of a subscription? (A point on the curve
    P-256, and 16 bytes.)"""
    try:
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), unb64url(p256dh))
        return len(unb64url(auth)) == 16
    except (ValueError, TypeError):
        return False


def device_label(user_agent: str) -> str:
    """A name for the device, for the list in the profile."""
    ua = (user_agent or '').lower()
    if 'iphone' in ua:
        return 'iPhone'
    if 'ipad' in ua:
        return 'iPad'
    if 'android' in ua:
        return 'Android tablet' if 'mobile' not in ua else 'Android phone'
    if 'macintosh' in ua or 'mac os' in ua:
        return 'Mac'
    if 'windows' in ua:
        return 'Windows computer'
    if 'linux' in ua or 'cros' in ua:
        return 'Computer'
    return 'Browser'


# ── The yard's key pair ──────────────────────────────────────────────────────

def _new_pair():
    private = ec.generate_private_key(ec.SECP256R1())
    raw = private.private_numbers().private_value.to_bytes(32, 'big')
    return private, b64url(raw)


def _public_text(private) -> str:
    return b64url(private.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint,
    ))


def _load(private_text: str):
    return ec.derive_private_key(int.from_bytes(unb64url(private_text), 'big'), ec.SECP256R1())


class KeyUnreadable(Exception):
    """This process cannot decrypt the stored key: its SECRET_KEY (or
    FIELD_ENCRYPTION_KEYS) is not the one that encrypted it."""


def key_pair(*, renew: bool = False):
    """``(private key, public key as text)``. Made on first use.

    If the stored key cannot be read, the key that encrypted it has
    changed. ``renew`` says what to do then:

    * False (to send): raise KeyUnreadable. A worker that was given a
      different SECRET_KEY than the web service must not throw away the
      key that the web service can read.
    * True (the profile page, which gives the public half to a browser):
      make a new pair. Every device was given the public half of a key
      that is lost, so the devices are forgotten; each person turns
      notifications on again.
    """
    from core.encryption import decrypt, encrypt

    from .models import PushKey, PushSubscription

    stored = PushKey.objects.filter(pk=1).first()
    if stored is not None:
        plain = decrypt(stored.private_key)
        if plain:
            try:
                return _load(plain), stored.public_key
            except ValueError:
                pass
        if not renew:
            raise KeyUnreadable(
                'The web push key cannot be read here. The web service and the worker '
                'must have the same SECRET_KEY and FIELD_ENCRYPTION_KEYS.')
        logger.warning('The web push key could not be read. A new one is made; '
                       'people must turn notifications on again.')
        private, private_text = _new_pair()
        stored.private_key = encrypt(private_text)
        stored.public_key = _public_text(private)
        stored.created_at = timezone.now()
        stored.save()
        PushSubscription.objects.all().delete()
        return private, stored.public_key

    private, private_text = _new_pair()
    stored, made = PushKey.objects.get_or_create(pk=1, defaults={
        'private_key': encrypt(private_text), 'public_key': _public_text(private),
    })
    if made:
        return private, stored.public_key
    # Two requests made the first key at one time; the other one is kept.
    return key_pair(renew=renew)


def public_key() -> str:
    """The key a browser needs to turn notifications on."""
    return key_pair(renew=True)[1]


# ── RFC 8291: encrypt the message ────────────────────────────────────────────

def _hkdf(length, salt, info, secret):
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(secret)


def encrypt(message: bytes, p256dh: str, auth: str, *, salt: bytes | None = None, sender=None) -> bytes:
    """The encrypted body for one device.

    ``p256dh`` and ``auth`` are the subscription's keys. ``salt`` and
    ``sender`` (a one-time private key) are random; a test gives them to
    get the answer of the RFC's example.
    """
    receiver_point = unb64url(p256dh)
    receiver = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), receiver_point)
    sender = sender or ec.generate_private_key(ec.SECP256R1())
    sender_point = sender.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint,
    )
    salt = salt or os.urandom(16)

    shared = sender.exchange(ec.ECDH(), receiver)
    secret = _hkdf(32, unb64url(auth), b'WebPush: info\x00' + receiver_point + sender_point, shared)
    key = _hkdf(16, salt, b'Content-Encoding: aes128gcm\x00', secret)
    nonce = _hkdf(12, salt, b'Content-Encoding: nonce\x00', secret)

    # 0x02 ends the last (here the only) record.
    sealed = AESGCM(key).encrypt(nonce, message + b'\x02', None)
    header = salt + (4096).to_bytes(4, 'big') + bytes([len(sender_point)]) + sender_point
    return header + sealed


# ── RFC 8292: say who sends ──────────────────────────────────────────────────

def contact() -> str:
    """Who a push service can ask about these messages: the app's own
    address. Not a person's."""
    given = getattr(settings, 'WEB_PUSH_CONTACT', '')
    if given:
        return given
    from .mail import absolute_url
    site = absolute_url('/') or ''
    # A push service refuses a contact that is not https: or mailto:, and
    # DEFAULT_FROM_EMAIL can be "Name <address>".
    if site.startswith('https://'):
        return site
    return f'mailto:{parseaddr(settings.DEFAULT_FROM_EMAIL)[1]}'


def vapid_header(endpoint: str, private, public_text: str, *, now: float | None = None) -> str:
    parts = urlsplit(endpoint)
    claims = {
        'aud': f'{parts.scheme}://{parts.netloc}',
        'exp': int(now if now is not None else time.time()) + VAPID_SECONDS,
        'sub': contact(),
    }
    head = b64url(json.dumps({'typ': 'JWT', 'alg': 'ES256'}, separators=(',', ':')).encode())
    body = b64url(json.dumps(claims, separators=(',', ':')).encode())
    r, s = decode_dss_signature(private.sign(f'{head}.{body}'.encode(), ec.ECDSA(hashes.SHA256())))
    signature = b64url(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))
    return f'vapid t={head}.{body}.{signature}, k={public_text}'


# ── Send ─────────────────────────────────────────────────────────────────────

def message_bytes(payload: dict) -> bytes:
    """The message as the service worker reads it. Long text is cut."""
    data = {
        'title': str(payload.get('title') or 'EquiTab')[:120],
        'body': str(payload.get('body') or '')[:300],
        'url': str(payload.get('url') or '/')[:500],
    }
    if payload.get('tag'):
        data['tag'] = str(payload['tag'])[:60]
    if payload.get('badge') is not None:
        data['badge'] = int(payload['badge'])
    raw = json.dumps(data, separators=(',', ':')).encode()
    if len(raw) > MAX_PAYLOAD_BYTES:
        data['body'] = ''
        raw = json.dumps(data, separators=(',', ':')).encode()
    return raw


def send(subscription, payload: dict, *, ttl: int = TTL_EVENT, topic: str = '', keys=None) -> str:
    """Send ``payload`` to one device. Returns SENT, GONE or FAILED.

    GONE: the push service says the device is not there any more (the
    person removed the app, or turned notifications off in the phone's
    settings). The subscription is deleted. Never raises.
    """
    if not enabled():
        return FAILED
    if not allowed_endpoint(subscription.endpoint):
        logger.warning('Push not sent: %s is not a push service we know.',
                       urlsplit(subscription.endpoint).hostname)
        return FAILED
    try:
        private, public_text = keys or key_pair()
        headers = {
            'TTL': str(ttl),
            'Content-Encoding': 'aes128gcm',
            'Content-Type': 'application/octet-stream',
            'Urgency': 'normal',
            'Authorization': vapid_header(subscription.endpoint, private, public_text),
        }
        if topic:
            # A newer message with the same topic takes the place of one
            # that waits for the phone.
            headers['Topic'] = topic
        body = encrypt(message_bytes(payload), subscription.p256dh, subscription.auth)
        if getattr(settings, 'WEB_PUSH_DRY_RUN', False):
            # Everything but the request: for a developer's computer and
            # the browser tests, which must reach no push service.
            logger.info('Push to device %s not sent (WEB_PUSH_DRY_RUN): %d bytes ready.', subscription.pk, len(body))
            type(subscription).objects.filter(pk=subscription.pk).update(last_ok_at=timezone.now(), failures=0)
            return SENT
        response = requests.post(
            subscription.endpoint, data=body, headers=headers,
            timeout=TIMEOUT_SECONDS, allow_redirects=False,
        )
    except KeyUnreadable as exc:
        # Not the device's fault: it is not counted against the device.
        logger.error('Push not sent: %s', exc)
        return FAILED
    except (requests.RequestException, ValueError, TypeError) as exc:
        logger.warning('Push to device %s failed: %s', subscription.pk, type(exc).__name__)
        return _failed(subscription)

    if response.status_code in (200, 201, 202, 204):
        type(subscription).objects.filter(pk=subscription.pk).update(
            last_ok_at=timezone.now(), failures=0,
        )
        return SENT
    if response.status_code in (404, 410):
        subscription.delete()
        return GONE
    logger.warning('Push to device %s was refused: HTTP %s', subscription.pk, response.status_code)
    return _failed(subscription)


def _failed(subscription):
    subscription.failures = (subscription.failures or 0) + 1
    if subscription.failures >= MAX_FAILURES:
        subscription.delete()
        return GONE
    type(subscription).objects.filter(pk=subscription.pk).update(failures=subscription.failures)
    return FAILED


def send_to_user(user, payload: dict, *, ttl: int = TTL_EVENT, topic: str = '', keys=None) -> int:
    """Send to each device of one person. Returns how many took it."""
    from core.staging import may_contact

    from .models import PushSubscription

    # A staging copy reaches the testers only (core/staging.py).
    if not may_contact(user):
        return 0
    devices = list(PushSubscription.objects.filter(user=user))
    if not devices or not enabled():
        return 0
    keys = keys or key_pair()
    return sum(1 for device in devices if send(device, payload, ttl=ttl, topic=topic, keys=keys) == SENT)


def has_device(user) -> bool:
    from .models import PushSubscription
    return PushSubscription.objects.filter(user=user).exists()
