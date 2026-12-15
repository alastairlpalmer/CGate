"""The desktop sidebar (templates/includes/_sidebar.html).

docs/SIDEBAR_AND_NOTIFICATIONS_PLAN.md, WP1: the search moved into the
sidebar, Support and Settings sit above the profile card, and the
collapsed rail no longer puts the logo and the expand button side by side.
"""

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.roles_testutils import make_admin, make_user_with_access


def _sidebar(html):
    start = html.index('<aside class="app-sidebar')
    return html[start:html.index('</aside>', start)]


class SidebarContentTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin('sidebarer', first_name='Anita', last_name='Cruz', email='anita@example.com')

    def setUp(self):
        self.client.force_login(self.user)

    def _get(self, name='horse_list'):
        return self.client.get(reverse(name)).content.decode()

    def test_search_is_in_the_sidebar(self):
        sidebar = _sidebar(self._get())
        self.assertIn('id="side-search-input"', sidebar)
        self.assertIn('id="side-search-results"', sidebar)
        self.assertIn(reverse('quick_find'), sidebar)

    def test_each_search_box_has_its_own_ids(self):
        """Two boxes (sidebar and phone bar), never one id twice."""
        html = self._get()
        for element_id in ('side-search-input', 'side-search-results',
                           'app-search-input', 'app-search-results'):
            with self.subTest(id=element_id):
                self.assertEqual(html.count(f'id="{element_id}"'), 1)

    def test_phone_search_box_is_hidden_on_a_computer(self):
        html = self._get()
        tag = re.search(r'<div data-app-search class="([^"]+)"', html)
        self.assertIsNotNone(tag)
        self.assertIn('lg:hidden', tag.group(1))

    def test_settings_and_support_sit_above_the_profile_card(self):
        sidebar = _sidebar(self._get())
        support = sidebar.index(f'href="{reverse("help_index")}"')
        settings_link = sidebar.index(f'href="{reverse("app_settings")}"')
        card = sidebar.index('sidebar-user-card')
        nav_end = sidebar.index('User footer')
        self.assertLess(nav_end, settings_link)
        self.assertLess(settings_link, support)
        self.assertLess(support, card)

    def test_profile_card_shows_name_and_email(self):
        sidebar = _sidebar(self._get())
        self.assertIn('Anita Cruz', sidebar)
        self.assertIn('anita@example.com', sidebar)

    def test_profile_menu_keeps_sign_out_and_account_security(self):
        sidebar = _sidebar(self._get())
        self.assertIn(f'action="{reverse("logout")}"', sidebar)
        self.assertIn(reverse('account_security'), sidebar)

    def test_settings_marked_active_on_the_settings_page(self):
        sidebar = _sidebar(self._get('app_settings'))
        self.assertRegex(sidebar, r'class="nav-link-active" title="Settings"')


def _nav(html):
    sidebar = _sidebar(html)
    return sidebar[sidebar.index('id="app-sidebar-nav"'):sidebar.index('User footer')]


def _group(nav, key):
    # A group starts with '<div class="nav-group"' or '<div class="nav-group is-open…"';
    # '<div class="nav-group-row"' (a header with a page) is inside it.
    marks = ('<div class="nav-group"', '<div class="nav-group ')
    here = nav.index(f'id="nav-group-{key}"')
    start = max(nav.rfind(m, 0, here) for m in marks)
    ends = [i for i in (nav.find(m, here) for m in marks) if i != -1]
    return nav[start:min(ends) if ends else len(nav)]


class SidebarGroupTests(TestCase):
    """Dashboard on its own, then the Yard, Manage and Office drop-downs.
    Health holds Farrier, Feed and Vet."""

    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin('grouper')

    def setUp(self):
        self.client.force_login(self.user)

    def _nav(self, name='horse_list'):
        return _nav(self.client.get(reverse(name)).content.decode())

    def test_dashboard_then_yard_manage_office(self):
        nav = self._nav()
        order = [nav.index(f'title="{t}"') for t in ('Dashboard', 'Yard', 'Manage', 'Office')]
        self.assertEqual(order, sorted(order))
        self.assertLess(nav.index('class="nav-divider"'), nav.index('title="Yard"'))
        self.assertNotIn('nav-group-label', nav)

    def test_each_group_holds_its_pages(self):
        nav = self._nav()
        groups = {
            'yard': ('horse_list', 'location_list', 'health_dashboard', 'farrier_list', 'feed_dashboard', 'vet_hub',
                     'conditions_hub'),
            'manage': ('breeding_list',),
            'office': ('owner_list', 'invoice_list', 'charge_list'),
        }
        for key, names in groups.items():
            group = _group(nav, key)
            for name in names:
                with self.subTest(group=key, page=name):
                    self.assertIn(f'href="{reverse(name)}"', group)

    def test_farrier_vet_and_conditions_hang_under_health(self):
        yard = _group(self._nav(), 'yard')
        branch = yard[yard.index('<div class="nav-branch nav-subgroup'):yard.index('data-nav="feed"')]
        self.assertTrue(branch.split('<a href="')[1].startswith(reverse('health_dashboard')))
        for name in ('farrier_list', 'vet_hub', 'conditions_hub'):
            with self.subTest(page=name):
                self.assertIn(f'href="{reverse(name)}"', branch)

    def test_feed_is_a_yard_link_after_health_not_under_it(self):
        """Feed is yard stock, not health (docs/SECTION_DASHBOARDS_PLAN.md 0.3)."""
        yard = _group(self._nav(), 'yard')
        health_tree = yard[yard.index('id="nav-sub-health"'):]
        health_tree = health_tree[:health_tree.index('</div>')]
        self.assertNotIn(f'href="{reverse("feed_dashboard")}"', health_tree)
        self.assertLess(yard.index('id="nav-sub-health"'), yard.index(f'href="{reverse("feed_dashboard")}"'))
        # On a Feed page the Health branch stays closed, and Feed is marked.
        nav = self._nav('feed_dashboard')
        self.assertIn('class="nav-branch nav-subgroup"', nav)
        self.assertRegex(nav, rf'href="{reverse("feed_dashboard")}" data-nav="feed"\s+class="nav-link-active"')

    def test_group_of_the_current_page_starts_open_and_marked(self):
        cases = {'horse_list': 'yard', 'farrier_list': 'yard', 'breeding_list': 'manage',
                 'owner_list': 'office', 'invoice_list': 'office'}
        for name, key in cases.items():
            with self.subTest(page=name):
                nav = self._nav(name)
                for other in ('yard', 'manage', 'office'):
                    group = _group(nav, other)
                    head = group[:group.index('>')]
                    if other == key:
                        self.assertIn('is-open has-active', head)
                        self.assertIn('navGroup(true)', head)
                    else:
                        self.assertNotIn('has-active', head)
                        self.assertIn('navGroup(false)', head)

    def test_vet_is_marked_on_vet_visits_and_health_is_not(self):
        nav = self._nav('vet_visit_list')
        self.assertRegex(nav, rf'href="{reverse("vet_hub")}"[^>]*\s+class="nav-link-active"')
        self.assertRegex(nav, rf'href="{reverse("health_dashboard")}" data-nav="health"\s+class="nav-link"')


class SidebarGroupAccessTests(TestCase):

    def test_feed_is_a_plain_yard_link_without_health(self):
        user = make_user_with_access('feedonly2', feed='view')
        self.client.force_login(user)
        nav = _nav(self.client.get(reverse('feed_dashboard')).content.decode())
        self.assertIn('id="nav-group-yard"', nav)
        self.assertIn(f'href="{reverse("feed_dashboard")}"', nav)
        # No Health branch (the group's own row is nav-branch-row).
        self.assertNotRegex(nav, r'nav-branch(?!-row)')
        self.assertNotIn('id="nav-group-manage"', nav)
        self.assertNotIn('id="nav-group-office"', nav)


class SidebarSearchAccessTests(TestCase):

    def test_no_search_box_for_a_role_that_can_search_nothing(self):
        user = make_user_with_access('feedonly', feed='view')
        self.client.force_login(user)
        html = self.client.get(reverse('feed_dashboard')).content.decode()
        self.assertNotIn('side-search-input', html)
        self.assertNotIn('app-search-input', html)


class RailLayoutTests(SimpleTestCase):
    """The collapsed rail is 4rem with a 40px row. The logo (36px) and the
    expand button used to sit side by side there and overlapped."""

    css = (Path(settings.BASE_DIR) / 'static/css/input.css').read_text()
    base = (Path(settings.BASE_DIR) / 'templates/base.html').read_text()

    def _rule(self, selector):
        match = re.search(re.escape(selector) + r'\s*\{([^}]*)\}', self.css)
        self.assertIsNotNone(match, selector)
        return match.group(1)

    def test_expand_button_sits_on_top_of_the_logo(self):
        rule = self._rule('.sidebar-collapsed .sidebar-toggle')
        self.assertIn('position: absolute', rule)
        self.assertIn('opacity: 0', rule)

    def test_expand_button_shows_on_hover_and_keyboard_focus(self):
        self.assertIn('.sidebar-collapsed .sidebar-brand:hover .sidebar-toggle', self.css)
        self.assertIn('.sidebar-collapsed .sidebar-toggle:focus-visible', self.css)

    def test_slash_focuses_the_search_box_that_shows(self):
        self.assertIn("querySelectorAll('[data-search-input]')", self.base)
        self.assertIn('getClientRects().length', self.base)
