"""Notifications to a phone, and the topics a person chooses.

notifications/push.py, push_views.py, topics.py, and the topic part of
centre.py. docs/MOBILE_APP_PLAN.md, item D5.

No test here talks to a push service: ``requests.post`` is a mock. What a
test can check is the request the app would send. ``read_message`` opens
the encrypted body the way a phone does, with the phone's private key, so
a test can read what the phone would show.
"""

import json
import os
import re
import string
from datetime import datetime, timedelta
from decimal import Decimal
from unittest import mock

import requests
from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Placement
from invoicing.models import Invoice

from . import centre, push, topics
from .models import (
    Notification,
    NotificationPreference,
    NotificationTopicPreference,
    PushKey,
    PushSettings,
    PushSubscription,
    PushSummarySent,
)
from .test_centre import CentreTestBase, _invoice

A = Notification.Category.ACTION
MOVE = Notification.Category.MOVEMENT

ENDPOINT = 'https://fcm.googleapis.com/fcm/send/device-one'


def _point(private):
    return private.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint,
    )


def read_message(body, device_private, auth):
    """Open an encrypted body as the device does (RFC 8291, the receiver)."""
    salt, key_length = body[:16], body[20]
    sender_point = body[21:21 + key_length]
    sender = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), sender_point)
    shared = device_private.exchange(ec.ECDH(), sender)

    def derive(length, salt_, info, secret):
        return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt_, info=info).derive(secret)

    secret = derive(32, auth, b'WebPush: info\x00' + _point(device_private) + sender_point, shared)
    key = derive(16, salt, b'Content-Encoding: aes128gcm\x00', secret)
    nonce = derive(12, salt, b'Content-Encoding: nonce\x00', secret)
    plain = AESGCM(key).decrypt(nonce, body[21 + key_length:], None)
    assert plain.endswith(b'\x02'), 'the record must end with its delimiter'
    return plain[:-1]


class Response:
    def __init__(self, status_code=201):
        self.status_code = status_code


class PushTestBase(CentreTestBase):
    """A person with one phone. ``self.sent()`` reads what the app would
    have sent to it."""

    def setUp(self):
        super().setUp()
        self.device_key = ec.generate_private_key(ec.SECP256R1())
        self.device_auth = os.urandom(16)
        patcher = mock.patch('notifications.push.requests.post', return_value=Response(201))
        self.post = patcher.start()
        self.addCleanup(patcher.stop)

    def _device(self, user, endpoint=ENDPOINT):
        return PushSubscription.objects.create(
            user=user, endpoint=endpoint, label='Android phone',
            p256dh=push.b64url(_point(self.device_key)), auth=push.b64url(self.device_auth),
        )

    def _topic(self, user, key, **choice):
        values = {'in_app': True, 'email': False, 'push': False, **choice}
        NotificationTopicPreference.objects.update_or_create(user=user, topic=key, defaults=values)

    def sent(self):
        """``[{'to', 'headers', 'message'}]`` for each request made."""
        result = []
        for call in self.post.call_args_list:
            body = call.kwargs['data']
            result.append({
                'to': call.args[0],
                'headers': call.kwargs['headers'],
                'message': json.loads(read_message(body, self.device_key, self.device_auth)),
            })
        return result


# ── The encryption and the signed header ─────────────────────────────────────

class EncryptionTests(TestCase):

    def test_the_example_inputs_of_the_standard_give_the_known_body(self):
        # The keys, salt and text of the example in RFC 8291, section 5.
        # The expected body was checked one time against http_ece (the
        # library behind pywebpush): it made the same bytes from these
        # inputs, and it read this body back with the receiver's key.
        body = push.encrypt(
            b'When I grow up, I want to be a watermelon',
            'BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4',
            'BTBZMqHH6r4Tts7J_aSIgg',
            salt=push.unb64url('DGv6ra1nlYgDCS1FRnbzlw'),
            sender=push._load('yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw'),
        )
        self.assertEqual(
            push.b64url(body),
            'DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wE'
            'qKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN',
        )

    def test_the_device_reads_its_message(self):
        device, auth = ec.generate_private_key(ec.SECP256R1()), os.urandom(16)
        body = push.encrypt(b'Ida arrived', push.b64url(_point(device)), push.b64url(auth))
        self.assertEqual(read_message(body, device, auth), b'Ida arrived')
        # The layout of RFC 8188: salt, record size, key length, key.
        self.assertEqual(int.from_bytes(body[16:20], 'big'), 4096)
        self.assertEqual(body[20], 65)

    def test_another_device_cannot_read_it(self):
        device, auth = ec.generate_private_key(ec.SECP256R1()), os.urandom(16)
        body = push.encrypt(b'Ida arrived', push.b64url(_point(device)), push.b64url(auth))
        with self.assertRaises(InvalidTag):
            read_message(body, ec.generate_private_key(ec.SECP256R1()), auth)
        with self.assertRaises(InvalidTag):
            read_message(body, device, os.urandom(16))

    def test_two_messages_never_share_a_salt_or_a_key(self):
        device, auth = ec.generate_private_key(ec.SECP256R1()), os.urandom(16)
        one = push.encrypt(b'x', push.b64url(_point(device)), push.b64url(auth))
        two = push.encrypt(b'x', push.b64url(_point(device)), push.b64url(auth))
        self.assertNotEqual(one[:16], two[:16])
        self.assertNotEqual(one[21:86], two[21:86])

    def test_a_long_message_is_cut_to_fit_one_record(self):
        raw = push.message_bytes({'title': 'T' * 500, 'body': 'B' * 5000, 'url': '/x', 'badge': 3, 'tag': 'summary'})
        self.assertLess(len(raw), push.MAX_PAYLOAD_BYTES)
        data = json.loads(raw)
        self.assertEqual((len(data['title']), len(data['body']), data['badge'], data['tag']), (120, 300, 3, 'summary'))


class VapidTests(TestCase):

    def _parts(self, header):
        self.assertTrue(header.startswith('vapid t='))
        token, key = header[len('vapid t='):].split(', k=')
        head, body, signature = token.split('.')
        return head, body, signature, key

    def test_the_header_is_signed_with_the_yards_key(self):
        private, public = push.key_pair()
        head, body, signature, key = self._parts(push.vapid_header(ENDPOINT, private, public, now=1_000_000))
        self.assertEqual(key, public)
        self.assertEqual(json.loads(push.unb64url(head)), {'typ': 'JWT', 'alg': 'ES256'})
        claims = json.loads(push.unb64url(body))
        # For this push service only, and for 12 hours.
        self.assertEqual(claims['aud'], 'https://fcm.googleapis.com')
        self.assertEqual(claims['exp'], 1_000_000 + 12 * 60 * 60)
        raw = push.unb64url(signature)
        self.assertEqual(len(raw), 64)
        der = encode_dss_signature(int.from_bytes(raw[:32], 'big'), int.from_bytes(raw[32:], 'big'))
        private.public_key().verify(der, f'{head}.{body}'.encode(), ec.ECDSA(hashes.SHA256()))
        with self.assertRaises(InvalidSignature):
            private.public_key().verify(der, f'{head}.{body}x'.encode(), ec.ECDSA(hashes.SHA256()))

    @override_settings(SITE_URL='https://yard.example.co.uk', WEB_PUSH_CONTACT='')
    def test_the_contact_is_the_apps_address_not_a_persons(self):
        private, public = push.key_pair()
        _, body, _, _ = self._parts(push.vapid_header(ENDPOINT, private, public))
        self.assertEqual(json.loads(push.unb64url(body))['sub'], 'https://yard.example.co.uk/')

    @override_settings(WEB_PUSH_CONTACT='mailto:office@example.co.uk')
    def test_the_contact_can_be_set(self):
        self.assertEqual(push.contact(), 'mailto:office@example.co.uk')

    @override_settings(SITE_URL='http://localhost:8000', WEB_PUSH_CONTACT='',
                       DEFAULT_FROM_EMAIL='The Yard <office@example.co.uk>')
    def test_a_contact_a_push_service_would_refuse_is_not_used(self):
        # Not https: the site address is no use. The sender's name is not
        # part of an address.
        self.assertEqual(push.contact(), 'mailto:office@example.co.uk')


class KeyPairTests(TestCase):

    def test_the_pair_is_made_one_time(self):
        self.assertEqual(PushKey.objects.count(), 0)
        first = push.public_key()
        self.assertEqual(push.public_key(), first)
        self.assertEqual(PushKey.objects.count(), 1)
        # An uncompressed point on P-256: what a browser asks for.
        self.assertEqual(len(push.unb64url(first)), 65)

    def test_the_private_key_is_not_stored_as_plain_text(self):
        private, _ = push.key_pair()
        stored = PushKey.objects.get().private_key
        self.assertTrue(stored.startswith('enc$v1$'))
        raw = private.private_numbers().private_value.to_bytes(32, 'big')
        self.assertNotIn(push.b64url(raw), stored)

    def test_a_key_that_cannot_be_read_is_made_again_and_the_devices_go(self):
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_user('ann')
        first = push.public_key()
        PushSubscription.objects.create(user=user, endpoint=ENDPOINT, p256dh='x', auth='y')
        # As after a change of the encryption key.
        PushKey.objects.update(private_key='enc$v1$not-the-right-text')
        with self.assertLogs('notifications.push', level='WARNING'), self.assertLogs('core.encryption', level='ERROR'):
            second = push.public_key()
        self.assertNotEqual(second, first)
        self.assertEqual(PushSubscription.objects.count(), 0)
        self.assertEqual(push.public_key(), second)

    def test_a_sender_that_cannot_read_the_key_keeps_it_and_the_devices(self):
        # A worker with a different SECRET_KEY than the web service: it
        # must not make a new key, which the web service could not read.
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_user('ann')
        push.public_key()
        device = PushSubscription.objects.create(user=user, endpoint=ENDPOINT, p256dh='x', auth='y')
        PushKey.objects.update(private_key='enc$v1$not-the-right-text')
        stored = PushKey.objects.get()
        with self.assertLogs('core.encryption', level='ERROR'), self.assertRaises(push.KeyUnreadable):
            push.key_pair()
        with self.assertLogs('core.encryption', level='ERROR'), self.assertLogs('notifications.push', level='ERROR'):
            self.assertEqual(push.send(device, {'title': 'x'}), push.FAILED)
        after = PushKey.objects.get()
        self.assertEqual((after.public_key, after.private_key), (stored.public_key, stored.private_key))
        device.refresh_from_db()
        self.assertEqual(device.failures, 0)


class EndpointTests(TestCase):

    def test_the_push_services_of_the_browsers_are_accepted(self):
        for url in (
            'https://fcm.googleapis.com/fcm/send/abc',
            'https://fcm.googleapis.com/wp/abc',
            'https://web.push.apple.com/QGk',
            'https://updates.push.services.mozilla.com/wpush/v2/gAAA',
            'https://wns2-par02p.notify.windows.com/w/?token=abc',
        ):
            self.assertTrue(push.allowed_endpoint(url), url)

    def test_any_other_address_is_refused(self):
        for url in (
            '',
            'not an address',
            'http://fcm.googleapis.com/fcm/send/abc',
            'https://example.com/fcm.googleapis.com',
            'https://fcm.googleapis.com.example.com/x',
            'https://examplepush.apple.com/x',
            'https://fcm.googleapis.com@example.com/x',
            'https://user:pw@fcm.googleapis.com/x',
            'https://fcm.googleapis.com:8443/x',
            'https://fcm.googleapis.com:notaport/x',
            'https://127.0.0.1/x',
            'https://localhost/x',
            'https://169.254.169.254/latest/meta-data',
            'ftp://fcm.googleapis.com/x',
        ):
            self.assertFalse(push.allowed_endpoint(url), url)

    def test_an_unusual_address_is_refused(self):
        for mark in set(string.punctuation + string.whitespace) - set('-.'):
            self.assertFalse(push.allowed_endpoint(f'https://example.com{mark}.push.apple.com/x'), mark)

    @override_settings(WEB_PUSH_EXTRA_HOSTS=['push.example.net'])
    def test_a_host_can_be_added_on_the_server(self):
        self.assertTrue(push.allowed_endpoint('https://push.example.net/x'))
        self.assertFalse(push.allowed_endpoint('https://other.example.net/x'))

    def test_device_names(self):
        self.assertEqual(push.device_label('Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X)'), 'iPhone')
        self.assertEqual(push.device_label('Mozilla/5.0 (Linux; Android 14; Pixel 8) Chrome/126 Mobile Safari'), 'Android phone')
        self.assertEqual(push.device_label('Mozilla/5.0 (Linux; Android 14; SM-X710) Chrome/126 Safari'), 'Android tablet')
        self.assertEqual(push.device_label('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'), 'Mac')
        self.assertEqual(push.device_label('Mozilla/5.0 (Windows NT 10.0; Win64; x64)'), 'Windows computer')
        self.assertEqual(push.device_label(''), 'Browser')


# ── One send ─────────────────────────────────────────────────────────────────

class SendTests(PushTestBase):

    def test_a_send_posts_an_encrypted_body_to_the_device(self):
        device = self._device(self.groom)
        result = push.send(device, {'title': 'Ida arrived', 'body': 'At Top Paddock', 'url': '/horses/1/'})
        self.assertEqual(result, push.SENT)
        [request] = self.sent()
        self.assertEqual(request['to'], ENDPOINT)
        self.assertEqual(request['message'], {'title': 'Ida arrived', 'body': 'At Top Paddock', 'url': '/horses/1/'})
        headers = request['headers']
        self.assertEqual(headers['Content-Encoding'], 'aes128gcm')
        self.assertEqual(headers['TTL'], str(push.TTL_EVENT))
        self.assertTrue(headers['Authorization'].startswith('vapid t='))
        self.assertNotIn('Topic', headers)
        # The text is not in the body as it goes out.
        self.assertNotIn(b'Ida', self.post.call_args.kwargs['data'])
        # A redirect is not followed, and a slow service does not hold the worker.
        self.assertIs(self.post.call_args.kwargs['allow_redirects'], False)
        self.assertEqual(self.post.call_args.kwargs['timeout'], push.TIMEOUT_SECONDS)
        device.refresh_from_db()
        self.assertIsNotNone(device.last_ok_at)

    def test_a_device_that_is_gone_is_forgotten(self):
        for status in (404, 410):
            device = self._device(self.groom, endpoint=f'https://fcm.googleapis.com/fcm/send/{status}')
            self.post.return_value = Response(status)
            self.assertEqual(push.send(device, {'title': 'x'}), push.GONE)
            self.assertFalse(PushSubscription.objects.filter(pk=device.pk).exists())

    def test_a_refused_send_is_counted_and_a_good_one_clears_the_count(self):
        device = self._device(self.groom)
        self.post.return_value = Response(500)
        with self.assertLogs('notifications.push', level='WARNING'):
            self.assertEqual(push.send(device, {'title': 'x'}), push.FAILED)
        device.refresh_from_db()
        self.assertEqual(device.failures, 1)
        self.post.return_value = Response(201)
        push.send(device, {'title': 'x'})
        device.refresh_from_db()
        self.assertEqual(device.failures, 0)

    def test_a_device_that_fails_many_times_is_forgotten(self):
        device = self._device(self.groom)
        PushSubscription.objects.filter(pk=device.pk).update(failures=push.MAX_FAILURES - 1)
        device.refresh_from_db()
        self.post.return_value = Response(403)
        with self.assertLogs('notifications.push', level='WARNING'):
            self.assertEqual(push.send(device, {'title': 'x'}), push.GONE)
        self.assertFalse(PushSubscription.objects.filter(pk=device.pk).exists())

    def test_no_signal_to_the_push_service_never_raises(self):
        device = self._device(self.groom)
        self.post.side_effect = requests.ConnectionError('no route')
        with self.assertLogs('notifications.push', level='WARNING'):
            self.assertEqual(push.send(device, {'title': 'x'}), push.FAILED)

    def test_nothing_is_posted_to_an_address_that_is_not_a_push_service(self):
        device = self._device(self.groom, endpoint='https://example.com/collect')
        with self.assertLogs('notifications.push', level='WARNING'):
            self.assertEqual(push.send(device, {'title': 'x'}), push.FAILED)
        self.post.assert_not_called()

    @override_settings(WEB_PUSH_ENABLED=False)
    def test_nothing_is_sent_when_it_is_turned_off(self):
        device = self._device(self.groom)
        self.assertEqual(push.send(device, {'title': 'x'}), push.FAILED)
        self.assertEqual(push.send_to_user(self.groom, {'title': 'x'}), 0)
        self.post.assert_not_called()


# ── The topics ───────────────────────────────────────────────────────────────

class TopicTests(TestCase):

    def test_each_kind_of_work_is_in_a_topic(self):
        from core.dashboard.attention import KIND_LABELS
        missing = sorted(set(KIND_LABELS) - set(topics.BY_KIND))
        self.assertEqual(missing, [], 'Add these attention kinds to a topic in notifications/topics.py')

    def test_each_event_is_in_a_topic(self):
        for kind in ('arrived', 'moved', 'departed', 'invoice_paid', 'invoice_overdue', 'xero_problem'):
            self.assertEqual(topics.of_kind(kind).group, topics.EVENTS, kind)

    def test_a_kind_is_in_one_topic_and_a_key_is_used_one_time(self):
        kinds = [kind for topic in topics.TOPICS for kind in topic.kinds]
        self.assertEqual(len(kinds), len(set(kinds)))
        self.assertEqual(len(topics.BY_KEY), len(topics.TOPICS))

    def test_each_topic_names_real_areas_and_fits_its_column(self):
        from core.features import FEATURES_BY_KEY
        for topic in topics.TOPICS:
            self.assertTrue(topic.features, topic.key)
            for feature in topic.features:
                self.assertIn(feature, FEATURES_BY_KEY, topic.key)
            self.assertLessEqual(len(topic.key), 40)
            self.assertRegex(topic.key, r'^[a-z_]+$')

    def test_work_starts_on_for_a_phone_and_events_start_off(self):
        for topic in topics.TOPICS:
            self.assertEqual(topic.push, topic.group == topics.JOBS, topic.key)


class TopicPreferenceTests(PushTestBase):

    def test_an_old_choice_for_a_category_is_the_default_for_its_topics(self):
        NotificationPreference.objects.create(user=self.groom, category=MOVE, in_app=False, email=True)
        prefs = centre.preferences(self.groom)
        for key in ('arrivals', 'moves', 'leaves'):
            self.assertEqual((prefs[key]['in_app'], prefs[key]['email'], prefs[key]['push']), (False, True, False))
        # Another category keeps the first defaults.
        self.assertEqual((prefs['departures']['in_app'], prefs['departures']['email']), (True, False))

    def test_a_topic_choice_wins_over_the_old_category_choice(self):
        NotificationPreference.objects.create(user=self.groom, category=MOVE, in_app=False, email=True)
        self._topic(self.groom, 'arrivals', in_app=True, email=False, push=True)
        prefs = centre.preferences(self.groom)
        self.assertEqual(prefs['arrivals'], {'in_app': True, 'email': False, 'push': True})
        self.assertEqual(prefs['moves'], {'in_app': False, 'email': True, 'push': False})

    def test_save_keeps_the_three_places_of_each_topic(self):
        centre.save_preferences(self.groom, {
            'arrivals_in_app': 'on', 'arrivals_push': 'on', 'departures_email': 'on', 'departures_push': 'on',
        })
        prefs = centre.preferences(self.groom)
        self.assertEqual(prefs['arrivals'], {'in_app': True, 'email': False, 'push': True})
        self.assertEqual(prefs['departures'], {'in_app': False, 'email': True, 'push': True})
        self.assertEqual(prefs['moves'], {'in_app': False, 'email': False, 'push': False})

    def test_save_leaves_a_topic_that_is_not_on_the_persons_form(self):
        # The groom cannot see invoices: no row is written for those topics.
        centre.save_preferences(self.groom, {'invoice_paid_push': 'on'})
        self.assertFalse(NotificationTopicPreference.objects.filter(user=self.groom, topic='invoice_paid').exists())
        self.assertFalse(centre.preferences(self.groom)['invoice_paid']['push'])

    def test_save_of_the_phone_settings(self):
        centre.save_preferences(self.groom, {
            'summary_hour': '6', 'only_overdue': 'on', 'quiet_from': '21', 'quiet_to': '7',
        })
        row = PushSettings.objects.get(user=self.groom)
        self.assertEqual((row.summary_hour, row.only_overdue, row.quiet_from, row.quiet_to), (6, True, 21, 7))

    def test_half_a_quiet_time_is_no_quiet_time_and_a_bad_hour_is_seven(self):
        for data in (
            {'summary_hour': '99', 'quiet_from': '21', 'quiet_to': ''},
            {'summary_hour': 'x', 'quiet_from': '', 'quiet_to': '7'},
            {'summary_hour': '-1', 'quiet_from': '9', 'quiet_to': '9'},
        ):
            centre.save_preferences(self.groom, data)
            row = PushSettings.objects.get(user=self.groom)
            self.assertEqual((row.summary_hour, row.only_overdue, row.quiet_from, row.quiet_to), (7, False, None, None))

    def test_a_form_without_the_phone_part_does_not_touch_the_phone_settings(self):
        PushSettings.objects.create(user=self.groom, summary_hour=9, quiet_from=20, quiet_to=6)
        centre.save_preferences(self.groom, {'arrivals_in_app': 'on'})
        row = PushSettings.objects.get(user=self.groom)
        self.assertEqual((row.summary_hour, row.quiet_from, row.quiet_to), (9, 20, 6))

    def test_quiet_hours(self):
        over_night = PushSettings(quiet_from=21, quiet_to=7)
        self.assertEqual([h for h in range(24) if over_night.is_quiet(h)], [0, 1, 2, 3, 4, 5, 6, 21, 22, 23])
        in_the_day = PushSettings(quiet_from=12, quiet_to=14)
        self.assertEqual([h for h in range(24) if in_the_day.is_quiet(h)], [12, 13])
        self.assertFalse(any(PushSettings().is_quiet(h) for h in range(24)))


# ── Topics in the app ────────────────────────────────────────────────────────

class TopicsInTheAppTests(PushTestBase):

    def setUp(self):
        super().setUp()
        # Two kinds of work for the administrator: a horse that is due to
        # leave today, and an invoice that is overdue.
        self.horse = self._arrive()
        Placement.objects.filter(horse=self.horse).update(expected_departure=timezone.localdate())
        _invoice(self.owner, 'INV-7', status=Invoice.Status.OVERDUE,
                 due_date=timezone.localdate() - timedelta(days=10))

    def _kinds(self, user):
        return sorted(n.kind for n in centre.visible(user).filter(category=A, resolved_at__isnull=True))

    def test_both_kinds_show_at_the_start(self):
        centre.sync_actions(self.boss, force=True)
        self.assertEqual(self._kinds(self.boss), ['departure_expected', 'invoice'])

    def test_a_topic_turned_off_leaves_the_other_work(self):
        self._topic(self.boss, 'invoices_due', in_app=False)
        centre.sync_actions(self.boss, force=True)
        self.assertEqual(self._kinds(self.boss), ['departure_expected'])
        self.assertEqual(centre.unread_count(self.boss), 1)

    def test_turning_a_topic_off_closes_its_rows_and_on_brings_them_back(self):
        centre.sync_actions(self.boss, force=True)
        self.assertEqual(centre.unread_count(self.boss), 2)
        data = {f'{row["key"]}_in_app': 'on' for group in centre.preference_groups(self.boss) for row in group['rows']}
        del data['invoices_due_in_app']
        centre.save_preferences(self.boss, data)
        self.assertEqual(centre.unread_count(self.boss), 1)
        centre.sync_actions(self.boss, force=True)
        self.assertEqual(self._kinds(self.boss), ['departure_expected'])
        data['invoices_due_in_app'] = 'on'
        centre.save_preferences(self.boss, data)
        centre.sync_actions(self.boss, force=True)
        self.assertEqual(self._kinds(self.boss), ['departure_expected', 'invoice'])
        self.assertEqual(centre.unread_count(self.boss), 2)

    def test_all_work_off_makes_no_rows(self):
        for topic in topics.in_group(topics.JOBS):
            self._topic(self.boss, topic.key, in_app=False)
        centre.sync_actions(self.boss, force=True)
        self.assertEqual(self._of(self.boss, A), [])

    def test_one_event_can_be_off_and_another_on(self):
        self._topic(self.groom, 'moves', in_app=False)
        centre.horses_moved('moved', [self.horse], location=self.other_field)
        self.assertEqual(self._of(self.groom, MOVE), [])
        centre.horses_moved('arrived', [self._arrive('Bo')], location=self.field)
        self.assertEqual([n.kind for n in self._of(self.groom, MOVE)], ['arrived'])
        # The administrator has both.
        self.assertEqual(sorted(n.kind for n in self._of(self.boss, MOVE)), ['arrived', 'moved'])

    def test_the_email_summary_lists_only_the_topics_asked_for_by_email(self):
        from django.core import mail

        from notifications.tasks import send_action_digests
        self._topic(self.boss, 'invoices_due', in_app=False, email=True)
        send_action_digests()
        [message] = mail.outbox
        self.assertEqual(message.to, ['boss@example.com'])
        html = message.alternatives[0][0]
        self.assertIn('INV-7', html)
        self.assertNotIn('Ida', html)


# ── Events to a phone ────────────────────────────────────────────────────────

class EventPushTests(PushTestBase):

    def _arrived(self, name='Ida', **extra):
        with self.captureOnCommitCallbacks(execute=True):
            centre.horses_moved('arrived', [self._arrive(name)], location=self.field, **extra)

    def test_an_event_goes_to_the_phone_of_a_person_who_asked(self):
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        [request] = self.sent()
        note = Notification.objects.get(recipient=self.groom)
        self.assertEqual(request['message']['title'], 'Ida arrived')
        self.assertIn('At Top Paddock, Colgate', request['message']['body'])
        # A tap opens the notification, which marks it as read.
        self.assertEqual(request['message']['url'], reverse('notification_open', args=[note.pk]))
        self.assertEqual(request['message']['badge'], 1)
        self.assertTrue(request['message']['tag'])

    def test_events_are_off_for_a_phone_until_the_person_asks(self):
        self._device(self.groom)
        self._arrived()
        self.post.assert_not_called()
        # It is in the app all the same.
        self.assertEqual(len(self._of(self.groom, MOVE)), 1)

    def test_only_the_topic_asked_for_goes_to_the_phone(self):
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', push=True)
        horse = self._arrive()
        with self.captureOnCommitCallbacks(execute=True):
            centre.horses_moved('moved', [horse], location=self.other_field)
        self.post.assert_not_called()

    def test_the_person_who_did_it_gets_nothing_on_their_phone(self):
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived(actor=self.groom)
        self.post.assert_not_called()

    def test_a_person_with_no_device_costs_no_request(self):
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.post.assert_not_called()

    def test_the_same_event_two_times_is_one_notification_on_the_phone(self):
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', push=True)
        horse = self._arrive()
        for _ in range(2):
            with self.captureOnCommitCallbacks(execute=True):
                centre.horses_moved('arrived', [horse], location=self.field)
        self.assertEqual(self.post.call_count, 1)

    def test_phone_only_with_the_app_off_links_to_the_page(self):
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', in_app=False, push=True)
        self._arrived()
        [request] = self.sent()
        horse = self.horse_named('Ida')
        self.assertEqual(request['message']['url'], reverse('horse_detail', args=[horse.pk]))
        self.assertEqual(self._of(self.groom, MOVE), [])

    def horse_named(self, name):
        from core.models import Horse
        return Horse.objects.get(name=name)

    def test_quiet_hours_send_nothing_and_the_app_keeps_it(self):
        hour = timezone.localtime().hour
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', push=True)
        PushSettings.objects.create(user=self.groom, quiet_from=hour, quiet_to=(hour + 1) % 24)
        self._arrived()
        self.post.assert_not_called()
        self.assertEqual(len(self._of(self.groom, MOVE)), 1)
        # Outside the quiet hours it goes.
        PushSettings.objects.filter(user=self.groom).update(quiet_from=(hour + 2) % 24, quiet_to=(hour + 3) % 24)
        self._arrived('Bo')
        self.assertEqual(self.post.call_count, 1)

    def test_a_person_who_is_not_active_gets_nothing(self):
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', push=True)
        self.groom.is_active = False
        self.groom.save(update_fields=['is_active'])
        self._arrived()
        self.post.assert_not_called()

    def test_each_device_of_the_person_gets_it(self):
        self._device(self.groom)
        self._device(self.groom, endpoint='https://web.push.apple.com/device-two')
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(sorted(r['to'] for r in self.sent()), sorted([ENDPOINT, 'https://web.push.apple.com/device-two']))

    def test_a_push_service_that_fails_never_breaks_the_work(self):
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', push=True)
        self.post.side_effect = requests.Timeout('slow')
        with self.assertLogs('notifications.push', level='WARNING'):
            self._arrived()
        self.assertEqual(len(self._of(self.groom, MOVE)), 1)

    def test_an_undone_move_that_went_to_a_phone_is_put_right(self):
        # The phone cannot take the first notification back, so one more says so.
        self._device(self.groom)
        self._topic(self.groom, 'moves', push=True)
        horse = self._arrive()
        day = timezone.localdate()
        with self.captureOnCommitCallbacks(execute=True):
            centre.horses_moved('moved', [horse], location=self.other_field, day=day)
        with self.captureOnCommitCallbacks(execute=True):
            centre.move_undone([horse], moved_to_id=self.other_field.pk, day=day, back_in=self.field)
        titles = [r['message']['title'] for r in self.sent()]
        self.assertEqual(titles, ['Ida moved', 'Move undone: Ida is back in Top Paddock'])


# ── The day's summary ────────────────────────────────────────────────────────

class SummaryTests(PushTestBase):

    def setUp(self):
        super().setUp()
        self.horse = self._arrive()
        Placement.objects.filter(horse=self.horse).update(expected_departure=timezone.localdate())
        self._device(self.groom)

    def _at(self, hour, days=0):
        """The yard's time: today (or ``days`` later) at ``hour``:35."""
        day = timezone.localdate() + timedelta(days=days)
        return timezone.make_aware(datetime(day.year, day.month, day.day, hour, 35))

    def _run(self, hour=7, days=0):
        from notifications.tasks import send_push_summaries
        return send_push_summaries(now=self._at(hour, days))

    def test_a_worker_that_cannot_read_the_key_fails_and_claims_no_day(self):
        push.public_key()
        PushKey.objects.update(private_key='enc$v1$not-the-right-text')
        with self.assertLogs('core.encryption', level='ERROR'), self.assertRaises(push.KeyUnreadable):
            self._run(hour=7)
        self.assertEqual(self.sent(), [])
        self.assertFalse(PushSummarySent._base_manager.exists())
        self.assertEqual(PushSubscription.objects.count(), 1)

    def test_the_summary_comes_at_the_persons_hour(self):
        self._run(hour=7)
        [request] = self.sent()
        self.assertEqual(request['message'], {
            'title': 'Work to do: 1 due today',
            'body': 'Ida',
            'url': '/?notifications=action',
            'tag': 'summary',
            'badge': 0,
        })
        # A newer summary takes the place of one that waits for the phone.
        self.assertEqual(request['headers']['Topic'], 'summary')
        self.assertEqual(request['headers']['TTL'], str(push.TTL_SUMMARY))

    def test_not_before_the_hour_and_not_long_after_it(self):
        self._run(hour=6)
        self._run(hour=10)
        self.post.assert_not_called()

    def test_a_run_that_was_missed_is_made_up_in_the_next_two_hours(self):
        self._run(hour=9)
        self.assertEqual(self.post.call_count, 1)

    def test_one_summary_a_day(self):
        self._run(hour=7)
        self._run(hour=7)
        self._run(hour=8)
        self.assertEqual(self.post.call_count, 1)
        self._run(hour=7, days=1)
        self.assertEqual(self.post.call_count, 2)

    def test_the_person_chooses_the_hour(self):
        PushSettings.objects.create(user=self.groom, summary_hour=18)
        self._run(hour=7)
        self.post.assert_not_called()
        self._run(hour=18)
        self.assertEqual(self.post.call_count, 1)

    def test_no_work_no_summary(self):
        Placement.objects.filter(horse=self.horse).update(expected_departure=None)
        self._run(hour=7)
        self.post.assert_not_called()

    def test_only_on_a_day_with_overdue_work_when_the_person_asks(self):
        PushSettings.objects.create(user=self.groom, only_overdue=True)
        self._run(hour=7)
        self.post.assert_not_called()
        Placement.objects.filter(horse=self.horse).update(
            expected_departure=timezone.localdate() - timedelta(days=2))
        self._run(hour=7, days=1)
        [request] = self.sent()
        self.assertEqual(request['message']['title'], 'Work to do: 1 overdue')

    def test_a_topic_that_is_off_for_the_phone_is_not_counted(self):
        self._topic(self.groom, 'departures', in_app=True, push=False)
        self._run(hour=7)
        self.post.assert_not_called()
        # It is in the app all the same.
        centre.sync_actions(self.groom, force=True)
        self.assertEqual(len(self._of(self.groom, A)), 1)

    def test_work_is_counted_by_kind_and_the_first_three_are_named(self):
        self._device(self.boss, endpoint='https://fcm.googleapis.com/fcm/send/boss')
        PushSubscription.objects.filter(user=self.groom).delete()
        for number in range(4):
            _invoice(self.owner, f'INV-{number}', status=Invoice.Status.OVERDUE,
                     due_date=timezone.localdate() - timedelta(days=10 + number))
        self._run(hour=7)
        [request] = self.sent()
        message = request['message']
        self.assertTrue(message['title'].startswith('Work to do: '))
        self.assertIn('overdue', message['title'])
        self.assertIn('1 due today', message['title'])
        self.assertIn(' more', message['body'])

    def test_a_person_with_no_device_is_not_looked_at(self):
        PushSubscription.objects.all().delete()
        self._run(hour=7)
        self.post.assert_not_called()
        self.assertEqual(PushSettings.objects.count(), 0)

    @override_settings(WEB_PUSH_ENABLED=False)
    def test_turned_off(self):
        self.assertEqual(self._run(hour=7), 'disabled')
        self.post.assert_not_called()

    def test_the_task_is_on_the_hourly_schedule(self):
        from django.conf import settings
        name = 'notifications.tasks.send_push_summaries'
        self.assertIn(name, settings.HOURLY_SCHEDULED_TASKS)
        self.assertIn(name, {entry['task'] for entry in settings.CELERY_BEAT_SCHEDULE.values()})


class SummaryInEachYardTests(PushTestBase):
    """The task runs once for each yard (organisations/background.py).
    Each copy is for the people of its yard, and claims the day for each
    of them in its yard only."""

    _at = SummaryTests._at
    _run = SummaryTests._run

    def setUp(self):
        super().setUp()
        from organisations.models import Organisation

        self.horse = self._arrive()
        Placement.objects.filter(horse=self.horse).update(expected_departure=timezone.localdate())
        self._device(self.groom)

        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')

    def _run_in(self, yard, hour=7):
        from organisations.context import organisation_context

        with organisation_context(yard):
            return self._run(hour=hour)

    def test_another_yard_does_not_take_the_day_of_a_person_who_is_not_its_member(self):
        # Yard B runs first. The groom is not a member of yard B.
        self._run_in(self.yard_b)
        self.post.assert_not_called()
        self.assertFalse(PushSummarySent._base_manager.exists())
        # The groom's own yard still sends the summary.
        self._run_in(self.yard_a)
        self.assertEqual(self.post.call_count, 1)

    def test_a_person_in_two_yards_gets_the_summary_of_each_yard(self):
        from core.models import Horse, Location, Owner, RateType
        from organisations.context import organisation_context
        from organisations.roles import set_role
        from organisations.tests.test_choose_yard import administrator_of

        set_role(self.groom, administrator_of(self.yard_b))
        with organisation_context(self.yard_b):
            horse = Horse.objects.create(name='Bo')
            Placement.objects.create(
                horse=horse, owner=Owner.objects.create(name='Sam Hart'),
                location=Location.objects.create(site='Barton', name='Low Field'),
                rate_type=RateType.objects.create(name='Grass', daily_rate=Decimal('5.00')),
                start_date=timezone.localdate() - timedelta(days=30),
                expected_departure=timezone.localdate(),
            )
        self._run_in(self.yard_a)
        self._run_in(self.yard_b)
        self.assertEqual([request['message']['body'] for request in self.sent()], ['Ida', 'Bo'])
        # One a day in each yard.
        self._run_in(self.yard_a, hour=8)
        self._run_in(self.yard_b, hour=8)
        self.assertEqual(self.post.call_count, 2)

    def test_old_claims_are_purged(self):
        from organisations.context import all_organisations

        self._run_in(self.yard_a)
        self.assertEqual(PushSummarySent._base_manager.count(), 1)
        with all_organisations():
            centre.purge_old(now=timezone.now() + timedelta(days=centre.KEEP_SUMMARY_CLAIM_DAYS + 1))
        self.assertFalse(PushSummarySent._base_manager.exists())


# ── The views ────────────────────────────────────────────────────────────────

class PushViewTests(PushTestBase):

    def setUp(self):
        super().setUp()
        cache.clear()
        self.client.force_login(self.groom)
        self.body = {
            'endpoint': ENDPOINT,
            'expirationTime': None,
            'keys': {'p256dh': push.b64url(_point(self.device_key)), 'auth': push.b64url(self.device_auth)},
        }

    def _post(self, name, data=None, **extra):
        return self.client.post(reverse(name), json.dumps(data if data is not None else self.body),
                                content_type='application/json', **extra)

    def test_signed_out_is_sent_to_sign_in(self):
        self.client.logout()
        for name in ('push_subscribe', 'push_state', 'push_unsubscribe', 'push_test'):
            self.assertEqual(self._post(name).status_code, 302, name)
        self.assertEqual(PushSubscription.objects.count(), 0)

    def test_get_is_refused(self):
        for name in ('push_subscribe', 'push_state', 'push_unsubscribe', 'push_test'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 405, name)

    def test_a_cross_site_post_is_refused(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.groom)
        with self.assertLogs('django.security.csrf', level='WARNING'):
            response = client.post(reverse('push_subscribe'), json.dumps(self.body), content_type='application/json')
        self.assertEqual(response.status_code, 403)
        self.assertEqual(PushSubscription.objects.count(), 0)

    def test_subscribe_keeps_the_device(self):
        response = self._post('push_subscribe', HTTP_USER_AGENT='Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X)')
        self.assertEqual(response.status_code, 200)
        device = PushSubscription.objects.get()
        self.assertEqual((device.user, device.endpoint, device.label), (self.groom, ENDPOINT, 'iPhone'))
        answer = response.json()
        self.assertEqual(answer['id'], device.pk)
        self.assertEqual([d['label'] for d in answer['devices']], ['iPhone'])
        # The answer never holds the address or the keys.
        self.assertNotIn('device-one', response.content.decode())

    def test_subscribe_two_times_is_one_device(self):
        self._post('push_subscribe')
        self._post('push_subscribe')
        self.assertEqual(PushSubscription.objects.count(), 1)

    def test_an_address_that_is_not_a_push_service_is_refused(self):
        self.body['endpoint'] = 'https://example.com/collect'
        response = self._post('push_subscribe')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['ok'])
        self.assertEqual(PushSubscription.objects.count(), 0)

    def test_bad_keys_are_refused(self):
        for keys in ({}, {'p256dh': 'abc', 'auth': 'abc'}, {'p256dh': self.body['keys']['p256dh'], 'auth': 'c2hvcnQ'}):
            self.body['keys'] = keys
            self.assertEqual(self._post('push_subscribe').status_code, 400)
        self.assertEqual(self.client.post(reverse('push_subscribe'), 'not json', content_type='application/json').status_code, 400)
        self.assertEqual(PushSubscription.objects.count(), 0)

    def test_a_shared_phone_belongs_to_the_person_who_turned_it_on_last(self):
        self._device(self.boss)
        self._post('push_subscribe')
        self.assertEqual(PushSubscription.objects.get().user, self.groom)

    def test_state_says_if_this_device_is_known(self):
        self.assertFalse(self._post('push_state').json()['known'])
        self._post('push_subscribe')
        answer = self._post('push_state').json()
        self.assertTrue(answer['known'])
        self.assertEqual(answer['id'], PushSubscription.objects.get().pk)

    def test_state_never_tells_about_another_persons_device(self):
        self._device(self.boss)
        answer = self._post('push_state').json()
        self.assertFalse(answer['known'])
        self.assertEqual(answer['devices'], [])

    def test_unsubscribe_forgets_this_device(self):
        self._post('push_subscribe')
        self.assertEqual(self._post('push_unsubscribe', {'endpoint': ENDPOINT}).json()['devices'], [])
        self.assertEqual(PushSubscription.objects.count(), 0)

    def test_remove_a_device_from_the_list(self):
        self._post('push_subscribe')
        other = self._device(self.groom, endpoint='https://web.push.apple.com/two')
        answer = self._post('push_unsubscribe', {'id': other.pk}).json()
        self.assertEqual(len(answer['devices']), 1)
        self.assertEqual(PushSubscription.objects.get().endpoint, ENDPOINT)

    def test_another_persons_device_cannot_be_removed(self):
        theirs = self._device(self.boss)
        self._post('push_unsubscribe', {'id': theirs.pk})
        self._post('push_unsubscribe', {'endpoint': ENDPOINT})
        self._post('push_unsubscribe', {'id': 'x'})
        self.assertTrue(PushSubscription.objects.filter(pk=theirs.pk).exists())

    def test_the_test_button_sends_to_this_device(self):
        self._post('push_subscribe')
        answer = self._post('push_test', {'endpoint': ENDPOINT}).json()
        self.assertTrue(answer['sent'])
        [request] = self.sent()
        self.assertEqual(request['message']['title'], 'EquiTab test')
        self.assertEqual(request['to'], ENDPOINT)

    def test_the_test_button_waits_between_sends(self):
        self._post('push_subscribe')
        self._post('push_test', {'endpoint': ENDPOINT})
        self.assertEqual(self._post('push_test', {'endpoint': ENDPOINT}).status_code, 429)
        self.assertEqual(self.post.call_count, 1)

    def test_the_test_button_says_when_the_device_is_gone(self):
        self._post('push_subscribe')
        self.post.return_value = Response(410)
        answer = self._post('push_test', {'endpoint': ENDPOINT}).json()
        self.assertEqual((answer['sent'], answer['gone'], answer['devices']), (False, True, []))

    def test_a_test_for_a_device_that_is_not_the_persons_is_refused(self):
        self._device(self.boss)
        self.assertEqual(self._post('push_test', {'endpoint': ENDPOINT}).status_code, 400)
        self.post.assert_not_called()

    def test_ten_devices_and_no_more(self):
        for number in range(10):
            self._device(self.groom, endpoint=f'https://fcm.googleapis.com/fcm/send/n{number}')
        self.assertEqual(self._post('push_subscribe').status_code, 400)
        self.assertEqual(PushSubscription.objects.filter(user=self.groom).count(), 10)

    @override_settings(WEB_PUSH_ENABLED=False)
    def test_turned_off(self):
        self.assertEqual(self._post('push_subscribe').status_code, 404)
        self.assertEqual(self._post('push_test', {'endpoint': ENDPOINT}).status_code, 404)
        self.assertEqual(PushSubscription.objects.count(), 0)

    def test_signing_out_forgets_the_device_of_this_session(self):
        self.groom.set_password('pw-for-test-1')
        self.groom.save()
        self.client.force_login(self.groom)
        self._post('push_subscribe')
        other = self._device(self.groom, endpoint='https://web.push.apple.com/at-home')
        self.client.logout()
        # The phone the person signed out of gets nothing more. Their
        # other device is still on.
        self.assertEqual([d.pk for d in PushSubscription.objects.filter(user=self.groom)], [other.pk])

    def test_signing_out_forgets_a_device_that_an_earlier_sign_in_turned_on(self):
        # The earlier sign-in ended (it was not signed out). The tab of
        # the new sign-in asked about the device, so this sign-in knows it.
        self._post('push_subscribe')
        self.client.cookies.clear()
        self.client.force_login(self.groom)
        self.assertTrue(self._post('push_state').json()['known'])
        self.client.logout()
        self.assertEqual(PushSubscription.objects.filter(user=self.groom).count(), 0)

    def test_the_sign_out_buttons_tell_the_app_which_device_signs_out(self):
        # For a sign-in that did not open the tab: the page sends the
        # device's address before the form goes (static/js/push.js).
        html = self.client.get(reverse('horse_list')).content.decode()
        forms = re.findall(r'<form[^>]*action="/accounts/logout/"[^>]*>', html)
        self.assertEqual(len(forms), 2)
        for form in forms:
            self.assertIn('data-sign-out', form)
            self.assertIn(f'data-forget-url="{reverse("push_unsubscribe")}"', form)


class ProfileTabTests(PushTestBase):

    def _tab(self, user):
        self.client.force_login(user)
        return self.client.get(reverse('profile') + '?tab=notifications',
                               HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')

    def test_the_tab_has_the_three_places_for_each_topic(self):
        response = self._tab(self.groom)
        for name in ('arrivals_in_app', 'arrivals_email', 'arrivals_push', 'departures_push'):
            self.assertContains(response, f'name="{name}"')
        # Work starts on for the phone; an event starts off.
        html = response.content.decode()
        self.assertRegex(html, r'name="departures_push"[^>]* checked')
        self.assertNotRegex(html, r'name="arrivals_push"[^>]* checked')
        # A topic that the role cannot get is not on the form.
        self.assertNotContains(response, 'name="invoice_paid_push"')
        self.assertNotContains(response, 'name="farrier_push"')

    def test_the_tab_has_the_device_part_with_the_public_key(self):
        response = self._tab(self.groom)
        self.assertContains(response, 'x-data="pushDevice"')
        self.assertContains(response, f'data-key="{push.public_key()}"')
        self.assertContains(response, f'data-subscribe-url="{reverse("push_subscribe")}"')
        self.assertContains(response, 'name="summary_hour"')
        self.assertContains(response, 'name="quiet_from"')
        # The private key is nowhere on the page.
        private, _ = push.key_pair()
        raw = private.private_numbers().private_value.to_bytes(32, 'big')
        self.assertNotContains(response, push.b64url(raw))

    def test_the_tab_lists_the_persons_devices_and_no_others(self):
        self._device(self.groom)
        self._device(self.boss, endpoint='https://web.push.apple.com/boss')
        html = self._tab(self.groom).content.decode()
        stored = html.split('<script id="push-devices" type="application/json">')[1].split('</script>')[0]
        self.assertEqual([d['label'] for d in json.loads(stored)], ['Android phone'])
        self.assertNotIn('device-one', html)

    def test_the_tab_shows_the_saved_phone_settings(self):
        PushSettings.objects.create(user=self.groom, summary_hour=18, only_overdue=True, quiet_from=21, quiet_to=6)
        html = self._tab(self.groom).content.decode()
        self.assertRegex(html, r'<option value="18" selected>18:00</option>')
        self.assertRegex(html, r'name="only_overdue"[^>]* checked')

    def test_a_save_from_the_tab(self):
        self.client.force_login(self.groom)
        response = self.client.post(reverse('profile'), {
            'action': 'notifications', 'arrivals_push': 'on', 'summary_hour': '6', 'quiet_from': '22', 'quiet_to': '6',
        }, HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(centre.preferences(self.groom)['arrivals'], {'in_app': False, 'email': False, 'push': True})
        row = PushSettings.objects.get(user=self.groom)
        self.assertEqual((row.summary_hour, row.quiet_from, row.quiet_to), (6, 22, 6))

    @override_settings(WEB_PUSH_ENABLED=False)
    def test_turned_off_there_is_no_phone_part(self):
        response = self._tab(self.groom)
        self.assertContains(response, 'name="arrivals_email"')
        self.assertNotContains(response, 'name="arrivals_push"')
        self.assertNotContains(response, 'pushDevice')
        self.assertNotContains(response, 'name="summary_hour"')
        self.assertEqual(PushKey.objects.count(), 0)

    def test_the_full_page_has_the_tab_too(self):
        self.client.force_login(self.groom)
        response = self.client.get(reverse('profile') + '?tab=notifications')
        self.assertContains(response, 'x-data="pushDevice"')
        self.assertContains(response, 'name="arrivals_push"')


class WorkerTests(TestCase):

    def test_the_worker_shows_notifications_and_opens_the_link(self):
        script = self.client.get('/sw.js').content.decode()
        self.assertIn("addEventListener('push'", script)
        self.assertIn("addEventListener('notificationclick'", script)
        self.assertIn('"icon": "/static/icons/icon-192.png"', script)

    def test_the_script_for_the_tab_is_in_the_bundle(self):
        from django.conf import settings
        listed = (settings.BASE_DIR / 'static' / 'js' / 'bundle.txt').read_text().split()
        self.assertIn('js/push.js', listed)
        # push.js asks app_install.js what the device is.
        self.assertLess(listed.index('js/app_install.js'), listed.index('js/push.js'))
        self.assertLess(listed.index('js/push.js'), listed.index('js/alpine.min.js'))
