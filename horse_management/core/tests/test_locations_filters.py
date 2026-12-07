"""The Locations page filters and top bar (docs/LOCATIONS_FILTERS_PLAN.md).

Covered here:
  - the old addresses (?tab=usage, ?tab=map) go to the three views
  - the site choice: All sites, each site, No site; the one-site page
  - All sites in each view: the map payload, the rail's parts, the cards
    and Usage
  - where the map of All sites opens (start_site)
  - the Fields | Barns | All filter: its counts, and no filter without barns
  - fields before barns, and the barn row ("Barn · 6 of 8 stables")
  - core.stables.barn_stable_use and core.dashboard.board.all_sites_payload
"""

from datetime import timedelta

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.dashboard import board
from core.models import Horse, Location, Owner, Placement, RateType, Stable, StableStay
from core.roles_testutils import make_admin
from core.stables import add_gap, add_stables, barn_stable_use
from core.views.locations import LocationListView

BARN = Location.LocationType.BARN
ALL = LocationListView.SITE_ALL
NONE = LocationListView.SITE_NONE
LAST_SITE = LocationListView.SESSION_LAST_SITE


def square(west, south, side=0.004):
    return {
        'type': 'Polygon',
        'coordinates': [[
            [west, south], [west + side, south],
            [west + side, south + side], [west, south + side], [west, south],
        ]],
    }


class FiltersFixture(TestCase):
    """Two sites far apart, a barn on one, and a field with no site.

    Somerford: Long Meadow (2 horses, mapped), Church Field (mapped),
    Main Barn (1 horse, 3 stables, 1 out of use, a gap; not mapped).
    Colgate: Top Field (1 horse, mapped).
    No site: Spare Paddock.
    """

    @classmethod
    def setUpTestData(cls):
        cls.admin = make_admin()
        owner = Owner.objects.create(name='Jo Bloggs')
        rate = RateType.objects.create(name='Grass', daily_rate=5)
        today = timezone.localdate()
        cls.meadow = Location.objects.create(
            name='Long Meadow', site='Somerford', capacity=6, boundary=square(-2.10, 51.50))
        cls.church = Location.objects.create(
            name='Church Field', site='Somerford', capacity=6, boundary=square(-2.11, 51.50))
        cls.barn = Location.objects.create(name='Main Barn', site='Somerford', location_type=BARN)
        add_stables(cls.barn, 3)
        add_gap(cls.barn, 'Tack room')
        Stable.objects.filter(location=cls.barn, label='3').update(in_use=False)
        cls.top = Location.objects.create(
            name='Top Field', site='Colgate', capacity=6, boundary=square(-2.30, 51.61))
        cls.spare = Location.objects.create(name='Spare Paddock', site='', capacity=4)

        def place(location, name):
            horse = Horse.objects.create(name=name)
            Placement.objects.create(
                horse=horse, owner=owner, location=location, rate_type=rate,
                start_date=today - timedelta(days=10),
            )
            return horse

        place(cls.meadow, 'Flora')
        place(cls.meadow, 'Marram')
        place(cls.top, 'Bramble')
        boxed = place(cls.barn, 'Pip')
        StableStay.objects.create(
            horse=boxed, stable=Stable.objects.get(location=cls.barn, label='1'), start_date=today)
        cls.url = reverse('location_list')

    def setUp(self):
        self.client.force_login(self.admin)

    def get(self, **params):
        return self.client.get(self.url, params)


@override_settings(LOCATION_MAPS_ENABLED=True)
class OldAddressTests(FiltersFixture):
    def test_the_usage_tab_is_the_usage_view_now(self):
        response = self.get(tab='usage', site='Colgate')
        self.assertEqual(response.status_code, 302)
        self.assertIn('view=usage', response['Location'])
        self.assertIn('site=Colgate', response['Location'])

    def test_the_map_tab_is_the_map_view_now(self):
        response = self.get(tab='map')
        self.assertEqual(response.status_code, 302)
        self.assertIn('view=map', response['Location'])

    def test_the_locations_tab_opens_the_page(self):
        self.assertEqual(self.get(tab='locations').status_code, 200)


@override_settings(LOCATION_MAPS_ENABLED=True)
class SiteChoiceTests(FiltersFixture):
    def test_the_menu_is_all_sites_then_each_site_then_no_site(self):
        rows = self.get(site='Somerford').context['site_rows']
        self.assertEqual([r['name'] for r in rows], ['All sites', 'Colgate', 'Somerford', 'No site'])
        self.assertEqual([r['value'] for r in rows], [ALL, 'Colgate', 'Somerford', NONE])
        self.assertEqual([r['is_current'] for r in rows], [False, False, True, False])

    def test_each_row_counts_fields_barns_and_what_is_on_the_map(self):
        rows = {r['value']: r for r in self.get().context['site_rows']}
        somerford = rows['Somerford']
        self.assertEqual((somerford['fields'], somerford['barns'], somerford['located']), (2, 1, 2))
        self.assertEqual(somerford['horses'], 3)
        everything = rows[ALL]
        self.assertEqual((everything['fields'], everything['barns'], everything['total']), (4, 1, 5))
        self.assertEqual(everything['horses'], 4)
        self.assertEqual((rows[NONE]['fields'], rows[NONE]['located']), (1, 0))

    def test_the_menu_says_what_each_site_holds(self):
        body = self.get(site='Somerford').content.decode()
        self.assertIn('2 fields &middot; 1 barn &middot; 2 on the map', body)
        self.assertIn('1 field &middot; 1 on the map', body)

    def test_all_sites_is_saved_like_a_site(self):
        self.get(site=ALL)
        self.assertEqual(self.get().context['site_choice'], ALL)
        self.assertEqual(self.get().context['site_label'], 'All sites')

    def test_no_site_shows_the_locations_with_no_site(self):
        response = self.get(view='cards', site=NONE)
        self.assertEqual(response.context['site_label'], 'No site')
        names = [loc.name for _site, locs, _n in response.context['grouped_locations'] for loc in locs]
        self.assertEqual(names, ['Spare Paddock'])
        self.assertContains(response, '<h2 class="group-fold-title">No site</h2>', html=False)

    def test_no_site_on_the_map_says_there_is_no_map(self):
        response = self.get(view='map', site=NONE)
        self.assertEqual(response.context['board_site'], '')
        self.assertEqual(response.context['board_payload']['located'], 0)

    def test_without_a_field_with_no_site_there_is_no_such_choice(self):
        Location.objects.filter(pk=self.spare.pk).update(site='Colgate')
        values = [r['value'] for r in self.get().context['site_rows']]
        self.assertNotIn(NONE, values)

    def test_one_site_has_no_menu_and_no_all(self):
        Location.objects.exclude(site='Somerford').update(site='Somerford')
        response = self.get()
        self.assertEqual([r['value'] for r in response.context['site_rows']], ['Somerford'])
        body = response.content.decode()
        self.assertIn('data-testid="site-name"', body)
        self.assertNotIn('data-testid="site-button"', body)

    def test_a_single_site_choice_is_remembered_as_the_last_site(self):
        self.get(site='Colgate')
        self.assertEqual(self.client.session[LAST_SITE], 'Colgate')
        self.get(site=ALL)
        self.assertEqual(self.client.session[LAST_SITE], 'Colgate')
        self.get(site=NONE)
        self.assertEqual(self.client.session[LAST_SITE], 'Colgate')

    @override_settings(LOCATION_MAPS_ENABLED=False)
    def test_with_maps_off_the_menu_links_stay_off_the_map(self):
        body = self.get().content.decode()
        self.assertNotIn('?view=map', body)
        self.assertIn('?view=cards&amp;site=Colgate', body)
        self.assertNotIn('on the map', body.split('id="loc-site-dd"', 1)[1].split('</div>', 1)[0])


@override_settings(LOCATION_MAPS_ENABLED=True)
class AllSitesMapTests(FiltersFixture):
    def test_the_payload_holds_every_site(self):
        payload = self.get(view='map', site=ALL).context['board_payload']
        self.assertEqual(payload['site'], ALL)
        self.assertEqual(payload['total'], 5)
        self.assertEqual(payload['horses'], 4)
        self.assertEqual([s['name'] for s in payload['sites']], ['Colgate', 'Somerford', ''])
        self.assertEqual({loc['site'] for loc in payload['locations']}, {'Colgate', 'Somerford', ''})

    def test_the_rail_has_a_part_for_each_site(self):
        response = self.get(view='map', site=ALL)
        parts = response.context['board_parts']
        self.assertEqual([p['label'] for p in parts], ['Colgate', 'Somerford', 'No site'])
        self.assertEqual([p['horses'] for p in parts], [1, 3, 0])
        body = response.content.decode()
        self.assertEqual(body.count('class="loc-part-head"'), 3)
        self.assertEqual(body.count('data-site-part'), 3)

    def test_one_site_has_one_part_and_no_heading(self):
        response = self.get(view='map', site='Somerford')
        self.assertEqual(len(response.context['board_parts']), 1)
        self.assertNotIn('class="loc-part-head"', response.content.decode())

    def test_the_map_opens_on_the_last_site_looked_at(self):
        self.get(site='Somerford')
        payload = self.get(view='map', site=ALL).context['board_payload']
        self.assertEqual(payload['start_site'], 'Somerford')

    def test_with_no_last_site_it_opens_on_the_default(self):
        # The first site with a map, by name.
        payload = self.get(view='map', site=ALL).context['board_payload']
        self.assertEqual(payload['start_site'], 'Colgate')

    def test_a_last_site_with_no_map_gives_way_to_a_mapped_one(self):
        Location.objects.filter(site='Colgate').update(boundary=None)
        self.get(site='Colgate')
        payload = self.get(view='map', site=ALL).context['board_payload']
        self.assertEqual(payload['start_site'], 'Somerford')

    def test_a_location_of_any_site_can_open(self):
        response = self.get(view='map', site=ALL, open=self.top.pk)
        self.assertEqual(response.context['board_open'], self.top.pk)

    def test_the_map_names_the_site_in_view(self):
        body = self.get(view='map', site=ALL).content.decode()
        self.assertIn('class="location-map-site"', body)
        self.assertNotIn('class="location-map-site"', self.get(view='map', site='Somerford').content.decode())

    def test_a_phone_row_names_its_site(self):
        body = self.get(view='map', site=ALL).content.decode()
        sheet = body.split('data-loc-sheet', 1)[1]
        row = sheet.split(f'data-pk="{self.top.pk}"', 1)[1].split('</button>', 1)[0]
        self.assertIn('Colgate', row)


@override_settings(LOCATION_MAPS_ENABLED=True)
class AllSitesCardsAndUsageTests(FiltersFixture):
    def test_the_cards_show_every_site_then_no_site(self):
        grouped = self.get(view='cards', site=ALL, sort='default').context['grouped_locations']
        self.assertEqual([site for site, _locs, _n in grouped], ['Colgate', 'Somerford', ''])

    def test_usage_has_a_block_for_each_site_with_fields(self):
        blocks = self.get(view='usage', site=ALL).context['usage_blocks']
        self.assertEqual([b['label'] for b in blocks], ['Colgate', 'Somerford', 'No site'])
        somerford = blocks[1]['board']
        # A barn has no land use, so it has no row.
        self.assertEqual(sorted(row['name'] for row in somerford['rows']), ['Church Field', 'Long Meadow'])

    def test_a_usage_bar_opens_the_field_on_the_map_of_all_sites(self):
        body = self.get(view='usage', site=ALL).content.decode()
        self.assertIn(f'?view=map&amp;site={ALL}&amp;open={self.meadow.pk}', body)


@override_settings(LOCATION_MAPS_ENABLED=True)
class KindFilterTests(FiltersFixture):
    def test_the_counts_of_each_part(self):
        kinds = self.get(view='map', site='Somerford').context['board_kinds']
        self.assertEqual((kinds['field'], kinds['barn'], kinds['all']), (2, 1, 3))
        self.assertTrue(kinds['filter'])
        self.assertEqual(kinds['fields_mapped'], 2)
        # Stable 3 is out of use and the tack room is a gap: 1 of 2.
        self.assertEqual((kinds['stables_filled'], kinds['stables_total']), (1, 2))

    def test_the_filter_starts_on_all(self):
        body = self.get(view='map', site='Somerford').content.decode()
        # The phone's part comes first in the page, then the board.
        board = body.split('data-site-board', 1)[1]
        rail = board.split('class="loc-rail-head"', 1)[1].split('loc-rail-controls', 1)[0]
        self.assertIn('data-loc-kind="all" aria-pressed="true"', rail)
        self.assertIn('data-loc-kind="field" aria-pressed="false"', rail)
        self.assertIn('Fields <span class="font-medium tabular-nums opacity-70">2</span>', rail)
        self.assertIn('1 barn &middot; 1 of 2 stables in use', rail)

    def test_the_filter_is_at_the_top_of_the_rail_and_on_the_phone_map(self):
        """docs/LOCATIONS_COMPACT_PLAN.md 2: a small pill at the top of
        the rail on a computer. A phone has no rail: the pill is on its
        map, and not in the sheet as well."""
        body = self.get(view='map', site='Somerford').content.decode()
        self.assertEqual(body.count('data-kind-filter'), 2)
        board = body.split('data-site-board', 1)[1]
        rail = board.split('class="loc-rail-head"', 1)[1].split('loc-rail-controls', 1)[0]
        self.assertIn('<div class="loc-kind" role="group"', rail)
        self.assertIn('data-testid="rail-kind-filter"', rail)
        self.assertNotIn('data-kind-filter', board.split('class="loc-board-map"', 1)[1])
        phone = body.split('data-site-board', 1)[0]
        self.assertEqual(phone.count('class="loc-kind loc-map-kind"'), 1)
        sheet = phone.split('data-loc-sheet', 1)[1]
        self.assertNotIn('data-kind-filter', sheet)

    def test_with_no_map_the_filter_is_in_the_rail_and_the_sheet(self):
        Location.objects.filter(site='Somerford').update(boundary=None, latitude=None, longitude=None)
        body = self.get(view='map', site='Somerford').content.decode()
        self.assertNotIn('loc-map-kind', body)
        rail = body.split('class="loc-rail-head"', 1)[1].split('loc-rail-controls', 1)[0]
        self.assertIn('data-testid="rail-kind-filter"', rail)
        sheet = body.split('data-loc-sheet', 1)[1].split('data-site-board', 1)[0]
        self.assertIn('data-kind-filter', sheet)

    def test_the_map_says_when_no_barn_is_on_it(self):
        """Barns shows the barns only on the map: with none on it, a line
        says so where the key was (docs/LOCATIONS_COMPACT_PLAN.md 3)."""
        response = self.get(view='map', site='Somerford')
        self.assertEqual(response.context['board_kinds']['barns_mapped'], 0)
        self.assertContains(response, 'data-map-none="barn" hidden>No barn is on the map.')

        Location.objects.filter(pk=self.barn.pk).update(boundary=square(-2.12, 51.50))
        response = self.get(view='map', site='Somerford')
        self.assertEqual(response.context['board_kinds']['barns_mapped'], 1)
        self.assertNotContains(response, 'data-map-none')

    def test_the_cards_have_the_filter_too(self):
        response = self.get(view='cards', site='Somerford')
        self.assertTrue(response.context['card_kinds']['filter'])
        body = response.content.decode()
        tools = body.split('data-cards-kind', 1)[1].split('</form>', 1)[0]
        self.assertIn('data-kind-filter', tools)
        # The count is for a wide screen: on a phone the filter and the
        # sort share one row (docs/LOCATIONS_COMPACT_PLAN.md 5).
        self.assertIn('Barns <span class="segmented-count max-sm:hidden">1</span>', tools)

    def test_a_site_with_no_barn_has_no_filter(self):
        response = self.get(view='map', site='Colgate')
        self.assertFalse(response.context['board_kinds']['filter'])
        body = response.content.decode()
        self.assertNotIn('data-kind-filter', body)
        self.assertIn('1 field &middot; 1 on the map</span>', body)

    def test_fields_come_before_barns_in_the_rail(self):
        response = self.get(view='map', site='Somerford')
        # The barn has no shape, so it is in the block with no boundary;
        # give it one to see the order inside one block.
        self.assertEqual([loc['name'] for loc in response.context['board_mapped']], ['Long Meadow', 'Church Field'])
        Location.objects.filter(pk=self.barn.pk).update(boundary=square(-2.12, 51.50))
        mapped = self.get(view='map', site='Somerford').context['board_mapped']
        # Fields first even though the barn has more horses than Church Field.
        self.assertEqual([loc['name'] for loc in mapped], ['Long Meadow', 'Church Field', 'Main Barn'])

    def test_a_barn_row_counts_its_stables(self):
        body = self.get(view='map', site='Somerford').content.decode()
        row = body.split(f'data-pk="{self.barn.pk}"', 1)[1].split('</button>', 1)[0]
        self.assertIn('data-kind="barn"', body.split(f'data-pk="{self.barn.pk}"', 1)[1][:400])
        self.assertIn('Barn', row)
        self.assertIn('1 of 2 stables', row)

    def test_the_cards_put_fields_first_with_a_heading_each(self):
        response = self.get(view='cards', site='Somerford', sort='default')
        somerford = response.context['grouped_locations'][0][1]
        self.assertEqual([loc.name for loc in somerford], ['Church Field', 'Long Meadow', 'Main Barn'])
        self.assertEqual((somerford.fields, somerford.barns), (2, 1))
        self.assertContains(response, 'data-kind-heading="field"')
        self.assertContains(response, 'data-kind-heading="barn"')


class BarnStableUseTests(TestCase):
    def test_counts_stables_in_use_and_those_with_a_horse(self):
        barn = Location.objects.create(name='Big Barn', site='Home', location_type=BARN)
        add_stables(barn, 4)
        add_gap(barn, 'Feed room')
        Stable.objects.filter(location=barn, label='4').update(in_use=False)
        horse = Horse.objects.create(name='Pip')
        today = timezone.localdate()
        StableStay.objects.create(horse=horse, stable=Stable.objects.get(location=barn, label='1'), start_date=today)
        # A stay that has ended does not fill the stable.
        old = Horse.objects.create(name='Gone')
        StableStay.objects.create(
            horse=old, stable=Stable.objects.get(location=barn, label='2'),
            start_date=today - timedelta(days=9), end_date=today - timedelta(days=2))
        empty = Location.objects.create(name='New Barn', site='Home', location_type=BARN)
        with self.assertNumQueries(1):
            use = barn_stable_use([barn.pk, empty.pk])
        self.assertEqual(use, {barn.pk: (1, 3)})

    def test_no_barns_is_an_empty_answer(self):
        self.assertEqual(barn_stable_use([]), {})


class AllSitesPayloadTests(TestCase):
    def test_sums_the_sites_and_keeps_each_location_site(self):
        Location.objects.create(name='A', site='North', capacity=2, boundary=square(-1.0, 52.0))
        Location.objects.create(name='B', site='North', capacity=2)
        Location.objects.create(name='C', site='South', capacity=2, boundary=square(-1.0, 50.0))
        bands = board.map_locations_by_site()
        with self.assertNumQueries(0):
            payload = board.all_sites_payload(bands, ['North', 'South'])
        self.assertEqual(payload['site'], board.ALL_SITES)
        self.assertEqual((payload['total'], payload['located'], payload['unlocated']), (3, 2, 1))
        self.assertEqual(
            payload['sites'],
            [
                {'name': 'North', 'horses': 0, 'total': 2, 'located': 1},
                {'name': 'South', 'horses': 0, 'total': 1, 'located': 1},
            ],
        )
        self.assertEqual([loc['site'] for loc in payload['locations']], ['North', 'North', 'South'])
