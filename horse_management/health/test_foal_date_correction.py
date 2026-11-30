"""Correcting a foal's date of birth: a date the stays do not allow is a
message on the form, not an error page (pre-launch review)."""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin
from core.services import PlacementService
from health.models import BreedingRecord
from health.services import record_foaling

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class FoalDateCorrectionTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.client.force_login(make_admin())
        owner = Owner.objects.create(name='Mrs Fox')
        field = Location.objects.create(name='Front field', site='Main')
        self.paddock = Location.objects.create(name='Weaning paddock', site='Main')
        pair_rate = RateType.objects.create(name='Mare and foal at grass', daily_rate=11)
        foal_rate = RateType.objects.create(name='Youngstock at grass', daily_rate=6)
        mare = Horse.objects.create(name='Vivian', sex='mare')
        OwnershipShare.objects.create(horse=mare, owner=owner, share_percentage=100, is_primary_contact=True)
        Placement.objects.create(
            horse=mare, owner=owner, location=field, rate_type=pair_rate,
            start_date=self.today - timedelta(days=100),
        )
        self.record = BreedingRecord.objects.create(
            mare=mare, stallion_name='Hip Hop', date_covered=self.today - timedelta(days=350), status='confirmed',
        )
        self.dob = self.today - timedelta(days=12)
        foal = record_foaling(
            self.record, foal_dob=self.dob, foal_sex='filly', foal_colour='bay',
            foal_name='Little Viv', foaling_notes='Quick and easy',
            place_foal=True, foal_rate_type=foal_rate,
        )
        self.record.refresh_from_db()
        # The foal went to the paddock 5 days after it was born.
        self.foal = Horse.objects.get(pk=foal.pk)
        PlacementService.move_horse(
            self.foal, new_location=self.paddock, move_date=self.dob + timedelta(days=5),
        )
        self.url = reverse('breeding_foal_edit', args=[self.record.pk])

    def data(self, day):
        return {
            'foal_name': 'Little Viv', 'foal_dob': day.isoformat(), 'foal_sex': 'filly',
            'foal_colour': 'bay', 'foal_microchip': '', 'foaling_notes': 'Quick and easy',
        }

    def test_a_date_after_the_foal_moved_is_refused_with_the_reason(self):
        response = self.client.post(self.url, self.data(self.dob + timedelta(days=8)))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Correct the stays first')
        self.record.refresh_from_db()
        self.foal.refresh_from_db()
        self.assertEqual(self.record.foal_dob, self.dob)
        self.assertEqual(self.foal.date_of_birth, self.dob)
        first = Placement.objects.filter(horse=self.foal).order_by('start_date').first()
        self.assertEqual(first.start_date, self.dob)

    def test_the_pop_up_shows_the_reason_and_stays_open(self):
        response = self.client.post(self.url, self.data(self.dob + timedelta(days=8)), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('HX-Trigger', response.headers)
        self.assertContains(response, 'Correct the stays first')

    def test_a_small_correction_still_saves(self):
        response = self.client.post(self.url, self.data(self.dob + timedelta(days=2)))
        self.assertEqual(response.status_code, 302)
        self.record.refresh_from_db()
        self.assertEqual(self.record.foal_dob, self.dob + timedelta(days=2))
