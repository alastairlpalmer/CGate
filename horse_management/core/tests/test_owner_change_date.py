"""A change of owners applies from a date.

Pre-launch review, money and records: ownership shares have no dates. A
change of owner pointed the whole open stay at the new owner, so the new
owner was billed for every day not yet invoiced, also the days before they
owned the horse. New co-owners were billed for the old owner's days, and
the old owner for nothing.

Now the ownership rows have "Owners change from" (today when empty). The
days before that date are billed to the owners as they were. The days
from it are billed to the new owners.
"""

from datetime import timedelta
from decimal import Decimal

from django.forms import FileField
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import (
    Horse, Location, LocationUsagePeriod, Owner, OwnershipShare, Placement, PlacementPayer, RateType,
)
from core.roles_testutils import make_admin
from core.services import PlacementService
from core.stables import StableService, add_stables, open_stay
from invoicing.models import Invoice
from invoicing.services import InvoiceService

RATE = Decimal('10.00')


class OwnerChangeBase(TestCase):
    """One horse on the yard since two months ago. The bills are for last month."""

    def setUp(self):
        self.client.force_login(make_admin())
        self.today = timezone.localdate()
        self.month_end = self.today.replace(day=1) - timedelta(days=1)     # last month
        self.month_start = self.month_end.replace(day=1)
        self.days_in_month = self.month_end.day
        self.arrived = self.month_start - timedelta(days=20)
        self.field = Location.objects.create(name='Top Paddock', site='Main')
        self.rate = RateType.objects.create(name='Grass', daily_rate=RATE)
        self.alice = Owner.objects.create(name='Alice Archer')
        self.ben = Owner.objects.create(name='Ben Brook')
        self.cara = Owner.objects.create(name='Cara Cole')
        self.horse = Horse.objects.create(name='Bramble')
        self.stay = Placement.objects.create(
            horse=self.horse, owner=self.alice, location=self.field, rate_type=self.rate, start_date=self.arrived,
        )
        self.url = reverse('horse_ownership', args=[self.horse.pk])

    def day(self, number):
        """Day ``number`` of last month."""
        return self.month_start.replace(day=number)

    def share(self, owner, pct, primary=False):
        return OwnershipShare.objects.create(
            horse=self.horse, owner=owner, share_percentage=pct, is_primary_contact=primary,
        )

    def post(self, rows, owners_from=None, url=None, extra=None):
        """``rows``: (saved share or None, owner, share %, primary, delete)."""
        data = {
            'ownership_shares-TOTAL_FORMS': str(len(rows)),
            'ownership_shares-INITIAL_FORMS': str(sum(1 for row in rows if row[0] is not None)),
            'ownership_shares-MIN_NUM_FORMS': '0',
            'ownership_shares-MAX_NUM_FORMS': '1000',
        }
        for i, (share, owner, pct, primary, delete) in enumerate(rows):
            if share is not None:
                data[f'ownership_shares-{i}-id'] = share.pk
            data[f'ownership_shares-{i}-owner'] = owner.pk
            data[f'ownership_shares-{i}-share_percentage'] = pct
            data[f'ownership_shares-{i}-notes'] = ''
            if primary:
                data[f'ownership_shares-{i}-is_primary_contact'] = 'on'
            if delete:
                data[f'ownership_shares-{i}-DELETE'] = 'on'
        if owners_from is not None:
            data['owners_from'] = owners_from.isoformat() if hasattr(owners_from, 'isoformat') else owners_from
        data.update(extra or {})
        return self.client.post(url or self.url, data, follow=True)

    def stays(self):
        return [
            (p.start_date, p.end_date, p.owner.name)
            for p in Placement.objects.filter(horse=self.horse).order_by('start_date')
        ]

    def payers(self, placement):
        return sorted((row.owner.name, row.share_percentage) for row in placement.payers.all())

    def bill_last_month(self):
        """The monthly run for last month: ``{owner name: invoice total}``."""
        InvoiceService.generate_monthly_invoices(self.month_start.year, self.month_start.month)
        return {
            invoice.owner.name: invoice.total
            for invoice in Invoice.objects.filter(period_start=self.month_start)
        }

    def full_month(self):
        return RATE * self.days_in_month


class OneOwnerToAnotherTests(OwnerChangeBase):
    def setUp(self):
        super().setUp()
        self.alice_share = self.share(self.alice, 100, primary=True)

    def sell_to_ben(self, owners_from):
        return self.post([
            (self.alice_share, self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=owners_from)

    def test_each_owner_is_billed_for_their_own_days(self):
        self.sell_to_ben(self.day(20))
        self.assertEqual(self.bill_last_month(), {
            'Alice Archer': RATE * 19,
            'Ben Brook': RATE * (self.days_in_month - 19),
        })

    def test_the_stay_becomes_two_stays_at_the_date(self):
        response = self.sell_to_ben(self.day(20))
        self.assertEqual(self.stays(), [
            (self.arrived, self.day(19), 'Alice Archer'),
            (self.day(20), None, 'Ben Brook'),
        ])
        self.stay.refresh_from_db()
        self.assertEqual(self.payers(self.stay), [('Alice Archer', Decimal('100.00'))])
        self.assertFalse(Placement.objects.get(end_date__isnull=True).payers.exists())
        self.assertContains(response, 'is billed to Ben Brook. The days before that stay with the owners as they were.')

    def test_with_no_date_the_change_is_from_today(self):
        self.sell_to_ben(None)
        self.assertEqual(self.stays(), [
            (self.arrived, self.today - timedelta(days=1), 'Alice Archer'),
            (self.today, None, 'Ben Brook'),
        ])
        # Last month is all Alice's: Ben owned nothing then.
        self.assertEqual(self.bill_last_month(), {'Alice Archer': self.full_month()})

    def test_the_same_place_rate_and_notes(self):
        self.stay.notes = 'Cribs: no wood in the field'
        self.stay.expected_departure = self.today + timedelta(days=30)
        self.stay.save()
        self.sell_to_ben(self.day(20))
        new = Placement.objects.get(horse=self.horse, end_date__isnull=True)
        self.assertEqual((new.location, new.rate_type, new.notes), (self.field, self.rate, self.stay.notes))
        self.assertEqual(new.expected_departure, self.today + timedelta(days=30))

    def test_a_date_in_the_future_is_refused(self):
        response = self.sell_to_ben(self.today + timedelta(days=1))
        self.assertContains(response, "can&#x27;t change from a date in the future")
        self.assertEqual(self.stays(), [(self.arrived, None, 'Alice Archer')])
        self.assertEqual(self.horse.ownership_shares.get().owner, self.alice)

    def test_a_date_that_is_not_a_date_is_refused(self):
        response = self.sell_to_ben('next week')
        self.assertContains(response, 'Enter the date the owners change from')
        self.assertEqual(self.horse.ownership_shares.get().owner, self.alice)

    def test_days_on_an_invoice_do_not_change_owner(self):
        invoice = InvoiceService.create_invoice(self.alice, self.month_start, self.month_end)
        response = self.sell_to_ben(self.day(20))
        self.assertContains(response, f'is on an invoice up to {self.month_end.day} ')
        self.assertContains(response, invoice.invoice_number)
        self.assertContains(response, 'cancel that invoice first')
        self.assertEqual(self.stays(), [(self.arrived, None, 'Alice Archer')])
        self.assertEqual(self.horse.ownership_shares.get().owner, self.alice)
        self.assertFalse(PlacementPayer.objects.exists())

    def test_the_day_after_the_invoice_is_allowed(self):
        InvoiceService.create_invoice(self.alice, self.month_start, self.month_end)
        first = self.month_end + timedelta(days=1)
        self.sell_to_ben(first)
        self.assertEqual(self.stays()[-1], (first, None, 'Ben Brook'))

    def test_a_cancelled_invoice_does_not_block(self):
        invoice = InvoiceService.create_invoice(self.alice, self.month_start, self.month_end)
        Invoice.objects.filter(pk=invoice.pk).update(status=Invoice.Status.CANCELLED)
        self.sell_to_ben(self.day(20))
        self.assertEqual(len(self.stays()), 2)

    def test_a_stay_that_starts_on_the_date_is_not_cut(self):
        response = self.sell_to_ben(self.arrived)
        self.assertEqual(self.stays(), [(self.arrived, None, 'Ben Brook')])
        self.assertFalse(PlacementPayer.objects.exists())
        self.assertContains(response, 'The current stay is now billed to Ben Brook.')

    def test_invoices_from_before_the_change_still_match_the_stays(self):
        """Livery check finds nothing to add: the change did not touch invoiced days."""
        from invoicing import adjustments
        InvoiceService.create_invoice(self.alice, self.arrived, self.month_start - timedelta(days=1))
        self.sell_to_ben(self.day(20))
        self.bill_last_month()
        self.assertEqual(adjustments.shortfalls(), [])

    def test_a_second_change_keeps_the_first(self):
        self.sell_to_ben(self.day(10))
        ben_share = self.horse.ownership_shares.get()
        self.post([
            (ben_share, self.ben, '100', True, True),
            (None, self.cara, '100', True, False),
        ], owners_from=self.day(20))
        self.assertEqual(self.bill_last_month(), {
            'Alice Archer': RATE * 9,
            'Ben Brook': RATE * 10,
            'Cara Cole': RATE * (self.days_in_month - 19),
        })

    def test_a_change_dated_before_a_move_inside_the_yard(self):
        """The change is recorded late, after the horse moved to another field."""
        other = Location.objects.create(name='Long Meadow', site='Main')
        PlacementService.move_horse(self.horse, new_location=other, move_date=self.day(15))
        self.sell_to_ben(self.day(10))
        self.assertEqual(self.stays(), [
            (self.arrived, self.day(9), 'Alice Archer'),
            (self.day(10), self.day(14), 'Ben Brook'),
            (self.day(15), None, 'Ben Brook'),
        ])
        self.assertEqual(self.bill_last_month(), {
            'Alice Archer': RATE * 9,
            'Ben Brook': RATE * (self.days_in_month - 9),
        })

    def test_the_horse_edit_page_does_not_change_owners(self):
        # One place changes owners: the Owners pop-up (UI review, Dec 2026).
        # Rows posted to the edit page are ignored; the page links to the pop-up.
        from core.forms import HorseForm
        form = HorseForm(instance=self.horse)
        horse_fields = {}
        for name, field in form.fields.items():
            value = form[name].value()
            if value is None or value is False or isinstance(field, FileField):
                continue
            horse_fields[name] = 'on' if value is True else value
        self.post([
            (self.alice_share, self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=self.day(20), url=reverse('horse_update', args=[self.horse.pk]), extra=horse_fields)
        self.assertEqual(self.stays(), [(self.arrived, None, 'Alice Archer')])
        page = self.client.get(reverse('horse_update', args=[self.horse.pk])).content.decode()
        self.assertIn('data-testid="change-owners"', page)
        self.assertNotIn('name="owners_from"', page)

    def test_the_pages_show_the_date_box(self):
        popup = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
        for extra in ({}, popup):
            page = self.client.get(reverse('horse_ownership', args=[self.horse.pk]), **extra)
            self.assertContains(page, 'name="owners_from"')
            self.assertContains(page, f'value="{self.today.isoformat()}"')
        self.assertNotContains(self.client.get(reverse('horse_create')), 'name="owners_from"')


class SameOwnersTests(OwnerChangeBase):
    """A save that leaves the same people paying changes no stay."""

    def test_the_first_share_for_the_owner_of_the_stay(self):
        self.post([(None, self.alice, '100', True, False)])
        self.assertEqual(self.stays(), [(self.arrived, None, 'Alice Archer')])
        self.assertFalse(PlacementPayer.objects.exists())

    def test_saving_the_rows_as_they_are(self):
        a = self.share(self.alice, 60, primary=True)
        b = self.share(self.ben, 40)
        response = self.post([(a, self.alice, '60', True, False), (b, self.ben, '40', False, False)])
        self.assertEqual(self.stays(), [(self.arrived, None, 'Alice Archer')])
        self.assertFalse(PlacementPayer.objects.exists())
        self.assertContains(response, 'Owners of Bramble saved.')
        self.assertNotContains(response, 'is billed to')

    def test_a_horse_with_no_stay(self):
        Placement.objects.all().delete()
        self.post([(None, self.ben, '100', True, False)])
        self.assertEqual(self.horse.ownership_shares.get().owner, self.ben)
        self.assertFalse(PlacementPayer.objects.exists())


class CoOwnerTests(OwnerChangeBase):
    def test_one_owner_to_two(self):
        """The old owner pays the days before; the two new owners split the rest."""
        alice = self.share(self.alice, 100, primary=True)
        self.post([
            (alice, self.alice, '100', True, True),
            (None, self.ben, '50', True, False),
            (None, self.cara, '50', False, False),
        ], owners_from=self.day(10))
        rest = RATE * (self.days_in_month - 9)
        self.assertEqual(self.bill_last_month(), {
            'Alice Archer': RATE * 9, 'Ben Brook': rest / 2, 'Cara Cole': rest / 2,
        })

    def test_the_old_owners_invoice_first_does_not_stop_the_new_owners(self):
        """An invoice counts for its whole period. The old owner's invoice
        for the first 9 days must not leave the new owners unbilled."""
        alice = self.share(self.alice, 100, primary=True)
        self.post([
            (alice, self.alice, '100', True, True),
            (None, self.ben, '50', True, False),
            (None, self.cara, '50', False, False),
        ], owners_from=self.day(10))
        rest = RATE * (self.days_in_month - 9)
        totals = [
            InvoiceService.create_invoice(owner, self.month_start, self.month_end).total
            for owner in (self.alice, self.ben, self.cara)
        ]
        self.assertEqual(totals, [RATE * 9, rest / 2, rest / 2])

    def test_new_shares_between_co_owners(self):
        """60/40 becomes 50/50 with a new co-owner. Nothing is lost or billed twice."""
        alice = self.share(self.alice, 60, primary=True)
        ben = self.share(self.ben, 40)
        self.post([
            (alice, self.alice, '50', True, False),
            (ben, self.ben, '40', False, True),
            (None, self.cara, '50', False, False),
        ], owners_from=self.day(20))
        before, after = RATE * 19, RATE * (self.days_in_month - 19)
        totals = self.bill_last_month()
        self.assertEqual(totals, {
            'Alice Archer': before * Decimal('0.6') + after / 2,
            'Ben Brook': before * Decimal('0.4'),
            'Cara Cole': after / 2,
        })
        self.assertEqual(sum(totals.values()), self.full_month())
        self.stay.refresh_from_db()
        self.assertEqual(self.payers(self.stay), [('Alice Archer', Decimal('60.00')), ('Ben Brook', Decimal('40.00'))])

    def test_an_owner_who_left_is_still_invoiced(self):
        alice = self.share(self.alice, 60, primary=True)
        ben = self.share(self.ben, 40)
        self.post([
            (alice, self.alice, '100', True, False),
            (ben, self.ben, '40', False, True),
        ], owners_from=self.day(20))
        owners = InvoiceService.get_owners_for_billing(self.month_start, self.month_end)
        self.assertIn(self.ben, owners)
        self.assertEqual(self.bill_last_month()['Ben Brook'], RATE * 19 * Decimal('0.4'))

    def test_two_owners_to_one(self):
        alice = self.share(self.alice, 50, primary=True)
        ben = self.share(self.ben, 50)
        self.post([
            (alice, self.alice, '50', True, True),
            (ben, self.ben, '100', True, False),
        ], owners_from=self.day(20))
        self.assertEqual(self.bill_last_month(), {
            'Alice Archer': RATE * 19 / 2,
            'Ben Brook': RATE * 19 / 2 + RATE * (self.days_in_month - 19),
        })

    def test_days_an_earlier_owner_paid_in_full_are_not_billed_again(self):
        """Old data: the shares were added with no date, after Alice had paid
        for the first weeks alone. A later change of owners must not bill
        those weeks again to a co-owner who has no invoice for them."""
        first_weeks_end = self.month_start - timedelta(days=1)
        InvoiceService.create_invoice(self.alice, self.arrived, first_weeks_end)
        ben = self.share(self.ben, 60, primary=True)       # as the old screen did:
        cara = self.share(self.cara, 40)                    # shares with no date,
        Placement.objects.filter(pk=self.stay.pk).update(owner=self.ben)   # and the stay repointed
        self.post([
            (ben, self.ben, '100', True, False),
            (cara, self.cara, '40', False, True),
        ], owners_from=self.day(20))
        invoice = InvoiceService.create_invoice(self.cara, self.arrived, self.month_end)
        self.assertEqual(invoice.total, RATE * 19 * Decimal('0.4'))

    def test_pennies_go_to_the_primary_owner_of_that_time(self):
        """Three owners of a third each, then one owner. The old thirds add up."""
        self.rate.daily_rate = Decimal('10.01')
        self.rate.save()
        self.rate.prices.all().update(daily_rate=Decimal('10.01'))
        a = self.share(self.alice, Decimal('33.34'), primary=True)
        b = self.share(self.ben, Decimal('33.33'))
        c = self.share(self.cara, Decimal('33.33'))
        self.post([
            (a, self.alice, '100', True, False),
            (b, self.ben, '33.33', False, True),
            (c, self.cara, '33.33', False, True),
        ], owners_from=self.day(20))
        totals = self.bill_last_month()
        self.assertEqual(sum(totals.values()), Decimal('10.01') * self.days_in_month)
        self.assertEqual(totals['Ben Brook'], totals['Cara Cole'])


class OtherRecordsTests(OwnerChangeBase):
    def test_the_field_history_is_not_changed(self):
        """The horse did not leave the field: no rest, no new arrival."""
        self.share(self.alice, 100, primary=True)
        before = list(LocationUsagePeriod.objects.values_list('location', 'usage', 'start_date', 'end_date'))
        self.post([
            (self.horse.ownership_shares.get(), self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=self.day(20))
        self.assertEqual(
            list(LocationUsagePeriod.objects.values_list('location', 'usage', 'start_date', 'end_date')), before,
        )
        self.horse.refresh_from_db()
        self.assertTrue(self.horse.is_active)

    def test_the_horse_keeps_its_stable(self):
        barn = Location.objects.create(name='Top Barn', site='Main', location_type='barn', layout='aisle')
        add_stables(barn, 4)
        PlacementService.move_horse(self.horse, new_location=barn, move_date=self.day(1))
        StableService.assign(self.horse, barn.stables.get(label='2'), self.day(1))
        alice = self.share(self.alice, 100, primary=True)
        self.post([
            (alice, self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=self.day(20))
        stay = open_stay(self.horse)
        self.assertIsNotNone(stay)
        self.assertEqual((stay.stable.label, stay.start_date), ('2', self.day(1)))

    def test_correcting_the_owner_of_an_earlier_stay_changes_who_pays(self):
        """The stay form can correct a past stay's owner. The payer follows."""
        alice = self.share(self.alice, 100, primary=True)
        self.post([
            (alice, self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=self.day(20))
        self.stay.refresh_from_db()
        self.client.post(reverse('placement_update', args=[self.stay.pk]), {
            'horse': self.horse.pk, 'owner': self.cara.pk, 'location': self.field.pk,
            'rate_type': self.rate.pk, 'start_date': self.stay.start_date.isoformat(),
            'end_date': self.stay.end_date.isoformat(), 'expected_departure': '', 'notes': '',
        })
        self.assertEqual(self.payers(self.stay), [('Cara Cole', Decimal('100.00'))])
        self.assertEqual(self.bill_last_month(), {
            'Cara Cole': RATE * 19, 'Ben Brook': RATE * (self.days_in_month - 19),
        })

    def test_an_owner_with_a_share_of_an_earlier_stay_has_history(self):
        alice = self.share(self.alice, 60, primary=True)
        ben = self.share(self.ben, 40)
        self.post([
            (alice, self.alice, '100', True, False),
            (ben, self.ben, '40', False, True),
        ], owners_from=self.day(20))
        self.assertFalse(self.ben.ownership_shares.exists())
        self.assertTrue(self.ben.has_history)
        self.assertIn('earlier stays they pay a share of', self.ben.history_counts())


class ChargeTests(OwnerChangeBase):
    """A charge dated before the change is billed to the owners as they were.

    Most charges are split by ownership: the invoice run bills them by the
    horse's shares on the day the invoice is made. So a farrier visit from
    before a sale went on the new owner's invoice.
    """

    def charge(self, day, amount, **more):
        from billing.models import ExtraCharge
        return ExtraCharge.objects.create(
            horse=self.horse, owner=more.pop('owner', self.alice), charge_type='farrier',
            date=self.day(day), description='Full set', amount=Decimal(amount), **more,
        )

    def lines(self, owner):
        """``{charge description: amount}`` of the owner's invoice for last month, charges only."""
        invoice = Invoice.objects.get(owner=owner, period_start=self.month_start)
        return {
            (item.charge.date.day, item.line_total)
            for item in invoice.line_items.filter(charge__isnull=False)
        }

    def test_one_owner_to_another(self):
        alice = self.share(self.alice, 100, primary=True)
        before = self.charge(10, '90.00')
        after = self.charge(25, '35.00')
        self.post([
            (alice, self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=self.day(20))
        self.assertEqual(self.bill_last_month(), {
            'Alice Archer': RATE * 19 + Decimal('90.00'),
            'Ben Brook': RATE * (self.days_in_month - 19) + Decimal('35.00'),
        })
        self.assertEqual(self.lines(self.alice), {(10, Decimal('90.00'))})
        self.assertEqual(self.lines(self.ben), {(25, Decimal('35.00'))})
        for charge in (before, after):
            charge.refresh_from_db()
            self.assertTrue(charge.invoiced)

    def test_new_shares_between_co_owners(self):
        alice = self.share(self.alice, 60, primary=True)
        ben = self.share(self.ben, 40)
        self.charge(10, '100.00')
        self.charge(25, '100.00')
        self.post([
            (alice, self.alice, '50', True, False),
            (ben, self.ben, '40', False, True),
            (None, self.cara, '50', False, False),
        ], owners_from=self.day(20))
        self.bill_last_month()
        self.assertEqual(self.lines(self.alice), {(10, Decimal('60.00')), (25, Decimal('50.00'))})
        self.assertEqual(self.lines(self.ben), {(10, Decimal('40.00'))})
        self.assertEqual(self.lines(self.cara), {(25, Decimal('50.00'))})
        from billing.models import ExtraCharge
        self.assertFalse(ExtraCharge.objects.filter(invoiced=False).exists())

    def test_a_charge_one_co_owner_has_paid_for_already(self):
        """Alice's part is on an invoice. Ben's part is not, and stays Ben's."""
        alice = self.share(self.alice, 60, primary=True)
        ben = self.share(self.ben, 40)
        charge = self.charge(10, '100.00')
        InvoiceService.create_invoice(self.alice, self.month_start, self.day(12))
        charge.refresh_from_db()
        self.assertFalse(charge.invoiced)         # Ben is not billed yet
        self.post([
            (alice, self.alice, '50', True, False),
            (ben, self.ben, '40', False, True),
            (None, self.cara, '50', False, False),
        ], owners_from=self.day(20))
        self.bill_last_month()
        charge.refresh_from_db()
        self.assertTrue(charge.invoiced)
        billed = sorted(
            (item.invoice.owner.name, item.line_total) for item in charge.invoice_items.all()
        )
        self.assertEqual(billed, [('Alice Archer', Decimal('60.00')), ('Ben Brook', Decimal('40.00'))])

    def test_a_charge_for_one_named_owner_is_not_changed(self):
        alice = self.share(self.alice, 100, primary=True)
        self.charge(10, '90.00', owner=self.cara, split_by_ownership=False)
        self.post([
            (alice, self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=self.day(20))
        self.bill_last_month()
        self.assertEqual(self.lines(self.cara), {(10, Decimal('90.00'))})

    def test_a_horse_that_had_no_shares(self):
        """The charge's own owner paid before the change, and still does."""
        self.charge(10, '90.00')
        self.post([(None, self.ben, '100', True, False)], owners_from=self.day(20))
        self.bill_last_month()
        self.assertEqual(self.lines(self.alice), {(10, Decimal('90.00'))})
        self.assertEqual(self.lines(self.ben), set())

    def test_a_charge_in_recently_deleted_keeps_its_owner_when_restored(self):
        alice = self.share(self.alice, 100, primary=True)
        from billing.models import ExtraCharge
        pk = self.charge(10, '90.00').pk
        ExtraCharge.objects.get(pk=pk).soft_delete()
        self.post([
            (alice, self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=self.day(20))
        ExtraCharge.all_objects.get(pk=pk).restore()
        self.bill_last_month()
        self.assertEqual(self.lines(self.alice), {(10, Decimal('90.00'))})

    def test_a_move_with_a_new_owner_keeps_earlier_charges_with_the_old_owner(self):
        """The Move form can give the horse to another owner."""
        self.share(self.alice, 100, primary=True)
        self.charge(10, '90.00')
        other = Location.objects.create(name='Long Meadow', site='Main')
        PlacementService.move_horse(self.horse, new_location=other, move_date=self.day(20), new_owner=self.ben)
        self.charge(25, '35.00', owner=self.ben)
        self.assertEqual(self.horse.ownership_shares.get().owner, self.ben)
        self.assertEqual(self.bill_last_month(), {
            'Alice Archer': RATE * 19 + Decimal('90.00'),
            'Ben Brook': RATE * (self.days_in_month - 19) + Decimal('35.00'),
        })

    def test_a_move_with_the_same_owner_keeps_nothing(self):
        from billing.models import ChargePayer
        self.share(self.alice, 100, primary=True)
        self.charge(10, '90.00')
        other = Location.objects.create(name='Long Meadow', site='Main')
        PlacementService.move_horse(self.horse, new_location=other, move_date=self.day(20))
        self.assertFalse(ChargePayer.objects.exists())

    def test_an_owner_with_only_a_charge_to_pay_is_invoiced(self):
        """No stay in the month for Ben, only his part of an earlier charge."""
        alice = self.share(self.alice, 60, primary=True)
        ben = self.share(self.ben, 40)
        self.charge(10, '100.00')
        InvoiceService.create_invoice(self.ben, self.arrived, self.month_start - timedelta(days=1))
        Placement.objects.filter(pk=self.stay.pk).update(start_date=self.month_start + timedelta(days=14))
        # The stay starts on the 15th; the charge is from the 10th, before any stay in the month.
        self.post([
            (alice, self.alice, '100', True, False),
            (ben, self.ben, '40', False, True),
        ], owners_from=self.day(12))
        owners = InvoiceService.get_owners_for_billing(self.month_start, self.month_end)
        self.assertIn(self.ben, owners)
        self.bill_last_month()
        self.assertEqual(self.lines(self.ben), {(10, Decimal('40.00'))})
