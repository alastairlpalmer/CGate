"""The photo viewer (templates/includes/_photo_lightbox.html,
static/js/lightbox.js): a dark stage and a details panel.

The browser test e2e/tests/photo_viewer.js checks what it does. These tests
check what the server gives it.
"""

import json
import re
import shutil
import tempfile
from html import unescape
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core import photo_details
from core.models import Horse, HorsePhoto
from core.roles_testutils import make_admin
from core.views.horses import _photo_viewer_details, _preview_gallery

MEDIA = tempfile.mkdtemp()


def jpeg(name='a.jpg'):
    import io

    from PIL import Image
    data = io.BytesIO()
    Image.new('RGB', (40, 30), (120, 90, 60)).save(data, 'JPEG')
    return SimpleUploadedFile(name, data.getvalue(), content_type='image/jpeg')


class ViewerTemplateTests(TestCase):
    """The parts of the viewer are on each page, once."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin('viewer-admin')

    def setUp(self):
        self.client.force_login(self.user)
        self.body = self.client.get(reverse('dashboard')).content.decode()

    def test_it_is_one_dialog_with_a_stage_and_a_panel(self):
        self.assertEqual(self.body.count('id="lightbox-panel"'), 1)
        dialog = re.search(r'<div id="lightbox-panel"[^>]*>', self.body).group(0)
        self.assertIn('role="dialog"', dialog)
        self.assertIn('aria-modal="true"', dialog)
        self.assertIn('aria-labelledby="lightbox-title"', dialog)
        self.assertIn('class="lb-stage"', self.body)
        self.assertIn('<aside class="lb-panel"', self.body)

    def test_each_control_has_a_name(self):
        for name in ('Close photo', 'Close', 'Make the photo smaller', 'Make the photo larger',
                     'Download the photo', 'Previous photo', 'Next photo'):
            with self.subTest(control=name):
                self.assertIn(f'aria-label="{name}"', self.body)

    def test_the_download_link_is_not_boosted(self):
        link = re.search(r'<a class="lb-btn"[^>]*>', self.body).group(0)
        self.assertIn('download', link)
        self.assertIn('hx-boost="false"', link)
        self.assertIn('rel="noopener"', link)

    def test_values_are_shown_as_text(self):
        """A caption or a detail comes from what a person typed. It must
        go in with x-text, not as HTML."""
        panel = self.body[self.body.index('<aside class="lb-panel"'):]
        panel = panel[:panel.index('</aside>')]
        self.assertNotIn('x-html', panel)
        self.assertIn('x-text="row.value"', panel)


class ViewerStylesTests(SimpleTestCase):
    def test_the_built_css_has_the_viewer(self):
        css = (Path(settings.BASE_DIR) / 'static' / 'css' / 'styles.css').read_text()
        for name in ('.lb-stage', '.lb-panel', '.lb-thumb', '.lb-img'):
            with self.subTest(rule=name):
                self.assertIn(name, css)
        # No browser gesture on the photo: a swipe is for the gallery.
        self.assertRegex(css, r'\.lb-pic\{[^}]*touch-action:none')


@override_settings(MEDIA_ROOT=MEDIA)
class PhotoDetailsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin('photo-admin')
        cls.user.first_name, cls.user.last_name = 'Pat', 'Groom'
        cls.user.save()
        cls.horse = Horse.objects.create(name='Viewer Horse')
        cls.photo = HorsePhoto.objects.create(
            horse=cls.horse, image=jpeg(), category=HorsePhoto.Category.ARRIVAL,
            caption='Left <b>fore</b>', uploaded_by=cls.user)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def test_rows_for_a_photo(self):
        rows = {row['label']: row['value'] for row in _photo_viewer_details(self.photo)}
        self.assertEqual(rows['Type'], 'Arrival / check-in')
        self.assertRegex(rows['Date'], r'^\d{1,2} \w{3} \d{4}$')
        self.assertEqual(rows['Note'], 'Left <b>fore</b>')
        self.assertEqual(rows['Added by'], 'Pat Groom')

    def test_no_empty_rows(self):
        photo = HorsePhoto(horse=self.horse, category=HorsePhoto.Category.OTHER)
        photo.uploaded_at = self.photo.uploaded_at
        self.assertEqual([row['label'] for row in _photo_viewer_details(photo)], ['Type', 'Date'])

    def test_the_horse_page_gives_the_rows_to_the_viewer(self):
        self.client.force_login(self.user)
        body = self.client.get(reverse('horse_detail', args=[self.horse.pk])).content.decode()
        raw = re.search(r'data-lightbox-details="([^"]*)"', body).group(1)
        # The note has HTML letters in it: the attribute must hold them as text.
        self.assertNotIn('<b>', raw)
        rows = json.loads(unescape(raw))
        self.assertIn({'label': 'Note', 'value': 'Left <b>fore</b>'}, rows)
        self.assertIn({'label': 'Type', 'value': 'Arrival / check-in'}, rows)

    def test_the_preview_gives_the_rows_too(self):
        gallery = _preview_gallery(self.horse)
        self.assertEqual(len(gallery), 1)
        self.assertEqual(gallery[0]['details'][0], {'label': 'Type', 'value': 'Arrival / check-in'})


class RowsTests(SimpleTestCase):
    def test_a_pair_with_no_value_is_left_out(self):
        self.assertEqual(
            photo_details.rows(('Type', 'Vet visit'), ('Note', ''), ('Time', None)),
            [{'label': 'Type', 'value': 'Vet visit'}])

    def test_a_link_is_kept_only_when_it_is_given(self):
        self.assertEqual(
            photo_details.rows(('Injury', 'Cut', '/health/injuries/3/'), ('Day', 'Day 2', '')),
            [{'label': 'Injury', 'value': 'Cut', 'href': '/health/injuries/3/'}, {'label': 'Day', 'value': 'Day 2'}])


class ProfilePhotoDetailsTests(SimpleTestCase):
    def test_rows_for_the_profile_photo(self):
        from core.templatetags.ui_extras import horse_viewer_details
        horse = Horse(name='Row Horse', color=Horse.Color.choices[0][0], sex=Horse.Sex.choices[0][0])
        rows = json.loads(horse_viewer_details(horse))
        self.assertEqual([row['label'] for row in rows], ['Colour', 'Sex'])
        self.assertEqual(rows[0]['value'], Horse.Color.choices[0][1])
