"""Tests for horse photo avatar thumbnails."""

import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Horse, HorsePhoto
from core.tasks import refresh_photo_copies

TEMP_MEDIA = tempfile.mkdtemp(prefix='cgate-thumb-tests-')


def _photo(name="dobbin.jpg", size=(1600, 1200), color=(120, 90, 60)):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new('RGB', size, color).save(buffer, format='JPEG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ThumbnailTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def test_thumbnail_generated_on_save(self):
        horse = Horse.objects.create(name="Dobbin", photo=_photo())
        horse.refresh_from_db()
        self.assertTrue(horse.photo_thumb)
        from PIL import Image

        with horse.photo_thumb.open('rb') as fh:
            image = Image.open(fh)
            self.assertEqual(image.size, (320, 320))
        # Thumb is dramatically smaller than the original.
        self.assertLess(horse.photo_thumb.size, horse.photo.size)

    def test_no_photo_no_thumb(self):
        horse = Horse.objects.create(name="Plain")
        self.assertFalse(horse.photo_thumb)

    def test_photo_change_regenerates_thumb(self):
        horse = Horse.objects.create(name="Dobbin", photo=_photo())
        first_thumb = horse.photo_thumb.name
        horse.photo = _photo("new.jpg", color=(20, 200, 20))
        horse.save()
        horse.refresh_from_db()
        self.assertTrue(horse.photo_thumb)
        self.assertNotEqual(horse.photo_thumb.name, first_thumb)

    def test_clearing_photo_clears_thumb(self):
        horse = Horse.objects.create(name="Dobbin", photo=_photo())
        horse.photo = None
        horse.save()
        horse.refresh_from_db()
        self.assertFalse(horse.photo_thumb)

    def test_unrelated_save_does_not_touch_thumb(self):
        horse = Horse.objects.create(name="Dobbin", photo=_photo())
        thumb_name = horse.photo_thumb.name
        horse.notes = "changed"
        horse.save()
        horse.refresh_from_db()
        self.assertEqual(horse.photo_thumb.name, thumb_name)

    def test_update_fields_save_still_works(self):
        horse = Horse.objects.create(name="Dobbin", photo=_photo())
        horse.is_active = False
        horse.save(update_fields=['is_active'])
        horse.refresh_from_db()
        self.assertFalse(horse.is_active)
        self.assertTrue(horse.photo_thumb)

    def test_backfill_command(self):
        horse = Horse.objects.create(name="Dobbin", photo=_photo())
        # Simulate a pre-thumbnail record.
        Horse.objects.filter(pk=horse.pk).update(photo_thumb='')
        out = io.StringIO()
        call_command('generate_thumbnails', stdout=out, stderr=io.StringIO())
        horse.refresh_from_db()
        self.assertTrue(horse.photo_thumb)
        self.assertIn("Thumbnails generated: 1", out.getvalue())

    def test_avatar_partial_prefers_thumb(self):
        from core.roles_testutils import make_viewer
        self.client.force_login(make_viewer())
        horse = Horse.objects.create(name="Dobbin", photo=_photo())
        response = self.client.get(reverse("horse_list"))
        horse.refresh_from_db()
        self.assertContains(response, horse.photo_thumb.url)


def _two_colours(name='two.jpg', orientation=None):
    """A wide photo: red on the left, blue on the right."""
    from PIL import Image

    image = Image.new('RGB', (1600, 1200), (220, 20, 20))
    image.paste((20, 20, 220), (800, 0, 1600, 1200))
    exif = Image.Exif()
    if orientation:
        exif[0x0112] = orientation
    buffer = io.BytesIO()
    image.save(buffer, format='JPEG', exif=exif)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


def _open(field):
    from PIL import Image

    with field.open('rb') as fh:
        image = Image.open(fh)
        image.load()
    return image


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class WholePhotoTests(TestCase):
    """The horse page shows the whole photo; the small picture is a square
    that a person can move."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        from core.roles_testutils import make_admin
        self.client.force_login(make_admin())
        self.horse = Horse.objects.create(name='Willem', photo=_two_colours())
        self.url = reverse('horse_photo_frame', args=[self.horse.pk])

    def test_the_copy_keeps_the_shape_of_the_photo(self):
        self.horse.refresh_from_db()
        self.assertEqual(_open(self.horse.photo_display).size, (1280, 960))
        self.assertEqual((self.horse.photo_display_width, self.horse.photo_display_height), (1280, 960))

    def test_a_photo_taken_on_its_side_is_upright(self):
        horse = Horse.objects.create(name='Side', photo=_two_colours(orientation=6))
        self.assertEqual(_open(horse.photo_display).size, (960, 1280))
        photo = HorsePhoto.objects.create(horse=horse, image=_two_colours(orientation=6))
        self.assertEqual(_open(photo.thumb).size, (480, 640))

    def test_horse_page_shows_the_whole_photo(self):
        response = self.client.get(reverse('horse_detail', args=[self.horse.pk]))
        self.assertContains(response, f'src="{self.horse.photo_display.url}"')
        self.assertContains(response, 'width="1280" height="960"')
        self.assertContains(response, self.url)

    def test_horse_page_without_the_copy_shows_the_photo(self):
        Horse.objects.filter(pk=self.horse.pk).update(
            photo_display='', photo_display_width=None, photo_display_height=None)
        response = self.client.get(reverse('horse_detail', args=[self.horse.pk]))
        self.assertContains(response, f'<img src="{self.horse.photo.url}"')
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_move_the_small_picture(self):
        old_name = self.horse.photo_thumb.name
        storage = self.horse.photo_thumb.storage
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.url, {'x': '90', 'y': '50', 'zoom': '200'})
        self.assertRedirects(response, reverse('horse_detail', args=[self.horse.pk]))
        self.horse.refresh_from_db()
        self.assertEqual((self.horse.photo_frame_x, self.horse.photo_frame_zoom), (90, 200))
        # A new address, so a browser does not show the old crop.
        self.assertNotEqual(self.horse.photo_thumb.name, old_name)
        self.assertFalse(storage.exists(old_name))
        image = _open(self.horse.photo_thumb)
        self.assertEqual(image.size, (320, 320))
        red, _, blue = image.getpixel((5, 160))
        self.assertGreater(blue, red)

    def test_bad_frame_changes_nothing(self):
        for data in ({'x': '900', 'y': '50', 'zoom': '100'}, {'x': 'nan', 'y': '50', 'zoom': '100'}, {}):
            response = self.client.post(self.url, data)
            self.assertContains(response, 'not correct')
        name = self.horse.photo_thumb.name
        self.horse.refresh_from_db()
        self.assertEqual(self.horse.photo_thumb.name, name)

    def test_viewer_cannot_move_it(self):
        from core.roles_testutils import make_viewer
        self.client.force_login(make_viewer())
        self.assertNotEqual(self.client.post(self.url, {'x': 90, 'y': 50, 'zoom': 200}).status_code, 200)
        self.horse.refresh_from_db()
        self.assertEqual(self.horse.photo_frame_x, 50)
        self.assertNotContains(self.client.get(reverse('horse_detail', args=[self.horse.pk])), self.url)

    def test_new_photo_starts_in_the_middle(self):
        self.horse.set_photo_frame(90, 50, 200)
        self.horse.photo = _photo('next.jpg')
        self.horse.save()
        self.horse.refresh_from_db()
        self.assertEqual(
            (self.horse.photo_frame_x, self.horse.photo_frame_y, self.horse.photo_frame_zoom), (50, 50, 100))

    def test_no_photo_has_no_frame_page(self):
        plain = Horse.objects.create(name='Plain')
        self.assertRedirects(
            self.client.get(reverse('horse_photo_frame', args=[plain.pk])), reverse('horse_detail', args=[plain.pk]))

    def test_nightly_job_makes_the_copies_that_are_missing(self):
        photo = HorsePhoto.objects.create(horse=self.horse, image=_two_colours())
        old = photo.thumb.storage.save('horse_photos/thumbs/old-thumb.jpg', _photo())
        HorsePhoto.objects.filter(pk=photo.pk).update(thumb=old)
        gone = HorsePhoto.objects.create(horse=self.horse, image=_two_colours())
        HorsePhoto.objects.filter(pk=gone.pk).update(image='horse_photos/gone.jpg', thumb='')
        Horse.objects.filter(pk=self.horse.pk).update(photo_display='')

        self.assertEqual(refresh_photo_copies.run(), 'Made 1 horse and 1 log photo copies.')
        self.horse.refresh_from_db()
        photo.refresh_from_db()
        self.assertEqual(_open(self.horse.photo_display).size, (1280, 960))
        self.assertEqual(_open(photo.thumb).size, (640, 480))
        self.assertFalse(photo.thumb.storage.exists(old))
        self.assertEqual(refresh_photo_copies.run(), 'Made 0 horse and 0 log photo copies.')
