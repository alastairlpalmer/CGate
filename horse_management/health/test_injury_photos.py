"""Photos on an injury (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.7): the
photos in the injury form, the injury pop-out with its photos by day, more
photos for an injury, and where the photos show on the horse page."""

import io
import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, HorsePhoto
from core.photos import photo_time
from core.roles_testutils import make_user_with_access
from core.views.horses import _preview_gallery

from .injury_photos import attach_photos, condition_photos, day_groups
from .models import ConditionPhoto, MedicalCondition

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


def _photo(name='snap.jpg', colour='red'):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new('RGB', (64, 64), colour).save(buffer, format='JPEG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


def _not_a_photo(name='notes.jpg'):
    return SimpleUploadedFile(name, b'this is text, not a photo', content_type='image/jpeg')


class Base(TestCase):
    """Each class has its own media folder: in a parallel run the classes
    finish at different times, and one must not delete another's files."""

    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix='cgate-injury-photo-tests-')
        cls._media_setting = override_settings(MEDIA_ROOT=cls._media)
        cls._media_setting.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_setting.disable()
        shutil.rmtree(cls._media, ignore_errors=True)

    def setUp(self):
        self.today = timezone.localdate()
        self.kestrel = Horse.objects.create(name='Kestrel')
        self.user = make_user_with_access('nurse', health='full', horses='view')
        self.client.force_login(self.user)

    def day(self, back):
        return self.today - timedelta(days=back)

    def injury(self, back=5, **more):
        values = {'name': 'Cut above the fetlock', 'kind': 'injury', 'body_part': 'off_fore',
                  'diagnosed_date': self.day(back)}
        values.update(more)
        return MedicalCondition.objects.create(horse=self.kestrel, **values)

    def add(self, condition, back, count=1, caption=''):
        """``count`` photos of ``condition`` from ``back`` days before today."""
        photos, skipped = attach_photos(
            condition, [_photo(f'p{i}.jpg') for i in range(count)],
            user=self.user, day=self.day(back), caption=caption)
        self.assertEqual(skipped, [])
        return photos

    def as_user(self, name, **levels):
        user = make_user_with_access(name, **levels)
        self.client.force_login(user)
        return user


class DataTests(Base):
    def test_a_photo_of_an_injury_is_a_horse_photo_with_a_link(self):
        cut = self.injury()
        photo, = self.add(cut, back=2, caption='Swelling is down')
        self.assertEqual((photo.horse, photo.category, photo.caption, photo.uploaded_by),
                         (self.kestrel, 'injury', 'Swelling is down', self.user))
        self.assertEqual(photo.condition_link.condition, cut)
        self.assertEqual(photo.taken_on, self.day(2))
        self.assertTrue(photo.thumb)

    def test_the_date_of_a_photo_is_when_it_arrived_if_no_date_is_recorded(self):
        photo = HorsePhoto.objects.create(horse=self.kestrel, image=_photo())
        self.assertIsNone(photo.taken_at)
        self.assertEqual(photo.taken_on, self.today)

    def test_photo_time_is_now_for_today_and_midday_for_an_earlier_date(self):
        self.assertEqual(timezone.localtime(photo_time()).date(), self.today)
        self.assertEqual(timezone.localtime(photo_time(self.today)).date(), self.today)
        earlier = timezone.localtime(photo_time(self.day(3)))
        self.assertEqual((earlier.date(), earlier.hour), (self.day(3), 12))

    def test_day_0_is_the_date_of_the_injury_or_the_date_of_the_record(self):
        self.assertEqual(self.injury(back=4).start_date, self.day(4))
        self.assertEqual(self.injury(diagnosed_date=None).start_date, self.today)

    def test_a_file_that_is_not_a_photo_is_skipped_and_the_others_are_saved(self):
        cut = self.injury()
        photos, skipped = attach_photos(cut, [_photo('a.jpg'), _not_a_photo('notes.jpg')], user=self.user)
        self.assertEqual(len(photos), 1)
        self.assertEqual([name for name, reason in skipped], ['notes.jpg'])
        self.assertEqual(ConditionPhoto.objects.filter(condition=cut).count(), 1)

    def test_the_photos_are_in_groups_by_day_newest_day_first(self):
        cut = self.injury(back=7)
        self.add(cut, back=7, count=2, caption='On the day')
        self.add(cut, back=0, caption='Dry')
        self.add(cut, back=4, caption='Still warm')
        groups = day_groups(cut, condition_photos(cut))
        self.assertEqual([(g.label, len(g.photos), g.notes) for g in groups],
                         [('Day 7', 1, ['Dry']), ('Day 3', 1, ['Still warm']), ('Day 0', 2, ['On the day'])])

    def test_a_deleted_photo_is_not_in_the_injury(self):
        cut = self.injury()
        first, second = self.add(cut, back=1, count=2)
        first.soft_delete(self.user)
        self.assertEqual(condition_photos(cut), [second])
        first.restore()
        self.assertEqual(len(condition_photos(cut)), 2)

    def test_a_photo_stays_on_the_horse_when_its_condition_is_deleted(self):
        cut = self.injury()
        photo, = self.add(cut, back=0)
        cut.delete()
        self.assertTrue(HorsePhoto.objects.filter(pk=photo.pk).exists())
        self.assertFalse(ConditionPhoto.objects.exists())


class InjuryFormTests(Base):
    def setUp(self):
        super().setUp()
        self.url = reverse('injury_create', args=[self.kestrel.pk])

    def post(self, files=(), headers=POPUP, **data):
        payload = {'name': 'Cut above the fetlock', 'body_part': 'off_fore', 'date': self.today.isoformat(),
                   'notes': '', 'images': list(files)}
        payload.update(data)
        return self.client.post(self.url, payload, **headers)

    def test_the_form_has_a_photos_part_and_sends_files(self):
        response = self.client.get(self.url, **POPUP)
        self.assertContains(response, 'data-testid="injury-photos"')
        self.assertContains(response, 'hx-encoding="multipart/form-data"')
        self.assertContains(response, 'name="images"')
        self.assertContains(response, 'how the horse trots up')

    def test_photos_in_the_form_are_saved_to_the_injury(self):
        response = self.post(files=[_photo('side.jpg'), _photo('front.jpg')])
        self.assertEqual(response.status_code, 204)
        cut = MedicalCondition.objects.get()
        photos = condition_photos(cut)
        self.assertEqual(len(photos), 2)
        self.assertEqual({p.taken_on for p in photos}, {self.today})
        self.assertEqual({p.category for p in photos}, {'injury'})
        message, = [str(m) for m in response.wsgi_request._messages]
        self.assertIn('2 photos saved.', message)

    def test_an_injury_with_no_photo_is_saved_as_before(self):
        self.assertEqual(self.post().status_code, 204)
        self.assertEqual(MedicalCondition.objects.count(), 1)
        self.assertFalse(HorsePhoto.objects.exists())

    def test_a_bad_file_does_not_stop_the_injury(self):
        response = self.post(files=[_not_a_photo('notes.jpg'), _photo('side.jpg')])
        self.assertEqual(response.status_code, 204)
        self.assertEqual(len(condition_photos(MedicalCondition.objects.get())), 1)
        messages = [str(m) for m in response.wsgi_request._messages]
        self.assertTrue(any('1 photo saved.' in m for m in messages), messages)
        self.assertTrue(any('The photo notes.jpg was not saved' in m for m in messages), messages)

    def test_a_form_with_a_fault_says_that_the_photos_are_not_kept(self):
        response = self.post(files=[_photo()], name='')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Add the photos again.')
        self.assertFalse(MedicalCondition.objects.exists())
        self.assertFalse(HorsePhoto.objects.exists())
        # No files were sent: no such line.
        self.assertNotContains(self.post(name=''), 'Add the photos again.')

    def test_the_full_page_sends_a_usual_form_and_goes_back_to_the_horse(self):
        page = self.client.get(self.url)
        self.assertContains(page, 'enctype="multipart/form-data"')
        self.assertNotContains(page, 'hx-post')
        response = self.post(files=[_photo()], headers={})
        self.assertRedirects(response, reverse('horse_detail', args=[self.kestrel.pk]), fetch_redirect_response=False)
        self.assertEqual(HorsePhoto.objects.count(), 1)


class InjuryPopOutTests(Base):
    def url(self, condition):
        return reverse('injury_detail', args=[condition.pk])

    def test_it_shows_the_facts_and_the_photos_by_day(self):
        cut = self.injury(back=6, notes='Caught on the gate. Sound at trot.')
        self.add(cut, back=6, count=2, caption='On the day')
        self.add(cut, back=1, caption='Dry')
        response = self.client.get(self.url(cut), **POPUP)
        self.assertContains(response, 'Off fore')
        self.assertContains(response, 'day 6 today')
        self.assertContains(response, 'Caught on the gate. Sound at trot.')
        self.assertEqual([g.label for g in response.context['groups']], ['Day 5', 'Day 0'])
        self.assertEqual(response.context['photo_count'], 3)
        first, latest = response.context['pair']
        self.assertEqual((first.day_label, latest.day_label), ('Day 0', 'Day 5'))
        self.assertContains(response, 'data-testid="injury-pair"')
        self.assertContains(response, f'data-lightbox-group="injury-{cut.pk}"', count=3)
        self.assertContains(response, 'On the day')

    def _actions(self, response):
        import json
        import re
        from html import unescape
        return [json.loads(unescape(raw)) for raw in
                re.findall(r'data-lightbox-actions="([^"]*)"', response.content.decode())]

    def test_the_viewer_has_no_actions_for_a_person_who_cannot_change_the_horse(self):
        cut = self.injury()
        self.add(cut, back=2)
        self.assertEqual(self._actions(self.client.get(self.url(cut))), [])

    def test_the_page_gives_the_actions_and_comes_back_to_the_injury(self):
        cut = self.injury()
        photo, = self.add(cut, back=2)
        self.as_user('yard', health='view', horses='full')
        self.assertEqual(self._actions(self.client.get(self.url(cut))), [{
            'delete': reverse('horse_photo_delete', args=[photo.pk]),
            'profile': reverse('horse_photo_set_profile', args=[photo.pk]),
            'next': self.url(cut),
        }])

    def test_the_pop_out_gives_the_actions_with_no_next_page(self):
        cut = self.injury()
        self.add(cut, back=4)
        self.add(cut, back=1)
        self.as_user('yard', health='view', horses='full')
        actions = self._actions(self.client.get(self.url(cut), **POPUP))
        # Two photos by day, and the same two in "First and latest".
        self.assertEqual(len(actions), 4)
        self.assertTrue(all('next' not in action and 'delete' in action for action in actions))

    def test_delete_from_the_viewer_comes_back_to_the_injury(self):
        cut = self.injury()
        photo, = self.add(cut, back=2)
        self.as_user('yard', health='view', horses='full')
        response = self.client.post(
            reverse('horse_photo_delete', args=[photo.pk]), {'next': self.url(cut)})
        self.assertRedirects(response, self.url(cut), fetch_redirect_response=False)
        self.assertEqual(self.client.get(self.url(cut)).context['photo_count'], 0)

    def test_photos_from_one_day_have_no_first_and_latest(self):
        cut = self.injury()
        self.add(cut, back=2, count=2)
        response = self.client.get(self.url(cut), **POPUP)
        self.assertIsNone(response.context['pair'])
        self.assertNotContains(response, 'data-testid="injury-pair"')

    def test_an_injury_with_no_photo_says_so(self):
        response = self.client.get(self.url(self.injury()), **POPUP)
        self.assertContains(response, 'No photos yet.')
        self.assertContains(response, 'Add photos')

    def test_a_resolved_injury_has_no_day_count(self):
        response = self.client.get(self.url(self.injury(status='resolved')), **POPUP)
        self.assertContains(response, 'Resolved')
        self.assertNotContains(response, 'today')

    def test_view_on_health_sees_the_injury_but_cannot_add_or_edit(self):
        cut = self.injury()
        self.add(cut, back=0)
        self.as_user('reader', health='view', horses='view')
        response = self.client.get(self.url(cut), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Add photos')
        self.assertNotContains(response, reverse('condition_update', args=[cut.pk]))
        add_url = reverse('injury_photos_add', args=[cut.pk])
        self.assertEqual(self.client.get(add_url, **POPUP).status_code, 403)
        self.assertEqual(self.client.post(add_url, {'images': [_photo()], 'date': self.today.isoformat()}, **POPUP).status_code, 403)
        self.assertEqual(len(condition_photos(cut)), 1)

    def test_no_access_to_health_sees_nothing(self):
        cut = self.injury()
        self.as_user('groom', horses='full')
        self.assertEqual(self.client.get(self.url(cut), **POPUP).status_code, 403)

    def test_the_page_outside_the_pop_up(self):
        cut = self.injury()
        self.add(cut, back=0)
        response = self.client.get(self.url(cut))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h1 class="page-title">Cut above the fetlock</h1>', html=True)
        self.assertContains(response, 'Back to Kestrel')

    def test_more_photos_do_not_make_more_queries(self):
        cut = self.injury(back=9)
        self.add(cut, back=9, count=2)
        self.add(cut, back=0)
        with CaptureQueriesContext(connection) as few:
            self.client.get(self.url(cut), **POPUP)
        for back in (7, 5, 3):
            self.add(cut, back=back, count=2)
        with CaptureQueriesContext(connection) as many:
            self.client.get(self.url(cut), **POPUP)
        self.assertEqual(len(many), len(few))


class AddPhotosTests(Base):
    def setUp(self):
        super().setUp()
        self.cut = self.injury(back=5)
        self.url = reverse('injury_photos_add', args=[self.cut.pk])

    def post(self, files, headers=POPUP, **data):
        payload = {'images': list(files), 'date': self.today.isoformat(), 'caption': ''}
        payload.update(data)
        return self.client.post(self.url, payload, **headers)

    def test_the_form_shows_the_last_photo_and_the_limits_of_the_date(self):
        response = self.client.get(self.url, **POPUP)
        self.assertNotContains(response, 'data-testid="last-photo"')
        self.assertContains(response, f'min="{self.day(5).isoformat()}"')
        self.assertContains(response, f'max="{self.today.isoformat()}"')
        self.add(self.cut, back=2)
        response = self.client.get(self.url, **POPUP)
        self.assertContains(response, 'data-testid="last-photo"')
        self.assertContains(response, 'The last photo, day 3.')

    def test_a_save_shows_the_injury_again_and_the_page_reads_its_data_again(self):
        self.add(self.cut, back=5)
        response = self.post([_photo('a.jpg'), _photo('b.jpg')], caption='Swelling is down')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['HX-Trigger'], 'popup:changed')
        self.assertContains(response, '2 photos saved.')
        self.assertContains(response, 'data-popup-fresh')
        self.assertContains(response, 'data-testid="injury-pair"')
        self.assertContains(response, 'Swelling is down')
        self.assertEqual([p.taken_on for p in condition_photos(self.cut)], [self.day(5), self.today, self.today])
        # The sheet says it: no message waits for the page beneath.
        self.assertEqual(list(response.wsgi_request._messages), [])

    def test_photos_from_an_earlier_day_take_that_date(self):
        self.post([_photo()], date=self.day(3).isoformat())
        photo, = condition_photos(self.cut)
        self.assertEqual(photo.taken_on, self.day(3))

    def test_the_date_must_be_from_the_injury_to_today(self):
        for day, text in ((self.day(6), 'The date cannot be before the date of the injury.'),
                          (self.day(-1), 'A photo cannot have a date after today.')):
            response = self.post([_photo()], date=day.isoformat())
            self.assertContains(response, text)
        self.assertFalse(HorsePhoto.objects.exists())

    def test_a_photo_is_necessary(self):
        response = self.post([])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['form'].errors['images'], ['Add a photo first.'])
        self.assertContains(response, 'Add a photo first.')
        self.assertFalse(HorsePhoto.objects.exists())

    def test_when_no_file_is_good_the_form_comes_back_with_the_reasons(self):
        response = self.post([_not_a_photo('notes.jpg')])
        self.assertContains(response, 'Nothing was saved:')
        self.assertContains(response, 'notes.jpg')
        self.assertNotIn('HX-Trigger', response.headers)

    def test_one_bad_file_is_reported_in_the_injury(self):
        response = self.post([_photo('a.jpg'), _not_a_photo('notes.jpg')])
        self.assertContains(response, '1 photo saved.')
        self.assertContains(response, 'Not saved:')
        self.assertContains(response, 'notes.jpg')

    def test_outside_the_pop_up_a_save_goes_to_the_page_of_the_injury(self):
        response = self.post([_photo()], headers={})
        self.assertRedirects(response, reverse('injury_detail', args=[self.cut.pk]), fetch_redirect_response=False)
        self.assertEqual(len(condition_photos(self.cut)), 1)


class HorsePageTests(Base):
    def setUp(self):
        super().setUp()
        self.page = reverse('horse_detail', args=[self.kestrel.pk])

    def test_an_injury_opens_its_pop_out_and_says_how_many_photos(self):
        cut = self.injury()
        itch = MedicalCondition.objects.create(horse=self.kestrel, name='Sweet itch')
        first, second = self.add(cut, back=0, count=2)
        response = self.client.get(self.page)
        # The row in Notes & conditions, the name on the Timeline, and the
        # Timeline row of the photos of today, day 5 (docs/INJURY_CARE_PLAN.md, 2.1).
        self.assertContains(response, f'hx-get="{reverse("injury_detail", args=[cut.pk])}"', count=3)
        self.assertContains(response, 'data-testid="injury-photo-count">2 photos<')
        # Every condition opens its pop-out now, also one with no photo:
        # the row in Notes & conditions and the name on the Timeline.
        self.assertContains(response, f'hx-get="{reverse("injury_detail", args=[itch.pk])}"', count=2)
        # A deleted photo is not in the number.
        first.soft_delete(self.user)
        self.assertContains(self.client.get(self.page), 'data-testid="injury-photo-count">1 photo<')

    def test_the_photos_card_has_the_photos_and_names_the_injury(self):
        cut = self.injury()
        self.add(cut, back=1, caption='Dry')
        response = self.client.get(self.page)
        photo, = response.context['photos']
        self.assertEqual(photo.injury_name, 'Cut above the fetlock')
        self.assertContains(response, 'Injury: Cut above the fetlock — Dry')
        self.assertContains(response, f"({self.day(1):%-d %b %Y})")

    def test_a_role_with_no_health_access_does_not_see_the_name_of_the_injury(self):
        cut = self.injury()
        self.add(cut, back=1)
        self.as_user('groom', horses='full')
        response = self.client.get(self.page)
        photo, = response.context['photos']
        self.assertEqual(photo.injury_name, '')
        self.assertNotContains(response, 'Injury: Cut above the fetlock')
        # The pop-out needs View on Health: no link to it, and no count.
        self.assertNotContains(response, reverse('injury_detail', args=[cut.pk]))

    def test_the_preview_does_not_show_the_photos_of_an_injury(self):
        cut = self.injury()
        self.add(cut, back=0, count=2)
        HorsePhoto.objects.create(horse=self.kestrel, image=_photo('field.jpg'), category='condition')
        HorsePhoto.objects.create(horse=self.kestrel, image=_photo('old.jpg'), category='injury')
        captions = [item['caption'] for item in _preview_gallery(self.kestrel)]
        self.assertEqual(captions, ['Condition'])
        # The Photos card of the horse page has all of them.
        self.assertEqual(self.client.get(self.page).context['photo_count'], 4)
