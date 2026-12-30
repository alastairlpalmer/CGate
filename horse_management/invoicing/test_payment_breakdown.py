"""Each payment shows on its own line, with its date and reference, in all
the places where an owner or the yard reads the invoice's totals."""

from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.template.loader import render_to_string
from django.test import TestCase
from django.urls import reverse

from core.models import BusinessSettings, Owner
from core.roles_testutils import make_admin
from invoicing.models import Invoice, Payment
from invoicing.pdf import generate_invoice_pdf_reportlab
from invoicing.services import issue_credit_note


class PaymentBreakdownTests(TestCase):
    def setUp(self):
        self.business = BusinessSettings.get_settings()
        self.admin = make_admin('breakdown')
        self.client.force_login(self.admin)
        self.invoice = Invoice.objects.create(
            owner=Owner.objects.create(name='Debit Owner'), invoice_number='BRK-1',
            period_start=date(2026, 3, 1), period_end=date(2026, 3, 31), due_date=date(2026, 4, 30),
            subtotal=Decimal('900'), total=Decimal('900'), status=Invoice.Status.SENT,
        )

    def _pay(self, day, amount, reference='', method='bank_transfer'):
        return Payment.objects.create(
            invoice=self.invoice, date=day, amount=Decimal(amount), reference=reference, method=method)

    def _pdf_text(self):
        """The text of the totals, as given to ReportLab."""
        from reportlab.platypus import Paragraph, Table
        found = []

        def spy(data, *args, **kwargs):
            found.extend(cell.text if isinstance(cell, Paragraph) else str(cell) for row in data for cell in row)
            return Table(data, *args, **kwargs)

        with patch('reportlab.platypus.Table', side_effect=spy):
            self.assertTrue(generate_invoice_pdf_reportlab(self.invoice).read().startswith(b'%PDF'))
        return '\n'.join(found)

    def _outputs(self):
        return {
            'page': self.client.get(reverse('invoice_detail', args=[self.invoice.pk])).content.decode(),
            'email': render_to_string('notifications/email/invoice.html', {
                'invoice': self.invoice, 'business': self.business}),
            'pay page': render_to_string('payments/_totals.html', {
                'invoice': self.invoice, 'balance_due': self.invoice.balance_due}),
        }

    def test_each_payment_has_a_line_oldest_first(self):
        self._pay(date(2026, 3, 20), '50', 'Vet extras')
        self._pay(date(2026, 3, 1), '300', 'DD March & livery')
        for name, html in self._outputs().items():
            with self.subTest(name):
                first = html.index('Paid 1 Mar 2026 &middot; DD March &amp; livery')
                self.assertLess(first, html.index('Paid 20 Mar 2026 &middot; Vet extras'))
                self.assertIn('Total paid', html.replace('Total Paid', 'Total paid'))
                self.assertIn('£350.00', html)
                self.assertIn('£550.00', html)
        text = self._pdf_text()
        self.assertLess(text.index('Paid 01/03/2026 · DD March'), text.index('Paid 20/03/2026 · Vet extras'))
        self.assertIn('Total Paid:\n-£350.00', text)
        self.assertIn('Balance Due:\n£550.00', text)

    def test_one_payment_has_no_total_line(self):
        self._pay(date(2026, 3, 1), '300')
        for name, html in self._outputs().items():
            with self.subTest(name):
                self.assertIn('Paid 1 Mar 2026 &middot; Bank Transfer', html)
                self.assertNotIn('total paid', html.lower())
        self.assertNotIn('Total Paid', self._pdf_text())

    def test_credit_note_is_not_shown_as_money_paid(self):
        self._pay(date(2026, 3, 1), '300')
        credit = issue_credit_note(self.invoice, Decimal('40'), 'Away', date(2026, 3, 5))
        for name, html in self._outputs().items():
            with self.subTest(name):
                self.assertIn(f'Credit note {credit.credit_note_number} &middot; 5 Mar 2026', html)
                self.assertNotIn('total paid', html.lower())
                self.assertIn('£560.00', html)
        self.assertIn(f'Credit note {credit.credit_note_number} · 05/03/2026', self._pdf_text())

    def test_voided_payment_is_left_out(self):
        self._pay(date(2026, 3, 1), '300', 'Wrong one').void(self.admin, 'Entered twice')
        self.assertEqual(self.invoice.payments_breakdown['payments'], [])
        self.assertNotIn('Wrong one', self._pdf_text())
        self.assertIn('Amount Due:', self._pdf_text())

    def test_online_payment_does_not_show_the_provider_id(self):
        payment = self._pay(date(2026, 3, 1), '300', 'Online pi_123', method='online')
        self.assertEqual(payment.owner_label, 'Paid online')

    def test_other_method_with_no_reference_shows_only_the_date(self):
        self.assertEqual(self._pay(date(2026, 3, 1), '1', method='other').owner_label, '')

    def test_pdf_prints_with_very_many_and_very_long_payments(self):
        for _ in range(90):
            self._pay(date(2026, 3, 1), '1', 'R' * 100)
        self.assertEqual(self._pdf_text().count('Paid 01/03/2026'), 90)
