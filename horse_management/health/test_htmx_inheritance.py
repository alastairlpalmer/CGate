"""Regression tests: health dashboard htmx controls must override the
boosted <body>'s inherited hx-select="#main-content".

The tab buttons, per-tab filter forms, Clear buttons and pagination all
target #health-table-area, and the view answers those htmx requests with
a bare partial that contains no #main-content — with the inherited
hx-select the swap selected nothing and blanked the table area (same
class of bug as the create-invoice blank page).
"""

from django.test import TestCase
from django.urls import reverse

from core.roles_testutils import make_admin

HTMX_HEADERS = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'health-table-area'}

TABS = ['vaccinations', 'worming', 'egg_counts', 'conditions', 'vet_visits']


class HealthDashboardHtmxInheritanceTests(TestCase):

    def setUp(self):
        self.client.force_login(make_admin())

    def test_tab_buttons_disinherit_hx_select(self):
        # The Vet and Conditions pages each have two tabs. The overview
        # (Health) has only one, so it shows no tab bar.
        for name in ('vet_hub', 'conditions_hub'):
            with self.subTest(page=name):
                content = self.client.get(reverse(name)).content.decode()
                self.assertGreaterEqual(
                    content.count('hx-target="#health-table-area" hx-select="unset"'), 2,
                )

    def test_htmx_tab_request_returns_partial_not_full_page(self):
        for tab in TABS:
            with self.subTest(tab=tab):
                response = self.client.get(
                    reverse('health_dashboard'), {'type': tab}, **HTMX_HEADERS
                )
                content = response.content.decode()
                self.assertNotIn('id="main-content"', content)
                self.assertNotIn('<html', content)

    def test_partial_filter_controls_disinherit_hx_select(self):
        """The filter form and Clear button arrive inside the swapped
        partial itself, so they too must carry the override."""
        for tab in TABS:
            with self.subTest(tab=tab):
                response = self.client.get(
                    reverse('health_dashboard'), {'type': tab}, **HTMX_HEADERS
                )
                content = response.content.decode()
                self.assertGreaterEqual(
                    content.count(
                        'hx-target="#health-table-area" hx-select="unset"'
                    ),
                    2,
                    f'{tab} partial is missing hx-select="unset" overrides',
                )

    def test_farrier_page_filters_disinherit_hx_select(self):
        # Farrier records moved from a Health tab to the Farrier page;
        # its filter form and Clear button swap the same table area.
        response = self.client.get(
            reverse('farrier_list'), {'status': 'due'},
            HTTP_HX_REQUEST='true', HTTP_HX_TARGET='health-table-area',
        )
        content = response.content.decode()
        self.assertNotIn('<html', content)
        self.assertGreaterEqual(content.count('hx-target="#health-table-area" hx-select="unset"'), 2)
