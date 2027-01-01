"""The dates of an arrival and a move: a horse cannot leave before it
comes, and the New arrival page says why it did not save.

Found on 1 January 2027: a wrong year in "Expected departure" was saved.
The horse was then "365 days overdue" on the list of what needs doing,
and "Yes, it left" was refused, because the stay began after that day.
"""

from datetime import timedelta

from django.urls import reverse
from django.utils.formats import date_format

from core.models import Horse, OwnershipShare
from core.tests.test_location_move_horses import POPUP, MoveFixture


class ArrivalDatesTests(MoveFixture):
    def setUp(self):
        super().setUp()
        self.before = self.today - timedelta(days=365)
        self.message = f"Choose {date_format(self.today, 'j F Y')} or later, or leave it empty."
        self.owner = self.ace.placements.get(end_date__isnull=True).owner
        self.rate = self.ace.placements.get(end_date__isnull=True).rate_type

    def arrive_data(self, **extra):
        return {
            'location': self.clover.pk, 'owner': self.owner.pk, 'rate_type': self.rate.pk,
            'arrival_date': self.today.isoformat(), **extra,
        }

    def away(self):
        horse = Horse.objects.create(name='Juniper')
        OwnershipShare.objects.create(horse=horse, owner=self.owner, share_percentage=100, is_primary_contact=True)
        return horse

    def new_arrival(self, **extra):
        return self.client.post(reverse('horse_new_arrival'), self.arrive_data(name='Rowan', **extra))

    def test_new_arrival_refuses_a_departure_before_the_arrival(self):
        response = self.new_arrival(expected_departure=self.before.isoformat())
        self.assertContains(response, 'This date is before the arrival. ' + self.message)
        self.assertFalse(Horse.objects.filter(name='Rowan').exists())

    def test_new_arrival_takes_a_departure_on_the_same_day(self):
        self.new_arrival(expected_departure=self.today.isoformat())
        stay = Horse.objects.get(name='Rowan').placements.get()
        self.assertEqual(stay.expected_departure, self.today)

    def test_new_arrival_refuses_a_foaling_date_in_the_future(self):
        response = self.new_arrival(date_of_birth=(self.today + timedelta(days=1)).isoformat())
        self.assertContains(response, "The foaling date can&#x27;t be in the future.")
        self.assertFalse(Horse.objects.filter(name='Rowan').exists())

    def test_new_arrival_names_each_error_at_the_top(self):
        # On a phone the boxes with the errors are below the screen.
        response = self.new_arrival(
            rate_type='', arrival_date=(self.today + timedelta(days=1)).isoformat(), passport_number='9' * 51)
        html = response.content.decode()
        top = html[html.index('data-testid="new-arrival-errors"'):html.index('<fieldset')]
        self.assertIn("The arrival wasn't saved:", top)
        for label in ('Rate type:', 'Arrival date:', 'Passport number:'):
            self.assertIn(label, top)
        # And beside its box: these boxes showed no error before.
        self.assertContains(response, 'id="id_passport_number_error"')

    def test_new_arrival_names_an_error_of_the_other_owners_at_the_top(self):
        response = self.new_arrival(**{
            'co-TOTAL_FORMS': '1', 'co-INITIAL_FORMS': '0', 'co-0-owner': '', 'co-0-share_percentage': '40'})
        self.assertContains(response, 'Other owners: correct the owners and the shares.')

    def test_new_arrival_starts_with_no_error_and_no_day_after_today(self):
        response = self.client.get(reverse('horse_new_arrival'))
        self.assertNotContains(response, 'new-arrival-errors')
        self.assertContains(response, f'max="{self.today.isoformat()}"', count=2)

    def test_log_arrival_refuses_a_departure_before_the_arrival(self):
        horse = self.away()
        response = self.client.post(
            reverse('horse_arrive', args=[horse.pk]),
            self.arrive_data(expected_departure=self.before.isoformat()), **POPUP)
        self.assertContains(response, 'This date is before the arrival. ' + self.message)
        self.assertFalse(horse.placements.exists())

    def test_move_refuses_a_departure_before_the_move(self):
        response = self.client.post(reverse('horse_move', args=[self.ace.pk]), {
            'new_location': self.clover.pk, 'move_date': self.today.isoformat(),
            'expected_departure': self.before.isoformat()}, **POPUP)
        self.assertContains(response, 'This date is before the move. ' + self.message)
        self.assertEqual(self.ace.placements.count(), 1)

    def test_add_horses_refuses_it_for_a_horse_that_arrives(self):
        horse = self.away()
        response = self.client.post(
            reverse('location_arrive', args=[self.clover.pk]),
            self.arrive_data(horses=[horse.pk], expected_departure=self.before.isoformat()), **POPUP)
        self.assertContains(response, 'This date is before the arrival. ' + self.message)
        self.assertFalse(horse.placements.exists())

    def edit_stay(self, stay, **extra):
        return self.client.post(reverse('placement_update', args=[stay.pk]), {
            'horse': stay.horse_id, 'location': stay.location_id, 'rate_type': stay.rate_type_id,
            'start_date': stay.start_date.isoformat(), 'end_date': '', 'expected_departure': '', 'notes': '', **extra})

    def test_edit_of_a_stay_refuses_a_new_wrong_date(self):
        stay = self.ace.placements.get()
        wrong = (stay.start_date - timedelta(days=1)).isoformat()
        response = self.edit_stay(stay, expected_departure=wrong)
        self.assertContains(response, 'This date is before the start of the stay.')

    def test_an_old_wrong_date_does_not_stop_another_edit(self):
        stay = self.ace.placements.get()
        stay.expected_departure = stay.start_date - timedelta(days=1)
        stay.save()
        self.edit_stay(stay, expected_departure=stay.expected_departure.isoformat(), notes='Gate fixed')
        stay.refresh_from_db()
        self.assertEqual(stay.notes, 'Gate fixed')
