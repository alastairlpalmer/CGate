"""Tests for the Quick Edit form inside the pop-up sheet."""

from datetime import timedelta

from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.forms import QuickHorseForm
from core.models import Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_viewer

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class QuickEditTestCase(TestCase):
    def setUp(self):
        self.horse = Horse.objects.create(name='Dobbin', sex='gelding', color='bay')
        self.url = reverse('horse_quick_edit', args=[self.horse.pk])
        self.full_url = reverse('horse_update', args=[self.horse.pk])
        self.client.force_login(make_admin())

    def _data(self, **overrides):
        data = {
            'name': 'Dobbin',
            'sex': 'gelding',
            'color': 'bay',
            'date_of_birth': '',
            'passport_number': '',
            'has_passport': 'on',
            'notes': '',
            'is_active': 'on',
        }
        data.update(overrides)
        return data


class QuickEditFormTests(TestCase):

    def test_quick_form_has_each_field_of_the_full_page_but_active(self):
        from core.forms import HorseForm
        fields = set(QuickHorseForm.base_fields)
        # The sheet has no link to the full page, so each field is here.
        # No Active box: a departure goes through Depart (horse page review D2).
        self.assertEqual(set(HorseForm.base_fields) - fields, {'is_active'})
        # A stored age is replaced by a foaling year (one age rule, plan §6.1).
        self.assertNotIn('age', fields)


class QuickEditGetTests(QuickEditTestCase):

    def test_popup_request_gets_the_form_only(self):
        response = self.client.get(self.url, **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'horses/partials/quick_edit_form.html')
        self.assertNotContains(response, '<html')
        self.assertContains(response, f'hx-post="{self.url}"')
        self.assertContains(response, 'hx-target="#popup-body"')
        self.assertContains(response, 'popup-footer')
        self.assertContains(response, 'value="Dobbin"')
        # Prefilled selects
        self.assertContains(response, '<option value="gelding" selected')
        # The sheet has no link to the full page: the rest is here too.
        self.assertNotContains(response, f'href="{self.full_url}"')
        for name in ('photo', 'breeding', 'dam_name', 'sire_name', 'breeder'):
            self.assertContains(response, f'name="{name}"')
        self.assertContains(response, 'hx-encoding="multipart/form-data"')
        self.assertContains(response, 'data-testid="quick-edit-owners-hint"')
        self.assertNotContains(response, 'name="is_active"')

    def test_outside_the_sheet_it_redirects_to_the_full_edit_page(self):
        self.assertRedirects(self.client.get(self.url), self.full_url)
        boosted = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_BOOSTED': 'true', 'HTTP_HX_TARGET': 'main-content'}
        self.assertRedirects(self.client.get(self.url, **boosted), self.full_url)

    def test_viewer_is_refused(self):
        self.client.force_login(make_viewer())
        self.assertEqual(self.client.get(self.url, **POPUP).status_code, 403)


class QuickEditPostTests(QuickEditTestCase):

    def test_valid_save_answers_204_with_trigger(self):
        response = self.client.post(
            self.url, self._data(name='Dobbin II', color='grey', passport_number='GB123'), **POPUP
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Trigger'], 'popup:saved')
        self.horse.refresh_from_db()
        self.assertEqual(self.horse.name, 'Dobbin II')
        self.assertEqual(self.horse.color, 'grey')
        self.assertEqual(self.horse.passport_number, 'GB123')
        follow_up = self.client.get(reverse('horse_detail', args=[self.horse.pk]))
        texts = [str(m) for m in get_messages(follow_up.wsgi_request)]
        self.assertIn("Horse 'Dobbin II' updated successfully.", texts)

    def test_the_dam_and_the_lineage_notes_are_saved_here(self):
        """They were on the full page only. The sheet has no link to it."""
        self.client.post(self.url, self._data(
            name='Dobbin II', dam_name='Daisy', sire_name='Storm', breeder='Hill Stud',
            breeding='By Storm out of Daisy',
        ), **POPUP)
        self.horse.refresh_from_db()
        self.assertEqual(
            (self.horse.dam_name, self.horse.sire_name, self.horse.breeder, self.horse.breeding),
            ('Daisy', 'Storm', 'Hill Stud', 'By Storm out of Daisy'))

    def test_invalid_form_re_renders_in_the_sheet(self):
        response = self.client.post(self.url, self._data(name=''), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'horses/partials/quick_edit_form.html')
        self.assertNotContains(response, '<html')
        self.assertContains(response, 'This field is required')
        self.assertNotIn('HX-Trigger', response)
        self.horse.refresh_from_db()
        self.assertEqual(self.horse.name, 'Dobbin')

    def test_active_is_not_changed_here_and_a_stranded_horse_can_be_edited(self):
        """The quick form has no Active box (horse page review D2). A horse
        marked departed while its stay is still open can still have its
        details changed: Horse.clean's Active guard is not about this edit."""
        owner = Owner.objects.create(name='Jo Bloggs')
        location = Location.objects.create(name='Top Field', site='Main')
        rate = RateType.objects.create(name='Full', daily_rate=10)
        Placement.objects.create(
            horse=self.horse, owner=owner, location=location, rate_type=rate,
            start_date=timezone.localdate() - timedelta(days=3),
        )
        data = self._data()
        data.pop('is_active', None)
        response = self.client.post(self.url, data, **POPUP)
        self.assertEqual(response.status_code, 204)
        self.horse.refresh_from_db()
        self.assertTrue(self.horse.is_active)
        Horse.objects.filter(pk=self.horse.pk).update(is_active=False)
        data['markings'] = 'Star'
        response = self.client.post(self.url, data, **POPUP)
        self.assertEqual(response.status_code, 204)
        self.horse.refresh_from_db()
        self.assertEqual(self.horse.markings, 'Star')
        self.assertFalse(self.horse.is_active)  # the banner on the page offers the repair

    def test_post_outside_the_sheet_redirects_without_saving(self):
        response = self.client.post(self.url, self._data(name='Nope'))
        self.assertRedirects(response, self.full_url)
        self.horse.refresh_from_db()
        self.assertEqual(self.horse.name, 'Dobbin')


class QuickEditTriggerTests(QuickEditTestCase):

    def test_edit_triggers_open_the_sheet_and_keep_the_full_page_href(self):
        response = self.client.get(reverse('horse_detail', args=[self.horse.pk]))
        self.assertContains(response, 'data-popup-title="Edit Dobbin"')
        self.assertContains(response, f'hx-get="{self.url}"')
        self.assertContains(response, f'href="{self.full_url}"')

    def test_the_horse_list_has_edit_once_in_the_menu_its_rows_share(self):
        # horses/_row_menu.html: static/js/more_menu.js puts the row's
        # number in place of the 0 and the name in place of {name}.
        response = self.client.get(reverse('horse_list'))
        sheet = reverse('horse_quick_edit', args=[0])
        page = reverse('horse_update', args=[0])
        self.assertContains(
            response, f'data-row-href="{page}" data-row-get="{sheet}" data-row-title="Edit {{name}}"', count=1)
        self.assertContains(response, f'data-row-menu="{self.horse.pk}" data-name="Dobbin"')

    def test_full_edit_page_is_unchanged(self):
        response = self.client.get(self.full_url)
        self.assertEqual(response.status_code, 200)
        # The owners block: the full page lists them and opens the Owners pop-up.
        self.assertContains(response, 'data-testid="horse-form-owners"')
        self.assertContains(response, 'Profile picture')
