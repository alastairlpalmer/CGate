"""Generate monthly: the month just ended by default, and no future month
(pre-launch review)."""

from datetime import date
from decimal import Decimal
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.models import Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin
from invoicing.forms import MonthlyInvoiceForm
from invoicing.models import Invoice


@mock.patch('django.utils.timezone.localdate', return_value=date(2026, 1, 15))
class MonthlyInvoiceFormTests(SimpleTestCase):
    def test_the_default_is_the_month_just_ended(self, _today):
        form = MonthlyInvoiceForm()
        self.assertEqual((form.fields['year'].initial, form.fields['month'].initial), (2025, 12))

    def test_a_future_month_is_refused(self, _today):
        self.assertFalse(MonthlyInvoiceForm({'year': 2026, 'month': 2}).is_valid())
        self.assertFalse(MonthlyInvoiceForm({'year': 2027, 'month': 1}).is_valid())

    def test_this_month_and_earlier_are_accepted(self, _today):
        self.assertTrue(MonthlyInvoiceForm({'year': 2026, 'month': 1}).is_valid())
        self.assertTrue(MonthlyInvoiceForm({'year': 2025, 'month': 6}).is_valid())


class GenerateMessageTests(TestCase):
    """What the page says after Generate Monthly: the invoices are drafts,
    and what to do next."""

    def setUp(self):
        self.client.force_login(make_admin())
        self.owner = Owner.objects.create(name='Alice', email='a@example.com')

    def give_a_horse(self):
        Placement.objects.create(
            horse=Horse.objects.create(name='Ghost'), owner=self.owner,
            location=Location.objects.create(site='Colgate', name='Top'),
            rate_type=RateType.objects.create(name='Grass', daily_rate=Decimal('5.00')),
            start_date=date(2026, 1, 1),
        )

    def generate(self, year=2026, month=5):
        return self.client.post(reverse('invoice_generate'), {'year': year, 'month': month}, follow=True)

    def said(self, response):
        return [(m.level_tag, m.message) for m in response.context['messages']]

    def test_the_drafts_and_the_next_step(self):
        self.give_a_horse()
        self.assertEqual(
            self.said(self.generate()),
            [('success', 'Made 1 draft invoice for May 2026. Check it, then send.')],
        )

    def test_a_second_run_says_that_nothing_is_new(self):
        self.give_a_horse()
        self.generate()
        self.assertEqual(
            self.said(self.generate()), [('info', 'No new invoices for May 2026. Already invoiced: Alice.')],
        )

    def test_a_month_with_nothing_to_bill(self):
        level, message = self.said(self.generate())[0]
        self.assertEqual(level, 'info')
        self.assertIn('No invoices for May 2026', message)

    def test_an_error_shows_on_the_page(self):
        self.assertContains(self.generate(year=2099), 'That month has not started yet.')
        self.assertContains(self.generate(year=1999), 'Year: ')


class SendWithNoEmailTests(TestCase):
    def test_the_message_names_the_owner_and_the_next_step(self):
        self.client.force_login(make_admin())
        invoice = Invoice.objects.create(
            owner=Owner.objects.create(name='Nigel'), invoice_number='X1', total=Decimal('10'), subtotal=Decimal('10'),
            period_start=date(2026, 5, 1), period_end=date(2026, 5, 31),
        )
        response = self.client.post(reverse('invoice_send', args=[invoice.pk]), follow=True)
        self.assertContains(response, 'Not sent. Nigel has no email address.')
