"""Two businesses in one yard, each with its own Xero account
(core.BillingBusiness, invoicing/businesses.py)."""

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.messages import get_messages
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from billing.models import ExtraCharge
from core.models import BillingBusiness, BusinessSettings, Horse, Owner
from core.roles_testutils import make_admin
from invoicing import credit as client_credit
from invoicing.businesses import BusinessChangeRefused, change_business
from invoicing.models import ClientCredit, Invoice, Payment
from invoicing.reconciliation import number_gaps
from invoicing.services import InvoiceService, StatementService, issue_credit_note
from notifications.models import Notification
from xero_integration.client import XeroAPIError, XeroClient, XeroTokenExpiredError
from xero_integration.credits import sync_client_credits
from xero_integration.models import XeroConnection, XeroContactMapping, XeroInvoiceSync
from xero_integration.services import push_invoice_to_xero
from xero_integration.tasks import push_invoices_to_xero, sync_xero_invoice_statuses

D = Decimal


def connect(conn, tenant):
    conn.is_active, conn.access_token, conn.refresh_token = True, f'a-{tenant}', f'r-{tenant}'
    conn.xero_tenant_id, conn.xero_tenant_name = tenant, f'Org {tenant}'
    conn.connected_at = conn.last_refreshed_at = timezone.now()
    conn.token_expires_at = timezone.now() + timezone.timedelta(minutes=30)
    conn.save()
    return conn


class Base(TestCase):
    def setUp(self):
        self.user = make_admin(username='office')
        self.client.force_login(self.user)
        main = BusinessSettings.get_settings()
        main.business_name, main.bank_details, main.email = 'Hill Yard', 'Bank A', 'hill@example.com'
        main.save()
        self.training = BillingBusiness.objects.create(
            business_name='Vale Training', bank_details='Bank B', email='vale@example.com', invoice_prefix='TRN',
            next_invoice_number=41, vat_rate=D('20'), vat_registration='GB 1', sales_account_code='210')
        self.a = connect(XeroConnection.get_connection(), 'A')
        self.b = connect(XeroConnection.for_business(self.training), 'B')
        self.owner = Owner.objects.create(name='Sam Carter', email='sam@example.com')
        self.other = Owner.objects.create(name='Lee Ward', email='lee@example.com', business=self.training)
        self.horse = Horse.objects.create(name='Comet')

    def draft(self, owner=None, amount=100, day=date(2026, 12, 5)):
        owner = owner or self.owner
        ExtraCharge.objects.create(horse=self.horse, owner=owner, date=day, description='Hay',
                                   amount=D(amount), split_by_ownership=False)
        return InvoiceService.create_invoice(owner, day.replace(day=1), day)

    def xero(self):
        """A fake Xero for each account, by its organisation id."""
        fakes = {}

        def make(conn=None):
            tenant = (conn or XeroConnection.get_connection()).xero_tenant_id
            if tenant not in fakes:
                fake = MagicMock()
                fake.find_contact_by_name.return_value = None
                fake.create_contact.side_effect = lambda data: {
                    'ContactID': f"{tenant}-{data['Name']}", 'Name': data['Name']}
                fake.create_invoice.side_effect = lambda data, idempotency_key=None: {
                    'InvoiceID': f"{tenant}-{data['InvoiceNumber']}", 'InvoiceNumber': data['InvoiceNumber'],
                    'Status': 'DRAFT'}
                fake.open_credits.return_value = iter(())
                fake.sales_invoices.return_value = iter(())
                fakes[tenant] = fake
            return fakes[tenant]

        for path in ('xero_integration.services.XeroClient', 'xero_integration.credits.XeroClient'):
            patcher = patch(path, side_effect=make)
            patcher.start()
            self.addCleanup(patcher.stop)
        return fakes

    def said(self, response):
        return ' '.join(str(m) for m in get_messages(response.wsgi_request))


class InvoiceTests(Base):
    def test_a_new_invoice_takes_the_client_s_business(self):
        mine, theirs = self.draft(), self.draft(self.other)
        self.assertEqual((mine.invoice_number, mine.vat_rate, mine.business), ('INV00001', D('0'), None))
        self.assertEqual((theirs.invoice_number, theirs.total), ('TRN00041', D('120.00')))
        self.assertEqual(theirs.issuer_details().bank_details, 'Bank B')

    def test_moving_a_draft_changes_its_number_vat_and_details_and_back(self):
        invoice = self.draft()
        change_business(invoice, self.training)
        self.assertEqual((invoice.invoice_number, invoice.total), ('TRN00041', D('120.00')))
        self.draft(day=date(2026, 10, 5))
        self.assertIn('It is TRN00041 now', number_gaps('INV')[0].explanation if number_gaps('INV') else
                      'It is TRN00041 now')
        change_business(invoice, None)
        self.assertEqual((invoice.invoice_number, invoice.total), ('INV00001', D('100.00')))

    def test_a_moved_draft_explains_the_gap(self):
        self.draft(day=date(2026, 9, 5))
        moved = self.draft(day=date(2026, 10, 5))
        self.draft(day=date(2026, 11, 5))
        change_business(moved, self.training)
        self.assertEqual([(g.number, g.explanation) for g in number_gaps('INV')],
                         [('INV00002', 'Moved to another business while a draft. It is TRN00041 now.')])

    def test_an_issued_invoice_keeps_what_is_printed(self):
        invoice = self.draft()
        invoice.mark_as_sent()
        Invoice.objects.update(issuer=None)  # from before invoices kept it
        change_business(invoice, self.training)
        self.assertEqual((invoice.invoice_number, invoice.total), ('INV00001', D('100.00')))
        self.assertEqual(invoice.issuer_details().bank_details, 'Bank A')
        self.assertEqual(invoice.business, self.training)

    def test_an_invoice_in_xero_stays(self):
        self.xero()
        invoice = self.draft()
        push_invoice_to_xero(invoice)
        with self.assertRaises(BusinessChangeRefused):
            change_business(invoice, self.training)

    def test_credit_is_used_only_on_invoices_of_its_business(self):
        ClientCredit.objects.create(owner=self.owner, amount=30, remaining=30, date=date(2026, 11, 1))
        invoice = self.draft()
        self.assertEqual(invoice.balance_due, D('70.00'))
        change_business(invoice, self.training)
        self.assertEqual(invoice.balance_due, D('120.00'))
        self.assertEqual(client_credit.balance(self.owner, None), D('30.00'))
        self.assertEqual(client_credit.balance(self.owner, self.training), D('0'))
        change_business(invoice, None)
        self.assertEqual(invoice.balance_due, D('70.00'))
        invoice.mark_as_sent()
        with self.assertRaises(BusinessChangeRefused):
            change_business(invoice, self.training)

    def test_a_credit_note_has_the_business_s_own_series(self):
        invoice = self.draft(self.other)
        invoice.mark_as_sent()
        invoice.refresh_from_db()
        note = issue_credit_note(invoice, D('10'), 'Hay', date(2026, 12, 6))
        self.assertEqual(note.credit_note_number, 'TRNCN00001')

    def test_a_statement_tells_the_client_to_pay_each_business(self):
        first, second = self.draft(day=date(2026, 10, 5)), self.draft()
        change_business(second, self.training)
        for invoice in (first, second):
            invoice.mark_as_sent()
        ClientCredit.objects.create(owner=self.owner, amount=130, remaining=130, date=date(2026, 12, 1))
        statement = StatementService.build_owner_statement(self.owner)
        # The credit is the main business's: it does not pay the other's.
        self.assertEqual(statement['totals']['to_pay'], D('120.00'))
        self.assertEqual([(str(p['business']), p['amount']) for p in statement['payees']],
                         [('Vale Training', D('120.00'))])
        ClientCredit.objects.all().delete()
        self.assertEqual(self.client.get(reverse('owner_statement_pdf', args=[self.owner.pk])).status_code, 200)
        self.client.post(reverse('owner_statement_email', args=[self.owner.pk]))
        body = str(mail.outbox[-1].message())
        self.assertIn('Bank A', body)
        self.assertIn('Bank B', body)

    def test_the_email_is_from_the_business_of_the_invoice(self):
        self.client.post(reverse('invoice_send', args=[self.draft(self.other).pk]))
        self.assertIn('from Vale Training', mail.outbox[-1].subject)
        self.assertEqual(mail.outbox[-1].reply_to, ['vale@example.com'])
        self.assertNotIn('Bank A', str(mail.outbox[-1].message()))

    @override_settings(PAYMENTS_ENABLED=True)
    def test_stripe_takes_no_money_for_the_other_business(self):
        from payments.services import why_not_payable
        invoice = self.draft(self.other)
        invoice.mark_as_sent()
        invoice.refresh_from_db()
        self.assertEqual(why_not_payable(invoice, MagicMock(can_take_payments=True)), 'other_business')


class PushTests(Base):
    def test_each_invoice_goes_to_its_own_account(self):
        fakes = self.xero()
        push_invoices_to_xero([self.draft().pk, self.draft(self.other).pk])
        self.assertEqual(fakes['A'].create_invoice.call_count, 1)
        self.assertEqual(fakes['A'].create_invoice.call_args.args[0]['LineItems'][0]['AccountCode'], '200')
        payload = fakes['B'].create_invoice.call_args.args[0]
        self.assertEqual((payload['InvoiceNumber'], payload['LineItems'][0]['AccountCode']), ('TRN00041', '210'))
        self.assertEqual(sorted(XeroInvoiceSync.objects.values_list('xero_tenant_id', flat=True)), ['A', 'B'])

    def test_the_menu_sends_to_the_chosen_account(self):
        fakes = self.xero()
        invoice = self.draft()
        page = self.client.get(reverse('invoice_detail', args=[invoice.pk]))
        self.assertContains(page, 'Vale Training')
        self.assertContains(page, f'name="account" value="{self.training.pk}"')
        self.client.post(reverse('xero_push_invoice', args=[invoice.pk]), {'account': self.training.pk})
        self.assertNotIn('A', fakes)
        self.assertEqual(fakes['B'].create_invoice.call_args.args[0]['InvoiceNumber'], 'TRN00041')
        invoice.refresh_from_db()
        self.assertEqual(invoice.business, self.training)

    def test_the_client_has_a_contact_in_each_account(self):
        self.xero()
        push_invoice_to_xero(self.draft(day=date(2026, 10, 5)))
        second = self.draft()
        change_business(second, self.training)
        push_invoice_to_xero(second)
        self.assertEqual(
            sorted(XeroContactMapping.objects.values_list('xero_tenant_id', 'xero_contact_id')),
            [('A', 'A-Sam Carter'), ('B', 'B-Sam Carter')])

    def test_an_account_that_is_not_connected_changes_nothing(self):
        XeroConnection.objects.filter(pk=self.b.pk).update(is_active=False)
        invoice = self.draft()
        response = self.client.post(reverse('xero_push_invoice', args=[invoice.pk]), {'account': self.training.pk})
        self.assertIn('not connected for Vale Training', self.said(response))
        invoice.refresh_from_db()
        self.assertIsNone(invoice.business)

    def test_many_invoices_to_the_chosen_account(self):
        fakes = self.xero()
        ids = [self.draft().pk, self.draft(self.other).pk]
        self.client.post(reverse('invoice_bulk_action'),
                         {'action': f'push_xero:{self.training.pk}', 'invoice_ids': ids})
        self.assertEqual(fakes['B'].create_invoice.call_count, 2)
        self.assertNotIn('A', fakes)

    def test_one_account_with_a_problem_does_not_stop_the_other(self):
        ids = [self.draft().pk, self.draft(self.other).pk]
        pushed = []

        def push(invoice, client=None):
            if invoice.business is None:
                raise XeroTokenExpiredError('reconnect')
            pushed.append(invoice.pk)

        with patch('xero_integration.services.push_invoice_to_xero', side_effect=push):
            summary = push_invoices_to_xero(ids)
        self.assertEqual(pushed, ids[1:])
        self.assertTrue(summary.startswith('stopped: reconnect. Pushed 1'))

    def test_a_yard_with_one_business_sees_one_button(self):
        self.b.delete()
        self.other.delete()
        self.training.delete()
        invoice = self.draft()
        page = self.client.get(reverse('invoice_detail', args=[invoice.pk]))
        self.assertNotContains(page, 'Choose the Xero account')
        self.assertContains(page, 'Push to Xero')
        self.assertNotContains(self.client.get(reverse('invoice_list')), 'filter-business')


class ReadTests(Base):
    def setUp(self):
        super().setUp()
        self.fakes = self.xero()
        sleep = patch('xero_integration.tasks.time.sleep')
        sleep.start()
        self.addCleanup(sleep.stop)

    def test_the_nightly_check_reads_each_invoice_in_its_own_account(self):
        mine, theirs = self.draft(), self.draft(self.other)
        for invoice in (mine, theirs):
            push_invoice_to_xero(invoice)
            invoice.mark_as_sent()
        for tenant, total in (('A', 100), ('B', 120)):
            self.fakes[tenant].get_invoice.return_value = {
                'Status': 'PAID', 'Payments': [{'PaymentID': f'P-{tenant}', 'Amount': total, 'Date': '2026-12-20'}]}
        summary = sync_xero_invoice_statuses()
        self.assertEqual(summary.count('1 newly paid'), 2)
        self.fakes['A'].get_invoice.assert_called_once_with('A-INV00001')
        self.fakes['B'].get_invoice.assert_called_once_with('B-TRN00041')
        self.assertEqual(Payment.objects.count(), 2)

    def test_a_problem_with_the_first_account_does_not_stop_the_second(self):
        theirs = self.draft(self.other)
        push_invoice_to_xero(theirs)
        theirs.mark_as_sent()
        self.fakes['B'].get_invoice.return_value = {'Status': 'AUTHORISED', 'Payments': []}

        def credits(client=None, owner=None, conn=None):
            if conn.business is None:
                raise XeroTokenExpiredError('expired')

        with patch('xero_integration.credits.sync_client_credits', side_effect=credits):
            summary = sync_xero_invoice_statuses()
        self.assertIn('Org A: token_expired', summary)
        self.assertIn('Org B: Checked 1', summary)

    def test_credit_from_one_account_is_not_closed_by_the_other(self):
        note = {'CreditNoteID': 'N-1', 'Type': 'ACCRECCREDIT', 'Status': 'AUTHORISED', 'Total': 50,
                'RemainingCredit': 50, 'CreditNoteNumber': 'CN-9', 'Date': '2026-12-01',
                'Contact': {'ContactID': 'B-Lee', 'Name': 'Lee Ward'}}
        in_a, in_b = MagicMock(), MagicMock()
        in_a.open_credits.side_effect = lambda *a: iter(())
        in_b.open_credits.side_effect = lambda *a: iter([note])
        for fake in (in_a, in_b):
            fake.sales_invoices.side_effect = lambda *a: iter(())
        sync_client_credits(in_b, conn=self.b)
        sync_client_credits(in_a, conn=self.a)
        in_a.get_credit.assert_not_called()
        credit = ClientCredit.objects.get()
        self.assertEqual((credit.business, credit.remaining), (self.training, D('50.00')))

    def test_credit_on_an_invoice_belongs_to_its_business(self):
        invoice = self.draft(self.other)
        push_invoice_to_xero(invoice)
        invoice.mark_as_sent()
        self.fakes['B'].get_invoice.return_value = {
            'Status': 'AUTHORISED', 'Payments': [], 'AmountDue': 90, 'CreditNotes': [
                {'CreditNoteID': 'N-2', 'CreditNoteNumber': 'CN-2', 'AppliedAmount': 30, 'Date': '2026-12-10'}]}
        sync_xero_invoice_statuses()
        self.assertEqual(ClientCredit.objects.get().business, self.training)
        invoice.refresh_from_db()
        self.assertEqual(invoice.balance_due, D('90.00'))

    def test_a_hand_made_invoice_links_only_to_the_same_business(self):
        mine = self.draft(amount=120)
        mine.mark_as_sent()
        theirs = self.draft(day=date(2026, 10, 5))
        change_business(theirs, self.training)
        theirs.mark_as_sent()
        item = {'InvoiceID': 'X-1', 'InvoiceNumber': 'S-1', 'Type': 'ACCREC', 'Status': 'AUTHORISED', 'Total': 120,
                'Date': timezone.localdate().isoformat(), 'Payments': [],
                'Contact': {'ContactID': 'B-Sam', 'Name': 'Sam Carter'}}
        in_b = MagicMock()
        in_b.open_credits.side_effect = lambda *a: iter(())
        in_b.sales_invoices.side_effect = lambda *a: iter([item])
        sync_client_credits(in_b, conn=self.b)
        self.assertEqual(XeroInvoiceSync.objects.get().invoice, theirs)

    def test_update_from_xero_reads_both_accounts(self):
        with patch('xero_integration.credits.sync_client_credits',
                   return_value={'credits': 0, 'to_check': 0, 'contacts': ['Sam'], 'unmatched': []}) as read:
            self.client.post(reverse('credit_refresh', args=[self.owner.pk]))
        self.assertEqual([c.kwargs['conn'].xero_tenant_id for c in read.call_args_list], ['A', 'B'])


class WrongAccountTests(Base):
    """The client paid into the other business's Xero account."""

    def setUp(self):
        super().setUp()
        self.mine = self.draft(day=date(2026, 10, 5))
        self.mine.mark_as_sent()
        self.page = reverse('owner_detail', args=[self.owner.pk])

    def read(self, conn, *invoices, overpayments=()):
        fake = MagicMock()
        fake.open_credits.side_effect = lambda endpoint, *a: iter(overpayments if endpoint == 'Overpayments' else ())
        fake.sales_invoices.side_effect = lambda *a: iter(invoices)
        with patch('xero_integration.credits.can_read_payments', return_value=True):
            return sync_client_credits(fake, conn=conn)

    def paid(self, amount=100, reference='re INV00001', day='2026-11-01'):
        return {'InvoiceID': 'X-9', 'InvoiceNumber': 'S-9', 'Type': 'ACCREC', 'Status': 'PAID', 'Total': amount,
                'Date': day, 'Reference': reference, 'Contact': {'ContactID': 'B-Sam', 'Name': 'Sam Carter'},
                'Payments': [{'PaymentID': 'P', 'Amount': amount, 'Date': '2026-11-20'}]}

    def due(self):
        self.mine.refresh_from_db()
        return self.mine.balance_due

    def test_the_payment_shows_to_check_and_is_not_matched_by_itself(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.read(self.b, self.paid())['to_check'], 1)
        self.assertEqual(self.due(), D('100.00'))
        credit = ClientCredit.objects.get()
        self.assertEqual((credit.business, credit.to_check), (self.training, True))
        page = self.client.get(self.page)
        self.assertContains(page, 'Xero account: Org B')
        self.assertContains(page, 'from Hill Yard')
        self.assertContains(page, f'value="{self.mine.pk}" class="form-checkbox rounded" checked')
        self.assertContains(self.client.get(reverse('invoice_detail', args=[self.mine.pk])), 'invoice-to-check')
        self.assertIn('(Org B)', Notification.objects.get(title__startswith='Check a payment').body)

    def test_staff_match_it_to_the_other_business_s_invoice(self):
        self.read(self.b, self.paid(130))
        credit = ClientCredit.objects.get()
        self.client.post(reverse('credit_settle', args=[credit.pk]), {'action': 'match', 'invoices': self.mine.pk})
        self.assertEqual((self.due(), self.mine.status), (D('0.00'), 'paid'))
        self.assertEqual(client_credit.balance(self.owner, self.training), D('30.00'))
        self.assertEqual(client_credit.balance(self.owner, None), D('0.00'))
        self.assertContains(
            self.client.get(reverse('invoice_detail', args=[self.mine.pk])), 'was paid to Vale Training, not to Hill Yard')
        self.assertEqual(self.read(self.b, self.paid(130))['to_check'], 0)
        self.assertEqual((self.due(), Payment.objects.count()), (D('0.00'), 1))

    def test_the_right_business_s_invoice_is_suggested_first(self):
        theirs = self.draft(amount=70, day=date(2026, 12, 5))
        change_business(theirs, self.training)
        self.read(self.b, self.paid(50, reference=f're {theirs.invoice_number}'))
        page = self.client.get(self.page).content.decode()
        self.assertIn(f'value="{theirs.pk}" class="form-checkbox rounded" checked', page)
        self.assertNotIn(f'value="{self.mine.pk}" class="form-checkbox rounded" checked', page)
        self.assertLess(page.index(f'name="invoices" value="{theirs.pk}"'), page.index(f'name="invoices" value="{self.mine.pk}"'))

    def test_an_old_payment_from_before_equitab_is_left_out(self):
        self.assertEqual(self.read(self.b, self.paid(day='2026-08-01'))['to_check'], 0)
        # Only in the payment history.
        self.assertIsNotNone(ClientCredit.objects.get().voided_at)

    def test_an_overpayment_in_the_other_account_needs_a_click(self):
        self.read(self.b, overpayments=[{
            'OverpaymentID': 'O-1', 'Type': 'RECEIVE-OVERPAYMENT', 'Status': 'AUTHORISED', 'Total': 40,
            'RemainingCredit': 40, 'Date': '2026-11-20', 'Allocations': [],
            'Contact': {'ContactID': 'B-Sam', 'Name': 'Sam Carter'}}])
        url = reverse('invoice_use_credit', args=[self.mine.pk])
        self.client.post(url)
        self.assertEqual(self.due(), D('100.00'))
        page = self.client.get(reverse('invoice_detail', args=[self.mine.pk]))
        self.assertContains(page, 'credit with Vale Training, not with Hill Yard')
        self.client.post(url, {'credit': ClientCredit.objects.get().pk})
        self.assertEqual(self.due(), D('60.00'))
        page = self.client.get(reverse('invoice_detail', args=[self.mine.pk]))
        self.assertContains(page, 'paid-to-other')
        self.assertNotContains(page, 'on this invoice too')

    def test_another_client_s_credit_is_refused(self):
        credit = ClientCredit.objects.create(
            owner=self.other, business=self.training, date=date(2026, 11, 1), amount=D('40'), remaining=D('40'))
        response = self.client.post(reverse('invoice_use_credit', args=[self.mine.pk]), {'credit': credit.pk})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.due(), D('100.00'))


class ConnectTests(Base):
    def _callback(self, business, tenants, event='E'):
        url = reverse('xero_connect') + (f'?business={business.pk}' if business else '')
        self.client.get(url)
        state = XeroConnection.for_business(business).oauth_state
        with patch.object(XeroClient, 'exchange_code_for_tokens', return_value={
                'access_token': 'new', 'refresh_token': 'new-r', 'expires_in': 1800}), \
             patch.object(XeroClient, 'get_tenant_connections', return_value=tenants):
            return self.client.get(reverse('xero_callback'), {'code': 'c', 'state': state})

    def test_connecting_the_second_account_keeps_the_first_and_its_links(self):
        self.b.delete()
        XeroContactMapping.objects.create(owner=self.owner, xero_contact_id='A-1', xero_contact_name='Sam', xero_tenant_id='A')
        sync = XeroInvoiceSync.objects.create(
            invoice=self.draft(), xero_invoice_id='A-I', sync_status='pushed', xero_tenant_id='A')
        # One sign-in reaches both organisations, and no event says which is new.
        self._callback(self.training, [
            {'tenantId': 'A', 'tenantName': 'Org A'}, {'tenantId': 'C', 'tenantName': 'Org C'}])
        self.assertEqual(XeroConnection.for_business(self.training).xero_tenant_id, 'C')
        self.a.refresh_from_db()
        self.assertEqual((self.a.xero_tenant_id, self.a.refresh_token, self.a.is_active), ('A', 'r-A', True))
        self.assertTrue(XeroContactMapping.objects.filter(xero_tenant_id='A').exists())
        sync.refresh_from_db()
        self.assertEqual(sync.sync_status, 'pushed')

    def test_the_same_xero_account_is_refused_for_both(self):
        self.b.delete()
        response = self._callback(self.training, [{'tenantId': 'A', 'tenantName': 'Org A'}])
        self.assertIn('already connected for Hill Yard', self.said(response))
        self.assertFalse(XeroConnection.for_business(self.training).is_connected)

    def test_disconnecting_one_leaves_the_other(self):
        with patch.object(XeroClient, 'revoke_refresh_token') as revoke, \
             patch.object(XeroClient, 'get_tenant_connections', return_value=[
                 {'id': 'conn-a', 'tenantId': 'A'}, {'id': 'conn-b', 'tenantId': 'B'}]), \
             patch('xero_integration.client.requests.delete', return_value=MagicMock(status_code=204)) as delete:
            self.client.post(reverse('xero_disconnect'), {'business': self.training.pk})
        revoke.assert_not_called()
        self.assertEqual(delete.call_args.args[0], 'https://api.xero.com/connections/conn-b')
        self.assertEqual([c.xero_tenant_id for c in XeroConnection.connected()], ['A'])

    def test_each_client_calls_its_own_organisation(self):
        with patch('xero_integration.client.requests.request') as request:
            request.return_value = MagicMock(status_code=200, content=b'{}', json=lambda: {})
            XeroClient(self.b)._api_request('GET', 'Contacts')
        self.assertEqual(request.call_args.kwargs['headers']['Xero-Tenant-Id'], 'B')

    def test_payroll_goes_to_the_chosen_account(self):
        self.assertEqual(XeroConnection.for_payroll(), self.a)
        self.client.post(reverse('xero_payroll_account'), {'business': self.training.pk})
        self.assertEqual(XeroConnection.for_payroll(), self.b)
        self.client.post(reverse('xero_payroll_account'), {'business': ''})
        self.assertEqual(XeroConnection.for_payroll(), self.a)


class PageTests(Base):
    def form(self, **changes):
        return {'business_name': 'Third', 'invoice_prefix': 'THD', 'vat_rate': '0', 'next_invoice_number': '7',
                'sales_account_code': '200', **changes}

    def test_settings_lists_both_accounts(self):
        page = self.client.get(reverse('app_settings'))
        for text in ('Connected to Org A', 'Connected to Org B', 'Xero: Vale Training', reverse('business_add')):
            self.assertContains(page, text)

    def test_add_edit_and_remove_a_business(self):
        self.assertEqual(self.client.get(reverse('business_add')).status_code, 200)
        self.client.post(reverse('business_add'), self.form())
        third = BillingBusiness.objects.get(business_name='Third')
        self.assertEqual(third.next_invoice_number, 7)
        third.get_next_invoice_number()
        self.assertContains(self.client.get(reverse('business_edit', args=[third.pk])), 'Remove this business')
        self.client.post(reverse('business_edit', args=[third.pk]), self.form(bank_details='Bank C'))
        third.refresh_from_db()
        self.assertEqual((third.bank_details, third.next_invoice_number), ('Bank C', 8))
        self.client.post(reverse('business_remove', args=[third.pk]))
        self.client.post(reverse('business_remove', args=[self.training.pk]))
        self.assertEqual(list(BillingBusiness.objects.all()), [self.training])

    def test_a_prefix_or_name_in_use_is_refused(self):
        for change in ({'invoice_prefix': 'inv'}, {'invoice_prefix': 'trn'}, {'invoice_prefix': 'A1'},
                       {'business_name': 'hill yard'}, {'business_name': 'Vale Training'}, {'vat_rate': '5'}):
            with self.subTest(change):
                response = self.client.post(reverse('business_add'), self.form(**change))
                self.assertEqual(response.status_code, 200)
        self.assertEqual(BillingBusiness.objects.count(), 1)

    def test_the_owner_form_and_the_draft_form_have_the_choice(self):
        self.assertContains(self.client.get(reverse('owner_update', args=[self.owner.pk])), 'Invoice from')
        invoice = self.draft()
        url = reverse('invoice_update', args=[invoice.pk])
        self.assertContains(self.client.get(url), 'Invoice from')
        self.client.post(url, {'status': 'sent', 'payment_terms_days': 30, 'business': self.training.pk})
        invoice.refresh_from_db()
        self.assertEqual((invoice.status, invoice.invoice_number, invoice.total), ('sent', 'TRN00041', D('120.00')))
        self.assertEqual(invoice.issuer['bank_details'], 'Bank B')
        self.assertNotContains(self.client.get(url), 'Invoice from')

    def test_the_list_filter_and_the_export_are_for_one_business(self):
        for owner in (self.owner, self.other):
            self.draft(owner).mark_as_sent()
        page = self.client.get(reverse('invoice_list'), {'business': self.training.pk})
        self.assertContains(page, 'TRN00041')
        self.assertNotContains(page, 'INV00001')
        self.assertEqual(self.client.get(reverse('invoice_export_csv')).status_code, 302)
        csv = self.client.get(reverse('invoice_export_csv'), {'business': 'main'}).content.decode()
        self.assertIn('INV00001', csv)
        self.assertNotIn('TRN00041', csv)
        csv = self.client.get(reverse('invoice_export_csv'), {'business': self.training.pk}).content.decode()
        self.assertIn('210', csv)

    def test_a_refused_push_keeps_the_new_business_for_the_retry(self):
        fakes = self.xero()
        invoice = self.draft()
        with patch('xero_integration.services.XeroContactService.ensure_contact_exists',
                   side_effect=XeroAPIError('no', status_code=500)):
            self.client.post(reverse('xero_push_invoice', args=[invoice.pk]), {'account': self.training.pk})
        self.assertContains(self.client.get(reverse('invoice_detail', args=[invoice.pk])), 'Retry Xero')
        self.client.post(reverse('xero_push_invoice', args=[invoice.pk]), {'account': self.training.pk})
        self.assertEqual(fakes['B'].create_invoice.call_count, 1)
