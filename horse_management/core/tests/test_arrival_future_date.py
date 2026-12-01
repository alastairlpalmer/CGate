"""An arrival dated in the future is refused on the form, not with an error page.

Pre-launch review: with no stable chosen, New Arrival raised the service's
"can't be dated in the future" again, and the person got a server error.
The three arrival forms now check the date themselves.
"""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.forms import ArrivalForm, NewArrivalForm, SingleArrivalForm
from core.models import Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin

MESSAGE = "An arrival can&#x27;t be dated in the future"


class FutureArrivalTests(TestCase):
    def setUp(self):
        self.client.force_login(make_admin())
        self.today = timezone.localdate()
        self.tomorrow = self.today + timedelta(days=1)
        self.owner = Owner.objects.create(name='Jo Bloggs')
        self.field = Location.objects.create(name='Top Paddock', site='Main')
        self.rate = RateType.objects.create(name='Grass', daily_rate=10)

    def new_arrival(self, day):
        return self.client.post(reverse('horse_new_arrival'), {
            'name': 'Bramble', 'owner': self.owner.pk, 'location': self.field.pk,
            'rate_type': self.rate.pk, 'arrival_date': day.isoformat(),
        })

    def test_new_arrival_tomorrow_shows_the_form_again(self):
        response = self.new_arrival(self.tomorrow)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, MESSAGE)
        self.assertFalse(Horse.objects.exists())
        self.assertFalse(Placement.objects.exists())

    def test_new_arrival_today_still_works(self):
        response = self.new_arrival(self.today)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Placement.objects.get().start_date, self.today)

    def test_a_refusal_from_the_service_is_shown_on_the_form_too(self):
        """Any ValidationError the service raises, with no stable chosen."""
        from unittest import mock

        from django.core.exceptions import ValidationError

        with mock.patch(
            'core.services.PlacementService.create_new_arrival',
            side_effect=ValidationError('This horse cannot arrive here.'),
        ):
            response = self.new_arrival(self.today)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This horse cannot arrive here.')

    def test_each_arrival_form_refuses_a_future_date(self):
        horse = Horse.objects.create(name='Echo', is_active=False)
        common = {
            'owner': self.owner.pk, 'rate_type': self.rate.pk, 'arrival_date': self.tomorrow.isoformat(),
            'notes': '',
        }
        forms = [
            NewArrivalForm({**common, 'name': 'Bramble', 'location': self.field.pk}),
            SingleArrivalForm({**common, 'location': self.field.pk}),
            ArrivalForm({**common, 'horses': [horse.pk]}),
        ]
        for form in forms:
            with self.subTest(form=type(form).__name__):
                self.assertFalse(form.is_valid())
                self.assertIn("can't be dated in the future", str(form.errors.get('arrival_date')).replace('&#x27;', "'"))

    def test_log_arrival_for_one_horse_tomorrow(self):
        horse = Horse.objects.create(name='Echo', is_active=False)
        response = self.client.post(reverse('horse_arrive', args=[horse.pk]), {
            'owner': self.owner.pk, 'location': self.field.pk, 'rate_type': self.rate.pk,
            'arrival_date': self.tomorrow.isoformat(), 'notes': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, MESSAGE)
        self.assertFalse(Placement.objects.exists())
