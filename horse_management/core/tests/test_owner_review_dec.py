"""Fixes from the owners review (December 2026).

- The owner list's heading counts every owner, not only the 50 on the page.
- The horse list's owner filter (the pane's "See in the list") finds a
  co-owner's horses, not only the horses whose stay is billed to them.
"""

from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin


class OwnerListCountTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin())

    def test_the_heading_counts_every_owner_not_the_page(self):
        Owner.objects.bulk_create([Owner(name=f'Owner {i:03d}') for i in range(60)])
        body = self.client.get(reverse('owner_list')).content.decode()
        self.assertIn('60 owners', body)
        self.assertNotIn('50 owners', body)

    def test_one_owner_is_singular(self):
        Owner.objects.create(name='Only One')
        self.assertIn('1 owner<', self.client.get(reverse('owner_list')).content.decode())


class HorseListOwnerFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        today = timezone.localdate()
        cls.main = Owner.objects.create(name='Main Owner')
        cls.co = Owner.objects.create(name='Zebedee Partridge')
        cls.other = Owner.objects.create(name='Other Owner')
        location = Location.objects.create(name='Top field', site='Home')
        rate = RateType.objects.create(name='Grass', daily_rate=Decimal('5.00'))
        cls.shared = Horse.objects.create(name='Shared Horse')
        OwnershipShare.objects.create(
            horse=cls.shared, owner=cls.main, share_percentage=Decimal('60'), is_primary_contact=True)
        OwnershipShare.objects.create(horse=cls.shared, owner=cls.co, share_percentage=Decimal('40'))
        Placement.objects.create(
            horse=cls.shared, owner=cls.main, location=location, rate_type=rate,
            start_date=today - timedelta(days=10))
        cls.unrelated = Horse.objects.create(name='Unrelated Horse')
        OwnershipShare.objects.create(
            horse=cls.unrelated, owner=cls.other, share_percentage=Decimal('100'), is_primary_contact=True)
        Placement.objects.create(
            horse=cls.unrelated, owner=cls.other, location=location, rate_type=rate,
            start_date=today - timedelta(days=10))

    def setUp(self):
        self.client.force_login(make_admin())

    def names(self, **params):
        response = self.client.get(reverse('horse_list'), params)
        return sorted(h.name for h in response.context['horses'])

    def test_a_co_owner_finds_the_horse_they_share(self):
        self.assertEqual(self.names(owner=self.co.pk), ['Shared Horse'])

    def test_the_primary_owner_still_finds_it(self):
        self.assertEqual(self.names(owner=self.main.pk), ['Shared Horse'])

    def test_a_horse_billed_by_its_stay_alone_is_still_found(self):
        """No shares at all: the stay's owner is the owner."""
        loner = Horse.objects.create(name='Stay Only')
        Placement.objects.create(
            horse=loner, owner=self.other, location=Location.objects.first(),
            rate_type=RateType.objects.first(), start_date=timezone.localdate())
        self.assertEqual(self.names(owner=self.other.pk), ['Stay Only', 'Unrelated Horse'])

    def test_search_finds_a_horse_by_a_co_owner_s_name(self):
        self.assertEqual(self.names(search='Partridge'), ['Shared Horse'])
