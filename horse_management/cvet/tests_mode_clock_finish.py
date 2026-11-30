"""C-vet, from the pre-launch review: test mode and real work stay apart, the
phone's clock cannot date a note in the future, and Finish says why when it
does not know the visit.
"""

import json
import uuid
from datetime import timedelta
from decimal import Decimal

from django.test import override_settings
from django.utils import timezone

from billing.models import ExtraCharge, YardCost
from health.models import VetVisit

from . import billing
from .models import Bill, ClinicalNote, NoteLine, SyncReceipt, Visit
from .tests import NOTES, YardCase, note_data
from .tests_billing import BillingCase
from .tests_visit import finish_url, line

TEST = override_settings(CVET_TEST_MODE=True)
REAL = override_settings(CVET_TEST_MODE=False)


class ModeCase(BillingCase):
    def note(self, visit_id, description, price, **extra):
        note_id = str(uuid.uuid4())
        response = self.client.post(NOTES, note_data(
            client_id=note_id, horse_id=str(self.horse.pk), horse_name=self.horse.name, visit_id=visit_id,
            lines=json.dumps([line(description=description, unit_price=price)]), **extra,
        ))
        self.assertEqual(response.status_code, 201, response.content)
        return ClinicalNote.objects.get(client_id=note_id)

    def bill_lines(self, bill):
        return sorted(bill.lines.values_list('description', flat=True))


class TheTrialEndsTests(ModeCase):
    """The phone has an open test visit when test mode is turned off."""

    def setUp(self):
        super().setUp()
        self.visit_id = str(uuid.uuid4())
        with TEST:
            self.test_note = self.note(self.visit_id, 'TEST ITEM', '500.00')
        with REAL:
            self.real_note = self.note(self.visit_id, 'Flu/Tet booster', '65.00')

    def test_the_real_note_is_on_a_real_visit_of_its_own(self):
        self.assertTrue(self.test_note.visit.is_test)
        self.assertFalse(self.real_note.visit.is_test)
        self.assertNotEqual(self.test_note.visit_id, self.real_note.visit_id)
        self.assertEqual(self.test_note.visit.notes.count(), 1)
        self.assertEqual(self.real_note.visit.notes.count(), 1)

    def test_the_next_real_note_joins_the_same_real_visit(self):
        with REAL:
            again = self.note(self.visit_id, 'Sedation', '27.50')
        self.assertEqual(again.visit_id, self.real_note.visit_id)
        self.assertEqual(Visit.objects.count(), 2)

    def test_a_repeat_of_the_real_note_makes_no_second_visit(self):
        with REAL:
            data = note_data(
                client_id=str(self.real_note.client_id), horse_id=str(self.horse.pk),
                horse_name=self.horse.name, visit_id=self.visit_id,
                lines=json.dumps([line()]),
            )
            self.assertEqual(self.client.post(NOTES, data).json()['status'], 'duplicate')
        self.assertEqual((Visit.objects.count(), ClinicalNote.objects.count()), (2, 2))

    def test_finish_makes_a_real_bill_and_the_yards_records(self):
        with REAL:
            data = self.finish(self.visit_id)
        real = Bill.objects.get(is_test=False)
        self.assertEqual(real.number, 'CV-0001')
        self.assertEqual(self.bill_lines(real), ['Flu/Tet booster'])
        self.assertEqual(real.total_inc_vat, Decimal('65.00'))
        self.assertEqual([bill['number'] for bill in data['bills']], ['CV-0001'])
        # The yard has the real work, and none of the test work.
        self.assertEqual(VetVisit.objects.filter(horse=self.horse).count(), 1)
        self.assertEqual(ExtraCharge.objects.filter(horse=self.horse).count(), 1)
        self.assertEqual(YardCost.objects.count(), 1)
        self.real_note.refresh_from_db()
        self.assertIsNotNone(self.real_note.yard_sent_at)

    def test_finish_closes_the_test_visit_too_on_a_test_bill(self):
        with REAL:
            self.finish(self.visit_id)
        self.assertFalse(Visit.objects.exclude(status=Visit.Status.FINISHED).exists())
        test = Bill.objects.get(is_test=True)
        self.assertTrue(test.number.startswith('TEST-'))
        self.assertEqual(self.bill_lines(test), ['TEST ITEM'])
        self.test_note.refresh_from_db()
        self.assertIsNone(self.test_note.yard_sent_at)


class TestModeTurnedOnAgainTests(ModeCase):
    """A real visit is open when test mode is turned on (a demonstration)."""

    def setUp(self):
        super().setUp()
        self.visit_id = str(uuid.uuid4())
        with REAL:
            self.real_note = self.note(self.visit_id, 'Flu/Tet booster', '65.00')
        with TEST:
            self.test_note = self.note(self.visit_id, 'TEST ITEM', '500.00')

    def test_the_test_note_does_not_join_the_real_visit(self):
        self.assertFalse(self.real_note.visit.is_test)
        self.assertTrue(self.test_note.visit.is_test)
        self.assertEqual(self.real_note.visit.notes.count(), 1)

    def test_the_real_bill_has_no_test_item(self):
        with TEST:
            self.finish(self.visit_id)
        real = Bill.objects.get(is_test=False)
        self.assertEqual(self.bill_lines(real), ['Flu/Tet booster'])
        self.assertEqual(real.total_inc_vat, Decimal('65.00'))
        cost = YardCost.objects.get()
        self.assertEqual(cost.amount + cost.vat_amount, Decimal('65.00'))
        self.assertEqual(self.bill_lines(Bill.objects.get(is_test=True)), ['TEST ITEM'])


class OlderMixedVisitTests(ModeCase):
    def test_a_test_note_stored_on_a_real_visit_is_not_on_the_real_bill(self):
        """A note from before this rule. Its item goes on a TEST bill."""
        visit_id = str(uuid.uuid4())
        with REAL:
            real_note = self.note(visit_id, 'Flu/Tet booster', '65.00')
        stray = ClinicalNote.objects.create(
            practice=self.practice, visit=real_note.visit, client_id=uuid.uuid4(), horse=self.horse,
            horse_name=self.horse.name, author=self.vet, author_name='Vet', seen_on=real_note.seen_on,
            written_at=real_note.written_at, findings='', is_test=True,
        )
        NoteLine.objects.create(
            practice=self.practice, note=stray, client_id=uuid.uuid4(), description='TEST ITEM',
            quantity=1, unit_price_inc_vat=Decimal('500.00'), vat_rate=Decimal('20.00'),
        )
        with REAL:
            self.finish(visit_id)
        self.assertEqual(self.bill_lines(Bill.objects.get(is_test=False)), ['Flu/Tet booster'])
        self.assertEqual(self.bill_lines(Bill.objects.get(is_test=True)), ['TEST ITEM'])
        self.assertEqual(billing.unbilled_summary(self.practice, False), (0, Decimal('0.00')))


class PhoneClockTests(YardCase):
    def post(self, when, **extra):
        return self.client.post(NOTES, note_data(device_created_at=when, **extra))

    def test_a_clock_that_is_years_ahead_does_not_date_the_note(self):
        ahead = timezone.now() + timedelta(days=5 * 365)
        response = self.post(ahead.isoformat())
        self.assertEqual(response.status_code, 201)
        note = ClinicalNote.objects.get()
        self.assertEqual(note.seen_on, timezone.localdate())
        self.assertLess(abs(note.written_at - timezone.now()), timedelta(minutes=1))
        # What the phone said is kept, to find the phone with the wrong clock.
        self.assertEqual(SyncReceipt.objects.get().device_created_at, ahead)

    def test_a_clock_that_is_two_minutes_ahead_is_kept(self):
        soon = timezone.now() + timedelta(minutes=2)
        self.post(soon.isoformat())
        self.assertEqual(ClinicalNote.objects.get().written_at, soon)

    def test_a_note_written_three_days_ago_with_no_signal_keeps_its_day(self):
        earlier = timezone.now() - timedelta(days=3)
        self.post(earlier.isoformat())
        self.assertEqual(ClinicalNote.objects.get().seen_on, timezone.localtime(earlier).date())

    def test_a_day_that_does_not_exist_is_refused_not_an_error(self):
        response = self.post('2026-02-30T10:00:00')
        self.assertEqual((response.status_code, response.json()), (400, {'error': 'device_created_at_invalid'}))
        response = self.post(timezone.now().isoformat(), follow_up_date='2026-02-30')
        self.assertEqual((response.status_code, response.json()), (400, {'error': 'follow_up_date_invalid'}))
        self.assertFalse(ClinicalNote.objects.exists())

    def test_a_finish_time_in_the_future_is_now(self):
        visit_id = str(uuid.uuid4())
        self.post(timezone.now().isoformat(), visit_id=visit_id)
        ahead = timezone.now() + timedelta(days=400)
        self.client.post(finish_url(visit_id), {'finished_at': ahead.isoformat()})
        visit = Visit.objects.get()
        self.assertLess(abs(visit.finished_at - timezone.now()), timedelta(minutes=1))


class FinishUnknownVisitTests(YardCase):
    def test_it_answers_in_json_with_the_reason(self):
        response = self.client.post(finish_url(uuid.uuid4()))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertEqual(response.json(), {'error': 'visit_unknown'})

    def test_another_practices_visit_is_unknown(self):
        from .testutils import make_practice, make_vet
        other = make_vet('other', practice=make_practice('Vale Vets'))
        visit_id = str(uuid.uuid4())
        self.client.post(NOTES, note_data(visit_id=visit_id))
        self.client.force_login(other)
        self.assertEqual(self.client.post(finish_url(visit_id)).json(), {'error': 'visit_unknown'})
        self.assertEqual(Visit.objects.get().status, Visit.Status.OPEN)
