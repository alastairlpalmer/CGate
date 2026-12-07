"""The Office group of the sidebar (docs/SECTION_DASHBOARDS_PLAN.md 6):
the Office page (once the Finances overview), then Owners, Invoices and
Charges. Charges holds Costs, with a Charges | Costs switch on both pages
(includes/_charges_tabs.html)."""

import re

from django.test import TestCase
from django.urls import reverse

from core.roles_testutils import make_admin, make_user_with_access

OFFICE = reverse('office_dashboard')


def _sidebar(html):
    start = html.index('<aside class="app-sidebar')
    return html[start:html.index('User footer', start)]


def _office(sidebar):
    start = sidebar.index('id="nav-group-office"')
    return sidebar[start:sidebar.index('</nav>', start)]


def _link(sidebar, key):
    return re.search(rf'<a href="([^"]+)" data-nav="{key}"\s+class="([^"]+)"', sidebar)


class OfficeSidebarTests(TestCase):

    def setUp(self):
        self.client.force_login(make_admin('moneyboss'))

    def sidebar(self, name):
        return _sidebar(self.client.get(reverse(name)).content.decode())

    def test_the_header_opens_the_office_page(self):
        sidebar = self.sidebar('horse_list')
        self.assertRegex(sidebar, rf'<a href="{OFFICE}" data-nav="office"\s+class="nav-link" title="Office"')

    def test_the_group_holds_owners_invoices_and_charges(self):
        # And Staff (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1).
        office = _office(self.sidebar('horse_list'))
        self.assertEqual(re.findall(r'data-nav="(\w+)"', office), ['owners', 'invoices', 'charges', 'staff'])
        self.assertEqual(_link(office, 'invoices').group(1), reverse('invoice_list'))
        self.assertEqual(_link(office, 'charges').group(1), reverse('charge_list'))
        self.assertNotIn('title="Finances"', office)

    def test_each_page_marks_its_link(self):
        cases = {
            'office_dashboard': 'office',
            'owner_list': 'owners',
            'invoice_list': 'invoices',
            'aged_debtors': 'invoices',
            'charge_list': 'charges',
            'costs_list': 'charges',
        }
        for name, key in cases.items():
            with self.subTest(page=name):
                sidebar = self.sidebar(name)
                marked = re.findall(r'data-nav="(\w+)"\s+class="nav-link-active"', sidebar)
                self.assertEqual(marked, [key])
                self.assertIn('class="nav-group is-open has-active"', sidebar[sidebar.index('title="Manage"'):])

    def test_the_phone_menu_has_the_same_links(self):
        html = self.client.get(reverse('horse_list')).content.decode()
        sheet = html[html.index('id="more-sheet"'):html.index('<!-- Account -->')]
        office = sheet[sheet.index('data-nav="office"'):]
        self.assertEqual(re.findall(r'data-nav="(\w+)"', office), ['office', 'owners', 'invoices', 'charges', 'staff'])


class OfficeAccessTests(TestCase):

    def test_charges_opens_costs_for_a_role_with_costs_only(self):
        self.client.force_login(make_user_with_access('cst', costs='view'))
        sidebar = _sidebar(self.client.get(reverse('costs_list')).content.decode())
        self.assertEqual(_link(sidebar, 'charges').group(1), reverse('costs_list'))

    def test_without_the_dashboard_the_header_is_a_button(self):
        self.client.force_login(make_user_with_access('inv', invoices='view'))
        sidebar = _sidebar(self.client.get(reverse('invoice_list')).content.decode())
        self.assertNotIn(f'href="{OFFICE}"', sidebar)
        self.assertIn('nav-group-btn" title="Office"', sidebar)
        self.assertIsNotNone(_link(sidebar, 'invoices'))

    def test_no_office_group_without_money_or_owners(self):
        self.client.force_login(make_user_with_access('groom', horses='view'))
        html = self.client.get(reverse('horse_list')).content.decode()
        self.assertNotIn('id="nav-group-office"', html)
        self.assertNotIn('data-nav="invoices"', html)


class ChargesSwitchTests(TestCase):

    def test_charges_and_costs_have_the_switch_with_their_own_marked(self):
        self.client.force_login(make_admin('tabber'))
        for name, label in (('charge_list', 'Charges'), ('costs_list', 'Costs')):
            with self.subTest(page=name):
                html = self.client.get(reverse(name)).content.decode()
                self.assertIn('<nav class="finance-tabs" aria-label="Charges and costs">', html)
                self.assertRegex(html, rf'class="tab-underline-active[^"]*" aria-current="page">{label}</a>')

    def test_one_choice_is_no_switch(self):
        self.client.force_login(make_user_with_access('chg', charges='view'))
        self.assertNotContains(self.client.get(reverse('charge_list')), 'class="finance-tabs"')

    def test_the_invoice_pages_have_no_tab_bar(self):
        self.client.force_login(make_admin('inv2'))
        for name in ('invoice_list', 'aged_debtors', 'reconciliation'):
            with self.subTest(page=name):
                self.assertNotContains(self.client.get(reverse(name)), 'class="finance-tabs"')

    def test_invoices_reaches_aged_debtors(self):
        self.client.force_login(make_admin('chaser'))
        self.assertContains(self.client.get(reverse('invoice_list')), f'href="{reverse("aged_debtors")}"')
