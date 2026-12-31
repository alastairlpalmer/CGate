"""Every client's payments are read from each Xero account, each hour and
from one button (tasks.read_payments_each_hour, the page Payments from Xero)."""

from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from core.roles_testutils import make_viewer
from invoicing.models import ClientCredit, Invoice
from notifications.models import Notification

from .client import XeroAPIError, XeroTokenExpiredError
from .contacts import link
from .models import XeroConnection, XeroFoundInvoice
from .services import push_invoice_to_xero
from .tasks import read_payments_each_hour, read_payments_now
from .test_two_accounts import Base, D

TASK = 'xero_integration.tasks.read_payments_each_hour'


def item(number, name, amount, paid=None, status='PAID'):
    paid = amount if paid is None else paid
    return {'InvoiceID': f'id-{number}', 'InvoiceNumber': f'X-{number}', 'Type': 'ACCREC', 'Status': status,
            'Contact': {'ContactID': f'c-{name}', 'Name': name}, 'Date': '/Date(1796083200000+0000)/',
            'Total': amount, 'AmountPaid': paid, 'AmountCredited': 0, 'AmountDue': amount - paid,
            'CurrencyCode': 'GBP',
            'Payments': [{'PaymentID': f'p-{number}', 'Date': '/Date(1796083200000+0000)/', 'Amount': paid}]}


@patch('xero_integration.tasks.SWEEP_CALL_INTERVAL_SECONDS', 0)
class ReadAllTests(Base):
    def setUp(self):
        super().setUp()
        self.draft()
        self.draft(self.other)

    def fakes(self, a=(), b=()):
        fakes = self.xero()
        from . import services
        for conn, rows in ((self.a, a), (self.b, b)):
            fake = services.XeroClient(conn)
            fake.open_credits.side_effect = lambda *args, **kwargs: iter(())
            fake.sales_invoices.side_effect = lambda *args, rows=rows, **kwargs: iter(list(rows))
        return fakes

    def test_it_runs_each_hour_in_the_day(self):
        self.assertIn(TASK, {entry['task'] for entry in settings.CELERY_BEAT_SCHEDULE.values()})
        self.assertIn(TASK, settings.HOURLY_SCHEDULED_TASKS)

    def test_all_owners_in_both_accounts(self):
        self.fakes([item(1, 'Sam Carter', 33)], [item(2, 'Lee Ward', 44), item(3, 'Jo Unknown', 9)])
        read_payments_each_hour()
        self.assertEqual(
            set(ClientCredit.objects.filter(to_check=True).values_list('owner__name', 'amount', 'business')),
            {('Sam Carter', D('33'), None), ('Lee Ward', D('44'), self.training.pk)})
        self.a.refresh_from_db()
        self.b.refresh_from_db()
        self.assertEqual((self.a.unmatched_names, self.b.unmatched_names), ([], ['Jo Unknown']))
        self.assertIsNotNone(self.a.payments_read_at)
        self.assertIsNone(self.a.reading_since)
        read_payments_each_hour()
        self.assertEqual(ClientCredit.objects.count(), 2)

    def test_the_invoices_that_only_xero_has_are_kept_for_bulk_invoices(self):
        fakes = self.fakes([item(1, 'Sam Carter', 33), item(4, 'Sam Carter', 70, paid=0, status='AUTHORISED')],
                           [item(2, 'Lee Ward', 44)])
        read_payments_each_hour()
        rows = XeroFoundInvoice.objects.values_list('owner__name', 'number', 'total', 'is_paid', 'business')
        self.assertEqual(set(rows), {('Sam Carter', 'X-1', D('33'), True, None), ('Sam Carter', 'X-4', D('70'), False, None),
                                     ('Lee Ward', 'X-2', D('44'), True, self.training.pk)})
        self.a.refresh_from_db()
        self.assertIsNotNone(self.a.found_read_at)

        # One was voided in Xero. The other account failed: its rows stay.
        fakes[self.a.xero_tenant_id].sales_invoices.side_effect = lambda *args, **kwargs: iter([item(1, 'Sam Carter', 33)])
        fakes[self.b.xero_tenant_id].sales_invoices.side_effect = XeroAPIError('no answer')
        read_payments_each_hour()
        self.assertEqual(set(XeroFoundInvoice.objects.values_list('number', flat=True)), {'X-1', 'X-2'})

    def test_an_invoice_that_is_linked_now_is_not_only_in_xero(self):
        number = Invoice.objects.get(owner=self.owner).invoice_number
        self.fakes([{**item(1, 'Sam Carter', 100), 'Reference': number}])
        read_payments_each_hour()
        self.assertFalse(XeroFoundInvoice.objects.exists())

    def test_a_pushed_invoice_is_paid_with_no_call_of_its_own(self):
        fakes = self.fakes()
        invoice = Invoice.objects.get(owner=self.owner)
        push_invoice_to_xero(invoice)
        xero_id = invoice.xero_sync.xero_invoice_id
        fake = fakes[self.a.xero_tenant_id]
        fake.sales_invoices.side_effect = lambda *args, **kwargs: iter(
            [{**item(1, 'Sam Carter', 100), 'InvoiceID': xero_id}])
        read_payments_each_hour()
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, Invoice.Status.PAID)
        self.assertEqual(invoice.payments.count(), 1)
        fake.get_invoice.assert_not_called()

    def test_one_account_that_fails_does_not_stop_the_other(self):
        fakes = self.fakes([], [item(2, 'Lee Ward', 44)])
        fake = fakes[self.a.xero_tenant_id]
        fake.sales_invoices.side_effect = XeroAPIError('no answer')
        read_payments_each_hour()
        self.assertEqual(ClientCredit.objects.filter(to_check=True).count(), 1)
        self.a.refresh_from_db()
        self.assertIsNone(self.a.payments_read_at)
        self.assertIsNone(self.a.reading_since)
        # The next hour tries again: no notification for that.
        self.assertFalse(Notification.objects.filter(title__contains='could not be read').exists())
        read_payments_now()
        self.assertTrue(Notification.objects.filter(title__contains='could not be read').exists())
        fake.sales_invoices.side_effect = XeroTokenExpiredError('expired')
        read_payments_each_hour()
        self.assertTrue(Notification.objects.filter(title__contains='has expired').exists())

    def test_a_failure_half_way_still_tells_staff(self):
        def broken(*args, **kwargs):
            yield item(1, 'Sam Carter', 33)
            raise XeroAPIError('no answer')
        fakes = self.fakes()
        fakes[self.a.xero_tenant_id].sales_invoices.side_effect = broken
        read_payments_each_hour()
        self.assertTrue(Notification.objects.filter(title='Check a payment from Sam Carter').exists())

    def test_many_new_payments_give_one_notification(self):
        self.fakes([item(n, 'Sam Carter', 30 + n) for n in range(5)])
        read_payments_each_hour()
        notes = Notification.objects.filter(title__startswith='Check ')
        self.assertEqual({n.title for n in notes}, {'Check 5 payments from Xero'})
        self.assertEqual({n.url for n in notes}, {reverse('xero_payments')})

    def test_two_reads_do_not_run_together(self):
        self.fakes([item(1, 'Sam Carter', 33)])
        self.assertTrue(self.a.claim_read())
        self.assertFalse(XeroConnection.objects.get(pk=self.a.pk).claim_read())
        read_payments_now()
        self.assertFalse(ClientCredit.objects.exists())
        # A worker that died does not block it for ever.
        XeroConnection.objects.filter(pk=self.a.pk).update(reading_since=timezone.now() - timedelta(minutes=31))
        read_payments_now()
        self.assertTrue(ClientCredit.objects.exists())

    def test_the_page_and_the_button(self):
        self.fakes([item(1, 'Sam Carter', 33)], [item(3, 'Jo Unknown', 9)])
        page = reverse('xero_payments')
        self.assertContains(self.client.get(page), 'not updated yet')
        self.assertContains(self.client.get(reverse('invoice_list')), page)
        with override_settings(INVOICE_SEND_ASYNC=False):
            response = self.client.post(reverse('xero_read_payments'), follow=True)
        for text in ('last updated', 'Sam Carter', '£33.00', 'Jo Unknown'):
            self.assertContains(response, text)
        with override_settings(INVOICE_SEND_ASYNC=True), \
                patch('xero_integration.tasks.read_payments_now.delay') as delay:
            self.client.post(reverse('xero_read_payments'))
            delay.assert_called_once_with()
            self.a.claim_read()
            self.client.post(reverse('xero_read_payments'))
            delay.assert_called_once_with()

    def test_link_a_name(self):
        XeroConnection.objects.filter(pk=self.b.pk).update(unmatched_names=['J Ward', 'Jo Unknown'])
        response = self.client.get(reverse('xero_match_name'), {'name': 'J Ward', 'owner': self.other.pk})
        self.assertRedirects(response, reverse('credit_xero_contact', args=[self.other.pk]) + '?q=J+Ward',
                             fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('xero_match_name'), {'owner': 'x'}).status_code, 404)
        self.b.refresh_from_db()
        self.assertEqual(link(self.other, {'ContactID': 'c-1', 'Name': 'J Ward'}, self.b), '')
        self.b.refresh_from_db()
        self.assertEqual(self.b.unmatched_names, ['Jo Unknown'])

    def test_view_only_staff_can_look_and_not_update(self):
        self.client.force_login(make_viewer())
        response = self.client.get(reverse('xero_payments'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Update all from Xero')
        self.assertEqual(self.client.post(reverse('xero_read_payments')).status_code, 403)
