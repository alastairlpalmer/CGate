"""Tests for the horse list's sortable column headers and the Filters
button's place in the All card's header (December 2026)."""

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin


class ColumnSortTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = make_admin('colsort')
        rate = RateType.objects.create(name='Full livery', daily_rate=30)
        alice = Owner.objects.create(name='Alice Appleby')
        zoe = Owner.objects.create(name='Zoe Zeal')
        barn = Location.objects.create(name='Barn', site='Home')
        west = Location.objects.create(name='West field', site='Home')
        today = timezone.localdate()
        for name, owner, location in (
            ('Apple', zoe, barn), ('Bramble', alice, west),
        ):
            horse = Horse.objects.create(name=name)
            Placement.objects.create(
                horse=horse, owner=owner, location=location,
                rate_type=rate, start_date=today,
            )

    def setUp(self):
        self.client.force_login(self.user)

    def _get(self, **params):
        response = self.client.get(reverse('horse_list'), params)
        self.assertEqual(response.status_code, 200)
        return response

    def _names(self, **params):
        groups = self._get(**params).context['grouped_horses']
        return [h.name for g in groups for h in g['horses']]

    def test_owner_and_location_sort_both_ways(self):
        self.assertEqual(self._names(sort='owner'), ['Bramble', 'Apple'])
        self.assertEqual(self._names(sort='-owner'), ['Apple', 'Bramble'])
        self.assertEqual(self._names(sort='location'), ['Apple', 'Bramble'])
        self.assertEqual(self._names(sort='-location'), ['Bramble', 'Apple'])

    def test_header_flips_the_sorted_column(self):
        columns = self._get().context['column_sorts']
        self.assertEqual(columns['name']['direction'], 'asc')
        self.assertEqual(columns['name']['next'], '-name')
        self.assertEqual(columns['owner']['direction'], '')
        self.assertEqual(columns['owner']['next'], 'owner')

        columns = self._get(sort='owner').context['column_sorts']
        self.assertEqual(columns['owner']['next'], '-owner')
        self.assertEqual(columns['name']['next'], 'name')

    def test_headers_render_as_links(self):
        body = self._get().content.decode()
        for column in ('name', 'owner', 'location'):
            self.assertIn(f'data-testid="col-sort-{column}"', body)
        self.assertIn('sort=-name', body)

    def test_grouped_by_owner_has_no_owner_header(self):
        columns = self._get(group_by='owner').context['column_sorts']
        self.assertNotIn('owner', columns)
        self.assertIn('location', columns)

    def test_departed_sorts_by_name_only(self):
        columns = self._get(status='departed').context['column_sorts']
        self.assertEqual(set(columns), {'name'})

    def test_one_filter_slot_in_the_all_card(self):
        body = self._get().content.decode()
        self.assertEqual(body.count('<div data-filter-slot'), 1)
        slot = body.index('<div data-filter-slot')
        self.assertLess(body.index('All Horses'), slot)

    def test_filter_slot_stays_in_toolbar_when_grouped(self):
        body = self._get(group_by='location').content.decode()
        self.assertEqual(body.count('<div data-filter-slot'), 1)
