"""The round picture beside an owner's name (docs/OWNER_PICTURES.md)."""

import importlib
import io
import os
import re
import zipfile
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import clear_url_caches, reverse
from PIL import Image

from core import gdpr
from core.images import OWNER_PICTURE_SIZE, make_owner_picture
from core.models import Owner
from core.owner_pictures import LETTER_COLOURS, OTHER, OTHER_COLOUR, Picture, initial, letter_colour, picture_of
from core.roles_testutils import make_admin, make_user_with_access
from organisations.context import organisation_context
from organisations.models import Organisation
from racing.models import RacingColours
from racing.silks import COLOURS, Silks, token_svg

SHEET = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


def image_bytes(size=(600, 600), mode='RGB', colour=(120, 80, 50), fmt='JPEG'):
    buffer = io.BytesIO()
    Image.new(mode, size, colour).save(buffer, format=fmt)
    return buffer.getvalue()


def upload(name='photo.jpg', **kwargs):
    fmt = 'PNG' if name.endswith('.png') else 'JPEG'
    content_type = 'image/png' if fmt == 'PNG' else 'image/jpeg'
    return SimpleUploadedFile(name, image_bytes(fmt=fmt, **kwargs), content_type=content_type)


def contrast_with_white(hex_colour):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    luminance = 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
    return 1.05 / (luminance + 0.05)


class LetterTests(SimpleTestCase):
    def test_the_first_letter_of_the_first_name(self):
        cases = {
            'Mrs Sophie Ashdown': 'S',
            'Mr Adam and Aurora Banks': 'A',
            'Mrs. Tamsin Vale': 'T',
            'Dr Tom Fairley': 'T',
            'The Bramble Partnership': 'B',
            'JP Doyle': 'J',
            'ned carver': 'N',
            '(Kestrel) Syndicate': 'K',
            'Mr': 'M',
            '': '?',
            '  ': '?',
            '2 Oaks Ltd': '2',
        }
        for name, letter in cases.items():
            self.assertEqual(initial(name), letter, name)

    def test_each_letter_has_always_the_same_colour(self):
        self.assertEqual(letter_colour('A'), 0)
        self.assertEqual(letter_colour('a'), letter_colour('A'))
        self.assertEqual(letter_colour('N'), letter_colour('A'))
        self.assertEqual(letter_colour('M'), 12)
        self.assertEqual(letter_colour('Z'), 12)
        self.assertNotEqual(letter_colour('A'), letter_colour('B'))

    def test_a_letter_with_an_accent_has_the_colour_of_the_letter(self):
        self.assertEqual(letter_colour('É'), letter_colour('E'))

    def test_a_digit_or_a_sign_has_the_other_colour(self):
        self.assertEqual(letter_colour('2'), OTHER)
        self.assertEqual(letter_colour('?'), OTHER)

    def test_white_text_is_easy_to_read_on_each_colour(self):
        for colour in (*LETTER_COLOURS, OTHER_COLOUR):
            self.assertGreaterEqual(contrast_with_white(colour), 4.5, colour)

    def test_the_picture_has_the_colour_of_its_letter(self):
        self.assertEqual(Picture('letter', letter='A', colour=0).background, LETTER_COLOURS[0])
        self.assertEqual(Picture('letter', letter='L', colour=11).background, '#6E4B3A')
        self.assertEqual(Picture('letter', letter='7', colour=OTHER).background, OTHER_COLOUR)


class TokenTests(SimpleTestCase):
    def test_the_colours_in_a_circle(self):
        silks = Silks(body='royal_blue', body_design='chevron', body_design_colour='white', sleeves='red', cap='white')
        svg = token_svg(silks, prefix='t1')
        self.assertTrue(svg.startswith('<svg'))
        self.assertIn('<clipPath id="t1-round"><circle', svg)
        self.assertIn('aria-label="Royal blue, white chevron, red sleeves, white cap"', svg)
        allowed = {hex_value.upper() for _label, hex_value in COLOURS.values()} | {'#EEF1EC', '#2B2B2B'}
        for colour in re.findall(r'#[0-9A-Fa-f]{6}', svg):
            self.assertIn(colour.upper(), allowed)

    def test_two_drawings_have_their_own_clip_ids(self):
        silks = Silks(body='red')
        self.assertNotEqual(re.findall(r'id="([^"]+)"', token_svg(silks)),
                            re.findall(r'id="([^"]+)"', token_svg(silks)))


class MakePictureTests(SimpleTestCase):
    def open(self, content):
        return Image.open(io.BytesIO(content.read()))

    def test_a_photo_fills_the_square(self):
        picture = self.open(make_owner_picture(upload(size=(800, 700))))
        self.assertEqual(picture.size, (OWNER_PICTURE_SIZE, OWNER_PICTURE_SIZE))
        self.assertEqual(picture.format, 'JPEG')
        self.assertEqual(picture.getpixel((2, 2))[0] // 10, 12)  # the photo, to the corner

    def test_a_wide_logo_fits_inside_the_circle_on_white(self):
        picture = self.open(make_owner_picture(upload(size=(900, 300), colour=(20, 90, 40))))
        self.assertEqual(picture.size, (OWNER_PICTURE_SIZE, OWNER_PICTURE_SIZE))
        middle = OWNER_PICTURE_SIZE // 2
        self.assertLess(picture.getpixel((middle, middle))[1], 120)        # the logo
        self.assertGreater(min(picture.getpixel((middle, 5))), 240)        # white above it
        self.assertGreater(min(picture.getpixel((8, middle))), 240)        # inside the circle at the sides

    def test_a_see_through_part_becomes_white(self):
        logo = upload('logo.png', size=(600, 600), mode='RGBA', colour=(0, 0, 0, 0))
        picture = self.open(make_owner_picture(logo))
        self.assertGreater(min(picture.getpixel((10, 10))), 240)

    def test_a_file_that_is_not_a_picture_gives_none(self):
        self.assertIsNone(make_owner_picture(SimpleUploadedFile('x.jpg', b'not a picture')))

    def test_no_exif_is_kept(self):
        buffer = io.BytesIO()
        exif = Image.Exif()
        exif[0x010F] = 'CameraMaker'
        Image.new('RGB', (500, 500), (10, 10, 10)).save(buffer, format='JPEG', exif=exif)
        picture = self.open(make_owner_picture(SimpleUploadedFile('p.jpg', buffer.getvalue())))
        self.assertEqual(dict(picture.getexif()), {})


class PictureOfTests(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create(name='Mrs Tamsin Vale')

    def add_colours(self):
        return RacingColours.objects.create(owner=self.owner, body='white', body_design='sash',
                                            body_design_colour='red', sleeves='red', cap='red')

    def test_the_letter_when_there_is_nothing_else(self):
        picture = picture_of(self.owner)
        self.assertEqual((picture.kind, picture.letter, picture.colour), ('letter', 'T', letter_colour('T')))

    def test_the_colours_when_there_is_no_picture(self):
        colours = self.add_colours()
        picture = picture_of(Owner.objects.get(pk=self.owner.pk))
        self.assertEqual(picture.kind, 'colours')
        self.assertIn('<svg', picture.svg)
        self.assertEqual(picture.title, colours.words)

    @override_settings(RACING_ENABLED=False)
    def test_with_racing_off_the_letter_shows_and_not_the_colours(self):
        self.add_colours()
        self.assertEqual(picture_of(Owner.objects.get(pk=self.owner.pk)).kind, 'letter')

    def test_a_picture_shows_before_the_colours(self):
        self.add_colours()
        self.owner.picture.save('p.jpg', ContentFile(image_bytes()), save=True)
        self.addCleanup(self.owner.picture.delete, save=False)
        picture = picture_of(Owner.objects.get(pk=self.owner.pk))
        self.assertEqual(picture.kind, 'picture')
        self.assertIn('/owners/pictures/', picture.url)


class PictureViewTests(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create(name='Hollow Oak Stud Ltd')
        self.client.force_login(make_admin())
        self.url = reverse('owner_picture', args=[self.owner.pk])

    def tearDown(self):
        owner = Owner.objects.get(pk=self.owner.pk)
        if owner.picture:
            owner.picture.delete(save=False)

    def post(self, data, **extra):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(self.url, data, **extra)

    def test_the_owner_page_opens_the_form_in_the_sheet(self):
        response = self.client.get(reverse('owner_detail', args=[self.owner.pk]))
        self.assertContains(response, f'hx-get="{self.url}" hx-target="#popup-body"')
        self.assertContains(response, 'data-popup-title="Picture for Hollow Oak Stud Ltd"')

    def test_the_sheet_and_the_page(self):
        sheet = self.client.get(self.url, **SHEET)
        self.assertContains(sheet, 'data-testid="owner-picture-form"')
        self.assertContains(sheet, 'class="popup-footer"')
        self.assertContains(sheet, 'Add a picture or logo')
        self.assertNotContains(sheet, '<html')
        page = self.client.get(self.url)
        self.assertContains(page, 'Picture for Hollow Oak Stud Ltd')
        self.assertContains(page, 'class="form-footer"')

    def test_a_save_in_the_sheet_keeps_a_small_square_jpeg_in_the_yard_folder(self):
        response = self.post({'picture': upload(size=(1200, 900))}, **SHEET)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Trigger'], 'popup:saved')
        owner = Owner.objects.get(pk=self.owner.pk)
        self.assertRegex(owner.picture.name, rf'^org/{owner.organisation_id}/owners/pictures/owner-{owner.pk}-[0-9a-f]{{8}}\.jpg$')
        with owner.picture.open('rb') as fh:
            self.assertEqual(Image.open(fh).size, (OWNER_PICTURE_SIZE, OWNER_PICTURE_SIZE))

    def test_a_save_on_the_page_goes_to_the_owner(self):
        response = self.post({'picture': upload()})
        self.assertRedirects(response, reverse('owner_detail', args=[self.owner.pk]), fetch_redirect_response=False)

    def test_a_new_picture_deletes_the_old_file(self):
        self.post({'picture': upload()})
        first = Owner.objects.get(pk=self.owner.pk).picture.name
        self.post({'picture': upload(colour=(1, 2, 3))})
        second = Owner.objects.get(pk=self.owner.pk).picture.name
        self.assertNotEqual(first, second)
        storage = Owner._meta.get_field('picture').storage
        self.assertFalse(storage.exists(first))
        self.assertTrue(storage.exists(second))

    def test_remove(self):
        self.post({'picture': upload()})
        name = Owner.objects.get(pk=self.owner.pk).picture.name
        response = self.post({'remove': '1'}, **SHEET)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Owner.objects.get(pk=self.owner.pk).picture)
        self.assertFalse(Owner._meta.get_field('picture').storage.exists(name))

    def test_nothing_chosen(self):
        response = self.post({}, **SHEET)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Select a picture or a logo.')

    def test_a_file_that_is_not_a_picture(self):
        response = self.post({'picture': SimpleUploadedFile('logo.png', b'<html>', content_type='image/png')}, **SHEET)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Owner.objects.get(pk=self.owner.pk).picture)

    def test_a_change_of_picture_adds_no_history_row(self):
        before = self.owner.history.count()
        self.post({'picture': upload()})
        self.assertEqual(self.owner.history.count(), before)

    def test_view_access_sees_the_picture_and_cannot_change_it(self):
        self.client.force_login(make_user_with_access('viewer', owners='view'))
        page = self.client.get(reverse('owner_detail', args=[self.owner.pk]))
        self.assertContains(page, 'data-testid="owner-picture"')
        self.assertNotContains(page, 'data-testid="owner-picture-edit"')
        self.assertNotEqual(self.client.get(self.url).status_code, 200)
        self.post({'picture': upload()})
        self.assertFalse(Owner.objects.get(pk=self.owner.pk).picture)


@override_settings(ORGANISATION_SCOPE='quiet')
class TwoYardTests(TestCase):
    def test_a_yard_cannot_change_another_yard_s_owner(self):
        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        with organisation_context(yard_a):
            owner = Owner.objects.create(name='Yard A owner')
        with organisation_context(yard_b):
            admin_b = make_admin('admin-b')
        self.client.force_login(admin_b)
        url = reverse('owner_picture', args=[owner.pk])
        with patch('organisations.middleware.organisation_id_for_request', return_value=yard_b.pk):
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, {'picture': upload()}).status_code, 404)
        with organisation_context(yard_a):
            self.assertFalse(Owner.objects.get(pk=owner.pk).picture)


class ListTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin())

    def test_each_kind_shows_on_the_list(self):
        Owner.objects.create(name='Ms Lucy Moreton')
        with_colours = Owner.objects.create(name='Kestrel Syndicate')
        RacingColours.objects.create(owner=with_colours, body='black', body_design='diamond',
                                     body_design_colour='yellow', sleeves='yellow', cap='black')
        with_picture = Owner.objects.create(name='Hollow Oak Stud Ltd')
        with_picture.picture.save('p.jpg', ContentFile(image_bytes()), save=True)
        self.addCleanup(with_picture.picture.delete, save=False)
        response = self.client.get(reverse('owner_list'))
        kinds = re.findall(r'data-kind="(\w+)"', response.content.decode())
        # The table and the cards on a phone: two of each.
        self.assertEqual(sorted(set(kinds)), ['colours', 'letter', 'picture'])
        self.assertContains(response, 'style="background-color: #6E4B3A"')  # L
        words = RacingColours.objects.get(owner=with_colours).words
        self.assertContains(response, f'title="{words}"')

    def queries_for_list(self):
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(self.client.get(reverse('owner_list')).status_code, 200)
        return len(queries)

    def test_the_colours_of_more_owners_ask_no_more_queries(self):
        owner = Owner.objects.create(name='Owner 0')
        RacingColours.objects.create(owner=owner, body='red')
        one = self.queries_for_list()
        for number in range(1, 6):
            owner = Owner.objects.create(name=f'Owner {number}')
            RacingColours.objects.create(owner=owner, body='red')
        Owner.objects.create(name='No colours')
        self.assertEqual(self.queries_for_list(), one)

    def test_the_preview_pane_shows_the_picture(self):
        owner = Owner.objects.create(name='Rose Quinn')
        response = self.client.get(reverse('owner_preview', args=[owner.pk]),
                                   HTTP_HX_REQUEST='true', HTTP_HX_TARGET='owner-preview-body')
        self.assertContains(response, 'data-kind="letter"')
        self.assertContains(response, '>R</span>')


class MediaTests(TestCase):
    """SERVE_MEDIA: an owner's picture follows Owners access, or Invoices
    access (the invoice list's pane shows the owner)."""

    def setUp(self):
        import shutil
        import tempfile

        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        folder = os.path.join(self.media, 'org', '1', 'owners', 'pictures')
        os.makedirs(folder)
        with open(os.path.join(folder, 'p.jpg'), 'wb') as fh:
            fh.write(image_bytes())

    def get(self, user):
        import horse_management.urls as urls

        self.client.force_login(user)
        with override_settings(SERVE_MEDIA=True, DEBUG=False, MEDIA_ROOT=self.media):
            importlib.reload(urls)
            clear_url_caches()
            try:
                return self.client.get('/media/org/1/owners/pictures/p.jpg').status_code
            finally:
                importlib.reload(urls)
                clear_url_caches()

    def test_who_loads_the_picture(self):
        self.assertEqual(self.get(make_user_with_access('office', owners='view')), 200)
        self.assertEqual(self.get(make_user_with_access('accounts', invoices='view')), 200)
        self.assertEqual(self.get(make_user_with_access('groom', horses='view')), 403)


class PersonalDataTests(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create(name='Ms Hannah Ellis', is_archived=True)
        self.owner.picture.save('p.jpg', ContentFile(image_bytes()), save=True)
        self.name = self.owner.picture.name
        self.storage = Owner._meta.get_field('picture').storage

    def test_the_export_has_the_picture(self):
        archive = zipfile.ZipFile(io.BytesIO(gdpr.export_owner(self.owner)))
        self.assertIn('picture.jpg', archive.namelist())
        self.assertIn('picture.jpg', archive.read('README.txt').decode())

    def test_an_erasure_deletes_the_picture(self):
        with self.captureOnCommitCallbacks(execute=True):
            gdpr.erase_contact_details(self.owner)
        self.assertFalse(Owner.objects.get(pk=self.owner.pk).picture)
        self.assertFalse(self.storage.exists(self.name))

    def test_deleting_the_owner_deletes_the_picture(self):
        self.client.force_login(make_admin())
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse('owner_delete', args=[self.owner.pk]))
        self.assertFalse(Owner.objects.filter(pk=self.owner.pk).exists())
        self.assertFalse(self.storage.exists(self.name))
