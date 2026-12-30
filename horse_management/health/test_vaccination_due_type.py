"""The vaccine that is due, from the "Record vaccination" link to the message.

From the nightly journey check of 30 December 2026: "Record vaccination" on
a tetanus that was overdue opened the form at flu. A person who saved it
made a flu record, and the tetanus stayed overdue. The message after the
save did not name the vaccine.
"""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse
from core.roles_testutils import make_admin
from health.models import Vaccination, VaccinationType, VetVisit
from health.views import health_tab_url


class DueVaccinationTypeTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        self.today = timezone.localdate()
        self.horse = Horse.objects.create(name='Otis')
        self.flu = VaccinationType.objects.create(name='Flu', interval_months=12)
        self.tetanus = VaccinationType.objects.create(name='Tetanus', interval_months=24)
        self.old = Vaccination.objects.create(
            horse=self.horse, vaccination_type=self.tetanus,
            date_given=self.today - timedelta(days=740), next_due_date=self.today - timedelta(days=10),
        )
        self.url = f"{reverse('vaccination_create')}?horse={self.horse.pk}&vaccination_type={self.tetanus.pk}"

    def starts_with(self, url):
        return self.client.get(url).context['form']['vaccination_type'].value()

    def test_each_link_on_a_due_vaccination_names_its_type(self):
        link = self.url.replace('&', '&amp;')
        for page in (reverse('horse_detail', args=[self.horse.pk]), reverse('health_dashboard')):
            with self.subTest(page=page):
                self.assertContains(self.client.get(page), link)
        # The list of vaccinations writes its links in the template.
        self.assertContains(
            self.client.get(health_tab_url('vaccinations')),
            f'?horse={self.horse.pk}&vaccination_type={self.tetanus.pk}&next=')
        self.assertContains(self.client.get(reverse('vaccination_list')), f'{self.url}"')

    def test_the_form_starts_with_the_type_of_the_link(self):
        self.assertEqual(str(self.starts_with(self.url)), str(self.tetanus.pk))

    def test_with_no_type_or_a_wrong_one_the_form_starts_as_before(self):
        base = f"{reverse('vaccination_create')}?horse={self.horse.pk}"
        self.tetanus.is_active = False
        self.tetanus.save()
        for end in ('', f'&vaccination_type={self.tetanus.pk}', '&vaccination_type=x', '&vaccination_type=²',
                    '&vaccination_type=999999'):
            with self.subTest(end=end):
                self.assertIsNone(self.starts_with(base + end))

    def test_the_message_names_the_horse_the_vaccine_and_the_next_date(self):
        response = self.client.post(self.url, {
            'horse': self.horse.pk, 'vaccination_type': self.tetanus.pk,
            'date_given': self.today.isoformat(), 'cost': '',
        }, follow=True)
        made = Vaccination.objects.exclude(pk=self.old.pk).get()
        due = made.next_due_date
        self.assertEqual(
            [str(message) for message in response.context['messages']],
            [f'Vaccination recorded for Otis: Tetanus (next due {due.day} {due:%b %Y}).'])


class TimelineFollowUpTests(TestCase):
    def test_a_visit_with_no_vet_and_no_cost_has_no_dot_before_its_follow_up(self):
        self.client.force_login(make_admin())
        horse = Horse.objects.create(name='Otis')
        today = timezone.localdate()
        VetVisit.objects.create(
            horse=horse, date=today, reason='Lame', follow_up_date=today + timedelta(days=60))
        html = self.client.get(reverse('horse_detail', args=[horse.pk])).content.decode()
        before = html[:html.index('Follow-up: ')].rsplit('<p', 1)[1]
        self.assertNotIn('&middot;', before)
