"""Which owner a Xero contact is (xero_integration/contacts.py)."""

from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.messages import get_messages
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import BillingBusiness, Owner
from core.roles_testutils import make_admin
from invoicing import credit as client_credit
from invoicing.models import ClientCredit, Invoice

from .client import XeroAPIError, XeroClient, XeroTokenExpiredError
from .contacts import pick, same_name
from .credits import sync_client_credits
from .models import XeroConnection, XeroContactMapping

D = Decimal


class NameTests(SimpleTestCase):
    def test_the_same_person(self):
        for other in ('Sam Carter', 'sam  carter', 'Mr Sam Carter', 'Mr. Sam Carter', 'Carter, Mr Sam', 'Carter, Sam'):
            self.assertTrue(same_name('Mr Sam Carter', other), other)

    def test_other_people(self):
        for other in ('Mrs Sam Carter', 'Sam Cartwright', 'Carter', 'Sam Carter Ltd', '', 'Mr'):
            self.assertFalse(same_name('Mr Sam Carter', other), other)

    def test_mr_and_mrs_are_not_guessed(self):
        mr, mrs, plain = ({'ContactID': n, 'Name': n} for n in ('Mr S Carter', 'Mrs S Carter', 'S Carter'))
        self.assertEqual(pick('S Carter', [mr, mrs]), [])
        self.assertEqual(pick('S Carter', [mr, mrs, plain]), [plain])
        self.assertEqual(pick('Mr S Carter', [plain, mrs, mr]), [mr, plain])


class FakeApi:
    """Xero's answers at the level of the web request, for each account."""

    def __init__(self, contacts, invoices=(), broken=None):
        self.contacts, self.invoices, self.broken = contacts, list(invoices), broken or {}

    def __call__(self, client, method, endpoint, params=None, **kwargs):
        tenant, params = client.connection.xero_tenant_id, params or {}
        if (tenant, endpoint) in self.broken:
            raise self.broken[(tenant, endpoint)]
        mine = self.contacts.get(tenant, [])
        if endpoint == 'Contacts':
            if 'where' in params:
                return {'Contacts': [c for c in mine if params['where'] == f'Name=="{c["Name"]}"']}
            text = params['searchTerm'].lower()
            return {'Contacts': [c for c in mine if text in c['Name'].lower()]}
        if endpoint.startswith('Contacts/'):
            return {'Contacts': [c for c in mine if c['ContactID'] == endpoint.split('/')[1]]}
        if endpoint == 'Invoices':
            wanted = params['ContactIDs'].split(',') if 'ContactIDs' in params else None
            return {'Invoices': [i for t, i in self.invoices if t == tenant and (
                wanted is None or i['Contact']['ContactID'] in wanted)]}
        return {}


class Base(TestCase):
    def setUp(self):
        self.client.force_login(make_admin(username='office'))
        self.a = self.connect(XeroConnection.get_connection(), 'A')
        self.owner = Owner.objects.create(name='Mr Sam Carter')
        self.draft = Invoice.objects.create(
            owner=self.owner, invoice_number='INV00069', period_start=date(2026, 8, 1), period_end=date(2026, 10, 16),
            subtotal=D('671'), total=D('671'))
        Invoice.objects.filter(pk=self.draft.pk).update(
            created_at=timezone.make_aware(timezone.datetime(2026, 10, 16, 12)))

    def connect(self, conn, tenant):
        conn.is_active, conn.refresh_token, conn.xero_tenant_id, conn.xero_tenant_name = True, 'r', tenant, f'Org {tenant}'
        conn.connected_at = conn.last_refreshed_at = timezone.now()
        conn.save()
        return conn

    def second(self):
        business = BillingBusiness.objects.create(
            business_name='Vale', bank_details='B', email='v@example.com', invoice_prefix='TRN')
        return self.connect(XeroConnection.for_business(business), 'B')

    def api(self, *args, **kwargs):
        fake = FakeApi(*args, **kwargs)
        patcher = patch.object(XeroClient, '_api_request', lambda client, *a, **k: fake(client, *a, **k))
        patcher.start()
        self.addCleanup(patcher.stop)
        return fake

    def contact(self, name='Sam Carter', contact_id='C-1'):
        return {'ContactID': contact_id, 'Name': name, 'EmailAddress': ''}

    def paid(self, contact_id='C-1', total=671):
        return {'InvoiceID': f'X-{contact_id}', 'InvoiceNumber': 'INV-0512', 'Type': 'ACCREC', 'Status': 'PAID',
                'Total': total, 'Date': '2026-10-09', 'Reference': 'grass rent (re invoice 0072/0001)',
                'Contact': {'ContactID': contact_id, 'Name': 'Sam Carter'},
                'Payments': [{'PaymentID': 'P-1', 'Amount': total, 'Date': '2026-11-25'}]}

    def refresh(self):
        return self.client.post(reverse('credit_refresh', args=[self.owner.pk]))

    def said(self, response):
        return ' '.join(str(m) for m in get_messages(response.wsgi_request))


class ReadTests(Base):
    def test_a_title_does_not_stop_the_payment(self):
        self.api({'A': [self.contact()]}, [('A', self.paid())])
        self.assertIn('Up to date with Xero: Sam Carter (Org A)', self.said(self.refresh()))
        self.draft.refresh_from_db()
        self.assertEqual((self.draft.status, self.draft.balance_due), ('paid', D('0.00')))

    def test_the_nightly_check_finds_them_too(self):
        self.api({'A': [self.contact()]}, [('A', self.paid())])
        sync_client_credits(conn=self.a)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, 'paid')
        self.assertEqual(XeroContactMapping.objects.get().owner, self.owner)

    def test_a_second_contact_that_a_push_made_does_not_hide_the_payment(self):
        XeroContactMapping.objects.create(
            owner=self.owner, xero_contact_id='C-2', xero_contact_name='Mr Sam Carter', xero_tenant_id='A')
        self.api({'A': [self.contact(), self.contact('Mr Sam Carter', 'C-2')]}, [('A', self.paid())])
        self.refresh()
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, 'paid')

    def test_the_first_account_with_a_problem_does_not_stop_the_second(self):
        self.second()
        self.api({'B': [self.contact()]}, [('B', self.paid())],
                 broken={('A', 'Contacts'): XeroTokenExpiredError('expired')})
        said = self.said(self.refresh())
        self.assertIn('Could not read Org A in Xero. Connect it again', said)
        self.assertIn('Sam Carter (Org B)', said)
        self.assertTrue(ClientCredit.objects.get().to_check)

    def test_a_list_that_fails_does_not_hide_the_paid_invoices(self):
        self.api({'A': [self.contact()]}, [('A', self.paid())], broken={('A', 'CreditNotes'): XeroAPIError('bad')})
        self.assertIn('Could not read Org A', self.said(self.refresh()))
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, 'paid')

    def test_staff_choose_a_contact_with_a_different_name(self):
        self.api({'A': [self.contact('Carter Polo Ltd')]}, [('A', self.paid())])
        response = self.refresh()
        url = reverse('credit_xero_contact', args=[self.owner.pk])
        self.assertRedirects(response, url)
        self.assertContains(self.client.get(url), 'Carter Polo Ltd')
        self.client.post(url, {'account': self.a.pk, 'contact': 'C-1'})
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, 'paid')
        self.assertContains(self.client.get(reverse('owner_detail', args=[self.owner.pk])), 'Carter Polo Ltd')

    def test_a_contact_of_another_owner_is_refused(self):
        other = Owner.objects.create(name='Lee Ward')
        XeroContactMapping.objects.create(owner=other, xero_contact_id='C-1', xero_contact_name='L', xero_tenant_id='A')
        self.api({'A': [self.contact('Carter Polo Ltd')]})
        response = self.client.post(
            reverse('credit_xero_contact', args=[self.owner.pk]), {'account': self.a.pk, 'contact': 'C-1'})
        self.assertIn('is linked to Lee Ward', self.said(response))
        self.assertEqual(XeroContactMapping.objects.get().owner, other)

    def test_an_invoice_with_the_same_amount_is_suggested(self):
        Invoice.objects.filter(pk=self.draft.pk).update(created_at=timezone.now())
        self.api({'A': [self.contact()]}, [('A', self.paid())])
        self.refresh()
        page = self.client.get(reverse('owner_detail', args=[self.owner.pk]))
        self.assertContains(page, f'value="{self.draft.pk}" class="form-checkbox rounded" checked')

    def test_a_push_uses_the_contact_without_the_title(self):
        self.api({'A': [self.contact()]})
        self.assertEqual(XeroClient(self.a).find_contact_by_name('Mr Sam Carter')['ContactID'], 'C-1')
        self.assertIsNone(XeroClient(self.a).find_contact_by_name('Mr Sam Carver'))


class HistoryTests(Base):
    """The payment history on the owner's page."""

    def page(self):
        return self.client.get(reverse('owner_detail', args=[self.owner.pk]))

    def old(self, paid=300):
        return {**self.paid(total=paid), 'InvoiceID': 'X-old', 'InvoiceNumber': 'INV-0100', 'Reference': '',
                'Date': '2026-05-01', 'Payments': [{'PaymentID': 'P-0', 'Amount': paid, 'Date': '2026-05-20'}]}

    def rows(self):
        return [(r['amount'], [u.invoice.invoice_number for u in r['uses']]) for r in self.page().context['credit_card']['history']]

    def test_every_payment_is_listed_newest_first(self):
        self.draft.mark_as_paid()
        ClientCredit.objects.create(owner=self.owner, date=date(2026, 9, 1), amount=D('40'), remaining=D('40'))
        self.api({'A': [self.contact()]}, [('A', self.old())])
        self.refresh()
        self.assertEqual(self.rows(), [(D('671.00'), ['INV00069']), (D('40.00'), []), (D('300.00'), [])])
        self.assertContains(self.page(), 'Not on an invoice in EquiTab')

    def test_a_payment_from_before_equitab_is_not_credit(self):
        self.api({'A': [self.contact()]}, [('A', self.old())])
        self.refresh()
        self.refresh()
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.balance_due, D('671.00'))
        self.assertEqual(client_credit.balance(self.owner), D('0.00'))
        self.assertFalse(client_credit.money_received().exists())
        credit = ClientCredit.objects.get()
        self.assertEqual((credit.to_check, credit.history.count()), (False, 1))

    def test_an_invoice_paid_in_parts_shows_each_payment(self):
        parts = [{'PaymentID': 'P-2', 'Amount': 200, 'Date': '2026-05-21'}, {'PaymentID': 'P-1', 'Amount': 100, 'Date': '2026-05-20'},
                 {'PaymentID': 'P-3', 'Amount': 50, 'Date': '2026-05-22', 'Status': 'DELETED'}]
        self.api({'A': [self.contact()]}, [('A', {**self.old(), 'Payments': parts})])
        self.refresh()
        credit = ClientCredit.objects.get()
        made = [(date(2026, 5, 20), D('100')), (date(2026, 5, 21), D('200'))]
        self.assertEqual((credit.amount, credit.payments_made), (D('300'), made))
        self.assertContains(self.page(), 'Paid in 2 payments')
        # Also while staff must check it, and after they set it aside. One
        # that was read before EquiTab kept the parts gets them.
        self.client.post(reverse('credit_bring_back', args=[credit.pk]))
        self.refresh()
        self.assertContains(self.page(), 'Paid in 2 payments')
        self.client.post(reverse('credit_settle', args=[credit.pk]), {'action': 'aside'})
        ClientCredit.objects.update(parts=None)
        self.refresh()
        self.assertEqual(ClientCredit.objects.get().payments_made, made)
        self.assertContains(self.page(), 'Paid in 2 payments')

    def test_staff_can_use_one_and_the_next_read_keeps_that(self):
        self.api({'A': [self.contact()]}, [('A', self.old())])
        self.refresh()
        credit = ClientCredit.objects.get()
        self.client.post(reverse('credit_bring_back', args=[credit.pk]))
        self.refresh()
        self.assertTrue(ClientCredit.objects.get(to_check=True, voided_at=None))

    def test_a_client_with_no_invoice_yet_is_asked_about_when_there_is_one(self):
        self.draft.delete()
        self.api({'A': [self.contact()]}, [('A', self.paid(total=500))])
        self.refresh()
        self.assertFalse(ClientCredit.objects.get().to_check)
        self.assertEqual(len(self.rows()), 1)
        Invoice.objects.create(
            owner=self.owner, invoice_number='INV00070', period_start=date(2026, 9, 1), period_end=date(2026, 9, 30),
            subtotal=D('700'), total=D('700'))
        self.refresh()
        self.assertTrue(ClientCredit.objects.get(voided_at=None).to_check)

    def test_a_payment_removed_in_xero_goes(self):
        self.api({'A': [self.contact()]}, [('A', self.old())])
        self.refresh()
        self.api({'A': [self.contact()]}, [('A', self.old(paid=0))])
        self.refresh()
        self.assertFalse(ClientCredit.objects.exists())
