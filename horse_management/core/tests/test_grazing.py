"""Grazing days per field and grass mix age (core.grazing, core.views.grazing).

A yard asked to record how many days each field was grazed, and by how
many horses, cattle and sheep, so it can see which grass mix gives the
most grazing; and the age of each field's mix, to know when to re-seed.
Horses come from their stays and turnouts; cattle and sheep are groups
(LivestockGrazing); the mix is the field's latest sowing (FieldSowing).
"""

from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.grazing import field_grazing, grazing_report, sowing_segments, tally
from core.models import (
    FieldSowing, GrassMix, Horse, LivestockGrazing, Location, Owner, Placement, RateType,
)
from core.roles_testutils import make_admin, make_user_with_access

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


def window(start, end):
    return {'start': start, 'end': end}


class TallyTests(TestCase):
    def test_days_grazed_is_the_union_and_animal_days_add_up(self):
        spans = [
            (date(2026, 1, 1), date(2026, 1, 10), 'horse', 1),   # 10 days
            (date(2026, 1, 5), date(2026, 1, 12), 'horse', 1),   # 8 days, overlaps
            (date(2026, 1, 20), date(2026, 1, 21), 'sheep', 40),  # 2 days
        ]
        result = tally(spans, date(2026, 1, 1), date(2026, 1, 31))
        self.assertEqual(result['days_grazed'], 12 + 2)
        self.assertEqual(result['horse_days'], 18)
        self.assertEqual(result['sheep_days'], 80)
        self.assertEqual(result['cattle_days'], 0)
        self.assertEqual(result['lu_days'], 18 + 80 * 0.15)

    def test_spans_are_clipped_to_the_segment(self):
        spans = [(date(2025, 12, 1), date(2026, 1, 3), 'cattle', 5)]
        result = tally(spans, date(2026, 1, 1), date(2026, 1, 31))
        self.assertEqual(result['days_grazed'], 3)
        self.assertEqual(result['cattle_days'], 15)

    def test_sowing_segments_split_the_window_by_mix(self):
        loc = Location.objects.create(name='Top', site='Main')
        a = GrassMix.objects.create(name='A')
        b = GrassMix.objects.create(name='B')
        s1 = FieldSowing.objects.create(location=loc, grass_mix=a, sown_on=date(2026, 3, 1))
        s2 = FieldSowing.objects.create(location=loc, grass_mix=b, sown_on=date(2026, 6, 1))
        segments = sowing_segments([s1, s2], date(2026, 1, 1), date(2026, 12, 31))
        self.assertEqual(segments, [
            (None, date(2026, 1, 1), date(2026, 2, 28)),
            (s1, date(2026, 3, 1), date(2026, 5, 31)),
            (s2, date(2026, 6, 1), date(2026, 12, 31)),
        ])


class ReportTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.owner = Owner.objects.create(name='Jo')
        self.rate = RateType.objects.create(name='Grass', daily_rate=Decimal('5'))
        self.field = Location.objects.create(name='Long Field', site='Main')
        self.barn = Location.objects.create(name='Barn', site='Main', location_type='barn', layout='row')
        self.ley = GrassMix.objects.create(name='Long ley', reseed_after_years=5)

    def place(self, location, start, end=None):
        horse = Horse.objects.create(name=f'H{Horse.objects.count()}')
        Placement.objects.create(horse=horse, owner=self.owner, location=location,
                                 rate_type=self.rate, start_date=start, end_date=end)

    def test_horses_cattle_and_sheep_on_one_field(self):
        start = self.today - timedelta(days=9)
        self.place(self.field, start)                     # 10 days to today
        self.place(self.field, start, start + timedelta(days=1))  # 2 days
        LivestockGrazing.objects.create(location=self.field, kind='cattle', head_count=3,
                                        start_date=start, end_date=start + timedelta(days=4))
        LivestockGrazing.objects.create(location=self.field, kind='sheep', head_count=20,
                                        start_date=self.today)
        row = field_grazing(self.field, window(start, self.today + timedelta(days=30)))
        self.assertEqual(row['days_grazed'], 10)
        self.assertEqual(row['horse_days'], 12)
        self.assertEqual(row['cattle_days'], 15)
        self.assertEqual(row['sheep_days'], 20)  # only today: the future does not count

    def test_barns_are_not_in_the_report(self):
        report = grazing_report(window(self.today - timedelta(days=30), self.today))
        self.assertEqual([r['location'] for r in report['fields']], [self.field])

    def test_mix_gets_the_grazing_of_the_days_it_was_in(self):
        start = self.today - timedelta(days=19)
        old = GrassMix.objects.create(name='Old mix')
        FieldSowing.objects.create(location=self.field, grass_mix=old, sown_on=start - timedelta(days=400))
        FieldSowing.objects.create(location=self.field, grass_mix=self.ley, sown_on=start + timedelta(days=10))
        self.place(self.field, start)  # 20 days: 10 under each mix
        report = grazing_report(window(start, self.today))
        by_mix = {r['mix'].name: r for r in report['mixes']}
        self.assertEqual(by_mix['Old mix']['days_grazed'], 10)
        self.assertEqual(by_mix['Long ley']['days_grazed'], 10)
        self.assertEqual(by_mix['Long ley']['pct_grazed'], 100)

    def test_reseed_due_and_status(self):
        sowing = FieldSowing.objects.create(location=self.field, grass_mix=self.ley,
                                            sown_on=date(2021, 5, 1))
        self.assertEqual(sowing.reseed_due, date(2026, 5, 1))
        self.assertEqual(sowing.reseed_status(date(2026, 6, 1)), 'overdue')
        self.assertEqual(sowing.reseed_status(date(2026, 1, 1)), 'soon')
        self.assertEqual(sowing.reseed_status(date(2025, 1, 1)), 'ok')
        self.assertEqual(sowing.age_years(date(2026, 5, 1)), 5.0)

    def test_leap_day_sowing(self):
        sowing = FieldSowing(location=self.field, grass_mix=self.ley, sown_on=date(2024, 2, 29))
        self.assertEqual(sowing.reseed_due, date(2029, 2, 28))

    def test_field_with_records_cannot_be_deleted(self):
        LivestockGrazing.objects.create(location=self.field, kind='sheep', head_count=5, start_date=self.today)
        self.assertTrue(any('cattle or sheep' in b for b in self.field.delete_blockers()))


class ViewTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.client.force_login(make_admin('boss'))
        self.field = Location.objects.create(name='Long Field', site='Main')

    def test_grazing_tab_and_report_render(self):
        mix = GrassMix.objects.create(name='Horse ley')
        FieldSowing.objects.create(location=self.field, grass_mix=mix, sown_on=self.today - timedelta(days=3000))
        response = self.client.get(reverse('location_detail', args=[self.field.pk]) + '?tab=grazing')
        self.assertContains(response, 'Horse ley')
        self.assertContains(response, 'Re-seed overdue')
        response = self.client.get(reverse('grazing_report'))
        self.assertContains(response, 'Grass mixes compared')
        self.assertContains(response, 'Fields to re-seed')

    def test_barn_has_no_grazing_tab(self):
        barn = Location.objects.create(name='Barn', site='Main', location_type='barn', layout='row')
        response = self.client.get(reverse('location_detail', args=[barn.pk]) + '?tab=grazing')
        self.assertEqual(response.context['current_tab'], 'current')
        self.assertEqual(self.client.get(reverse('livestock_add', args=[barn.pk]), **POPUP).status_code, 404)

    def test_add_sowing_with_a_new_mix(self):
        response = self.client.post(reverse('field_sowing_add', args=[self.field.pk]), {
            'new_mix_name': 'Herbal ley', 'new_mix_years': '4',
            'sown_on': (self.today - timedelta(days=10)).isoformat(),
        }, **POPUP)
        self.assertEqual(response.status_code, 204)
        sowing = self.field.sowings.get()
        self.assertEqual((sowing.grass_mix.name, sowing.grass_mix.reseed_after_years), ('Herbal ley', 4))

    def test_typed_name_of_an_existing_mix_reuses_it(self):
        GrassMix.objects.create(name='Herbal ley')
        self.client.post(reverse('field_sowing_add', args=[self.field.pk]), {
            'new_mix_name': 'herbal ley', 'sown_on': self.today.isoformat(),
        }, **POPUP)
        self.assertEqual(GrassMix.objects.count(), 1)

    def test_sowing_in_the_future_is_refused(self):
        mix = GrassMix.objects.create(name='A')
        response = self.client.post(reverse('field_sowing_add', args=[self.field.pk]), {
            'grass_mix': mix.pk, 'sown_on': (self.today + timedelta(days=1)).isoformat(),
        }, **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(FieldSowing.objects.exists())

    def test_add_edit_and_remove_livestock(self):
        url = reverse('livestock_add', args=[self.field.pk])
        response = self.client.post(url, {
            'kind': 'sheep', 'head_count': '30', 'start_date': self.today.isoformat(),
        }, **POPUP)
        self.assertEqual(response.status_code, 204)
        group = self.field.livestock_grazings.get()
        self.client.post(reverse('livestock_edit', args=[self.field.pk, group.pk]), {
            'kind': 'sheep', 'head_count': '25', 'start_date': self.today.isoformat(),
            'end_date': self.today.isoformat(),
        }, **POPUP)
        group.refresh_from_db()
        self.assertEqual((group.head_count, group.end_date), (25, self.today))
        self.client.post(reverse('livestock_delete', args=[self.field.pk, group.pk]))
        self.assertFalse(LivestockGrazing.objects.exists())

    def test_end_before_start_is_refused(self):
        response = self.client.post(reverse('livestock_add', args=[self.field.pk]), {
            'kind': 'cattle', 'head_count': '2', 'start_date': self.today.isoformat(),
            'end_date': (self.today - timedelta(days=1)).isoformat(),
        }, **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(LivestockGrazing.objects.exists())

    def test_view_only_user_sees_report_but_cannot_add(self):
        viewer = make_user_with_access('viewer', locations='view')
        self.client.force_login(viewer)
        self.assertEqual(self.client.get(reverse('grazing_report')).status_code, 200)
        response = self.client.post(reverse('livestock_add', args=[self.field.pk]), {
            'kind': 'sheep', 'head_count': '3', 'start_date': self.today.isoformat(),
        })
        self.assertNotEqual(response.status_code, 204)
        self.assertFalse(LivestockGrazing.objects.exists())

    def test_grass_mix_add_and_edit(self):
        self.client.post(reverse('grass_mix_add'), {'name': 'Ley', 'reseed_after_years': '6'}, **POPUP)
        mix = GrassMix.objects.get()
        self.client.post(reverse('grass_mix_edit', args=[mix.pk]),
                         {'name': 'Ley', 'reseed_after_years': '8'}, **POPUP)
        mix.refresh_from_db()
        self.assertEqual(mix.reseed_after_years, 8)
        response = self.client.post(reverse('grass_mix_add'), {'name': 'ley', 'reseed_after_years': '6'}, **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(GrassMix.objects.count(), 1)
