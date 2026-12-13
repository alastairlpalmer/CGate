"""The horse Timeline is the full record of a horse
(docs/HORSE_TIMELINE_RECORD.md).

The owner asked (12 Dec 2026) for the Timeline to be a good record of each
comment and update about a horse. A note sent from Telegram went to a place
that the page did not show, and eight kinds of record were not on the
Timeline. Now each of these is a row: a Diary note, the photos of a day, a
training note, training work, breeding, a weight, a document, a departure.
A role sees only the kinds that it can see in the rest of the app.
"""

import io
import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core import horse_record
from core.models import Document, Horse, HorseNote, HorsePhoto, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from health.models import BreedingRecord, ConditionPhoto, HorseMeasurement, MedicalCondition
from training.models import Activity, TrainingNote, WorkType


def _image(name='snap.jpg'):
    from PIL import Image

    buffer = io.BytesIO()
    Image.new('RGB', (64, 64), 'red').save(buffer, format='JPEG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


class Base(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix='cgate-timeline-record-tests-')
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
        self.admin = make_admin('boss')
        self.client.force_login(self.admin)
        self.horse = Horse.objects.create(name='Juniper', sex='mare')
        self.url = reverse('horse_detail', args=[self.horse.pk])

    def events(self, kind=None, user=None):
        if user is not None:
            self.client.force_login(user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.response = response
        events = response.context['timeline_events']
        return [e for e in events if e['type'] == kind] if kind else events

    def pills(self):
        return {key: count for key, _label, count in self.response.context['timeline_filters']}


class NotesAndPhotosTests(Base):
    def test_a_diary_note_is_a_row_with_the_name_of_the_person(self):
        self.admin.first_name, self.admin.last_name = 'Sam', 'Reed'
        self.admin.save()
        HorseNote.objects.create(horse=self.horse, text='Ate all of her feed.', created_by=self.admin)
        rows = self.events('note')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['date'], self.today)
        self.assertEqual(rows[0]['filter'], 'notes')
        # In the Diary card and on the Timeline.
        self.assertContains(self.response, 'Ate all of her feed.', count=2)
        self.assertContains(self.response, 'data-testid="timeline-note"')
        self.assertContains(self.response, 'Sam Reed')
        self.assertEqual(self.pills()['notes'], 1)

    def test_a_view_only_role_reads_the_note(self):
        HorseNote.objects.create(horse=self.horse, text='Quiet in the field.')
        rows = self.events('note', make_user_with_access('viewer', horses='view'))
        self.assertEqual(len(rows), 1)

    def test_the_text_of_a_note_is_escaped(self):
        HorseNote.objects.create(horse=self.horse, text='<script>alert(1)</script>')
        self.events()
        self.assertNotContains(self.response, '<script>alert(1)</script>')

    def test_the_photos_of_a_day_are_one_row(self):
        for caption in ('Left side', 'Right side'):
            HorsePhoto.objects.create(horse=self.horse, image=_image(), caption=caption, uploaded_by=self.admin)
        old = HorsePhoto.objects.create(horse=self.horse, image=_image(), category='arrival')
        HorsePhoto.objects.filter(pk=old.pk).update(taken_at=timezone.now() - timedelta(days=3))
        rows = self.events('photos')
        self.assertEqual([len(row['obj'].photos) for row in rows], [2, 1])
        self.assertEqual(rows[0]['obj'].label, '2 photos')
        self.assertEqual(rows[0]['obj'].notes, ['Left side', 'Right side'])
        self.assertEqual(rows[1]['date'], self.today - timedelta(days=3))
        self.assertEqual(self.pills()['notes'], 2)
        self.assertContains(self.response, 'data-testid="timeline-photo-note"', count=2)
        self.assertContains(self.response, f'data-lightbox-group="timeline-day-{self.today:%Y%m%d}"', count=2)

    def test_a_photo_of_an_injury_stays_on_the_row_of_the_injury(self):
        cut = MedicalCondition.objects.create(horse=self.horse, name='Cut leg', diagnosed_date=self.today)
        photo = HorsePhoto.objects.create(horse=self.horse, image=_image(), category='injury')
        ConditionPhoto.objects.create(condition=cut, photo=photo)
        self.assertEqual(self.events('photos'), [])

    def test_a_deleted_photo_is_not_on_the_timeline(self):
        photo = HorsePhoto.objects.create(horse=self.horse, image=_image())
        photo.delete()
        self.assertEqual(self.events('photos'), [])

    def test_a_training_note_is_a_row_for_a_role_with_training(self):
        TrainingNote.objects.create(horse=self.horse, text='Moved well on the gallop.', created_by=self.admin)
        rows = self.events('training_note')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['filter'], 'notes')
        self.assertContains(self.response, 'Moved well on the gallop.')
        self.assertEqual(self.events('training_note', make_user_with_access('groom', horses='full')), [])
        self.assertNotContains(self.response, 'Moved well on the gallop.')

    @override_settings(TRAINING_ENABLED=False)
    def test_no_training_rows_when_training_is_off(self):
        TrainingNote.objects.create(horse=self.horse, text='Moved well.')
        self.assertEqual(self.events('training_note'), [])


class FullRecordTests(Base):
    def test_training_work_is_a_row(self):
        canter = WorkType.objects.create(name='Canter', kind='ridden', effort=2)
        Activity.objects.create(horse=self.horse, date=self.today, work_type=canter, status='done')
        self.assertEqual(len(self.events('training')), 1)
        self.assertTrue(self.response.context['show_training_card'])
        self.assertEqual(self.events('training', make_user_with_access('groom', horses='full')), [])

    def test_breeding_is_a_row_only_with_breeding_access(self):
        BreedingRecord.objects.create(mare=self.horse, stallion_name='Hip Hop',
                                      date_covered=self.today - timedelta(days=16), status='covered')
        self.assertEqual(len(self.events('breeding')), 1)
        self.assertEqual(self.events('breeding', make_user_with_access('groom', horses='full', health='full')), [])

    def test_a_weight_is_a_row_only_with_health_access(self):
        HorseMeasurement.objects.create(horse=self.horse, date=self.today - timedelta(days=2), weight_kg='512.5',
                                        body_condition='3.0', notes='On the weigh tape.')
        rows = self.events('measurement')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['filter'], 'measurement')
        self.assertContains(self.response, 'data-testid="timeline-measurement"')
        self.assertContains(self.response, 'Body condition 3 of 5')
        self.assertContains(self.response, reverse('measurement_update', args=[rows[0]['obj'].pk]))
        self.assertEqual(self.events('measurement', make_user_with_access('groom', horses='full')), [])
        self.assertNotContains(self.response, 'On the weigh tape.')

    def test_a_document_is_a_row_and_the_card_stays(self):
        document = Document.objects.create(
            horse=self.horse, doc_type='insurance', file=SimpleUploadedFile('cover.pdf', b'%PDF-1.4'),
            uploaded_by=self.admin)
        rows = self.events('document')
        self.assertEqual([row['obj'] for row in rows], [document])
        self.assertEqual(rows[0]['date'], self.today)
        # The Documents card and the Timeline row.
        self.assertContains(self.response, reverse('document_open', args=[document.pk]), count=2)
        document.delete()
        self.assertEqual(self.events('document'), [])

    def test_a_departure_is_a_row_and_a_move_is_not(self):
        owner = Owner.objects.create(name='Pat Lane')
        rate = RateType.objects.create(name='Grass', daily_rate='10.00')
        first, second = Location.objects.create(name='Top Field'), Location.objects.create(name='Low Field')
        day = self.today - timedelta(days=30)
        # A move: the first placement ends on the day before the second starts.
        Placement.objects.create(horse=self.horse, owner=owner, location=first, rate_type=rate,
                                 start_date=day, end_date=day + timedelta(days=9))
        Placement.objects.create(horse=self.horse, owner=owner, location=second, rate_type=rate,
                                 start_date=day + timedelta(days=10), end_date=day + timedelta(days=20))
        rows = self.events('departure')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['obj'].location, second)
        self.assertEqual(rows[0]['date'], day + timedelta(days=20))
        self.assertEqual(rows[0]['filter'], 'placement')
        self.assertContains(self.response, 'Left Low Field')

    def test_a_planned_end_is_not_a_departure(self):
        placement = type('P', (), {})()
        placement.pk, placement.start_date = 1, self.today - timedelta(days=5)
        placement.end_date = self.today + timedelta(days=5)
        self.assertEqual(horse_record.departures([placement], self.today), [])

    def test_the_rows_are_in_date_order_with_the_newest_first(self):
        HorseMeasurement.objects.create(horse=self.horse, date=self.today - timedelta(days=4), weight_kg='500')
        HorseNote.objects.create(horse=self.horse, text='A note for today.')
        TrainingNote.objects.create(horse=self.horse, date=self.today - timedelta(days=2), text='Good work.')
        self.assertEqual([e['type'] for e in self.events()], ['note', 'training_note', 'measurement'])

    def test_the_list_of_notes_says_when_it_is_cut(self):
        HorseNote.objects.bulk_create(
            HorseNote(horse=self.horse, text=f'Note {number}.', organisation_id=self.horse.organisation_id)
            for number in range(horse_record.NOTES + 2))
        self.assertEqual(len(self.events('note')), horse_record.NOTES)
        self.assertContains(self.response, f'Showing the last {horse_record.NOTES} Diary notes.')
