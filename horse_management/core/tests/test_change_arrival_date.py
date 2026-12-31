"""Change arrival date, on the edit forms of a horse."""

from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, Placement, RateType, Stable, StableStay
from core.roles_testutils import make_admin, make_user_with_access
from core.services import PlacementService
from invoicing.models import Invoice
from invoicing.services import InvoiceService

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class ChangeArrivalDateTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        # Last month: arrived on the 10th.
        self.end = timezone.localdate().replace(day=1) - timedelta(days=1)
        self.start = self.end.replace(day=1)
        self.owner = Owner.objects.create(name='Alice Archer')
        self.field = Location.objects.create(name='Top Paddock', site='Main')
        self.other = Location.objects.create(name='Low Paddock', site='Main')
        self.rate = RateType.objects.create(name='Grass', daily_rate=Decimal('10.00'))
        self.horse = Horse.objects.create(name='Bramble')
        self.stay = self.place(self.day(10))
        self.url = reverse('horse_update', args=[self.horse.pk])
        self.quick = reverse('horse_quick_edit', args=[self.horse.pk])

    def day(self, number):
        return self.start.replace(day=number)

    def place(self, start, end=None, location=None):
        return Placement.objects.create(
            horse=self.horse, owner=self.owner, location=location or self.field,
            rate_type=self.rate, start_date=start, end_date=end,
        )

    def save(self, day=None, url=None, **headers):
        data = {'name': 'Bramble', 'is_active': 'on'}
        if day is not None:
            data['arrival_date'] = str(day)
        return self.client.post(url or self.url, data, **headers)

    def notes(self, response):
        return [str(m) for m in response.context['messages']]

    def arrived(self):
        return PlacementService.latest_visit(self.horse).arrived

    def test_button_on_both_edit_forms(self):
        for response in (self.client.get(self.url), self.client.get(self.quick, **POPUP)):
            self.assertContains(response, 'Change arrival date')
            self.assertContains(response, f'value="{self.day(10)}"')
        self.assertNotContains(self.client.get(reverse('horse_create')), 'Change arrival date')

    def test_full_page_and_sheet_save_the_date(self):
        self.save(self.day(5))
        self.assertEqual(self.arrived(), self.day(5))
        response = self.save(self.day(7), url=self.quick, **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.arrived(), self.day(7))

    def test_a_save_without_the_box_keeps_the_date(self):
        self.save()
        self.assertEqual(self.arrived(), self.day(10))

    def test_an_empty_date_is_an_error(self):
        self.assertContains(self.save(''), 'Enter the date the horse arrived.')

    def test_future_date_is_refused_and_nothing_is_saved(self):
        response = self.client.post(self.url, {
            'name': 'Renamed', 'arrival_date': str(timezone.localdate() + timedelta(days=1)),
        })
        self.assertContains(response, 'be dated in the future')
        self.horse.refresh_from_db()
        self.assertEqual((self.horse.name, self.arrived()), ('Bramble', self.day(10)))

    def test_after_a_move_the_first_stay_changes(self):
        PlacementService.move_horse(self.horse, new_location=self.other, move_date=self.day(20))
        self.save(self.day(12))
        self.assertEqual(
            list(self.horse.placements.order_by('start_date').values_list('start_date', 'end_date')),
            [(self.day(12), self.day(19)), (self.day(20), None)],
        )
        self.assertContains(self.save(self.day(20)), 'The arrival must be before that day.')

    def test_a_horse_that_came_back(self):
        """The latest arrival changes, and never into the earlier visit."""
        self.stay.end_date = self.day(12)
        self.stay.save()
        self.place(self.day(20))
        self.save(self.day(18))
        self.stay.refresh_from_db()
        self.assertEqual((self.stay.start_date, self.arrived()), (self.day(10), self.day(18)))
        self.assertContains(self.save(self.day(12)), 'The arrival must be after that day.')

    def test_a_horse_that_left(self):
        PlacementService.depart_horse(self.horse, self.day(15))
        data = {'name': 'Bramble', 'arrival_date': str(self.day(16))}
        self.assertContains(self.client.post(self.url, data), 'be after that.')
        self.client.post(self.url, {**data, 'arrival_date': str(self.day(11))})
        self.stay.refresh_from_db()
        self.assertEqual((self.stay.start_date, self.stay.end_date), (self.day(11), self.day(15)))

    def test_the_stable_starts_no_earlier_than_the_arrival(self):
        barn = Location.objects.create(name='Barn', site='Main', location_type=Location.LocationType.BARN)
        stable = Stable.objects.create(location=barn, label='1', position=1)
        Placement.objects.filter(pk=self.stay.pk).update(location=barn)
        stay = StableStay.objects.create(horse=self.horse, stable=stable, start_date=self.day(10))
        PlacementService.move_horse(self.horse, new_location=self.other, move_date=self.day(20))
        self.save(self.day(14))
        stay.refresh_from_db()
        self.assertEqual((stay.start_date, stay.end_date), (self.day(14), self.day(19)))

    def test_locations_access_is_needed(self):
        self.client.force_login(make_user_with_access('groom', horses='full', locations='view'))
        self.assertNotContains(self.client.get(self.url), 'Change arrival date')
        self.save(self.day(5))
        self.assertEqual(self.arrived(), self.day(10))

    # --- Invoices already made ---

    def invoice(self, status=Invoice.Status.SENT):
        invoice = InvoiceService.create_invoice(self.owner, self.start, self.end)
        Invoice.objects.filter(pk=invoice.pk).update(status=status)
        return invoice

    def save_and_read(self, day):
        response = self.client.post(
            self.url, {'name': 'Bramble', 'is_active': 'on', 'arrival_date': str(day)}, follow=True)
        return ' '.join(self.notes(response))

    def test_earlier_date_names_the_invoice_that_misses_days(self):
        invoice = self.invoice()
        notes = self.save_and_read(self.day(8))
        self.assertIn(f'Invoice {invoice.invoice_number} does not have £20.00', notes)

    def test_earlier_date_before_every_invoice(self):
        self.invoice()
        before = self.start - timedelta(days=3)
        notes = self.save_and_read(before)
        self.assertIn('No invoice to Alice Archer covers', notes)

    def test_later_date_names_the_invoice_with_too_much(self):
        invoice = self.invoice()
        notes = self.save_and_read(self.day(13))
        self.assertIn(f'Invoice {invoice.invoice_number} has £30.00', notes)
        self.assertIn('credit note', notes)

    def test_the_invoice_message_stays_on_the_page(self):
        self.invoice()
        response = self.client.post(
            self.url, {'name': 'Bramble', 'is_active': 'on', 'arrival_date': str(self.day(13))}, follow=True)
        # Three messages; only the two that ask for nothing go away.
        self.assertContains(response, 'class="toast-countdown"', count=2)

    def test_later_date_on_a_draft(self):
        self.invoice(Invoice.Status.DRAFT)
        self.assertIn('It is a draft', self.save_and_read(self.day(13)))

    def test_no_invoice_no_note(self):
        self.assertNotIn('nvoice', self.save_and_read(self.day(13)))
