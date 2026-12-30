"""Photos on a vet visit (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.13).

The owner tested on a phone (2 Dec 2026) and could not add a photo to a
vet visit. Now the vet visit form has a Photos part. A photo of a visit is
a photo of the horse with a link to the visit: it is in the row of the
visit, in the horse's Photos card, and in the injury that the visit is for.
"""

import json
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

from billing.models import ServiceProvider
from core.forms import QuickPhotoForm
from core.models import Horse, HorsePhoto
from core.roles_testutils import make_user_with_access
from core.views.horses import _preview_gallery
from health.views import health_tab_url

from . import injury_photos, visit_photos
from .models import MedicalCondition, VaccinationType, VetVisit, VisitPhoto

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
PART = 'data-testid="visit-photos"'
STRIP = 'data-testid="visit-photo-strip"'


def _photo(name='snap.jpg', colour='red'):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new('RGB', (64, 64), colour).save(buffer, format='JPEG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


def _not_a_photo(name='notes.jpg'):
    return SimpleUploadedFile(name, b'this is text, not a photo', content_type='image/jpeg')


@override_settings(TRAINING_ENABLED=False)
class Base(TestCase):
    """Each class has its own media folder: in a parallel run the classes
    finish at different times, and one must not delete another's files."""

    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix='cgate-visit-photo-tests-')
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
        self.otis = Horse.objects.create(name='Otis')
        self.wren = Horse.objects.create(name='Wren')
        self.vet = ServiceProvider.objects.create(name='Downland Vets', provider_type='vet')
        self.user = make_user_with_access('nurse', health='full', horses='view')
        self.client.force_login(self.user)
        self.add_url = f"{reverse('vet_visit_create')}?horse={self.otis.pk}"
        self.page = reverse('horse_detail', args=[self.otis.pk])

    def day(self, back):
        return self.today - timedelta(days=back)

    def visit(self, back=0, horse=None, **more):
        values = {'horse': horse or self.otis, 'date': self.day(back), 'reason': 'Lame near fore', 'vet': self.vet}
        values.update(more)
        return VetVisit.objects.create(**values)

    def injury(self, back=5, **more):
        values = {'horse': self.otis, 'name': 'Cut on the knee', 'kind': 'injury', 'diagnosed_date': self.day(back)}
        values.update(more)
        return MedicalCondition.objects.create(**values)

    def give(self, visit, count=1):
        """``count`` photos on ``visit``."""
        photos, skipped = visit_photos.attach_photos(
            visit, [_photo(f'p{i}.jpg') for i in range(count)], user=self.user)
        self.assertEqual(skipped, [])
        return photos

    def data(self, horse=None, **more):
        data = {'horse': (horse or self.otis).pk, 'date': self.today.isoformat(), 'reason': 'Lame near fore',
                'vet': self.vet.pk, 'cost': '0', 'diagnosis': '', 'treatment': '', 'notes': ''}
        data.update(more)
        return data

    def add(self, *files, **more):
        return self.client.post(self.add_url, self.data(images=list(files), **more), **POPUP)

    def edit(self, visit, *files, **more):
        values = self.data(horse=visit.horse, date=visit.date.isoformat(), reason=visit.reason)
        values.update(more)
        return self.client.post(
            reverse('vet_visit_update', args=[visit.pk]), {**values, 'images': list(files)}, **POPUP)

    def messages_after(self, horse=None):
        page = self.client.get(reverse('horse_detail', args=[(horse or self.otis).pk]))
        return [str(message) for message in page.context['messages']]

    def as_user(self, name, **levels):
        user = make_user_with_access(name, **levels)
        self.client.force_login(user)
        return user


class DataTests(Base):
    def test_a_photo_of_a_visit_is_a_horse_photo_with_a_link(self):
        visit = self.visit()
        photo, = self.give(visit)
        self.assertEqual((photo.horse, photo.category, photo.uploaded_by), (self.otis, 'vet', self.user))
        self.assertEqual(photo.get_category_display(), 'Vet visit')
        self.assertEqual(photo.visit_link.visit, visit)
        self.assertEqual(photo.taken_on, self.today)
        self.assertTrue(photo.thumb)

    def test_the_photo_has_the_date_of_the_visit(self):
        photo, = self.give(self.visit(back=3))
        self.assertEqual(photo.taken_on, self.day(3))

    def test_a_visit_after_today_gives_its_photos_the_time_now(self):
        photo, = self.give(self.visit(back=-4))
        self.assertEqual(photo.taken_on, self.today)

    def test_a_file_that_is_not_a_photo_is_skipped_and_the_others_are_saved(self):
        visit = self.visit()
        photos, skipped = visit_photos.attach_photos(
            visit, [_photo('good.jpg'), _not_a_photo(), _photo('more.jpg')], user=self.user)
        self.assertEqual(len(photos), 2)
        self.assertEqual([name for name, reason in skipped], ['notes.jpg'])
        self.assertEqual(VisitPhoto.objects.filter(visit=visit).count(), 2)

    def test_with_photos_gives_each_visit_its_photos_in_one_query(self):
        first, second, none = self.visit(), self.visit(back=2, reason='Recheck'), self.visit(back=9)
        self.give(first, 2)
        self.give(second, 1)
        with CaptureQueriesContext(connection) as queries:
            visits = visit_photos.with_photos([first, second, none])
        self.assertEqual(len(queries), 1)
        self.assertEqual([len(visit.photos) for visit in visits], [2, 1, 0])
        self.assertEqual(visits[1].photos[0].viewer_caption, f"Vet visit · {self.day(2):%a} {self.day(2).day} {self.day(2):%b %Y}: Recheck")
        # The rows of the viewer's details panel (core.photo_details).
        rows = json.loads(visits[1].photos[0].viewer_details)
        self.assertEqual(rows[0], {'label': 'Type', 'value': 'Vet visit'})
        self.assertIn({'label': 'Reason', 'value': 'Recheck'}, rows)
        self.assertEqual(rows[1]['label'], 'Date')

    def test_with_photos_and_no_visit_makes_no_query(self):
        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(visit_photos.with_photos([]), [])
        self.assertEqual(len(queries), 0)

    def test_a_deleted_photo_is_not_with_the_visit(self):
        visit = self.visit()
        first, second = self.give(visit, 2)
        first.soft_delete(self.user)
        self.assertEqual(visit_photos.photos_of(visit), [second])
        first.restore()
        self.assertEqual(visit_photos.photos_of(visit), [first, second])

    def test_a_photo_stays_on_the_horse_when_its_visit_is_deleted(self):
        visit = self.visit()
        photo, = self.give(visit)
        visit.delete()
        self.assertFalse(VisitPhoto.objects.exists())
        self.assertEqual(list(self.otis.photos.all()), [photo])

    def test_the_photo_form_of_the_horse_does_not_offer_the_vet_visit_category(self):
        values = [value for value, label in QuickPhotoForm.base_fields['category'].choices]
        self.assertNotIn('vet', values)
        self.assertIn('injury', values)
        self.assertIn('passport', values)


class NewVisitTests(Base):
    def test_the_sheet_has_the_photos_part_and_sends_files(self):
        response = self.client.get(self.add_url, **POPUP)
        self.assertContains(response, PART, count=1)
        self.assertContains(response, 'hx-encoding="multipart/form-data"')
        self.assertContains(response, 'name="images"', count=1)
        self.assertContains(response, '''x-data="quickPhotoAdd('vet')"''')
        self.assertContains(response, 'Take photo')
        self.assertContains(response, 'From gallery')
        # The photos are not a box of the grid, and not under "More details".
        self.assertNotIn('images', response.context['popup_more_fields'])
        self.assertNotContains(response, 'Add the photos again')

    def test_the_form_does_not_send_a_person_to_the_injury_form_for_photos(self):
        # With Training off the line is not there: the box "For an injury
        # or condition" makes a new injury (docs/INJURY_CARE_PLAN.md, 2.3).
        response = self.client.get(self.add_url, **POPUP)
        self.assertNotContains(response, 'data-testid="injury-hint"')
        self.assertNotContains(response, 'That form takes photos')
        self.assertContains(response, 'New injury or condition…')

    def test_the_full_page_has_the_photos_part_and_sends_files(self):
        response = self.client.get(self.add_url)
        self.assertContains(response, PART, count=1)
        self.assertContains(response, 'enctype="multipart/form-data"')

    def test_photos_in_the_form_are_saved_with_the_visit(self):
        response = self.add(_photo('a.jpg'), _photo('b.jpg'))
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.headers['HX-Trigger'], 'popup:saved')
        visit = VetVisit.objects.get()
        photos = visit_photos.photos_of(visit)
        self.assertEqual(len(photos), 2)
        self.assertEqual({photo.horse for photo in photos}, {self.otis})
        said = self.messages_after()
        self.assertIn('2 photos saved with the vet visit.', said)
        self.assertIn('Vet visit recorded successfully.', said)

    def test_one_photo_is_one_photo_in_the_message(self):
        self.add(_photo())
        self.assertIn('1 photo saved with the vet visit.', self.messages_after())

    def test_a_visit_with_no_photo_is_saved_as_before(self):
        self.assertEqual(self.add().status_code, 204)
        self.assertEqual(VetVisit.objects.count(), 1)
        self.assertFalse(HorsePhoto.objects.exists())
        self.assertEqual(self.messages_after(), ['Vet visit recorded successfully.'])

    def test_a_bad_file_does_not_stop_the_visit(self):
        self.assertEqual(self.add(_photo('good.jpg'), _not_a_photo()).status_code, 204)
        self.assertEqual(VisitPhoto.objects.filter(visit=VetVisit.objects.get()).count(), 1)
        said = self.messages_after()
        self.assertIn('1 photo saved with the vet visit.', said)
        self.assertTrue(any(text.startswith('The photo notes.jpg was not saved:') for text in said), said)

    def test_a_form_with_a_fault_saves_nothing_and_says_that_the_photos_are_not_kept(self):
        response = self.add(_photo(), reason='')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(VetVisit.objects.exists())
        self.assertFalse(HorsePhoto.objects.exists())
        self.assertContains(response, 'Add the photos again. They were not kept when the form came back.')

    def test_a_form_with_a_fault_and_no_photo_does_not_say_it(self):
        self.assertNotContains(self.add(reason=''), 'Add the photos again')

    def test_save_and_add_another_keeps_the_photos_and_gives_a_clean_form(self):
        response = self.add(_photo(), save_and_add='1')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(VisitPhoto.objects.filter(visit=VetVisit.objects.get()).count(), 1)
        self.assertContains(response, 'Saved. Add another below.')
        self.assertNotContains(response, 'Add the photos again')

    def test_a_visit_of_an_earlier_day_gives_that_date_to_its_photos(self):
        self.add(_photo(), date=self.day(6).isoformat())
        self.assertEqual(HorsePhoto.objects.get().taken_on, self.day(6))

    def test_the_photos_and_the_vaccinations_are_one_save(self):
        flu = VaccinationType.objects.create(name='Flu', interval_months=6)
        self.add(_photo(), vaccinated='on', vaccination_types=[flu.pk], vaccination_dose='booster')
        visit = VetVisit.objects.get()
        self.assertEqual(visit.vaccinations.count(), 1)
        self.assertEqual(len(visit_photos.photos_of(visit)), 1)

    def test_the_full_page_saves_the_photos_and_goes_back_to_the_horse(self):
        response = self.client.post(self.add_url, self.data(images=[_photo()]))
        self.assertRedirects(response, self.page)
        self.assertEqual(VisitPhoto.objects.count(), 1)

    def test_view_on_health_cannot_add_a_visit_with_a_photo(self):
        self.as_user('reader', health='view', horses='view')
        self.assertEqual(self.add(_photo()).status_code, 403)
        self.assertFalse(HorsePhoto.objects.exists())


class EditTests(Base):
    def test_the_form_shows_the_photos_of_the_visit(self):
        visit = self.visit()
        first, second = self.give(visit, 2)
        second.soft_delete(self.user)
        response = self.client.get(reverse('vet_visit_update', args=[visit.pk]), **POPUP)
        self.assertEqual(response.context['visit_photos'], [first])
        self.assertContains(response, 'data-testid="visit-photos-saved"')
        self.assertContains(response, '1 photo with this visit. Tick Remove under a photo to take it off when you save. Add more below.')
        self.assertContains(response, f'data-lightbox-src="{first.image.url}"', count=1)
        self.assertContains(response, f'data-lightbox-group="form-visit-{visit.pk}"')

    def test_a_ticked_photo_is_removed_on_save(self):
        visit = self.visit()
        first, second = self.give(visit, 2)
        other = self.visit()
        (elsewhere,) = self.give(other, 1)
        # A photo of another visit is not removed from this form.
        self.assertEqual(self.edit(visit, remove_photos=[str(first.pk), str(elsewhere.pk)]).status_code, 204)
        self.assertEqual(visit_photos.photos_of(visit), [second])
        self.assertEqual(visit_photos.photos_of(other), [elsewhere])
        self.assertTrue(HorsePhoto.all_objects.get(pk=first.pk).is_deleted)
        self.assertIn('1 photo removed from the visit.', self.messages_after())

    def test_a_visit_with_no_photo_has_the_part_and_no_list(self):
        response = self.client.get(reverse('vet_visit_update', args=[self.visit().pk]), **POPUP)
        self.assertContains(response, PART)
        self.assertNotContains(response, 'data-testid="visit-photos-saved"')

    def test_more_photos_are_added_to_a_saved_visit_with_its_date(self):
        visit = self.visit(back=4)
        self.give(visit)
        self.assertEqual(self.edit(visit, _photo('later.jpg'), _photo('more.jpg')).status_code, 204)
        photos = visit_photos.photos_of(visit)
        self.assertEqual(len(photos), 3)
        self.assertEqual({photo.taken_on for photo in photos}, {self.day(4)})
        self.assertIn('2 photos saved with the vet visit.', self.messages_after())

    def test_an_edit_with_no_change_of_date_leaves_the_photos_as_they_are(self):
        visit = self.visit()
        photo, = self.give(visit)
        before = photo.taken_at
        self.edit(visit, reason='Lame near fore, recheck')
        photo.refresh_from_db()
        self.assertEqual(photo.taken_at, before)
        self.assertEqual(self.messages_after(), ['Vet visit updated successfully.'])

    def test_a_new_date_of_the_visit_moves_the_date_of_its_photos(self):
        visit = self.visit()
        photo, = self.give(visit)
        self.edit(visit, date=self.day(2).isoformat())
        photo.refresh_from_db()
        self.assertEqual(photo.taken_on, self.day(2))

    def test_a_visit_that_goes_to_another_horse_takes_its_photos(self):
        visit = self.visit()
        photos = self.give(visit, 2)
        other = self.give(self.visit(back=1), 1)[0]
        self.edit(visit, horse=self.wren.pk)
        for photo in photos:
            photo.refresh_from_db()
            self.assertEqual(photo.horse, self.wren)
            self.assertEqual(photo.visit_link.visit, visit)
        # The photos of another visit of the first horse stay.
        other.refresh_from_db()
        self.assertEqual(other.horse, self.otis)
        self.assertIn('The 2 photos of this visit moved to Wren also.', self.messages_after(self.wren))

    def test_an_edit_with_a_fault_shows_the_photos_of_the_visit_and_changes_nothing(self):
        visit = self.visit()
        photo, = self.give(visit)
        response = self.edit(visit, _photo('new.jpg'), date='', horse=self.wren.pk)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['visit_photos'], [photo])
        self.assertContains(response, 'Add the photos again')
        photo.refresh_from_db()
        self.assertEqual(photo.horse, self.otis)
        self.assertEqual(HorsePhoto.objects.count(), 1)

    def test_a_new_photo_in_that_save_is_of_the_new_horse(self):
        visit = self.visit()
        self.edit(visit, _photo(), horse=self.wren.pk)
        self.assertEqual(HorsePhoto.objects.get().horse, self.wren)


class WhereTests(Base):
    def test_the_timeline_row_of_the_visit_shows_its_photos(self):
        visit = self.visit()
        first, second = self.give(visit, 2)
        plain = self.visit(back=3, reason='Teeth')
        response = self.client.get(self.page)
        self.assertContains(response, STRIP, count=1)
        self.assertContains(response, f'data-lightbox-group="timeline-visit-{visit.pk}"', count=2)
        self.assertNotContains(response, f'timeline-visit-{plain.pk}')
        day = f"{self.today:%a} {self.today.day} {self.today:%b %Y}"
        self.assertContains(response, f'data-lightbox-caption="Vet visit · {day}: Lame near fore"', count=2)
        self.assertContains(response, f'alt="Photo 2 of the vet visit of {self.today.day} {self.today:%b %Y}"')

    def _actions(self, response):
        import json
        import re
        from html import unescape
        return [json.loads(unescape(raw)) for raw in
                re.findall(r'data-lightbox-actions="([^"]*)"', response.content.decode())]

    def test_the_viewer_has_no_actions_for_a_person_who_cannot_change_the_horse(self):
        self.give(self.visit(), 1)
        self.assertEqual(self._actions(self.client.get(self.page)), [])

    def test_the_timeline_gives_the_viewer_its_actions(self):
        photo, = self.give(self.visit(), 1)
        self.as_user('yard', health='view', horses='full')
        # The Photos card has the photo too, with no page to come back to.
        strip = [a for a in self._actions(self.client.get(self.page)) if 'next' in a]
        self.assertEqual(strip, [{
            'delete': reverse('horse_photo_delete', args=[photo.pk]),
            'profile': reverse('horse_photo_set_profile', args=[photo.pk]),
            'next': self.page,
        }])

    def test_the_edit_form_has_no_actions_in_the_viewer(self):
        # An action loads the page again: text that is not saved would be lost.
        visit = self.visit()
        self.give(visit, 1)
        self.as_user('yard', health='full', horses='full')
        url = reverse('vet_visit_update', args=[visit.pk])
        for response in (self.client.get(url), self.client.get(url, **POPUP)):
            self.assertContains(response, f'data-lightbox-group="form-visit-{visit.pk}"')
            self.assertEqual(self._actions(response), [])

    def test_the_profile_photo_has_delete_only(self):
        photo, = self.give(self.visit(), 1)
        self.as_user('yard', health='view', horses='full')
        self.client.post(reverse('horse_photo_set_profile', args=[photo.pk]))
        strip = [a for a in self._actions(self.client.get(self.page)) if 'next' in a]
        self.assertEqual(strip, [{
            'delete': reverse('horse_photo_delete', args=[photo.pk]), 'next': self.page}])

    def test_view_on_health_sees_the_photos_in_the_timeline(self):
        self.give(self.visit(), 1)
        self.as_user('reader', health='view', horses='view')
        self.assertContains(self.client.get(self.page), STRIP, count=1)

    def test_the_photos_card_has_the_photos_and_gives_the_reason_of_the_visit(self):
        self.give(self.visit(), 1)
        response = self.client.get(self.page)
        photo, = response.context['photos']
        self.assertEqual((photo.visit_reason, photo.injury_name), ('Lame near fore', ''))
        self.assertContains(response, 'Vet visit: Lame near fore (')
        self.assertContains(response, 'alt="Vet visit photo of Otis"')

    def test_a_role_with_no_health_access_does_not_see_the_reason_of_the_visit(self):
        self.give(self.visit(), 1)
        self.as_user('groom', horses='full')
        response = self.client.get(self.page)
        photo, = response.context['photos']
        self.assertEqual(photo.visit_reason, '')
        self.assertNotContains(response, 'Vet visit: Lame near fore')
        self.assertContains(response, 'title="Vet visit (')
        # A role with no Health has no vet visit row in the Timeline (the
        # owner, 30 Dec 2026). The photo is in the Photos card only.
        self.assertNotContains(response, STRIP)
        self.assertNotContains(response, 'Lame near fore')

    def test_the_preview_does_not_show_the_photos_of_a_vet_visit(self):
        self.give(self.visit(), 2)
        HorsePhoto.objects.create(horse=self.otis, image=_photo('field.jpg'), category='condition')
        captions = [item['caption'] for item in _preview_gallery(self.otis)]
        self.assertEqual(captions, ['Condition'])

    def test_the_vet_visit_lists_show_the_photos(self):
        visit = self.visit()
        self.give(visit, 2)
        self.visit(back=2, horse=self.wren, reason='Teeth')
        tab = self.client.get(health_tab_url('vet_visits'))
        # The phone cards and the table each have the row of the visit.
        self.assertContains(tab, STRIP, count=2)
        self.assertContains(tab, f'data-lightbox-group="cards-visit-{visit.pk}"', count=2)
        self.assertContains(tab, f'data-lightbox-group="table-visit-{visit.pk}"', count=2)
        page = self.client.get(reverse('vet_visit_list'))
        self.assertContains(page, f'data-lightbox-group="table-visit-{visit.pk}"', count=2)

    def test_more_visits_with_photos_do_not_make_more_queries(self):
        self.give(self.visit(), 1)
        urls = (self.page, reverse('vet_visit_list'), health_tab_url('vet_visits'))
        for url in urls:
            # The first request reads settings that the next ones have ready.
            self.client.get(url)
        counts = []
        for round_number in range(2):
            now = []
            for url in urls:
                with CaptureQueriesContext(connection) as queries:
                    self.assertEqual(self.client.get(url).status_code, 200)
                now.append(len(queries))
            counts.append(now)
            if round_number == 0:
                for back in (1, 2, 3):
                    self.give(self.visit(back=back, reason=f'Recheck {back}'), 2)
        self.assertEqual(counts[0], counts[1])


class PhoneFaultTests(Base):
    """Two faults that the browser test on a phone found."""

    def test_in_the_phone_list_the_photos_are_above_the_link_of_the_card(self):
        self.give(self.visit(), 1)
        tab = self.client.get(health_tab_url('vet_visits'))
        # The card has one link that covers all of it. Below that link, a
        # tap on a photo opened the horse.
        self.assertContains(tab, f'class="flex flex-wrap gap-1.5 mt-1.5 relative z-10" {STRIP}', count=1)

    def test_the_parts_of_the_full_pages_have_no_hidden_legend(self):
        # A hidden legend was as wide as its part: the page was 32 px too
        # wide on a phone.
        VaccinationType.objects.create(name='Flu', interval_months=6)
        visit_page = self.client.get(self.add_url)
        self.assertContains(visit_page, 'aria-label="Vaccinations"')
        self.assertNotContains(visit_page, '<legend class="sr-only"')
        injury_page = self.client.get(reverse('injury_create', args=[self.otis.pk]))
        self.assertContains(injury_page, 'aria-label="Vet"')
        self.assertNotContains(injury_page, '<legend class="sr-only"')


class InjuryTests(Base):
    def detail(self, condition):
        return self.client.get(reverse('injury_detail', args=[condition.pk]), **POPUP)

    def test_the_photos_of_a_visit_for_an_injury_are_photos_of_the_injury(self):
        cut = self.injury(back=5)
        own, = injury_photos.attach_photos(cut, [_photo('own.jpg')], user=self.user, day=self.day(5))[0]
        from_visit, = self.give(self.visit(back=2, condition=cut))
        elsewhere, = self.give(self.visit(back=1, reason='Teeth'))
        photos = injury_photos.condition_photos(cut)
        self.assertEqual(photos, [own, from_visit])
        self.assertNotIn(elsewhere, photos)
        response = self.detail(cut)
        self.assertEqual(response.context['photo_count'], 2)
        self.assertEqual([group.label for group in response.context['groups']], ['Day 3', 'Day 0'])
        self.assertContains(response, 'data-testid="photo-from-visit"', count=1)
        self.assertContains(response, 'data-testid="injury-visit-photos">1 photo, in Photos below<')
        day = self.day(2)
        self.assertContains(response, f'data-lightbox-caption="Day 3 · {day:%a} {day.day} {day:%b %Y} · vet visit"')
        # Photos from two days: the first and the latest are side by side.
        self.assertEqual(response.context['pair'], (own, from_visit))

    def test_a_photo_of_a_visit_before_the_injury_says_how_many_days_before(self):
        cut = self.injury(back=2)
        self.give(self.visit(back=4, condition=cut))
        self.give(self.visit(back=3, condition=cut, reason='Recheck'))
        response = self.detail(cut)
        self.assertEqual([group.label for group in response.context['groups']], ['1 day before', '2 days before'])
        self.assertContains(response, '1 day before')

    def test_a_visit_that_leaves_the_injury_takes_its_photos(self):
        cut = self.injury()
        visit = self.visit(condition=cut)
        self.give(visit)
        self.edit(visit, condition='')
        self.assertEqual(injury_photos.condition_photos(cut), [])
        self.assertEqual(len(visit_photos.photos_of(visit)), 1)

    def test_a_visit_that_joins_an_injury_later_brings_its_photos(self):
        visit = self.visit()
        photo, = self.give(visit)
        cut = self.injury()
        self.client.post(reverse('injury_visit_join', args=[cut.pk]), {'visit': visit.pk}, **POPUP)
        self.assertEqual(injury_photos.condition_photos(cut), [photo])

    def test_the_row_of_the_injury_counts_the_photos_of_its_visits(self):
        cut = self.injury()
        injury_photos.attach_photos(cut, [_photo('a.jpg'), _photo('b.jpg')], user=self.user)
        deleted = self.give(self.visit(back=1, condition=cut), 2)[0]
        self.give(self.visit(back=0, condition=cut, reason='Recheck'), 1)
        self.give(self.visit(back=3, reason='Teeth'), 1)
        # Two of its own, and three of its two visits: not 2 x 3.
        self.assertContains(self.client.get(self.page), 'data-testid="injury-photo-count">5 photos<')
        deleted.soft_delete(self.user)
        self.assertContains(self.client.get(self.page), 'data-testid="injury-photo-count">4 photos<')

    def test_an_injury_with_photos_from_a_visit_only_opens_its_pop_out(self):
        cut = MedicalCondition.objects.create(horse=self.otis, name='Sweet itch', diagnosed_date=self.day(3))
        self.give(self.visit(condition=cut), 1)
        response = self.client.get(self.page)
        self.assertContains(response, 'data-testid="injury-photo-count">1 photo<')

    def test_a_visit_added_from_the_injury_with_a_photo_shows_in_the_injury(self):
        cut = self.injury()
        url = f"{reverse('vet_visit_create')}?horse={self.otis.pk}&condition={cut.pk}"
        response = self.client.post(url, self.data(condition=cut.pk, images=[_photo()]), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['HX-Trigger'], 'popup:changed')
        self.assertContains(response, 'data-testid="photo-from-visit"', count=1)
        self.assertContains(response, 'data-testid="injury-visit-photos">1 photo, in Photos below<')

    def test_the_next_photo_of_the_injury_shows_the_last_photo_from_a_visit(self):
        cut = self.injury(back=5)
        photo, = self.give(self.visit(back=1, condition=cut))
        response = self.client.get(reverse('injury_photos_add', args=[cut.pk]), **POPUP)
        self.assertEqual(response.context['last_photo'], photo)
        self.assertContains(response, 'The last photo, day 4.')
