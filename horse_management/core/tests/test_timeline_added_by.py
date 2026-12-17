"""Each row of the horse Timeline says who added it
(docs/TIMELINE_ADDED_BY_PLAN.md).

The owner asked (15 Dec 2026) for a small label on each row: a supplier
(a vet, a farrier) or a person of the yard. The label is who added the
record, not who did the work. A row that the app cannot tell has no label.
"""

import contextlib
import shutil
import tempfile
from datetime import timedelta
from types import SimpleNamespace

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from simple_history.models import HistoricalRecords

from billing.models import ServiceItem, ServiceProvider
from core import horse_record
from core.models import Document, Horse, HorseNote, HorsePhoto, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from core.tests.test_horse_timeline_record import _image
from health.models import FarrierVisit, Treatment, Vaccination, VaccinationType, VetVisit
from health.test_farrier_today import make_farrier
from training import horse as training_horse
from training import services as training_services
from training.models import HorseTraining


@contextlib.contextmanager
def signed_in(user):
    """Run the code as if inside a request of ``user``: what
    core.audit.request_user reads."""
    HistoricalRecords.context.request = SimpleNamespace(user=user)
    try:
        yield
    finally:
        del HistoricalRecords.context.request


class Base(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix='cgate-added-by-tests-')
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
        self.admin = make_admin('boss', first_name='Sam', last_name='Reed')
        self.client.force_login(self.admin)
        self.horse = Horse.objects.create(name='Juniper', sex='mare')
        self.url = reverse('horse_detail', args=[self.horse.pk])

    def events(self, kind=None):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.response = response
        events = response.context['timeline_events']
        return [e for e in events if e['type'] == kind] if kind else events

    def labels(self, kind):
        return [[who.text for who in event['by']] for event in self.events(kind)]


class SaveTests(Base):
    """``created_by`` is filled from the request on a new row."""

    def test_a_record_added_in_a_request_keeps_the_person(self):
        with signed_in(self.admin):
            visit = VetVisit.objects.create(horse=self.horse, date=self.today, reason='Scope')
        self.assertEqual(visit.created_by, self.admin)

    def test_a_record_added_with_no_request_has_no_person(self):
        visit = VetVisit.objects.create(horse=self.horse, date=self.today, reason='Scope')
        self.assertIsNone(visit.created_by)

    def test_a_later_save_by_another_person_does_not_change_it(self):
        with signed_in(self.admin):
            visit = VetVisit.objects.create(horse=self.horse, date=self.today, reason='Scope')
        other = make_admin('other')
        with signed_in(other):
            visit.reason = 'Scope and wash'
            visit.save()
        visit.refresh_from_db()
        self.assertEqual(visit.created_by, self.admin)

    def test_the_vaccination_form_keeps_the_person(self):
        flu = VaccinationType.objects.create(name='Flu', interval_months=6)
        response = self.client.post(reverse('vaccination_create'), {
            'horse': self.horse.pk, 'vaccination_type': flu.pk, 'date_given': self.today.isoformat(),
            'next_due_date': '', 'vet': '', 'batch_number': '', 'cost': '', 'notes': '',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Vaccination.objects.get().created_by, self.admin)

    def test_the_field_is_not_on_the_forms(self):
        response = self.client.get(reverse('vaccination_create') + f'?horse={self.horse.pk}')
        self.assertNotContains(response, 'name="created_by"')

    def test_a_training_status_change_keeps_the_person(self):
        with signed_in(self.admin):
            training_services.set_status(self.horse, HorseTraining.Status.BOX_REST, self.today)
        changes = training_horse.status_changes(self.horse)
        self.assertEqual(changes[-1].user_id, self.admin.pk)


class YardRowTests(Base):
    def test_a_yard_row_shows_the_first_name(self):
        HorseNote.objects.create(horse=self.horse, text='Ate up.', created_by=self.admin)
        [row] = self.events('note')
        [who] = row['by']
        self.assertEqual((who.group, who.kind, who.name), ('yard', 'Yard', 'Sam'))
        self.assertEqual(who.text, 'Yard · Sam')
        # The full name is in the tooltip: two people can have one first name.
        self.assertEqual(who.title, 'Added by Sam Reed (yard)')

    def test_a_person_with_no_first_name_shows_the_user_name(self):
        groom = make_user_with_access('groom.one@example.com', horses='full')
        HorseNote.objects.create(horse=self.horse, text='New rug.', created_by=groom)
        [row] = self.events('note')
        self.assertEqual(row['by'][0].name, 'groom.one')

    def test_each_kind_reads_its_own_field(self):
        Treatment.objects.create(horse=self.horse, date=self.today, what='Cold hosed', recorded_by=self.admin)
        Document.objects.create(
            horse=self.horse, title='Passport', doc_type='passport', file=_image('p.jpg'), uploaded_by=self.admin)
        VetVisit.objects.create(horse=self.horse, date=self.today, reason='Scope', created_by=self.admin)
        self.assertEqual(self.labels('treatment'), [['Yard · Sam']])
        self.assertEqual(self.labels('document'), [['Yard · Sam']])
        self.assertEqual(self.labels('vet_visit'), [['Yard · Sam']])

    def test_a_vet_record_that_the_yard_typed_is_a_yard_row(self):
        # "Added by", not "done by": the vet stays in the body of the row.
        vet = ServiceProvider.objects.create(name='Ames Equine', provider_type='vet')
        VetVisit.objects.create(horse=self.horse, date=self.today, reason='Scope', vet=vet, created_by=self.admin)
        self.assertEqual(self.labels('vet_visit'), [['Yard · Sam']])

    def test_a_row_with_no_person_has_no_label(self):
        VetVisit.objects.create(horse=self.horse, date=self.today, reason='Scope')
        [row] = self.events('vet_visit')
        self.assertEqual((row['by'], row['by_more']), ([], 0))
        self.assertNotContains(self.response, 'data-testid="added-by"')

    def test_a_departure_has_no_label(self):
        place = Location.objects.create(name='Top Field', site='Main')
        Placement.objects.create(
            horse=self.horse, owner=Owner.objects.create(name='Jo'), location=place,
            rate_type=RateType.objects.create(name='Grass', daily_rate=5),
            start_date=self.today - timedelta(days=30), end_date=self.today - timedelta(days=2),
            created_by=self.admin,
        )
        [row] = self.events('departure')
        self.assertEqual(row['by'], [])
        self.assertEqual(self.labels('placement'), [['Yard · Sam']])

    def test_a_photo_day_shows_two_people_then_a_count(self):
        people = [self.admin] + [make_user_with_access(f'p{n}', horses='full') for n in range(3)]
        for person in people:
            HorsePhoto.objects.create(horse=self.horse, image=_image(), uploaded_by=person)
        [row] = self.events('photos')
        self.assertEqual(len(row['by']), 2)
        self.assertEqual(row['by_more'], 2)
        self.assertContains(self.response, 'and 2 more')


class SupplierRowTests(Base):
    def setUp(self):
        super().setUp()
        self.farrier, self.provider = make_farrier(name='J Smith Farriery')

    def test_a_farrier_login_is_a_supplier_with_the_business_name(self):
        FarrierVisit.objects.create(horse=self.horse, date=self.today, work_done='trim', created_by=self.farrier)
        [row] = self.events('farrier')
        [who] = row['by']
        self.assertEqual((who.group, who.text, who.icon), ('supplier', 'Farrier · J Smith Farriery', 'i-horseshoe'))

    def test_the_farrier_page_fills_created_by(self):
        trim = ServiceItem.objects.create(
            name='Trim', category='farrier', price=35, farrier_work='trim', provider=self.provider)
        self.client.force_login(self.farrier)
        response = self.client.post(
            reverse('farrier:horse_add', args=[self.horse.pk]), {'item': trim.pk}, HTTP_HX_REQUEST='true')
        self.assertLess(response.status_code, 400)
        self.assertEqual(FarrierVisit.objects.get(horse=self.horse).created_by, self.farrier)

    def test_a_supplier_of_another_type_has_its_short_name(self):
        self.provider.provider_type = 'other'
        self.provider.save()
        HorseNote.objects.create(horse=self.horse, text='Saw a cut.', created_by=self.farrier)
        self.assertEqual(self.labels('note'), [['Supplier · J Smith Farriery']])

    def test_the_html_shows_the_group_and_a_text_for_a_screen_reader(self):
        FarrierVisit.objects.create(horse=self.horse, date=self.today, work_done='trim', created_by=self.farrier)
        HorseNote.objects.create(horse=self.horse, text='Ate up.', created_by=self.admin)
        self.events()
        html = self.response.content.decode()
        self.assertIn('bg-info-blue-50 text-info-blue" title="Added by J Smith Farriery (farrier)"', html)
        self.assertIn('bg-sage-50 text-sage" title="Added by Sam Reed (yard)"', html)
        # Never rust: on the Timeline it means "needs attention".
        self.assertNotIn('saddle" title="Added by', html)
        self.assertContains(self.response, 'Added by J Smith Farriery, farrier')
        self.assertContains(self.response, 'Added by Sam, yard')
        self.assertContains(self.response, 'id="i-user"')

    def test_the_list_preview_shows_the_label(self):
        FarrierVisit.objects.create(horse=self.horse, date=self.today, work_done='trim', created_by=self.farrier)
        response = self.client.get(
            reverse('horse_preview', args=[self.horse.pk]),
            HTTP_HX_REQUEST='true', HTTP_HX_TARGET='horse-preview-body')
        self.assertContains(response, 'Farrier · J Smith Farriery')


class QueryTests(Base):
    """One query for the labels of all the rows, however many people."""

    def count(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as queries:
            self.assertEqual(self.client.get(self.url).status_code, 200)
        return len(queries)

    def test_more_people_make_no_more_queries(self):
        # Each kind is on the page before the count, so the cards make the
        # same queries both times: only the people change.
        farrier, _provider = make_farrier(name='J Smith')
        HorseNote.objects.create(horse=self.horse, text='One.', created_by=self.admin)
        VetVisit.objects.create(horse=self.horse, date=self.today, reason='Visit', created_by=self.admin)
        FarrierVisit.objects.create(horse=self.horse, date=self.today, work_done='trim', created_by=farrier)
        # The first visit makes the yard's settings row: count from the second.
        self.count()
        before = self.count()
        for n in range(4):
            person = make_user_with_access(f'q{n}', horses='full')
            HorseNote.objects.create(horse=self.horse, text=f'Note {n}.', created_by=person)
            VetVisit.objects.create(
                horse=self.horse, date=self.today - timedelta(days=n + 1), reason=f'Visit {n}', created_by=person)
        self.assertEqual(self.count(), before)

    def test_the_labels_cost_two_queries(self):
        # The people, and the service providers of this yard.
        HorseNote.objects.create(horse=self.horse, text='One.', created_by=self.admin)
        events = [{'type': 'note', 'obj': HorseNote.objects.get()}]
        with self.assertNumQueries(2):
            horse_record.mark_added_by(events)
        with self.assertNumQueries(0):
            horse_record.mark_added_by([{'type': 'note', 'obj': HorseNote(horse=self.horse, text='x')}])

    def test_the_rows_have_their_labels(self):
        HorseNote.objects.create(horse=self.horse, text='One.', created_by=self.admin)
        rows = self.events()
        self.assertTrue(all('by' in row and 'by_more' in row for row in rows))


class WhoTests(TestCase):
    def test_no_user_is_none(self):
        self.assertIsNone(horse_record.who(None))
