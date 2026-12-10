"""A horse's record in the pop-up sheet, over the Locations page.

docs/HORSE_POPUP_PLAN.md. A horse named on a field's list, in a stable's
sheet or on a location's own page opens the same record the horse list
shows in its side pane (core.views.horses.horse_preview), in the shared
pop-up sheet, so the reader stays on the Locations page. Each link keeps
its href on the horse page, so without JavaScript it is an ordinary link.
"""

import re
from pathlib import Path

from django.conf import settings
from django.urls import reverse

from core.models import Location, Turnout
from core.roles_testutils import make_admin
from core.stables import StableService
from core.tests.test_barns import BarnTestCase, make_barn
from core.tests.test_horse_preview import BOOSTED, PANE, PreviewFixture

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
RAIL = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'loc-rail-detail'}
SHEET = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'loc-sheet-detail'}


def popup_link(horse):
    """The attributes that open a horse's record in the pop-up sheet."""
    return (
        f'hx-get="{reverse("horse_preview", args=[horse.pk])}" hx-target="#popup-body" '
        'hx-select="unset" hx-swap="innerHTML" hx-push-url="false"'
    )


class RecordInThePopupTests(PreviewFixture):
    def setUp(self):
        self.client.force_login(make_admin('boss'))

    def test_the_popup_gets_the_record(self):
        response = self.client.get(self.url, **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'horses/partials/preview.html')
        self.assertTrue(response.context['in_popup'])
        self.assertContains(response, f'data-preview-for="{self.horse.pk}"')
        self.assertContains(response, 'Grain store paddock')

    def test_the_popup_has_close_and_the_full_profile(self):
        response = self.client.get(self.url, **POPUP)
        self.assertContains(response, 'data-testid="horse-popup-footer"')
        self.assertContains(response, '@click="$store.popup.close()"')
        self.assertContains(
            response, f'href="{reverse("horse_detail", args=[self.horse.pk])}" class="btn-primary"')
        self.assertContains(response, 'Open full profile')

    def test_the_popup_has_no_large_empty_photo_block(self):
        response = self.client.get(self.url, **POPUP)
        self.assertNotContains(response, 'preview-hero is-empty')
        self.assertContains(response, '<span class="shrink-0" data-testid="preview-avatar">')

    def test_the_side_pane_is_as_before(self):
        response = self.client.get(self.url, **PANE)
        self.assertFalse(response.context['in_popup'])
        self.assertContains(response, 'preview-hero is-empty')
        self.assertContains(response, '<span class="shrink-0 lg:hidden" data-testid="preview-avatar">')
        self.assertNotContains(response, 'horse-popup-footer')

    def test_any_other_request_goes_to_the_horse_page(self):
        profile = reverse('horse_detail', args=[self.horse.pk])
        self.assertRedirects(self.client.get(self.url), profile)
        self.assertRedirects(self.client.get(self.url, **BOOSTED), profile)
        self.assertRedirects(self.client.get(self.url, **RAIL), profile)

    def test_actions_in_the_record_load_into_the_same_sheet(self):
        body = self.client.get(self.url, **POPUP).content.decode()
        move = reverse('horse_move', args=[self.horse.pk])
        self.assertRegex(body, rf'hx-get="{re.escape(move)}"\s+hx-target="#popup-body"')

    def test_depart_in_the_popup_comes_back_to_the_page_under_it(self):
        under = 'http://testserver/locations/?location=5'
        response = self.client.get(self.url, **POPUP, HTTP_HX_CURRENT_URL=under)
        self.assertEqual(response.context['depart_next'], '/locations/?location=5')
        depart = reverse('horse_depart', args=[self.horse.pk])
        self.assertContains(response, f'action="{depart}?next=/locations/%3Flocation%3D5"')

    def test_depart_never_goes_back_to_another_host(self):
        response = self.client.get(self.url, **POPUP, HTTP_HX_CURRENT_URL='https://evil.test/locations/')
        self.assertEqual(response.context['depart_next'], self.url)

    def test_depart_in_the_side_pane_is_as_before(self):
        response = self.client.get(self.url, **PANE, HTTP_HX_CURRENT_URL='http://testserver/horses/')
        self.assertEqual(response.context['depart_next'], self.url)

    def test_a_departure_from_the_popup_lands_on_the_locations_page(self):
        response = self.client.post(
            reverse('horse_depart', args=[self.horse.pk]) + '?next=/locations/%3Flocation%3D5',
            {'departure_date': self.today.isoformat()},
        )
        self.assertRedirects(response, '/locations/?location=5', fetch_redirect_response=False)


class LocationsLinksTests(BarnTestCase):
    def setUp(self):
        super().setUp()
        self.field = Location.objects.create(name='Long Meadow', site='Manor Farm')
        self.horse = self.place(self.field, name='Flora')

    def test_a_horse_on_a_fields_list_opens_in_the_popup(self):
        for extra in (RAIL, SHEET):
            with self.subTest(target=extra['HTTP_HX_TARGET']):
                body = self.client.get(
                    reverse('location_preview', args=[self.field.pk]), **extra).content.decode()
                self.assertIn(f'href="{reverse("horse_detail", args=[self.horse.pk])}" class="loc-horse-row"', body)
                self.assertIn(popup_link(self.horse), body)
                self.assertIn('data-popup-title="Flora"', body)

    def test_a_horse_turned_out_on_a_field_opens_in_the_popup(self):
        barn = make_barn(stables=2)
        stabled = self.place(barn, name='Ginger')
        Turnout.objects.create(horse=stabled, location=self.field, start_date=self.today)
        body = self.client.get(reverse('location_preview', args=[self.field.pk]), **RAIL).content.decode()
        self.assertIn(popup_link(stabled), body)

    def test_a_horse_in_a_stable_opens_in_the_same_sheet(self):
        barn = make_barn(stables=2)
        horse = self.place(barn, name='Ginger')
        stable = barn.stables.order_by('position').first()
        StableService.assign(horse, stable)
        body = self.client.get(reverse('stable_panel', args=[barn.pk, stable.pk]), **POPUP).content.decode()
        self.assertIn(popup_link(horse), body)
        self.assertIn('data-popup-title="Ginger"', body)
        self.assertNotIn('hx-boost="false"', body)

    def test_a_horse_on_the_location_page_opens_in_the_popup(self):
        body = self.client.get(reverse('location_detail', args=[self.field.pk])).content.decode()
        self.assertIn(popup_link(self.horse), body)

    def test_every_horse_link_on_the_location_page_opens_in_the_popup(self):
        body = self.client.get(
            reverse('location_detail', args=[self.field.pk]) + '?tab=history').content.decode()
        detail = reverse('horse_detail', args=[self.horse.pk])
        links = body.count(f'<a href="{detail}"')
        self.assertGreater(links, 0)
        self.assertEqual(links, body.count(popup_link(self.horse)))


class ArrowsTests(BarnTestCase):
    """The arrows in the sheet step through the list the horse came from
    (docs/HORSE_POPUP_PLAN.md 5, static/js/popup.js setSteps)."""

    def setUp(self):
        super().setUp()
        self.field = Location.objects.create(name='Long Meadow', site='Manor Farm')
        self.horses = [self.place(self.field, name=name) for name in ('Flora', 'Ginger', 'Hazel')]

    def test_the_fields_list_is_one_list_of_steps(self):
        barn = make_barn(stables=2)
        stabled = self.place(barn, name='Ivy')
        Turnout.objects.create(horse=stabled, location=self.field, start_date=self.today)
        body = self.client.get(reverse('location_preview', args=[self.field.pk]), **RAIL).content.decode()
        self.assertEqual(body.count('data-popup-steps'), 1)
        self.assertIn('<div class="loc-sheet-body" data-popup-steps>', body)
        # Each horse, the one turned out too, is a step.
        self.assertEqual(body.count('data-popup-step>'), 4)

    def test_the_location_page_lists_its_horses_as_steps(self):
        body = self.client.get(reverse('location_detail', args=[self.field.pk])).content.decode()
        self.assertIn('data-popup-steps data-testid="horses-here"', body)
        self.assertEqual(body.count('data-popup-step>'), 3)
        # Move and Add photos also open the sheet, but they are not steps.
        for horse in self.horses:
            self.assertRegex(body, rf'data-popup-title="Move {horse.name}"(?! data-popup-step)')

    def test_the_history_tab_has_no_steps(self):
        body = self.client.get(
            reverse('location_detail', args=[self.field.pk]) + '?tab=history').content.decode()
        self.assertNotIn('data-popup-step', body)

    def test_every_page_has_the_arrows_in_the_sheet(self):
        body = self.client.get(reverse('location_detail', args=[self.field.pk])).content.decode()
        self.assertIn('data-testid="popup-stepper"', body)
        self.assertIn('data-step="prev"', body)
        self.assertIn('data-step="next"', body)
        self.assertIn('$store.popup.step(-1)', body)
        self.assertIn('$store.popup.step(1)', body)


class RowHoverTests(BarnTestCase):
    def test_the_row_has_the_app_hover(self):
        css = (Path(settings.BASE_DIR) / 'static' / 'css' / 'input.css').read_text()
        self.assertIn('.loc-horse-row { @apply flex items-center gap-3 -mx-2 px-2 py-2.5 min-h-[52px] '
                      'rounded-btn transition-colors duration-100 hover:bg-hover-tint active:bg-chosen-tint; }', css)
