"""Livery that an issued invoice missed (pre-launch review, blocker 4).

A stay recorded after that month's invoice, or a back-dated move to a
dearer rate, was never billed: the monthly run skipped the covered days
and a manual invoice for them was refused.
"""

from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from billing.models import ExtraCharge
from core.models import Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from core.services import PlacementService
from invoicing import adjustments
from invoicing.services import InvoiceService

JUNE = (date(2026, 6, 1), date(2026, 6, 30))
JULY = (date(2026, 7, 1), date(2026, 7, 31))


class LiveryCheckTests(TestCase):
    def setUp(self):
        self.owner = Owner.objects.create(name='Anna', email='anna@example.com')
        self.grass = RateType.objects.create(name='Grass', daily_rate=Decimal('10.00'))
        self.stable = RateType.objects.create(name='Stable', daily_rate=Decimal('20.00'))
        self.field = Location.objects.create(site='Colgate', name='Top Field')
        self.barn = Location.objects.create(site='Colgate', name='Barn')
        self.ghost = Horse.objects.create(name='Ghost')
        Placement.objects.create(
            horse=self.ghost, owner=self.owner, location=self.field, rate_type=self.grass,
            start_date=date(2026, 6, 1),
        )
        self.june = InvoiceService.create_invoice(self.owner, *JUNE)

    def test_nothing_to_add_when_no_stay_changed(self):
        self.assertEqual(adjustments.shortfalls(), [])

    def test_a_stay_recorded_after_the_invoice_is_found_and_billed_next(self):
        late = Horse.objects.create(name='Late')
        Placement.objects.create(
            horse=late, owner=self.owner, location=self.field, rate_type=self.grass,
            start_date=date(2026, 6, 19),
        )
        # The monthly run and a manual invoice both skip June: it is covered.
        self.assertEqual(InvoiceService.uncovered_periods(self.owner, *JUNE), [])
        [item] = adjustments.shortfalls()
        self.assertEqual((item.invoice, item.horse, item.amount), (self.june, late, Decimal('120.00')))

        charge = adjustments.add_charge(self.june.pk, late.pk)
        self.assertEqual(charge.amount, Decimal('120.00'))
        self.assertEqual(charge.adjusts_invoice, self.june)
        self.assertEqual(adjustments.shortfalls(), [])
        self.assertIsNone(adjustments.add_charge(self.june.pk, late.pk))

        # The charge is dated today, so the next invoice made bills it.
        from django.utils import timezone
        today = timezone.localdate()
        nxt = InvoiceService.create_invoice(self.owner, JULY[0], today)
        self.assertTrue(nxt.line_items.filter(charge=charge).exists())

    def _late_stay_with_adjustment(self):
        late = Horse.objects.create(name='Late')
        Placement.objects.create(
            horse=late, owner=self.owner, location=self.field, rate_type=self.grass,
            start_date=date(2026, 6, 19),
        )
        return adjustments.add_charge(self.june.pk, late.pk)

    def assertJuneBilledOnce(self):
        new = InvoiceService.create_invoice(self.owner, *JUNE)
        self.assertEqual(new.total, Decimal('420.00'))    # Ghost 30 days, Late 12 days
        self.assertEqual(InvoiceService.get_unbilled_charges(self.owner, date(2099, 1, 1)), [])
        self.assertEqual(adjustments.shortfalls(), [])

    def test_a_cancelled_invoice_takes_its_unbilled_adjustment_with_it(self):
        charge = self._late_stay_with_adjustment()
        self.client.force_login(make_admin())
        self.client.post(reverse('invoice_update', args=[self.june.pk]), {
            'status': 'cancelled', 'payment_terms_days': '30', 'due_date': '2026-07-30',
        })
        self.june.refresh_from_db()
        self.assertEqual(self.june.status, 'cancelled')
        self.assertTrue(ExtraCharge.all_objects.get(pk=charge.pk).is_deleted)
        self.assertJuneBilledOnce()

    def test_a_deleted_draft_takes_its_unbilled_adjustment_with_it(self):
        self._late_stay_with_adjustment()
        self.client.force_login(make_admin())
        self.client.post(reverse('invoice_delete', args=[self.june.pk]))
        self.assertJuneBilledOnce()

    def test_an_adjustment_that_is_on_an_invoice_stays(self):
        charge = self._late_stay_with_adjustment()
        InvoiceService.create_invoice(self.owner, JULY[0], charge.date)
        self.june.release_extra_charges()
        self.assertFalse(ExtraCharge.all_objects.get(pk=charge.pk).is_deleted)

    def test_a_back_dated_move_to_a_dearer_rate_is_found(self):
        PlacementService.move_horse(
            self.ghost, new_location=self.barn, move_date=date(2026, 6, 16), new_rate_type=self.stable,
        )
        [item] = adjustments.shortfalls()
        self.assertEqual(item.billed, Decimal('300.00'))
        self.assertEqual(item.due, Decimal('450.00'))
        self.assertEqual(item.amount, Decimal('150.00'))

    def test_another_owners_changed_stay_does_not_check_this_invoice(self):
        # The invoice list runs this check on every load. A stay of another
        # owner, edited after Anna's June invoice, used to make that invoice
        # a candidate, and her livery was worked out again for nothing.
        other = Owner.objects.create(name='Ben', email='ben@example.com')
        Placement.objects.create(
            horse=Horse.objects.create(name='Bolt'), owner=other, location=self.field,
            rate_type=self.grass, start_date=date(2026, 6, 1),
        )
        self.assertNotIn(self.june, list(adjustments._candidate_invoices()))

    def test_a_co_owners_changed_stay_is_still_checked(self):
        # A co-owned horse's stay is in the other owner's name, but Anna
        # is billed her share of it, so her invoice is checked.
        from core.models import OwnershipShare

        other = Owner.objects.create(name='Ben', email='ben@example.com')
        shared = Horse.objects.create(name='Shared')
        OwnershipShare.objects.create(horse=shared, owner=other, share_percentage=Decimal('50.00'), is_primary_contact=True)
        OwnershipShare.objects.create(horse=shared, owner=self.owner, share_percentage=Decimal('50.00'))
        Placement.objects.create(
            horse=shared, owner=other, location=self.field, rate_type=self.grass,
            start_date=date(2026, 6, 21),
        )
        [item] = adjustments.shortfalls(owner=self.owner)
        self.assertEqual((item.invoice, item.horse, item.amount), (self.june, shared, Decimal('50.00')))

    def test_a_cancelled_invoice_is_not_checked(self):
        from invoicing.models import Invoice

        self.june.status = Invoice.Status.CANCELLED
        self.june.save(update_fields=['status'])
        Placement.objects.create(
            horse=Horse.objects.create(name='Late'), owner=self.owner, location=self.field,
            rate_type=self.grass, start_date=date(2026, 6, 19),
        )
        self.assertEqual(adjustments.shortfalls(), [])

    def test_the_page_and_the_button(self):
        late = Horse.objects.create(name='Late')
        Placement.objects.create(
            horse=late, owner=self.owner, location=self.field, rate_type=self.grass,
            start_date=date(2026, 6, 19),
        )
        viewer = make_user_with_access(username='viewer', dashboard='full', invoices='view')
        self.client.force_login(viewer)
        page = self.client.get(reverse('livery_check'))
        self.assertContains(page, self.june.invoice_number)
        self.assertNotContains(page, 'Add to next invoice')
        self.client.post(reverse('livery_check_add', args=[self.june.pk, late.pk]))
        self.assertFalse(ExtraCharge.objects.exists())

        self.client.force_login(make_admin())
        # The warning loads after the list, so the list does not wait for it.
        listing = self.client.get(reverse('invoice_list'))
        self.assertNotContains(listing, 'changed after its invoice was made')
        self.assertContains(listing, reverse('livery_check_banner'))
        banner = self.client.get(reverse('livery_check_banner'))
        self.assertContains(banner, 'changed after its invoice was made')
        self.assertContains(banner, ' (1)</span>')
        response = self.client.post(reverse('livery_check_add', args=[self.june.pk, late.pk]))
        self.assertRedirects(response, reverse('livery_check'), fetch_redirect_response=False)
        self.assertEqual(ExtraCharge.objects.get().amount, Decimal('120.00'))
        self.assertContains(self.client.get(reverse('livery_check')), 'All livery is billed')
        self.assertNotContains(self.client.get(reverse('livery_check_banner')), 'changed after')

    def test_a_move_after_the_invoice_is_checked_once(self):
        # A move today ends the June stay, so June stays a candidate. Its
        # livery is the same, so the answer is kept and not worked out on
        # every load of the invoice list.
        from django.core.cache import cache
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        cache.clear()
        PlacementService.move_horse(self.ghost, new_location=self.barn, move_date=date(2026, 7, 10))
        self.assertIn(self.june, list(adjustments._candidate_invoices()))
        self.assertEqual(adjustments.shortfalls(), [])
        with CaptureQueriesContext(connection) as kept:
            self.assertEqual(adjustments.shortfalls(), [])
        with CaptureQueriesContext(connection) as worked_out:
            self.assertEqual(adjustments.shortfalls(horse=self.ghost), [])
        self.assertLess(len(kept), len(worked_out))

    def test_a_kept_answer_is_checked_again_after_a_change(self):
        from django.core.cache import cache

        cache.clear()
        PlacementService.move_horse(self.ghost, new_location=self.barn, move_date=date(2026, 7, 10))
        self.assertEqual(adjustments.shortfalls(), [])
        # A dearer rate for the June stay: a change to a stay.
        june_stay = Placement.objects.get(horse=self.ghost, end_date__isnull=False)
        june_stay.rate_type = self.stable
        june_stay.save()
        [item] = adjustments.shortfalls()
        self.assertEqual(item.amount, Decimal('300.00'))

    def test_a_kept_answer_is_checked_again_after_a_price_change(self):
        from django.core.cache import cache

        from core.models import RatePrice

        cache.clear()
        PlacementService.move_horse(self.ghost, new_location=self.barn, move_date=date(2026, 7, 10))
        self.assertEqual(adjustments.shortfalls(), [])
        RatePrice.objects.create(rate_type=self.grass, daily_rate=Decimal('12.00'), effective_from=date(2026, 6, 1))
        [item] = adjustments.shortfalls()
        self.assertEqual(item.amount, Decimal('60.00'))
