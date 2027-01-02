"""Phase 3 of the location mapping plan: the map tab and the Near you card.

The drawing is JavaScript (static/js/location_map.js); these tests cover
the one place map data is shaped (core.dashboard.board.map_locations),
the badges the partial renders, the Map tab and its empty state, the
widget, and the pin.
"""

import json
import re
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from shapely.geometry import Point, shape

from core.boundary_import import clear_geometry_caches
from core.dashboard import board
from core.dashboard_widgets import WIDGETS_BY_KEY, widget_available
from core.models import DashboardPreference, Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from core.services import LocationUsageService

FIXTURES = Path(__file__).resolve().parent / 'fixtures' / 'geo'


def concave_l():
    return json.loads((FIXTURES / 'concave_l.geojson').read_text())['features'][0]['geometry']


def place(location, n):
    owner, _ = Owner.objects.get_or_create(name='Owner')
    rate, _ = RateType.objects.get_or_create(name='Grass', defaults={'daily_rate': Decimal('10')})
    for i in range(n):
        horse = Horse.objects.create(name=f'{location.name} {i}')
        Placement.objects.create(horse=horse, owner=owner, location=location, rate_type=rate, start_date='2026-01-01')


class MapLocationsTests(TestCase):

    def setUp(self):
        # Another test's location can have the same pk and the same
        # empty boundary time: start with no cached polygon.
        clear_geometry_caches()
        self.polygon = Location.objects.create(
            name='L field', site='Somerford', capacity=4, boundary=concave_l(),
            latitude=Decimal('51.5'), longitude=Decimal('-2.1'),
        )
        self.circle = Location.objects.create(
            name='Round pen', site='Somerford', capacity=2,
            latitude=Decimal('51.549'), longitude=Decimal('-2.063'),
        )
        self.nothing = Location.objects.create(name='Barn', site='Somerford', capacity=10)
        self.rested = Location.objects.create(
            name='Rest field', site='Somerford', usage='rested', capacity=6,
            latitude=Decimal('51.55'), longitude=Decimal('-2.06'),
        )
        Location.objects.create(
            name='Gone', site='Somerford', is_archived=True,
            latitude=Decimal('51.55'), longitude=Decimal('-2.06'),
        )
        Location.objects.create(name='Other', site='Colgate', latitude=Decimal('52'), longitude=Decimal('-1'))
        place(self.polygon, 4)
        place(self.circle, 1)

    def test_shapes_circle_polygon_and_skipped(self):
        data = board.map_locations('Somerford')
        by_name = {loc['name']: loc for loc in data['locations']}
        self.assertEqual(set(by_name), {'L field', 'Round pen', 'Barn', 'Rest field'})
        self.assertEqual((data['total'], data['located'], data['unlocated'], data['horses']), (4, 3, 1, 5))

        poly = by_name['L field']
        self.assertEqual(poly['kind'], 'polygon')
        self.assertEqual(poly['boundary'], concave_l())
        self.assertIsNone(poly['radius_m'])
        self.assertEqual(poly['state'], 'over')
        self.assertEqual(poly['colour'], '#C0392B')
        self.assertEqual(set(poly['urls']), {'detail'})   # a badge opens the location, nothing reads a horses URL

        circle = by_name['Round pen']
        self.assertEqual(circle['kind'], 'circle')
        self.assertEqual(circle['anchor'], [51.549, -2.063])
        self.assertEqual(circle['radius_m'], 23)
        self.assertEqual(circle['state'], 'near')
        self.assertIsNone(circle['boundary'])

        barn = by_name['Barn']
        self.assertIsNone(barn['kind'])
        self.assertIsNone(barn['anchor'])

        rested = by_name['Rest field']
        self.assertFalse(rested['holds_horses'])
        self.assertIsNone(rested['capacity'])
        self.assertIsNone(rested['state'])
        self.assertEqual(rested['colour'], '#6E9A8B')

    @override_settings(LOCATION_MAPS_ENABLED=True)
    def test_horses_show_when_the_land_use_still_says_rested(self):
        """A move dated before the day the rest began leaves the land use
        at "Rested". The map must show the horses all the same."""
        today = timezone.localdate()
        Location.objects.filter(pk=self.rested.pk).update(usage='horses')
        self.rested.refresh_from_db()
        LocationUsageService.set_usage(self.rested, usage='rested', change_date=today)
        owner = Owner.objects.get(name='Owner')
        rate = RateType.objects.get(name='Grass')
        for i in range(3):
            Placement.objects.create(
                horse=Horse.objects.create(name=f'Moved {i}'), owner=owner, rate_type=rate,
                location=self.rested, start_date=today - timedelta(days=1),
            )
        self.rested.refresh_from_db()
        self.assertEqual(self.rested.usage, 'rested')

        band = next(b for b in board.sites_overview() if b['name'] == 'Somerford')
        self.assertEqual(band['resting'], 0)
        loc = next(x for x in board.map_locations('Somerford')['locations'] if x['pk'] == self.rested.pk)
        self.assertEqual((loc['count'], loc['capacity'], loc['holds_horses']), (3, 6, True))
        self.assertIsNone(loc['rest_days'])
        self.assertEqual(loc['rest_state'], 'grazing')

        self.client.force_login(make_admin())
        page = self.client.get(reverse('location_list'), {'view': 'map', 'site': 'Somerford'})
        self.assertContains(page, 'aria-label="Rest field: 3 horses of 6. Open the location."')
        detail = self.client.get(
            reverse('location_preview', args=[self.rested.pk]),
            headers={'HX-Request': 'true', 'HX-Target': 'loc-rail-detail'},
        )
        self.assertEqual((detail.context['capacity'], detail.context['rest_days']), (6, None))
        self.assertContains(detail, 'Moved 0')

    def test_polygon_anchor_is_inside_a_concave_shape(self):
        data = board.map_locations('Somerford')
        poly = [loc for loc in data['locations'] if loc['kind'] == 'polygon'][0]
        geom = shape(poly['boundary'])
        lat, lng = poly['anchor']
        self.assertTrue(geom.contains(Point(lng, lat)))
        self.assertFalse(geom.contains(geom.centroid))

    def test_by_site_matches_per_site(self):
        by_site = board.map_locations_by_site()
        self.assertEqual(set(by_site), {'Somerford', 'Colgate'})
        self.assertEqual(by_site['Somerford'], board.map_locations('Somerford'))

    def test_circle_radius_clamps(self):
        self.assertEqual(board.circle_radius_m(None), 25)
        self.assertEqual(board.circle_radius_m(1), 20)
        self.assertEqual(board.circle_radius_m(100), 70)

    def test_capacity_state_matches_the_ring(self):
        self.assertEqual(board.capacity_state(10, 0), 'over')
        self.assertEqual(board.capacity_state(10, -3), 'over')
        self.assertEqual(board.capacity_state(10, 2), 'near')
        self.assertEqual(board.capacity_state(10, 5), 'ok')
        self.assertIsNone(board.capacity_state(None, None))
        self.assertIsNone(board.capacity_state(0, 0))

    def test_unknown_site_is_empty(self):
        data = board.map_locations('Nowhere')
        self.assertEqual((data['total'], data['located']), (0, 0))


class RestTagTests(TestCase):
    """A rested location's badge carries the days it has rested."""

    def test_rested_badge_shows_its_days(self):
        from datetime import timedelta

        from django.template.loader import render_to_string
        from django.utils import timezone

        from core.models import LocationUsagePeriod
        rested = Location.objects.create(
            name='Hill', site='Somerford', usage='rested',
            latitude=Decimal('51.55'), longitude=Decimal('-2.06'),
        )
        LocationUsagePeriod.objects.create(
            location=rested, usage='rested',
            start_date=timezone.localdate() - timedelta(days=140),
            source=LocationUsagePeriod.Source.MANUAL,
        )
        grazed = Location.objects.create(
            name='Grazed', site='Somerford', capacity=4,
            latitude=Decimal('51.551'), longitude=Decimal('-2.061'),
        )
        place(grazed, 1)
        html = render_to_string('partials/location_map.html', {
            'payload': board.map_locations('Somerford'), 'variant': 'compact',
        })
        self.assertEqual(html.count('class="location-map-rest"'), 1)
        self.assertIn('>140d</span>', html)
        self.assertIn('Hill: Rested for 140 days. Open the location.', html)


@override_settings(LOCATION_MAPS_ENABLED=True)
class SiteBoardTests(TestCase):
    """The map is no longer a tab of its own: it is how the Locations tab
    opens, beside a rail of the same site's ground. Old ``?tab=map``
    links redirect onto it."""

    def setUp(self):
        clear_geometry_caches()
        self.user = make_admin()
        self.client.force_login(self.user)
        self.a = Location.objects.create(
            name='Grain store field', site='Somerford', capacity=12,
            latitude=Decimal('51.548'), longitude=Decimal('-2.064'),
        )
        self.b = Location.objects.create(name='Barn', site='Somerford', capacity=4)
        self.c = Location.objects.create(name='Elsewhere', site='Colgate')

    def test_the_locations_tab_opens_on_the_map(self):
        response = self.client.get(reverse('location_list') + '?site=Somerford')
        self.assertEqual(response.context['location_view'], 'map')
        self.assertContains(response, 'data-site-board')
        self.assertContains(response, 'data-testid="location-map"')
        self.assertContains(response, 'is-full')
        self.assertContains(response, f'data-map-badge="{self.a.pk}"')
        self.assertNotContains(response, f'data-map-badge="{self.b.pk}"')   # no point: no badge
        self.assertContains(response, 'data-map-label=')
        self.assertContains(response, 'id="map-data-somerford-full"')
        self.assertContains(response, 'Somerford')
        # Badge is the ring partial at 44 px
        self.assertContains(response, 'width:44px;height:44px')
        # A badge opens the location without JavaScript.
        self.assertContains(response, f'href="{reverse("location_detail", args=[self.a.pk])}" class="location-map-badge"')
        self.assertEqual(response.context['board_payload']['urls']['list'], reverse('location_list'))

    def test_the_page_carries_the_outlines_one_time(self):
        # The phone map and the wide map are both on the page, with the same
        # data. A phone downloaded it two times.
        Location.objects.create(name='L field', site='Somerford', boundary=concave_l(), capacity=3)
        for site in ('Somerford', '_all'):
            with self.subTest(site=site):
                response = self.client.get(reverse('location_list') + f'?view=map&site={site}')
                self.assertContains(response, 'data-testid="location-map"', count=2)
                self.assertContains(response, '"boundary": {', count=1)
                self.assertContains(response, 'type="application/json">{"urls"', count=1)
                # The phone map names the element that has the data.
                phone = re.search(r'data-payload="([^"]+)"', response.content.decode())
                self.assertContains(response, f'<script id="{phone[1]}" type="application/json">', count=1)

    def test_old_map_tab_links_land_on_it(self):
        """Bookmarks and printed links kept their site."""
        response = self.client.get(reverse('location_list') + '?tab=map&site=Somerford')
        self.assertRedirects(
            response, reverse('location_list') + '?site=Somerford&view=map',
        )

    def test_the_cards_are_a_click_away(self):
        response = self.client.get(reverse('location_list') + '?view=cards')
        self.assertEqual(response.context['location_view'], 'cards')
        self.assertNotContains(response, 'data-site-board')
        self.assertContains(response, 'grid grid-cols-1 md:grid-cols-2')

    def test_default_site_follows_the_dashboard_preference(self):
        pref = DashboardPreference.get_for(self.user)
        pref.site = 'Somerford'
        pref.save()
        response = self.client.get(reverse('location_list'))
        self.assertEqual(response.context['board_site'], 'Somerford')

    def test_a_site_with_no_boundaries_says_so_beside_its_list(self):
        response = self.client.get(reverse('location_list') + '?site=Colgate')
        self.assertContains(response, 'has none drawn yet')
        self.assertContains(response, 'tracked by name only')
        self.assertNotContains(response, 'data-testid="location-map"')
        # The rail still lists them: occupancy and rest do not need a map.
        self.assertContains(response, 'Elsewhere')

    def test_the_map_is_absent_with_the_flag_off(self):
        with self.settings(LOCATION_MAPS_ENABLED=False):
            response = self.client.get(reverse('location_list'))
            self.assertNotContains(response, 'data-site-board')
            self.assertNotContains(response, '?view=map')
        self.assertEqual(response.context['location_view'], 'cards')
        self.assertContains(response, 'Grain store field')

    def test_pinned_marker_on_the_badge(self):
        pref = DashboardPreference.get_for(self.user)
        pref.pinned_location = self.a
        pref.save()
        response = self.client.get(reverse('location_list') + '?site=Somerford')
        self.assertContains(response, 'location-map-pin')

    def test_polygon_and_circle_mixed_in_one_view(self):
        Location.objects.create(name='L field', site='Somerford', boundary=concave_l(), capacity=3)
        response = self.client.get(reverse('location_list') + '?site=Somerford')
        payload = json.loads(json.dumps(response.context['board_payload']))
        kinds = sorted(loc['kind'] for loc in payload['locations'] if loc['kind'])
        self.assertEqual(kinds, ['circle', 'polygon'])
        self.assertEqual(payload['located'], 2)

    def test_the_cards_view_uses_the_ring_partial(self):
        response = self.client.get(reverse('location_list') + '?view=cards&site=_all')
        self.assertContains(response, '0 of 12 spaces used')
        self.assertContains(response, 'width:44px;height:44px', count=3)


@override_settings(LOCATION_MAPS_ENABLED=True)
class NearYouCardTests(TestCase):

    def setUp(self):
        clear_geometry_caches()
        self.user = make_admin()
        self.client.force_login(self.user)
        self.a = Location.objects.create(
            name='Grain store field', site='Somerford', capacity=12,
            latitude=Decimal('51.548'), longitude=Decimal('-2.064'),
        )
        self.b = Location.objects.create(name='Barn', site='Somerford')

    def test_widget_is_registered_and_gated_on_the_flag(self):
        self.assertEqual(WIDGETS_BY_KEY['near_you']['feature'], 'locations')
        self.assertTrue(widget_available(WIDGETS_BY_KEY['near_you']))
        with self.settings(LOCATION_MAPS_ENABLED=False):
            self.assertFalse(widget_available(WIDGETS_BY_KEY['near_you']))
            self.assertNotIn('near_you', DashboardPreference.get_for(self.user).visible_keys())
            response = self.client.get(reverse('app_settings'))
            self.assertNotContains(response, 'data-widget-key="near_you"')
        self.assertIn('near_you', DashboardPreference.get_for(self.user).visible_keys())
        response = self.client.get(reverse('app_settings'))
        self.assertContains(response, 'data-widget-key="near_you"')

    def test_card_renders_with_one_compact_map_per_site(self):
        Location.objects.create(name='Far', site='Colgate', latitude=Decimal('52'), longitude=Decimal('-1'))
        response = self.client.get(reverse('dashboard'))
        card = response.context['near_you_card']
        self.assertEqual(card['site_names'], ['Colgate', 'Somerford'])
        # All sites, no horses anywhere: the first site, so the map shows.
        self.assertEqual(card['default_site'], 'Colgate')
        self.assertEqual(card['site_counts'], {'Colgate': 1, 'Somerford': 2})
        self.assertEqual(card['unlocated'], [{'pk': self.b.pk, 'site': 'Somerford'}])
        self.assertIsNone(card['pinned'])
        self.assertContains(response, 'data-testid="near-you-card"')
        self.assertContains(response, 'id="near-you-card-data"')
        self.assertContains(response, 'id="map-data-somerford-compact"')
        self.assertContains(response, 'id="map-data-colgate-compact"')
        self.assertContains(response, 'is-compact', count=2)

    def test_calendar_on_top_map_below_timeline_beside(self):
        response = self.client.get(reverse('dashboard'))
        body = response.content
        self.assertContains(response, 'data-testid="near-you-zone"')
        # Left two thirds: the calendar, then the map under it.
        left = body.index(b'data-testid="main-left"')
        self.assertLess(left, body.index(b'upcoming-title'))
        self.assertLess(body.index(b'upcoming-title'), body.index(b'near-you-title'))
        self.assertIn(b'lg:col-span-2', body[left - 200:left])
        # Right third: the Timeline, pinned to the column so it is as tall
        # as the calendar and the map together.
        timeline = body.index(b'data-testid="timeline-zone"')
        self.assertLess(body.index(b'near-you-title'), timeline)
        self.assertIn(b'lg:col-span-1', body[timeline - 300:timeline])
        self.assertIn(b'lg:absolute lg:inset-0', body[timeline:timeline + 400])
        zone = body[body.index(b'data-testid="near-you-zone"') - 400:body.index(b'data-testid="near-you-zone"')]
        self.assertIn(b'x-show="ready"', zone)       # a hidden card takes no room
        # Both maps carry the Map button that shows the base map under the shapes.
        self.assertContains(response, 'class="location-map-tiles"')
        # The compact map carries the names (the highlighted one shows) and the leader-line layer.
        self.assertContains(response, 'location-map-leaders')
        self.assertContains(response, f'data-map-label="{self.a.pk}"')

    def test_all_sites_still_shows_a_map(self):
        """With "All sites" and no yard default the card shows the site
        with the most horses, so the calendar keeps the map under it."""
        far = Location.objects.create(name='Far', site='Colgate', latitude=Decimal('52'), longitude=Decimal('-1'))
        place(far, 1)
        place(self.a, 3)
        card = self.client.get(reverse('dashboard')).context['near_you_card']
        self.assertEqual(card['default_site'], 'Somerford')
        self.assertTrue(card['shows_without_gps'])
        # A pinned location's site comes before the busiest one.
        pref = DashboardPreference.get_for(self.user)
        pref.pinned_location = far
        pref.save()
        card = self.client.get(reverse('dashboard')).context['near_you_card']
        self.assertEqual(card['default_site'], 'Colgate')
        # A chosen site comes first of all.
        pref.site = 'Somerford'
        pref.save()
        card = self.client.get(reverse('dashboard')).context['near_you_card']
        self.assertEqual(card['default_site'], 'Somerford')

    def test_default_site_and_pin(self):
        pref = DashboardPreference.get_for(self.user)
        pref.site = 'Somerford'
        pref.pinned_location = self.a
        pref.save()
        response = self.client.get(reverse('dashboard'))
        card = response.context['near_you_card']
        self.assertEqual(card['default_site'], 'Somerford')
        self.assertEqual(card['pinned'], {'pk': self.a.pk, 'name': 'Grain store field', 'site': 'Somerford'})

    def test_archived_pin_is_dropped(self):
        pref = DashboardPreference.get_for(self.user)
        pref.pinned_location = self.a
        pref.save()
        self.a.is_archived = True
        self.a.save()
        response = self.client.get(reverse('dashboard'))
        self.assertIsNone(response.context['near_you_card']['pinned'])

    def test_card_hidden_when_switched_off_or_flag_off_or_no_locations_feature(self):
        pref = DashboardPreference.get_for(self.user)
        pref.layout = {'near_you': {'visible': False, 'order': 0}}
        pref.save()
        response = self.client.get(reverse('dashboard'))
        self.assertIsNone(response.context['near_you_card'])
        self.assertNotContains(response, 'near-you-card')
        pref.layout = {}
        pref.save()
        with self.settings(LOCATION_MAPS_ENABLED=False):
            response = self.client.get(reverse('dashboard'))
            self.assertIsNone(response.context['near_you_card'])
        self.client.force_login(make_user_with_access('nolocs', dashboard='full', locations='hidden'))
        response = self.client.get(reverse('dashboard'))
        self.assertIsNone(response.context['near_you_card'])

    def test_no_sites_means_no_card(self):
        Location.objects.all().delete()
        response = self.client.get(reverse('dashboard'))
        self.assertIsNone(response.context['near_you_card'])
