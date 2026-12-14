"""Racing colours and door tags (docs/DOOR_TAGS_PLAN.md, steps 1 to 3),
and the racing switch for each yard (organisations/modules.py)."""

import io
import re
from datetime import date
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core.models import Owner
from core.roles_testutils import make_admin, make_user_with_access
from organisations.context import organisation_context
from organisations.models import Organisation

from .forms import silks_from_data
from .models import DoorTag, RacingColours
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


SHEET = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class SheetTests(TestCase):
    """The editor in the side pop-out of the owner page."""

    def setUp(self):
        self.owner = Owner.objects.create(name='The Bramble Partnership')
        self.client.force_login(make_admin())
        self.edit = reverse('racing:colours_edit', args=[self.owner.pk])
        self.preview = reverse('racing:colours_preview', args=[self.owner.pk])
        self.remove = reverse('racing:colours_remove', args=[self.owner.pk])

    def test_the_owner_page_opens_the_editor_in_the_sheet(self):
        response = self.client.get(reverse('owner_detail', args=[self.owner.pk]))
        self.assertContains(response, f'hx-get="{self.edit}" hx-target="#popup-body"')
        self.assertContains(response, 'data-popup-title="Racing colours for The Bramble Partnership"')

    def test_the_sheet_has_the_form_and_a_link_to_the_full_page(self):
        response = self.client.get(self.edit, **SHEET)
        self.assertContains(response, 'data-testid="colours-sheet-form"')
        self.assertContains(response, 'class="popup-footer"')
        self.assertContains(response, f'href="{self.edit}" hx-boost="false" class="popup-full-link"')
        self.assertContains(response, 'name="in_sheet" value="1"')
        self.assertNotContains(response, '<html')
        self.assertNotContains(response, 'data-testid="remove-colours"')

    def test_a_save_in_the_sheet_closes_it(self):
        response = self.client.post(self.edit, VALID, **SHEET)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Trigger'], 'popup:saved')
        self.assertEqual(RacingColours.objects.get().body, 'royal_blue')

    def test_an_error_stays_in_the_sheet(self):
        response = self.client.post(self.edit, {**VALID, 'body_design_colour': ''}, **SHEET)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-testid="colours-sheet-form"')
        self.assertContains(response, 'Select the colour of the body design.')
        self.assertFalse(RacingColours.objects.exists())

    def test_the_sheet_preview_puts_the_drawing_beside_the_words(self):
        response = self.client.post(self.preview, {**VALID, 'in_sheet': '1'})
        self.assertNotContains(response, 'md:flex-col')
        response = self.client.post(self.preview, VALID)
        self.assertContains(response, 'md:flex-col')

    def test_remove_in_the_sheet_closes_it(self):
        RacingColours.objects.create(owner=self.owner, body='royal_blue')
        self.assertContains(self.client.get(self.edit, **SHEET), 'data-testid="remove-colours"')
        response = self.client.post(self.remove, **SHEET)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Trigger'], 'popup:saved')
        self.assertFalse(RacingColours.objects.exists())


@override_settings(ORGANISATION_SCOPE='quiet')
class TwoYardTests(TestCase):
    def test_a_yard_cannot_open_or_change_another_yard_s_colours(self):
        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Yard B', slug='yard-b', racing_enabled=True)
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


# --- door tags (docs/DOOR_TAGS_PLAN.md, step 2) -------------------------------

class OwnersTextTests(SimpleTestCase):
    def test_names_join_with_and(self):
        from .door_tags import owners_text

        self.assertEqual(owners_text([]), '')
        self.assertEqual(owners_text(['A']), 'A')
        self.assertEqual(owners_text(['A', 'B']), 'A and B')
        self.assertEqual(owners_text(['A', 'B', 'C', 'D']), 'A, B, C and D')
        self.assertEqual(owners_text(['A', 'B', 'C', 'D', 'E']), 'A, B, C and 2 others')


class TagPdfTests(SimpleTestCase):
    def content(self, **fields):
        from .door_tag_pdf import TagContent

        return TagContent(**{
            'name': 'Hedgerow Star', 'box': 'Box 12',
            'breeding': 'Copper Ridge (IRE) – Hedgerow Lady (GB)', 'dam_line': 'Dam by Northern Veil (USA)',
            'born': '2022 · bay filly · 4yo', 'owners': 'The Bramble Partnership',
            'notes': '', 'silks': None, 'colours_words': '', **fields,
        })

    def test_each_size_prints_both_ways(self):
        from .door_tag_pdf import SHEETS, SIZES, render

        silks = Silks(body='royal_blue', body_design='chevron', body_design_colour='white', sleeves='red', cap='white')
        tags = [self.content(), self.content(silks=silks, colours_words=silks.description(), notes='Kicks. No hay nets.')]
        for size in SIZES:
            for sheet in SHEETS:
                with self.subTest(size=size, sheet=sheet):
                    pdf = render(tags, size, sheet, title='Door tags')
                    self.assertTrue(pdf.startswith(b'%PDF'))

    def test_long_text_and_other_alphabets_print(self):
        from .door_tag_pdf import render

        pdf = render([self.content(name='Ça Va Bien Ōkami ' * 6, owners=', '.join(['Mr Ó Briain'] * 20),
                                   notes='Ärger ' * 60)], 'C7', 'tag', title='Door tag')
        self.assertTrue(pdf.startswith(b'%PDF'))

    def test_long_text_gets_smaller_then_is_cut(self):
        from .door_tag_pdf import VALUE, layout_for_size

        short = layout_for_size(self.content(), 'C6')
        self.assertEqual({row.size for row in short.rows if not row.bold}, {VALUE})
        long = layout_for_size(self.content(owners='The Bramble Partnership and Cotswold Racing Club ' * 3,
                                            name='Hedgerow Star ' * 8), 'C7')
        owners = long.rows[-1]
        self.assertLess(owners.size, VALUE)
        self.assertEqual(len(owners.lines), 2)
        self.assertTrue(owners.lines[-1].endswith('…'))
        self.assertTrue(long.name.endswith('…'))

    def test_the_preview_and_the_pdf_use_one_layout(self):
        from .door_tag_pdf import layout_for_size

        tag = layout_for_size(self.content(notes='Kicks'), 'C6')
        self.assertEqual([row.title for row in tag.rows], ['BREEDING', 'BORN', 'OWNERS'])
        self.assertEqual(tag.name, 'HEDGEROW STAR')
        self.assertEqual(tag.box, 'BOX 12')
        self.assertEqual(tag.notes, ['Kicks'])
        self.assertEqual(tag.words, [])
        self.assertEqual(layout_for_size(self.content(born=''), 'C6').rows[1].title, 'OWNERS')

    def test_dark_colours_get_white_text(self):
        from .door_tag_pdf import text_colour_on

        self.assertEqual(text_colour_on('#0B1F4D').upper(), '#FFFFFF')
        self.assertNotEqual(text_colour_on('#FFE100').upper(), '#FFFFFF')


class DoorTagContentTests(TestCase):
    def setUp(self):
        from core.models import Horse

        self.Horse = Horse
        self.horse = Horse.objects.create(name='Hedgerow Star', color='bay', sex='filly',
                                          date_of_birth=date(2022, 4, 2))
        self.bramble = Owner.objects.create(name='The Bramble Partnership')
        self.cotswold = Owner.objects.create(name='Cotswold Racing Club')

    def view(self):
        from .door_tags import TagView

        return TagView(self.Horse.objects.get(pk=self.horse.pk))

    def share(self, owner, percent, primary=False):
        from core.models import OwnershipShare

        return OwnershipShare.objects.create(horse=self.horse, owner=owner, share_percentage=percent,
                                             is_primary_contact=primary)

    def test_box_is_the_stable_the_horse_is_in_now(self):
        from core.models import Location, Stable, StableStay

        barn = Location.objects.create(name='Top barn')
        StableStay.objects.create(horse=self.horse, stable=Stable.objects.create(location=barn, label='3', position=1),
                                  start_date=date(2026, 1, 1), end_date=date(2026, 5, 1))
        StableStay.objects.create(horse=self.horse, stable=Stable.objects.create(location=barn, label='12', position=2),
                                  start_date=date(2026, 5, 2))
        self.assertEqual(self.view().value('box'), 'Box 12')

    def test_no_stable_is_no_box(self):
        self.assertEqual(self.view().value('box'), '')

    def test_breeding_comes_from_the_pedigree_first(self):
        from pedigree.models import PedigreeHorse

        veil = PedigreeHorse.objects.create(name='Northern Veil', country='USA')
        record, _ = PedigreeHorse.objects.get_or_create(horse=self.horse, defaults={'name': 'Hedgerow Star'})
        record.sire = PedigreeHorse.objects.create(name='Copper Ridge', country='IRE')
        record.dam = PedigreeHorse.objects.create(name='Hedgerow Lady', country='GB', sire=veil)
        record.save()
        self.horse.sire_name = 'Typed sire'
        self.horse.save()
        view = self.view()
        self.assertEqual(view.value('breeding'), 'Copper Ridge (IRE) – Hedgerow Lady (GB)')
        self.assertEqual(view.value('dam_line'), 'Dam by Northern Veil (USA)')

    def test_breeding_falls_back_to_the_names_then_the_free_text(self):
        self.horse.breeding = 'By Copper Ridge\nA good family'
        self.horse.save()
        self.assertEqual(self.view().value('breeding'), 'By Copper Ridge')
        self.horse.dam_name = 'Hedgerow Lady'
        self.horse.save()
        self.assertEqual(self.view().value('breeding'), 'Out of Hedgerow Lady')
        self.horse.sire_name = 'Copper Ridge'
        self.horse.save()
        self.assertEqual(self.view().value('breeding'), 'Copper Ridge – Hedgerow Lady')
        self.assertEqual(self.view().value('dam_line'), '')

    def test_born_gives_the_year_the_horse_and_the_age(self):
        with patch('django.utils.timezone.localdate', return_value=date(2026, 12, 31)):
            self.assertEqual(self.view().value('born'), '2022 · bay filly · 4yo')
        with patch('django.utils.timezone.localdate', return_value=date(2027, 1, 1)):
            self.assertEqual(self.view().value('born'), '2022 · bay filly · 5yo')

    def test_a_horse_foaled_in_the_southern_hemisphere_is_older_on_1_august(self):
        self.horse.country_of_birth = 'AUS'
        self.horse.date_of_birth = date(2022, 10, 1)
        self.horse.save()

        def born_on(day):
            with patch('django.utils.timezone.localdate', return_value=day):
                return self.view().value('born')
        self.assertEqual(born_on(date(2026, 12, 31)), born_on(date(2027, 1, 1)))
        self.assertNotEqual(born_on(date(2027, 7, 31)), born_on(date(2027, 8, 1)))

    def test_an_estimated_year_says_so(self):
        self.horse.dob_precision = self.Horse.DobPrecision.ESTIMATED
        self.horse.save()
        self.assertTrue(self.view().value('born').startswith('c. 2022 · '))

    def test_owners_primary_first(self):
        self.share(self.cotswold, 60)
        self.share(self.bramble, 40, primary=True)
        self.assertEqual(self.view().value('owners'), 'The Bramble Partnership and Cotswold Racing Club')

    def test_the_colours_are_the_primary_owner_s(self):
        self.share(self.bramble, 50, primary=True)
        self.share(self.cotswold, 50)
        RacingColours.objects.create(owner=self.bramble, body='royal_blue')
        RacingColours.objects.create(owner=self.cotswold, body='black')
        view = self.view()
        self.assertEqual(view.colours.owner, self.bramble)
        self.assertEqual(view.value('colours_words'), 'Royal blue, royal blue cap')
        self.assertEqual(view.content().silks.body, 'royal_blue')

    def test_no_colours_is_a_plain_tag(self):
        from .door_tags import tag_of

        self.share(self.bramble, 100, primary=True)
        RacingColours.objects.create(owner=self.bramble, body='royal_blue')
        tag = tag_of(self.horse)
        tag.show_colours = False
        tag.save()
        content = self.view().content()
        self.assertIsNone(content.silks)
        self.assertEqual(content.colours_words, '')

    def test_a_changed_line_is_typed_and_the_rest_follow_the_record(self):
        from .door_tags import apply_form, tag_of

        self.share(self.bramble, 100, primary=True)
        view = self.view()
        cleaned = {line.key: line.value for line in view.lines}
        cleaned.update(name='  Hedgerow Star  ', owners='Bramble', box='', colours_choice='', notes='Kicks',
                       size='C7', sheet='a4')
        shown = apply_form(view.tag, cleaned)
        self.assertEqual(view.tag.typed, {'owners': 'Bramble'})
        self.assertEqual(shown.value('owners'), 'Bramble')
        view.tag.save()

        # The record changes: a line that follows it changes on the tag too.
        self.horse.name = 'Hedgerow Starlight'
        self.horse.save()
        content = self.view().content()
        self.assertEqual(content.name, 'Hedgerow Starlight')
        self.assertEqual(content.owners, 'Bramble')
        self.assertEqual(content.notes, 'Kicks')
        self.assertEqual((tag_of(self.horse).size, tag_of(self.horse).sheet), ('C7', 'a4'))

    def test_an_empty_line_where_the_record_has_text_is_kept_empty(self):
        from .door_tags import apply_form

        self.share(self.bramble, 100, primary=True)
        view = self.view()
        cleaned = {line.key: line.value for line in view.lines}
        cleaned['owners'] = ''
        self.assertEqual(apply_form(view.tag, cleaned).value('owners'), '')
        self.assertEqual(view.tag.typed, {'owners': ''})

    def test_the_model_takes_only_the_tag_s_lines(self):
        from .door_tags import tag_of

        tag = tag_of(self.horse)
        for typed in ({'colour': 'x'}, {'name': 'x' * 201}, {'name': 3}, ['name']):
            with self.subTest(typed=typed), self.assertRaises(ValidationError):
                tag.typed = typed
                tag.full_clean()


class DoorTagViewTests(TestCase):
    def setUp(self):
        from core.models import Horse, OwnershipShare

        self.horse = Horse.objects.create(name='Hedgerow Star', color='bay', sex='filly',
                                          date_of_birth=date(2022, 4, 2))
        self.owner = Owner.objects.create(name='The Bramble Partnership')
        OwnershipShare.objects.create(horse=self.horse, owner=self.owner, share_percentage=100,
                                      is_primary_contact=True)
        self.colours = RacingColours.objects.create(owner=self.owner, body='royal_blue', body_design='chevron',
                                                    body_design_colour='white', sleeves='red', cap='white')
        self.client.force_login(make_admin())
        self.edit = reverse('racing:door_tag_edit', args=[self.horse.pk])
        self.preview = reverse('racing:door_tag_preview', args=[self.horse.pk])
        self.pdf = reverse('racing:door_tag_pdf', args=[self.horse.pk])
        self.horse_page = reverse('horse_detail', args=[self.horse.pk])

    def form_data(self, **changes):
        from .door_tags import TagView

        view = TagView(self.horse)
        data = {line.key: line.value for line in view.lines}
        data.update(colours_choice='', notes='', size='C6', sheet='tag')
        data.update(changes)
        return data

    def test_the_horse_page_links_to_the_editor(self):
        self.assertContains(self.client.get(self.horse_page), self.edit)

    def test_the_editor_shows_the_tag_from_the_record(self):
        response = self.client.get(self.edit)
        self.assertContains(response, 'Door tag')
        self.assertContains(response, 'id="tag-preview"')
        self.assertContains(response, 'Royal blue, white chevron, red sleeves, white cap')
        self.assertContains(response, 'The Bramble Partnership')
        self.assertContains(response, 'id="door-tag-state"')
        self.assertContains(response, self.preview)

    def test_saving_keeps_only_the_changed_lines(self):
        response = self.client.post(self.edit, self.form_data(box='Box 4', notes='Kicks'))
        self.assertRedirects(response, self.horse_page, fetch_redirect_response=False)
        tag = DoorTag.objects.get(horse=self.horse)
        self.assertEqual(tag.typed, {'box': 'Box 4'})
        self.assertEqual(tag.notes, 'Kicks')
        self.assertIsNotNone(tag.updated_by)

    def test_save_and_open_pdf_opens_a_new_tab_in_a_browser_only(self):
        # In the iPhone app a new tab from a form goes to Safari, which does
        # not have the app's sign-in (docs/TESTFLIGHT_PLAN.md, N6).
        button = 'value="pdf" formtarget="_blank"'
        self.assertContains(self.client.get(self.edit), button)
        in_app = self.client.get(self.edit, HTTP_USER_AGENT='Mozilla/5.0 (iPhone) Mobile/15E148 CgateApp/1.0')
        self.assertContains(in_app, 'data-testid="save-tag-pdf"')
        self.assertNotContains(in_app, 'formtarget')

    def test_save_and_open_pdf(self):
        response = self.client.post(self.edit, {**self.form_data(), 'then': 'pdf'})
        self.assertRedirects(response, self.pdf, fetch_redirect_response=False)
        self.assertTrue(DoorTag.objects.filter(horse=self.horse).exists())

    def test_a_tag_needs_a_name(self):
        response = self.client.post(self.edit, self.form_data(name='  '))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(DoorTag.objects.exists())

    def test_colours_of_an_owner_not_on_the_horse_cannot_be_chosen(self):
        other = RacingColours.objects.create(owner=Owner.objects.create(name='Someone else'), body='black')
        response = self.client.post(self.edit, self.form_data(colours_choice=str(other.pk)))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(DoorTag.objects.exists())

    def test_no_colours(self):
        self.client.post(self.edit, self.form_data(colours_choice='none'))
        self.assertFalse(DoorTag.objects.get().show_colours)
        self.assertNotContains(self.client.get(self.edit), 'data-testid="tag-colours-words"')

    def test_the_preview_shows_the_form_and_saves_nothing(self):
        response = self.client.post(self.preview, self.form_data(name='Star of the Hedge', notes='Kicks'))
        self.assertContains(response, 'id="tag-preview"')
        self.assertContains(response, 'STAR OF THE HEDGE')
        self.assertContains(response, 'Kicks')
        self.assertContains(response, '<svg')
        self.assertFalse(DoorTag.objects.exists())

    def test_the_preview_with_no_colours_has_no_drawing(self):
        response = self.client.post(self.preview, self.form_data(colours_choice='none'))
        self.assertNotContains(response, '<svg')

    def test_the_preview_is_post_only(self):
        self.assertEqual(self.client.get(self.preview).status_code, 405)

    def test_the_pdf(self):
        response = self.client.get(self.pdf)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('inline', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF'))
        for query in ('?size=C7&sheet=a4', '?size=XX&sheet=yy'):
            with self.subTest(query=query):
                self.assertTrue(self.client.get(self.pdf + query).content.startswith(b'%PDF'))

    def test_view_access_prints_and_cannot_change(self):
        self.client.force_login(make_user_with_access('viewer', horses='view'))
        self.assertEqual(self.client.get(self.pdf).status_code, 200)
        self.assertEqual(self.client.get(self.edit).status_code, 302)
        self.assertEqual(self.client.post(self.edit, self.form_data(box='Box 4')).status_code, 403)
        self.assertEqual(self.client.post(self.preview, self.form_data()).status_code, 403)
        self.assertNotContains(self.client.get(self.horse_page), self.edit)
        self.assertFalse(DoorTag.objects.exists())

    def test_no_access_gets_nothing(self):
        self.client.force_login(make_user_with_access('nobody', owners='view'))
        for url in (self.edit, self.pdf):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)
        self.assertEqual(self.client.post(self.preview, self.form_data()).status_code, 403)

    @override_settings(RACING_ENABLED=False)
    def test_with_racing_off_nothing_shows(self):
        self.assertNotContains(self.client.get(self.horse_page), self.edit)
        self.assertEqual(self.client.get(self.edit).status_code, 404)
        self.assertEqual(self.client.post(self.preview, self.form_data()).status_code, 404)
        self.assertEqual(self.client.get(self.pdf).status_code, 404)


@override_settings(ORGANISATION_SCOPE='quiet')
class DoorTagTwoYardTests(TestCase):
    def test_a_yard_cannot_open_or_change_another_yard_s_door_tag(self):
        from core.models import Horse

        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Yard B', slug='yard-b', racing_enabled=True)
        with organisation_context(yard_a):
            horse = Horse.objects.create(name='Yard A horse')
            DoorTag.objects.create(horse=horse, notes='Kicks')
        with organisation_context(yard_b):
            admin_b = make_admin('admin-b')
        self.client.force_login(admin_b)
        with patch('organisations.middleware.organisation_id_for_request', return_value=yard_b.pk):
            for name in ('door_tag_edit', 'door_tag_pdf'):
                self.assertEqual(self.client.get(reverse(f'racing:{name}', args=[horse.pk])).status_code, 404)
            for name in ('door_tag_edit', 'door_tag_preview'):
                response = self.client.post(reverse(f'racing:{name}', args=[horse.pk]),
                                            {'name': 'Taken', 'size': 'C6', 'sheet': 'tag', 'notes': 'Changed'})
                self.assertEqual(response.status_code, 404, name)
        with organisation_context(yard_a):
            self.assertEqual(DoorTag.objects.get().notes, 'Kicks')


# --- many tags (docs/DOOR_TAGS_PLAN.md, step 3) --------------------------------

class YardMixin:
    """A barn with 3 stables, 3 horses in it and 1 horse in a field."""

    def make_yard(self):
        from core.models import Horse, Location, Placement, RateType, Stable, StableStay

        self.owner = Owner.objects.create(name='The Bramble Partnership')
        rate = RateType.objects.create(name='Full', daily_rate=40)
        self.barn = Location.objects.create(name='Top barn', location_type=Location.LocationType.BARN)
        self.field = Location.objects.create(name='Long field')
        stables = [Stable.objects.create(location=self.barn, label=str(n), position=n) for n in (1, 2, 3)]
        self.horses = {}
        # Names not in box order: the print must follow the boxes.
        for name, stable in (('Zest', stables[0]), ('Apple', stables[2]), ('Mint', stables[1])):
            horse = Horse.objects.create(name=name)
            Placement.objects.create(horse=horse, owner=self.owner, location=self.barn, rate_type=rate,
                                     start_date=date(2026, 1, 1))
            StableStay.objects.create(horse=horse, stable=stable, start_date=date(2026, 1, 1))
            self.horses[name] = horse
        horse = Horse.objects.create(name='Clover')
        Placement.objects.create(horse=horse, owner=self.owner, location=self.field, rate_type=rate,
                                 start_date=date(2026, 1, 1))
        self.horses['Clover'] = horse


class BoxOrderTests(YardMixin, TestCase):
    def test_stables_first_in_their_order_then_the_rest_by_name(self):
        from core.models import Horse

        from .door_tags import in_box_order

        self.make_yard()
        extra = Horse.objects.create(name='Bramble')
        names = [h.name for h in in_box_order(list(self.horses.values()) + [extra])]
        self.assertEqual(names, ['Zest', 'Mint', 'Apple', 'Bramble', 'Clover'])


class DoorTagSettingsTests(TestCase):
    def setUp(self):
        from core.models import Horse

        self.horse = Horse.objects.create(name='Hedgerow Star')
        self.client.force_login(make_admin())
        self.page = reverse('racing:door_tag_settings')

    def test_the_defaults_with_no_row_and_nothing_written(self):
        from .models import DoorTagSettings

        defaults = DoorTagSettings.load()
        self.assertEqual((defaults.size, defaults.sheet, defaults.show_qr), ('C6', 'tag', False))
        self.assertFalse(DoorTagSettings.objects.exists())

    def test_a_new_tag_starts_with_the_yard_s_size_and_paper(self):
        from .door_tags import tag_of
        from .models import DoorTagSettings

        DoorTagSettings(size='C7', sheet='a4').save()
        tag = tag_of(self.horse)
        self.assertEqual((tag.size, tag.sheet), ('C7', 'a4'))

    def test_saving_the_settings_keeps_one_row(self):
        from .models import DoorTagSettings

        for size in ('A5', 'DL'):
            response = self.client.post(self.page, {'size': size, 'sheet': 'a4', 'show_qr': 'on'})
            self.assertRedirects(response, reverse('app_settings') + '#set-door-tags',
                                 fetch_redirect_response=False)
        row = DoorTagSettings.objects.get()
        self.assertEqual((row.size, row.sheet, row.show_qr), ('DL', 'a4', True))

    def test_the_settings_page_has_a_door_tags_card(self):
        response = self.client.get(reverse('app_settings'))
        self.assertContains(response, 'data-testid="door-tag-settings-card"')
        self.assertContains(response, self.page)

    def test_only_full_access_to_settings_changes_them(self):
        from .models import DoorTagSettings

        self.client.force_login(make_user_with_access('office', horses='full'))
        self.assertEqual(self.client.get(self.page).status_code, 302)
        self.assertEqual(self.client.post(self.page, {'size': 'A5', 'sheet': 'tag'}).status_code, 403)
        self.assertFalse(DoorTagSettings.objects.exists())

    @override_settings(RACING_ENABLED=False)
    def test_with_racing_off_there_are_no_settings(self):
        self.assertNotContains(self.client.get(reverse('app_settings')), 'door-tag-settings-card')
        self.assertEqual(self.client.get(self.page).status_code, 404)


class QrTests(SimpleTestCase):
    def content(self, **fields):
        from .door_tag_pdf import TagContent

        return TagContent(name='Hedgerow Star', qr_url='https://yard.example/horses/1/', **fields)

    def test_a_qr_code_only_on_tags_100_mm_high_or_more(self):
        from .door_tag_pdf import SIZES, layout_for_size, render

        for size, (_label, _w, height) in SIZES.items():
            with self.subTest(size=size):
                self.assertEqual(layout_for_size(self.content(), size).qr, height >= 100)
                self.assertTrue(render([self.content(notes='Kicks')], size, 'tag').startswith(b'%PDF'))

    def test_the_screen_qr_code_is_squares_only(self):
        from .templatetags.racing_tags import qr_svg

        svg = qr_svg('https://yard.example/horses/1/?a=<b>')
        self.assertTrue(svg.startswith('<svg'))
        self.assertNotIn('yard.example', svg)
        self.assertEqual(qr_svg(''), '')


def page_mm(pdf):
    """The width and height of the first page of ``pdf``, in whole mm."""
    width, height = re.search(rb'/MediaBox \[\s*0 0 ([\d.]+) ([\d.]+)\s*\]', pdf).groups()
    return round(float(width) / 72 * 25.4), round(float(height) / 72 * 25.4)


class ManyTagsViewTests(YardMixin, TestCase):
    def setUp(self):
        self.make_yard()
        self.client.force_login(make_admin())
        self.print = reverse('racing:door_tags_print')
        self.pdf = reverse('racing:door_tags_pdf')
        self.popup = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}

    def test_the_barn_page_has_door_tags(self):
        response = self.client.get(reverse('location_detail', args=[self.barn.pk]))
        self.assertContains(response, f'{self.print}?location={self.barn.pk}')
        response = self.client.get(reverse('location_detail', args=[self.field.pk]))
        self.assertNotContains(response, 'data-testid="location-door-tags"')

    def test_the_horse_list_bulk_bar_offers_door_tags(self):
        response = self.client.get(reverse('horse_list'))
        self.assertContains(response, '<option value="door_tags">Print door tags</option>', html=True)
        self.assertContains(response, 'data-testid="bulk-door-tags"')

    def test_the_barn_print_lists_the_horses_in_box_order(self):
        response = self.client.get(self.print, {'location': self.barn.pk}, **self.popup)
        self.assertNotContains(response, '<html')
        self.assertContains(response, '3 tags')
        self.assertContains(response, 'Zest, Mint, Apple')
        self.assertContains(response, f'name="location" value="{self.barn.pk}"')
        self.assertContains(response, '<option value="C6" selected>', html=False)

    def test_the_print_page_for_a_direct_visit(self):
        response = self.client.get(self.print, {'location': self.barn.pk})
        self.assertContains(response, 'Print door tags')
        self.assertContains(response, '<html')

    def test_the_selected_horses(self):
        ids = [self.horses['Clover'].pk, self.horses['Mint'].pk]
        response = self.client.get(self.print, {'horse_ids': ids}, **self.popup)
        self.assertContains(response, '2 tags')
        self.assertContains(response, 'Mint, Clover')

    def test_all_the_horses(self):
        response = self.client.get(self.print, {'all': '1'}, **self.popup)
        self.assertContains(response, '4 tags')

    def test_no_horses_named_is_not_found(self):
        self.assertEqual(self.client.get(self.print).status_code, 404)
        self.assertEqual(self.client.get(self.pdf).status_code, 404)
        self.assertEqual(self.client.get(self.pdf, {'horse_ids': ['999999']}).status_code, 404)

    def test_the_pdf_of_a_barn(self):
        from .models import DoorTagSettings

        response = self.client.get(self.pdf, {'location': self.barn.pk, 'size': 'C7', 'sheet': 'a4'})
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('Top barn', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF'))
        self.assertEqual(page_mm(response.content), (297, 210))  # A4, landscape: 4 C7 tags
        self.assertEqual(DoorTagSettings.objects.get().printed_many_on, date.today())

    def test_one_tag_on_each_page_is_the_size_of_the_tag(self):
        response = self.client.get(self.pdf, {'horse_ids': [self.horses['Zest'].pk], 'size': 'C7', 'sheet': 'tag'})
        self.assertEqual(page_mm(response.content), (114, 81))

    def test_too_many_horses(self):
        with patch('racing.views.MOST_TAGS', 2):
            response = self.client.get(self.print, {'location': self.barn.pk}, **self.popup)
            self.assertContains(response, 'More than 2 horses')
            self.assertEqual(self.client.get(self.pdf, {'location': self.barn.pk}).status_code, 400)

    def test_with_the_qr_code_on(self):
        from .models import DoorTagSettings

        DoorTagSettings(show_qr=True).save()
        horse = self.horses['Zest']
        response = self.client.get(reverse('racing:door_tag_edit', args=[horse.pk]))
        self.assertContains(response, 'data-testid="tag-qr"')
        response = self.client.get(self.pdf, {'location': self.barn.pk})
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_view_access_prints(self):
        self.client.force_login(make_user_with_access('viewer', horses='view', locations='view'))
        self.assertEqual(self.client.get(self.print, {'location': self.barn.pk}).status_code, 200)
        self.assertEqual(self.client.get(self.pdf, {'location': self.barn.pk}).status_code, 200)

    def test_no_access_gets_nothing(self):
        self.client.force_login(make_user_with_access('nobody', owners='view'))
        self.assertEqual(self.client.get(self.print, {'location': self.barn.pk}).status_code, 302)
        self.assertEqual(self.client.get(self.pdf, {'location': self.barn.pk}).status_code, 302)

    @override_settings(RACING_ENABLED=False)
    def test_with_racing_off_nothing_shows(self):
        response = self.client.get(reverse('location_detail', args=[self.barn.pk]))
        self.assertNotContains(response, 'data-testid="location-door-tags"')
        self.assertNotContains(self.client.get(reverse('horse_list')), 'value="door_tags"')
        self.assertEqual(self.client.get(self.print, {'all': '1'}).status_code, 404)
        self.assertEqual(self.client.get(self.pdf, {'all': '1'}).status_code, 404)


class JanuaryReminderTests(YardMixin, TestCase):
    def setUp(self):
        self.make_yard()
        self.user = make_admin()

    def items(self, day):
        from core.dashboard.attention import collect

        return [item for item in collect(self.user, today=day) if item.kind == 'door_tags']

    def test_a_yard_with_no_door_tags_gets_no_reminder(self):
        self.assertEqual(self.items(date(2027, 1, 3)), [])

    def test_the_first_week_of_january_only(self):
        DoorTag.objects.create(horse=self.horses['Zest'])
        for day, shown in ((date(2026, 12, 31), False), (date(2027, 1, 1), True),
                           (date(2027, 1, 7), True), (date(2027, 1, 8), False)):
            with self.subTest(day=day):
                self.assertEqual(len(self.items(day)), int(shown))
        item = self.items(date(2027, 1, 3))[0]
        self.assertEqual(item.key, 'door-tags-2027')
        self.assertIn('?all=1', item.url)

    def test_a_print_of_many_tags_this_year_stops_it(self):
        self.client.force_login(self.user)
        RacingColours.objects.create(owner=self.owner, body='royal_blue')
        with patch('django.utils.timezone.localdate', return_value=date(2026, 12, 20)):
            self.client.get(reverse('racing:door_tags_pdf'), {'location': self.barn.pk})
        self.assertEqual(len(self.items(date(2027, 1, 3))), 1)
        with patch('django.utils.timezone.localdate', return_value=date(2027, 1, 2)):
            self.client.get(reverse('racing:door_tags_pdf'), {'location': self.barn.pk})
        self.assertEqual(self.items(date(2027, 1, 3)), [])

    @override_settings(RACING_ENABLED=False)
    def test_with_racing_off_there_is_no_reminder(self):
        DoorTag.objects.create(horse=self.horses['Zest'])
        self.assertEqual(self.items(date(2027, 1, 3)), [])

    def test_the_notification_topic_shows_only_while_racing_is_on(self):
        from notifications import topics

        topic = topics.of_kind('door_tags')
        self.assertEqual(topic.key, 'door_tags')
        self.assertTrue(topics.may_get(self.user, topic))
        with override_settings(RACING_ENABLED=False):
            self.assertFalse(topics.may_get(self.user, topic))


@override_settings(ORGANISATION_SCOPE='quiet')
class ManyTagsTwoYardTests(TestCase):
    def test_a_yard_cannot_print_another_yard_s_barn_or_horses(self):
        from core.models import Horse, Location

        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Yard B', slug='yard-b', racing_enabled=True)
        with organisation_context(yard_a):
            barn = Location.objects.create(name='Yard A barn', location_type=Location.LocationType.BARN)
            horse = Horse.objects.create(name='Yard A horse')
        with organisation_context(yard_b):
            admin_b = make_admin('admin-b')
        self.client.force_login(admin_b)
        with patch('organisations.middleware.organisation_id_for_request', return_value=yard_b.pk):
            for name in ('door_tags_print', 'door_tags_pdf'):
                url = reverse(f'racing:{name}')
                self.assertEqual(self.client.get(url, {'location': barn.pk}).status_code, 404, name)
            self.assertEqual(self.client.get(reverse('racing:door_tags_pdf'), {'horse_ids': [horse.pk]}).status_code, 404)
            response = self.client.get(reverse('racing:door_tags_print'), {'horse_ids': [horse.pk]},
                                       HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')
            self.assertContains(response, 'No horses to print.')
            self.assertNotContains(response, 'Yard A horse')


# --- the racing switch for each yard (organisations/modules.py) ---------------

class YardSwitchTests(YardMixin, TestCase):
    """Racing off for the yard (only platform staff change it): the same
    as the server switch off, for this yard only."""

    def setUp(self):
        from django.core.cache import cache

        # The switch is cached for each yard; the test database rolls back,
        # the cache does not.
        cache.clear()
        self.addCleanup(cache.clear)
        self.make_yard()
        self.user = make_admin()
        self.client.force_login(self.user)
        self.yard = Organisation.objects.default()
        self.yard.racing_enabled = False
        self.yard.save()

    def test_racing_off_for_the_yard_hides_every_page(self):
        horse = self.horses['Zest']
        RacingColours.objects.create(owner=self.owner, body='royal_blue')
        DoorTag.objects.create(horse=horse)
        self.assertNotContains(self.client.get(reverse('owner_detail', args=[self.owner.pk])), 'racing-colours-card')
        self.assertNotContains(self.client.get(reverse('horse_detail', args=[horse.pk])),
                               reverse('racing:door_tag_edit', args=[horse.pk]))
        self.assertNotContains(self.client.get(reverse('location_detail', args=[self.barn.pk])),
                               'data-testid="location-door-tags"')
        self.assertNotContains(self.client.get(reverse('horse_list')), 'value="door_tags"')
        settings_page = self.client.get(reverse('app_settings'))
        self.assertNotContains(settings_page, 'door-tag-settings-card')
        # The yard's own people have no switch: only platform staff.
        self.assertNotContains(settings_page, 'racing_enabled')
        for url in (
            reverse('racing:colours_edit', args=[self.owner.pk]),
            reverse('racing:door_tag_edit', args=[horse.pk]),
            reverse('racing:door_tag_pdf', args=[horse.pk]),
            reverse('racing:door_tag_settings'),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(reverse('racing:door_tags_pdf'), {'all': '1'}).status_code, 404)

    def test_no_january_reminder_and_no_notification_topic(self):
        from core.dashboard.attention import collect
        from notifications import topics

        DoorTag.objects.create(horse=self.horses['Zest'])
        items = [item for item in collect(self.user, today=date(2027, 1, 3)) if item.kind == 'door_tags']
        self.assertEqual(items, [])
        self.assertFalse(topics.may_get(self.user, topics.BY_KEY['door_tags']))

    def test_switched_on_again_it_all_comes_back(self):
        self.yard.racing_enabled = True
        self.yard.save()
        self.assertContains(self.client.get(reverse('owner_detail', args=[self.owner.pk])), 'racing-colours-card')
        self.assertEqual(self.client.get(reverse('racing:colours_edit', args=[self.owner.pk])).status_code, 200)


@override_settings(ORGANISATION_SCOPE='quiet')
class YardSwitchTwoYardTests(TestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.addCleanup(cache.clear)

    def test_each_yard_has_its_own_switch(self):
        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        self.assertTrue(yard_a.racing_enabled)
        self.assertFalse(yard_b.racing_enabled)  # a new yard starts with racing off
        with organisation_context(yard_a):
            owner_a = Owner.objects.create(name='Yard A owner')
            admin_a = make_admin('admin-a')
        with organisation_context(yard_b):
            owner_b = Owner.objects.create(name='Yard B owner')
            admin_b = make_admin('admin-b')
        for admin, yard, owner, status in ((admin_a, yard_a, owner_a, 200), (admin_b, yard_b, owner_b, 404)):
            self.client.force_login(admin)
            with self.subTest(yard=yard.name), \
                    patch('organisations.middleware.organisation_id_for_request', return_value=yard.pk):
                self.assertEqual(self.client.get(reverse('racing:colours_edit', args=[owner.pk])).status_code, status)
