"""Change Owner in the bulk bar: many horses go to one owner, from a date.

The billing rules are those of one horse (test_owner_change_date.py). These
tests are about the group: which horses change, and that a refusal changes
none of them.
"""

from datetime import timedelta
from decimal import Decimal

from django.urls import reverse

from core.models import Horse, Owner, OwnershipShare, Placement
from core.roles_testutils import make_user_with_access
from core.tests.test_owner_change_date import RATE, OwnerChangeBase
from invoicing.services import InvoiceService


class BulkOwnerChangeTests(OwnerChangeBase):
    """Bramble and Clover are Alice's. Dandy is Alice's and Cara's."""

    def setUp(self):
        super().setUp()
        self.share(self.alice, 100, primary=True)
        self.clover = self.add_horse('Clover', (self.alice, 100))
        self.dandy = self.add_horse('Dandy', (self.alice, 60), (self.cara, 40))

    def add_horse(self, name, *shares):
        horse = Horse.objects.create(name=name)
        for i, (owner, pct) in enumerate(shares):
            OwnershipShare.objects.create(
                horse=horse, owner=owner, share_percentage=pct, is_primary_contact=i == 0)
        Placement.objects.create(
            horse=horse, owner=self.alice, location=self.field, rate_type=self.rate, start_date=self.arrived)
        return horse

    def sheet(self, *horses):
        return self.client.get(reverse('bulk_health_form'), {
            'action_type': 'owner', 'horse_ids': [h.pk for h in horses]})

    def give(self, horses, owner, day=None, picked=None, **extra):
        return self.client.post(reverse('bulk_health_apply'), {
            'action_type': 'owner',
            'horse_ids': [h.pk for h in horses],
            'picked': [h.pk for h in (horses if picked is None else picked)],
            'new_owner': getattr(owner, 'pk', owner),
            'from_date': (day or self.today).isoformat(),
            **extra,
        })

    def owners(self, horse):
        return [(s.owner.name, s.share_percentage) for s in horse.ownership_shares.primary_first()]

    def test_the_bar_offers_it(self):
        self.assertContains(self.client.get(reverse('horse_list')), '<option value="owner">Change Owner</option>', html=True)

    def test_the_sheet_shows_each_owner_and_leaves_co_owned_horses_unticked(self):
        response = self.sheet(self.horse, self.dandy)
        self.assertContains(response, 'Now: Alice Archer 60%, Cara Cole 40%')
        self.assertEqual(response.context['picked_ids'], [str(self.horse.pk)])
        self.assertContains(response, f'value="{self.today.isoformat()}"')

    def test_each_owner_is_billed_for_their_own_days(self):
        response = self.give([self.horse, self.clover], self.ben, self.day(20))
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response['HX-Trigger'], 'popup:saved')
        for horse in (self.horse, self.clover):
            self.assertEqual(self.owners(horse), [('Ben Brook', Decimal('100.00'))])
        self.dandy.placements.all().delete()
        self.assertEqual(self.bill_last_month(), {
            'Alice Archer': 2 * RATE * 19,
            'Ben Brook': 2 * RATE * (self.days_in_month - 19),
        })

    def test_only_ticked_horses_change(self):
        self.give([self.horse, self.clover], self.ben, picked=[self.clover])
        self.assertEqual(self.owners(self.horse), [('Alice Archer', Decimal('100.00'))])
        self.assertEqual(self.owners(self.clover), [('Ben Brook', Decimal('100.00'))])

    def test_a_ticked_co_owned_horse_goes_to_the_new_owner(self):
        self.give([self.dandy], self.ben, self.day(20))
        self.assertEqual(self.owners(self.dandy), [('Ben Brook', Decimal('100.00'))])
        first = self.dandy.placements.order_by('start_date').first()
        self.assertEqual(self.payers(first), [('Alice Archer', Decimal('60.00')), ('Cara Cole', Decimal('40.00'))])

    def test_a_co_owner_can_take_the_whole_horse(self):
        self.give([self.dandy], self.cara)
        self.assertEqual(self.owners(self.dandy), [('Cara Cole', Decimal('100.00'))])
        self.assertTrue(self.dandy.ownership_shares.get().is_primary_contact)

    def test_an_invoiced_horse_stops_the_whole_group(self):
        """Clover is on an invoice for the month; Bramble is not."""
        Placement.objects.filter(horse__in=[self.horse, self.dandy]).delete()
        invoice = InvoiceService.create_invoice(self.alice, self.month_start, self.month_end)
        response = self.give([self.horse, self.clover], self.ben, self.day(20))
        self.assertContains(response, 'Livery for Clover is on an invoice up to')
        self.assertContains(response, invoice.invoice_number)
        self.assertEqual(self.owners(self.horse), [('Alice Archer', Decimal('100.00'))])
        self.assertEqual(self.owners(self.clover), [('Alice Archer', Decimal('100.00'))])
        self.assertEqual(self.give([self.horse, self.clover], self.ben, self.month_end + timedelta(days=1)).status_code, 204)

    def test_a_failure_part_way_changes_nothing_and_adds_no_owner(self):
        from unittest.mock import patch

        from django.core.exceptions import ValidationError

        from core.services import PlacementService
        real = PlacementService.give_to_owner

        def second_fails(horse, *args):
            if horse == self.clover:
                raise ValidationError('No.')
            return real(horse, *args)

        with patch.object(PlacementService, 'give_to_owner', side_effect=second_fails):
            response = self.give([self.horse, self.clover], '__new__', new_owner_new='Dora Dean')
        self.assertContains(response, 'Clover: No.')
        self.assertEqual(self.owners(self.horse), [('Alice Archer', Decimal('100.00'))])
        self.assertFalse(Owner.objects.filter(name='Dora Dean').exists())

    def test_a_new_owner_can_be_added(self):
        self.give([self.horse, self.clover], '__new__', new_owner_new='Dora Dean')
        self.assertEqual(self.owners(self.clover), [('Dora Dean', Decimal('100.00'))])
        self.assertEqual(Owner.objects.filter(name='Dora Dean').count(), 1)

    def test_a_date_in_the_future_and_no_horse_ticked_are_refused(self):
        self.assertContains(self.give([self.horse], self.ben, self.today + timedelta(days=1)), 'from a date in the future')
        self.assertContains(self.give([self.horse], self.ben, picked=[]), 'Tick at least one horse')
        self.assertEqual(self.owners(self.horse), [('Alice Archer', Decimal('100.00'))])

    def test_owners_changed_by_someone_else_since_the_sheet_opened(self):
        seen = {f'seen_{self.horse.pk}': f'{self.cara.pk}:100.00'}
        self.assertContains(self.give([self.horse], self.ben, **seen), 'Someone changed the owners of Bramble')
        self.assertEqual(self.owners(self.horse), [('Alice Archer', Decimal('100.00'))])
        seen = {f'seen_{self.horse.pk}': f'{self.alice.pk}:100.00'}
        self.assertEqual(self.give([self.horse], self.ben, **seen).status_code, 204)

    def test_a_horse_the_owner_has_already_is_not_changed(self):
        self.give([self.horse], self.alice, self.day(20))
        self.assertEqual(self.stays(), [(self.arrived, None, 'Alice Archer')])

    def test_changing_back_from_the_same_date_restores_the_bills(self):
        """The way to correct a wrong choice."""
        self.give([self.horse], self.ben, self.day(20))
        self.give([self.horse], self.alice, self.day(20))
        Placement.objects.exclude(horse=self.horse).delete()
        self.assertEqual(self.bill_last_month(), {'Alice Archer': self.full_month()})

    def test_it_needs_full_access_to_horses(self):
        self.client.force_login(make_user_with_access(horses='view', health='full'))
        self.assertNotContains(self.client.get(reverse('horse_list')), 'value="owner"')
        self.assertEqual(self.sheet(self.horse).status_code, 403)
        self.assertEqual(self.give([self.horse], self.ben).status_code, 403)
        self.assertEqual(self.owners(self.horse), [('Alice Archer', Decimal('100.00'))])

    def test_the_sheet_does_not_ask_more_of_the_database_for_more_horses(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        self.sheet(self.horse)
        with CaptureQueriesContext(connection) as one:
            self.sheet(self.horse)
        with CaptureQueriesContext(connection) as three:
            self.sheet(self.horse, self.clover, self.dandy)
        self.assertEqual(len(three), len(one))
