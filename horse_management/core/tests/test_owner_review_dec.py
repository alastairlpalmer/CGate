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


class OneOwnerRuleTests(TestCase):
    """Item 5.2: every page, job and bill names the same owner of record.

    The rule (core.models.owner_from): the primary share, else the
    largest, and on a tie the share made first; with no shares, the open
    stay. It was written out in seven places that broke a tie differently.
    """

    @classmethod
    def setUpTestData(cls):
        cls.first = Owner.objects.create(name='Zara First')
        cls.second = Owner.objects.create(name='Adam Second')
        cls.location = Location.objects.create(name='Top field', site='Home')
        cls.rate = RateType.objects.create(name='Grass', daily_rate=Decimal('5.00'))

    def horse(self, name, shares, stay_owner=None):
        horse = Horse.objects.create(name=name)
        for owner, pct, primary in shares:
            share = OwnershipShare(horse=horse, owner=owner, share_percentage=Decimal(pct),
                                   is_primary_contact=primary)
            share._total_checked_by_formset = True
            share.save()
        if stay_owner is not None:
            Placement.objects.create(horse=horse, owner=stay_owner, location=self.location,
                                     rate_type=self.rate, start_date=timezone.localdate())
        return horse

    def every_reading(self, horse):
        """The owner as each path reads it."""
        from core.models import prime_current_owners
        from core.services import PlacementService

        readings = {'property': Horse.objects.get(pk=horse.pk).current_owner}
        primed = Horse.objects.get(pk=horse.pk)
        prime_current_owners([primed])
        readings['reminder jobs'] = primed.current_owner
        prefetched = Horse.objects.prefetch_related('ownership_shares__owner').get(pk=horse.pk)
        readings['prefetched'] = prefetched.current_owner
        self.client.force_login(make_admin(username=f'admin{horse.pk}'))
        response = self.client.get(reverse('horse_list'), {'group': 'owner'})
        readings['horse list'] = next(
            h.resolved_owner for h in response.context['horses'] if h.pk == horse.pk)
        PlacementService.sync_placement_owner(horse)
        readings['billed stay'] = horse.placements.get(end_date__isnull=True).owner
        return readings

    def test_a_fifty_fifty_tie_goes_to_the_share_made_first_everywhere(self):
        horse = self.horse('Even Split', [(self.first, 50, False), (self.second, 50, False)],
                           stay_owner=self.second)
        readings = self.every_reading(horse)
        self.assertEqual(set(readings.values()), {self.first}, readings)

    def test_the_primary_contact_wins_over_a_larger_share_everywhere(self):
        horse = self.horse('Small Primary', [(self.first, 70, False), (self.second, 30, True)],
                           stay_owner=self.first)
        readings = self.every_reading(horse)
        self.assertEqual(set(readings.values()), {self.second}, readings)

    def test_no_shares_falls_back_to_the_stay(self):
        horse = self.horse('Stay Only', [], stay_owner=self.second)
        readings = self.every_reading(horse)
        self.assertEqual(set(readings.values()), {self.second}, readings)

    def test_the_prefetched_reading_costs_no_query(self):
        horse = self.horse('Quiet', [(self.first, 100, True)], stay_owner=self.first)
        prefetched = Horse.objects.prefetch_related('ownership_shares__owner').get(pk=horse.pk)
        with self.assertNumQueries(0):
            self.assertEqual(prefetched.primary_owner, self.first)


class LegacyOwnershipTests(TestCase):
    """Item 5.1: the legacy dated table (HorseOwnership) is kept and
    readable, no longer blocks deleting an owner who has nothing else,
    and is part of an owner's data."""

    @classmethod
    def setUpTestData(cls):
        from core.models import HorseOwnership
        cls.owner = Owner.objects.create(name='Legacy Only')
        cls.horse = Horse.objects.create(name='Old Timer')
        cls.row = HorseOwnership.objects.create(
            horse=cls.horse, owner=cls.owner, share_percentage=Decimal('50'),
            effective_from=timezone.localdate() - timedelta(days=900),
            effective_to=timezone.localdate() - timedelta(days=400), notes='Paid by her brother',
        )

    def setUp(self):
        self.admin = make_admin()
        self.client.force_login(self.admin)

    def test_a_legacy_row_alone_is_not_history(self):
        self.assertFalse(self.owner.has_history)
        self.assertEqual(self.owner.history_counts(), {})
        self.assertEqual(self.owner.legacy_ownership_count, 1)

    def test_the_delete_names_the_legacy_rows_and_takes_them(self):
        from core.models import HorseOwnership
        page = self.client.get(reverse('owner_detail', args=[self.owner.pk])).content.decode()
        self.assertIn('Delete owner', page)
        self.assertIn('1 dated ownership record from the old ownership table', page)
        self.client.post(reverse('owner_delete', args=[self.owner.pk]))
        self.assertFalse(Owner.objects.filter(pk=self.owner.pk).exists())
        self.assertFalse(HorseOwnership.objects.filter(pk=self.row.pk).exists())

    def test_an_owner_with_real_history_still_only_archives(self):
        from core.models import HorseOwnership
        OwnershipShare.objects.create(horse=self.horse, owner=self.owner, share_percentage=Decimal('100'))
        self.client.post(reverse('owner_delete', args=[self.owner.pk]))
        self.assertTrue(Owner.objects.filter(pk=self.owner.pk).exists())
        self.assertTrue(HorseOwnership.objects.filter(pk=self.row.pk).exists())

    def test_the_data_export_includes_the_legacy_rows(self):
        import io
        import zipfile

        from core import gdpr
        archive = zipfile.ZipFile(io.BytesIO(gdpr.export_owner(self.owner)))
        text = archive.read('earlier_ownership.csv').decode()
        self.assertIn('Old Timer', text)
        self.assertIn('Paid by her brother', text)
        self.assertIn('earlier_ownership.csv', archive.read('README.txt').decode())

    def test_erasing_clears_notes_on_shares_and_legacy_rows(self):
        from core import gdpr
        share = OwnershipShare.objects.create(
            horse=Horse.objects.create(name='Departed'), owner=self.owner,
            share_percentage=Decimal('100'), notes='Ring her husband')
        self.owner.is_archived = True
        self.owner.save()
        gdpr.erase_contact_details(self.owner)
        share.refresh_from_db()
        self.row.refresh_from_db()
        self.assertEqual(share.notes, '')
        self.assertEqual(self.row.notes, '')

    def test_the_admin_shows_the_rows_and_allows_no_change(self):
        self.admin.is_staff = self.admin.is_superuser = True
        self.admin.save()
        listing = self.client.get(reverse('admin:core_horseownership_changelist'))
        self.assertContains(listing, 'Old Timer')
        self.assertEqual(self.client.get(reverse('admin:core_horseownership_add')).status_code, 403)

    def test_the_check_command_reports_and_writes_a_csv(self):
        import os
        import tempfile
        from io import StringIO

        from django.core.management import call_command
        out = StringIO()
        path = os.path.join(tempfile.mkdtemp(), 'legacy.csv')
        call_command('check_legacy_ownership', '--csv', path, stdout=out)
        self.assertIn('1 legacy ownership row', out.getvalue())
        self.assertIn('Ended: history only', out.getvalue())
        with open(path, encoding='utf-8') as handle:
            self.assertIn('Old Timer', handle.read())

    def test_the_check_command_says_when_the_table_is_empty(self):
        from io import StringIO

        from django.core.management import call_command

        from core.models import HorseOwnership
        HorseOwnership.objects.all().delete()
        out = StringIO()
        call_command('check_legacy_ownership', stdout=out)
        self.assertIn('empty', out.getvalue())
