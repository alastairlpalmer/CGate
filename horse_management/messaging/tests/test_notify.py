"""Notifications of the app in a person's Telegram chat (messaging/notify.py)."""

from datetime import datetime, timedelta
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Placement
from messaging import notify, telegram
from messaging.models import ChatLink, Platform
from notifications import centre
from notifications.models import Notification, PushSettings
from notifications.test_push import PushTestBase

ON = {
    'TELEGRAM_BOT_TOKEN': '123:test-token',
    'TELEGRAM_BOT_USERNAME': 'cgate_test_bot',
    'TELEGRAM_WEBHOOK_SECRET': 'hook-secret',
    'SITE_URL': 'https://yard.example',
}


@override_settings(**ON)
class NotifyCase(PushTestBase):

    def setUp(self):
        super().setUp()
        self.link = ChatLink.objects.create(
            user=self.groom, platform=Platform.TELEGRAM, external_id='777', notify=True)
        self.calls = []
        patcher = patch.object(telegram, 'call', side_effect=self.fake_call)
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake_call(self, method, payload=None):
        self.calls.append((method, payload or {}))
        return {'message_id': 1}

    def chats(self):
        return [payload for name, payload in self.calls if name == 'sendMessage']

    def _arrived(self, name='Ida', **extra):
        with self.captureOnCommitCallbacks(execute=True):
            centre.horses_moved('arrived', [self._arrive(name)], location=self.field, **extra)


class EventTests(NotifyCase):

    def test_an_event_goes_to_the_chat_of_a_person_who_asked(self):
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        [chat] = self.chats()
        self.assertEqual(chat['chat_id'], '777')
        self.assertTrue(chat['text'].startswith('Ida arrived\n'))
        note = Notification.objects.get(recipient=self.groom)
        self.assertEqual(chat['reply_markup']['inline_keyboard'], [[{
            'text': 'Open in EquiTab',
            'url': 'https://yard.example' + reverse('notification_open', args=[note.pk]),
        }]])
        # No phone: no request to a push service.
        self.post.assert_not_called()

    def test_a_phone_and_the_chat_get_it_both(self):
        self._device(self.groom)
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(len(self.sent()), 1)
        self.assertEqual(len(self.chats()), 1)

    def test_events_are_off_until_the_person_asks_for_the_topic(self):
        self._arrived()
        self.assertEqual(self.chats(), [])

    def test_nothing_while_the_switch_of_the_chat_is_off(self):
        ChatLink.objects.update(notify=False)
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(self.chats(), [])

    def test_the_person_who_did_it_gets_nothing(self):
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived(actor=self.groom)
        self.assertEqual(self.chats(), [])

    def test_nothing_in_the_quiet_hours(self):
        hour = timezone.localtime().hour
        PushSettings.objects.create(user=self.groom, quiet_from=hour, quiet_to=(hour + 1) % 24)
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(self.chats(), [])

    def test_a_person_with_no_link_gets_nothing(self):
        self._topic(self.boss, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(self.chats(), [])

    @override_settings(TELEGRAM_BOT_TOKEN='')
    def test_nothing_while_telegram_is_off(self):
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(self.chats(), [])
        self.assertFalse(notify.wants(self.groom))

    @override_settings(WEB_PUSH_ENABLED=False)
    def test_the_chat_works_with_web_push_off(self):
        self._topic(self.groom, 'arrivals', push=True)
        self._arrived()
        self.assertEqual(len(self.chats()), 1)

    @override_settings(SITE_URL='http://localhost:8000')
    def test_no_button_without_an_https_address(self):
        self.assertTrue(notify.send_to_user(self.groom, {'title': 'Hello', 'body': 'World', 'url': '/'}))
        [chat] = self.chats()
        self.assertEqual(chat['text'], 'Hello\nWorld')
        self.assertEqual(chat['reply_markup'], {'inline_keyboard': []})

    def test_a_refusal_by_telegram_is_not_an_error(self):
        with patch.object(telegram, 'call', return_value=None):
            self.assertFalse(notify.send_to_user(self.groom, {'title': 'Hello'}))


class SummaryTests(NotifyCase):

    def setUp(self):
        super().setUp()
        horse = self._arrive()
        Placement.objects.filter(horse=horse).update(expected_departure=timezone.localdate())

    def _run(self, hour=7, days=0):
        from notifications.tasks import send_push_summaries

        day = timezone.localdate() + timedelta(days=days)
        return send_push_summaries(now=timezone.make_aware(datetime(day.year, day.month, day.day, hour, 35)))

    def test_the_summary_comes_to_the_chat_at_the_persons_hour(self):
        self._run(hour=6)
        self.assertEqual(self.chats(), [])
        self._run(hour=7)
        [chat] = self.chats()
        self.assertEqual(chat['text'], 'Work to do: 1 due today\nIda')
        self.assertEqual(
            chat['reply_markup']['inline_keyboard'][0][0]['url'], 'https://yard.example/?notifications=action')
        self.post.assert_not_called()

    def test_one_summary_a_day(self):
        self._run(hour=7)
        self._run(hour=8)
        self.assertEqual(len(self.chats()), 1)
        self._run(hour=7, days=1)
        self.assertEqual(len(self.chats()), 2)

    def test_no_summary_while_the_switch_is_off(self):
        ChatLink.objects.update(notify=False)
        self._run(hour=7)
        self.assertEqual(self.chats(), [])


class SwitchTests(NotifyCase):

    def test_the_account_page_turns_it_on_and_off(self):
        ChatLink.objects.update(notify=False)
        self.client.force_login(self.groom)
        page = reverse('telegram_account')
        self.assertContains(self.client.get(page), 'Notifications in Telegram: off.')
        self.client.post(page, {'action': 'notify_on'})
        self.link.refresh_from_db()
        self.assertTrue(self.link.notify)
        self.assertContains(self.client.get(page), 'Notifications in Telegram: on.')
        self.client.post(page, {'action': 'notify_off'})
        self.link.refresh_from_db()
        self.assertFalse(self.link.notify)

    def test_a_person_changes_only_their_own_link(self):
        self.client.force_login(self.boss)
        self.client.post(reverse('telegram_account'), {'action': 'notify_off'})
        self.link.refresh_from_db()
        self.assertTrue(self.link.notify)
