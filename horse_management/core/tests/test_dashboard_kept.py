"""The Dashboard keeps its list of what needs doing until the yard changes
(core/dashboard/kept.py). Going back to the Dashboard from another page
then asks the database far less."""

from datetime import timedelta

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin
from health.models import Vaccination, VaccinationType


class DashboardKeptTests(TestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.today = timezone.localdate()
        self.client.force_login(make_admin(username='kept-admin'))
        owner = Owner.objects.create(name='Jo Bloggs', email='jo@example.com')
        rate = RateType.objects.create(name='Grass', daily_rate=5)
        field = Location.objects.create(name='Sandhills', site='Somerford', capacity=8)
        self.horse = Horse.objects.create(name='Kept Horse')
        Placement.objects.create(
            horse=self.horse, owner=owner, location=field, rate_type=rate,
            start_date=self.today - timedelta(days=100),
        )
        self.flu = VaccinationType.objects.create(name='Flu')

    def vaccination(self, due):
        return Vaccination.objects.create(
            horse=self.horse, vaccination_type=self.flu,
            date_given=self.today - timedelta(days=300), next_due_date=self.today + timedelta(days=due),
        )

    def needs(self, response):
        """The titles of the Needs action rows."""
        return [row.title for row in response.context['rows']]

    def load(self):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        return response, len(queries)

    def test_a_second_open_asks_the_database_less(self):
        self.vaccination(-3)
        # The first open of all makes the person's Dashboard settings.
        self.load()
        with override_settings(DASHBOARD_KEEP_SECONDS=0):
            first_queries = self.load()[1]
        self.load()
        again, again_queries = self.load()
        self.assertEqual(self.needs(again), ['Kept Horse'])
        self.assertLess(again_queries, first_queries - 10)

    def test_a_saved_record_shows_at_once(self):
        self.load()

        self.vaccination(-3)
        self.assertEqual(self.needs(self.load()[0]), ['Kept Horse'])

    def test_a_deleted_record_goes_at_once(self):
        vaccination = self.vaccination(-3)
        self.assertEqual(self.needs(self.load()[0]), ['Kept Horse'])
        vaccination.delete()
        self.assertEqual(self.needs(self.load()[0]), [])

    def test_a_change_with_no_signal_in_a_request_shows_at_once(self):
        vaccination = self.vaccination(-3)
        self.assertEqual(self.needs(self.load()[0]), ['Kept Horse'])
        # QuerySet.update sends no signal: the request that made it does.
        Vaccination.objects.filter(pk=vaccination.pk).update(next_due_date=self.today + timedelta(days=300))
        self.client.post(reverse('setup_checklist_hide'))
        self.assertEqual(self.needs(self.load()[0]), [])

    @override_settings(DASHBOARD_KEEP_SECONDS=0)
    def test_not_kept_without_a_shared_cache(self):
        self.vaccination(-3)
        self.load()
        first_queries = self.load()[1]
        self.assertEqual(self.load()[1], first_queries)
