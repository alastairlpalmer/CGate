"""The Telegram layer: the webhook, the updates, and the account page.

No test calls Telegram: ``telegram.call`` and ``telegram.fetch_file`` are
replaced.
"""

import io
import json
import shutil
import tempfile
from unittest.mock import patch

import requests
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core.models import Horse, HorseNote, HorsePhoto
from core.roles_testutils import make_admin, make_user_with_access
from messaging import capture, telegram
from messaging.models import ChatLink, LinkCode, Platform

MEDIA = tempfile.mkdtemp(prefix='messaging-telegram-')
ON = {
    'TELEGRAM_BOT_TOKEN': '123:test-token',
    'TELEGRAM_BOT_USERNAME': 'cgate_test_bot',
    'TELEGRAM_WEBHOOK_SECRET': 'hook-secret',
    'MEDIA_ROOT': MEDIA,
}
SAM = {'id': 501, 'first_name': 'Sam', 'last_name': 'Reed', 'username': 'samreed'}


def jpeg():
    data = io.BytesIO()
    Image.new('RGB', (40, 30), 'brown').save(data, 'JPEG')
    return data.getvalue()


def message(text=None, sender=SAM, chat_type='private', message_id=1, **more):
    body = {
        'message_id': message_id, 'from': sender,
        'chat': {'id': sender['id'] if chat_type == 'private' else -900, 'type': chat_type},
    }
    if text is not None:
        body['text'] = text
    body.update(more)
    return {'update_id': message_id, 'message': body}


def button(data, sender=SAM, message_id=50, chat_id=None):
    return {'update_id': 99, 'callback_query': {
        'id': 'q1', 'from': sender, 'data': data,
        'message': {'message_id': message_id, 'chat': {'id': chat_id or sender['id'], 'type': 'private'}},
    }}


@override_settings(**ON)
class TelegramCase(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.user = make_admin('sam', first_name='Sam')
        self.link = ChatLink.objects.create(user=self.user, platform=Platform.TELEGRAM, external_id='501')
        self.bella = Horse.objects.create(name='Bella')
        self.calls = []
        patcher = patch.object(telegram, 'call', side_effect=self.fake_call)
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake_call(self, method, payload=None):
        self.calls.append((method, payload or {}))
        return True

    def post(self, update, secret='hook-secret'):
        headers = {'X-Telegram-Bot-Api-Secret-Token': secret} if secret is not None else {}
        return self.client.post(
            reverse('telegram_webhook'), data=json.dumps(update), content_type='application/json', headers=headers,
        )

    def sent(self, method='sendMessage'):
        return [payload for name, payload in self.calls if name == method]

    def last_buttons(self, method='sendMessage'):
        rows = self.sent(method)[-1]['reply_markup']['inline_keyboard']
        return {b['text']: b['callback_data'] for row in rows for b in row}


class WebhookTests(TelegramCase):

    def test_wrong_or_no_secret_is_refused(self):
        for secret in ('wrong', '', None, 'hook-secrét'):
            self.assertEqual(self.post(message('hello'), secret=secret).status_code, 403)
        self.assertEqual(self.calls, [])

    def test_get_is_refused(self):
        self.assertEqual(self.client.get(reverse('telegram_webhook')).status_code, 405)

    @override_settings(TELEGRAM_BOT_TOKEN='')
    def test_404_while_off(self):
        self.assertEqual(self.post(message('hello')).status_code, 404)

    def test_bad_json(self):
        response = self.client.post(
            reverse('telegram_webhook'), data='{', content_type='application/json',
            headers={'X-Telegram-Bot-Api-Secret-Token': 'hook-secret'},
        )
        self.assertEqual(response.status_code, 400)

    def test_an_update_of_a_strange_shape_is_200(self):
        for update in ([], 'x', {}, {'message': 'x'}, {'message': {}}, {'callback_query': {}},
                       {'message': {'chat': {'id': 1}, 'from': {'id': 1}, 'photo': 'x'}},
                       {'edited_message': {'text': 'x'}}):
            self.assertEqual(self.post(update).status_code, 200)

    def test_an_error_in_the_code_is_200(self):
        with patch.object(telegram, 'handle_update', side_effect=RuntimeError('boom')), self.assertLogs('messaging.views', 'ERROR'):
            self.assertEqual(self.post(message('hello')).status_code, 200)

    def test_no_csrf_token_is_needed(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            reverse('telegram_webhook'), data=json.dumps(message('/help')), content_type='application/json',
            headers={'X-Telegram-Bot-Api-Secret-Token': 'hook-secret'},
        )
        self.assertEqual(response.status_code, 200)


class MessageTests(TelegramCase):

    def test_a_person_with_no_link_gets_the_steps_and_nothing_is_saved(self):
        stranger = {'id': 777, 'first_name': 'X'}
        self.post(message('Bella is lame', sender=stranger))
        self.post(message(sender=stranger, photo=[{'file_id': 'a'}]))
        self.post(button('c:1:u', sender=stranger))
        self.assertEqual([p['text'] for p in self.sent()], [capture.NOT_LINKED] * 2)
        self.assertEqual(len(self.sent('answerCallbackQuery')), 1)
        self.assertFalse(HorseNote.objects.exists())

    def test_start_with_a_code_links_the_account(self):
        user = make_admin('jo', first_name='Jo')
        code = LinkCode.issue(user, Platform.TELEGRAM)
        self.post(message(f'/start {code}', sender={'id': 900, 'first_name': 'Jo', 'username': 'jo9'}))
        link = ChatLink.objects.get(external_id='900')
        self.assertEqual((link.user, link.display_name), (user, 'Jo (@jo9)'))
        self.assertIn('Linked. You are Jo in EquiTab.', self.sent()[-1]['text'])

    def test_photo_from_message_to_saved_record(self):
        self.post(message(photo=[{'file_id': 'small'}, {'file_id': 'large'}], caption='bella today'))
        self.assertEqual(self.sent()[-1]['chat_id'], 501)
        buttons = self.last_buttons()
        self.assertEqual(list(buttons), ['Bella', 'Cancel'])

        self.post(button(buttons['Bella']))
        edit = self.sent('editMessageText')[-1]
        self.assertEqual((edit['chat_id'], edit['message_id']), (501, 50))
        with patch.object(telegram, 'fetch_file', return_value=(jpeg(), 'file_1.jpg')) as fetch:
            self.post(button(self.last_buttons('editMessageText')['Condition']))
        fetch.assert_called_once_with('large')
        photo = HorsePhoto.objects.get()
        self.assertEqual((photo.horse, photo.uploaded_by, photo.caption), (self.bella, self.user, 'bella today'))
        self.assertEqual(self.sent('editMessageText')[-1]['text'], 'Saved: Condition photo of Bella.')

        self.post(button(self.last_buttons('editMessageText')['Undo']))
        self.assertFalse(HorsePhoto.objects.exists())

    def test_a_photo_sent_as_a_file(self):
        self.post(message(document={'file_id': 'doc', 'mime_type': 'image/heic'}))
        self.assertIn('Which horse is this photo for?', self.sent()[-1]['text'])
        # A PDF is a document of a horse (messaging/tests/test_commands.py).
        self.post(message(document={'file_id': 'doc', 'mime_type': 'application/pdf', 'file_name': 'cover.pdf'},
                          message_id=2))
        self.assertIn('Which horse is this document for?', self.sent()[-1]['text'])
        # A file of a type that EquiTab does not take.
        self.post(message(document={'file_id': 'doc', 'mime_type': 'application/zip', 'file_name': 'a.zip'},
                          message_id=3))
        self.assertIn('PDF or a Word file', self.sent()[-1]['text'])

    def test_note_from_message_to_saved_record(self):
        self.post(message('Bella worked well.'))
        self.post(button(self.last_buttons()['Bella']))
        self.assertEqual(HorseNote.objects.get().created_by, self.user)

    def test_a_change_from_the_chat_is_made_by_the_linked_person(self):
        """The mover does not get the notification of their own move, the
        same as in the app. A different person gets it."""
        from datetime import timedelta

        from django.utils import timezone

        from core.models import Location, Owner, Placement, RateType
        from notifications.models import Notification, NotificationTopicPreference
        low = Location.objects.create(name='Low Field', site='Home')
        Location.objects.create(name='Top Field', site='Home')
        Placement.objects.create(
            horse=self.bella, owner=Owner.objects.create(name='Pat Lane'), location=low,
            rate_type=RateType.objects.create(name='Grass', daily_rate='10.00'),
            start_date=timezone.localdate() - timedelta(days=30))
        boss = make_admin('boss')
        for person in (self.user, boss):
            NotificationTopicPreference.objects.create(user=person, topic='moves', in_app=True)
        self.post(message('move bella to top field'))
        with self.captureOnCommitCallbacks(execute=True):
            self.post(button(self.last_buttons()['Save']))
        self.assertIn('Saved: Bella moved to Top Field.', self.sent('editMessageText')[-1]['text'])
        self.assertEqual([n.recipient for n in Notification.objects.all()], [boss])

    def test_the_same_update_two_times(self):
        self.post(message('Bella worked well.'))
        self.post(message('Bella worked well.'))
        self.assertEqual(len(self.sent()), 1)

    def test_voice_and_video_are_not_supported(self):
        self.post(message(voice={'file_id': 'v'}))
        self.assertEqual(self.sent()[-1]['text'], telegram.UNSUPPORTED)

    def test_a_group_is_ignored(self):
        self.post(message('Bella is lame', chat_type='group'))
        self.assertEqual(self.calls, [])
        self.post(message('/help', chat_type='group'))
        self.assertEqual(self.sent()[-1]['text'], telegram.GROUP)
        self.assertFalse(HorseNote.objects.exists())

    def test_a_button_in_a_group_does_nothing(self):
        self.post(message('Bella worked well.'))
        data = self.last_buttons()['Bella']
        self.post(button(data, chat_id=-900))
        self.assertFalse(HorseNote.objects.exists())

    def test_a_notice_does_not_change_the_message(self):
        self.post(button('c:99999:u'))
        answer = self.sent('answerCallbackQuery')[-1]
        self.assertEqual((answer['text'], answer['show_alert']), (capture.GONE, True))
        self.assertEqual(self.sent('editMessageText'), [])

    def test_stop_removes_the_link(self):
        self.post(message('/stop'))
        self.assertFalse(ChatLink.objects.exists())

    def test_a_paused_yard_saves_nothing_but_stop_still_works(self):
        from organisations.models import Organisation

        Organisation.objects.filter(pk=self.link.organisation_id).update(status=Organisation.Status.SUSPENDED)
        self.post(message('Bella worked well.'))
        self.assertEqual(self.sent()[-1]['text'], capture.PAUSED)
        self.post(button('c:1:u'))
        self.assertEqual(self.sent('answerCallbackQuery')[-1]['text'], capture.PAUSED)
        self.assertFalse(HorseNote.objects.exists())
        self.post(message('/stop', message_id=3))
        self.assertFalse(ChatLink.objects.exists())

    def test_cancel_command(self):
        self.post(message(photo=[{'file_id': 'a'}]))
        self.post(message('/cancel', message_id=2))
        self.assertEqual(self.sent()[-1]['text'], 'Cancelled. Nothing is saved.')

    def test_too_many_messages_are_ignored(self):
        with patch.object(telegram, 'MESSAGES_A_MINUTE', 2):
            for number in range(4):
                self.post(message('/help', message_id=number))
        self.assertEqual(len(self.sent()), 2)


@override_settings(**ON)
class ApiTests(TestCase):
    """``call`` and ``fetch_file`` with ``requests`` replaced."""

    class Answer:
        def __init__(self, body=None, chunks=(), status=200):
            self.body, self.chunks, self.status_code = body, chunks, status

        def json(self):
            if self.body is None:
                raise ValueError
            return self.body

        def raise_for_status(self):
            if self.status_code >= 400:
                raise requests.HTTPError('https://api.telegram.org/file/bot123:test-token/x')

        def iter_content(self, size):
            return iter(self.chunks)

    def test_an_error_is_logged_with_no_token(self):
        error = requests.ConnectionError('https://api.telegram.org/bot123:test-token/sendMessage failed')
        with patch('requests.post', side_effect=error), self.assertLogs('messaging.telegram', 'WARNING') as logs:
            self.assertIsNone(telegram.call('sendMessage', {'chat_id': 1}))
        self.assertNotIn('test-token', ' '.join(logs.output))

    def test_a_refusal_gives_none(self):
        answer = self.Answer({'ok': False, 'description': 'Bad Request'})
        with patch('requests.post', return_value=answer), self.assertLogs('messaging.telegram', 'WARNING'):
            self.assertIsNone(telegram.call('sendMessage'))

    def test_fetch_file(self):
        info = self.Answer({'ok': True, 'result': {'file_path': 'photos/file_7.jpg', 'file_size': 4}})
        with patch('requests.post', return_value=info), \
                patch('requests.get', return_value=self.Answer(chunks=[b'ab', b'cd'])) as get:
            self.assertEqual(telegram.fetch_file('f'), (b'abcd', 'file_7.jpg'))
        self.assertEqual(get.call_args.args[0], 'https://api.telegram.org/file/bot123:test-token/photos/file_7.jpg')

    def test_fetch_file_refuses_a_large_file(self):
        info = self.Answer({'ok': True, 'result': {'file_path': 'p/x.jpg', 'file_size': telegram.MAX_FILE_BYTES + 1}})
        with patch('requests.post', return_value=info), self.assertRaises(capture.FetchError):
            telegram.fetch_file('f')
        # Telegram gave no size, or a wrong one: the bytes are counted.
        info = self.Answer({'ok': True, 'result': {'file_path': 'p/x.jpg'}})
        with patch('requests.post', return_value=info), patch.object(telegram, 'MAX_FILE_BYTES', 3), \
                patch('requests.get', return_value=self.Answer(chunks=[b'ab', b'cd'])), \
                self.assertRaises(capture.FetchError):
            telegram.fetch_file('f')

    def test_fetch_file_download_error_has_no_token(self):
        info = self.Answer({'ok': True, 'result': {'file_path': 'p/x.jpg'}})
        with patch('requests.post', return_value=info), patch('requests.get', return_value=self.Answer(status=404)), \
                self.assertLogs('messaging.telegram', 'WARNING') as logs, self.assertRaises(capture.FetchError) as raised:
            telegram.fetch_file('f')
        self.assertNotIn('test-token', ' '.join(logs.output) + str(raised.exception))
        self.assertIsNone(raised.exception.__cause__)


@override_settings(**ON)
class AccountPageTests(TestCase):

    def setUp(self):
        self.user = make_admin('sam')
        self.client.force_login(self.user)
        self.url = reverse('telegram_account')
        # An administrator's page asks Telegram for the state of the bot.
        patcher = patch.object(telegram, 'call', return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_sign_in_is_needed(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)

    @override_settings(TELEGRAM_WEBHOOK_SECRET='')
    def test_404_while_off(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertNotContains(self.client.get(reverse('profile')), 'Set up Telegram')

    def test_the_profile_has_the_link(self):
        self.assertContains(self.client.get(reverse('profile')), 'Set up Telegram')

    def test_get_a_link(self):
        self.assertContains(self.client.get(self.url), 'Not linked.')
        response = self.client.post(self.url, {'action': 'code'})
        code = response.context['start_command'].split(' ')[1]
        self.assertContains(response, f'https://t.me/cgate_test_bot?start={code}')
        self.assertEqual(response.context['open_url'], f'https://t.me/cgate_test_bot?start={code}')
        # The code works, and the table does not hold it.
        self.assertFalse(LinkCode.objects.filter(code_hash=code).exists())
        capture.link_account(Platform.TELEGRAM, 501, 'Sam', code)
        self.assertContains(self.client.get(self.url), 'Linked.')

    def test_a_person_of_two_yards_sees_which_yard_has_the_link(self):
        from organisations.context import organisation_context
        from organisations.middleware import SESSION_KEY
        from organisations.models import Organisation
        from organisations.roles import set_role
        from organisations.tests.test_choose_yard import administrator_of

        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Barton Yard', slug='barton')
        set_role(self.user, administrator_of(yard_b))
        with organisation_context(yard_a):
            ChatLink.objects.create(user=self.user, platform=Platform.TELEGRAM, external_id='501')
        self.assertContains(self.client.get(self.url), f'Photos and notes go to {yard_a.name}.')
        session = self.client.session
        session[SESSION_KEY] = yard_b.pk
        session.save()
        response = self.client.get(self.url)
        self.assertContains(response, f'Linked to {yard_a.name}.')
        self.assertNotContains(response, 'Not linked.')

    def test_unlink_only_your_own(self):
        other = ChatLink.objects.create(user=make_admin('jo'), platform=Platform.TELEGRAM, external_id='900')
        ChatLink.objects.create(user=self.user, platform=Platform.TELEGRAM, external_id='501')
        self.client.post(self.url, {'action': 'unlink'})
        self.assertEqual(list(ChatLink.objects.all()), [other])


@override_settings(**ON)
class ConnectTests(TestCase):
    """An administrator connects the bot to the app from the page."""

    URL = 'https://testserver/messaging/telegram/webhook/'

    def setUp(self):
        self.url = reverse('telegram_account')
        self.calls = []
        self.hook = ''
        patcher = patch.object(telegram, 'call', side_effect=self.fake_call)
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake_call(self, method, payload=None):
        self.calls.append((method, payload))
        if method == 'getWebhookInfo':
            return {'url': self.hook}
        if method == 'getMe':
            return {'username': 'cgate_test_bot'}
        if method == 'setWebhook':
            self.hook = payload['url']
        return True

    def test_an_administrator_connects_the_bot(self):
        self.client.force_login(make_admin('sam'))
        response = self.client.get(self.url, secure=True)
        self.assertContains(response, 'Not connected.')
        self.client.post(self.url, {'action': 'connect'}, secure=True)
        payload = dict(self.calls)['setWebhook']
        self.assertEqual((payload['url'], payload['secret_token']), (self.URL, 'hook-secret'))
        response = self.client.get(self.url, secure=True)
        self.assertContains(response, 'Connected.')
        self.assertNotContains(response, 'Connect the bot')
        self.assertNotContains(response, 'hook-secret')

    def test_a_person_with_no_settings_access_cannot(self):
        self.client.force_login(make_user_with_access('groom', horses='full'))
        self.assertNotContains(self.client.get(self.url, secure=True), 'Connection to the bot')
        self.client.post(self.url, {'action': 'connect'}, secure=True)
        self.assertEqual(self.calls, [])

    def test_a_wrong_bot_name_is_reported(self):
        self.client.force_login(make_admin('sam'))
        with override_settings(TELEGRAM_BOT_USERNAME='other_bot'):
            response = self.client.post(self.url, {'action': 'connect'}, secure=True, follow=True)
        self.assertContains(response, 'TELEGRAM_BOT_USERNAME must be cgate_test_bot')
        self.assertNotIn('setWebhook', dict(self.calls))

    def test_http_is_refused(self):
        self.assertIn('https://', telegram.set_webhook('http://yard.example/x'))
        self.assertEqual(self.calls, [])

    def test_telegram_does_not_answer(self):
        self.client.force_login(make_admin('sam'))
        with patch.object(telegram, 'call', return_value=None):
            self.assertContains(self.client.get(self.url, secure=True), 'Telegram did not answer.')


@override_settings(**ON, SITE_URL='https://yard.example')
class CommandTests(TestCase):

    def test_set(self):
        calls = []

        def fake(method, payload=None):
            calls.append((method, payload))
            return {'username': 'Cgate_Test_Bot'} if method == 'getMe' else True

        with patch.object(telegram, 'call', side_effect=fake):
            call_command('telegram_webhook', 'set', stdout=io.StringIO())
        payload = dict(calls)['setWebhook']
        self.assertEqual(payload['url'], 'https://yard.example/messaging/telegram/webhook/')
        self.assertEqual(payload['secret_token'], 'hook-secret')
        self.assertEqual(payload['allowed_updates'], ['message', 'callback_query'])

    def test_set_refuses_the_wrong_bot_name(self):
        with patch.object(telegram, 'call', return_value={'username': 'other_bot'}), self.assertRaises(CommandError):
            call_command('telegram_webhook', 'set', stdout=io.StringIO())

    @override_settings(TELEGRAM_BOT_TOKEN='')
    def test_needs_the_variables(self):
        with self.assertRaises(CommandError):
            call_command('telegram_webhook', 'info', stdout=io.StringIO())
