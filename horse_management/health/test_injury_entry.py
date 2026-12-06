"""The ways to the injury form (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.8).

The owner recorded a vet visit on a phone, and then looked for the injury
and its photos (2 Dec 2026). There was no way to them:

* "Record an injury" was only in the head of Notes & conditions, and that
  card does not show for a horse with no note and no condition.
* The Record tiles had Vet visit and Condition, and no Injury.
* The vet visit form has no injury and no photos, and it did not say where
  they are.

Now Injury is one of the Record tiles, and a new vet visit for a horse
says where the injury form is.
"""

from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Horse
from core.roles_testutils import make_user_with_access

from .models import VetVisit

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
TILE = 'data-testid="record-injury-tile"'
HINT = 'data-testid="injury-hint"'


class Base(TestCase):
    def setUp(self):
        # No note, no lineage note, no condition: Notes & conditions does not show.
        self.horse = Horse.objects.create(name='Thunder')
        self.form_url = reverse('injury_create', args=[self.horse.pk])
        self.client.force_login(make_user_with_access('nurse', health='full', horses='view'))


class RecordTileTests(Base):
    def test_a_horse_with_no_note_and_no_condition_has_a_way_to_the_injury_form(self):
        response = self.client.get(reverse('horse_detail', args=[self.horse.pk]))
        self.assertNotContains(response, 'id="notes-conditions"')
        self.assertContains(response, TILE)
        self.assertContains(response, f'hx-get="{self.form_url}"')
        self.assertContains(response, 'data-popup-title="Injury for Thunder"')

    def test_the_tile_is_in_the_sheet_that_all_opens_on_a_phone(self):
        response = self.client.get(reverse('horse_record_actions', args=[self.horse.pk]), **POPUP)
        self.assertContains(response, TILE)
        self.assertContains(response, '<span class="qa-tile-label">Injury</span>', html=True)

    def test_the_tile_opens_the_form_in_the_sheet(self):
        response = self.client.get(self.form_url, **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'What is the injury?')
        self.assertContains(response, 'data-testid="injury-photos"')

    def test_view_on_health_has_no_tile(self):
        self.client.force_login(make_user_with_access('groom', health='view', horses='view'))
        response = self.client.get(reverse('horse_detail', args=[self.horse.pk]))
        self.assertNotContains(response, TILE)


@override_settings(TRAINING_ENABLED=True)
class VetVisitHintTests(Base):
    """The vet visit form makes a new injury itself now
    (docs/INJURY_CARE_PLAN.md, 2.3). The line sends a person to the injury
    form only for what the injury form adds: the training status."""

    def setUp(self):
        super().setUp()
        self.add_url = reverse('vet_visit_create')
        self.client.force_login(make_user_with_access('trainer', health='full', horses='view', training='full'))

    def test_a_new_vet_visit_in_the_sheet_says_where_the_injury_form_is(self):
        response = self.client.get(f'{self.add_url}?horse={self.horse.pk}', **POPUP)
        self.assertContains(response, HINT)
        self.assertContains(response, 'Box rest or rest from work?')
        self.assertContains(response, 'It also sets the training status.')
        # The link puts the injury form in the same sheet, with its title.
        self.assertContains(response, f'hx-get="{self.form_url}"')
        self.assertContains(response, 'data-popup-title="Injury for Thunder"')

    def test_the_full_page_says_it_with_a_usual_link(self):
        response = self.client.get(f'{self.add_url}?horse={self.horse.pk}')
        self.assertContains(response, HINT)
        self.assertContains(response, f'href="{self.form_url}"')
        self.assertNotContains(response, f'hx-get="{self.form_url}"')

    def test_no_horse_in_the_address_no_hint(self):
        for query in ('', '?horse=', '?horse=abc', '?horse=999999'):
            with self.subTest(query=query):
                for headers in ({}, POPUP):
                    response = self.client.get(self.add_url + query, **headers)
                    self.assertEqual(response.status_code, 200)
                    self.assertNotContains(response, HINT)

    def test_edit_has_no_hint(self):
        from django.utils import timezone

        visit = VetVisit.objects.create(horse=self.horse, date=timezone.localdate(), reason='Lame near fore')
        url = reverse('vet_visit_update', args=[visit.pk])
        for headers in ({}, POPUP):
            self.assertNotContains(self.client.get(url, **headers), HINT)

    def test_no_hint_for_a_person_who_cannot_set_the_training_status(self):
        self.client.force_login(make_user_with_access('watcher', health='full', horses='view', training='view'))
        self.assertNotContains(self.client.get(f'{self.add_url}?horse={self.horse.pk}', **POPUP), HINT)

    @override_settings(TRAINING_ENABLED=False)
    def test_no_hint_with_training_off(self):
        self.assertNotContains(self.client.get(f'{self.add_url}?horse={self.horse.pk}', **POPUP), HINT)

    def test_the_form_comes_back_with_the_hint_after_a_fault(self):
        response = self.client.post(f'{self.add_url}?horse={self.horse.pk}', {'horse': self.horse.pk}, **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, HINT)
        self.assertFalse(VetVisit.objects.exists())
