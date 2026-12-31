"""All health records are on one page, /health/, with a tab for each kind
(docs/HEALTH_ONE_PAGE_PLAN.md): Overview, Vet visits, Vaccinations, Farrier,
Worming (with a switch to the egg counts) and Conditions. The old addresses
of the lists open their tab.
"""

import re

from django.test import TestCase
from django.urls import reverse

from core.roles_testutils import make_admin, make_user_with_access
from health.views import HEALTH_TABS, health_tab_url

HEALTH = reverse('health_dashboard')
FARRIER = reverse('farrier_list')
TABS = ['Overview', 'Vet visits', 'Vaccinations', 'Farrier', 'Worming', 'Conditions']


def tab_bar(html):
    """[(label, address, is open)] of the tab bar."""
    nav = html.split('class="hub-tabs"', 1)[1].split('</nav>', 1)[0]
    return [(label, href, 'aria-current="page"' in rest)
            for href, rest, label in re.findall(r'<a href="([^"]+)" class="hub-tab([^>]*)>([^<]+)</a>', nav)]


class HealthPageTests(TestCase):

    def setUp(self):
        self.client.force_login(make_admin('boss'))

    def html(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)
        return response.content.decode()

    def test_each_tab_shows_the_same_bar_with_itself_open(self):
        cases = {
            health_tab_url('overview'): 'Overview', health_tab_url('vet_visits'): 'Vet visits',
            health_tab_url('vaccinations'): 'Vaccinations', health_tab_url('worming'): 'Worming',
            health_tab_url('egg_counts'): 'Worming', health_tab_url('conditions'): 'Conditions',
            FARRIER: 'Farrier', reverse('provider_visit_list'): 'Farrier', reverse('farrier_job_list'): 'Farrier',
        }
        for url, open_tab in cases.items():
            with self.subTest(url=url):
                html = self.html(url)
                bar = tab_bar(html)
                self.assertEqual([label for label, _href, _on in bar], TABS)
                self.assertEqual([label for label, _href, on in bar if on], [open_tab])
                self.assertIn('<h1 class="page-title page-title-list">Health</h1>', html)

    def test_each_link_of_the_bar_opens_a_page(self):
        for label, href, _on in tab_bar(self.html(HEALTH)):
            with self.subTest(tab=label):
                self.assertIn((label, href, True), tab_bar(self.html(href)))

    def test_each_tab_has_one_add_button_for_its_records(self):
        cases = {'vet_visits': 'vet_visit_create', 'vaccinations': 'vaccination_create',
                 'worming': 'worming_create', 'egg_counts': 'egg_count_create',
                 'conditions': 'condition_create', 'farrier': 'farrier_create'}
        for tab, form in cases.items():
            with self.subTest(tab=tab):
                header = self.html(health_tab_url(tab)).split('class="page-header ', 1)[1].split('class="hub-tabs"', 1)[0]
                self.assertEqual(header.count('btn-primary'), 1)
                self.assertIn(f'href="{reverse(form)}"', header)

    def test_the_worming_tab_switches_between_the_two_lists(self):
        for tab, name in (('worming', 'Worming'), ('egg_counts', 'Egg counts')):
            with self.subTest(tab=tab):
                switch = self.html(health_tab_url(tab)).split('aria-label="Worming and egg counts"', 1)[1].split('</div>', 1)[0]
                self.assertIn(f'href="{HEALTH}?type=worming"', switch)
                self.assertIn(f'href="{HEALTH}?type=egg_counts"', switch)
                self.assertEqual(re.findall(r'aria-current="page">([^<]+)<', switch), [name])

    def test_old_addresses_open_the_tab_with_their_filters(self):
        cases = {
            '/health/vet/': 'vet_visits', '/health/vet/?type=vaccinations': 'vaccinations',
            '/health/conditions-and-worming/': 'conditions',
            '/health/conditions-and-worming/?type=egg_counts': 'egg_counts',
            reverse('vet_visit_list'): 'vet_visits', reverse('vaccination_list'): 'vaccinations',
            reverse('worming_list'): 'worming', reverse('egg_count_list'): 'egg_counts',
            reverse('condition_list'): 'conditions',
        }
        for old, tab in cases.items():
            with self.subTest(old=old):
                response = self.client.get(f"{old}{'&' if '?' in old else '?'}status=overdue&horse=7")
                self.assertEqual(response.status_code, 302)
                url, _, query = response.url.partition('?')
                self.assertEqual(url, HEALTH)
                self.assertEqual(sorted(query.split('&')), ['horse=7', 'status=overdue', f'type={tab}'])

    def test_the_farrier_type_goes_to_the_farrier_address(self):
        response = self.client.get(HEALTH, {'type': 'farrier'})
        self.assertRedirects(response, FARRIER)

    def test_an_unknown_tab_shows_the_overview(self):
        bar = tab_bar(self.html(f'{HEALTH}?type=nonsense'))
        self.assertEqual([label for label, _href, on in bar if on], ['Overview'])

    def test_health_tab_url(self):
        self.assertEqual(health_tab_url('overview'), HEALTH)
        self.assertEqual(health_tab_url('vaccinations'), f'{HEALTH}?type=vaccinations')
        self.assertEqual(health_tab_url('farrier'), FARRIER)


class HealthPageAccessTests(TestCase):

    def test_view_only_has_the_tabs_and_no_add_button(self):
        self.client.force_login(make_user_with_access('looker', health='view'))
        for tab in HEALTH_TABS:
            with self.subTest(tab=tab):
                html = self.client.get(health_tab_url(tab)).content.decode()
                self.assertEqual(len(tab_bar(html)), 6)
                header = html.split('class="page-header ', 1)[1].split('class="hub-tabs"', 1)[0]
                self.assertNotIn('btn-primary', header)

    def test_the_old_addresses_need_health_access(self):
        self.client.force_login(make_user_with_access('feeder', feed='view'))
        for url in ('/health/vet/', reverse('vaccination_list')):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertFalse(getattr(response, 'url', '').startswith(HEALTH))
                self.assertNotEqual(response.status_code, 200)
