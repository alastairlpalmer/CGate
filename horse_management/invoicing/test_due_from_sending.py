"""The days to pay start on the day the invoice is sent (ALP, 30 December
2026). They started at the end of the period, so an invoice sent late was
overdue at once."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from unittest import mock
from zoneinfo import ZoneInfo

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from core.models import Owner
from core.roles_testutils import make_admin
from invoicing.models import Invoice, Payment
from invoicing.tasks import claim_invoice_for_sending, send_invoice_email_task

SENT_ON = date(2026, 12, 30)


class DueFromSendingTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        self.owner = Owner.objects.create(name='Alice', email='a@example.com')
        self.invoice = Invoice.objects.create(
            owner=self.owner, invoice_number='INV1', subtotal=Decimal('100'), total=Decimal('100'),
            period_start=date(2026, 6, 1), period_end=date(2026, 6, 30), payment_terms_days=14,
        )
        clock = mock.patch(
            'django.utils.timezone.now',
            return_value=datetime(2026, 12, 30, 12, 0, tzinfo=ZoneInfo('Europe/London')),
        )
        clock.start()
        self.addCleanup(clock.stop)

    def saved(self):
        return Invoice.objects.get(pk=self.invoice.pk)

    def choose_date(self, chosen):
        Invoice.objects.filter(pk=self.invoice.pk).update(due_date=chosen)
        self.invoice.refresh_from_db()

    def edit(self, **changes):
        data = {'status': 'draft', 'customer_reference': '', 'payment_terms_days': '14', 'due_date': '', 'notes': ''}
        response = self.client.post(reverse('invoice_update', args=[self.invoice.pk]), {**data, **changes})
        self.assertEqual(response.status_code, 302)
        return self.saved()

    def test_the_email_and_the_invoice_have_the_new_date(self):
        self.client.post(reverse('invoice_send', args=[self.invoice.pk]))
        invoice = self.saved()
        self.assertEqual(invoice.status, Invoice.Status.SENT)
        self.assertEqual(invoice.due_date, SENT_ON + timedelta(days=14))
        self.assertFalse(invoice.is_overdue)
        html = mail.outbox[0].body + ''.join(str(part[0]) for part in mail.outbox[0].alternatives)
        self.assertIn('13 January 2027', html)

    def test_the_pdf_of_a_draft_has_the_date_as_if_sent_now(self):
        self.assertEqual(self.invoice.due_date_if_sent_today(), date(2027, 1, 13))

    def test_a_date_that_a_person_chose_stays(self):
        self.choose_date(date(2027, 3, 1))
        self.client.post(reverse('invoice_send', args=[self.invoice.pk]))
        self.assertEqual(self.saved().due_date, date(2027, 3, 1))

    def test_a_second_send_keeps_the_first_date(self):
        self.invoice.mark_as_sent()
        self.choose_date(date(2026, 7, 14))  # as an invoice sent in June, before this rule
        self.invoice.mark_as_sent()
        self.assertEqual(self.saved().due_date, date(2026, 7, 14))

    def test_a_send_that_fails_leaves_the_draft_as_it_was(self):
        claim_invoice_for_sending(self.invoice.pk)
        with mock.patch('notifications.emails.send_invoice_email', return_value=False):
            self.assertEqual(send_invoice_email_task(self.invoice.pk), 'failed')
        self.assertTrue(self.saved().due_from_sending)

    def test_a_part_payment_on_a_draft_starts_the_days(self):
        Payment.objects.create(invoice=self.invoice, date=SENT_ON, amount=Decimal('10'))
        self.invoice.refresh_payment_status()
        self.assertEqual(self.saved().due_date, date(2027, 1, 13))

    def test_set_to_sent_by_hand(self):
        self.assertEqual(self.edit(status='sent').due_date, date(2027, 1, 13))

    def test_set_to_sent_by_hand_with_a_date(self):
        self.assertEqual(self.edit(status='sent', due_date='2027-02-01').due_date, date(2027, 2, 1))

    def test_a_change_of_the_days_keeps_the_rule(self):
        invoice = self.edit(payment_terms_days='7')
        self.assertTrue(invoice.due_from_sending)
        invoice.mark_as_sent()
        self.assertEqual(self.saved().due_date, date(2027, 1, 6))

    def test_the_edit_form_shows_no_date_on_a_draft(self):
        url = reverse('invoice_update', args=[self.invoice.pk])
        response = self.client.get(url)
        self.assertIsNone(response.context['form']['due_date'].value())
        self.assertContains(response, 'Leave this empty')
        self.choose_date(date(2027, 3, 1))
        response = self.client.get(url)
        self.assertEqual(response.context['form']['due_date'].value(), date(2027, 3, 1))
        self.assertNotContains(response, 'Leave this empty')

    def test_the_words_on_the_screens(self):
        self.assertEqual(self.invoice.due_label, '14 days after sending')
        self.invoice.payment_terms_days, self.invoice.due_date = 0, date(2026, 6, 30)
        self.assertEqual(self.invoice.due_label, 'on the day you send it')
        self.assertContains(self.client.get(reverse('invoice_list')), '14 days after sending')
        # Nobody owes it yet, but it waits for a long time.
        self.assertFalse(self.saved().is_overdue)
        self.assertTrue(self.saved().draft_due_passed)
        self.assertContains(self.client.get(reverse('invoice_detail', args=[self.invoice.pk])), 'Not sent · late')
