"""The horse page and the preview show health records only to a role with
access to Health. The owner decided this on 30 December 2026."""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from billing.models import ServiceProvider
from core.models import Horse, HorseNote
from core.roles_testutils import make_user_with_access
from health.models import (
    FarrierNote, FarrierVisit, MedicalCondition, Treatment, Vaccination, VaccinationType, VetVisit,
    WormEggCount, WormingTreatment,
)

HEALTH_TYPES = {
    'vaccination', 'farrier', 'farrier_note', 'worming', 'egg_count', 'vet_visit', 'condition', 'treatment',
}


class HorsePageHealthAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        today = timezone.localdate()
        cls.horse = Horse.objects.create(name='Juniper', passport_number='PASS-1', has_passport=True)
        HorseNote.objects.create(horse=cls.horse, text='Likes carrots')
        record = {'horse': cls.horse, 'notes': 'HEALTHTEXT'}
        due = today + timedelta(days=5)
        Vaccination.objects.create(
            vaccination_type=VaccinationType.objects.create(name='HEALTHTEXT flu'),
            date_given=today, next_due_date=due, **record)
        FarrierVisit.objects.create(date=today, next_due_date=due, **record)
        WormingTreatment.objects.create(date=today, product_name='HEALTHTEXT', **record)
        WormEggCount.objects.create(date=today, count=900, **record)
        VetVisit.objects.create(date=today, reason='HEALTHTEXT', diagnosis='HEALTHTEXT', **record)
        MedicalCondition.objects.create(name='HEALTHTEXT', **record)
        MedicalCondition.objects.create(name='HEALTHTEXT old', status='resolved', **record)
        Treatment.objects.create(date=today, what='HEALTHTEXT', **record)
        FarrierNote.objects.create(
            horse=cls.horse, date=today, text='HEALTHTEXT',
            provider=ServiceProvider.objects.create(name='Sam', provider_type='farrier'))

    def _page(self):
        return self.client.get(reverse('horse_detail', args=[self.horse.pk]))

    def _preview(self):
        return self.client.get(
            reverse('horse_preview', args=[self.horse.pk]),
            HTTP_HX_REQUEST='true', HTTP_HX_TARGET='horse-preview-body')

    def _types(self, response):
        return {event['type'] for event in response.context['timeline_events']}

    def test_a_role_with_no_health_sees_no_health_record(self):
        for level in ('view', 'full'):
            self.client.force_login(make_user_with_access(f'groom-{level}', horses=level))
            for response in (self._page(), self._preview()):
                with self.subTest(level=level, template=response.templates[0].name):
                    self.assertEqual(response.status_code, 200)
                    self.assertNotContains(response, 'HEALTHTEXT')
                    self.assertFalse(self._types(response) & HEALTH_TYPES)

    def test_that_role_still_sees_the_rest(self):
        self.client.force_login(make_user_with_access('groom', horses='view'))
        self.assertContains(self._page(), 'Likes carrots')
        preview = self._preview()
        self.assertContains(preview, 'PASS-1')
        self.assertContains(preview, 'Placements')
        self.assertNotContains(preview, 'Farrier')
        self.assertNotContains(preview, 'Worming')

    def test_a_role_with_view_on_health_sees_them(self):
        self.client.force_login(make_user_with_access('nurse', horses='view', health='view'))
        page, preview = self._page(), self._preview()
        self.assertLessEqual(HEALTH_TYPES, self._types(page))
        self.assertContains(page, 'HEALTHTEXT')
        self.assertContains(page, 'data-testid="resolved-conditions"')
        self.assertContains(preview, 'HEALTHTEXT')
        self.assertContains(preview, 'Worming')
