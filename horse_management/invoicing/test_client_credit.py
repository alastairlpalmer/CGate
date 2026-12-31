"""Client credit, and payments on invoices made by hand in Xero
(invoicing/credit.py, xero_integration/credits.py and found.py)."""

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from billing.models import ExtraCharge
from core.models import Horse, Owner
from core.roles_testutils import make_admin
from invoicing import closing
from invoicing import credit as client_credit
from invoicing.models import ClientCredit, Invoice, Payment
from invoicing.pdf import generate_owner_statement_pdf
from invoicing.reconciliation import monthly_report
from invoicing.services import InvoiceService, StatementService
from notifications.models import Notification
from notifications.tasks import send_overdue_invoice_reminders
from xero_integration.client import XeroAPIError
from xero_integration.credits import sync_client_credits
from xero_integration.models import XeroConnection, XeroContactMapping, XeroInvoiceSync
from xero_integration.services import check_xero_invoice_status, push_invoice_to_xero

D = Decimal


class FakeXero:
    """The lists that Xero would send. ``singles``: what a read by id gives."""

    def __init__(self, invoices=(), singles=None, **lists):
        self.invoices, self.lists, self.singles = list(invoices), lists, singles or {}

    def open_credits(self, endpoint, contact_ids=()):
        return iter(self.lists.get(endpoint, []))

    def get_credit(self, endpoint, xero_id):
        return self.singles.get(xero_id)

    def sales_invoices(self, since, contact_ids=()):
        return iter(self.invoices)

    def get_invoice(self, xero_id):
        return self.singles[xero_id]

    def contacts_named(self, name):
        return [{'ContactID': 'C-1', 'Name': 'Sam Carter'}]


class Base(TestCase):
    def setUp(self):
        self.user = make_admin(username='office')
        self.owner = Owner.objects.create(name='Sam Carter', email='sam@example.com')
        self.horse = Horse.objects.create(name='Comet')
        conn = XeroConnection.get_connection()
        conn.is_active, conn.refresh_token, conn.xero_tenant_id = True, 'r', 'T'
        conn.connected_at = conn.last_refreshed_at = timezone.now()
        conn.save()
        scopes = patch('xero_integration.credits.token_scopes', return_value={'accounting.payments.read'})
        scopes.start()
        self.addCleanup(scopes.stop)

    def invoice(self, number, total, status='sent', start=date(2026, 10, 1), owner=None, **kwargs):
        total = D(total)
        return Invoice.objects.create(
            owner=owner or self.owner, invoice_number=number, period_start=start, period_end=start + timedelta(days=27),
            subtotal=total, total=total, status=status, due_date=start + timedelta(days=41), **kwargs)

    def generate(self, amount, day=date(2026, 12, 5)):
        """A real draft, from one charge."""
        ExtraCharge.objects.create(horse=self.horse, owner=self.owner, date=day, description='Hay',
                                   amount=D(amount), split_by_ownership=False)
        return InvoiceService.create_invoice(self.owner, day.replace(day=1), day)

    def credit(self, amount, day=date(2026, 11, 25), **kwargs):
        return ClientCredit.objects.create(owner=self.owner, amount=D(amount), remaining=D(amount), date=day, **kwargs)

    def sync(self, xero, owner=None):
        return sync_client_credits(xero, owner=owner)

    def due(self, invoice):
        invoice.refresh_from_db()
        return invoice.balance_due


def overpayment(amount, left=None, xero_id='O-1', allocations=(), status='AUTHORISED', contact='Sam Carter'):
    return {
        'OverpaymentID': xero_id, 'Type': 'RECEIVE-OVERPAYMENT', 'Status': status, 'Total': amount,
        'RemainingCredit': amount if left is None else left, 'Date': '/Date(1795564800000+0000)/', 'CurrencyCode': 'GBP',
        'Contact': {'ContactID': 'C-1', 'Name': contact},
        'Allocations': [{'Amount': a, 'Invoice': {'InvoiceID': i}} for i, a in allocations],
    }


def xero_invoice(total, paid=None, reference='', number='INV-0512', day='2026-10-09', xero_id='X-512', **extra):
    paid = total if paid is None else paid
    return {
        'InvoiceID': xero_id, 'InvoiceNumber': number, 'Type': 'ACCREC', 'Reference': reference, 'CurrencyCode': 'GBP',
        'Status': 'PAID' if paid == total else 'AUTHORISED', 'Total': total, 'Date': f'{day}T00:00:00',
        'Contact': {'ContactID': 'C-1', 'Name': 'Sam Carter'},
        'Payments': [{'PaymentID': 'P-1', 'Amount': paid, 'Date': '2026-11-25T00:00:00'}] if paid else [], **extra,
    }


class UseTests(Base):
    def test_a_new_invoice_takes_the_credit_off_and_stays_a_draft(self):
        self.credit(20)
        invoice = self.generate(50)
        self.assertEqual((invoice.status, self.due(invoice)), ('draft', D('30.00')))
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))
        use = invoice.payments.get()
        self.assertEqual((use.method, use.date), ('credit', date(2026, 11, 25)))

    def test_more_credit_than_the_invoice_goes_on_to_the_next(self):
        self.credit(70)
        first = self.generate(50)
        self.assertEqual((first.status, self.due(first)), ('draft', D('0.00')))
        self.assertEqual(client_credit.balance(self.owner), D('20.00'))
        self.assertTrue(first.mark_as_sent())
        first.refresh_from_db()
        self.assertEqual(first.status, 'paid')
        self.assertEqual(self.due(self.generate(50, date(2027, 1, 5))), D('30.00'))

    def test_a_deleted_draft_and_a_cancelled_invoice_give_it_back(self):
        self.credit(20)
        self.client.force_login(self.user)
        draft = self.generate(50)
        self.assertEqual(draft.deletion_blocker, '')
        self.client.post(reverse('invoice_delete', args=[draft.pk]))
        self.assertFalse(Invoice.objects.filter(pk=draft.pk).exists())
        self.assertEqual(client_credit.balance(self.owner), D('20.00'))
        again = InvoiceService.create_invoice(self.owner, date(2026, 12, 1), date(2026, 12, 5))
        again.mark_as_sent()
        self.client.post(reverse('invoice_update', args=[again.pk]), {
            'status': 'cancelled', 'due_date': '2027-01-01', 'payment_terms_days': '14', 'notes': '', 'customer_reference': ''})
        again.refresh_from_db()
        self.assertEqual(again.status, 'cancelled')
        self.assertEqual(client_credit.balance(self.owner), D('20.00'))

    def test_a_sent_invoice_changes_only_when_staff_ask(self):
        sent = self.invoice('INV1', 50)
        self.client.force_login(self.user)
        self.client.post(reverse('credit_add', args=[self.owner.pk]), {'date': '2026-12-01', 'amount': '20'})
        self.assertEqual(self.due(sent), D('50.00'))
        self.assertContains(self.client.get(reverse('invoice_detail', args=[sent.pk])), 'Use credit')
        self.client.post(reverse('invoice_use_credit', args=[sent.pk]))
        self.assertEqual(self.due(sent), D('30.00'))

    def test_new_credit_comes_off_a_draft_unless_staff_took_it_off(self):
        draft = self.generate(50)
        self.credit(20)
        client_credit.use_on_drafts(self.owner)
        self.assertEqual(self.due(draft), D('30.00'))
        self.client.force_login(self.user)
        self.client.post(reverse('payment_void', args=[draft.payments.get().pk]), {'reason': 'keep it'})
        client_credit.use_on_drafts(self.owner)
        self.assertEqual(self.due(draft), D('50.00'))
        self.assertEqual(client_credit.balance(self.owner), D('20.00'))

    def test_remove(self):
        credit = self.credit(20)
        draft = self.generate(50)
        self.client.force_login(self.user)
        self.client.post(reverse('credit_remove', args=[credit.pk]))
        self.assertEqual((self.due(draft), client_credit.balance(self.owner)), (D('50.00'), D('0.00')))

    def test_money_is_received_once(self):
        self.credit(20, day=date(2026, 11, 25))
        invoice = self.generate(50)
        invoice.mark_as_sent()
        report = monthly_report(2026)
        self.assertEqual(sum(m.received for m in report.months), D('20.00'))

    def test_the_statement_shows_credit(self):
        self.invoice('INV1', 50)
        self.credit(20)
        statement = StatementService.build_owner_statement(self.owner)
        self.assertEqual((statement['totals']['credit'], statement['totals']['to_pay']), (D('20.00'), D('30.00')))
        self.assertTrue(generate_owner_statement_pdf(self.owner, statement).read())
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('owner_statement', args=[self.owner.pk])), 'in credit')
        self.assertContains(self.client.get(reverse('aged_debtors')), 'credit not used')


class XeroCreditTests(Base):
    def test_an_overpayment_comes_in_once_and_off_the_next_invoice(self):
        xero = FakeXero(Overpayments=[overpayment(20)])
        self.sync(xero)
        self.sync(xero)
        self.assertEqual(client_credit.balance(self.owner), D('20.00'))
        self.assertEqual(self.due(self.generate(50)), D('30.00'))
        self.sync(xero)
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))

    def test_when_xero_puts_it_on_the_same_invoice_it_counts_once(self):
        self.sync(FakeXero(Overpayments=[overpayment(20)]))
        invoice = self.generate(50)
        XeroInvoiceSync.objects.create(invoice=invoice, xero_invoice_id='X-1', sync_status='pushed')
        used = overpayment(20, left=0, status='PAID', allocations=[('X-1', 20)])
        self.sync(FakeXero(singles={'O-1': used}))
        self.assertEqual(self.due(invoice), D('30.00'))
        self.assertEqual(invoice.payments.get().credit_confirmed, D('20.00'))
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))

    def test_xero_put_it_on_another_invoice(self):
        old = self.invoice('INV1', 100)
        XeroInvoiceSync.objects.create(invoice=old, xero_invoice_id='X-1', sync_status='pushed')
        self.sync(FakeXero(Overpayments=[overpayment(20)]))
        draft = self.generate(50)
        self.assertEqual(self.due(draft), D('30.00'))
        self.sync(FakeXero(singles={'O-1': overpayment(20, left=0, status='PAID', allocations=[('X-1', 20)])}))
        self.assertEqual((self.due(old), self.due(draft)), (D('80.00'), D('50.00')))

    def test_part_credit_on_an_invoice_shows_without_the_new_permission(self):
        invoice = self.invoice('INV1', 150)
        sync = XeroInvoiceSync.objects.create(invoice=invoice, xero_invoice_id='X-1', sync_status='pushed')
        data = {'Status': 'AUTHORISED', 'Payments': [],
                'Overpayments': [{'OverpaymentID': 'O-9', 'AppliedAmount': 20, 'Total': 30, 'Date': '2026-11-20T00:00:00'}]}
        check_xero_invoice_status(sync, xero_invoice=data)
        check_xero_invoice_status(sync, xero_invoice=data)
        self.assertEqual(self.due(invoice), D('130.00'))
        check_xero_invoice_status(sync, xero_invoice={**data, 'Overpayments': []})
        self.assertEqual(self.due(invoice), D('150.00'))

    def test_a_payment_staff_typed_in_is_not_counted_twice(self):
        invoice = self.invoice('INV1', 150)
        sync = XeroInvoiceSync.objects.create(invoice=invoice, xero_invoice_id='X-1', sync_status='pushed')
        Payment.objects.create(invoice=invoice, amount=D('20'), date=date(2026, 12, 1), method='bank_transfer')
        check_xero_invoice_status(sync, xero_invoice={
            'Status': 'AUTHORISED', 'Payments': [], 'Overpayments': [{'OverpaymentID': 'O-9', 'AppliedAmount': 20, 'Total': 20}]})
        self.assertEqual(self.due(invoice), D('130.00'))

    def test_our_own_credit_note_in_xero_is_not_more_credit(self):
        invoice = self.invoice('INV1', 150)
        Payment.objects.create(invoice=invoice, amount=D('20'), date=date(2026, 12, 1), method='credit_note',
                               credit_note_number='CN00001')
        note = {'CreditNoteID': 'N-1', 'CreditNoteNumber': 'CN00001', 'Type': 'ACCRECCREDIT', 'Status': 'AUTHORISED',
                'Total': 20, 'RemainingCredit': 20, 'Contact': {'ContactID': 'C-1', 'Name': 'Sam Carter'}, 'Allocations': []}
        self.sync(FakeXero(CreditNotes=[note]))
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))
        self.assertEqual(self.due(invoice), D('130.00'))

    def test_paid_in_xero_without_the_credit_keeps_the_credit(self):
        self.sync(FakeXero(Overpayments=[overpayment(20)]))
        invoice = self.generate(50)
        sync = XeroInvoiceSync.objects.create(invoice=invoice, xero_invoice_id='X-1', sync_status='pushed')
        check_xero_invoice_status(sync, xero_invoice={
            'Status': 'PAID', 'Payments': [{'PaymentID': 'P-1', 'Amount': 50, 'Date': '2026-12-20T00:00:00'}], 'Overpayments': []})
        self.assertEqual(self.due(invoice), D('0.00'))
        self.assertEqual(invoice.payments.get().method, 'xero')
        self.assertEqual(client_credit.balance(self.owner), D('20.00'))

    def test_credit_added_by_hand_then_in_xero_is_one_credit(self):
        self.credit(20)
        self.sync(FakeXero(Overpayments=[overpayment(20)]))
        self.assertEqual(ClientCredit.objects.count(), 1)
        self.assertEqual(client_credit.balance(self.owner), D('20.00'))

    def test_a_voided_overpayment_goes(self):
        self.sync(FakeXero(Overpayments=[overpayment(20)]))
        draft = self.generate(50)
        self.sync(FakeXero(singles={'O-1': overpayment(20, left=0, status='VOIDED')}))
        self.assertEqual(self.due(draft), D('50.00'))
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))

    def test_another_contact_or_two_owners_with_the_name_match_nobody(self):
        self.assertEqual(self.sync(FakeXero(Overpayments=[overpayment(20, contact='Someone Else')]))['unmatched'], ['Someone Else'])
        Owner.objects.create(name='sam carter')
        self.sync(FakeXero(Overpayments=[overpayment(20)]))
        self.assertFalse(ClientCredit.objects.exists())
        self.assertFalse(XeroContactMapping.objects.exists())


class FoundInXeroTests(Base):
    """Sam Carter paid an invoice that the yard made by hand in Xero."""

    def test_two_named_invoices_that_add_up_are_paid(self):
        first, second = self.invoice('INV00001', 300), self.invoice('INV00072', 371, start=date(2026, 11, 1))
        xero = FakeXero([xero_invoice(671, reference='grass rent (re invoice 0072/0001)')])
        self.sync(xero)
        self.sync(xero)
        for invoice in (first, second):
            self.assertEqual(self.due(invoice), D('0.00'))
            self.assertEqual(invoice.status, 'paid')
        self.assertEqual(first.payments.get().reference, 'Invoice INV-0512')
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))

    def test_a_named_invoice_with_the_same_total_is_linked(self):
        invoice = self.invoice('INV00072', 671)
        self.sync(FakeXero([xero_invoice(671, reference='re 0072')]))
        self.assertEqual((self.due(invoice), invoice.status), (D('0.00'), 'paid'))
        self.assertEqual(invoice.xero_sync.xero_invoice_id, 'X-512')
        self.assertEqual(invoice.payments.get().date, date(2026, 11, 25))

    def test_not_sure_asks_staff_and_takes_nothing_off(self):
        invoice = self.invoice('INV00072', 700)
        xero = FakeXero([xero_invoice(671, reference='grass rent (re invoice 0072)')])
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.sync(xero)['to_check'], 1)
        with self.captureOnCommitCallbacks(execute=True):
            self.sync(xero)
        credit = ClientCredit.objects.get()
        self.assertTrue(credit.to_check)
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))
        self.assertEqual(self.due(invoice), D('700.00'))
        self.assertEqual(self.due(self.generate(50)), D('50.00'))
        self.assertEqual(Notification.objects.filter(kind='payment_problem').count(), 1)
        # No reminder while the payment can be for this invoice.
        send_overdue_invoice_reminders()
        self.assertEqual(len(mail.outbox), 0)

        self.client.force_login(self.user)
        page = self.client.get(reverse('owner_detail', args=[self.owner.pk]))
        self.assertContains(page, 'Which invoice is this payment for?')
        self.assertContains(page, f'value="{invoice.pk}" class="form-checkbox rounded" checked')
        self.assertContains(self.client.get(reverse('invoice_detail', args=[invoice.pk])), 'invoice-to-check')
        self.client.post(reverse('credit_settle', args=[credit.pk]), {'action': 'match', 'invoices': [invoice.pk]})
        self.assertEqual(self.due(invoice), D('29.00'))
        self.sync(xero)
        self.assertEqual(self.due(invoice), D('29.00'))
        with self.assertRaisesMessage(XeroAPIError, 'in Xero already'):
            push_invoice_to_xero(invoice, client=xero)

    def test_a_match_that_pays_all_of_a_draft_makes_it_paid(self):
        draft = self.invoice('INV00072', 671, status='draft')
        part = self.invoice('INV00073', 900, status='draft', start=date(2026, 11, 1))
        self.sync(FakeXero([xero_invoice(700)]))
        client_credit.settle(ClientCredit.objects.get(), [draft, part])
        draft.refresh_from_db()
        part.refresh_from_db()
        self.assertEqual((draft.status, draft.not_sent_to_owner, self.due(draft)), ('paid', False, D('0.00')))
        self.assertEqual((part.status, self.due(part)), ('draft', D('871.00')))
        self.assertEqual(len(mail.outbox), 0)

    def test_a_payment_found_for_a_closed_draft_goes_to_staff(self):
        closed = self.invoice('INV00072', 671, status='draft')
        self.invoice('INV00073', 50)
        closing.close(closed)
        self.sync(FakeXero([xero_invoice(671, reference='re invoice 0072')]))
        closed.refresh_from_db()
        self.assertEqual(closed.status, 'closed')
        self.assertTrue(ClientCredit.objects.get().to_check)

    def test_keep_as_credit(self):
        self.invoice('INV00072', 700, status='paid')
        self.sync(FakeXero([xero_invoice(671)]))
        self.client.force_login(self.user)
        self.client.post(reverse('credit_settle', args=[ClientCredit.objects.get().pk]), {'action': 'credit'})
        self.assertEqual(self.due(self.generate(50)), D('0.00'))
        self.assertEqual(client_credit.balance(self.owner), D('621.00'))

    def test_not_for_equitab_stays_away_until_staff_bring_it_back(self):
        self.invoice('INV00072', 700)
        xero = FakeXero([xero_invoice(671)])
        self.sync(xero)
        credit = ClientCredit.objects.get()
        self.client.force_login(self.user)
        self.client.post(reverse('credit_settle', args=[credit.pk]), {'action': 'aside'})
        self.assertEqual(self.sync(xero)['to_check'], 0)
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))
        self.client.post(reverse('credit_bring_back', args=[credit.pk]))
        self.assertEqual(self.sync(xero)['to_check'], 1)

    def test_the_same_amount_in_another_month_is_not_the_same_invoice(self):
        invoice = self.invoice('INV00072', 671)
        Invoice.objects.filter(pk=invoice.pk).update(created_at=timezone.now())
        self.sync(FakeXero([xero_invoice(671)]))
        self.assertEqual(self.due(invoice), D('671.00'))
        self.assertTrue(ClientCredit.objects.get().to_check)

    def test_the_same_amount_near_the_same_day_is(self):
        invoice = self.invoice('INV00072', 671)
        Invoice.objects.filter(pk=invoice.pk).update(created_at=timezone.make_aware(timezone.datetime(2026, 10, 5, 9)))
        self.sync(FakeXero([xero_invoice(671)]))
        self.assertEqual(self.due(invoice), D('0.00'))

    def test_a_payment_removed_in_xero_warns(self):
        invoice = self.invoice('INV00072', 700)
        self.sync(FakeXero([xero_invoice(671)]))
        client_credit.settle(ClientCredit.objects.get(), [invoice])
        with self.captureOnCommitCallbacks(execute=True):
            self.sync(FakeXero([xero_invoice(671, paid=0)]))
        self.assertTrue(Notification.objects.filter(kind='xero_problem').exists())

    def test_before_the_first_invoice_here_is_left_alone(self):
        self.invoice('INV00072', 700, start=date(2026, 12, 1))
        self.sync(FakeXero([xero_invoice(671)]))
        # Only in the payment history.
        self.assertIsNotNone(ClientCredit.objects.get().voided_at)

    def test_update_from_xero_button(self):
        self.invoice('INV00072', 700)
        self.client.force_login(self.user)
        with patch('xero_integration.credits.XeroClient', return_value=FakeXero([xero_invoice(671)])):
            response = self.client.post(reverse('credit_refresh', args=[self.owner.pk]), follow=True)
        self.assertContains(response, 'There is a payment to check.')
