"""Support login: EquiTab staff open a yard to help it (organisations/support.py)."""

from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core import audit
from core.features import LEVEL_FULL, LEVEL_HIDDEN, LEVEL_VIEW
from core.models import AuditEvent, Owner
from core.permissions import access_map
from organisations import support
from organisations.context import organisation_context
from organisations.models import Membership
from organisations.new_yard import create_yard

User = get_user_model()


class SupportLoginTests(TestCase):

    def setUp(self):
        self.yard, self.boss, _made = create_yard('Hill Farm', administrator_email='boss@hillfarm.example')
        with organisation_context(self.yard):
            Owner.objects.create(name='Bea of Hill Farm')
        self.staff = User.objects.create_superuser('staff', 'staff@cgate.example', 'pw')
        Membership.objects.filter(user=self.staff).delete()  # EquiTab staff: in no yard
        self.client.force_login(self.staff)

    def start(self, **data):
        values = {'organisation': self.yard.pk, 'reason': 'The yard asked for help with invoices.', 'minutes': 30}
        values.update(data)
        return self.client.post(reverse('support_start'), values)

    def sees_bea(self):
        response = self.client.get(reverse('owner_list'))
        return 'Bea of Hill Farm' in response.content.decode()

    def events(self, action):
        with organisation_context(self.yard):
            return list(audit.yard_events().filter(action=action))

    def test_the_page_is_for_cgate_staff_only(self):
        self.assertEqual(self.client.get(reverse('support_page')).status_code, 200)
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(reverse('support_page')).status_code, 404)
        self.assertEqual(self.start().status_code, 404)

    def test_support_sees_the_yard_with_a_banner(self):
        self.start()
        response = self.client.get(reverse('owner_list'))
        self.assertContains(response, 'Bea of Hill Farm')
        self.assertContains(response, 'data-testid="support-banner"')
        self.assertContains(response, 'The yard asked for help with invoices.')

    def test_the_yard_sees_it_in_its_audit_log(self):
        self.start()
        started = self.events(AuditEvent.Action.SUPPORT_STARTED)
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0].actor, self.staff)
        self.assertIn('The yard asked for help with invoices.', started[0].detail)
        self.client.post(reverse('support_end'))
        self.assertEqual(len(self.events(AuditEvent.Action.SUPPORT_ENDED)), 1)
        self.assertFalse(self.sees_bea())

    def test_a_reason_is_needed(self):
        self.start(reason='help')
        self.assertNotIn(support.SESSION_KEY, self.client.session)
        self.assertEqual(self.events(AuditEvent.Action.SUPPORT_STARTED), [])

    def test_it_lasts_at_most_60_minutes(self):
        self.start(minutes=600)
        until = self.client.session[support.SESSION_KEY]['until']
        self.assertLessEqual(
            timezone.datetime.fromisoformat(until), timezone.now() + timedelta(minutes=60, seconds=5),
        )

    def test_it_ends_when_the_time_runs_out(self):
        self.start(minutes=5)
        later = timezone.now() + timedelta(minutes=6)
        with patch('organisations.support.timezone.now', return_value=later):
            self.assertFalse(self.sees_bea())
        ended = self.events(AuditEvent.Action.SUPPORT_ENDED)
        self.assertEqual([event.detail for event in ended], ['The time ran out.'])

    def test_money_records_are_view_only(self):
        levels = support.support_access()
        self.assertEqual(levels['horses'], LEVEL_FULL)
        self.assertEqual(levels['invoices'], LEVEL_VIEW)
        self.assertEqual(levels['xero'], LEVEL_VIEW)
        self.assertEqual(levels['finances'], LEVEL_HIDDEN)
        self.start()
        response = self.client.get(reverse('owner_list'))
        with organisation_context(self.yard):
            self.assertEqual(access_map(response.wsgi_request.user)['invoices'], LEVEL_VIEW)

    def test_a_person_who_is_not_staff_any_more_loses_it(self):
        self.start()
        User.objects.filter(pk=self.staff.pk).update(is_superuser=False)
        self.assertFalse(self.sees_bea())
        self.assertNotIn(support.SESSION_KEY, self.client.session)
