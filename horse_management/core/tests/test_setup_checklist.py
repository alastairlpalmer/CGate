"""The setup checklist of a new yard, on the dashboard (core/setup_checklist.py)."""

from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from core.models import BusinessSettings, Owner, RateType
from core.roles_testutils import make_viewer
from organisations.context import organisation_context
from organisations.models import Organisation
from organisations.new_yard import create_yard


class SetupChecklistTests(TestCase):

    def setUp(self):
        self.yard, self.boss, _made = create_yard('Hill Farm', administrator_email='boss@hillfarm.example')
        self.boss.set_password('pw')
        self.boss.save()
        self.client.force_login(self.boss)

    def dashboard(self):
        return self.client.get(reverse('dashboard'))

    def test_a_new_yard_s_administrator_sees_it(self):
        response = self.dashboard()
        self.assertContains(response, 'data-testid="setup-checklist"')
        steps = {step['key']: step['done'] for step in response.context['setup_steps']}
        self.assertEqual(set(steps), {
            'business', 'locations', 'rates', 'owners', 'horses', 'placements', 'xero', 'staff',
        })
        self.assertFalse(any(steps.values()))

    def test_a_step_is_done_when_the_yard_has_the_rows(self):
        with organisation_context(self.yard):
            Owner.objects.create(name='Bea')
            RateType.objects.create(name='Grass', daily_rate=Decimal('6.00'), applies_to='field')
        steps = {step['key']: step['done'] for step in self.dashboard().context['setup_steps']}
        self.assertTrue(steps['owners'])
        self.assertTrue(steps['rates'])
        self.assertFalse(steps['horses'])

    def test_an_active_yard_does_not_see_it(self):
        Organisation.objects.filter(pk=self.yard.pk).update(status=Organisation.Status.ACTIVE)
        self.assertNotContains(self.dashboard(), 'data-testid="setup-checklist"')

    def test_a_person_without_settings_access_does_not_see_it(self):
        with organisation_context(self.yard):
            viewer = make_viewer('viewer')
        self.client.force_login(viewer)
        response = self.dashboard()
        self.assertIsNone(response.context.get('setup_steps') if response.context else None)

    def test_the_administrator_can_hide_it(self):
        response = self.client.post(reverse('setup_checklist_hide'))
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        with organisation_context(self.yard):
            self.assertTrue(BusinessSettings.get_settings().setup_checklist_hidden)
        self.assertNotContains(self.dashboard(), 'data-testid="setup-checklist"')
