"""After a failure, the next call finishes the job (cvet.billing).

Pre-launch review, C-vet: ``close_out`` did not continue after a failure
part of the way through.

* A Finish that stopped after the bill was made: the phone sent Finish
  again and got 200, but the bill had no cost in the yard's books and
  the yard got no email, for good.
* A note that arrived after Finish and whose ``close_out`` failed: the
  phone sent the note again, got "duplicate", and marked it as sent. The
  note never went into the yard's records. **Bill it now** then billed
  the yard for it, and no owner was ever charged.

Now each step reads what is stored and does what is missing. These tests
stop a request at each point and then send it again.
"""

import json
import threading
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core import mail
from django.db import connection, transaction
from django.test import TransactionTestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone

from billing.models import ExtraCharge, YardCost
from core.models import BusinessSettings, Horse
from health.models import VetVisit

from . import billing
from .models import Bill, ClinicalNote, Practice, PracticeYardLink, Visit
from .tests import NOTES, note_data
from .tests_billing import BillingCase
from .tests_visit import finish_url, line
from .testutils import make_practice, make_vet


class Stop(Exception):
    """The request stops here: the server is restarted, or the database does not answer."""


class ResumeCase(BillingCase):
    def finish_stops(self, visit_id, where):
        """Finish the visit, in a request that stops at ``where``, a function of cvet.billing."""
        with mock.patch.object(billing, where, side_effect=Stop):
            with self.assertRaises(Stop), self.captureOnCommitCallbacks(execute=True):
                self.client.post(finish_url(visit_id))

    def late_note(self, visit_id, **extra):
        """The form of a note that arrives after Finish visit. Send it with ``send``."""
        return note_data(
            horse_id=str(self.horse.pk), visit_id=visit_id,
            lines=json.dumps([line(description='Visit fee', unit_price='40.00')]), **extra,
        )

    def send(self, data):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(NOTES, data)

    def bill_now(self):
        """Bill it now, for the practice as a new request reads it (``self.practice`` keeps its first link)."""
        with self.captureOnCommitCallbacks(execute=True):
            return billing.bill_now(Practice.objects.get(pk=self.practice.pk))

    def send_stops(self, data):
        """Send a note in a request that stores it and then stops in close_out."""
        with mock.patch.object(billing, 'close_out', side_effect=Stop):
            with self.assertRaises(Stop):
                self.client.post(NOTES, data)
        self.assertTrue(ClinicalNote.objects.filter(client_id=data['client_id']).exists())


class FinishAgainTests(ResumeCase):
    """The phone sends Finish again after an error. The second one finishes the job."""

    def test_a_stop_after_the_bill_leaves_the_bill_with_its_cost(self):
        visit_id = self.visit((self.horse, [line()], {}))
        self.finish_stops(visit_id, '_email_yard')
        bill = Bill.objects.get()
        self.assertEqual(YardCost.objects.get(), bill.yard_cost)
        self.assertEqual(mail.outbox, [])
        self.assertIsNone(bill.emailed_at)

    def test_finish_again_sends_the_email_that_did_not_go(self):
        visit_id = self.visit((self.horse, [line()], {}))
        self.finish_stops(visit_id, '_email_yard')
        self.finish(visit_id)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('CV-0001', mail.outbox[0].subject)
        self.assertIsNotNone(Bill.objects.get().emailed_at)
        # Nothing twice.
        self.assertEqual((Bill.objects.count(), YardCost.objects.count(), ExtraCharge.objects.count()), (1, 1, 1))
        self.finish(visit_id)
        self.assertEqual(len(mail.outbox), 1)

    def test_a_stop_in_the_cost_leaves_no_bill_and_no_gap_in_the_numbers(self):
        """The bill and its cost are one transaction: both, or none."""
        visit_id = self.visit((self.horse, [line()], {}))
        self.finish_stops(visit_id, '_record_yard_cost')
        self.assertFalse(Bill.objects.exists())
        self.assertFalse(YardCost.objects.exists())
        self.finish(visit_id)
        bill = Bill.objects.get()
        self.assertEqual(bill.number, 'CV-0001')
        self.assertEqual(YardCost.objects.get(), bill.yard_cost)
        self.assertEqual(len(mail.outbox), 1)

    def test_a_stop_before_the_bill_keeps_what_the_yard_must_know(self):
        """The note went to the yard in the first request. Its warning is
        stored on the note, so the email of the second request has it."""
        loose = Horse.objects.create(name='No Owner Ned')
        visit_id = self.visit((loose, [line()], {}))
        self.finish_stops(visit_id, 'make_bills')
        note = ClinicalNote.objects.get()
        self.assertIsNotNone(note.yard_sent_at)
        self.assertFalse(Bill.objects.exists())

        self.finish(visit_id)
        self.assertEqual(VetVisit.objects.count(), 1)          # the note went one time only
        html = mail.outbox[0].alternatives[0][0]
        self.assertIn('No Owner Ned', html)
        self.assertIn('has no', html)

    def test_a_stop_between_two_notes_sends_the_second_one_the_next_time(self):
        second = Horse.objects.create(name='Clover')
        visit_id = self.visit((self.horse, [line()], {}), (second, [line(description='Sedation')], {}))
        real = billing.send_note_to_yard
        calls = []

        def first_one_only(note, link):
            calls.append(note.pk)
            if len(calls) > 1:
                raise Stop
            return real(note, link)

        with mock.patch.object(billing, 'send_note_to_yard', side_effect=first_one_only):
            with self.assertRaises(Stop):
                self.client.post(finish_url(visit_id))
        self.assertEqual(ClinicalNote.objects.filter(yard_sent_at__isnull=False).count(), 1)
        self.assertFalse(Bill.objects.exists())

        self.finish(visit_id)
        self.assertFalse(ClinicalNote.objects.filter(yard_sent_at__isnull=True).exists())
        self.assertEqual(VetVisit.objects.count(), 2)
        self.assertEqual(Bill.objects.get().total_inc_vat, Decimal('130.00'))

    def test_charges_turned_off_makes_no_cost_and_the_email_still_goes(self):
        PracticeYardLink.objects.update(sends_charges=False)
        self.finish(self.visit((self.horse, [line()], {})))
        self.assertFalse(YardCost.objects.exists())
        self.assertEqual(len(mail.outbox), 1)


class NoteAgainTests(ResumeCase):
    """A note that arrived after Finish visit, sent again after an error."""

    def setUp(self):
        super().setUp()
        self.visit_id = self.visit((self.horse, [line()], {}))
        self.finish(self.visit_id)
        mail.outbox.clear()

    def test_the_second_attempt_finishes_the_job(self):
        data = self.late_note(self.visit_id)
        self.send_stops(data)
        note = ClinicalNote.objects.get(client_id=data['client_id'])
        self.assertIsNone(note.yard_sent_at)
        self.assertEqual(Bill.objects.count(), 1)

        response = self.send(data)
        self.assertEqual((response.status_code, response.json()['status']), (200, 'duplicate'))
        note.refresh_from_db()
        self.assertIsNotNone(note.yard_sent_at)
        # The owner is charged for it, the yard is billed for it, and the yard has the bill.
        self.assertEqual(sorted(ExtraCharge.objects.values_list('amount', flat=True)), [Decimal('40.00'), Decimal('65.00')])
        second = Bill.objects.order_by('pk').last()
        self.assertEqual((second.number, second.total_inc_vat), ('CV-0002', Decimal('40.00')))
        self.assertEqual(YardCost.objects.count(), 2)
        self.assertEqual([message.subject.split(' from ')[0] for message in mail.outbox], ['Vet bill CV-0002'])

    def test_a_third_attempt_makes_nothing_twice(self):
        data = self.late_note(self.visit_id)
        self.send_stops(data)
        self.send(data)
        self.send(data)
        self.assertEqual((Bill.objects.count(), YardCost.objects.count(), VetVisit.objects.count()), (2, 2, 2))
        self.assertEqual(ExtraCharge.objects.count(), 2)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(ClinicalNote.objects.count(), 2)

    def test_a_second_failure_is_an_error_so_the_phone_keeps_the_note(self):
        data = self.late_note(self.visit_id)
        self.send_stops(data)
        self.send_stops(data)
        self.assertEqual(self.send(data).json()['status'], 'duplicate')
        self.assertEqual(Bill.objects.count(), 2)

    def test_a_repeat_for_an_open_visit_bills_nothing(self):
        open_visit = self.visit((self.horse, [line()], {}))
        data = self.late_note(open_visit)
        self.assertEqual(self.send(data).status_code, 201)
        with mock.patch.object(billing, 'close_out') as close_out:
            self.assertEqual(self.send(data).json()['status'], 'duplicate')
        close_out.assert_not_called()
        self.assertEqual(Bill.objects.count(), 1)

    def test_a_repeat_from_another_practice_is_refused_and_does_nothing(self):
        data = self.late_note(self.visit_id)
        self.send_stops(data)
        self.client.force_login(make_vet('other', make_practice('Dale Vets')))
        with mock.patch.object(billing, 'close_out') as close_out:
            self.assertEqual(self.client.post(NOTES, data).status_code, 409)
        close_out.assert_not_called()


class BillNowTests(ResumeCase):
    """Bill it now, and the monthly run: a note goes to the yard before it is billed."""

    def test_bill_it_now_sends_a_note_that_never_went_to_the_yard(self):
        """The phone did not send the note again (it was lost, or reset).
        Before, the yard was billed £40 and no owner was charged for it."""
        visit_id = self.visit((self.horse, [line()], {}))
        self.finish(visit_id)
        mail.outbox.clear()
        data = self.late_note(visit_id)
        self.send_stops(data)
        self.assertContains(self.client.get('/c-vet/bills/'), 'Not on a bill yet: £40.00')

        with self.captureOnCommitCallbacks(execute=True):
            self.client.post('/c-vet/bills/now/')
        self.assertIsNotNone(ClinicalNote.objects.get(client_id=data['client_id']).yard_sent_at)
        self.assertEqual(sorted(ExtraCharge.objects.values_list('amount', flat=True)), [Decimal('40.00'), Decimal('65.00')])
        self.assertEqual(Bill.objects.order_by('pk').last().total_inc_vat, Decimal('40.00'))
        self.assertEqual(YardCost.objects.count(), 2)
        self.assertEqual(len(mail.outbox), 1)

    def test_the_monthly_run_does_the_same(self):
        PracticeYardLink.objects.update(bill_when='month')
        visit_id = self.visit((self.horse, [line()], {}))
        self.finish(visit_id)
        data = self.late_note(visit_id)
        self.send_stops(data)
        Visit.objects.update(date=timezone.localdate().replace(day=1) - timedelta(days=3))

        with self.captureOnCommitCallbacks(execute=True):
            bills = billing.bill_month_end()
        self.assertEqual([bill.total_inc_vat for bill in bills], [Decimal('105.00')])
        self.assertFalse(ClinicalNote.objects.filter(yard_sent_at__isnull=True).exists())
        self.assertEqual(sorted(ExtraCharge.objects.values_list('amount', flat=True)), [Decimal('40.00'), Decimal('65.00')])

    def test_the_months_email_has_what_the_yard_must_know(self):
        """The warning is made when the visit is finished and the bill a
        month later. Before, the monthly email never had it."""
        PracticeYardLink.objects.update(bill_when='month')
        loose = Horse.objects.create(name='No Owner Ned')
        self.finish(self.visit((loose, [line()], {})))
        self.assertEqual(mail.outbox, [])
        Visit.objects.update(date=timezone.localdate().replace(day=1) - timedelta(days=3))
        with self.captureOnCommitCallbacks(execute=True):
            billing.bill_month_end()
        html = mail.outbox[0].alternatives[0][0]
        self.assertIn('No Owner Ned', html)
        self.assertIn('has no', html)

    def test_a_note_that_went_to_the_yard_is_not_sent_again(self):
        PracticeYardLink.objects.update(bill_when='month')
        self.finish(self.visit((self.horse, [line()], {})))
        self.bill_now()
        self.assertEqual((VetVisit.objects.count(), ExtraCharge.objects.count()), (1, 1))

    def test_nothing_goes_to_the_yard_when_the_link_has_ended(self):
        PracticeYardLink.objects.update(bill_when='month')
        visit_id = self.visit((self.horse, [line()], {}))
        self.finish(visit_id)
        data = self.late_note(visit_id)
        self.send_stops(data)
        PracticeYardLink.objects.update(ended_on=timezone.localdate())
        bills = self.bill_now()
        self.assertEqual(len(bills), 1)
        self.assertIsNone(ClinicalNote.objects.get(client_id=data['client_id']).yard_sent_at)
        self.assertEqual((VetVisit.objects.count(), YardCost.objects.count()), (1, 0))
        self.assertEqual(mail.outbox, [])

    @override_settings(CVET_TEST_MODE=True)
    def test_test_work_is_billed_on_a_test_bill_and_nothing_goes_to_the_yard(self):
        PracticeYardLink.objects.update(bill_when='month')
        self.finish(self.visit((self.horse, [line()], {})))
        bills = self.bill_now()
        self.assertEqual([bill.number for bill in bills], ['TEST-CV-0001'])
        self.assertEqual((VetVisit.objects.count(), YardCost.objects.count(), ExtraCharge.objects.count()), (0, 0, 0))
        self.assertEqual(mail.outbox, [])

    def test_one_practice_that_fails_does_not_stop_the_months_bills_of_the_others(self):
        PracticeYardLink.objects.update(bill_when='month')
        self.finish(self.visit((self.horse, [line()], {})))
        other = make_practice('Dale Vets')
        PracticeYardLink.objects.filter(practice=other).update(bill_when='month')
        self.client.force_login(make_vet('other', other))
        self.finish(self.visit((self.horse, [line(description='Sedation', unit_price='27.50')], {})))
        Visit.objects.update(date=timezone.localdate().replace(day=1) - timedelta(days=3))

        real = billing.bill_now

        def first_practice_fails(practice, **kwargs):
            if practice.pk == self.practice.pk:
                raise Stop
            return real(practice, **kwargs)

        with mock.patch.object(billing, 'bill_now', side_effect=first_practice_fails):
            with self.assertRaises(billing.MonthEndFailed):
                billing.bill_month_end()
        self.assertEqual(list(Bill.objects.values_list('practice', 'total_inc_vat')), [(other.pk, Decimal('27.50'))])
        # The next run bills what is left.
        self.assertEqual([bill.practice for bill in billing.bill_month_end()], [self.practice])


class YardEmailTests(ResumeCase):
    """An email to the yard that did not go is tried again on the next call."""

    def mail_server_down(self):
        return mock.patch('notifications.mail._Message.send', side_effect=OSError('no mail server'))

    def test_an_email_that_failed_goes_with_the_next_visit(self):
        with self.mail_server_down():
            self.finish(self.visit((self.horse, [line()], {})))
        self.assertEqual(mail.outbox, [])
        self.assertIsNone(Bill.objects.get().emailed_at)

        self.finish(self.visit((self.horse, [line(description='Sedation')], {})))
        self.assertEqual(
            [message.subject.split(' from ')[0] for message in mail.outbox], ['Vet bill CV-0001', 'Vet bill CV-0002'],
        )
        self.assertFalse(Bill.objects.filter(emailed_at__isnull=True).exists())

    def test_it_stops_at_the_first_email_that_does_not_go(self):
        """Each try waits for the mail server, in a request that the phone waits for."""
        with self.mail_server_down():
            self.finish(self.visit((self.horse, [line()], {})))
            self.finish(self.visit((self.horse, [line()], {})))
        with self.mail_server_down() as send:
            self.assertEqual(billing.email_unsent_bills(self.practice.pk), 0)
        self.assertEqual(send.call_count, 1)
        self.assertEqual(billing.email_unsent_bills(self.practice.pk), 2)

    def test_an_old_bill_is_not_sent_again(self):
        with self.mail_server_down():
            self.finish(self.visit((self.horse, [line()], {})))
        Bill.objects.update(issued_at=timezone.now() - timedelta(days=billing.YARD_EMAIL_RETRY_DAYS, hours=1))
        self.assertEqual(billing.email_unsent_bills(self.practice.pk), 0)
        self.assertEqual(mail.outbox, [])

    def test_a_bill_that_went_is_not_sent_again(self):
        self.finish(self.visit((self.horse, [line()], {})))
        self.assertIsNone(billing.email_bill_to_yard(Bill.objects.get().pk))
        self.assertEqual(len(mail.outbox), 1)

    def test_a_yard_with_no_address_gets_the_bill_when_it_has_one(self):
        BusinessSettings.objects.update(email='')
        self.finish(self.visit((self.horse, [line()], {})))
        self.assertEqual(mail.outbox, [])
        BusinessSettings.objects.update(email='office@palmerfarm.example')
        self.finish(self.visit((self.horse, [line()], {})))
        self.assertEqual(len(mail.outbox), 2)

    def test_a_bill_to_an_owner_is_never_sent_to_the_yard(self):
        self.finish(self.visit((self.horse, [line()], {})))
        Bill.objects.update(emailed_at=None, bill_to='owners')
        self.assertEqual(billing.email_unsent_bills(self.practice.pk), 0)

    def test_another_practices_bill_is_not_sent_by_this_practices_call(self):
        with self.mail_server_down():
            self.finish(self.visit((self.horse, [line()], {})))
        other = make_practice('Dale Vets')
        self.assertEqual(billing.email_unsent_bills(other.pk), 0)
        self.assertEqual(mail.outbox, [])


@override_settings(CVET_ENABLED=True, CVET_TEST_MODE=False)
@skipUnlessDBFeature('has_select_for_update_skip_locked')
class OneEmailAtATimeTests(TransactionTestCase):
    """Two requests find the same bill not sent. The yard gets one email.

    Needs real row locks, so it runs on PostgreSQL only (the CI job
    ``test-postgres``). SQLite has none.
    """

    def test_a_bill_that_another_request_is_sending_is_skipped(self):
        BusinessSettings.objects.create(business_name='Palmer Farm', email='office@palmerfarm.example')
        practice = make_practice()
        bill = Bill.objects.create(
            practice=practice, number='CV-0001', bill_to='yard', to_name='Palmer Farm',
            date=timezone.localdate(), total_inc_vat=Decimal('65.00'), total_vat=Decimal('10.83'),
        )
        locked, release = threading.Event(), threading.Event()

        def other_request():
            try:
                with transaction.atomic():
                    Bill.objects.select_for_update().get(pk=bill.pk)
                    locked.set()
                    release.wait(20)
            finally:
                connection.close()

        thread = threading.Thread(target=other_request)
        thread.start()
        try:
            self.assertTrue(locked.wait(20))
            self.assertIsNone(billing.email_bill_to_yard(bill.pk))
            self.assertEqual(mail.outbox, [])
        finally:
            release.set()
            thread.join()
        # The other request did not send it after all: the next call does.
        self.assertTrue(billing.email_bill_to_yard(bill.pk))
        self.assertEqual(len(mail.outbox), 1)
