"""Bulk invoices: the list, the drafts and the check (bulk.py, checking.py)."""

from datetime import date, timedelta
from decimal import Decimal as D
from unittest.mock import patch

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from billing.models import ExtraCharge
from core.models import BillingBusiness, BusinessSettings, Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin, make_viewer
from core.services import PlacementService
from xero_integration.models import XeroConnection, XeroFoundInvoice, XeroInvoiceSync

from . import adjustments, bulk, checking
from .models import BulkInvoiceRun, ClientCredit, Invoice, Payment
from .services import InvoiceService

OCT, NOV = (date(2026, 10, 1), date(2026, 10, 31)), (date(2026, 11, 1), date(2026, 11, 30))


@override_settings(INVOICE_SEND_ASYNC=False)
class BulkTestCase(TestCase):

    def setUp(self):
        self.place = Location.objects.create(site='Main', name='Top')
        self.rate = RateType.objects.create(name='Grass', daily_rate=D('10.00'))
        self.amy = Owner.objects.create(name='Amy', email='amy@example.com')
        self.storm = self.stay('Storm', self.amy, date(2026, 10, 1))
        self.client.force_login(make_admin())

    def stay(self, horse, owner, start, end=None, **kwargs):
        horse = Horse.objects.create(name=horse)
        Placement.objects.create(horse=horse, owner=owner, location=self.place, rate_type=self.rate,
                                 start_date=start, end_date=end, **kwargs)
        return horse

    def charge(self, horse, owner, day, amount='50.00', **kwargs):
        return ExtraCharge.objects.create(horse=horse, owner=owner, charge_type='vet', date=day,
                                          description='Visit', amount=D(amount), **{'split_by_ownership': False, **kwargs})

    def of(self, owner, until=NOV[1]):
        owner.refresh_from_db()
        return bulk.client_for(owner, until)

    def spans(self, client):
        return [(r.start, r.end) for r in client.rows]

    def make(self, *rows):
        self.client.post(reverse('bulk_invoices'), {'row': [r.key for r in rows], 'until': NOV[1].isoformat()})
        return BulkInvoiceRun.objects.first()


class ListTests(BulkTestCase):

    def test_from_the_day_after_the_last_invoice(self):
        InvoiceService.create_invoice(self.amy, *OCT)
        charge = self.charge(self.storm, self.amy, date(2026, 10, 20))
        [row] = self.of(self.amy).rows
        self.assertEqual((row.start, row.end, row.subtotal), (*NOV, D('350.00')))
        self.assertTrue(row.ticked)
        self.assertEqual([c['charge'] for c in row.extras], [charge])

    def test_a_first_invoice_starts_with_no_tick(self):
        [row] = self.of(self.amy).rows
        self.assertEqual((row.start, row.ticked), (OCT[0], False))
        self.amy.billed_until = OCT[1]
        self.amy.save()
        [row] = self.of(self.amy).rows
        self.assertEqual((row.start, row.ticked), (NOV[0], True))

    def test_the_clients_are_found_with_no_rows_multiplied(self):
        # The groups of owners were joined in one query: horses by stays by
        # charges. It took 23 seconds for 150 owners with 3 years of records.
        ben, cara, dan, eve, fay = (Owner.objects.create(name=n) for n in ('Ben', 'Cara', 'Dan', 'Eve', 'Fay'))
        shared = self.stay('Shared', ben, NOV[0])
        for owner in (ben, cara):
            OwnershipShare.objects.create(horse=shared, owner=owner, share_percentage=50)
        # No stay in the period: one owner for each group of charges.
        self.charge(Horse.objects.create(name='Alone'), dan, NOV[0], split_by_ownership=True)
        gone = Horse.objects.create(name='Gone')
        OwnershipShare.objects.create(horse=gone, owner=eve, share_percentage=100)
        self.charge(gone, eve, NOV[0], split_by_ownership=True)
        self.charge(gone, fay, NOV[0], deleted_at=timezone.now())
        for day in range(1, 6):
            self.charge(self.storm, self.amy, date(2026, 11, day))
        with self.assertNumQueries(1):
            owners = InvoiceService.get_owners_for_billing(*NOV)
            self.assertEqual(sorted(o.name for o in owners), ['Amy', 'Ben', 'Cara', 'Dan', 'Eve'])
        # Each group is a subquery: the query itself reads one table.
        self.assertEqual([table for table, used in owners.query.alias_refcount.items() if used], ['core_owner'])

    def test_the_list_has_a_query_limit_for_each_client(self):
        def queries():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(self.client.get(reverse('bulk_list'), {'until': NOV[1].isoformat()}).status_code, 200)
            return len(ctx.captured_queries)

        queries()
        before = queries()
        for i in range(4):
            self.stay(f'Horse {i}', Owner.objects.create(name=f'Client {i}'), NOV[0])
        for day in range(1, 11):
            self.charge(self.storm, self.amy, date(2026, 11, day))
        # Measured 27 for each client. The new charges add none.
        self.assertLessEqual(queries() - before, 4 * 30)

    def test_days_before_the_last_invoice_are_a_row_of_their_own(self):
        InvoiceService.create_invoice(self.amy, *NOV)
        self.charge(self.storm, self.amy, date(2026, 10, 5))
        client = self.of(self.amy, date(2026, 12, 31))
        self.assertEqual(self.spans(client), [OCT, (date(2026, 12, 1), date(2026, 12, 31))])
        self.assertEqual([r.ticked for r in client.rows], [False, True])
        # The charge is on one of them only.
        self.assertEqual([len(r.extras) for r in client.rows], [0, 1])

    def test_a_horse_that_was_expected_to_leave(self):
        InvoiceService.create_invoice(self.amy, *OCT)
        Placement.objects.update(expected_departure=date(2026, 11, 6))
        [row] = self.of(self.amy).rows
        self.assertFalse(row.ticked)
        self.assertIn('Storm was expected to leave on 6 Nov 2026', row.warnings[0].text)

    def test_an_invoice_that_only_xero_has(self):
        InvoiceService.create_invoice(self.amy, *OCT)
        found = XeroFoundInvoice.objects.create(owner=self.amy, xero_id='x1', number='INV-0323', date=date(2026, 10, 9), total=D('99.00'))
        self.assertTrue(self.of(self.amy).rows[0].ticked)  # before these days
        found.date = date(2026, 11, 30)
        found.save()
        [row] = self.of(self.amy).rows
        self.assertFalse(row.ticked)
        self.assertIn('INV-0323, £99.00, 30 Nov 2026, not paid', row.warnings[0].text)

    def test_why_there_is_nothing(self):
        InvoiceService.create_invoice(self.amy, OCT[0], NOV[1])
        self.assertEqual((self.of(self.amy).rows, self.of(self.amy).look), ([], False))
        self.charge(self.storm, self.amy, date(2026, 11, 5))
        self.assertIn('£50.00 of charges wait', self.of(self.amy).reason)
        free = Owner.objects.create(name='Free')
        self.stay('Gift', free, OCT[0])
        Placement.objects.filter(owner=free).update(rate_type=RateType.objects.create(name='Nothing', daily_rate=D('0')))
        client = self.of(free)
        self.assertEqual((client.look, client.reason), (True, 'The price of Nothing is £0.'))

    def test_one_invoice_for_each_horse(self):
        self.amy.invoice_per_horse = True
        self.amy.save()
        other = self.stay('Ash', self.amy, OCT[0])
        first = InvoiceService.create_invoices(self.amy, *OCT)
        self.assertEqual(len(first), 2)
        first[1].status = 'cancelled'  # Storm's October is free again
        first[1].save()
        client = self.of(self.amy)
        self.assertEqual([(r.horse, r.start) for r in client.rows], [(other, NOV[0]), (self.storm, OCT[0])])
        run = self.make(*client.rows)
        self.assertEqual(run.problems, [])
        self.assertEqual([i.subtotal for i in Invoice.objects.filter(pk__in=run.invoice_ids).order_by('pk')], [D('300.00'), D('610.00')])
        self.assertEqual(self.of(self.amy).rows, [])

    def test_the_page_and_its_list(self):
        Owner.objects.create(name='Idle')
        page = self.client.get(reverse('bulk_invoices') + '?until=2026-11-30')
        self.assertContains(page, reverse('bulk_list') + '?until=2026-11-30')
        page = self.client.get(reverse('bulk_list') + '?until=2026-11-30')
        self.assertContains(page, '£610.00')
        self.assertContains(page, 'First invoice in EquiTab')
        self.assertFalse(Invoice.objects.exists())
        later = timezone.localdate() + timedelta(days=62)
        self.assertContains(self.client.get(reverse('bulk_invoices') + f'?until={later}'), 'has not started yet')

    def test_the_list_says_when_xero_was_not_read(self):
        with patch.object(XeroConnection, 'connected', return_value=[XeroConnection()]):
            page = self.client.get(reverse('bulk_list'))
        self.assertContains(page, 'has not read the invoices in Xero yet')

    def test_the_work_for_each_client_stays_small(self):
        for number in range(3):
            owner = Owner.objects.create(name=f'Client {number}', email='c@example.com')
            self.stay(f'Horse {number}', owner, OCT[0])
            InvoiceService.create_invoice(owner, *OCT)
        with self.assertNumQueries(FuzzyMax(26)):
            bulk.client_for(owner, NOV[1])

    def test_a_viewer_cannot_open_it(self):
        self.client.force_login(make_viewer())
        for name in ('bulk_invoices', 'bulk_list', 'bulk_row', 'invoice_check'):
            self.assertNotEqual(self.client.get(reverse(name)).status_code, 200)


class FuzzyMax(int):
    """assertNumQueries with "no more than"."""

    def __eq__(self, other):
        return other <= int(self)

    __hash__ = int.__hash__


class BilledUntilTests(BulkTestCase):

    def test_livery_and_charges_up_to_that_day_are_not_billed(self):
        old = self.charge(self.storm, self.amy, OCT[1])
        new = self.charge(self.storm, self.amy, NOV[0])
        page = self.client.post(reverse('bulk_billed_until', args=[self.amy.pk]), {'billed_until': '2026-10-31', 'until': '2026-11-30'})
        self.assertContains(page, 'Already billed until 31 Oct 2026')
        self.assertContains(page, '£50.00 of charges are left out')
        [row] = self.of(self.amy).rows
        self.assertEqual((row.start, [c['charge'] for c in row.extras]), (NOV[0], [new]))
        # The other ways to make an invoice keep to it too.
        InvoiceService.generate_monthly_invoices(2026, 10)
        self.assertFalse(Invoice.objects.exists())
        invoice = InvoiceService.create_invoice(self.amy, OCT[0], NOV[1])
        self.assertEqual(invoice.subtotal, D('350.00'))
        old.refresh_from_db()
        self.assertFalse(old.invoiced)
        self.assertEqual(ExtraCharge.unbilled_total(), D('0.00'))
        self.assertEqual(list(self.client.get(reverse('owner_detail', args=[self.amy.pk])).context['extra_charges']), [])

    def test_a_shared_charge_is_done_when_the_others_are_billed(self):
        bob = Owner.objects.create(name='Bob')
        for owner, first in ((self.amy, True), (bob, False)):
            OwnershipShare.objects.create(horse=self.storm, owner=owner, share_percentage=D('50'), is_primary_contact=first)
        charge = self.charge(self.storm, self.amy, date(2026, 10, 3), split_by_ownership=True)
        bob.billed_until = OCT[1]
        bob.save()
        self.assertEqual([len(self.of(o).rows[0].extras) for o in (self.amy, bob)], [1, 0])
        InvoiceService.create_invoice(self.amy, *OCT)
        charge.refresh_from_db()
        self.assertTrue(charge.invoiced)
        self.assertEqual(self.of(bob).rows[0].shared_horses, [self.storm.pk])


class RunTests(BulkTestCase):

    def test_one_draft_for_each_ticked_row(self):
        bob = Owner.objects.create(name='Bob')
        self.stay('Ash', bob, NOV[0])
        rows = self.of(self.amy).rows + self.of(bob).rows
        run = self.make(*rows)
        drafts = Invoice.objects.filter(pk__in=run.invoice_ids)
        self.assertEqual({(d.owner.name, d.status, d.subtotal) for d in drafts}, {('Amy', 'draft', D('610.00')), ('Bob', 'draft', D('300.00'))})
        page = self.client.get(reverse('invoice_check') + f'?run={run.pk}')
        self.assertContains(page, '0 of 2 checked')

        # The same list again: no second bill, and the page says why.
        again = self.make(*rows)
        self.assertEqual((again.invoice_ids, len(again.problems)), ([], 2))
        self.assertContains(self.client.get(reverse('invoice_check') + f'?run={again.pk}'), 'already covers 1 Oct 2026 to 30 Nov 2026')
        self.assertEqual(Invoice.objects.count(), 2)

    def test_a_run_goes_on_where_it_stopped(self):
        [row] = self.of(self.amy).rows
        run = BulkInvoiceRun.objects.create(until=NOV[1], rows=['x:y', row.key], results=[{'error': 'No', 'client': 'A'}])
        page = self.client.get(reverse('invoice_check') + f'?run={run.pk}')
        self.assertContains(page, 'Making the drafts: 1 of 2')
        self.assertEqual(len(bulk.run(run.pk).invoice_ids), 1)
        self.assertEqual(len(bulk.run(run.pk).results), 2)
        done = self.client.get(reverse('invoice_check') + f'?run={run.pk}&progress=1')
        self.assertEqual(done['HX-Redirect'], reverse('invoice_check') + f'?run={run.pk}')

    def test_other_days_and_another_business(self):
        settings = BusinessSettings.get_settings()
        settings.vat_rate = D('0')
        settings.save()
        second = BillingBusiness.objects.create(business_name='Second Farm', invoice_prefix='SF', vat_rate=D('20'))
        [row] = self.of(self.amy).rows
        answer = self.client.get(reverse('bulk_row'), {
            'key': row.key, 'start': '2026-11-01', 'end': '2026-11-10', 'business': second.pk, 'until': '2026-11-30'})
        self.assertContains(answer, '£120.00')
        new = answer.context['row']
        self.assertTrue(new.ticked)
        [pk] = self.make(new).invoice_ids
        invoice = Invoice.objects.get(pk=pk)
        self.assertEqual((invoice.business, invoice.invoice_number[:2], invoice.total), (second, 'SF', D('120.00')))
        # Days that are on an invoice now: the row says so and stays.
        [later] = [r for r in self.of(self.amy).rows if r.start > NOV[0]]
        answer = self.client.get(reverse('bulk_row'), {'key': later.key, 'start': '2026-11-05'})
        self.assertContains(answer, 'already covers')
        self.assertEqual(answer.context['row'].start, date(2026, 11, 11))

    def test_nothing_ticked_and_a_wrong_value(self):
        response = self.client.post(reverse('bulk_invoices'), {'until': '2026-11-30'}, follow=True)
        self.assertContains(response, 'Tick at least one client')
        self.client.post(reverse('bulk_invoices'), {'row': ['nonsense', '999:x:1'], 'until': '2026-11-30'})
        self.assertEqual(len(BulkInvoiceRun.objects.get().problems), 2)

    def test_credit_comes_off_the_draft(self):
        ClientCredit.objects.create(owner=self.amy, date=OCT[0], amount=D('100'), remaining=D('100'))
        run = self.make(*self.of(self.amy).rows)
        self.assertEqual(Invoice.objects.get(pk=run.invoice_ids[0]).balance_due, D('510.00'))


class CheckTests(BulkTestCase):

    def setUp(self):
        super().setUp()
        self.bob = Owner.objects.create(name='Bob', email='bob@example.com')
        self.ash = self.stay('Ash', self.bob, OCT[0])
        self.charged = self.charge(self.storm, self.amy, date(2026, 11, 20))
        self.one = InvoiceService.create_invoice(self.amy, *NOV)
        self.two = InvoiceService.create_invoice(self.bob, *NOV)

    def act(self, invoice, action, **data):
        return self.client.post(reverse('invoice_check_one', args=[invoice.pk]), {'action': action, **data}, follow=True)

    def test_other_days_keep_the_number_and_free_the_charge(self):
        ClientCredit.objects.create(owner=self.amy, date=OCT[0], amount=D('20'), remaining=D('20'))
        number, due = self.one.invoice_number, self.one.due_date
        checking.mark(self.one)
        self.act(self.one, 'dates', start='2026-11-01', end='2026-11-10')
        self.one.refresh_from_db()
        self.charged.refresh_from_db()
        self.assertEqual((self.one.invoice_number, self.one.subtotal, self.one.balance_due, self.one.checked_at), (number, D('100.00'), D('80.00'), None))
        self.assertEqual(self.one.due_date, due - timedelta(days=20))
        self.assertTrue(self.one.due_from_sending)
        self.assertFalse(self.charged.invoiced)
        self.act(self.one, 'dates', start='2026-10-01', end='2026-11-30')
        self.one.refresh_from_db()
        self.assertEqual((self.one.subtotal, self.one.balance_due), (D('660.00'), D('640.00')))

    def test_a_change_that_is_refused_changes_nothing(self):
        before = InvoiceService.create_invoice(self.amy, *OCT)
        for start, end, why in (
            ('2026-10-20', '2026-11-30', before.invoice_number), ('2026-11-30', '2026-11-01', 'before the last day'),
            ('2026-01-01', '2026-01-02', 'nothing to bill'), ('2099-01-01', '2099-01-02', 'not started'),
        ):
            with self.subTest(start=start):
                self.assertContains(self.act(self.one, 'dates', start=start, end=end), why)
        self.one.refresh_from_db()
        self.charged.refresh_from_db()
        self.assertEqual((self.one.subtotal, self.one.line_items.count(), self.charged.invoiced), (D('350.00'), 2, True))

    def test_an_issued_paid_or_pushed_invoice_does_not_change(self):
        Payment.objects.create(invoice=self.one, date=NOV[1], amount=D('1'), method='cash')
        XeroInvoiceSync.objects.create(invoice=self.two, sync_status='pushed', xero_invoice_id='x')
        for invoice in (self.one, self.two):
            with self.assertRaises(checking.RebuildRefused):
                checking.rebuild(invoice)

    def test_out_of_date_and_update(self):
        self.assertEqual(checking.changes(self.one), [])
        checking.mark(self.one)
        Placement.objects.filter(horse=self.storm).update(end_date=date(2026, 11, 6))
        self.charge(self.storm, self.amy, date(2026, 11, 2), '7.00')
        self.assertEqual(len(checking.changes(self.one)), 2)
        page = self.client.get(reverse('invoice_check'))
        self.assertEqual((page.context['ready'], page.context['checked']), ([], 1))
        self.assertContains(self.act(self.one, 'checked'), 'out of date')
        self.act(self.one, 'update')
        self.one.refresh_from_db()
        self.assertEqual((self.one.subtotal, self.one.checked_at, checking.changes(self.one)), (D('117.00'), None, []))

    def test_check_each_then_send_only_the_checked(self):
        three = InvoiceService.create_invoice(self.bob, *OCT)
        page = self.act(self.one, 'checked')
        self.assertRedirects(page, reverse('invoice_check_one', args=[three.pk]))
        self.assertContains(page, '1 checked')
        self.assertRedirects(self.act(self.two, 'checked'), reverse('invoice_check_one', args=[three.pk]))
        page = self.client.get(reverse('invoice_check'))
        self.assertContains(page, '2 of 3 checked')
        self.assertContains(page, 'Send 2 checked drafts')
        self.assertEqual({d.pk for d in page.context['ready']}, {self.one.pk, self.two.pk})
        self.assertRedirects(self.act(three, 'checked'), reverse('invoice_check'))

    def test_notes_business_delete_and_xero(self):
        XeroFoundInvoice.objects.create(owner=self.amy, xero_id='x1', number='INV-9', date=NOV[1], total=D('99'))
        self.assertContains(self.client.get(reverse('invoice_check_one', args=[self.one.pk])), 'INV-9')
        second = BillingBusiness.objects.create(business_name='Second Farm', invoice_prefix='SF')
        checking.mark(self.one)
        self.act(self.one, 'notes', notes='Thank you')
        self.act(self.one, 'business', business=second.pk)
        self.one.refresh_from_db()
        self.assertEqual((self.one.notes, self.one.business, self.one.checked_at), ('Thank you', second, None))
        self.act(self.one, 'delete')
        self.charged.refresh_from_db()
        self.assertFalse(Invoice.objects.filter(pk=self.one.pk).exists() or self.charged.invoiced)

    def test_a_whole_owner_draft_does_not_take_days_of_one_horse(self):
        self.amy.invoice_per_horse = True
        self.amy.save()
        InvoiceService.create_invoices(self.amy, *OCT)
        with self.assertRaises(checking.RebuildRefused):
            checking.rebuild(self.one, OCT[0], NOV[1])

    def test_livery_that_the_next_invoice_bills_is_not_billed_again(self):
        late = self.stay('Late', self.amy, date(2026, 11, 21))
        adjustments.add_charge(self.one.pk, late.pk)
        # Not on an invoice yet: the draft takes the days, and the charge goes.
        self.assertEqual(len(checking.changes(self.one)), 1)
        following = InvoiceService.create_invoice(self.amy, date(2026, 12, 1), timezone.localdate())
        self.assertEqual(checking.changes(self.one), [])
        for action in ('update', 'delete'):
            with self.subTest(action=action):
                self.assertContains(self.act(self.one, action), f'{following.invoice_number} bills livery')
        page = self.client.post(reverse('invoice_update', args=[self.one.pk]), {'status': 'cancelled', 'payment_terms_days': 30})
        self.assertContains(page, f'{following.invoice_number} bills livery')
        self.one.refresh_from_db()
        self.assertEqual(self.one.subtotal, D('350.00'))
        following.release_extra_charges()
        following.delete()
        self.act(self.one, 'update')
        self.one.refresh_from_db()
        self.assertEqual(self.one.subtotal, D('450.00'))
        self.assertFalse(ExtraCharge.objects.filter(adjusts_invoice=self.one).exists())

    def test_credit_that_staff_took_off_stays_off(self):
        ClientCredit.objects.create(owner=self.bob, date=OCT[0], amount=D('20'), remaining=D('20'))
        self.act(self.two, 'update')
        self.assertEqual(self.two.balance_due, D('280.00'))
        self.client.post(reverse('payment_void', args=[self.two.payments.get().pk]), {'reason': 'For January'})
        self.act(self.two, 'update')
        self.two.refresh_from_db()
        self.assertEqual(self.two.balance_due, D('300.00'))
        # The draft can still be deleted.
        self.act(self.two, 'delete')
        self.assertFalse(Invoice.objects.filter(pk=self.two.pk).exists())

    def test_a_charge_from_before_a_sale_stays_with_the_old_owner(self):
        OwnershipShare.objects.create(horse=self.storm, owner=self.amy, share_percentage=100)
        shared = self.charge(self.storm, self.amy, date(2026, 11, 3), '80.00', split_by_ownership=True)
        self.act(self.one, 'update')
        PlacementService.give_to_owner(self.storm, self.bob, date(2026, 12, 1))
        self.assertEqual(checking.changes(self.one), [])
        self.act(self.one, 'dates', start='2026-11-01', end='2026-11-29')
        self.one.refresh_from_db()
        self.assertEqual(self.one.subtotal, D('420.00'))  # 29 days, 50.00 and 80.00
        self.one.release_extra_charges()
        self.one.delete()
        until = timezone.localdate()
        self.assertNotIn(shared, [c['charge'] for c in InvoiceService.get_unbilled_charges(self.bob, until)])
        self.assertIn(shared, [c['charge'] for c in InvoiceService.get_unbilled_charges(self.amy, until)])
