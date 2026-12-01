"""The notification bell on a phone: its spoken name has the count it shows.

Pre-launch review, accessibility (WCAG 2.5.3, label in name): the bell had
``aria-label="Notifications"`` while it showed "11". A person who speaks
to the phone, or listens to it, did not get the number. The name is now
the words in the button, with the badge in it.
"""

import re

from django.test import TestCase
from django.urls import reverse

from core.roles_testutils import make_admin
from notifications.models import Notification


class BellSpokenNameTests(TestCase):
    def setUp(self):
        self.user = make_admin()
        self.client.force_login(self.user)

    def bell(self):
        body = self.client.get(reverse('dashboard')).content.decode()
        return re.search(r'<button[^>]*class="phone-bell".*?</button>', body, re.S).group(0)

    def test_the_bell_has_no_fixed_label(self):
        bell = self.bell()
        self.assertNotIn('aria-label', bell)
        # The name is read from the button: the word, then the badge.
        self.assertLess(bell.index('<span class="sr-only">Notifications</span>'), bell.index('id="notif-count-phone"'))
        self.assertIn('aria-hidden="true"', bell)      # the icon says nothing

    def test_the_badge_says_unread_after_the_number(self):
        for i in range(3):
            Notification.objects.create(
                recipient=self.user, category=Notification.Category.MOVEMENT, kind='x', title=f'Note {i}', dedupe_key=f'k{i}',
            )
        body = self.client.get(reverse('notification_badge')).content.decode()
        for badge in ('notif-count-side', 'notif-count-phone'):
            with self.subTest(badge=badge):
                span = re.search(rf'<span id="{badge}"[^>]*>(.*?)</span></span>', body, re.S).group(1)
                self.assertEqual(span, '3<span class="sr-only"> unread')

    def test_with_nothing_unread_the_badge_is_hidden(self):
        body = self.client.get(reverse('notification_badge')).content.decode()
        self.assertRegex(body, r'id="notif-count-phone"[^>]*class="[^"]*\bhidden\b')
