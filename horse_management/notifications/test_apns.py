"""Notifications to the iPhone app, through Apple (notifications/apns.py).

docs/TESTFLIGHT_PLAN.md, item N2. No test here talks to Apple:
``apns.new_client`` gives a fake client that keeps each request and gives
the answers that a test chooses. A test can check what the app would
send: the address, the headers, the signed token and the message.
"""

import base64
import json
from datetime import datetime
from unittest import mock

import httpx
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Placement

from . import apns, centre, push
from .models import AppPushDevice, Notification, NotificationTopicPreference, PushSubscription
from .push_views import APP_SESSION_KEY
from .test_centre import CentreTestBase

# A key such as Apple gives (a .p8 file): EC P-256, PKCS #8, PEM.
KEY = ec.generate_private_key(ec.SECP256R1())
PEM = KEY.private_bytes(
    serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
).decode()
TOKEN = 'a1b2' * 16
OTHER_TOKEN = 'c3d4' * 16
APP_AGENT = (
    'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 '
    '(KHTML, like Gecko) Mobile/15E148 CgateApp/1.0'
)
SAFARI = (
    'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 '
    '(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
)

APPLE = {
    'APNS_KEY_ID': 'KEY1234567',
    'APNS_TEAM_ID': 'TEAM123456',
    'APNS_PRIVATE_KEY': PEM,
    'APNS_BUNDLE_ID': 'app.cgate.yard',
    'APNS_SANDBOX': False,
    'WEB_PUSH_ENABLED': True,
    'WEB_PUSH_DRY_RUN': False,
}


def unb64(text):
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


class Answer:
    """What Apple answers: a status, and a reason for a refusal."""

    def __init__(self, status_code=200, reason=''):
        self.status_code = status_code
        self.reason = reason

    def json(self):
        if not self.reason:
            raise ValueError('no body')
        return {'reason': self.reason}


class FakeClient:
    def __init__(self, answers=()):
        self.answers = list(answers)
        self.requests = []
        self.closed = 0

    def post(self, url, content=None, headers=None):
        self.requests.append({'url': url, 'headers': headers, 'message': json.loads(content)})
        answer = self.answers.pop(0) if self.answers else Answer(200)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def close(self):
        self.closed += 1

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


@override_settings(**APPLE)
class AppleTestBase(CentreTestBase):
    """A person (the groom) with one iPhone. ``self.apple`` is what the app
    would have sent to Apple."""

    def setUp(self):
        super().setUp()
        apns.forget_token()
        self.apple = FakeClient()
        patcher = mock.patch('notifications.apns.new_client', side_effect=lambda: self.apple)
        patcher.start()
        self.addCleanup(patcher.stop)
        # Web push must not be what sends here.
        web = mock.patch('notifications.push.requests.post')
        self.web_post = web.start()
        self.addCleanup(web.stop)

    def _phone(self, user=None, token=TOKEN):
        return AppPushDevice.objects.create(user=user or self.groom, token=token, label='iPhone app')

    def _topic(self, user, key, **choice):
        values = {'in_app': True, 'email': False, 'push': False, **choice}
        NotificationTopicPreference.objects.update_or_create(user=user, topic=key, defaults=values)


# ── The settings and the token ───────────────────────────────────────────────

class SettingsTests(SimpleTestCase):

    @override_settings(**APPLE)
    def test_on_with_all_four_settings(self):
        self.assertTrue(apns.configured())
        self.assertTrue(apns.enabled())

    @override_settings(**{**APPLE, 'APNS_PRIVATE_KEY': ''})
    def test_off_when_one_is_empty(self):
        self.assertFalse(apns.configured())
        self.assertFalse(apns.enabled())

    @override_settings(**{**APPLE, 'WEB_PUSH_ENABLED': False})
    def test_off_when_notifications_to_a_phone_are_off(self):
        self.assertTrue(apns.configured())
        self.assertFalse(apns.enabled())

    def test_a_device_token_is_hexadecimal(self):
        self.assertEqual(apns.clean_token(TOKEN.upper()), TOKEN)
        self.assertEqual(apns.clean_token(f'  {TOKEN} '), TOKEN)
        for bad in ('', None, 'xyz' * 30, TOKEN[:20], TOKEN + 'g', 'a' * 201, f'{TOKEN}/../x', 12):
            self.assertEqual(apns.clean_token(bad), '', bad)

    @override_settings(APNS_SANDBOX=True)
    def test_the_test_service_for_a_build_from_xcode(self):
        self.assertEqual(apns.host(), 'api.sandbox.push.apple.com')

    @override_settings(APNS_SANDBOX=False)
    def test_the_normal_service_for_testflight(self):
        self.assertEqual(apns.host(), 'api.push.apple.com')


@override_settings(**APPLE)
class ProviderTokenTests(SimpleTestCase):

    def setUp(self):
        apns.forget_token()

    def test_the_token_is_signed_with_the_key_and_names_the_key_and_the_team(self):
        token = apns.provider_token(now=1_800_000_000)
        head, body, signature = token.split('.')
        self.assertEqual(json.loads(unb64(head)), {'alg': 'ES256', 'kid': 'KEY1234567'})
        self.assertEqual(json.loads(unb64(body)), {'iss': 'TEAM123456', 'iat': 1_800_000_000})
        raw = unb64(signature)
        self.assertEqual(len(raw), 64)
        der = encode_dss_signature(int.from_bytes(raw[:32], 'big'), int.from_bytes(raw[32:], 'big'))
        # Raises if the signature is wrong.
        KEY.public_key().verify(der, f'{head}.{body}'.encode(), ec.ECDSA(hashes.SHA256()))

    def test_one_token_is_kept_for_40_minutes(self):
        first = apns.provider_token(now=1_800_000_000)
        self.assertEqual(apns.provider_token(now=1_800_000_000 + 39 * 60), first)
        later = apns.provider_token(now=1_800_000_000 + 41 * 60)
        self.assertNotEqual(later, first)

    def test_a_new_key_makes_a_new_token(self):
        first = apns.provider_token(now=1_800_000_000)
        with self.settings(APNS_KEY_ID='OTHER45678'):
            second = apns.provider_token(now=1_800_000_000)
        self.assertNotEqual(second, first)
        self.assertEqual(json.loads(unb64(second.split('.')[0]))['kid'], 'OTHER45678')

    def test_the_key_with_written_line_breaks_works(self):
        with self.settings(APNS_PRIVATE_KEY=PEM.replace('\n', '\\n')):
            self.assertEqual(len(apns.provider_token(now=1_800_000_000).split('.')), 3)

    def test_a_key_that_is_not_an_apple_key_is_refused(self):
        rsa_like = 'not a key'
        with self.settings(APNS_PRIVATE_KEY=rsa_like), self.assertRaises(apns.KeyUnreadable):
            apns.provider_token(now=1_800_000_000)
        other_curve = ec.generate_private_key(ec.SECP384R1()).private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
        ).decode()
        with self.settings(APNS_PRIVATE_KEY=other_curve), self.assertRaises(apns.KeyUnreadable):
            apns.provider_token(now=1_800_000_000)


class MessageTests(SimpleTestCase):

    def test_the_message(self):
        message = json.loads(apns.message_bytes({
            'title': 'Ida arrived', 'body': 'At Top Paddock', 'url': '/notifications/open/4/',
            'tag': 'abc', 'badge': 3,
        }))
        self.assertEqual(message, {
            'aps': {'alert': {'title': 'Ida arrived', 'body': 'At Top Paddock'}, 'sound': 'default'},
            'url': '/notifications/open/4/',
        })

    def test_no_number_on_the_icon(self):
        # The app cannot set it back when the person reads, so it would
        # stay wrong.
        message = json.loads(apns.message_bytes({'title': 'x', 'badge': 5}))
        self.assertNotIn('badge', message['aps'])

    def test_long_text_is_cut_and_the_message_fits(self):
        raw = apns.message_bytes({'title': 'T' * 500, 'body': 'é' * 5000, 'url': '/' + 'u' * 900})
        self.assertLessEqual(len(raw), apns.MAX_PAYLOAD_BYTES)
        message = json.loads(raw)
        self.assertEqual(len(message['aps']['alert']['title']), 120)
        self.assertEqual(len(message['url']), 500)

    def test_the_collapse_id(self):
        self.assertEqual(apns.collapse_id({'tag': 'abc'}), 'abc')
        self.assertEqual(apns.collapse_id({'tag': 'abc'}, 'summary'), 'summary')
        self.assertEqual(apns.collapse_id({}), '')
        self.assertEqual(len(apns.collapse_id({'tag': 'x' * 100}).encode()), 64)


# ── Send ─────────────────────────────────────────────────────────────────────

class SendTests(AppleTestBase):

    def send(self, *answers, **kwargs):
        self.apple.answers = list(answers)
        device = kwargs.pop('device', None) or self._phone()
        return apns.send(device, {'title': 'Hello', 'body': 'Text', 'url': '/x/', 'tag': 't1'}, **kwargs), device

    def test_a_send_that_works(self):
        result, device = self.send(Answer(200))
        self.assertEqual(result, apns.SENT)
        [request] = self.apple.requests
        self.assertEqual(request['url'], f'https://api.push.apple.com/3/device/{TOKEN}')
        headers = request['headers']
        self.assertTrue(headers['authorization'].startswith('bearer '))
        self.assertEqual(headers['apns-topic'], 'app.cgate.yard')
        self.assertEqual(headers['apns-push-type'], 'alert')
        self.assertEqual(headers['apns-priority'], '10')
        self.assertEqual(headers['apns-collapse-id'], 't1')
        self.assertAlmostEqual(int(headers['apns-expiration']), int(timezone.now().timestamp()) + push.TTL_EVENT, delta=5)
        self.assertEqual(request['message']['url'], '/x/')
        device.refresh_from_db()
        self.assertIsNotNone(device.last_ok_at)
        self.assertEqual(device.failures, 0)
        # One send, one connection, closed after it.
        self.assertEqual(self.apple.closed, 1)

    @override_settings(APNS_SANDBOX=True)
    def test_a_build_from_xcode_uses_the_test_service(self):
        self.send(Answer(200))
        self.assertTrue(self.apple.requests[0]['url'].startswith('https://api.sandbox.push.apple.com/3/device/'))

    def test_a_phone_without_the_app_is_forgotten(self):
        result, device = self.send(Answer(410, 'Unregistered'))
        self.assertEqual(result, apns.GONE)
        self.assertFalse(AppPushDevice.objects.filter(pk=device.pk).exists())

    def test_a_bad_token_counts_and_goes_after_eight(self):
        device = self._phone()
        for count in range(1, push.MAX_FAILURES):
            result, _ = self.send(Answer(400, 'BadDeviceToken'), device=device)
            self.assertEqual(result, apns.FAILED)
            device.refresh_from_db()
            self.assertEqual(device.failures, count)
        result, _ = self.send(Answer(400, 'BadDeviceToken'), device=device)
        self.assertEqual(result, apns.GONE)
        self.assertFalse(AppPushDevice.objects.exists())

    def test_a_send_that_works_starts_the_count_again(self):
        device = self._phone()
        self.send(Answer(400, 'BadDeviceToken'), device=device)
        self.send(Answer(200), device=device)
        device.refresh_from_db()
        self.assertEqual(device.failures, 0)

    def test_our_faults_do_not_count_against_the_phone(self):
        device = self._phone()
        for answer in (Answer(403, 'ExpiredProviderToken'), Answer(429, 'TooManyRequests'),
                       Answer(500, 'InternalServerError'), Answer(503, 'ServiceUnavailable'),
                       httpx.ConnectError('no route')):
            with self.assertLogs('notifications.apns', level='WARNING'):
                result, _ = self.send(answer, device=device)
            self.assertEqual(result, apns.FAILED)
        device.refresh_from_db()
        self.assertEqual(device.failures, 0)

    def test_a_refused_token_of_ours_is_made_again(self):
        self.send(Answer(403, 'ExpiredProviderToken'))
        with mock.patch('notifications.apns.time.time', return_value=timezone.now().timestamp() + 60):
            self.send(Answer(200), device=AppPushDevice.objects.get())
        first, second = (r['headers']['authorization'] for r in self.apple.requests)
        self.assertNotEqual(first, second)

    def test_a_key_that_cannot_be_read_sends_nothing_and_counts_nothing(self):
        device = self._phone()
        with self.settings(APNS_PRIVATE_KEY='broken'), self.assertLogs('notifications.apns', level='ERROR'):
            result, _ = self.send(device=device)
        self.assertEqual(result, apns.FAILED)
        self.assertEqual(self.apple.requests, [])
        device.refresh_from_db()
        self.assertEqual(device.failures, 0)

    @override_settings(APNS_KEY_ID='')
    def test_nothing_goes_without_the_key(self):
        result, _ = self.send()
        self.assertEqual(result, apns.FAILED)
        self.assertEqual(self.apple.requests, [])

    @override_settings(WEB_PUSH_DRY_RUN=True)
    def test_a_dry_run_reaches_nobody(self):
        with self.assertLogs('notifications.apns', level='INFO'):
            result, device = self.send()
        self.assertEqual(result, apns.SENT)
        self.assertEqual(self.apple.requests, [])
        device.refresh_from_db()
        self.assertIsNotNone(device.last_ok_at)

    def test_each_phone_of_a_person_on_one_connection(self):
        self._phone()
        self._phone(token=OTHER_TOKEN)
        self._phone(user=self.boss, token='e5f6' * 16)
        self.assertEqual(apns.send_to_user(self.groom, {'title': 'Hello'}), 2)
        self.assertEqual(len(self.apple.requests), 2)
        self.assertEqual(self.apple.closed, 1)


# ── The tasks ────────────────────────────────────────────────────────────────

class EventTests(AppleTestBase):

    def _arrived(self, name='Ida'):
        horse = self._arrive(name)
        with self.captureOnCommitCallbacks(execute=True):
            centre.horses_moved('arrived', [horse], location=self.field)

    def test_an_event_goes_to_the_iphone_app(self):
        self._phone()
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        [request] = self.apple.requests
        self.assertEqual(request['message']['aps']['alert']['title'], 'Ida arrived')
        # A tap opens the notification, which marks it as read.
        note = Notification.objects.get(recipient=self.groom)
        self.assertEqual(request['message']['url'], reverse('notification_open', args=[note.pk]))
        self.web_post.assert_not_called()

    def test_not_without_the_topic(self):
        self._phone()
        self._arrived()
        self.assertEqual(self.apple.requests, [])

    def test_not_in_quiet_hours(self):
        self._phone()
        self._topic(self.groom, 'arrivals', push=True)
        settings_row = centre.push_settings(self.groom)
        hour = timezone.localtime().hour
        settings_row.quiet_from, settings_row.quiet_to = hour, (hour + 1) % 24
        settings_row.save()
        self._arrived()
        self.assertEqual(self.apple.requests, [])

    def test_a_person_with_an_iphone_and_a_browser_gets_both(self):
        self._phone()
        PushSubscription.objects.create(
            user=self.groom, endpoint='https://fcm.googleapis.com/fcm/send/one',
            p256dh=push.b64url(ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(
                serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)),
            auth=push.b64url(b'0123456789abcdef'),
        )
        self.web_post.return_value = mock.Mock(status_code=201)
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(len(self.apple.requests), 1)
        self.assertEqual(self.web_post.call_count, 1)

    @override_settings(APNS_KEY_ID='')
    def test_nothing_to_apple_without_the_key(self):
        self._phone()
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(self.apple.requests, [])


class SummaryTests(AppleTestBase):

    def setUp(self):
        super().setUp()
        horse = self._arrive()
        Placement.objects.filter(horse=horse).update(expected_departure=timezone.localdate())
        self._phone()

    def _run(self, hour):
        from notifications.tasks import send_push_summaries
        day = timezone.localdate()
        return send_push_summaries(now=timezone.make_aware(datetime(day.year, day.month, day.day, hour, 35)))

    def test_the_summary_goes_to_a_person_with_only_the_iphone_app(self):
        self._run(7)
        [request] = self.apple.requests
        self.assertEqual(request['message']['aps']['alert'], {'title': 'Work to do: 1 due today', 'body': 'Ida'})
        self.assertEqual(request['headers']['apns-collapse-id'], 'summary')
        self.assertAlmostEqual(
            int(request['headers']['apns-expiration']),
            int(timezone.now().timestamp()) + push.TTL_SUMMARY, delta=5)
        # One a day.
        self._run(8)
        self.assertEqual(len(self.apple.requests), 1)

    def test_not_at_another_hour(self):
        self._run(12)
        self.assertEqual(self.apple.requests, [])


# ── The views ────────────────────────────────────────────────────────────────

class AppViewTests(AppleTestBase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.groom)

    def call(self, name, data, agent=APP_AGENT):
        response = self.client.post(reverse(name), json.dumps(data), content_type='application/json',
                                    HTTP_USER_AGENT=agent)
        return response, response.json()

    def test_turn_on(self):
        response, body = self.call('push_app_subscribe', {'token': TOKEN.upper()})
        self.assertEqual(response.status_code, 200)
        device = AppPushDevice.objects.get()
        self.assertEqual((device.user, device.token, device.label), (self.groom, TOKEN, 'iPhone app'))
        self.assertEqual(body['id'], f'app-{device.pk}')
        self.assertEqual(body['devices'][0]['id'], f'app-{device.pk}')
        self.assertEqual(self.client.session[APP_SESSION_KEY], device.pk)

    def test_a_code_that_is_not_a_token_is_refused(self):
        response, body = self.call('push_app_subscribe', {'token': 'https://example.com/'})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(AppPushDevice.objects.exists())

    def test_a_shared_phone_is_the_new_persons(self):
        self._phone(user=self.boss)
        self.call('push_app_subscribe', {'token': TOKEN})
        self.assertEqual(AppPushDevice.objects.get().user, self.groom)

    def test_ten_devices_at_most_of_both_kinds(self):
        for number in range(5):
            self._phone(token=f'{number:02d}' * 32)
            PushSubscription.objects.create(
                user=self.groom, endpoint=f'https://fcm.googleapis.com/fcm/send/{number}',
                p256dh='x', auth='y')
        response, body = self.call('push_app_subscribe', {'token': TOKEN})
        self.assertEqual(response.status_code, 400)
        self.assertIn('10 devices', body['error'])

    @override_settings(APNS_KEY_ID='')
    def test_not_without_the_key(self):
        response, _ = self.call('push_app_subscribe', {'token': TOKEN})
        self.assertEqual(response.status_code, 404)

    def test_state(self):
        _, body = self.call('push_app_state', {'token': TOKEN})
        self.assertFalse(body['known'])
        device = self._phone()
        _, body = self.call('push_app_state', {'token': TOKEN})
        self.assertTrue(body['known'])
        self.assertEqual(body['id'], f'app-{device.pk}')
        # This sign-in turns it off at sign-out, too.
        self.assertEqual(self.client.session[APP_SESSION_KEY], device.pk)

    def test_the_state_of_another_persons_phone_is_not_known(self):
        self._phone(user=self.boss)
        _, body = self.call('push_app_state', {'token': TOKEN})
        self.assertFalse(body['known'])
        self.assertNotIn(APP_SESSION_KEY, self.client.session)

    def test_a_test_notification(self):
        self._phone()
        _, body = self.call('push_app_test', {'token': TOKEN})
        self.assertTrue(body['sent'])
        [request] = self.apple.requests
        self.assertEqual(request['message']['aps']['alert']['title'], 'EquiTab test')
        # Not two in a few seconds.
        response, _ = self.call('push_app_test', {'token': TOKEN})
        self.assertEqual(response.status_code, 429)

    def test_a_test_to_a_phone_without_the_app(self):
        self._phone()
        self.apple.answers = [Answer(410, 'Unregistered')]
        _, body = self.call('push_app_test', {'token': TOKEN})
        self.assertEqual((body['sent'], body['gone']), (False, True))
        self.assertFalse(AppPushDevice.objects.exists())

    def test_a_test_only_to_ones_own_phone(self):
        self._phone(user=self.boss)
        response, _ = self.call('push_app_test', {'token': TOKEN})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.apple.requests, [])

    def test_turn_off_by_token_and_by_the_list(self):
        self._phone()
        self.call('push_unsubscribe', {'token': TOKEN})
        self.assertFalse(AppPushDevice.objects.exists())
        device = self._phone()
        _, body = self.call('push_unsubscribe', {'id': f'app-{device.pk}'})
        self.assertFalse(AppPushDevice.objects.exists())
        self.assertEqual(body['devices'], [])

    def test_nobody_turns_off_anothers_phone(self):
        device = self._phone(user=self.boss)
        self.call('push_unsubscribe', {'token': TOKEN})
        self.call('push_unsubscribe', {'id': f'app-{device.pk}'})
        self.call('push_unsubscribe', {'id': 'app-x'})
        self.assertTrue(AppPushDevice.objects.filter(pk=device.pk).exists())

    def test_a_browser_lists_and_removes_the_iphone(self):
        device = self._phone()
        _, body = self.call('push_state', {'endpoint': ''}, agent=SAFARI)
        self.assertEqual(body['devices'][0], {'id': f'app-{device.pk}', 'label': 'iPhone app',
                                              'added': body['devices'][0]['added']})
        self.call('push_unsubscribe', {'id': f'app-{device.pk}'}, agent=SAFARI)
        self.assertFalse(AppPushDevice.objects.exists())

    def test_sign_out_forgets_the_phone_of_this_sign_in(self):
        self.call('push_app_subscribe', {'token': TOKEN})
        other = self._phone(user=self.groom, token=OTHER_TOKEN)
        self.client.post(reverse('logout'))
        self.assertEqual(list(AppPushDevice.objects.all()), [other])


# ── The Notifications tab and the page ───────────────────────────────────────

class ProfileTabTests(AppleTestBase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.groom)

    def page(self, agent):
        return self.client.get(reverse('profile') + '?tab=notifications', HTTP_USER_AGENT=agent).content.decode()

    def test_the_app_has_the_phone_part_through_apple(self):
        html = self.page(APP_AGENT)
        self.assertIn('x-data="appPushDevice"', html)
        self.assertIn('data-push-native', html)
        self.assertIn(f'data-subscribe-url="{reverse("push_app_subscribe")}"', html)
        self.assertIn('data-channel="push"', html)
        self.assertNotIn('name="keep_push"', html)
        self.assertNotIn('data-testid="push-not-in-app"', html)
        self.assertIn('/static/js/native_push.js', html)

    def test_a_browser_keeps_web_push(self):
        html = self.page(SAFARI)
        self.assertIn('x-data="pushDevice"', html)
        self.assertNotIn('appPushDevice', html)
        self.assertNotIn('native_push.js', html)

    @override_settings(APNS_TEAM_ID='')
    def test_the_app_without_the_key_keeps_the_phone_choices(self):
        html = self.page(APP_AGENT)
        self.assertNotIn('data-push-device', html)
        self.assertIn('<input type="hidden" name="keep_push" value="1">', html)

    def test_a_save_in_the_app_with_the_key_saves_the_phone_choice(self):
        key = centre.preference_groups(self.groom)[0]['rows'][0]['key']
        response = self.client.post(reverse('profile'), {'action': 'notifications', f'{key}_push': 'on'},
                                    HTTP_USER_AGENT=APP_AGENT)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(centre.preferences(self.groom)[key]['push'])
