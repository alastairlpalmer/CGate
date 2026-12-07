"""The health records are on three pages.

Health is the overview only. Vet has the Vet Visits and Vaccinations tabs.
Conditions has the Conditions tab and one "Worming and egg counts" tab,
with a switch between the two lists. In the sidebar, Health is a branch:
Farrier, Feed, Vet and Conditions show below it only when a person opens
it, or when the open page is one of them.
"""

from django.test import TestCase
from django.urls import reverse

from core.roles_testutils import make_admin
from core.templatetags.ui_extras import health_area
from health.views import health_tab_url

VET = reverse('vet_hub')
CONDITIONS = reverse('conditions_hub')
HEALTH = reverse('health_dashboard')


def tab_labels(html):
    if 'aria-label="Health tabs"' not in html:
        return []
    nav = html.split('aria-label="Health tabs"', 1)[1].split('</nav>', 1)[0]
    return [part.split('</button>', 1)[0].strip().split('>')[-1].strip()
            for part in nav.split('<button')[1:]]


class HubPageTests(TestCase):

    def setUp(self):
        self.client.force_login(make_admin('boss'))

    def test_health_is_the_overview_with_no_tabs(self):
        html = self.client.get(HEALTH).content.decode()
        self.assertNotIn('aria-label="Health tabs"', html)
        self.assertIn('<h1', html)
        self.assertIn('Overview of health records', html)

    def test_vet_has_vet_visits_and_vaccinations(self):
        response = self.client.get(VET)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('Vet visits and vaccinations', html)
        self.assertIn(f'hx-get="{VET}?type=vet_visits"', html)
        self.assertIn(f'hx-get="{VET}?type=vaccinations"', html)
        self.assertNotIn('?type=worming"', html)

    def test_conditions_has_conditions_and_one_worming_tab(self):
        html = self.client.get(CONDITIONS).content.decode()
        self.assertIn(f'hx-get="{CONDITIONS}?type=conditions"', html)
        self.assertIn(f'hx-get="{CONDITIONS}?type=worming"', html)
        self.assertIn('Worming and egg counts', html)
        self.assertNotIn(f'hx-push-url="{CONDITIONS}?type=egg_counts"', html)

    def test_the_worming_tab_switches_between_the_two_lists(self):
        for tab, pressed in (('worming', 'Worming'), ('egg_counts', 'Egg counts')):
            with self.subTest(tab=tab):
                html = self.client.get(CONDITIONS, {'type': tab}).content.decode()
                self.assertIn(f'hx-get="{CONDITIONS}?type=worming"', html)
                self.assertIn(f'hx-get="{CONDITIONS}?type=egg_counts"', html)
                switch = html.split('class="segmented', 1)[1].split('</div>', 1)[0]
                self.assertEqual(switch.count('aria-pressed="true"'), 1)
                pressed_button = switch.split('aria-pressed="true"', 1)[1].split('</button>', 1)[0]
                self.assertIn(pressed, pressed_button)
                # The Worming and egg counts tab stays marked for both lists.
                self.assertEqual(html.count('class="hub-tab is-active"'), 1)

    def test_old_addresses_go_to_the_new_page(self):
        cases = {
            'vet_visits': VET, 'vaccinations': VET,
            'conditions': CONDITIONS, 'worming': CONDITIONS, 'egg_counts': CONDITIONS,
        }
        for tab, page in cases.items():
            with self.subTest(tab=tab):
                response = self.client.get(HEALTH, {'type': tab, 'status': 'overdue'})
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(f'{page}?'))
                self.assertIn(f'type={tab}', response.url)
                self.assertIn('status=overdue', response.url)

    def test_a_tab_of_one_page_on_another_page_goes_to_its_page(self):
        response = self.client.get(VET, {'type': 'worming'})
        self.assertRedirects(response, f'{CONDITIONS}?type=worming')

    def test_the_farrier_tab_still_goes_to_the_farrier_page(self):
        response = self.client.get(HEALTH, {'type': 'farrier'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('farrier_list')))

    def test_an_unknown_tab_shows_the_first_tab_of_the_page(self):
        html = self.client.get(VET, {'type': 'nonsense'}).content.decode()
        active = html.split('class="hub-tab is-active"', 1)[1].split('</button>', 1)[0]
        self.assertIn('Vet Visits', active)

    def test_health_tab_url(self):
        self.assertEqual(health_tab_url('overview'), HEALTH)
        self.assertEqual(health_tab_url('vaccinations'), f'{VET}?type=vaccinations')
        self.assertEqual(health_tab_url('egg_counts'), f'{CONDITIONS}?type=egg_counts')


class HealthBranchTests(TestCase):

    def setUp(self):
        self.client.force_login(make_admin('boss'))

    def branch(self, url):
        html = self.client.get(url).content.decode()
        start = html.index('<div class="nav-branch nav-subgroup')
        return html[start:html.index('</div>\n                    </div>', start)]

    def test_closed_on_the_overview(self):
        branch = self.branch(HEALTH)
        head = branch[:branch.index('>')]
        self.assertIn('class="nav-branch nav-subgroup"', head)
        self.assertIn('navGroup(false)', head)
        self.assertIn('aria-expanded="false"', branch)
        self.assertIn('id="nav-sub-health" class="nav-tree" x-show="open" x-collapse style="display: none"', branch)

    def test_open_on_each_page_below_it(self):
        for name in ('vet_hub', 'conditions_hub', 'farrier_list',
                     'vet_visit_list', 'vaccination_list', 'worming_list', 'egg_count_list'):
            with self.subTest(page=name):
                branch = self.branch(reverse(name))
                head = branch[:branch.index('>')]
                self.assertIn('class="nav-branch nav-subgroup is-open"', head)
                self.assertIn('aria-expanded="true"', branch)
                self.assertNotIn('style="display: none"', branch)

    def test_it_has_three_links_and_a_toggle(self):
        # Feed is a Yard link of its own (docs/SECTION_DASHBOARDS_PLAN.md 0.3).
        branch = self.branch(HEALTH)
        self.assertNotIn(f'href="{reverse("feed_dashboard")}"', branch)
        for url in (reverse('farrier_list'), VET, CONDITIONS):
            with self.subTest(url=url):
                self.assertIn(f'href="{url}"', branch)
        self.assertIn('aria-controls="nav-sub-health"', branch)

    def test_conditions_is_marked_on_its_pages(self):
        for name in ('conditions_hub', 'worming_list', 'egg_count_list'):
            with self.subTest(page=name):
                branch = self.branch(reverse(name))
                link = branch.split(f'href="{CONDITIONS}"', 1)[1].split('>', 1)[0]
                self.assertIn('class="nav-link-active"', link)


class HealthAreaFilterTests(TestCase):

    def test_each_path_has_its_area(self):
        cases = {
            '/health/': 'health',
            '/health/breeding/': 'breeding',
            '/health/farrier/': 'farrier',
            '/billing/feed/': 'feed',
            '/health/vet/': 'vet',
            '/health/vet-visits/3/': 'vet',
            '/health/vaccinations/': 'vet',
            '/health/vaccination-types/': 'vet',
            '/health/conditions-and-worming/': 'conditions',
            '/health/conditions/new/': 'conditions',
            '/health/worming/': 'conditions',
            '/health/egg-counts/': 'conditions',
            '/horses/': '',
        }
        for path, area in cases.items():
            with self.subTest(path=path):
                self.assertEqual(health_area(path), area)
