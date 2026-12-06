"""The updates of an injury on the horse's Timeline
(docs/INJURY_CARE_PLAN.md, 2.1).

The owner added photos to an injury (6 Dec 2026) and looked for them on
the Timeline. They were only in the injury pop-out. Now:

- the row of the injury shows the photos of its first day;
- each later day with photos is a row of its own;
- each treatment is a row of its own;
- all of these filter with Conditions;
- every condition opens its pop-out, not only an injury.
"""

import io
import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from billing.models import ServiceProvider
from core.models import Horse
from core.roles_testutils import make_user_with_access
from core.views.horses import TREATMENTS_ON_TIMELINE

from . import injury_photos, treatments, visit_photos
from .models import MedicalCondition, Treatment, VetVisit


def _photo(name='snap.jpg', colour='red'):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new('RGB', (64, 64), colour).save(buffer, format='JPEG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


@override_settings(TRAINING_ENABLED=False)
class Base(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix='cgate-injury-timeline-tests-')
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
        self.user = make_user_with_access('groom', health='full', horses='view')
        self.client.force_login(self.user)
        self.page = reverse('horse_detail', args=[self.otis.pk])

    def day(self, back):
        return self.today - timedelta(days=back)

    def injury(self, name='Cut on the knee', back=5, **more):
        values = {'kind': 'injury', 'body_part': 'near_fore', 'diagnosed_date': self.day(back), **more}
        return MedicalCondition.objects.create(horse=self.otis, name=name, **values)

    def photos(self, condition, back, count=1, caption=''):
        photos, skipped = injury_photos.attach_photos(
            condition, [_photo(f'p{i}.jpg') for i in range(count)], user=self.user, day=self.day(back), caption=caption)
        self.assertEqual(skipped, [])
        return photos

    def events(self, kind=None):
        events = self.client.get(self.page).context['timeline_events']
        return [e for e in events if kind is None or e['type'] == kind]


class PhotoRowTests(Base):
    def test_the_photos_of_the_first_day_are_on_the_row_of_the_injury(self):
        cut = self.injury(back=5)
        self.photos(cut, back=5, count=2)
        [row] = self.events('condition')
        self.assertEqual(len(row['obj'].first_photos), 2)
        self.assertEqual(self.events('condition_photos'), [])
        response = self.client.get(self.page)
        self.assertContains(response, 'alt="Photo 1 of Cut on the knee, day 0"')

    def test_each_later_day_is_a_row(self):
        cut = self.injury(back=5)
        self.photos(cut, back=3, count=2, caption='Swelling is down')
        self.photos(cut, back=3, caption='Swelling is down')
        self.photos(cut, back=0, caption='New bandage')
        rows = self.events('condition_photos')
        self.assertEqual([(r['date'], r['obj'].label, len(r['obj'].photos)) for r in rows],
                         [(self.day(0), 'Day 5', 1), (self.day(3), 'Day 2', 3)])
        self.assertEqual(rows[1]['obj'].notes, ['Swelling is down'])
        response = self.client.get(self.page)
        self.assertContains(response, 'data-testid="photo-day-note"', count=2)
        self.assertContains(response, 'data-lightbox-group="timeline-photos-')

    def test_each_row_is_its_own_set_in_the_viewer(self):
        cut = self.injury(back=5)
        self.photos(cut, back=3)
        self.photos(cut, back=1)
        response = self.client.get(self.page)
        self.assertContains(response, f'data-lightbox-group="timeline-photos-{cut.pk}-2"')
        self.assertContains(response, f'data-lightbox-group="timeline-photos-{cut.pk}-4"')

    def test_the_photos_of_a_visit_or_a_treatment_are_not_a_photos_row(self):
        cut = self.injury(back=5)
        vet = ServiceProvider.objects.create(name='Downland Vets', provider_type='vet')
        visit = VetVisit.objects.create(horse=self.otis, date=self.day(2), reason='Recheck', vet=vet, condition=cut)
        visit_photos.attach_photos(visit, [_photo()], user=self.user)
        treatment = Treatment.objects.create(horse=self.otis, condition=cut, date=self.day(1), what='Cold hosed')
        treatments.attach_photos(treatment, [_photo()], user=self.user)
        self.assertEqual(self.events('condition_photos'), [])
        [row] = self.events('treatment')
        self.assertEqual(len(row['obj'].photos), 1)

    def test_a_deleted_photo_is_not_shown(self):
        cut = self.injury(back=5)
        [photo] = self.photos(cut, back=2)
        photo.deleted_at = timezone.now()
        photo.save(update_fields=['deleted_at'])
        self.assertEqual(self.events('condition_photos'), [])

    def test_the_photos_of_two_conditions_on_one_day_are_two_rows(self):
        cut = self.injury(back=5)
        itch = self.injury(name='Sweet itch', kind='illness', body_part='', back=4)
        self.photos(cut, back=1)
        self.photos(itch, back=1)
        rows = self.events('condition_photos')
        self.assertEqual({r['obj'].condition for r in rows}, {cut, itch})


class TreatmentRowTests(Base):
    def test_a_treatment_is_a_row_on_its_day(self):
        cut = self.injury(back=5)
        Treatment.objects.create(horse=self.otis, condition=cut, date=self.day(1), what='Walked in hand',
                                 minutes=20, notes='Sound at walk')
        [row] = self.events('treatment')
        self.assertEqual(row['date'], self.day(1))
        response = self.client.get(self.page)
        self.assertContains(response, 'Walked in hand')
        self.assertContains(response, 'data-testid="treatment-condition"')
        self.assertContains(response, '20 min')
        self.assertContains(response, 'Sound at walk')
        self.assertContains(response, 'aria-label="Edit treatment record')

    def test_a_treatment_for_nothing_has_no_condition_line(self):
        Treatment.objects.create(horse=self.otis, date=self.today, what='Stretches')
        response = self.client.get(self.page)
        self.assertContains(response, 'Stretches')
        self.assertNotContains(response, 'data-testid="treatment-condition"')

    def test_the_cap_note(self):
        for back in range(TREATMENTS_ON_TIMELINE):
            Treatment.objects.create(horse=self.otis, date=self.day(back % 20), what='Cold hosed')
        response = self.client.get(self.page)
        self.assertEqual(len([e for e in response.context['timeline_events'] if e['type'] == 'treatment']),
                         TREATMENTS_ON_TIMELINE)
        self.assertContains(response, f'Showing the last {TREATMENTS_ON_TIMELINE} treatments.')

    def test_no_cap_note_below_the_cap(self):
        Treatment.objects.create(horse=self.otis, date=self.today, what='Cold hosed')
        self.assertNotContains(self.client.get(self.page), f'Showing the last {TREATMENTS_ON_TIMELINE} treatments.')


class FilterTests(Base):
    def test_photos_and_treatments_filter_with_conditions(self):
        cut = self.injury(back=5)
        self.photos(cut, back=2)
        Treatment.objects.create(horse=self.otis, condition=cut, date=self.day(1), what='Cold hosed')
        response = self.client.get(self.page)
        filters = {e['type']: e['filter'] for e in response.context['timeline_events']}
        self.assertEqual(filters, {'condition': 'condition', 'condition_photos': 'condition', 'treatment': 'condition'})
        self.assertIn(('condition', 'Conditions', 3), response.context['timeline_filters'])


class PopOutLinkTests(Base):
    def test_every_kind_of_condition_opens_its_pop_out(self):
        for kind, name in (('injury', 'Cut'), ('illness', 'Cough'), ('other', 'Sweet itch')):
            condition = self.injury(name=name, kind=kind, body_part='')
            url = reverse('injury_detail', args=[condition.pk])
            response = self.client.get(self.page)
            # The condition list and the Timeline row.
            self.assertContains(response, f'hx-get="{url}"', count=2)

    def test_the_pop_out_opens_for_an_illness(self):
        cough = self.injury(name='Cough', kind='illness', body_part='')
        response = self.client.get(reverse('injury_detail', args=[cough.pk]),
                                   HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-testid="injury-treatments"')


class AccessTests(Base):
    def test_a_role_without_health_sees_no_updates(self):
        cut = self.injury(back=5)
        self.photos(cut, back=5)
        self.photos(cut, back=2)
        Treatment.objects.create(horse=self.otis, condition=cut, date=self.day(1), what='Cold hosed')
        self.client.force_login(make_user_with_access('rider', horses='view'))
        response = self.client.get(self.page)
        kinds = {e['type'] for e in response.context['timeline_events']}
        self.assertNotIn('treatment', kinds)
        self.assertNotIn('condition_photos', kinds)
        self.assertNotContains(response, 'Cold hosed')
        self.assertNotContains(response, 'data-testid="photo-strip"')
        self.assertNotContains(response, reverse('injury_detail', args=[cut.pk]))

    def test_view_on_health_sees_the_updates_but_no_edit(self):
        cut = self.injury(back=5)
        Treatment.objects.create(horse=self.otis, condition=cut, date=self.day(1), what='Cold hosed')
        self.client.force_login(make_user_with_access('watcher', health='view', horses='view'))
        response = self.client.get(self.page)
        self.assertContains(response, 'Cold hosed')
        self.assertNotContains(response, 'aria-label="Edit treatment record')

    def test_the_photo_count_of_an_injury_counts_its_treatment_photos(self):
        cut = self.injury(back=5)
        self.photos(cut, back=5)
        treatment = Treatment.objects.create(horse=self.otis, condition=cut, date=self.day(1), what='Cold hosed')
        treatments.attach_photos(treatment, [_photo(), _photo('b.jpg')], user=self.user)
        response = self.client.get(self.page)
        self.assertContains(response, '3 photos</span>')
