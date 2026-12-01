"""Farrier page: a visit left open on an earlier day, and a visit the yard has paid for.

Pre-launch review, money and records:

* A visit is one day's work. When the farrier did not tap Finish visit,
  the visit stayed open, and the work of the next visit went on it: dated
  and billed on the earlier day, and a second line for the same horse
  replaced the first one. Now the earlier visit is finished first, with
  its own date, and today's work goes on a new visit.
* Once the yard has paid the farrier for a visit, the cost of its lines
  cannot change: the payment is one yard cost for the visits of the month.
"""

from datetime import timedelta
from decimal import Decimal

from django.core import mail
from django.urls import reverse

from billing.models import ExtraCharge, YardCost
from core.roles_testutils import make_admin
from health import farrier, farrier_yard
from health.models import FarrierNote, FarrierVisit, ProviderVisit

from .test_farrier_finish import FinishBase


class EarlierVisitBase(FinishBase):
    def setUp(self):
        super().setUp()
        self.earlier_day = self.today - timedelta(days=42)

    def leave_open(self, *horses):
        """The farrier added these horses 42 days ago and did not tap Finish."""
        for horse in horses:
            self.add(horse, self.full_set)
        visit = farrier.open_visit(self.provider)
        ProviderVisit.objects.filter(pk=visit.pk).update(date=self.earlier_day)
        for line in visit.farrier_visits.all():
            line.date = self.earlier_day
            line.next_due_date = None      # worked out again from the date
            line.save()
        return ProviderVisit.objects.get(pk=visit.pk)


class EarlierVisitTests(EarlierVisitBase):
    def test_todays_work_goes_on_a_new_visit_with_todays_date(self):
        earlier = self.leave_open(self.bramble)
        self.add(self.juno, self.trim)
        today_visit = farrier.open_visit(self.provider)
        self.assertNotEqual(today_visit.pk, earlier.pk)
        self.assertEqual(today_visit.date, self.today)
        line = today_visit.farrier_visits.get()
        self.assertEqual((line.horse, line.date), (self.juno, self.today))
        self.assertGreater(line.next_due_date, self.today)

    def test_the_earlier_visit_is_finished_and_billed_with_its_own_date(self):
        earlier = self.leave_open(self.bramble)
        self.add(self.juno, self.trim)
        earlier.refresh_from_db()
        self.assertEqual(earlier.status, ProviderVisit.Status.FINISHED)
        self.assertEqual(earlier.date, self.earlier_day)
        charge = ExtraCharge.objects.get(horse=self.bramble)
        self.assertEqual((charge.amount, charge.date), (Decimal('95.00'), self.earlier_day))
        # Today's line is not billed before the farrier finishes today's visit.
        self.assertFalse(ExtraCharge.objects.filter(horse=self.juno).exists())

    def test_the_same_horse_keeps_both_lines(self):
        """Before, the second line replaced the first, and the earlier work was never billed."""
        earlier = self.leave_open(self.bramble)
        self.add(self.bramble, self.trim)
        self.assertEqual(
            sorted(FarrierVisit.objects.filter(horse=self.bramble).values_list('date', 'cost')),
            [(self.earlier_day, Decimal('95.00')), (self.today, Decimal('35.00'))],
        )
        self.assertEqual(earlier.farrier_visits.get().work_done, 'full_set')
        self.finish()
        self.assertEqual(
            sorted(ExtraCharge.objects.filter(horse=self.bramble).values_list('date', 'amount')),
            [(self.earlier_day, Decimal('95.00')), (self.today, Decimal('35.00'))],
        )

    def test_the_farrier_is_told_and_the_page_loads_again(self):
        self.leave_open(self.bramble)
        response = self.add(self.juno, self.trim)
        # The other rows showed the earlier visit's lines: htmx loads the page again.
        self.assertEqual(response.headers['HX-Redirect'], f"{reverse('farrier:today')}#horse-{self.juno.pk}")
        page = self.client.get(reverse('farrier:today'))
        self.assertContains(page, 'was not finished. It is finished now')
        self.assertContains(page, 'Juno is on today&#x27;s visit')
        self.assertNotContains(page, 'data-earlier-visit')

    def test_without_script_the_farrier_is_told_too(self):
        self.leave_open(self.bramble)
        response = self.client.post(
            reverse('farrier:horse_add', args=[self.juno.pk]), {'item': self.trim.pk}, follow=True,
        )
        self.assertContains(response, 'was not finished. It is finished now')

    def test_both_summaries_go_for_the_earlier_visit(self):
        self.leave_open(self.bramble)
        mail.outbox.clear()
        with self.captureOnCommitCallbacks(execute=True):
            self.add(self.juno, self.trim)
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ['sam@example.com', 'yard@example.com'])

    def test_today_page_says_the_earlier_visit_is_not_finished(self):
        earlier = self.leave_open(self.bramble)
        page = self.client.get(reverse('farrier:today'))
        self.assertContains(page, 'data-earlier-visit')
        self.assertContains(page, 'is not finished')
        self.assertContains(page, reverse('farrier:visit_detail', args=[earlier.pk]))

    def test_finish_on_the_earlier_visit_keeps_its_date(self):
        earlier = self.leave_open(self.bramble)
        self.finish()
        earlier.refresh_from_db()
        self.assertEqual((earlier.status, earlier.date), (ProviderVisit.Status.FINISHED, self.earlier_day))
        self.assertEqual(ExtraCharge.objects.get(horse=self.bramble).date, self.earlier_day)
        self.assertNotContains(self.client.get(reverse('farrier:today')), 'data-earlier-visit')

    def test_an_empty_earlier_visit_becomes_todays_visit(self):
        earlier = ProviderVisit.objects.create(provider=self.provider, date=self.earlier_day)
        self.assertNotContains(self.client.get(reverse('farrier:today')), 'data-earlier-visit')
        response = self.add(self.bramble, self.full_set)
        self.assertNotIn('HX-Redirect', response.headers)
        earlier.refresh_from_db()
        self.assertEqual((earlier.status, earlier.date), (ProviderVisit.Status.OPEN, self.today))
        self.assertEqual(earlier.farrier_visits.get().date, self.today)
        self.assertEqual(ProviderVisit.objects.filter(provider=self.provider).count(), 1)

    def test_a_visit_opened_today_is_not_touched(self):
        self.add(self.bramble, self.full_set)
        first = farrier.open_visit(self.provider)
        response = self.add(self.juno, self.trim)
        self.assertNotIn('HX-Redirect', response.headers)
        self.assertEqual(farrier.open_visit(self.provider).pk, first.pk)
        self.assertEqual(first.farrier_visits.count(), 2)
        self.assertFalse(ExtraCharge.objects.exists())

    def test_a_note_today_does_not_join_the_earlier_visit(self):
        earlier = self.leave_open(self.bramble)
        self.client.post(reverse('farrier:horse_add', args=[self.juno.pk]), {'note': 'Lost a shoe'}, HTTP_HX_REQUEST='true')
        note = FarrierNote.objects.get()
        self.assertEqual((note.date, note.provider_visit), (self.today, None))
        # A note makes no line, so the earlier visit is still open.
        earlier.refresh_from_db()
        self.assertTrue(earlier.is_open)
        # Today's visit picks the note up when it is finished.
        self.add(self.juno, self.trim)
        self.finish()
        note.refresh_from_db()
        self.assertEqual(note.provider_visit, ProviderVisit.objects.get(date=self.today))


class PaidVisitTests(FinishBase):
    """After the yard's payment, a line's cost stays as it was paid."""

    def setUp(self):
        super().setUp()
        self.add(self.bramble, self.full_set)
        self.finish()
        self.visit = ProviderVisit.objects.get()
        self.line = self.visit.farrier_visits.get()

    def pay(self):
        cost = farrier_yard.record_payment(self.provider, self.today.year, self.today.month)
        self.visit.refresh_from_db()
        return cost

    def test_the_farrier_can_change_a_line_before_the_payment(self):
        self.assertTrue(farrier.can_change_finished(self.visit))

    def test_the_farrier_cannot_change_a_line_after_the_payment(self):
        paid = self.pay()
        self.assertFalse(farrier.can_change_finished(self.visit))
        url = reverse('farrier:line_edit', args=[self.visit.pk, self.line.pk])
        self.client.post(url, {'item': self.trim.pk})
        self.line.refresh_from_db()
        self.assertEqual(self.line.cost, Decimal('95.00'))
        self.assertEqual(ExtraCharge.objects.get(horse=self.bramble).amount, Decimal('95.00'))
        self.assertEqual(self.visit.total, paid.amount)

    def test_the_farrier_cannot_remove_a_line_after_the_payment(self):
        paid = self.pay()
        self.client.post(reverse('farrier:line_remove', args=[self.visit.pk, self.line.pk]))
        self.assertTrue(FarrierVisit.objects.filter(pk=self.line.pk).exists())
        self.assertEqual(self.visit.total, paid.amount)

    def test_the_visit_page_no_longer_offers_change(self):
        self.pay()
        page = self.client.get(reverse('farrier:visit_detail', args=[self.visit.pk]))
        self.assertNotContains(page, reverse('farrier:line_edit', args=[self.visit.pk, self.line.pk]))
        self.assertContains(page, 'Paid by the yard')


class PaidVisitStaffTests(FinishBase):
    """The staff form keeps the cost of a paid line too, so the statement still adds up."""

    def setUp(self):
        super().setUp()
        self.add(self.bramble, self.full_set)
        self.finish()
        self.visit = ProviderVisit.objects.get()
        self.line = self.visit.farrier_visits.get()
        self.client.force_login(make_admin('office'))
        self.url = reverse('farrier_update', args=[self.line.pk])

    def data(self, **changes):
        return {
            'horse': self.bramble.pk, 'date': self.line.date.isoformat(), 'service_provider': self.provider.pk,
            'work_done': 'full_set', 'next_due_date': self.line.next_due_date.isoformat(),
            'cost': '95.00', 'notes': '', **changes,
        }

    def test_staff_can_change_the_cost_before_the_payment(self):
        self.client.post(self.url, self.data(cost='80.00'))
        self.line.refresh_from_db()
        self.assertEqual(self.line.cost, Decimal('80.00'))

    def test_staff_cannot_change_the_cost_after_the_payment(self):
        farrier_yard.record_payment(self.provider, self.today.year, self.today.month)
        response = self.client.post(self.url, self.data(cost='80.00'))
        self.assertContains(response, 'The cost cannot change now')
        self.line.refresh_from_db()
        self.assertEqual(self.line.cost, Decimal('95.00'))
        statement = farrier_yard.statement(self.provider, self.today.year, self.today.month)
        self.assertEqual(statement.paid_total, YardCost.objects.get().amount)

    def test_staff_can_still_change_the_notes_after_the_payment(self):
        farrier_yard.record_payment(self.provider, self.today.year, self.today.month)
        self.client.post(self.url, self.data(notes='Hot shod'))
        self.line.refresh_from_db()
        self.assertEqual((self.line.notes, self.line.cost), ('Hot shod', Decimal('95.00')))
