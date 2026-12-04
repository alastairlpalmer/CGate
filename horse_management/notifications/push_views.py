"""Turn notifications on and off for one device (notifications/push.py).

The profile's Notifications tab calls these from static/js/push.js. Each
takes and gives JSON. Each is for the signed-in person and their own
devices only.

* ``subscribe``: the browser said yes. Keep its address and keys.
* ``state``: does the app know this browser's address for this person?
* ``unsubscribe``: forget one device (this one, or one from the list).
* ``test``: send a test notification to this device.
"""

import json

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import push
from .models import PushSubscription

# The id of the device that this browser session turned on. Signing out
# forgets that device (notifications/signals.py).
SESSION_KEY = 'push_device'
MAX_DEVICES = 10
TEST_EVERY_SECONDS = 10


def _body(request):
    try:
        data = json.loads(request.body or b'{}')
    except (ValueError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def devices(user):
    """The person's devices, for the list in the profile."""
    rows = []
    for device in PushSubscription.objects.filter(user=user):
        added = timezone.localtime(device.created_at)
        rows.append({
            'id': device.pk,
            'label': device.label or 'Device',
            'added': f'{added.day} {added:%b %Y}',
        })
    return rows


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
    if (PushSubscription.objects.filter(user=request.user).exclude(endpoint=endpoint).count()
            >= MAX_DEVICES):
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
    data = _body(request)
    mine = PushSubscription.objects.filter(user=request.user)
    if data.get('id'):
        try:
            mine = mine.filter(pk=int(data['id']))
        except (TypeError, ValueError):
            mine = mine.none()
    else:
        mine = mine.filter(endpoint=str(data.get('endpoint') or ''))
    mine.delete()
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
        'title': 'Cgate test',
        'body': 'Notifications work on this device.',
        'url': '/',
        'tag': 'test',
    }, ttl=60)
    if result == push.SENT:
        return _answer(request, sent=True)
    if result == push.GONE:
        return JsonResponse({'ok': True, 'sent': False, 'gone': True, 'devices': devices(request.user)})
    return JsonResponse({'ok': True, 'sent': False, 'gone': False, 'devices': devices(request.user)})
