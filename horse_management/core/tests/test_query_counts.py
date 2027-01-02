"""Query-count regression tests for the heaviest pages.

These don't assert exact counts (auth/session middleware adds a few); they cap
the total so reintroducing per-row queries or redundant aggregate round trips
fails the suite. Thresholds are set with headroom above the measured count.
"""

from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from health.models import (
    BreedingRecord,
    FarrierVisit,
    Vaccination,
    VaccinationType,
    VetVisit,
    WormEggCount,
    WormingTreatment,
)
from health.views import health_tab_url

User = get_user_model()


class QueryCountTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        from core.models import BusinessSettings
        from core.roles_testutils import administrator_role, assign_role
        # The settings row exists on a real yard. Made here, so the counts
        # below do not depend on whether an earlier test in the same worker
        # happened to create it (the page creates it on first use: +4
        # queries, and the dashboard test failed or passed by test order).
        BusinessSettings.get_settings()
        cls.user = User(
            username='perfuser',
            last_login=timezone.now(),
            date_joined=timezone.now(),
            is_active=True,
        )
        cls.user.set_password('x')
        cls.user.save()
        assign_role(cls.user, administrator_role())

        today = timezone.now().date()
        rate = RateType.objects.create(name='Grass', daily_rate=10)
        vax_type = VaccinationType.objects.create(name='Flu')

        # Enough rows that any per-row query pattern shows up in the counts
        for i in range(12):
            owner = Owner.objects.create(name=f'Owner {i}')
            location = Location.objects.create(name=f'Field {i}', site='Main')
            horse = Horse.objects.create(name=f'Horse {i}')
            OwnershipShare.objects.create(horse=horse, owner=owner, share_percentage=100)
            Placement.objects.create(
                horse=horse, owner=owner, location=location,
                rate_type=rate, start_date=today - timedelta(days=100),
            )
            Vaccination.objects.create(
                horse=horse, vaccination_type=vax_type,
                date_given=today - timedelta(days=300),
                next_due_date=today + timedelta(days=10 if i % 2 else -10),
            )
            FarrierVisit.objects.create(
                horse=horse, date=today - timedelta(days=40),
                next_due_date=today + timedelta(days=5 if i % 2 else -5),
            )

    def setUp(self):
        self.client.force_login(self.user)

    def assertMaxQueries(self, url, limit):
        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(
            len(ctx.captured_queries), limit,
            f"{url} ran {len(ctx.captured_queries)} queries (limit {limit}):\n"
            + "\n".join(q['sql'][:120] for q in ctx.captured_queries),
        )

    # All budgets are +1 vs the pre-Role-Suite numbers: each request now
    # fetches the user's UserRole->Role once (memoized for the request).

    def test_health_overview_query_count(self):
        # 8 data queries + auth/session; the old .count() round trips would
        # push this past the limit.
        self.assertMaxQueries(reverse('health_dashboard'), 15)

    def test_health_tab_query_count(self):
        self.assertMaxQueries(health_tab_url('vaccinations'), 11)

    def test_horse_list_query_count(self):
        # Constant queries regardless of horse count (prefetches, no N+1).
        # 17 since the list flags every health kind the dashboard collects
        # (vaccination, farrier, worming, vet, egg count): a fixed handful,
        # not one per horse (core.tests.test_ux_phase4).
        # +1 for an Administrator: is the yard moving from Yardman (the
        # Add menu's "Import from Yardman", core/switching.py). One query.
        self.assertMaxQueries(reverse('horse_list'), 18)

    def test_horse_search_reads_only_the_last_stay(self):
        # The search read every stay that each matching horse ever had, each
        # one with the drawn outline of its field: 3,049 rows to print 60
        # on a yard of 300 horses.
        today = timezone.localdate()
        Location.objects.update(boundary={'type': 'Polygon', 'coordinates': [[[0, 0], [0, 1], [1, 1], [0, 0]]]})
        departed = Horse.objects.get(name='Horse 3')
        departed.placements.update(end_date=today - timedelta(days=50))
        Horse.objects.filter(pk=departed.pk).update(is_active=False)
        last = departed.placements.get()
        for horse in Horse.objects.all():
            stay = horse.placements.get()
            for months in range(4, 10):
                Placement.objects.create(
                    horse=horse, owner=stay.owner, location=stay.location, rate_type=stay.rate_type,
                    start_date=today - timedelta(days=30 * months + 20),
                    end_date=today - timedelta(days=30 * months),
                )
        for query in ('?search=Horse', '?status=departed', ''):
            with self.subTest(query=query):
                with CaptureQueriesContext(connection) as ctx:
                    response = self.client.get(reverse('horse_list') + query)
                self.assertFalse(
                    [q['sql'] for q in ctx.captured_queries if '"core_location"."boundary"' in q['sql']])
                # A deferred column that a row reads is one query for each row.
                # Measured 19 for the search (the exact and the fuzzy match).
                self.assertLessEqual(len(ctx.captured_queries), 22)
                if query:
                    row = next(h for h in response.context['horses'] if h.pk == departed.pk)
                    self.assertEqual(row.last_placements, [last])
                    for horse in response.context['horses']:
                        self.assertEqual(len(horse.last_placements), 1)

    def test_horse_page_reads_what_is_due_for_that_horse_only(self):
        # The page built the due list of the whole yard, to show one horse.
        from core.views.horses import _health_flags

        today = timezone.localdate()
        horses = list(Horse.objects.order_by('pk'))
        for number, horse in enumerate(horses):
            VetVisit.objects.create(
                horse=horse, date=today - timedelta(days=30), reason='Lame',
                follow_up_date=today - timedelta(days=number))
            WormingTreatment.objects.create(
                horse=horse, date=today - timedelta(days=95), product_name='Wormer',
                next_due_date=today - timedelta(days=4))
            if number % 2:
                WormEggCount.objects.create(horse=horse, date=today - timedelta(days=10), count=400)
            if number % 4 == 3:
                WormingTreatment.objects.create(
                    horse=horse, date=today - timedelta(days=5), product_name='Wormer',
                    next_due_date=today + timedelta(days=80))

        whole_yard = _health_flags(self.user)
        self.assertEqual(len(whole_yard), len(horses))
        for horse in horses:
            with self.subTest(horse=horse.name):
                with CaptureQueriesContext(connection) as ctx:
                    flags = _health_flags(self.user, horse_id=horse.pk)
                self.assertEqual(flags, {horse.pk: whole_yard[horse.pk]})
                reads = [q['sql'] for q in ctx.captured_queries if 'FROM "health_' in q['sql']]
                self.assertGreaterEqual(len(reads), 4)
                for sql in reads:
                    self.assertIn(f'"horse_id" = {horse.pk} ', sql)

        url = reverse('horse_detail', args=[horses[1].pk])
        self.client.get(url)  # makes the pedigree record
        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get(url)
        self.assertEqual(response.context['due_flag']['text'], whole_yard[horses[1].pk]['text'])
        self.assertLessEqual(len(ctx.captured_queries), 52)  # measured 49

    @override_settings(LOCATION_MAPS_ENABLED=True, BARNS_ENABLED=True)
    def test_locations_page_query_count(self):
        # Measured 12 for the map and Usage and 13 for the cards: the same
        # for one location with one stay and for many with a long history.
        from core.models import LocationUsagePeriod, Stable, StableStay, Turnout

        today = timezone.localdate()
        barn = Location.objects.create(name='Barn', site='Main', location_type=Location.LocationType.BARN)
        views = ('?view=map&site=Main', '?view=cards&site=_all', '?view=usage&site=Main')

        def queries(query):
            with CaptureQueriesContext(connection) as ctx:
                response = self.client.get(reverse('location_list') + query)
            self.assertEqual(response.status_code, 200)
            return len(ctx.captured_queries)

        def add_past(number):
            # A stay that ended, in the barn and out by day, in each field.
            place = Location.objects.create(name=f'Paddock {number}', site='Main')
            LocationUsagePeriod.objects.create(location=place, usage='horses', start_date=today - timedelta(days=300))
            stable = Stable.objects.create(location=barn, label=str(number), position=number)
            for horse in Horse.objects.all()[:4]:
                dates = {'start_date': today - timedelta(days=300), 'end_date': today - timedelta(days=200)}
                StableStay.objects.create(horse=horse, stable=stable, **dates)
                Turnout.objects.create(horse=horse, location=place, **dates)

        add_past(1)
        for query in views:
            queries(query)  # makes the person's settings
        few = [queries(query) for query in views]
        for number in range(2, 8):
            add_past(number)
        self.assertEqual([queries(query) for query in views], few)
        self.assertLessEqual(max(few), 14)

    def test_the_count_of_horses_reads_only_who_is_there_now(self):
        # One join to the stays and to the turnouts read every stay that a
        # location ever had, each one times every turnout it ever had:
        # 115,452 rows for 60 locations. Each number is a count of its own.
        from core.models import Turnout

        today = timezone.localdate()
        place = Location.objects.get(name='Field 0')
        others = list(Horse.objects.exclude(name='Horse 0').order_by('pk'))
        past = {'start_date': today - timedelta(days=300), 'end_date': today - timedelta(days=200)}
        rate = RateType.objects.get(name='Grass')
        for horse in others[:5]:
            Placement.objects.create(
                horse=horse, owner=Owner.objects.first(), location=place, rate_type=rate, **past)
            Turnout.objects.create(horse=horse, location=place, **past)
        for horse in others[:3]:
            Turnout.objects.create(horse=horse, location=place, start_date=today)
        # It still has an open stay, but it is not an active horse.
        Horse.objects.filter(name='Horse 1').update(is_active=False)

        with CaptureQueriesContext(connection) as ctx:
            rows = {loc.name: (loc.horse_count, loc.turnout_count)
                    for loc in Location.objects.active().with_occupancy()}
        self.assertEqual(rows['Field 0'], (1, 3))
        self.assertEqual(rows['Field 1'], (0, 0))
        self.assertEqual(rows['Field 2'], (1, 0))
        self.assertEqual(len(ctx.captured_queries), 1)
        self.assertNotIn('LEFT OUTER JOIN', ctx.captured_queries[0]['sql'])

    def test_dashboard_query_count(self):
        # Measured 17 after the chart queries moved to the Finances page,
        # +1 for the per-request session write (SESSION_SAVE_EVERY_REQUEST,
        # the rolling 30-day login), +2 for the Field Rest widget (locations
        # + their usage periods, a constant 2 regardless of field count);
        # headroom for auth/session jitter.
        # The inbox runs one query per collector (vaccinations, farrier,
        # vet, egg counts, breeding, documents, departures, expected
        # departures, invoices, feed) plus the open-placement map, the
        # site list and two for the yard board; a fresh user also pays the
        # get_or_create inserts for the preference row and business
        # settings here. Steady state is about 23; per-row patterns would
        # push this well past 30 with twelve horses.
        # +1 for the items an Administrator dismissed (AttentionDismissal:
        # one query for the whole yard). Whether this user may dismiss is
        # read from the role row access_map already fetched, so it adds
        # none. Measured 29 here.
        # The yard board went (-2) and the over-capacity collector came
        # (+1). The figures across the top add a constant 4: open stays
        # (horses and owners read the same rows), the owner count, the
        # locations with occupancy and the open invoices. Measured 32.
        # +1 for the Training collector's "is Training set up" check
        # (training/attention.py): a yard with no horse in work pays that
        # one query and nothing more.
        # +1 for the charge requests collector: one aggregate (count, total,
        # oldest) for a person with full access to Charges
        # (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C2).
        # +1 for the staff certificates collector: one query for the
        # certificates of current staff, with View on Staff (S1).
        # +4 for the figures of the old Yard and Office pages, which are on
        # the Dashboard now (docs/SECTION_DASHBOARDS_PLAN.md 11, C4): On
        # today (one rota count), To approve (the waiting charge requests
        # and the farrier visits to bill) and Staff hours (one sum). Each is
        # one aggregate, whatever the number of rows.
        # +1 for an Administrator: the "Moving from Yardman" card
        # (core/switching.py), one query for the usual case.
        # The door tag reminder of 1 to 7 January (racing/attention.py) is
        # not counted: it has a few more queries in that week only.
        with mock.patch('racing.attention.reprint_due', return_value=False):
            self.assertMaxQueries(reverse('dashboard'), 41)

    def _dashboard_queries(self, query=''):
        # Not kept in the cache: each open reads the list.
        with override_settings(DASHBOARD_KEEP_SECONDS=0), CaptureQueriesContext(connection) as ctx:
            response = self.client.get(reverse('dashboard') + query)
        self.assertEqual(response.status_code, 200)
        return len(ctx.captured_queries)

    def test_dashboard_with_a_site_chosen_reads_the_list_once(self):
        # The figures cover the whole yard and the rest of the page one
        # site. Both use one read of what needs doing: a second read for the
        # site cost about 35 queries. One site may ask a few more than all
        # sites (where the mares in foal stand).
        self._dashboard_queries()  # makes the person's settings
        self._dashboard_queries('?site=')
        all_sites = self._dashboard_queries()
        self._dashboard_queries('?site=Main')
        self.assertLessEqual(self._dashboard_queries(), all_sites + 3)

    def test_dashboard_queries_do_not_grow_with_the_mares_in_foal(self):
        # Each mare is in the window of her month-5 EHV dose.
        covered = timezone.localdate() - timedelta(days=150)
        mares = list(Horse.objects.order_by('pk'))

        def in_foal(rows):
            for mare in rows:
                BreedingRecord.objects.create(
                    mare=mare, stallion_name='Stud', date_covered=covered, status=BreedingRecord.Status.CONFIRMED)

        in_foal(mares[:1])
        self._dashboard_queries()  # makes the person's settings
        one_mare = self._dashboard_queries()
        in_foal(mares[1:])
        self.assertEqual(self._dashboard_queries(), one_mare)

    def test_dashboard_timeline_queries_do_not_grow_with_the_rows(self):
        # The Timeline reads only the columns it shows. A row that needs one
        # more column would cost one query for each row, so each source has
        # one row first, then six.
        from billing.models import ExtraCharge, FeedOut, FeedType
        from core.models import Document, Stable, StableStay
        from health.models import VetVisit, WormEggCount, WormingTreatment
        from invoicing.models import Invoice, Payment
        from training.models import Lot, LotDay, WorkType

        today = timezone.localdate()
        horses = list(Horse.objects.order_by('pk'))
        owner = Owner.objects.first()
        place = Location.objects.first()
        barn = Location.objects.create(name='Barn', site='Main', location_type=Location.LocationType.BARN)
        feed, _ = FeedType.objects.get_or_create(name='Hay')
        work, _ = WorkType.objects.get_or_create(name='Canter')
        lot = Lot.objects.create(name='First lot', usual_work_type=work)

        def add(number):
            horse, day = horses[number], today - timedelta(days=number)
            charge = {'horse': horse, 'owner': owner, 'date': day, 'amount': 20}
            ExtraCharge.objects.create(charge_type='transport', description='Alone', invoiced=number % 2 == 0, **charge)
            VetVisit.objects.create(
                horse=horse, date=day, reason='Check', cost=20,
                extra_charge=ExtraCharge.objects.create(charge_type='vet', description='Of a visit', **charge),
            )
            WormingTreatment.objects.create(horse=horse, date=day, product_name='Equest', cost=5)
            WormEggCount.objects.create(horse=horse, date=day, count=50, cost=5)
            Document.objects.create(horse=horse, title=f'Horse {number}', file='a.pdf')
            Document.objects.create(owner=owner, title=f'Owner {number}', file='b.pdf')
            FeedOut.objects.create(location=place, date=day, feed_type=feed, quantity='1')
            LotDay.objects.create(
                lot=lot, date=day, work_type=work, status=LotDay.Status.DONE, confirmed_at=timezone.now())
            stable = Stable.objects.create(location=barn, label=str(number), position=number)
            StableStay.objects.create(horse=horse, stable=stable, start_date=day)
            invoice = Invoice.objects.create(
                owner=owner, invoice_number=f'INV{number}', period_start=day, period_end=day, total=20,
                status=Invoice.Status.SENT, sent_at=timezone.now() - timedelta(days=number),
            )
            Payment.objects.create(invoice=invoice, date=day, amount=1)

        def queries():
            with CaptureQueriesContext(connection) as ctx:
                response = self.client.get(reverse('dashboard_activity'))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'Transport charge')
            # The charge of the vet visit is part of the row of the visit.
            self.assertNotContains(response, 'Veterinary charge')
            return len(ctx.captured_queries)

        add(0)
        queries()  # makes the person's settings
        one_row = queries()
        for number in range(1, 6):
            add(number)
        self.assertEqual(queries(), one_row)
        # 23 with the sign-in and the settings, and 2 of the test itself
        # (a savepoint around the session).
        self.assertLessEqual(one_row, 25)

    def test_finances_query_count(self):
        # Measured 9 (revenue, costs union, placements, capacity, two
        # outstanding aggregates — invoice totals and part-payments — plus
        # unbilled + auth/session), +1 for the per-request session write
        # (SESSION_SAVE_EVERY_REQUEST, the rolling 30-day login), +1 for
        # the credit notes taken off revenue, +1 for the rate prices the
        # forecast reads (RatePrice). The charts are the Office page's now
        # (docs/SECTION_DASHBOARDS_PLAN.md 6); its figures are on the page.
        self.assertMaxQueries(reverse('dashboard_charts'), 15)
