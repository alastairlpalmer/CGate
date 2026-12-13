"""Racing colours (docs/DOOR_TAGS_PLAN.md, step 1)."""

import io
import re
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.models import Owner
from core.roles_testutils import make_admin, make_user_with_access
from organisations.context import organisation_context
from organisations.models import Organisation

from .forms import silks_from_data
from .models import RacingColours
from .silks import BODY_DESIGNS, CAP_DESIGNS, COLOURS, SLEEVE_DESIGNS, Silks, draw_on_canvas, to_svg


class WordsTests(SimpleTestCase):
    def test_a_mark_on_the_body_follows_a_comma(self):
        silks = Silks(body='royal_blue', body_design='chevron', body_design_colour='white',
                      sleeves='red', cap='white')
        self.assertEqual(silks.description(), 'Royal blue, white chevron, red sleeves, white cap')

    def test_two_colours_in_a_pattern_are_joined_with_and(self):
        silks = Silks(body='black', body_design='quartered', body_design_colour='white',
                      sleeve_design='hooped', sleeve_design_colour='white', cap='red')
        self.assertEqual(silks.description(),
                         'Black and white quartered, black and white hooped sleeves, red cap')

    def test_a_mark_on_the_sleeves_and_the_cap(self):
        silks = Silks(body='emerald_green', body_design='hoops', body_design_colour='yellow',
                      sleeve_design='armlets', sleeve_design_colour='yellow',
                      cap_design='star', cap_design_colour='yellow')
        self.assertEqual(
            silks.description(),
            'Emerald green and yellow hoops, emerald green sleeves, yellow armlets, emerald green cap, yellow star',
        )

    def test_plain_silks_say_the_cap_only(self):
        self.assertEqual(Silks(body='purple').description(), 'Purple, purple cap')

    def test_sleeves_and_cap_default_to_the_body_colour(self):
        silks = Silks(body='maroon')
        self.assertEqual(silks.sleeves_colour, 'maroon')
        self.assertEqual(silks.cap_colour, 'maroon')

    def test_colour_set_has_each_colour_once_body_first(self):
        silks = Silks(body='royal_blue', body_design='chevron', body_design_colour='white',
                      sleeves='red', cap='white')
        self.assertEqual(silks.colour_set(), ['royal_blue', 'white', 'red'])


class DrawingTests(SimpleTestCase):
    def test_every_design_draws_on_screen_and_on_paper(self):
        from reportlab.pdfgen.canvas import Canvas

        canvas = Canvas(io.BytesIO())
        cases = [Silks(body='royal_blue', body_design=key, body_design_colour='yellow') for key in BODY_DESIGNS]
        cases += [Silks(body='white', sleeves='red', sleeve_design=key, sleeve_design_colour='dark_blue')
                  for key in SLEEVE_DESIGNS]
        cases += [Silks(body='purple', cap='white', cap_design=key, cap_design_colour='red') for key in CAP_DESIGNS]
        for silks in cases:
            with self.subTest(silks=silks):
                svg = to_svg(silks)
                self.assertTrue(svg.startswith('<svg'))
                draw_on_canvas(canvas, silks, 0, 0, 100)
        canvas.save()

    def test_the_svg_uses_only_the_listed_colours(self):
        svg = to_svg(Silks(body='royal_blue', body_design='stars', body_design_colour='yellow', cap='red'))
        fills = set(re.findall(r'fill="(#[0-9A-Fa-f]{6})"', svg))
        allowed = {hex_value for _label, hex_value in COLOURS.values()}
        self.assertTrue(fills)
        self.assertLessEqual(fills, allowed)

    def test_an_unknown_colour_draws_grey(self):
        self.assertIn('#CCCCCC', to_svg(Silks(body='tartan')))

    def test_two_drawings_on_one_page_have_their_own_outlines(self):
        first = set(re.findall(r'id="([^"]+)"', to_svg(Silks(body='red'))))
        second = set(re.findall(r'id="([^"]+)"', to_svg(Silks(body='red'))))
        self.assertTrue(first)
        self.assertFalse(first & second)

    def test_the_words_in_the_svg_are_escaped(self):
        svg = to_svg(Silks(body='<b>"x"</b>'))
        self.assertNotIn('<b>', svg)


class PreviewDataTests(SimpleTestCase):
    def test_takes_only_values_in_the_lists(self):
        silks = silks_from_data({'body': 'red', 'body_design': 'javascript:', 'cap': '"><script>'})
        self.assertEqual(silks.body, 'red')
        self.assertEqual(silks.body_design, 'plain')
        self.assertEqual(silks.cap, '')

    def test_nothing_sent_is_no_colour(self):
        self.assertEqual(silks_from_data({}).body, '')


class ModelTests(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create(name='The Bramble Partnership')

    def colours(self, **fields):
        return RacingColours(owner=self.owner, **{'body': 'royal_blue', **fields})

    def test_a_design_needs_its_colour(self):
        with self.assertRaises(ValidationError) as caught:
            self.colours(body_design='chevron').full_clean()
        self.assertIn('body_design_colour', caught.exception.message_dict)

    def test_a_design_in_the_colour_it_is_on_does_not_show(self):
        with self.assertRaises(ValidationError) as caught:
            self.colours(body_design='hoops', body_design_colour='royal_blue').full_clean()
        self.assertIn('body_design_colour', caught.exception.message_dict)

    def test_sleeves_with_no_colour_are_checked_against_the_body(self):
        with self.assertRaises(ValidationError) as caught:
            self.colours(sleeve_design='armlets', sleeve_design_colour='royal_blue').full_clean()
        self.assertIn('sleeve_design_colour', caught.exception.message_dict)
        self.colours(sleeves='red', sleeve_design='armlets', sleeve_design_colour='royal_blue').full_clean()

    def test_a_plain_part_keeps_no_design_colour(self):
        colours = self.colours(body_design='plain', body_design_colour='white', cap_design_colour='red')
        colours.save()
        colours.refresh_from_db()
        self.assertEqual(colours.body_design_colour, '')
        self.assertEqual(colours.cap_design_colour, '')

    def test_the_registered_words_come_first(self):
        colours = self.colours(body_design='chevron', body_design_colour='white')
        self.assertEqual(colours.words, 'Royal blue, white chevron, royal blue cap')
        colours.registered_words = '  Royal Blue, White chevron  '
        colours.save()
        self.assertEqual(colours.words, 'Royal Blue, White chevron')
        self.assertEqual(colours.made_words, 'Royal blue, white chevron, royal blue cap')

    def test_one_set_for_each_owner(self):
        self.colours().save()
        self.assertEqual(self.owner.racing_colours.body, 'royal_blue')

    def test_deleting_the_owner_deletes_the_colours(self):
        self.colours().save()
        self.owner.delete()
        self.assertFalse(RacingColours.objects.exists())


VALID = {
    'body': 'royal_blue', 'body_design': 'chevron', 'body_design_colour': 'white',
    'sleeves': 'red', 'sleeve_design': 'plain', 'sleeve_design_colour': '',
    'cap': 'white', 'cap_design': 'plain', 'cap_design_colour': '',
    'registered_words': '',
}


class ViewTests(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create(name='The Bramble Partnership')
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.edit = reverse('racing:colours_edit', args=[self.owner.pk])
        self.preview = reverse('racing:colours_preview', args=[self.owner.pk])
        self.remove = reverse('racing:colours_remove', args=[self.owner.pk])
        self.owner_page = reverse('owner_detail', args=[self.owner.pk])

    def add_colours(self):
        return RacingColours.objects.create(owner=self.owner, body='royal_blue', body_design='chevron',
                                            body_design_colour='white', sleeves='red', cap='white')

    def test_the_owner_page_offers_to_add_colours(self):
        response = self.client.get(self.owner_page)
        self.assertContains(response, 'data-testid="racing-colours-card"')
        self.assertContains(response, 'No racing colours.')
        self.assertContains(response, self.edit)

    def test_the_owner_page_shows_the_colours(self):
        self.add_colours()
        response = self.client.get(self.owner_page)
        self.assertContains(response, 'Royal blue, white chevron, red sleeves, white cap')
        self.assertContains(response, '<svg')

    def test_view_access_sees_the_colours_and_cannot_change_them(self):
        self.add_colours()
        viewer = make_user_with_access('viewer', owners='view')
        self.client.force_login(viewer)
        response = self.client.get(self.owner_page)
        self.assertContains(response, 'Royal blue, white chevron')
        self.assertNotContains(response, self.edit)
        self.assertEqual(self.client.get(self.edit).status_code, 302)
        self.client.post(self.edit, {**VALID, 'body': 'black'})
        self.client.post(self.remove)
        self.assertEqual(RacingColours.objects.get().body, 'royal_blue')

    @override_settings(RACING_ENABLED=False)
    def test_with_racing_off_nothing_shows(self):
        self.add_colours()
        response = self.client.get(self.owner_page)
        self.assertNotContains(response, 'racing-colours-card')
        self.assertEqual(self.client.get(self.edit).status_code, 404)
        self.assertEqual(self.client.post(self.preview, VALID).status_code, 404)
        self.assertEqual(self.client.post(self.remove).status_code, 404)

    def test_the_editor_opens(self):
        response = self.client.get(self.edit)
        self.assertContains(response, 'Racing colours')
        self.assertContains(response, 'Select the body colour')
        self.assertContains(response, self.preview)

    def test_saving_adds_the_colours(self):
        response = self.client.post(self.edit, VALID)
        self.assertRedirects(response, self.owner_page, fetch_redirect_response=False)
        colours = RacingColours.objects.get(owner=self.owner)
        self.assertEqual(colours.words, 'Royal blue, white chevron, red sleeves, white cap')

    def test_saving_again_changes_the_same_set(self):
        self.add_colours()
        self.client.post(self.edit, {**VALID, 'body': 'black'})
        self.assertEqual(RacingColours.objects.count(), 1)
        self.assertEqual(RacingColours.objects.get().body, 'black')

    def test_a_design_with_no_colour_is_not_saved(self):
        response = self.client.post(self.edit, {**VALID, 'body_design_colour': ''})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Select the colour of the body design.')
        self.assertFalse(RacingColours.objects.exists())

    def test_the_preview_draws_the_form_and_saves_nothing(self):
        response = self.client.post(self.preview, VALID)
        self.assertContains(response, 'id="silks-preview"')
        self.assertContains(response, '<svg')
        self.assertContains(response, 'Royal blue, white chevron, red sleeves, white cap')
        self.assertFalse(RacingColours.objects.exists())

    def test_the_preview_shows_the_registered_words(self):
        response = self.client.post(self.preview, {**VALID, 'registered_words': 'Royal Blue, White chevron'})
        self.assertContains(response, 'Royal Blue, White chevron')
        self.assertContains(response, 'The app makes: Royal blue, white chevron, red sleeves, white cap')

    def test_the_preview_is_post_only(self):
        self.assertEqual(self.client.get(self.preview).status_code, 405)

    def test_remove(self):
        self.add_colours()
        response = self.client.post(self.remove)
        self.assertRedirects(response, self.owner_page, fetch_redirect_response=False)
        self.assertFalse(RacingColours.objects.exists())


@override_settings(ORGANISATION_SCOPE='quiet')
class TwoYardTests(TestCase):
    def test_a_yard_cannot_open_or_change_another_yard_s_colours(self):
        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        with organisation_context(yard_a):
            owner = Owner.objects.create(name='Yard A owner')
            RacingColours.objects.create(owner=owner, body='royal_blue')
        with organisation_context(yard_b):
            admin_b = make_admin('admin-b')
        self.client.force_login(admin_b)
        with patch('organisations.middleware.organisation_id_for_request', return_value=yard_b.pk):
            for name in ('colours_edit',):
                self.assertEqual(self.client.get(reverse(f'racing:{name}', args=[owner.pk])).status_code, 404)
            for name in ('colours_edit', 'colours_preview', 'colours_remove'):
                response = self.client.post(reverse(f'racing:{name}', args=[owner.pk]), {**VALID, 'body': 'black'})
                self.assertEqual(response.status_code, 404, name)
        with organisation_context(yard_a):
            self.assertEqual(RacingColours.objects.get().body, 'royal_blue')
