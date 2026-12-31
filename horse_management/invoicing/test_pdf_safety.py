"""Free text with markup-like characters must not break the PDF, and an
invoice whose PDF cannot be built must not be emailed or marked sent."""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core import mail
from django.test import TestCase
from django.utils import timezone
from reportlab.platypus import Paragraph

from billing.models import ExtraCharge
from core.models import BusinessSettings, Horse, Location, Owner, Placement, RateType
from invoicing.pdf import generate_invoice_pdf, generate_owner_statement_pdf
from invoicing.services import InvoiceService, StatementService
from notifications.emails import send_invoice_email, send_owner_statement


class PdfEscapingTests(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create(
            name="Smith & Sons <Livery>", email="s@example.com",
            address="1 High St\n<b>Unclosed",
        )
        loc = Location.objects.create(site="S", name="F")
        rate = RateType.objects.create(name="R", daily_rate=Decimal("5.00"))
        horse = Horse.objects.create(name="Ghost <3")
        end = timezone.localdate().replace(day=1) - timedelta(days=1)
        start = end.replace(day=1)
        Placement.objects.create(
            horse=horse, owner=self.owner, location=loc, rate_type=rate,
            start_date=start - timedelta(days=10),
        )
        ExtraCharge.objects.create(
            horse=horse, owner=self.owner, charge_type="vet",
            description="Vet <font> visit & follow-up", date=start,
            amount=Decimal("40.00"), split_by_ownership=False,
        )
        self.invoice = InvoiceService.create_invoice(self.owner, start, end)
        self.invoice.notes = "Pay by <b>Friday & thanks"
        self.invoice.save(update_fields=["notes"])

    def test_invoice_pdf_renders(self):
        pdf = generate_invoice_pdf(self.invoice)
        self.assertTrue(pdf.read().startswith(b"%PDF"))

    def test_the_yards_own_details_print_as_typed(self):
        business = BusinessSettings.get_settings()
        for field in ("business_name", "address", "phone", "vat_registration", "bank_details"):
            setattr(business, field, f"<b>{field} & Co")
        business.save()
        self.invoice.invoice_number = "A<b>&1"
        with patch("reportlab.platypus.Paragraph", wraps=Paragraph) as paragraph:
            self.assertTrue(generate_invoice_pdf(self.invoice).read().startswith(b"%PDF"))
        printed = "".join(call.args[0] for call in paragraph.call_args_list)
        self.assertNotIn("<b>vat_registration", printed)
        self.assertIn("VAT Reg: &lt;b&gt;vat_registration &amp; Co", printed)
        self.assertIn("Invoice No: A&lt;b&gt;&amp;1", printed)

    def test_statement_pdf_renders(self):
        statement = StatementService.build_owner_statement(self.owner)
        pdf = generate_owner_statement_pdf(self.owner, statement)
        self.assertTrue(pdf.read().startswith(b"%PDF"))

    def test_statement_pdf_survives_markup_in_the_bank_details(self):
        # The invoice PDF escapes this field; the statement PDF did not, so
        # an unclosed tag 500'd the page and sent the statement email with
        # no PDF attached while still reporting success.
        business = BusinessSettings.get_settings()
        business.bank_details = "Lloyds <b>Bank\nSmith & Sons\nSort 30-00-00"
        business.save()
        statement = StatementService.build_owner_statement(self.owner)
        pdf = generate_owner_statement_pdf(self.owner, statement)
        self.assertTrue(pdf.read().startswith(b"%PDF"))

    def test_statement_email_keeps_its_pdf_when_bank_details_carry_markup(self):
        business = BusinessSettings.get_settings()
        business.bank_details = "Lloyds <b>Bank\nSmith & Sons"
        business.save()
        self.assertTrue(send_owner_statement(self.owner))
        self.assertEqual(len(mail.outbox[0].attachments), 1)

    def test_email_is_not_sent_when_pdf_fails(self):
        with patch("invoicing.pdf.generate_invoice_pdf", side_effect=RuntimeError("boom")):
            self.assertFalse(send_invoice_email(self.invoice))
        self.assertEqual(len(mail.outbox), 0)

    def test_email_carries_the_pdf(self):
        self.assertTrue(send_invoice_email(self.invoice))
        self.assertEqual(len(mail.outbox[0].attachments), 1)
