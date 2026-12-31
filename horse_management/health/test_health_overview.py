"""The Health overview: the vet work first, egg counts as one line.

Vet work is the important part of the page: the figures, the Overdue and
Due in the next 30 days lists, and the Vet timeline. Egg counts and
routine worming are routine tracking: one line under Active conditions,
not a headline figure or card. Farrier work has its own page, so it is
one figure that opens that page.
"""

from datetime import timedelta

from django.urls import reverse

from core.dashboard import activity
from core.roles_testutils import make_user_with_access
from core.tests.test_dashboard_attention import DashboardDataTestCase
from health.models import MedicalCondition, VetVisit, WormEggCount
from health.views import health_tab_url


class HealthOverviewTests(DashboardDataTestCase):
    def setUp(self):
        super().setUp()
        self.bella = self.horse('Bella')
        self.otis = self.horse('Otis')
        self.client.force_login(self.admin)

    def page(self):
        return self.client.get(reverse('health_dashboard'))

    def figures(self, response):
        return {m['key']: m for m in response.context['metrics']}

    def test_the_figures_are_vet_farrier_and_conditions_not_egg_counts(self):
        response = self.page()
        self.assertEqual(
            [m['key'] for m in response.context['metrics']],
            ['overdue', 'due_soon', 'farrier', 'conditions'],
        )
        self.assertNotContains(response, 'High Egg Counts')
        self.assertNotContains(response, 'High egg counts')

    def test_an_overdue_vaccination_is_an_alert_figure_and_a_row(self):
        self.vaccination(self.bella, due=-5)
        self.vaccination(self.otis, due=10)
        response = self.page()
        overdue = self.figures(response)['overdue']
        self.assertEqual((overdue['value'], overdue['tone'], overdue['url']), (1, 'alert', '#overdue'))
        # The line under the figure does not say the number again (D2).
        self.assertEqual(overdue['meta'], 'Vaccinations')
        soon = self.figures(response)['due_soon']
        self.assertEqual((soon['value'], soon['tone'], soon['url']), (1, '', '#coming-up'))
        self.assertContains(response, 'id="overdue"')
        self.assertContains(response, 'id="coming-up"')

    def test_with_nothing_due_the_figures_open_the_vet_visits(self):
        response = self.page()
        self.assertEqual(self.figures(response)['overdue']['url'], health_tab_url('vet_visits'))
        self.assertEqual(self.figures(response)['overdue']['tone'], '')
        self.assertContains(response, 'data-testid="health-clear"')
        self.assertNotContains(response, 'id="overdue"')

    def test_each_number_shows_once(self):
        # The count badges on the cards are gone: the figures say how many.
        self.vaccination(self.bella, due=-5)
        response = self.page()
        self.assertNotContains(response, 'badge-danger')
        self.assertNotContains(response, 'badge-info')

    def test_farrier_is_one_figure_that_opens_the_farrier_page(self):
        self.farrier(self.bella, due=-3)
        self.farrier(self.otis, due=5)
        farrier = self.figures(self.page())['farrier']
        self.assertEqual(farrier['value'], 2)
        self.assertEqual(farrier['meta'], '1 overdue')
        self.assertEqual(farrier['tone'], 'alert')
        self.assertEqual(farrier['url'], reverse('farrier_list'))

    def test_active_conditions_are_a_figure_and_a_list(self):
        MedicalCondition.objects.create(horse=self.bella, name='Sweet itch')
        MedicalCondition.objects.create(horse=self.bella, name='Laminitis')
        MedicalCondition.objects.create(horse=self.otis, name='Mud fever', status='resolved')
        response = self.page()
        conditions = self.figures(response)['conditions']
        self.assertEqual((conditions['value'], conditions['meta']), (2, 'On 1 horse'))
        self.assertContains(response, 'Sweet itch')
        self.assertNotContains(response, 'Mud fever')
        self.assertContains(response, f'href="{health_tab_url("conditions")}" class="text-xs link tap-pad">Conditions &rarr;')

    def test_the_vet_timeline_shows_vet_visits_and_vaccinations_only(self):
        VetVisit.objects.create(horse=self.bella, date=self.today - timedelta(days=2), reason='Lame near fore')
        self.vaccination(self.otis, due=360, given_days_ago=4)
        self.farrier(self.bella, due=40, visited_days_ago=1)
        self.worming(self.otis, due=80, dosed_days_ago=1)
        WormEggCount.objects.create(horse=self.otis, date=self.today - timedelta(days=1), count=50)
        response = self.page()
        kinds = {event.kind for day in response.context['days'] for event in day['events']}
        self.assertEqual(kinds, {'vet', 'vaccination'})
        self.assertContains(response, 'Vet timeline')
        self.assertContains(response, 'Vet visit · Lame near fore')
        self.assertContains(response, f'href="{health_tab_url("vet_visits")}" class="text-xs link tap-pad">Vet visits &rarr;')
        self.assertNotContains(response, 'Movements &rarr;')

    def test_an_overdue_vet_follow_up_splits_the_figure(self):
        self.vaccination(self.bella, due=-5)
        VetVisit.objects.create(
            horse=self.otis, date=self.today - timedelta(days=30), reason='Scope',
            follow_up_date=self.today - timedelta(days=2),
        )
        overdue = self.figures(self.page())['overdue']
        self.assertEqual((overdue['value'], overdue['meta']), (2, '1 vaccination, 1 vet'))

    def test_on_a_phone_the_other_figures_are_a_line_under_the_alerts(self):
        self.vaccination(self.bella, due=-5)
        self.vaccination(self.otis, due=10)
        html = self.page().content.decode()
        line = html.index('data-testid="yard-counts"')
        self.assertIn('aria-label="Health in numbers"', html)
        self.assertLess(html.index('class="metric-strip'), line)
        self.assertLess(line, html.index('id="overdue"'))

    def test_an_empty_vet_timeline_says_so(self):
        self.assertContains(self.page(), 'No vet visits or vaccinations yet.')

    def test_egg_counts_are_one_line_under_the_conditions(self):
        WormEggCount.objects.create(horse=self.bella, date=self.today - timedelta(days=5), count=650)
        self.worming(self.otis, due=-2)
        response = self.page()
        self.assertEqual(response.context['worming_horses'], 2)
        self.assertEqual(response.context['worming_after_count'], 1)
        self.assertContains(response, 'data-testid="worming-due"')
        self.assertContains(response, 'Worming due for 2 horses')
        self.assertContains(response, '1 after a high egg count')
        self.assertContains(response, f'{health_tab_url("worming")}')
        # The count itself is on the egg count list, not here.
        self.assertNotContains(response, '650 EPG')

    def test_with_no_worming_due_there_is_no_line(self):
        self.assertNotContains(self.page(), 'data-testid="worming-due"')

    def test_a_role_with_health_view_sees_the_page(self):
        self.vaccination(self.bella, due=-5)
        viewer = make_user_with_access('vet-viewer', health='view')
        self.client.force_login(viewer)
        response = self.page()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.figures(response)['overdue']['value'], 1)
        # No Record for all: the role cannot record health work.
        self.assertNotContains(response, 'data-testid="record-for-all"')


class TimelineKindsTests(DashboardDataTestCase):
    """``activity.recent(kinds=...)`` keeps only those kinds."""

    def test_kinds_keeps_only_those_kinds(self):
        bella = self.horse('Bella')
        VetVisit.objects.create(horse=bella, date=self.today, reason='Check')
        self.farrier(bella, due=40, visited_days_ago=0)
        days = activity.recent(self.admin, today=self.today, sources={'health'}, kinds={'vet'})
        self.assertEqual([event.kind for day in days for event in day['events']], ['vet'])

    def test_no_kinds_keeps_every_kind(self):
        bella = self.horse('Bella')
        VetVisit.objects.create(horse=bella, date=self.today, reason='Check')
        self.farrier(bella, due=40, visited_days_ago=0)
        days = activity.recent(self.admin, today=self.today, sources={'health'})
        self.assertEqual({event.kind for day in days for event in day['events']}, {'vet', 'farrier'})

    def test_the_dashboard_timeline_keeps_its_title_and_link(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('dashboard_activity'))
        self.assertContains(response, '>Timeline</h2>')
        self.assertContains(response, 'Movements &rarr;')
