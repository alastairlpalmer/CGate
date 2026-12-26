"""The dashboard's top figures and its Timeline, per role.

An administrator sees every figure and every kind on the Timeline. A
role sees only the figures and Timeline kinds of the areas it can view.
"""

from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.dashboard import activity, metrics
from core.models import Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from health.models import FarrierVisit
from invoicing.models import Invoice


class YardTestCase(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.admin = make_admin(username='metrics-admin')
        self.rate = RateType.objects.create(name='Grass', daily_rate=5)
        self.jo = Owner.objects.create(name='Jo')
        self.sam = Owner.objects.create(name='Sam')
        Owner.objects.create(name='Former')
        self.top = Location.objects.create(name='Top', site='Colgate', capacity=2)
        self.low = Location.objects.create(name='Low', site='Somerford', capacity=4)
        Location.objects.create(name='Rest', site='Somerford', usage=Location.Usage.RESTED)
        self.place('A', self.top, self.jo)
        self.place('B', self.top, self.jo)
        self.place('C', self.top, self.sam)
        self.horse_d = self.place('D', self.low, self.sam)

    def place(self, name, location, owner):
        horse = Horse.objects.create(name=name)
        Placement.objects.create(
            horse=horse, owner=owner, location=location, rate_type=self.rate,
            start_date=self.today - timedelta(days=3),
        )
        return horse


class MetricsTests(YardTestCase):
    def tiles(self, user, **kwargs):
        return {t['key']: t for t in metrics.build(user, today=self.today, **kwargs)}

    def test_an_administrator_sees_every_figure(self):
        Invoice.objects.create(
            owner=self.jo, invoice_number='INV1',
            period_start=self.today - timedelta(days=60), period_end=self.today - timedelta(days=31),
            subtotal=Decimal('120'), total=Decimal('120'),
            status=Invoice.Status.SENT, due_date=self.today - timedelta(days=1),
        )
        tiles = self.tiles(self.admin, needs_action=3, overdue=1)
        self.assertEqual(list(tiles), ['horses', 'owners', 'ground', 'action', 'outstanding'])
        self.assertEqual(tiles['horses']['value'], 4)
        self.assertEqual(tiles['horses']['meta'], 'Colgate 3 · Somerford 1')
        self.assertEqual(tiles['owners']['value'], 2)
        self.assertEqual(tiles['owners']['meta'], 'With a horse here · 3 in total')
        self.assertEqual(tiles['ground']['label'], 'Free spaces')
        self.assertEqual(tiles['ground']['value'], 3)
        self.assertEqual(tiles['ground']['meta'], 'Of 6 spaces · 1 location over the limit')
        self.assertEqual(tiles['ground']['tone'], 'alert')
        self.assertEqual(tiles['action']['label'], 'Needs action')
        self.assertEqual(tiles['action']['meta'], '1 overdue')
        self.assertEqual(tiles['action']['value'], 3)
        self.assertEqual(tiles['outstanding']['value'], '£120.00')
        self.assertEqual(tiles['outstanding']['label'], 'Owed to you')
        self.assertEqual(tiles['outstanding']['meta'], '£120.00 overdue · 1 unpaid invoice')
        self.assertEqual(tiles['outstanding']['url'], reverse('owner_list') + '?show=owed')

    def test_a_role_sees_only_its_areas(self):
        groom = make_user_with_access(username='groom', dashboard='full', horses='view', health='full')
        self.assertEqual(list(self.tiles(groom)), ['horses', 'action'])
        office = make_user_with_access(username='office', dashboard='full', owners='view', invoices='view')
        self.assertEqual(list(self.tiles(office)), ['owners', 'action', 'outstanding'])

    def test_a_chosen_site_does_not_narrow_the_figures(self):
        def figures(url):
            return {t['key']: (t['value'], t['meta']) for t in self.client.get(url).context['metrics']}

        self.client.force_login(self.admin)
        whole = figures(reverse('dashboard'))
        self.assertEqual(whole['horses'], (4, 'Colgate 3 · Somerford 1'))
        # The job is at Colgate: Top has 3 horses and room for 2.
        self.assertEqual(whole['action'][0], 1)
        response = self.client.get(reverse('dashboard') + '?site=Somerford')
        self.assertEqual(response.context['summary']['things'], 0)
        self.assertEqual(figures(reverse('dashboard')), whole)
        self.assertContains(response, 'Calendar and Timeline: Somerford')

    def test_the_horses_line_names_the_largest_sites(self):
        for number in range(3):
            self.place(f'N{number}', Location.objects.create(name='F', site=f'Site {number}'), self.jo)
        self.assertEqual(
            self.tiles(self.admin)['horses']['meta'],
            'Colgate 3 · Site 0 1 · Site 1 1 · 2 more sites 2')

    def test_horses_in_a_location_with_no_limit_are_named(self):
        # It read "0/3" with three horses on the site: they stood in a
        # field with no capacity, beside an empty one with room for 3.
        Location.objects.create(name='Caravan Field', site="Alicky's", capacity=3)
        field = Location.objects.create(name='The Caravan Field', site="Alicky's")
        self.place('E', field, self.jo)
        tile = self.tiles(self.admin)['ground']
        self.assertEqual(tile['value'], 6)
        self.assertEqual(tile['meta'], 'Of 9 spaces · 1 location over the limit · The Caravan Field has no limit set')

    def test_horses_on_rested_ground_take_its_spaces(self):
        field = Location.objects.create(
            name='Long', site='North', capacity=3, usage=Location.Usage.RESTED)
        self.assertEqual(self.tiles(self.admin)['ground']['value'], 3)
        self.place('E', field, self.jo)
        self.assertEqual(self.tiles(self.admin)['ground']['value'], 5)

    def test_a_yard_with_no_limits_has_no_number(self):
        Location.objects.update(capacity=None)
        tile = self.tiles(self.admin)['ground']
        self.assertEqual((tile['value'], tile['meta']), ('–', '2 locations have no limit set'))

    def test_the_strip_is_on_the_dashboard_across_the_top(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('dashboard'))
        body = response.content
        self.assertContains(response, 'data-testid="metrics-zone"')
        self.assertContains(response, 'data-metric="horses"')
        self.assertLess(body.index(b'data-testid="metrics-zone"'), body.index(b'data-testid="main-grid"'))


class CapacitySplitTests(YardTestCase):
    def test_with_barns_the_line_splits_fields_and_stables(self):
        barn = Location.objects.create(
            name='Yard Barn', site='Colgate', location_type='barn', layout='row', capacity=6)
        self.place('E', barn, self.jo)
        with self.settings(BARNS_ENABLED=True):
            tile = {t['key']: t for t in metrics.build(self.admin, today=self.today)}['ground']
        self.assertEqual(tile['value'], 8)
        self.assertEqual(tile['meta'], 'Fields 3 of 6 · Stables 5 of 6 · 1 location over the limit')

    def test_without_barns_the_line_gives_all_the_spaces(self):
        with self.settings(BARNS_ENABLED=False):
            tile = {t['key']: t for t in metrics.build(self.admin, today=self.today)}['ground']
        self.assertEqual(tile['meta'], 'Of 6 spaces · 1 location over the limit')


class TimelineTests(YardTestCase):
    def setUp(self):
        super().setUp()
        FarrierVisit.objects.create(
            horse=self.horse_d, date=self.today - timedelta(days=1),
            next_due_date=self.today + timedelta(days=40), cost=Decimal('60'),
        )

    def groups(self, user):
        days = activity.recent(user, today=self.today)
        return [g['key'] for g in activity.groups(days)]

    def test_an_administrator_gets_every_group(self):
        self.assertEqual(self.groups(self.admin), ['yard', 'health'])

    def test_a_role_gets_only_its_groups(self):
        groom = make_user_with_access(username='groom2', dashboard='full', horses='view')
        self.assertEqual(self.groups(groom), ['yard'])
        vet = make_user_with_access(username='vet', dashboard='full', health='view')
        self.assertEqual(self.groups(vet), ['health'])

    def test_the_card_is_called_timeline_and_has_a_filter(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('dashboard_activity'))
        self.assertContains(response, '>Timeline</h2>')
        self.assertNotContains(response, 'What changed')
        # The filter is the funnel menu, listing only this viewer's kinds.
        self.assertContains(response, 'data-testid="timeline-filter"')
        self.assertContains(response, 'aria-label="Filter the timeline"')
        self.assertContains(response, 'role="menuitem" class="more-menu-item" data-group="health"')
        self.assertContains(response, 'role="menuitem" class="more-menu-item" data-group="yard"')
        self.assertNotContains(response, 'data-group="money"')

    def test_the_loader_replaces_itself(self):
        # Kept as the Timeline's parent (innerHTML), the loader's
        # hx-target="this" was taken by each link in the Timeline: a tap on
        # a horse loaded the horse's page inside the Timeline box
        # (e2e/tests/timeline_links.js taps them).
        self.client.force_login(self.admin)
        body = self.client.get(reverse('dashboard')).content.decode()
        start = body.index('data-testid="timeline-loader"')
        tag = body[body.rindex('<', 0, start):body.index('>', start)]
        self.assertIn(f'hx-get="{reverse("dashboard_activity")}"', tag)
        self.assertIn('hx-swap="outerHTML"', tag)
        # No other element in the zone loads into itself.
        zone = body[body.index('data-testid="timeline-zone"'):start]
        self.assertNotIn('hx-target', zone)

    def test_one_group_shows_no_filter(self):
        groom = make_user_with_access(username='groom3', dashboard='full', horses='view')
        self.client.force_login(groom)
        response = self.client.get(reverse('dashboard_activity'))
        self.assertContains(response, '>Timeline</h2>')
        self.assertNotContains(response, 'timeline-filter')
