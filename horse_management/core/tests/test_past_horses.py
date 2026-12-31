"""Past horses: one rule, one name, and why and where a horse left.

A past horse has left: it is not active, or it had stays and none is open.
All other horses are current (core.models.HorseQuerySet). The horse list,
the owner page and the horse page's previous and next use the same rule.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin
from core.services import PlacementService
from core.views.owners import _owner_horses


class PastHorsesTestCase(TestCase):
    def setUp(self):
        self.client.force_login(make_admin(username='past-horses-admin'))
        self.owner = Owner.objects.create(name='Roz Tobin')
        self.buyer = Owner.objects.create(name='New Buyer')
        self.field = Location.objects.create(site='Home', name='Top Field', capacity=6)
        self.rate = RateType.objects.create(name='Grass', daily_rate=Decimal('5.00'))

    def place(self, name, owner=None, start=date(2026, 1, 1)):
        owner = owner or self.owner
        horse = Horse.objects.create(name=name)
        OwnershipShare.objects.create(horse=horse, owner=owner, share_percentage=Decimal('100'),
                                      is_primary_contact=True)
        Placement.objects.create(horse=horse, owner=owner, location=self.field,
                                 rate_type=self.rate, start_date=start)
        return horse


class OneRuleTests(PastHorsesTestCase):
    def test_current_and_past_split_every_horse(self):
        here = self.place('Here')
        gone = self.place('Gone')
        PlacementService.depart_horse(gone, date(2026, 3, 1))
        # Active, but its only stay ended: it is not on the yard.
        limbo = self.place('Limbo')
        Placement.objects.filter(horse=limbo).update(end_date=date(2026, 2, 1))
        new = Horse.objects.create(name='New')   # active, not placed yet
        self.assertEqual(set(Horse.objects.current()), {here, new})
        self.assertEqual(set(Horse.objects.past()), {gone, limbo})

    def test_the_owner_page_uses_the_same_rule(self):
        here = self.place('Here')
        limbo = self.place('Limbo')
        Placement.objects.filter(horse=limbo).update(end_date=date(2026, 2, 1))
        on_yard, past = _owner_horses(self.owner)
        self.assertEqual(on_yard, [here])
        self.assertEqual(past, [limbo])

    def test_the_list_counts_match_the_tabs(self):
        self.place('Here')
        Horse.objects.create(name='New')
        gone = self.place('Gone')
        PlacementService.depart_horse(gone, date(2026, 3, 1))
        response = self.client.get(reverse('horse_list'))
        self.assertEqual(response.context['total_current'], 2)
        self.assertEqual(response.context['total_departed'], 1)


class OwnerPageTests(PastHorsesTestCase):
    def test_past_horses_section_opens_and_links_to_the_list(self):
        gone = self.place('Gone')
        PlacementService.depart_horse(gone, date(2026, 3, 1), reason='retired', departed_to='Home farm')
        response = self.client.get(reverse('owner_detail', args=[self.owner.pk]))
        self.assertContains(response, '<h2 class="section-title">Past horses</h2>', html=False)
        # Closed at first; a link to the section opens it.
        self.assertContains(response, "open: window.location.hash === '#owner-past-horses'")
        self.assertContains(response, f'?status=departed&amp;owner={self.owner.pk}')
        self.assertContains(response, 'Retired')
        self.assertContains(response, 'Went to Home farm')
        self.assertNotContains(response, 'Other Horses')

    def test_a_sold_horse_stays_with_its_old_owner(self):
        horse = self.place('Sold One')
        # The owners change: the old stay ends, a new one is billed to the buyer.
        stay = horse.placements.get()
        stay.end_date = date(2026, 5, 31)
        stay.save()
        Placement.objects.create(horse=horse, owner=self.buyer, location=self.field,
                                 rate_type=self.rate, start_date=date(2026, 6, 1))
        OwnershipShare.objects.filter(horse=horse).update(owner=self.buyer)

        on_yard, past = _owner_horses(self.owner)
        self.assertEqual(on_yard, [])
        self.assertEqual(past, [horse])
        self.assertTrue(past[0].owner_changed)
        self.assertEqual(past[0].left_on, date(2026, 5, 31))
        response = self.client.get(reverse('owner_detail', args=[self.owner.pk]))
        self.assertContains(response, 'data-testid="owner-changed"')
        # The buyer has it on the yard.
        self.assertEqual(_owner_horses(self.buyer)[0], [horse])

    def test_past_horses_are_newest_first(self):
        older, newer = self.place('Older'), self.place('Newer')
        PlacementService.depart_horse(older, date(2026, 2, 1))
        PlacementService.depart_horse(newer, date(2026, 4, 1))
        self.assertEqual(_owner_horses(self.owner)[1], [newer, older])


class DepartureDetailsTests(PastHorsesTestCase):
    def test_depart_keeps_the_reason_and_destination(self):
        horse = self.place('Dobbin')
        self.client.post(reverse('horse_depart', args=[horse.pk]), {
            'departure_date': date(2026, 3, 1).isoformat(),
            'departure_reason': 'sold', 'departed_to': 'A buyer in Kent',
        })
        stay = horse.placements.get()
        self.assertEqual(stay.end_date, date(2026, 3, 1))
        self.assertEqual(stay.departure_reason, 'sold')
        self.assertEqual(stay.departed_to, 'A buyer in Kent')

    def test_an_unknown_reason_is_dropped(self):
        horse = self.place('Dobbin')
        self.client.post(reverse('horse_depart', args=[horse.pk]), {
            'departure_date': date(2026, 3, 1).isoformat(), 'departure_reason': 'stolen',
        })
        self.assertEqual(horse.placements.get().departure_reason, '')

    def test_a_scheduled_departure_keeps_the_reason_until_the_day(self):
        horse = self.place('Dobbin')
        later = timezone.localdate() + timedelta(days=7)
        PlacementService.depart_horse(horse, later, reason='other_yard', departed_to='Hill Yard')
        stay = horse.placements.get()
        self.assertIsNone(stay.end_date)
        self.assertEqual(stay.departure_reason, 'other_yard')
        # On the day, the form sends no reason: the stay keeps it.
        PlacementService.depart_horse(horse, timezone.localdate())
        stay.refresh_from_db()
        self.assertEqual(stay.departure_reason, 'other_yard')
        self.assertEqual(stay.departed_to, 'Hill Yard')

    def test_the_horse_page_shows_and_edits_them(self):
        horse = self.place('Dobbin')
        PlacementService.depart_horse(horse, date(2026, 3, 1))
        page = reverse('horse_detail', args=[horse.pk])
        self.assertContains(self.client.get(page), 'Add reason and destination')
        self.client.post(reverse('horse_departure_details', args=[horse.pk]),
                         {'departure_reason': 'died', 'departed_to': ''})
        response = self.client.get(page)
        self.assertContains(response, 'Died or put down.')
        self.assertContains(response, 'Edit reason and destination')

    def test_details_are_refused_for_a_horse_on_the_yard(self):
        horse = self.place('Dobbin')
        self.client.post(reverse('horse_departure_details', args=[horse.pk]),
                         {'departure_reason': 'sold'})
        self.assertEqual(horse.placements.get().departure_reason, '')


class HorseListTests(PastHorsesTestCase):
    def test_the_tab_is_named_past_horses_and_filters_by_reason(self):
        sold, retired = self.place('Sold One'), self.place('Retired One')
        PlacementService.depart_horse(sold, date(2026, 3, 1), reason='sold')
        PlacementService.depart_horse(retired, date(2026, 3, 1), reason='retired')
        response = self.client.get(reverse('horse_list'), {'status': 'departed'})
        self.assertContains(response, '<span class="flex-1">Past horses</span>', html=False)
        self.assertContains(response, 'id="filter-reason"')
        response = self.client.get(reverse('horse_list'), {'status': 'departed', 'reason': 'sold'})
        names = [h.name for h in response.context['horses']]
        self.assertEqual(names, ['Sold One'])

    def test_an_unknown_reason_shows_every_past_horse(self):
        gone = self.place('Gone')
        PlacementService.depart_horse(gone, date(2026, 3, 1))
        response = self.client.get(reverse('horse_list'), {'status': 'departed', 'reason': 'nonsense'})
        self.assertEqual([h.name for h in response.context['horses']], ['Gone'])
