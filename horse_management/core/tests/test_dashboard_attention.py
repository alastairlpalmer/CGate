"""Tests for the dashboard's data layer (core.dashboard.*).

The collectors are the single source of truth for "needs attention", so
these tests pin down the rules: latest record only, overdue before due,
today in the inbox and later on the strip, shared visits grouped, rows
gated by feature access and narrowed by site.
"""

from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core import reminders
from core.dashboard import activity, attention, board, breeding, money, upcoming
from core.models import (
    Document, Horse, Location, LocationUsagePeriod, Owner, Placement, RateType,
)
from core.roles_testutils import make_admin, make_user_with_access
from health.models import (
    BreedingRecord, FarrierVisit, Vaccination, VaccinationType, VetVisit,
    WormEggCount, WormingTreatment,
)
from invoicing.models import Invoice, Payment
from billing.models import FeedType


class DashboardDataTestCase(TestCase):
    def setUp(self):
        # These tests use the farrier, which a new yard has switched off.
        reminders.set_reminder('farrier', True)
        self.today = timezone.localdate()
        self.admin = make_admin(username='data-admin')
        self.owner = Owner.objects.create(name='Jo Bloggs', email='jo@example.com')
        self.rate = RateType.objects.create(name='Grass', daily_rate=5)
        self.somerford = Location.objects.create(name='Sandhills', site='Somerford', capacity=8)
        self.colgate = Location.objects.create(name='Bottom Barn', site='Colgate', capacity=6)
        self.flu = VaccinationType.objects.create(name='Flu')

    def horse(self, name, location=None, **kwargs):
        horse = Horse.objects.create(name=name, **kwargs)
        Placement.objects.create(
            horse=horse, owner=self.owner, location=location or self.somerford,
            rate_type=self.rate, start_date=self.today - timedelta(days=100),
        )
        return horse

    def vaccination(self, horse, due, given_days_ago=300):
        return Vaccination.objects.create(
            horse=horse, vaccination_type=self.flu,
            date_given=self.today - timedelta(days=given_days_ago),
            next_due_date=self.today + timedelta(days=due),
        )

    def farrier(self, horse, due, visited_days_ago=56):
        return FarrierVisit.objects.create(
            horse=horse, date=self.today - timedelta(days=visited_days_ago),
            next_due_date=self.today + timedelta(days=due),
        )

    def worming(self, horse, due, dosed_days_ago=91, product='Equest'):
        return WormingTreatment.objects.create(
            horse=horse, date=self.today - timedelta(days=dosed_days_ago),
            product_name=product,
            next_due_date=self.today + timedelta(days=due),
        )

    def invoice(self, number, total, due, status=Invoice.Status.SENT):
        return Invoice.objects.create(
            owner=self.owner, invoice_number=number,
            period_start=self.today - timedelta(days=60),
            period_end=self.today - timedelta(days=31),
            subtotal=Decimal(total), total=Decimal(total),
            status=status, due_date=self.today + timedelta(days=due),
        )

    def collect(self, user=None, **kwargs):
        return attention.collect(user or self.admin, today=self.today, **kwargs)

    def kinds(self, items):
        return [(i.kind, i.title) for i in items]


class SeverityAndSplitTests(DashboardDataTestCase):
    def test_overdue_then_today_then_later(self):
        a = self.horse('Late')
        b = self.horse('Today')
        c = self.horse('Soon')
        self.vaccination(a, -3)
        self.vaccination(b, 0)
        self.vaccination(c, 5)
        items = self.collect()
        self.assertEqual([i.title for i in items], ['Late', 'Today', 'Soon'])
        self.assertEqual([i.severity for i in items], ['overdue', 'due', 'due'])
        self.assertEqual([i.delta for i in items], [-3, 0, 5])

        inbox, later = attention.split(items, self.today)
        self.assertEqual([i.title for i in inbox], ['Late', 'Today'])
        # Today is on the strip too, so the two views agree about today.
        self.assertEqual([i.title for i in later], ['Today', 'Soon'])

    def test_horizon_bounds_the_collectors(self):
        self.vaccination(self.horse('Far'), 20)
        self.assertEqual(self.collect(), [])
        self.assertEqual(len(self.collect(horizon_days=30)), 1)

    def test_superseded_vaccination_is_ignored(self):
        horse = self.horse('Booster')
        self.vaccination(horse, -400, given_days_ago=765)   # last year's record
        self.vaccination(horse, 200, given_days_ago=165)    # re-vaccinated
        self.assertEqual(self.collect(horizon_days=30), [])

    def test_superseded_farrier_visit_is_ignored(self):
        horse = self.horse('Shod')
        self.farrier(horse, -30, visited_days_ago=72)
        self.farrier(horse, 12, visited_days_ago=30)
        items = self.collect()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].delta, 12)

    def test_inactive_horses_are_skipped(self):
        horse = self.horse('Gone')
        self.vaccination(horse, -3)
        Horse.objects.filter(pk=horse.pk).update(is_active=False)
        self.assertEqual(self.collect(), [])

    def test_items_know_where_the_horse_stands(self):
        horse = self.horse('Beech', self.colgate)
        self.vaccination(horse, -1)
        item = self.collect()[0]
        self.assertEqual((item.location, item.site), ('Bottom Barn', 'Colgate'))
        self.assertEqual(item.url, reverse('horse_detail', args=[horse.pk]))


class ActionTests(DashboardDataTestCase):
    def test_full_access_gets_a_popup_action_primary_when_overdue(self):
        horse = self.horse('Late')
        self.vaccination(horse, -3)
        [item] = self.collect()
        [action] = item.actions
        self.assertEqual(
            action.url,
            reverse('vaccination_create') + f'?horse={horse.pk}&vaccination_type={self.flu.pk}')
        self.assertEqual(action.popup_title, 'Record vaccination for Late')
        self.assertEqual(action.style, 'primary')

    def test_view_only_gets_no_actions(self):
        horse = self.horse('Late')
        self.vaccination(horse, -3)
        viewer = make_user_with_access('viewer', dashboard='full', health='view', horses='view')
        [item] = self.collect(user=viewer)
        self.assertEqual(item.actions, [])

    def test_hidden_feature_skips_its_collector(self):
        horse = self.horse('Late')
        self.vaccination(horse, -3)
        self.invoice('INV1', '100.00', -10)
        no_money = make_user_with_access('nomoney', dashboard='full', health='full', horses='view')
        self.assertEqual([i.kind for i in self.collect(user=no_money)], ['vaccination'])
        no_health = make_user_with_access('nohealth', dashboard='full', invoices='view')
        self.assertEqual([i.kind for i in self.collect(user=no_health)], ['invoice'])


class RowGroupingTests(DashboardDataTestCase):
    def test_two_horses_same_day_same_kind_become_one_visit_row(self):
        a = self.horse('Huella')
        b = self.horse('True')
        self.farrier(a, -14)
        self.farrier(b, -14)
        inbox, _ = attention.split(self.collect(), self.today)
        rows = attention.rows(inbox, self.admin)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row.kind, 'visit')
        self.assertEqual(row.severity, 'overdue')
        self.assertEqual({h.pk for h in row.horses}, {a.pk, b.pk})
        self.assertEqual(row.action.label, 'Record for 2')
        self.assertIn(f'horse_ids={a.pk}', row.action.url)
        self.assertIn(f'horse_ids={b.pk}', row.action.url)
        self.assertIn('action_type=farrier', row.action.url)

    def test_visit_row_has_no_bulk_action_for_view_only(self):
        a = self.horse('Huella')
        b = self.horse('True')
        self.farrier(a, -14)
        self.farrier(b, -14)
        viewer = make_user_with_access('viewer2', dashboard='full', health='view', horses='view')
        inbox, _ = attention.split(self.collect(user=viewer), self.today)
        [row] = attention.rows(inbox, viewer)
        self.assertEqual(row.kind, 'visit')
        self.assertIsNone(row.action)

    def test_one_horse_with_two_items_is_one_row(self):
        horse = self.horse('Punk Rock')
        self.farrier(horse, -14)
        self.vaccination(horse, 0)
        inbox, _ = attention.split(self.collect(), self.today)
        rows = attention.rows(inbox, self.admin)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].kind, 'horse')
        self.assertEqual([i.kind for i in rows[0].items], ['farrier', 'vaccination'])
        self.assertEqual(rows[0].severity, 'overdue')
        self.assertEqual(rows[0].subtitle, 'Sandhills · Somerford')

    def test_rows_sort_overdue_first_then_by_date(self):
        late = self.horse('Late')
        today = self.horse('Today')
        self.vaccination(today, 0)
        self.vaccination(late, -5)
        self.invoice('INV1', '100.00', -30)
        inbox, _ = attention.split(self.collect(), self.today)
        rows = attention.rows(inbox, self.admin)
        self.assertEqual([r.title for r in rows], ['INV1', 'Late', 'Today'])

    def test_summary_counts(self):
        self.vaccination(self.horse('Late'), -5)
        self.vaccination(self.horse('Today'), 0)
        self.vaccination(self.horse('Soon'), 6)
        self.invoice('INV1', '100.00', -30)
        items = self.collect()
        inbox, later = attention.split(items, self.today)
        rows = attention.rows(inbox, self.admin)
        summary = attention.summary(rows, later, self.today)
        self.assertEqual(summary['things'], 3)
        self.assertEqual(summary['overdue'], 2)
        self.assertEqual(summary['today'], 1)
        self.assertEqual(summary['upcoming'], 1)
        self.assertEqual(summary['money'], 1)
        self.assertEqual(summary['health'], 2)


class SiteFilterTests(DashboardDataTestCase):
    def test_site_keeps_that_sites_horses_and_siteless_items(self):
        self.vaccination(self.horse('Beech', self.somerford), -1)
        self.vaccination(self.horse('Pridie', self.colgate), -1)
        self.invoice('INV1', '100.00', -10)
        titles = sorted(i.title for i in self.collect(site='Colgate'))
        self.assertEqual(titles, ['INV1', 'Pridie'])
        self.assertEqual(len(self.collect()), 3)


class OtherCollectorTests(DashboardDataTestCase):
    def test_vet_follow_up(self):
        horse = self.horse('Sore')
        VetVisit.objects.create(
            horse=horse, date=self.today - timedelta(days=10), reason='Lame off fore',
            follow_up_date=self.today - timedelta(days=1),
        )
        [item] = self.collect()
        self.assertEqual(item.kind, 'vet')
        self.assertEqual(item.severity, 'overdue')
        self.assertIn('Lame off fore', item.detail)
        self.assertEqual(item.actions[0].url, reverse('vet_visit_create') + f'?horse={horse.pk}')

    def test_high_egg_count_until_wormed(self):
        horse = self.horse('Wormy')
        WormEggCount.objects.create(horse=horse, date=self.today - timedelta(days=5), count=450)
        [item] = self.collect()
        self.assertEqual(item.kind, 'egg_count')
        self.assertEqual(item.severity, 'info')
        self.assertIn('450 EPG', item.detail)
        self.assertTrue(attention.is_inbox(item, self.today))
        self.assertEqual(item.actions[0].url, reverse('worming_create') + f'?horse={horse.pk}')

        WormingTreatment.objects.create(horse=horse, date=self.today - timedelta(days=2), product_name='Equest')
        self.assertEqual(self.collect(), [])

    def test_low_and_old_egg_counts_are_not_items(self):
        horse = self.horse('Clean')
        WormEggCount.objects.create(horse=horse, date=self.today - timedelta(days=5), count=150)
        WormEggCount.objects.create(horse=horse, date=self.today - timedelta(days=120), count=900)
        self.assertEqual(self.collect(), [])

    def test_documents_expired_and_expiring(self):
        horse = self.horse('Insured')
        Document.objects.create(
            horse=horse, doc_type='insurance', title='Cover note', file='documents/a.pdf',
            expiry_date=self.today - timedelta(days=2),
        )
        Document.objects.create(
            owner=self.owner, doc_type='other', title='Livery agreement', file='documents/b.pdf',
            expiry_date=self.today + timedelta(days=20),
        )
        Document.objects.create(
            horse=horse, doc_type='passport', title='Passport', file='documents/c.pdf',
        )
        items = [i for i in self.collect() if i.kind == 'document']
        self.assertEqual([(i.title, i.severity) for i in items],
                         [('Insured', 'overdue'), ('Jo Bloggs', 'due')])
        self.assertEqual(items[0].detail, 'Insurance Certificate expired · Cover note')
        self.assertEqual(items[1].url, reverse('owner_detail', args=[self.owner.pk]))
        self.assertTrue(all(attention.is_inbox(i, self.today) for i in items))

    def test_departure_to_confirm_only_when_no_open_placement(self):
        leaver = Horse.objects.create(name='Leaver')
        Placement.objects.create(
            horse=leaver, owner=self.owner, location=self.somerford, rate_type=self.rate,
            start_date=self.today - timedelta(days=30), end_date=self.today - timedelta(days=1),
        )
        mover = self.horse('Mover')
        Placement.objects.create(  # closed history from a move; still placed
            horse=mover, owner=self.owner, location=self.colgate, rate_type=self.rate,
            start_date=self.today - timedelta(days=200), end_date=self.today - timedelta(days=101),
        )
        items = [i for i in self.collect() if i.kind == 'departure']
        self.assertEqual([i.title for i in items], ['Leaver'])
        self.assertEqual([a.label for a in items[0].actions], ['Confirm departed', 'Cancel departure'])
        self.assertEqual(items[0].actions[0].method, 'post')

    def test_expected_departure_is_dated_not_inbox(self):
        horse = self.horse('Leaving')
        Placement.objects.filter(horse=horse).update(expected_departure=self.today + timedelta(days=3))
        [item] = self.collect()
        self.assertEqual(item.kind, 'departure_expected')
        self.assertFalse(attention.is_inbox(item, self.today))
        self.assertEqual(item.due_date, self.today + timedelta(days=3))

    def test_invoice_balance_counts_payments(self):
        inv = self.invoice('INV1', '100.00', -10)
        Payment.objects.create(invoice=inv, date=self.today, amount=Decimal('40.00'), method='bank_transfer')
        paid = self.invoice('INV2', '50.00', -10)
        Payment.objects.create(invoice=paid, date=self.today, amount=Decimal('50.00'), method='cash')
        self.invoice('INV3', '20.00', 5)  # due next week: strip only
        self.invoice('INV4', '20.00', -5, status=Invoice.Status.DRAFT)
        items = [i for i in self.collect() if i.kind == 'invoice']
        self.assertEqual([(i.title, i.severity) for i in items], [('INV1', 'overdue'), ('INV3', 'due')])
        self.assertEqual(items[0].amount, Decimal('60.00'))
        self.assertIn('£60.00 of £100.00 outstanding', items[0].detail)
        self.assertEqual([a.label for a in items[0].actions], ['Record payment', 'Mark paid'])
        self.assertFalse(attention.is_inbox(items[1], self.today))

    def test_breeding_ehv_window_and_foal_due(self):
        mare = self.horse('Mummy', sex='mare')
        covered = self.today - timedelta(days=335)  # foal due in 5 days
        record = BreedingRecord.objects.create(
            mare=mare, stallion_name='Sire', date_covered=covered,
            status=BreedingRecord.Status.CONFIRMED,
        )
        items = self.collect()
        foal = [i for i in items if i.kind == 'foal']
        self.assertEqual(len(foal), 1)
        self.assertEqual(foal[0].due_date, record.date_foal_due)
        self.assertIn('Foal due', foal[0].detail)
        # EHV at month 9 is 275-ish days after covering: outside its window now.
        self.assertEqual([i for i in items if i.kind == 'ehv'], [])

        record.date_covered = self.today - timedelta(days=150)  # month 5 just now
        record.save()
        ehv = [i for i in self.collect() if i.kind == 'ehv']
        self.assertEqual(len(ehv), 1)
        self.assertIn('month 5', ehv[0].detail)
        # The form starts at the EHV type when the yard has one: a dose
        # that is saved as flu does not take this row off the list.
        create = reverse('vaccination_create') + f'?horse={mare.pk}'
        self.assertEqual(ehv[0].actions[0].url, create)
        ehv_type = VaccinationType.objects.create(name='Herpes (EHV)')
        [ehv] = [i for i in self.collect() if i.kind == 'ehv']
        self.assertEqual(ehv.actions[0].url, f'{create}&vaccination_type={ehv_type.pk}')


class HealthListsTests(DashboardDataTestCase):
    def test_health_page_windows(self):
        self.vaccination(self.horse('Overdue'), -3)
        self.vaccination(self.horse('Vax20'), 20)      # in: 30-day window
        self.farrier(self.horse('FarrierLate'), -2)    # out: farrier has its own page
        self.farrier(self.horse('Farrier10'), 10)      # out
        action_required, coming_up = attention.health_lists(self.admin, today=self.today)
        self.assertEqual([e['horse'].name for e in action_required], ['Overdue'])
        self.assertEqual(action_required[0]['type'], 'Vaccination')
        self.assertEqual(action_required[0]['detail'], 'Flu')
        self.assertEqual(action_required[0]['action_label'], 'Record vaccination')
        self.assertEqual([e['horse'].name for e in coming_up], ['Vax20'])

    def test_overview_page_has_no_farrier_items(self):
        self.farrier(self.horse('FarrierLate'), -2)
        self.client.force_login(self.admin)
        body = self.client.get(reverse('health_dashboard')).content.decode()
        self.assertNotIn('FarrierLate', body)
        self.assertNotIn('Record farrier visit', body)
        self.assertNotIn('Farrier Due', body)


class FarrierDueTests(DashboardDataTestCase):
    def test_farrier_page_shows_due_horses(self):
        self.farrier(self.horse('FarrierLate'), -2)   # in: overdue
        self.farrier(self.horse('Farrier10'), 10)     # in: 14-day window
        self.farrier(self.horse('Farrier20'), 20)     # out
        due = attention.farrier_due(self.admin, today=self.today)
        self.assertEqual([entry['horse'].name for entry in due], ['FarrierLate', 'Farrier10'])
        self.client.force_login(self.admin)
        body = self.client.get(reverse('farrier_list')).content.decode()
        self.assertIn('data-farrier-due', body)
        self.assertIn('2 days overdue', body)
        self.assertIn('in 10 days', body)
        self.assertNotIn('Farrier20', body.split('data-farrier-due', 1)[1].split('health-table-area', 1)[0])


class UpcomingTests(DashboardDataTestCase):
    def test_strip_and_visits(self):
        a = self.horse('Beech')
        b = self.horse('Cockey')
        self.farrier(a, 10)
        self.farrier(b, 10)
        self.vaccination(self.horse('Pridie'), 3)
        self.vaccination(self.horse('Old'), -4)
        items = self.collect()
        data = upcoming.build(items, self.admin, self.today)
        self.assertEqual(len(data['days']), 14)
        self.assertTrue(data['days'][0]['is_today'])
        self.assertEqual(data['days'][10]['count'], 2)
        self.assertEqual(data['days'][10]['dots'], ['farrier'])
        self.assertEqual(data['days'][3]['dots'], ['vaccination'])
        self.assertEqual(data['total'], 3)  # the overdue one is the inbox's business
        self.assertEqual([(v['kind'], len(v['horses'])) for v in data['visits']],
                         [('vaccination', 1), ('farrier', 2)])
        self.assertEqual(data['visits'][1]['action'].label, 'Record for 2')
        self.assertIsNotNone(data['visits'][0]['single_action'])
        self.assertEqual([e['kind'] for e in data['legend']], ['farrier', 'vaccination'])


class BoardTests(DashboardDataTestCase):
    def test_sites_tiles_rings_and_rest_days(self):
        self.horse('Beech')
        self.horse('Pridie')
        rested = Location.objects.create(name='The Banks', site='Somerford', usage=Location.Usage.RESTED)
        LocationUsagePeriod.objects.create(
            location=rested, usage=Location.Usage.RESTED,
            start_date=self.today - timedelta(days=10),
            source=LocationUsagePeriod.Source.MANUAL,
        )
        bands = board.sites_overview(today=self.today, flagged={('Somerford', 'Sandhills')})
        self.assertEqual([b['name'] for b in bands], ['Colgate', 'Somerford'])
        somerford = bands[1]
        self.assertEqual(somerford['horses'], 2)
        self.assertEqual(somerford['capacity'], 8)
        self.assertEqual(somerford['resting'], 1)
        self.assertEqual(somerford['flagged'], 1)
        tiles = {t['location'].name: t for t in somerford['tiles']}
        self.assertEqual(tiles['Sandhills']['count'], 2)
        self.assertEqual(tiles['Sandhills']['availability'], 6)
        self.assertEqual(tiles['Sandhills']['pct'], 25)
        self.assertTrue(tiles['Sandhills']['flagged'])
        # Days rested so far: clipped at today, never counting the future.
        self.assertEqual(tiles['The Banks']['rest_days'], 10)
        self.assertFalse(tiles['The Banks']['holds_horses'])

    def test_site_filter_and_archived_locations(self):
        Location.objects.create(name='Old Barn', site='Colgate', is_archived=True)
        bands = board.sites_overview(today=self.today, site='Colgate')
        self.assertEqual([b['name'] for b in bands], ['Colgate'])
        self.assertEqual([t['location'].name for t in bands[0]['tiles']], ['Bottom Barn'])
        self.assertEqual(board.site_names(), ['Colgate', 'Somerford'])


class CapacityTests(DashboardDataTestCase):
    """A location with more horses than its capacity is a Needs action row."""

    def test_over_capacity_is_listed_and_full_is_not(self):
        small = Location.objects.create(name='Hawkhill', site='Somerford', capacity=2)
        for name in ('A', 'B', 'C'):
            self.horse(name, small)
        full = Location.objects.create(name='Jones', site='Colgate', capacity=1)
        self.horse('D', full)
        items = [i for i in self.collect() if i.kind == 'capacity']
        self.assertEqual([i.title for i in items], ['Hawkhill · Somerford'])
        item = items[0]
        self.assertEqual(item.detail, 'Over capacity · 3 horses, room for 2')
        self.assertEqual(item.url, reverse('location_detail', args=[small.pk]))
        self.assertEqual((item.site, item.location), ('Somerford', 'Hawkhill'))
        # No date, so it waits in the inbox until someone moves a horse.
        self.assertTrue(attention.is_inbox(item, self.today))
        # One more horse makes a new key, so a dismissed row comes back.
        self.assertEqual(item.key, f'capacity-{small.pk}-3')

    def test_ground_without_capacity_or_horses_is_not_listed(self):
        open_field = Location.objects.create(name='Open', site='Somerford')
        self.horse('A', open_field)
        hay = Location.objects.create(name='Hay', site='Somerford', capacity=1, usage=Location.Usage.HAY)
        self.assertEqual([i for i in self.collect() if i.kind == 'capacity'], [])
        self.assertIsNotNone(hay)

    def test_needs_locations_access_and_can_be_switched_off(self):
        small = Location.objects.create(name='Hawkhill', site='Somerford', capacity=1)
        self.horse('A', small)
        self.horse('B', small)
        hidden = make_user_with_access(username='no-locations', dashboard='full', locations='hidden')
        self.assertEqual([i for i in self.collect(user=hidden) if i.kind == 'capacity'], [])
        reminders.set_reminder('capacity', False)
        self.assertEqual([i for i in self.collect() if i.kind == 'capacity'], [])


class MoneyTests(DashboardDataTestCase):
    def test_snapshot(self):
        inv = self.invoice('INV1', '100.00', -45)
        Payment.objects.create(invoice=inv, date=self.today - timedelta(days=3), amount=Decimal('40.00'), method='card')
        self.invoice('INV2', '80.00', 10)
        self.invoice('INV3', '30.00', -5, status=Invoice.Status.DRAFT)
        Invoice.objects.filter(invoice_number='INV2').update(send_error='SMTP timeout')
        data = money.snapshot(self.admin, today=self.today)
        inv_data = data['invoices']
        self.assertEqual(inv_data['drafts'], 1)
        self.assertEqual(inv_data['drafts_total'], Decimal('30.00'))
        self.assertEqual(inv_data['outstanding'], Decimal('140.00'))
        self.assertEqual(inv_data['overdue_total'], Decimal('60.00'))
        self.assertEqual(inv_data['overdue_count'], 1)
        self.assertEqual(inv_data['received_30d'], Decimal('40.00'))
        self.assertEqual(inv_data['send_errors'], 1)
        aged = {b['key']: b['amount'] for b in inv_data['aged']}
        self.assertEqual(aged['current'], Decimal('80.00'))
        self.assertEqual(aged['d60'], Decimal('60.00'))
        self.assertEqual(data['unbilled'], Decimal('0.00'))
        self.assertEqual(data['xero']['configured'], False)
        self.assertTrue(data['any'])

    def test_snapshot_respects_access(self):
        self.invoice('INV1', '100.00', -45)
        user = make_user_with_access('groom', dashboard='full', health='full')
        data = money.snapshot(user, today=self.today)
        self.assertIsNone(data['invoices'])
        self.assertIsNone(data['unbilled'])
        self.assertIsNone(data['xero'])
        self.assertFalse(data['any'])


class ActivityTests(DashboardDataTestCase):
    def test_recent_is_merged_by_date_not_per_type(self):
        from billing.models import FeedOut
        horse = self.horse('Busy')
        for n in range(25):
            Vaccination.objects.create(
                horse=horse, vaccination_type=self.flu,
                date_given=self.today - timedelta(days=n),
            )
        FeedOut.objects.create(
            location=self.somerford, date=self.today - timedelta(days=150),
            feed_type=FeedType.starting('hay'), quantity='2 bales',
        )
        days = activity.recent(self.admin, today=self.today)
        texts = [e.text for d in days for e in d['events']]
        self.assertEqual(len(texts), activity.MAX_ROWS)
        self.assertFalse(any('Hay' in t for t in texts))
        self.assertEqual(days[0]['label'], 'Today')
        self.assertEqual(days[1]['label'], 'Yesterday')

    def test_move_merges_departure_and_arrival(self):
        from core.services import PlacementService
        horse = self.horse('Mover')
        PlacementService.move_horse(horse, new_location=self.colgate, move_date=self.today - timedelta(days=2))
        days = activity.recent(self.admin, today=self.today)
        whats = [e.what for d in days for e in d['events']]
        self.assertIn('Moved from Sandhills to Bottom Barn', whats)
        self.assertNotIn('Left Sandhills', whats)
        self.assertEqual(whats.count('Arrived at Sandhills'), 1)
        move = next(e for d in days for e in d['events'] if e.kind == 'move')
        self.assertEqual([n.name for n in move.names], ['Mover'])
        self.assertEqual(move.text, 'Mover · Moved from Sandhills to Bottom Barn')

    def test_site_filter_and_access(self):
        self.horse('Here', self.somerford)
        self.horse('There', self.colgate)
        days = activity.recent(self.admin, today=self.today, site='Colgate')
        texts = [e.text for d in days for e in d['events']]
        self.assertEqual(texts, ['There · Arrived at Bottom Barn'])
        finance_only = make_user_with_access('fin', dashboard='full', invoices='view')
        self.assertEqual(activity.recent(finance_only, today=self.today), [])


class ActivityGroupingTests(DashboardDataTestCase):
    def test_same_day_visits_become_one_row_with_the_money_summed(self):
        from billing.models import ExtraCharge
        a = self.horse('MP Indigo')
        b = self.horse('Punk Rock')
        c = self.horse('Vivian')
        for horse in (a, b, c):
            visit = FarrierVisit.objects.create(
                horse=horse, date=self.today - timedelta(days=1), work_done='trim', cost=Decimal('45.00'),
            )
            # The charge the record creates must not appear as a second row.
            charge = ExtraCharge.objects.create(
                horse=horse, owner=self.owner, charge_type='farrier', date=visit.date,
                description='Trim Only', amount=Decimal('45.00'),
            )
            visit.extra_charge = charge
            visit.save()
        days = activity.recent(self.admin, today=self.today)
        events = [e for d in days for e in d['events']]
        farrier = [e for e in events if e.kind == 'farrier']
        self.assertEqual(len(farrier), 1)
        self.assertEqual(farrier[0].count, 3)
        self.assertEqual([n.name for n in farrier[0].names], ['MP Indigo', 'Punk Rock', 'Vivian'])
        self.assertEqual(farrier[0].amount, Decimal('135.00'))
        self.assertEqual(farrier[0].what, 'Farrier · Trim Only')
        self.assertEqual([e for e in events if e.kind == 'charge'], [])

    def test_hand_entered_charge_on_the_same_day_folds_into_the_visit(self):
        from billing.models import ExtraCharge
        horse = self.horse('Star')
        FarrierVisit.objects.create(horse=horse, date=self.today - timedelta(days=3), work_done='full_set')
        ExtraCharge.objects.create(
            horse=horse, owner=self.owner, charge_type='farrier', date=self.today - timedelta(days=3),
            description='Full set', amount=Decimal('81.00'),
        )
        days = activity.recent(self.admin, today=self.today)
        events = [e for d in days for e in d['events']]
        self.assertEqual([e.kind for e in events if e.kind in ('farrier', 'charge')], ['farrier'])
        self.assertEqual(next(e for e in events if e.kind == 'farrier').amount, Decimal('81.00'))

    def test_standalone_charges_still_show(self):
        from billing.models import ExtraCharge
        horse = self.horse('Bella')
        ExtraCharge.objects.create(
            horse=horse, owner=self.owner, charge_type='feed', date=self.today,
            description='Hay', amount=Decimal('45.00'),
        )
        days = activity.recent(self.admin, today=self.today)
        charges = [e for d in days for e in d['events'] if e.kind == 'charge']
        self.assertEqual(len(charges), 1)
        self.assertEqual(charges[0].what, 'Feed/Hay charge')
        self.assertEqual(charges[0].amount, Decimal('45.00'))
        self.assertEqual(charges[0].names[0].color, '')

    def test_egg_count_cost_is_on_its_own_row_not_a_second_charge_row(self):
        from billing.models import ExtraCharge
        from health.models import WormEggCount
        horse = self.horse('Dobbin')
        count = WormEggCount.objects.create(
            horse=horse, date=self.today - timedelta(days=1), count=150, cost=Decimal('18.90'),
        )
        charge = ExtraCharge.objects.create(
            horse=horse, owner=self.owner, charge_type='vet', date=count.date,
            description='Worm egg count', amount=Decimal('18.90'),
        )
        count.extra_charge = charge
        count.save()
        days = activity.recent(self.admin, today=self.today)
        events = [e for d in days for e in d['events']]
        egg = next(e for e in events if e.kind == 'egg_count')
        self.assertEqual(egg.amount, Decimal('18.90'))
        self.assertEqual([e for e in events if e.kind == 'charge'], [])

    def test_costs_are_hidden_from_users_who_cannot_see_charges(self):
        from health.models import VetVisit, WormEggCount
        horse = self.horse('Dobbin')
        day = self.today - timedelta(days=1)
        Vaccination.objects.create(horse=horse, vaccination_type=self.flu, date_given=day, cost=Decimal('31.50'))
        FarrierVisit.objects.create(horse=horse, date=day, work_done='trim', cost=Decimal('45.00'))
        VetVisit.objects.create(horse=horse, date=day, reason='Dental', cost=Decimal('95.00'))
        WormingTreatment.objects.create(horse=horse, date=day, product_name='Equest', cost=Decimal('12.40'))
        WormEggCount.objects.create(horse=horse, date=day, count=150, cost=Decimal('18.90'))
        health_kinds = {'vaccination', 'farrier', 'vet', 'worming', 'egg_count'}

        def health_events(user):
            days = activity.recent(user, today=self.today)
            return [e for d in days for e in d['events'] if e.kind in health_kinds]

        self.assertTrue(all(e.amount is not None for e in health_events(self.admin)))
        no_charges = make_user_with_access('nocharges', dashboard='full', horses='view', health='view')
        events = health_events(no_charges)
        self.assertEqual({e.kind for e in events}, health_kinds)
        self.assertEqual([e.amount for e in events], [None] * 5)

    def test_arrivals_into_one_location_group_and_carry_coat_colours(self):
        Horse.objects.all().delete()
        for name, colour in (('Pepona', 'bay'), ('Pilarita', 'grey'), ('Pollera', 'chestnut')):
            self.horse(name, color=colour)
        days = activity.recent(self.admin, today=self.today)
        arrivals = [e for d in days for e in d['events'] if e.kind == 'arrival']
        self.assertEqual(len(arrivals), 1)
        self.assertEqual(arrivals[0].what, 'Arrived at Sandhills')
        self.assertEqual({n.color for n in arrivals[0].names}, {'bay', 'grey', 'chestnut'})


class BreedingBlockTests(DashboardDataTestCase):
    def test_in_foal_entries(self):
        mare = self.horse('Mummy', sex='mare')
        BreedingRecord.objects.create(
            mare=mare, stallion_name='Sire', date_covered=self.today - timedelta(days=170),
            status=BreedingRecord.Status.CONFIRMED,
        )
        BreedingRecord.objects.create(  # not confirmed: not in foal
            mare=self.horse('Maybe', sex='mare'), stallion_name='Sire',
            date_covered=self.today - timedelta(days=20),
        )
        entries = breeding.in_foal(self.admin, today=self.today)
        self.assertEqual([e['mare'].name for e in entries], ['Mummy'])
        entry = entries[0]
        self.assertEqual(entry['day_of'], 170)
        self.assertEqual(entry['progress'], 50)
        self.assertEqual(entry['days_to_go'], 170)
        self.assertEqual(entry['next_ehv']['month'], 7)
        no_breeding = make_user_with_access('nb', dashboard='full', health='full')
        self.assertEqual(breeding.in_foal(no_breeding, today=self.today), [])


class WormingTests(DashboardDataTestCase):
    """Routine worming, which the dashboard did not read until now.

    WormingTreatment has carried a next_due_date since the microchip work
    — thirteen weeks after the dose unless the yard says otherwise — and
    nothing chased it. It joins the collectors the farrier already uses.
    """

    def test_a_dose_that_has_come_round_is_listed(self):
        horse = self.horse('Antoinette')
        self.worming(horse, 3)
        items = [i for i in self.collect() if i.kind == 'worming']
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].horse, horse)
        self.assertEqual(items[0].delta, 3)

    def test_an_overdue_dose_is_overdue(self):
        horse = self.horse('Beech')
        self.worming(horse, -5)
        item = [i for i in self.collect() if i.kind == 'worming'][0]
        self.assertEqual(item.severity, 'overdue')

    def test_a_dose_beyond_the_horizon_waits(self):
        horse = self.horse('Cedars')
        self.worming(horse, attention.HORIZON_DAYS + 10)
        self.assertEqual([i for i in self.collect() if i.kind == 'worming'], [])

    def test_only_the_latest_dose_counts(self):
        """A horse wormed twice is due once — the second dose supersedes."""
        horse = self.horse('Dave')
        self.worming(horse, -30, dosed_days_ago=120)
        self.worming(horse, 6, dosed_days_ago=85)
        items = [i for i in self.collect() if i.kind == 'worming']
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].delta, 6)

    def test_the_row_says_what_the_last_product_was(self):
        horse = self.horse('Gata')
        self.worming(horse, 2, product='Panacur')
        item = [i for i in self.collect() if i.kind == 'worming'][0]
        self.assertIn('Panacur', item.detail)

    def test_it_offers_the_form_that_records_a_dose(self):
        horse = self.horse('Hidalgo')
        self.worming(horse, -1)
        item = [i for i in self.collect() if i.kind == 'worming'][0]
        self.assertTrue(item.actions)
        self.assertIn(str(horse.pk), item.actions[0].url)

    def test_a_reader_is_told_but_given_nothing_to_press(self):
        horse = self.horse('Little')
        self.worming(horse, 1)
        viewer = make_user_with_access('worm-reader', health='view')
        item = [i for i in self.collect(viewer) if i.kind == 'worming'][0]
        self.assertEqual(item.actions, [])


class WormingAndEggCountTests(DashboardDataTestCase):
    """A horse is told to worm once, for the sharper of the two reasons.

    An egg count over 200 EPG and a routine dose both mean "worm this
    horse", and both carry the same button. Grouped by horse they would
    have made one row with the button on it twice.
    """

    def egg_count(self, horse, count=450, days_ago=10):
        return WormEggCount.objects.create(
            horse=horse, date=self.today - timedelta(days=days_ago), count=count,
        )

    def test_an_outstanding_egg_count_silences_the_routine_row(self):
        horse = self.horse('Antoinette')
        self.worming(horse, 2)
        self.egg_count(horse)
        kinds = [i.kind for i in self.collect() if i.horse == horse]
        self.assertIn('egg_count', kinds)
        self.assertNotIn('worming', kinds)

    def test_a_count_that_has_been_answered_leaves_the_routine_row_alone(self):
        """Wormed since the test: the egg count is settled, the interval is not."""
        horse = self.horse('Beech')
        self.egg_count(horse, days_ago=40)
        self.worming(horse, 2, dosed_days_ago=30)
        kinds = [i.kind for i in self.collect() if i.horse == horse]
        self.assertNotIn('egg_count', kinds)
        self.assertIn('worming', kinds)

    def test_a_low_count_does_not_silence_anything(self):
        horse = self.horse('Cedars')
        self.worming(horse, 2)
        self.egg_count(horse, count=50)
        kinds = [i.kind for i in self.collect() if i.horse == horse]
        self.assertIn('worming', kinds)

    def test_the_egg_count_is_looked_up_once_for_both_collectors(self):
        """Worming asks the same question egg counts do; it is asked once."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        for name in ('A', 'B', 'C'):
            horse = self.horse(name)
            self.worming(horse, 2)
            self.egg_count(horse)
        with CaptureQueriesContext(connection) as ctx:
            self.collect(kinds={'worming', 'egg_count'})
        egg_queries = [
            q for q in ctx.captured_queries
            if 'wormeggcount' in q['sql'].lower().replace('_', '')
        ]
        self.assertEqual(len(egg_queries), 1, egg_queries)


class WormingOnTheStripTests(DashboardDataTestCase):
    """A day's worming is one job, the way a farrier's morning is."""

    def test_a_day_of_doses_is_one_row(self):
        horses = [self.horse(name) for name in ('A', 'B', 'C')]
        for horse in horses:
            self.worming(horse, 4)
        block = upcoming.build(self.collect(), self.admin, self.today)
        worming = [v for v in block['visits'] if v['kind'] == 'worming']
        self.assertEqual(len(worming), 1)
        self.assertEqual(len(worming[0]['horses']), 3)

    def test_that_row_offers_one_form_for_all_of_them(self):
        for name in ('A', 'B', 'C'):
            self.worming(self.horse(name), 4)
        block = upcoming.build(self.collect(), self.admin, self.today)
        action = [v for v in block['visits'] if v['kind'] == 'worming'][0]['action']
        self.assertIsNotNone(action)
        self.assertIn('action_type=worming', action.url)
        self.assertEqual(action.label, 'Record for 3')

    def test_worming_earns_a_dot_on_the_strip(self):
        self.worming(self.horse('A'), 4)
        block = upcoming.build(self.collect(), self.admin, self.today)
        day = [d for d in block['days'] if d['date'] == self.today + timedelta(days=4)][0]
        self.assertIn('worming', day['dots'])
        self.assertIn('worming', [entry['kind'] for entry in block['legend']])


class VisitRowTitleTests(DashboardDataTestCase):
    """A grouped row names a few horses and counts the rest.

    Twelve names is a wall of text on a phone and says no more than three
    and a number does.
    """

    def row_for(self, kind='worming'):
        items = [i for i in self.collect() if i.kind == kind]
        return [r for r in attention.rows(items, self.admin) if r.kind == 'visit'][0]

    def due(self, horse, kind='worming'):
        if kind == 'worming':
            return self.worming(horse, 2)
        return self.farrier(horse, 2)

    def test_three_horses_are_all_named(self):
        for name in ('Ash', 'Beech', 'Cedar'):
            self.due(self.horse(name))
        self.assertEqual(self.row_for().title, 'Ash, Beech, Cedar')

    def test_more_than_three_are_named_and_counted(self):
        for name in ('Ash', 'Beech', 'Cedar', 'Dogwood', 'Elm'):
            self.due(self.horse(name))
        self.assertEqual(self.row_for().title, 'Ash, Beech, Cedar and 2 more')

    def test_the_row_still_holds_every_horse(self):
        """The names stop; the row does not. The card prints the count
        beside the subtitle (partials/dashboard/_attention_row.html), so
        capping the title loses nothing."""
        for name in ('Ash', 'Beech', 'Cedar', 'Dogwood', 'Elm'):
            self.due(self.horse(name))
        row = self.row_for()
        self.assertEqual(len(row.horses), 5)
        self.assertEqual(len(row.items), 5)

    def test_the_card_prints_the_count(self):
        # Overdue, so the row lands in Needs action (the notification centre).
        for name in ('Ash', 'Beech', 'Cedar', 'Dogwood', 'Elm'):
            self.worming(self.horse(name), -1)
        self.client.force_login(self.admin)
        body = self.client.get(reverse('notification_panel'), {'tab': 'action', 'fresh': '1'}).content.decode()
        self.assertIn('Ash, Beech, Cedar and 2 more', body)
        self.assertIn('5 horses, one visit', body)

    def test_it_applies_to_the_farrier_too(self):
        for name in ('Ash', 'Beech', 'Cedar', 'Dogwood'):
            self.due(self.horse(name), 'farrier')
        self.assertEqual(self.row_for('farrier').title, 'Ash, Beech, Cedar and 1 more')

    def test_the_row_opens_the_tab_for_its_own_kind(self):
        """Worming joining the bulk kinds found an either/or here: every
        row that was not the farrier's opened the vaccination tab."""
        for name in ('Ash', 'Beech'):
            self.due(self.horse(name))
        self.assertIn('type=worming', self.row_for().url)

    def test_the_farrier_and_vaccination_tabs_are_unchanged(self):
        for name in ('Ash', 'Beech'):
            self.due(self.horse(name), 'farrier')
        self.assertIn('type=farrier', self.row_for('farrier').url)
        for name in ('Cedar', 'Dogwood'):
            self.vaccination(self.horse(name), 2)
        self.assertIn('type=vaccinations', self.row_for('vaccination').url)


class VaccinationWindowTests(DashboardDataTestCase):
    """A course dose has a window for the next one (V1 → V2 in 21–60 days).
    The dashboard lists it from the day the window opens, says when it
    opens, and is overdue only after the deadline."""

    def course(self, horse, stage, given_days_ago):
        return Vaccination.objects.create(
            horse=horse, vaccination_type=self.flu, course_stage=stage,
            date_given=self.today - timedelta(days=given_days_ago),
        )

    def test_listed_before_the_window_opens_dated_by_its_opening(self):
        # V1 ten days ago: V2 window opens in 11 days, deadline in 50.
        self.course(self.horse('Fresh'), 'primary_1', given_days_ago=10)
        items = self.collect()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].delta, 11)
        self.assertEqual(items[0].severity, 'due')
        self.assertIn('V2 not before', items[0].detail)
        self.assertIn('due by', items[0].detail)

    def test_open_window_stays_listed_until_the_deadline(self):
        # Window opened 9 days ago; deadline is 30 days away, past the
        # 14-day horizon, and the row still shows.
        self.course(self.horse('Open'), 'primary_1', given_days_ago=30)
        items = self.collect()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].delta, 30)
        self.assertIn('V2 due by', items[0].detail)
        self.assertNotIn('not before', items[0].detail)

    def test_overdue_only_after_the_deadline(self):
        self.course(self.horse('Late'), 'primary_1', given_days_ago=65)
        items = self.collect()
        self.assertEqual(items[0].severity, 'overdue')

    def test_window_far_off_is_not_listed(self):
        self.course(self.horse('Later'), 'primary_2', given_days_ago=10)  # opens day 120
        self.assertEqual(self.collect(), [])

    def test_strip_shows_the_opening_day(self):
        self.course(self.horse('Strip'), 'primary_1', given_days_ago=10)
        strip = upcoming.build(self.collect(), self.admin, self.today)
        self.assertEqual(strip['total'], 1)
        day = [d for d in strip['days'] if d['count']][0]
        self.assertEqual(day['date'], self.today + timedelta(days=11))

    def test_plain_vaccination_unchanged(self):
        self.vaccination(self.horse('Plain'), 5)
        items = self.collect()
        self.assertEqual(items[0].delta, 5)
        self.assertEqual(items[0].detail, 'Vaccination · Flu')
