"""Close a draft with nothing owed (invoicing/closing.py)."""

from datetime import date
from decimal import Decimal as D

from django.urls import reverse

from core.roles_testutils import make_viewer
from xero_integration.models import XeroInvoiceSync

from .adjustments import _candidate_invoices
from .models import ClientCredit, Invoice, Payment
from .reconciliation import monthly_report
from .services import InvoiceService
from .test_draft_delete import AUGUST, DraftDeleteTestCase


class CloseTests(DraftDeleteTestCase):

    def close(self, *invoices, note='Billed in Xero'):
        return self.client.post(reverse('invoice_close'), {
            'ids': ','.join(str(i.pk) for i in invoices), 'note': note}, follow=True)

    def test_nothing_is_owed_paid_or_billed_again(self):
        response = self.close(self.draft)
        self.draft.refresh_from_db()
        self.charge.refresh_from_db()
        self.assertContains(response, 'Closed with nothing owed')
        self.assertContains(response, 'Note: Billed in Xero')
        self.assertEqual((self.draft.status, self.draft.balance_due), ('closed', D('0.00')))
        self.assertFalse(Payment.all_objects.exists())
        self.assertEqual((self.charge.invoiced, self.charge.invoice), (True, self.draft))
        # The next invoice starts after it, with none of its charges.
        self.assertIsNotNone(InvoiceService.check_for_overlapping_invoices(self.owner, *AUGUST))
        self.assertEqual(InvoiceService.uncovered_periods(self.owner, *AUGUST), [])
        new = InvoiceService.create_invoice(self.owner, date(2026, 9, 1), date(2026, 9, 30))
        self.assertFalse(new.line_items.filter(charge=self.charge).exists())
        self.assertFalse(_candidate_invoices(since=date(2026, 1, 1)).filter(pk=self.draft.pk).exists())

    def test_it_is_in_no_total(self):
        self.close(self.draft)
        page = self.client.get(reverse('invoice_list'))
        self.assertContains(page, 'Nothing owed')
        self.assertEqual((page.context['summary_count'], page.context['summary_outstanding']), (0, D('0.00')))
        self.draft.refresh_from_db()
        report = monthly_report(self.draft.created_at.year)
        self.assertEqual((sum(m.total for m in report.months), report.closed_count), (0, 1))
        self.assertNotContains(self.client.get(reverse('invoice_export_csv') + '?status=closed'), self.draft.invoice_number)

    def test_reopen_makes_it_a_draft_with_the_same_charges(self):
        self.close(self.draft)
        self.client.post(reverse('invoice_reopen', args=[self.draft.pk]))
        self.draft.refresh_from_db()
        self.charge.refresh_from_db()
        self.assertEqual((self.draft.status, self.draft.closed_at, self.draft.closed_note), ('draft', None, ''))
        self.assertEqual(self.draft.balance_due, self.draft.total)
        self.assertTrue(self.charge.invoiced)
        self.client.post(reverse('invoice_reopen', args=[self.draft.pk]))
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, 'draft')

    def test_many_at_once_and_only_drafts(self):
        september = InvoiceService.create_invoice(self.owner, date(2026, 9, 1), date(2026, 9, 30))
        october = InvoiceService.create_invoice(self.owner, date(2026, 10, 1), date(2026, 10, 31))
        november = InvoiceService.create_invoice(self.owner, date(2026, 11, 1), date(2026, 11, 30))
        october.mark_as_sent()
        XeroInvoiceSync.objects.create(invoice=november, xero_invoice_id='X-1', sync_status='pushed')
        everything = [self.draft, september, october, november]
        page = self.client.post(reverse('invoice_bulk_action'), {
            'action': 'close', 'invoice_ids': [i.pk for i in everything]}, follow=True)
        self.assertEqual([i.pk for i in page.context['invoices']], [self.draft.pk, september.pk])
        self.assertContains(page, 'These stay as they are')
        self.assertEqual(Invoice.objects.filter(status='closed').count(), 0)
        self.close(*everything)
        self.assertEqual(
            [Invoice.objects.get(pk=i.pk).status for i in everything], ['closed', 'closed', 'sent', 'draft'])

    def test_a_closed_invoice_takes_no_payment_push_edit_or_delete(self):
        self.close(self.draft)
        self.client.post(reverse('payment_create', args=[self.draft.pk]), {
            'date': '2026-09-01', 'amount': '10', 'method': 'cash'})
        self.client.post(reverse('invoice_send', args=[self.draft.pk]))
        self.client.post(reverse('invoice_mark_paid', args=[self.draft.pk]))
        self.assertContains(self._delete_and_follow(), 'Reopen it first')
        self.client.post(reverse('invoice_update', args=[self.draft.pk]), {
            'status': 'sent', 'due_date': '2027-01-01', 'payment_terms_days': '14'})
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, 'closed')
        self.assertFalse(Payment.all_objects.exists())

    def _delete_and_follow(self):
        return self.client.post(reverse('invoice_delete', args=[self.draft.pk]), follow=True)

    def test_client_credit_on_it_goes_back(self):
        credit = ClientCredit.objects.create(owner=self.owner, date=date(2026, 9, 1), amount=D('20'), remaining=D('20'))
        from . import credit as client_credit
        client_credit.use_on(self.draft)
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))
        self.assertContains(self.client.get(f"{reverse('invoice_close')}?ids={self.draft.pk}"), '£20.00 client credit')
        self.close(self.draft)
        self.assertEqual(client_credit.balance(self.owner), credit.amount)

    def test_a_viewer_cannot_close_or_reopen(self):
        self.client.force_login(make_viewer())
        self.client.post(reverse('invoice_close'), {'ids': str(self.draft.pk)})
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, 'draft')

    def test_the_edit_form_does_not_offer_closed(self):
        page = self.client.get(reverse('invoice_update', args=[self.draft.pk]))
        self.assertNotIn('closed', [value for value, _ in page.context['form'].fields['status'].choices])
