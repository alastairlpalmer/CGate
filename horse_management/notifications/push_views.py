"""Turn notifications on and off for one device (notifications/push.py).

The profile's Notifications tab calls these from static/js/push.js. Each
takes and gives JSON. Each is for the signed-in person and their own
devices only.

* ``subscribe``: the browser said yes. Keep its address and keys.
* ``state``: does the app know this browser's address for this person?
* ``unsubscribe``: forget one device (this one, or one from the list).
* ``test``: send a test notification to this device.

The iPhone app has no web push. It gets a token from Apple, and
static/js/native_push.js calls the ``app_`` views with it
(notifications/apns.py, docs/TESTFLIGHT_PLAN.md item N2). In the list of
devices, an iPhone with the app has the id ``app-<number>``.
"""

import json

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import apns, push
from .models import AppPushDevice, PushSubscription

# The id of the device that this browser session turned on. Signing out
# forgets that device (notifications/signals.py).
SESSION_KEY = 'push_device'
# The same, for an iPhone with the app.
APP_SESSION_KEY = 'app_push_device'
APP_PREFIX = 'app-'
MAX_DEVICES = 10
TEST_EVERY_SECONDS = 10


def _body(request):
    try:
        data = json.loads(request.body or b'{}')
    except (ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _added(device):
    added = timezone.localtime(device.created_at)
    return f'{added.day} {added:%b %Y}'


def devices(user):
    """The person's devices, for the list in the profile: the iPhones with
    the app first, then the browsers."""
    rows = [{
        'id': f'{APP_PREFIX}{device.pk}',
        'label': device.label or 'iPhone app',
        'added': _added(device),
    } for device in AppPushDevice.objects.filter(user=user)]
    rows += [{
        'id': device.pk,
        'label': device.label or 'Device',
        'added': _added(device),
    } for device in PushSubscription.objects.filter(user=user)]
    return rows


def _too_many(user, *, endpoint='', token=''):
    """Has the person 10 devices, not counting this one?"""
    count = (PushSubscription.objects.filter(user=user).exclude(endpoint=endpoint).count()
             + AppPushDevice.objects.filter(user=user).exclude(token=token).count())
    return count >= MAX_DEVICES


def _answer(request, **extra):
    return JsonResponse({'ok': True, 'devices': devices(request.user), **extra})


def _refuse(message, status=400):
    return JsonResponse({'ok': False, 'error': message}, status=status)


@login_required
@require_POST
def subscribe(request):
    if not push.enabled():
        return _refuse('Notifications to a phone are turned off for this app.', 404)
    data = _body(request)
    endpoint = str(data.get('endpoint') or '')
    keys = data.get('keys') if isinstance(data.get('keys'), dict) else {}
    p256dh, auth = str(keys.get('p256dh') or ''), str(keys.get('auth') or '')
    if len(endpoint) > 1000 or not push.allowed_endpoint(endpoint):
        return _refuse('This browser uses a notification service that the app does not know.')
    if not push.valid_keys(p256dh, auth):
        return _refuse('The browser did not give its keys. Try again.')
    if _too_many(request.user, endpoint=endpoint):
        return _refuse('You have 10 devices in the list. Remove one, then try again.')
    # One address is one device. If another person turned it on before
    # (a shared phone), it is this person's now.
    device, _ = PushSubscription.objects.update_or_create(endpoint=endpoint, defaults={
        'user': request.user, 'p256dh': p256dh, 'auth': auth, 'failures': 0,
        'label': push.device_label(request.headers.get('User-Agent', '')),
    })
    request.session[SESSION_KEY] = device.pk
    return _answer(request, id=device.pk)


@login_required
@require_POST
def state(request):
    endpoint = str(_body(request).get('endpoint') or '')
    device = PushSubscription.objects.filter(user=request.user, endpoint=endpoint).first() if endpoint else None
    if device is not None and request.session.get(SESSION_KEY) != device.pk:
        # An earlier sign-in turned it on. Signing out of this one
        # forgets it too.
        request.session[SESSION_KEY] = device.pk
    return _answer(request, known=device is not None, id=device.pk if device else None)


@login_required
@require_POST
def unsubscribe(request):
    """Forget one device: by ``id`` (from the list), by ``endpoint`` (this
    browser) or by ``token`` (this iPhone, in the app)."""
    data = _body(request)
    mine = PushSubscription.objects.filter(user=request.user)
    apps = AppPushDevice.objects.filter(user=request.user)
    given = data.get('id')
    if isinstance(given, str) and given.startswith(APP_PREFIX):
        try:
            apps.filter(pk=int(given[len(APP_PREFIX):])).delete()
        except ValueError:
            pass
    elif given:
        try:
            mine.filter(pk=int(given)).delete()
        except (TypeError, ValueError):
            pass
    elif data.get('token'):
        token = apns.clean_token(data.get('token'))
        if token:
            apps.filter(token=token).delete()
    else:
        mine.filter(endpoint=str(data.get('endpoint') or '')).delete()
    return _answer(request)


@login_required
@require_POST
def test(request):
    if not push.enabled():
        return _refuse('Notifications to a phone are turned off for this app.', 404)
    endpoint = str(_body(request).get('endpoint') or '')
    device = PushSubscription.objects.filter(user=request.user, endpoint=endpoint).first()
    if device is None:
        return _refuse('Notifications are not on for this device. Turn them on, then try again.')
    if not cache.add(f'push-test:{request.user.pk}', 1, TEST_EVERY_SECONDS):
        return _refuse('Wait a few seconds, then try again.', 429)
    result = push.send(device, {
        'title': 'EquiTab test',
        'body': 'Notifications work on this device.',
        'url': '/',
        'tag': 'test',
    }, ttl=60)
    if result == push.SENT:
        return _answer(request, sent=True)
    if result == push.GONE:
        return JsonResponse({'ok': True, 'sent': False, 'gone': True, 'devices': devices(request.user)})
    return JsonResponse({'ok': True, 'sent': False, 'gone': False, 'devices': devices(request.user)})


# ── The iPhone app (notifications/apns.py) ───────────────────────────────────

def _app_off():
    return _refuse('Notifications are turned off for the iPhone app.', 404)


@login_required
@require_POST
def app_subscribe(request):
    """The person said yes in the app, and Apple gave the phone a token."""
    if not apns.enabled():
        return _app_off()
    token = apns.clean_token(_body(request).get('token'))
    if not token:
        return _refuse('The phone did not give its code for notifications. Try again.')
    if _too_many(request.user, token=token):
        return _refuse('You have 10 devices in the list. Remove one, then try again.')
    # One token is one phone. If another person turned it on before (a
    # shared phone), it is this person's now.
    label = push.device_label(request.headers.get('User-Agent', ''))
    device, _ = AppPushDevice.objects.update_or_create(token=token, defaults={
        'user': request.user, 'failures': 0,
        'label': f'{label} app' if label in ('iPhone', 'iPad') else 'iPhone app',
    })
    request.session[APP_SESSION_KEY] = device.pk
    return _answer(request, id=f'{APP_PREFIX}{device.pk}')


@login_required
@require_POST
def app_state(request):
    """Does the app know this phone's token for this person?"""
    token = apns.clean_token(_body(request).get('token'))
    device = AppPushDevice.objects.filter(user=request.user, token=token).first() if token else None
    if device is not None and request.session.get(APP_SESSION_KEY) != device.pk:
        # An earlier sign-in turned it on. Signing out of this one
        # forgets it too.
        request.session[APP_SESSION_KEY] = device.pk
    return _answer(request, known=device is not None,
                   id=f'{APP_PREFIX}{device.pk}' if device else None)


@login_required
@require_POST
def app_test(request):
    if not apns.enabled():
        return _app_off()
    token = apns.clean_token(_body(request).get('token'))
    device = AppPushDevice.objects.filter(user=request.user, token=token).first() if token else None
    if device is None:
        return _refuse('Notifications are not on for this phone. Turn them on, then try again.')
    if not cache.add(f'push-test:{request.user.pk}', 1, TEST_EVERY_SECONDS):
        return _refuse('Wait a few seconds, then try again.', 429)
    result = apns.send(device, {
        'title': 'EquiTab test',
        'body': 'Notifications work on this phone.',
        'url': '/',
        'tag': 'test',
    }, ttl=60)
    return JsonResponse({
        'ok': True, 'sent': result == apns.SENT, 'gone': result == apns.GONE,
        'devices': devices(request.user),
    })
