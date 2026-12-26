"""The app bar: one search and one Add, on every page.

It is rendered outside #main-content so a boosted navigation never swaps
it — that is what keeps it in place as you move between areas.
"""

import re

from datetime import timedelta

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access

PAGES = ('dashboard', 'horse_list', 'location_list', 'owner_list')


class AppBarPlacementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin('barman')

    def setUp(self):
        self.client.force_login(self.user)

    def test_every_area_carries_the_same_bar(self):
        for name in PAGES:
            with self.subTest(page=name):
                body = self.client.get(reverse(name)).content.decode()
                self.assertIn('id="app-search-results"', body)
                self.assertIn('aria-label="Add"', body)

    def test_the_bar_sits_outside_the_swapped_region(self):
        """hx-boost swaps #main-content. Anything inside it would be
        rebuilt on every navigation, losing a half-typed search."""
        body = self.client.get(reverse('horse_list')).content.decode()
        bar = body.index('id="app-search-results"')
        main = body.index('id="main-content"')
        self.assertLess(bar, main, 'the app bar must precede #main-content')

    def test_search_works_for_a_role_that_cannot_see_the_dashboard(self):
        """The search was the dashboard's, and kept its gate when it moved.
        A role with the dashboard hidden saw a box that did nothing."""
        user = make_user_with_access('nodash', horses='view', locations='view')
        self.client.force_login(user)
        body = self.client.get(reverse('horse_list')).content.decode()
        self.assertIn('id="app-search-results"', body)

        response = self.client.get(reverse('quick_find'), {'q': 'ali'})
        self.assertEqual(response.status_code, 200)

    def test_no_search_box_when_no_searchable_area_is_visible(self):
        user = make_user_with_access('feedonly', dashboard='full', feed='view')
        self.client.force_login(user)
        body = self.client.get(reverse('dashboard')).content.decode()
        self.assertNotIn('id="app-search-results"', body)

    def test_search_still_needs_a_login(self):
        self.client.logout()
        response = self.client.get(reverse('quick_find'), {'q': 'ali'})
        self.assertEqual(response.status_code, 302)

    def test_anonymous_visitors_get_no_bar(self):
        self.client.logout()
        body = self.client.get(reverse('login')).content.decode()
        self.assertNotIn('id="app-search-results"', body)


class AddMenuTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin('adder')

    def setUp(self):
        self.client.force_login(self.user)

    def _menu(self):
        """The Add menu of the sidebar: [(address, label)], in its order."""
        body = self.client.get(reverse('dashboard')).content.decode()
        if 'class="side-add-menu"' not in body:
            return []
        menu = body[body.index('class="side-add-menu"'):]
        menu = menu[:menu.index('</div>')]
        self.assertEqual(menu.count('app-bar-add-hint'), menu.count('role="menuitem"'))
        return re.findall(r'<a href="([^"]+)".*?<span class="block">([^<]+)</span>', menu, re.S)

    def test_the_six_items_in_their_order(self):
        """The yard owner's own list (December 2026)."""
        self.assertEqual(self._menu(), [
            (reverse('horse_create'), 'Add horse'),
            (reverse('horse_new_arrival'), 'Add arrival'),
            (reverse('vet_visit_create'), 'Log vet visit'),
            (reverse('condition_create'), 'Note condition'),
            (reverse('charge_create'), 'Add charge'),
            (reverse('training_activity_create'), 'Add training activity'),
        ])

    def test_each_item_opens_its_form_in_the_sheet(self):
        for url, label in self._menu():
            with self.subTest(label=label):
                response = self.client.get(url, headers={'HX-Request': 'true', 'HX-Target': 'popup-body'})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, '<form')

    def test_each_entry_needs_full_access_to_its_area(self):
        for area, labels in (
            ('horses', ['Add horse', 'Add arrival']),
            ('health', ['Log vet visit', 'Note condition']),
            ('charges', ['Add charge']),
            ('charge_requests', ['Request charge']),
            ('training', ['Add training activity']),
        ):
            with self.subTest(area=area):
                self.client.force_login(make_user_with_access(f'only_{area}', dashboard='full', **{area: 'full'}))
                self.assertEqual([label for _, label in self._menu()], labels)

    def test_no_add_button_without_any_create_rights(self):
        user = make_user_with_access('readonly', dashboard='full', horses='view', owners='full', locations='full')
        self.client.force_login(user)
        body = self.client.get(reverse('dashboard')).content.decode()
        self.assertEqual(self._menu(), [])
        self.assertNotIn('aria-label="Add"', body)

    def test_horses_and_owners_pages_have_their_own_add_button(self):
        """A person who wants a new horse or owner looks on that page
        first (December 2026)."""
        body = self.client.get(reverse('horse_list')).content.decode()
        block = body[body.index('data-testid="horse-add"'):]
        block = block[:block.index('</div>\n    </div>')]
        for name in ('horse_new_arrival', 'horse_create', 'placement_create'):
            with self.subTest(link=name):
                self.assertIn(f'hx-get="{reverse(name)}"', block)
        body = self.client.get(reverse('owner_list')).content.decode()
        tag = re.search(r'<a [^>]*data-testid="owner-add"', body, re.S).group(0)
        self.assertIn(f'hx-get="{reverse("owner_create")}"', tag)

    def test_page_add_buttons_need_full_access(self):
        user = make_user_with_access('looker2', horses='view', owners='view')
        self.client.force_login(user)
        self.assertNotIn('data-testid="horse-add"', self.client.get(reverse('horse_list')).content.decode())
        self.assertNotIn('data-testid="owner-add"', self.client.get(reverse('owner_list')).content.decode())

    def test_locations_page_adds_a_location_and_a_barn(self):
        """They are not in the Add menu, so each view of the page has them."""
        for view in ('map', 'cards', 'usage'):
            with self.subTest(view=view):
                body = self.client.get(reverse('location_list'), {'view': view}).content.decode()
                block = body[body.index('data-testid="location-add"'):]
                block = block[:block.index('</div>')]
                self.assertIn(f'hx-get="{reverse("location_create")}"', block)
                self.assertIn(f'hx-get="{reverse("barn_create")}"', block)

    @override_settings(BARNS_ENABLED=False)
    def test_locations_page_has_no_barn_when_barns_are_off(self):
        body = self.client.get(reverse('location_list')).content.decode()
        tag = re.search(r'<a [^>]*data-testid="location-add"', body, re.S).group(0)
        self.assertIn(f'hx-get="{reverse("location_create")}"', tag)
        self.assertNotIn(reverse('barn_create'), body)

    def test_locations_add_button_needs_full_access(self):
        self.client.force_login(make_user_with_access('looker3', locations='view'))
        self.assertNotIn('data-testid="location-add"', self.client.get(reverse('location_list')).content.decode())


class AppBarSearchTests(TestCase):
    """One search, across everything, gated per area."""

    @classmethod
    def setUpTestData(cls):
        cls.rate = RateType.objects.create(name='Full', daily_rate=10)
        cls.owner = Owner.objects.create(name='Alice Appleby')
        cls.field = Location.objects.create(name='Top Field', site='Colgate')
        cls.horse = Horse.objects.create(name='ALIHUNTER')
        Placement.objects.create(
            horse=cls.horse, owner=cls.owner, location=cls.field,
            rate_type=cls.rate, start_date=timezone.localdate() - timedelta(days=5),
        )

    def _find(self, user, q):
        self.client.force_login(user)
        response = self.client.get(reverse('quick_find'), {'q': q})
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def test_reaches_all_three_kinds_of_record(self):
        admin = make_admin('finder')
        self.assertIn('ALIHUNTER', self._find(admin, 'alihunter'))
        self.assertIn('Alice Appleby', self._find(admin, 'appleby'))
        self.assertIn('Top Field', self._find(admin, 'top'))

    def test_still_tolerates_a_typo(self):
        """The database answers first now; difflib must still catch what
        it cannot."""
        admin = make_admin('typist')
        self.assertIn('ALIHUNTER', self._find(admin, 'alihnter'))

    def test_a_hidden_area_never_appears_in_results(self):
        user = make_user_with_access(
            'norows', dashboard='full', horses='full',
        )
        body = self._find(user, 'a')
        self.assertNotIn('Alice Appleby', body)
        self.assertNotIn('Top Field', body)

    def test_a_group_sql_can_answer_skips_the_fuzzy_scan(self):
        """The scan is the slow path, and it is per group: horses here are
        answered by SQL, so no horse name should reach difflib. Owners and
        locations have no match for this query, so they still scan — that
        is the fallback doing its job."""
        from unittest.mock import patch
        admin = make_admin('quick')
        self.client.force_login(admin)
        with patch(
            'core.views.dashboard.is_fuzzy_match', return_value=False,
        ) as fuzzy:
            response = self.client.get(reverse('quick_find'), {'q': 'alihunter'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('ALIHUNTER', response.content.decode())
        scanned = [call.args[1] for call in fuzzy.call_args_list]
        self.assertNotIn('ALIHUNTER', scanned)
        self.assertIn('Alice Appleby', scanned)

    def test_results_link_through_to_each_filtered_list(self):
        """One box has to cover "take me there" and "show me all of them"
        — the page-level search boxes are gone."""
        admin = make_admin('through')
        body = self._find(admin, 'al')
        self.assertIn(f"{reverse('horse_list')}?search=al", body)
        self.assertIn(f"{reverse('owner_list')}?search=al", body)
        self.assertIn('See all horses matching', body)
        # "al" is in no location name, so that group is absent — a query
        # that is gets its link too.
        self.assertIn(
            f"{reverse('location_list')}?search=top", self._find(admin, 'top'),
        )

    def test_the_see_all_link_actually_filters_that_list(self):
        admin = make_admin('followthrough')
        self.client.force_login(admin)
        response = self.client.get(reverse('horse_list'), {'search': 'alihunter'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [h.name for h in response.context['horses']], ['ALIHUNTER'],
        )

    def test_a_hidden_area_gets_no_see_all_link(self):
        user = make_user_with_access('nolinks', dashboard='full', horses='full')
        body = self._find(user, 'a')
        self.assertNotIn('See all owners matching', body)
        self.assertNotIn('See all locations matching', body)

    def test_a_query_nothing_contains_falls_back_to_the_scan(self):
        from unittest.mock import patch
        admin = make_admin('slow')
        self.client.force_login(admin)
        with patch(
            'core.views.dashboard.is_fuzzy_match', return_value=False,
        ) as fuzzy:
            self.client.get(reverse('quick_find'), {'q': 'zzzqqq'})
        self.assertTrue(fuzzy.called)
