"""The Locations page UI fixes of December 2026
(docs/LOCATIONS_PAGE_UI_PLAN.md).

Covered here:
  - one top bar for the page, and no "In use" chip beside "Grazing"
  - the page remembers the site, the view (Map, Cards or Usage) and the
    usage period
  - ?open=<pk> opens a location of the site shown, and nothing else
  - the Usage view: one site at a time, the state now, the rest strip, a
    timeline per field, and no day after today
  - core.views._usage_board, the arithmetic behind the Usage tab
"""

from datetime import date, timedelta

from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core import site_choice
from core.models import DashboardPreference, Location
from core.roles_testutils import make_admin
from core.views import _usage_board
from core.views.locations import LocationListView

from .test_locations_board import RAIL, BoardFixture

VIEW = LocationListView.SESSION_VIEW
USAGE = LocationListView.SESSION_USAGE


@override_settings(LOCATION_MAPS_ENABLED=True)
class HeaderTests(BoardFixture):
    def setUp(self):
        self.client.force_login(make_admin())

    def test_one_bar_holds_the_title_the_site_and_the_views(self):
        """docs/LOCATIONS_FILTERS_PLAN.md 2.1: the title and the site
        choice read as a path, the view switch is at the right."""
        def bar():
            body = self.client.get(self.url, {'site': 'Somerford'}).content.decode()
            # The rail does not name the site again.
            self.assertNotIn('loc-head-title', body)
            return body.split('class="loc-top"', 1)[1].split('<!-- ═══', 1)[0]

        # One site: its name, and no menu to open.
        one = bar()
        self.assertIn('<h1 class="page-title page-title-list">Locations</h1>', one)
        self.assertIn('data-testid="site-name"', one)
        self.assertNotIn('data-testid="site-button"', one)
        self.assertIn('<span class="truncate">Somerford</span>', one)
        self.assertIn('data-testid="view-switch"', one)
        # Two sites: a menu.
        Location.objects.create(name='Long Acre', site='Bicknoller')
        two = bar()
        self.assertIn('data-testid="site-button"', two)
        self.assertIn('<span class="truncate">Somerford</span>', two)

    def test_on_a_phone_the_bar_is_one_row_and_keeps_its_title(self):
        """docs/LOCATIONS_COMPACT_PLAN.md 5: the view switch shows its
        icons, with the names for a screen reader, and the site button
        has no pin. The title stays: a phone has no section bar."""
        Location.objects.create(name='Long Acre', site='Bicknoller')
        body = self.client.get(self.url, {'site': 'Somerford', 'view': 'cards'}).content.decode()
        bar = body.split('class="loc-top"', 1)[1].split('class="loc-tools"', 1)[0]
        self.assertIn('<h1 class="page-title page-title-list">Locations</h1>', bar)
        for name in ('Map', 'Cards', 'Usage'):
            self.assertIn(f'<span class="max-sm:sr-only">{name}</span>', bar)
        self.assertIn('text-sage max-sm:hidden" aria-hidden="true"><use href="#i-pin"/>', bar)

    def test_the_detail_says_grazing_once(self):
        url = reverse('location_preview', args=[self.grazing.pk])
        body = self.client.get(url, **RAIL).content.decode()
        self.assertIn('loc-head-chips', body)
        self.assertIn('Grazing', body)
        self.assertNotIn('<span class="loc-chip">In use</span>', body)

    def test_the_back_link_has_its_own_row(self):
        """The ring stands beside the name, not beside the back link."""
        url = reverse('location_preview', args=[self.grazing.pk])
        body = self.client.get(url, **RAIL).content.decode()
        back = body.index('data-loc-action="back"')
        row = body.index('<div class="flex items-center gap-3">')
        title = body.index('class="loc-sheet-title"')
        chips = body.index('class="loc-head-chips"')
        self.assertLess(back, row)
        self.assertLess(row, title)
        self.assertLess(title, chips)


@override_settings(LOCATION_MAPS_ENABLED=True)
class RememberTests(BoardFixture):
    def setUp(self):
        self.user = make_admin()
        self.client.force_login(self.user)
        Location.objects.create(
            name='Long Acre', site='Bicknoller', capacity=8,
            usage=Location.Usage.HORSES,
        )

    def get(self, **params):
        return self.client.get(self.url, params)

    def saved_site(self):
        return site_choice.saved(self.user)

    def test_a_chosen_site_is_where_the_page_opens_next_time(self):
        self.get(site='Bicknoller')
        self.assertEqual(self.saved_site(), 'Bicknoller')
        self.assertEqual(self.get().context['board_site'], 'Bicknoller')

    def test_the_address_wins_over_the_saved_site(self):
        self.get(site='Bicknoller')
        self.assertEqual(self.get(site='Somerford').context['board_site'], 'Somerford')
        self.assertEqual(self.saved_site(), 'Somerford')

    def test_a_saved_site_that_has_gone_falls_back(self):
        site_choice.save(self.user, 'Nowhere Farm')
        # Somerford is the site with boundaries drawn.
        self.assertEqual(self.get().context['board_site'], 'Somerford')

    def test_an_unknown_site_in_the_address_is_not_saved(self):
        self.get(site='Nowhere Farm')
        self.assertEqual(self.saved_site(), '')

    # One site choice with the dashboard (docs/SECTION_DASHBOARDS_PLAN.md 0.2).

    def test_a_site_chosen_here_is_the_dashboards_site(self):
        self.get(site='Bicknoller')
        self.assertEqual(self.client.get(reverse('dashboard')).context['site'], 'Bicknoller')

    def test_a_site_chosen_on_the_dashboard_is_where_this_page_opens(self):
        self.get(site='Bicknoller')
        self.client.get(reverse('dashboard'), {'site': 'Somerford'})
        self.assertEqual(self.get().context['board_site'], 'Somerford')

    def test_all_sites_on_the_dashboard_is_all_sites_here(self):
        self.get(site='Bicknoller')
        self.client.get(reverse('dashboard'), {'site': ''})
        self.assertEqual(self.saved_site(), site_choice.ALL)
        self.assertEqual(self.get().context['site_choice'], site_choice.ALL)

    def test_the_timeline_shows_every_site_for_all_sites_and_no_site(self):
        # The saved choice is '_all' or '_none' here, which is no site name:
        # the Timeline must not look for a site called that.
        from datetime import date

        from core.models import Horse, Owner, Placement, RateType
        horse = Horse.objects.create(name='Timeline Tess')
        Placement.objects.create(
            horse=horse, owner=Owner.objects.create(name='Tim Owner'),
            location=Location.objects.get(name='Long Acre'),
            rate_type=RateType.objects.create(name='Grass', daily_rate=5), start_date=date.today(),
        )
        for value in (site_choice.ALL, site_choice.NONE, 'Gone Farm'):
            with self.subTest(saved=value):
                site_choice.save(self.user, value)
                body = self.client.get(reverse('dashboard_activity')).content.decode()
                self.assertIn('Timeline Tess', body)

    def test_no_site_here_is_every_site_on_the_dashboard(self):
        Location.objects.create(name='Spare', site='')
        self.get(site=site_choice.NONE)
        self.assertEqual(self.saved_site(), site_choice.NONE)
        self.assertEqual(self.client.get(reverse('dashboard')).context['site'], '')

    def test_a_link_with_save_0_shows_a_site_and_keeps_the_choice(self):
        # The dashboard's Near you map may show a site the person did not
        # choose (GPS, or the busiest site); its Full map link says save=0.
        self.get(site='Bicknoller')
        self.assertEqual(self.get(site='Somerford', save='0').context['board_site'], 'Somerford')
        self.assertEqual(self.saved_site(), 'Bicknoller')

    def test_with_no_choice_yet_this_page_opens_on_the_default_site(self):
        DashboardPreference.get_for(self.user)
        self.assertEqual(self.saved_site(), '')
        # Somerford is the site with boundaries drawn.
        self.assertEqual(self.get().context['board_site'], 'Somerford')

    def test_cards_are_remembered(self):
        self.get(view='cards')
        self.assertEqual(self.client.session[VIEW], 'cards')
        self.assertEqual(self.get().context['location_view'], 'cards')
        self.assertEqual(self.get(view='map').context['location_view'], 'map')

    def test_a_view_that_is_not_ours_is_not_saved(self):
        self.get(view='nonsense')
        self.assertNotIn(VIEW, self.client.session)
        self.assertEqual(self.get().context['location_view'], 'map')

    @override_settings(LOCATION_MAPS_ENABLED=False)
    def test_with_the_map_off_the_page_is_cards_whatever_was_saved(self):
        session = self.client.session
        session[VIEW] = 'map'
        session.save()
        self.assertEqual(self.get().context['location_view'], 'cards')

    def test_the_usage_period_is_remembered(self):
        self.get(view='usage', range='3mo')
        self.assertEqual(self.get(view='usage').context['usage_range'], '3mo')

    def test_a_year_is_remembered_with_its_year(self):
        last_year = timezone.localdate().year - 1
        self.get(view='usage', range='year', year=last_year)
        response = self.get(view='usage')
        self.assertEqual(response.context['usage_range'], 'year')
        self.assertEqual(response.context['usage_year'], last_year)

    def test_the_usage_view_opens_on_the_saved_site(self):
        self.get(site='Bicknoller')
        blocks = self.get(view='usage').context['usage_blocks']
        self.assertEqual([b['key'] for b in blocks], ['Bicknoller'])

    def test_usage_is_remembered_like_the_other_views(self):
        """docs/LOCATIONS_FILTERS_PLAN.md 2.2: Usage is one of the three
        views now, so the menu link opens it again."""
        self.get(view='usage')
        self.assertEqual(self.get().context['location_view'], 'usage')

    def test_the_old_usage_address_goes_to_the_usage_view(self):
        response = self.get(tab='usage', range='3mo', site='Bicknoller')
        self.assertEqual(response.status_code, 302)
        self.assertIn('view=usage', response['Location'])
        self.assertIn('range=3mo', response['Location'])
        self.assertIn('site=Bicknoller', response['Location'])
        self.assertNotIn('tab=', response['Location'])


@override_settings(LOCATION_MAPS_ENABLED=True)
class OpenParamTests(BoardFixture):
    def setUp(self):
        self.client.force_login(make_admin())

    def test_a_location_of_the_site_opens(self):
        response = self.client.get(self.url, {'site': 'Somerford', 'open': self.near_ready.pk})
        self.assertEqual(response.context['board_open'], self.near_ready.pk)
        body = response.content.decode()
        # The rail and the phone map both hear it.
        self.assertEqual(body.count(f'data-open="{self.near_ready.pk}"'), 2)

    def test_a_location_of_another_site_does_not(self):
        other = Location.objects.create(name='Long Acre', site='Bicknoller')
        response = self.client.get(self.url, {'site': 'Somerford', 'open': other.pk})
        self.assertIsNone(response.context['board_open'])
        self.assertNotIn('data-open=', response.content.decode())

    def test_nonsense_opens_nothing(self):
        for value in ('abc', '', '-1', '99999'):
            with self.subTest(value=value):
                response = self.client.get(self.url, {'open': value})
                self.assertIsNone(response.context['board_open'])


@override_settings(LOCATION_MAPS_ENABLED=True)
class UsageTabTests(BoardFixture):
    def setUp(self):
        self.client.force_login(make_admin())
        self.other = Location.objects.create(
            name='Long Acre', site='Bicknoller', capacity=8,
            usage=Location.Usage.HORSES,
        )

    def usage(self, **params):
        return self.client.get(self.url, {'view': 'usage', 'site': 'Somerford', **params})

    def board(self, response):
        """The usage board of the one site shown."""
        blocks = response.context['usage_blocks']
        self.assertEqual(len(blocks), 1)
        return blocks[0]['board']

    def rows(self, response):
        return {row['name']: row for row in self.board(response)['rows']}

    def test_one_site_at_a_time(self):
        names = self.rows(self.usage())
        self.assertIn('Hawkhill', names)
        self.assertNotIn('Long Acre', names)
        names = self.rows(self.client.get(self.url, {'view': 'usage', 'site': 'Bicknoller'}))
        self.assertEqual(list(names), ['Long Acre'])

    def test_all_sites_is_one_block_for_each_site(self):
        response = self.client.get(self.url, {'view': 'usage', 'site': '_all'})
        blocks = response.context['usage_blocks']
        self.assertEqual([b['label'] for b in blocks], ['Bicknoller', 'Somerford'])
        self.assertTrue(response.context['usage_many'])
        body = response.content.decode()
        self.assertEqual(body.count('data-testid="usage-site-title"'), 2)
        # One site: no heading, the top bar names it.
        self.assertNotIn('data-testid="usage-site-title"', self.usage().content.decode())

    def test_the_site_menu_keeps_the_view_and_the_period(self):
        body = self.usage(range='3mo').content.decode()
        self.assertIn('id="loc-site-dd"', body)
        self.assertIn('?view=usage&amp;site=Bicknoller', body)
        # The period is saved, so the other site opens on it too.
        response = self.client.get(self.url, {'view': 'usage', 'site': 'Bicknoller'})
        self.assertEqual(response.context['usage_range'], '3mo')

    def test_the_four_facts_about_now(self):
        facts = self.board(self.usage())['facts']
        self.assertEqual(facts['ready']['count'], 2)
        self.assertEqual(facts['ready']['names'], 'Hill-Whitakers, Hawkhill')
        self.assertEqual(facts['recovering']['count'], 1)
        # Caravan Field has rested 3 of the 14 days.
        self.assertEqual(facts['recovering']['next'], {'name': 'Caravan Field', 'days': 11})
        self.assertEqual(facts['grazing']['count'], 1)
        self.assertEqual(facts['grazing']['horses'], 1)
        self.assertEqual(facts['grazing']['spaces'], 15)
        self.assertEqual(facts['grazing']['over'], 0)

    def test_a_field_says_how_long_it_has_had_its_land_use(self):
        row = self.rows(self.usage())['Hawkhill']
        self.assertEqual(row['state_label'], 'Rested')
        self.assertEqual(row['state_days'], 21)

    def test_no_day_after_today_is_counted(self):
        response = self.usage(range='year')
        today = timezone.localdate()
        row = self.rows(response)['Hill-Whitakers']
        start = max(today - timedelta(days=40), date(today.year, 1, 1))
        self.assertEqual(row['rested'], (today - start).days + 1)
        so_far = (today - date(today.year, 1, 1)).days + 1
        for name, row in self.rows(response).items():
            with self.subTest(name=name):
                self.assertLessEqual(row['tracked'], so_far)

    def test_the_dates_say_what_the_period_is(self):
        today = timezone.localdate()
        label = self.usage(range='year').context['usage_dates_label']
        self.assertTrue(label.startswith('1 January to '))
        self.assertIn(f'{today.day} {today:%B} {today.year}', label)

    def test_a_bar_opens_the_field_on_the_map(self):
        body = self.usage().content.decode()
        self.assertIn(f'?view=map&amp;site=Somerford&amp;open={self.near_ready.pk}', body)

    @override_settings(LOCATION_MAPS_ENABLED=False)
    def test_with_the_map_off_a_bar_opens_the_location_page(self):
        body = self.usage().content.decode()
        self.assertIn(f'href="{reverse("location_detail", args=[self.near_ready.pk])}"', body)
        self.assertNotIn('open=', body)

    def test_the_timeline_has_a_band_for_a_rest(self):
        row = self.rows(self.usage(range='3mo'))['Hawkhill']
        self.assertEqual(len(row['bands']), 1)
        band = row['bands'][0]
        self.assertEqual(band['usage'], 'rested')
        self.assertEqual(band['end'], timezone.localdate())
        self.assertAlmostEqual(band['left'] + band['width'], 100, delta=0.02)

    def test_the_legend_lists_only_the_land_uses_on_the_tab(self):
        # Red Hatches has horses, three fields rest: no hay, no mixed.
        board = self.board(self.usage())
        self.assertEqual(sorted(board['used']), ['horses', 'rested'])
        body = self.usage().content.decode()
        key = body.split('data-testid="usage-fields"', 1)[1].split('usage-row is-head', 1)[0]
        self.assertIn('Rested', key)
        self.assertNotIn('Hay', key)


class UsageBoardArithmeticTests(SimpleTestCase):
    """core.views._usage_board, without a database."""

    def test_month_ticks_in_a_year(self):
        ticks = _usage_board.month_ticks(date(2026, 1, 1), date(2026, 12, 6))
        self.assertEqual([t['label'] for t in ticks][:3], ['Feb', 'Mar', 'Apr'])
        self.assertEqual(len(ticks), 11)
        # A year is many months: a phone labels the quarters only.
        self.assertTrue(ticks[0]['minor'])       # Feb
        self.assertFalse(ticks[2]['minor'])      # Apr
        # December is five days from "Today": its label would sit on it.
        self.assertFalse(ticks[-1]['labelled'])

    def test_month_ticks_across_a_new_year(self):
        ticks = _usage_board.month_ticks(date(2025, 11, 15), date(2026, 2, 10))
        self.assertEqual([t['label'] for t in ticks], ['Dec', 'Jan 2026', 'Feb'])
        self.assertFalse(any(t['minor'] for t in ticks))

    def test_no_ticks_for_a_window_with_no_days(self):
        self.assertEqual(_usage_board.month_ticks(date(2026, 3, 1), date(2026, 2, 1)), [])

    def test_a_band_sits_where_its_days_are(self):
        bands = _usage_board.timeline(
            [{'usage': 'rested', 'label': 'Rested', 'start': '2026-01-01', 'end': '2026-01-10'},
             {'usage': 'horses', 'label': 'Horses', 'start': '2026-01-16', 'end': '2026-01-20'}],
            date(2026, 1, 1), date(2026, 1, 20), {'rested': '#111', 'horses': '#222'},
        )
        self.assertEqual([(b['left'], b['width']) for b in bands], [(0, 50), (75, 25)])
        self.assertEqual(bands[0]['colour'], '#111')

    def test_a_band_outside_the_window_is_dropped_and_one_across_its_edge_is_cut(self):
        bands = _usage_board.timeline(
            [{'usage': 'hay', 'label': 'Hay', 'start': '2025-12-01', 'end': '2025-12-20'},
             {'usage': 'hay', 'label': 'Hay', 'start': '2025-12-25', 'end': '2026-01-05'}],
            date(2026, 1, 1), date(2026, 1, 10), {},
        )
        self.assertEqual(len(bands), 1)
        self.assertEqual(bands[0]['start'], date(2026, 1, 1))
        self.assertEqual(bands[0]['days'], 5)

    def ground(self, name, state, rest_days=None, count=0, capacity=None):
        return {
            'pk': hash(name) % 1000, 'name': name, 'rest_state': state,
            'rest_days': rest_days, 'count': count, 'capacity': capacity,
            'rest_label': state.title(), 'rest_colour': '#000', 'usage_label': '',
            'holds_horses': True, 'usage_since': None, 'urls': {'detail': f'/l/{name}/'},
        }

    def test_ready_names_stop_at_three(self):
        ground = [self.ground(f'F{i}', 'rested', rest_days=20 + i) for i in range(5)]
        facts = _usage_board.now_facts(ground, ready_days=14)
        self.assertEqual(facts['ready']['names'], 'F4, F3, F2 and 2 more')

    def test_over_capacity_is_grazing_and_is_counted_as_over(self):
        ground = [
            self.ground('A', 'over', count=9, capacity=6),
            self.ground('B', 'grazing', count=2, capacity=6),
            self.ground('C', 'grazing', count=1),
        ]
        grazing = _usage_board.now_facts(ground, ready_days=14)['grazing']
        self.assertEqual(grazing, {'count': 3, 'horses': 12, 'spaces': 12, 'has_spaces': True, 'over': 1})

    def test_the_strip_summary_and_its_links(self):
        ground = [
            self.ground('A', 'rested', rest_days=30),
            self.ground('B', 'recovering', rest_days=2),
            self.ground('C', 'over', count=3, capacity=2),
        ]
        strip = _usage_board.rest_strip(
            ground, bar_height=lambda days: days or 0,
            board_url=None, detail_url=lambda loc: loc['urls']['detail'],
        )
        self.assertEqual(strip['summary'], '1 ready · 1 recovering · 1 over')
        self.assertEqual([bar['name'] for bar in strip['bars']], ['A', 'B', 'C'])
        self.assertEqual(strip['bars'][0]['url'], '/l/A/')

    def test_rest_share_is_rest_against_grazing_only(self):
        field = self.ground('A', 'grazing')
        field['usage_since'] = '2026-11-26'
        totals = {'horses': 30, 'rested': 10, 'hay': 50}
        rows = _usage_board.usage_rows(
            [field], {field['pk']: (totals, [])},
            start=date(2026, 1, 1), until=date(2026, 12, 6), today=date(2026, 12, 6), colours={},
        )
        self.assertEqual(rows[0]['rest_share'], 25)
        self.assertEqual(rows[0]['other'], 50)
        self.assertEqual(rows[0]['state_days'], 10)

    def test_no_grazing_or_rest_has_no_share(self):
        field = self.ground('A', 'other')
        rows = _usage_board.usage_rows(
            [field], {field['pk']: ({'hay': 40}, [])},
            start=date(2026, 1, 1), until=date(2026, 12, 6), today=date(2026, 12, 6), colours={},
        )
        self.assertIsNone(rows[0]['rest_share'])
        self.assertIsNone(rows[0]['state_days'])
