"""The {% srcset %} tag (marketing/templatetags/marketing_images.py) and the
smaller copies of pictures that tools/make_image_sizes.py makes."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

from django.contrib.staticfiles import finders
from django.template import Context, Template
from django.test import SimpleTestCase, TestCase, override_settings

from .templatetags.marketing_images import candidates, cover_width, wider


def render(text):
    return Template('{% load marketing_images %}' + text).render(Context())


class SrcsetTagTests(SimpleTestCase):
    def test_a_picture_lists_its_copies_smallest_first(self):
        html = render("{% srcset 'marketing/tiles/horses.webp' '336px' %}")
        self.assertEqual(html, ' srcset="/static/marketing/tiles/horses-440w.webp 440w, '
                               '/static/marketing/tiles/horses-660w.webp 660w, '
                               '/static/marketing/tiles/horses.webp 880w" sizes="336px"')

    def test_cover_gives_the_width_the_picture_fills(self):
        # A wide still in a narrower box fills the box's height: it shows wider than the box.
        self.assertEqual(cover_width('544x362', 1280 / 800), '579px')
        # A tall card in the same box fills its width.
        self.assertEqual(cover_width('336x362', 880 / 1120), '336px')
        html = render("{% srcset 'marketing/see_it/still-rota.webp' cover='544x362' %}")
        self.assertIn('sizes="579px"', html)

    def test_box_makes_the_widths_bigger_for_a_wider_picture(self):
        # A 2:1 picture in a 4:3 box fills 1.5 times the box's width; the media condition stays.
        self.assertEqual(wider('(min-width: 640px) 288px, 34vw', '4:3', 2.0), '(min-width: 640px) 432px, 51vw')
        # A picture the shape of the box, or taller, fills the box's width.
        self.assertEqual(wider('(min-width: 640px) 288px, 34vw', '4:3', 1.2), '(min-width: 640px) 288px, 34vw')

    def test_the_address_from_static_works_too(self):
        html = render("{% srcset '/static/marketing/tiles/horses.webp' '336px' %}")
        self.assertIn('/static/marketing/tiles/horses-440w.webp 440w', html)

    def test_preload_and_bust(self):
        html = render("{% srcset 'marketing/yard/yard-still.webp' '100vw' bust=True preload=True %}")
        self.assertRegex(html, r'^ imagesrcset="/static/marketing/yard/yard-still-1920w\.webp\?v=\w+ 1920w, ')
        self.assertTrue(html.endswith('imagesizes="100vw"'))

    def test_a_picture_with_no_copies_gives_nothing(self):
        self.assertEqual(render("{% srcset 'marketing/tiles/bg/horse.webp' '336px' %}"), '')
        self.assertEqual(render("{% srcset 'marketing/no-such-picture.webp' '336px' %}"), '')
        # A copy of another picture whose name starts the same is not a copy of this one.
        with TemporaryDirectory() as folder:
            for name, width in (('horse', 40), ('horse-20w', 20), ('horse-tall', 40), ('horse-tall-10w', 10)):
                Image.new('RGB', (width, 20)).save(Path(folder) / f'{name}.webp')
            with patch.object(finders, 'find', return_value=str(Path(folder) / 'horse.webp')):
                found, _ = candidates.__wrapped__('l2h/horse.webp')
        self.assertEqual(found, [('l2h/horse-20w.webp', 20), ('l2h/horse.webp', 40)])

    def test_every_copy_is_smaller_than_its_picture(self):
        for path in ('marketing/tiles/horses.webp', 'marketing/videos/training.jpg',
                     'marketing/yard/yard-still.webp', 'marketing/about/farm.webp'):
            found, _ = candidates(path)
            self.assertGreaterEqual(len(found), 3, path)
            self.assertEqual(found[-1][0], path)
            for copy, _width in found[:-1]:
                self.assertLess(Path(finders.find(copy)).stat().st_size,
                                Path(finders.find(path)).stat().st_size, copy)


@override_settings(MARKETING_SITE_ENABLED=True)
class PagesUseTheCopiesTests(TestCase):
    def test_the_tiles_pictures_have_their_copies(self):
        html = self.client.get('/features/').content.decode()
        self.assertIn('srcset="/static/marketing/tiles/horses-440w.webp 440w', html)
        self.assertIn('srcset="/static/marketing/videos/training-640w.jpg 640w', html)
        # The first row is on the screen at once: its pictures are not lazy.
        first = html[html.index('class="tl-photo"'):]
        self.assertTrue(first.startswith('class="tl-photo" src="/static/marketing/tiles/bg/horse.webp" alt="">'))
        self.assertIn('loading="lazy"', html)

    def test_the_about_photos_have_their_copies(self):
        html = self.client.get('/about/').content.decode()
        self.assertIn('/static/marketing/about/foal-300w.webp 300w', html)

    def test_home_phone_yard_picture_has_its_copy(self):
        html = self.client.get('/').content.decode()
        self.assertIn('/static/marketing/yard/yard-phone-780w.webp', html)
