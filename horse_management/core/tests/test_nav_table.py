"""The one table of nav links (core/nav.py, docs/SECTION_DASHBOARDS_PLAN.md 0.1).

The sidebar, the phone's tab bar and More sheet, and the browser's syncNav
read it, so they cannot disagree about which page is active.
"""

import json
import re

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core import nav
from core.roles_testutils import make_admin


class ActiveKeyTests(SimpleTestCase):

    def test_each_address_has_its_link(self):
        cases = {
            '/': 'dashboard',
            '/horses/': 'horses',
            '/horses/12/': 'horses',
            '/locations/': 'locations',
            '/placements/3/edit/': 'locations',
            '/health/': 'health',
            '/health/injuries/4/': 'health',
            '/health/farrier/': 'farrier',
            '/health/farrier-visits/9/': 'farrier',
            '/health/vet-visits/3/': 'vet',
            '/health/vaccinations/': 'vet',
            '/health/worming/': 'conditions',
            '/health/egg-counts/new/': 'conditions',
            '/health/breeding/': 'breeding',
            '/billing/feed/': 'feed',
            '/billing/feed-stock/add/': 'feed',
            '/training/': 'training',
            '/owners/5/': 'owners',
            # The old group pages only redirect (docs/SECTION_DASHBOARDS_PLAN.md 11).
            '/yard/': '',
            '/office/': '',
            '/manage/': '',
            '/finances/': '',
            '/invoicing/': 'invoices',
            '/invoicing/debtors/': 'invoices',
            '/billing/charges/': 'charges',
            '/billing/costs/': 'charges',
            '/billing/providers/': 'charges',
            '/settings/': 'settings',
            '/help/': 'support',
            '/accounts/security/': 'account',
            '/documents/1/': '',
            '/c-vet/': '',
        }
        for path, key in cases.items():
            with self.subTest(path=path):
                self.assertEqual(nav.active_key(path), key)

    def test_a_help_page_is_support_not_the_page_it_is_about(self):
        # The old checks asked "is '/horses/' in the address?", which is
        # true for /help/horses/ too.
        for slug in ('horses', 'locations', 'owners', 'training'):
            with self.subTest(slug=slug):
                self.assertEqual(nav.active_key(f'/help/{slug}/'), 'support')

    def test_the_dashboard_is_the_root_only(self):
        self.assertEqual(nav.active_key('/'), 'dashboard')
        self.assertEqual(nav.active_key('/nowhere/'), '')

    def test_sections(self):
        self.assertEqual(nav.section_of('/health/farrier/'), 'yard')
        self.assertEqual(nav.section_of('/billing/feed/'), 'yard')
        self.assertEqual(nav.section_of('/health/breeding/'), 'manage')
        self.assertEqual(nav.section_of('/billing/charges/'), 'office')
        self.assertEqual(nav.section_of('/help/horses/'), '')

    def test_every_key_is_one_link(self):
        keys = [key for key, _section, _prefixes in nav.NAV_LINKS]
        self.assertEqual(len(keys), len(set(keys)))


class PageTests(TestCase):

    def setUp(self):
        self.client.force_login(make_admin('navboss'))

    def html(self, path):
        return self.client.get(path).content.decode()

    def test_the_page_carries_the_table_for_the_browser(self):
        html = self.html(reverse('horse_list'))
        found = re.search(r'<script id="nav-table" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(found)
        self.assertEqual(json.loads(found.group(1)), nav.table())

    def test_a_help_page_marks_support_and_nothing_else(self):
        html = self.html('/help/horses/')
        sidebar = html[html.index('<aside class="app-sidebar'):html.index('</aside>')]
        marked = re.findall(r'data-nav="(\w+)"\s+class="nav-link-active"', sidebar)
        self.assertEqual(marked, ['support'])
        sheet = html[html.index('id="more-sheet"'):]
        self.assertEqual(re.findall(r'data-nav="(\w+)" class="sheet-nav-item-active"', sheet), ['support'])
        bar = html[html.index('id="mobile-tab-bar"'):html.index('id="more-sheet"')]
        self.assertNotIn('tab-bar-item active', bar)

    def test_every_nav_link_names_its_key(self):
        html = self.html(reverse('horse_list'))
        sidebar = html[html.index('<aside class="app-sidebar'):html.index('</aside>')]
        keys = set(re.findall(r'data-nav="(\w+)"', sidebar))
        self.assertEqual(
            # The group names (Yard, Manage, Office) have no key: each opens
            # its first page, and syncNav marks that page
            # (docs/SECTION_DASHBOARDS_PLAN.md 11).
            keys, {'dashboard', 'horses', 'locations', 'health', 'farrier', 'vet', 'conditions',
                   'feed', 'breeding', 'owners', 'invoices', 'charges', 'staff', 'settings',
                   'support'}
            | ({'training'} if 'data-nav="training"' in sidebar else set()))
        self.assertNotIn('data-nav-match', html)
        self.assertNotIn('data-nav-skip', html)
