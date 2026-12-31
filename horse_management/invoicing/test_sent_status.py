"""What "Sent" means (ALP, 30 December 2026). A payment recorded on a draft
showed the invoice as "Sent", but nobody had sent it; and the page did not
say that its copy in Xero was still a draft."""

from datetime import date, timedelta
from decimal import Decimal
from importlib import import_module
from unittest import mock

from django.apps import apps
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Owner
from core.roles_testutils import make_admin
from invoicing.models import Invoice, Payment
from xero_integration.models import XeroInvoiceSync
from xero_integration.services import check_xero_invoice_status

How = Invoice.SentHow


class SentStatusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin()
        cls.owner = Owner.objects.create(name='Jo Test', email='jo@example.com')

    def setUp(self):
        self.client.force_login(self.user)
        self.invoice = self.make('S-1')

    def make(self, number, **extra):
        return Invoice.objects.create(
            owner=self.owner, invoice_number=number, period_start=date(2026, 12, 1),
            period_end=date(2026, 12, 30), subtotal=Decimal('96'), total=Decimal('96'), **extra,
        )

    def pay(self, amount):
        payment = Payment.objects.create(invoice=self.invoice, date=timezone.localdate(), amount=Decimal(amount))
        self.invoice.refresh_payment_status()
        self.invoice.refresh_from_db()
        return payment

    def page(self):
        return self.client.get(reverse('invoice_detail', args=[self.invoice.pk]))

    def test_a_payment_on_a_draft_does_not_say_sent(self):
        self.pay('0.99')
        self.assertEqual((self.invoice.status, self.invoice.sent_how), ('sent', How.PAYMENT))
        self.assertEqual(self.invoice.status_label, 'Open')
        self.assertContains(self.page(), 'Not sent. A payment opened this invoice.')
        self.assertContains(self.client.get(reverse('invoice_list')), 'Not sent to owner')

    def test_a_draft_paid_in_full_then_voided_does_not_say_sent(self):
        payment = self.pay('96')
        self.assertEqual(self.invoice.status_label, 'Paid')
        payment.voided_at = timezone.now()
        payment.save()
        self.invoice.refresh_payment_status()
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status_label, 'Open')

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_an_invoice_opened_by_a_payment_can_be_emailed_at_once(self):
        self.pay('0.99')
        self.assertContains(self.page(), 'data-testid="email-to-owner"')
        with mock.patch('notifications.mail.email_is_set_up', return_value=True):
            self.client.post(reverse('invoice_send', args=[self.invoice.pk]))
        self.assertEqual(len(mail.outbox), 1)
        self.invoice.refresh_from_db()
        self.assertEqual((self.invoice.sent_how, self.invoice.status_label), (How.EMAIL, 'Sent to owner'))
        page = self.page()
        self.assertContains(page, ', by email')
        self.assertNotContains(page, 'data-testid="email-to-owner"')

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_no_reminder_until_the_owner_has_the_invoice(self):
        from notifications.tasks import check_invoice_status, send_overdue_invoice_reminders

        self.pay('0.99')
        Invoice.objects.filter(pk=self.invoice.pk).update(due_date=timezone.localdate() - timedelta(days=3))
        check_invoice_status()
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, 'overdue')
        with mock.patch('notifications.mail.email_is_set_up', return_value=True):
            send_overdue_invoice_reminders()
            self.client.post(reverse('invoice_send_reminder', args=[self.invoice.pk]))
            self.assertEqual(len(mail.outbox), 0)
            page = self.page()
            self.assertNotContains(page, 'data-testid="send-reminder"')
            self.assertContains(page, 'data-testid="email-to-owner"')

            self.client.post(reverse('invoice_send', args=[self.invoice.pk]))
            self.assertEqual(len(mail.outbox), 1)
            self.invoice.refresh_from_db()
            self.assertEqual(self.invoice.sent_how, How.EMAIL)
            send_overdue_invoice_reminders()
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('eminder', mail.outbox[1].subject)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_an_overdue_invoice_that_was_sent_cannot_be_sent_as_new(self):
        sent = self.make('S-2', status='overdue', sent_how=How.EMAIL, sent_at=timezone.now() - timedelta(days=40),
                         due_date=timezone.localdate() - timedelta(days=3))
        with mock.patch('notifications.mail.email_is_set_up', return_value=True):
            self.client.post(reverse('invoice_send', args=[sent.pk]))
        self.assertEqual(len(mail.outbox), 0)

    def test_marked_by_hand(self):
        self.client.post(reverse('invoice_update', args=[self.invoice.pk]), {
            'status': 'sent', 'payment_terms_days': 30, 'due_date': '', 'notes': '', 'customer_reference': '',
        })
        self.invoice.refresh_from_db()
        self.assertEqual((self.invoice.sent_how, self.invoice.status_label), (How.HAND, 'Sent to owner'))
        self.assertContains(self.page(), 'Marked by hand')

    def test_the_state_in_xero_is_shown_beside_it(self):
        self.invoice.mark_as_sent()
        sync = XeroInvoiceSync.objects.create(
            invoice=self.invoice, xero_invoice_id='x1', sync_status='pushed', xero_status='DRAFT',
        )
        page = self.client.get(reverse('invoice_list'))
        self.assertContains(page, 'Sent to owner')
        self.assertContains(page, 'Draft in Xero')
        client = mock.Mock()
        client.get_invoice.return_value = {'Status': 'AUTHORISED', 'Payments': []}
        check_xero_invoice_status(sync, client=client)
        sync.refresh_from_db()
        self.assertEqual(sync.xero_label, 'Awaiting payment in Xero')
        sync.xero_status = ''  # pushed before the state was kept
        self.assertEqual(sync.xero_label, 'In Xero')

    def test_old_invoices_are_filled_in(self):
        now = timezone.now()
        self.make('OLD-EMAIL', status='sent', sent_at=now)
        self.make('OLD-HAND', status='sent')
        paid = self.make('OLD-PAID', status='sent', sent_at=now)
        later = self.make('OLD-LATER', status='sent', sent_at=now)
        for invoice, created in ((paid, now), (later, now + timedelta(days=1))):
            payment = Payment.objects.create(invoice=invoice, date=now.date(), amount=Decimal('1'))
            Payment.objects.filter(pk=payment.pk).update(created_at=created)
        import_module('invoicing.migrations.0023_invoice_sent_how').fill_sent_how(apps, None)
        self.assertEqual(
            dict(Invoice.objects.values_list('invoice_number', 'sent_how')),
            {'S-1': '', 'OLD-EMAIL': 'email', 'OLD-HAND': 'hand', 'OLD-PAID': 'payment', 'OLD-LATER': 'email'},
        )
