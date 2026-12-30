"""An invoice voided in Xero is cancelled here, unless it has money on it."""

from datetime import date
from decimal import Decimal

from django.test import TestCase

from billing.models import ExtraCharge
from core.models import Horse, Owner
from core.roles_testutils import make_admin
from invoicing.models import Invoice, Payment
from notifications.models import Notification

from .models import XeroInvoiceSync
from .services import check_xero_invoice_status


class VoidedXero:
    def get_invoice(self, _id):
        return {'Status': 'VOIDED', 'Payments': []}


class VoidedInXeroTests(TestCase):
    def setUp(self):
        make_admin(username='office')
        owner = Owner.objects.create(name='Alice', email='alice@example.com')
        horse = Horse.objects.create(name='Comet')
        self.invoice = Invoice.objects.create(
            owner=owner, invoice_number='INV1', period_start=date(2026, 11, 1), period_end=date(2026, 11, 30),
            subtotal=Decimal('100.00'), total=Decimal('100.00'), status=Invoice.Status.SENT,
        )
        self.charge = ExtraCharge.objects.create(
            horse=horse, owner=owner, date=date(2026, 11, 5), description='Rug wash', amount=Decimal('100.00'),
            invoiced=True, invoice=self.invoice,
        )
        self.sync = XeroInvoiceSync.objects.create(
            invoice=self.invoice, xero_invoice_id='X-1', sync_status=XeroInvoiceSync.SyncStatus.PUSHED,
        )

    def check(self, sync=None):
        with self.captureOnCommitCallbacks(execute=True):
            check_xero_invoice_status(sync or self.sync, client=VoidedXero())
        self.invoice.refresh_from_db()
        self.charge.refresh_from_db()
        self.sync.refresh_from_db()

    def pay(self, amount):
        Payment.objects.create(invoice=self.invoice, date=date(2026, 12, 1), amount=Decimal(amount))
        Invoice.objects.get(pk=self.invoice.pk).refresh_payment_status()

    def test_with_no_money_on_it_the_invoice_is_cancelled(self):
        self.check()
        self.assertEqual(self.invoice.status, Invoice.Status.CANCELLED)
        self.assertFalse(self.charge.invoiced)

    def test_paid_here_after_the_nightly_check_read_it(self):
        # The nightly check reads all the invoices first, then asks Xero
        # about one at a time. This one is paid in between.
        read_before = XeroInvoiceSync.objects.select_related('invoice').get(pk=self.sync.pk)
        self.pay('100.00')
        self.check(read_before)
        self.assertEqual(self.invoice.status, Invoice.Status.PAID)
        self.assertTrue(self.charge.invoiced)

    def test_part_paid_stays_open_and_the_yard_is_told(self):
        self.pay('40.00')
        self.check()
        self.assertEqual(self.invoice.status, Invoice.Status.SENT)
        self.assertEqual(self.invoice.balance_due, Decimal('60.00'))
        self.assertTrue(self.charge.invoiced)
        self.assertEqual(self.sync.sync_status, XeroInvoiceSync.SyncStatus.ERROR)
        self.assertIn('not cancelled', self.sync.error_message)
        told = Notification.objects.filter(kind='xero_problem').first()
        self.assertIsNotNone(told)
        self.assertIn('INV1', told.body)
