"""'Add horses' on a location (core.views.locations.log_arrival).

Until December 2026 this was "Log arrival": a page of its own that listed
only the horses with no location. A horse in a field could not go into a
barn from the barn. Now every active horse that is not here is listed: a
horse with no location arrives, with the owner and the rate chosen here; a
horse in another location moves here and keeps its own owner and rate. The
form opens in the pop-up sheet (docs/ADD_HORSES_HERE_PLAN.md).
"""

import json
import re
from datetime import timedelta
from decimal import Decimal

from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType, StableStay
from core.roles_testutils import make_admin, make_user_with_access
from core.stables import StableService, add_stables

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
SHEET = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'loc-sheet-detail'}
BARN = Location.LocationType.BARN


class AddFixture(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.client.force_login(make_admin('boss'))
        self.helen = Owner.objects.create(name='Helen Marsh')
        self.tom = Owner.objects.create(name='Tom Ellery')
        self.grass = RateType.objects.create(name='Grass', daily_rate=Decimal('6.00'))
        self.box = RateType.objects.create(name='Box', daily_rate=Decimal('20.00'))
        self.barn = Location.objects.create(
            name='Top Yard', site='Colgate', location_type=BARN, layout='row', capacity=8,
        )
        add_stables(self.barn, 4)
        self.field = Location.objects.create(name='Bottom Field', site='Colgate')
        self.paddock = Location.objects.create(name='Pony Paddock', site='Colgate')
        # In the barn already: not offered.
        self.ginger = self.horse('Ginger', self.barn, self.helen, self.box)
        # In a field: moves in.
        self.ash = self.horse('Ash', self.field, self.tom, self.grass)
        # No location: arrives.
        self.bob = Horse.objects.create(name='King Bob')
        self.url = reverse('location_arrive', args=[self.barn.pk])

    def horse(self, name, location, owner, rate, days=30):
        horse = Horse.objects.create(name=name, sex='mare')
        Placement.objects.create(
            horse=horse, owner=owner, location=location, rate_type=rate,
            start_date=self.today - timedelta(days=days),
        )
        return horse

    def data(self, *horses, **extra):
        data = {
            'horses': [horse.pk for horse in horses],
            'arrival_date': self.today.isoformat(),
            'notes': '',
        }
        data.update(extra)
        return data

    def stay(self, horse):
        return horse.placements.get(end_date__isnull=True)

    def said(self, response):
        return [str(message) for message in get_messages(response.wsgi_request)]

    def sheet(self, url=None, user=None):
        if user is not None:
            self.client.force_login(user)
        return self.client.get(url or self.url, **POPUP).content.decode()

    def names(self, html, group):
        part = html.split(f'data-testid="add-group-{group}"', 1)
        if len(part) == 1:
            return []
        body = part[1].split('</ul>', 1)[0]
        return re.findall(r'<span class="move-pick-name">([^<]+)</span>', body)


class SheetTests(AddFixture):
    """What the sheet shows."""

    def test_the_sheet_gets_the_form_only_and_a_direct_visit_gets_a_page(self):
        sheet = self.sheet()
        self.assertIn('data-testid="add-horses-form"', sheet)
        self.assertNotIn('<html', sheet)
        self.assertIn(f'hx-post="{self.url}"', sheet)
        page = self.client.get(self.url).content.decode()
        self.assertIn('<h1 class="page-title">Add horses</h1>', page)
        self.assertIn('data-testid="add-horses-form"', page)
        self.assertNotIn('hx-post=', page.split('data-testid="add-horses-form"', 1)[0].rsplit('<form', 1)[1])

    def test_horses_with_no_location_and_horses_elsewhere_are_both_listed(self):
        sheet = self.sheet()
        self.assertEqual(self.names(sheet, 'arrive'), ['King Bob'])
        self.assertEqual(self.names(sheet, 'move'), ['Ash'])
        self.assertIn('In Bottom Field &middot; Tom Ellery', sheet)

    def test_horses_here_already_and_inactive_horses_are_not_listed(self):
        Horse.objects.create(name='Long Gone', is_active=False)
        sheet = self.sheet()
        self.assertNotIn('Ginger', sheet)
        self.assertNotIn('Long Gone', sheet)

    def test_the_search_text_has_the_name_the_owner_and_the_location(self):
        response = self.client.get(self.url, **POPUP)
        horses = json.loads(response.context['horses_json'])
        self.assertEqual(horses[str(self.ash.pk)], {'f': 'ash tom ellery bottom field', 'm': True, 'o': ''})
        self.assertEqual(horses[str(self.bob.pk)], {'f': 'king bob', 'm': False, 'o': ''})
        self.assertIn('data-testid="add-search"', response.content.decode())

    def test_an_arriving_horse_brings_its_owner_on_record_for_the_form(self):
        OwnershipShare.objects.create(horse=self.bob, owner=self.tom, share_percentage=100, is_primary_contact=True)
        response = self.client.get(self.url, **POPUP)
        horses = json.loads(response.context['horses_json'])
        self.assertEqual(horses[str(self.bob.pk)]['o'], str(self.tom.pk))
        row = response.content.decode().split(f'value="{self.bob.pk}"', 1)[1].split('</li>', 1)[0]
        self.assertIn('Tom Ellery', row)

    def test_a_horse_that_came_to_its_location_today_cannot_be_ticked(self):
        late = self.horse('Echo', self.paddock, self.helen, self.grass, days=0)
        sheet = self.sheet()
        row = sheet.split(f'value="{late.pk}"', 1)[1].split('</li>', 1)[0]
        self.assertIn('disabled', row.split('>', 1)[0])
        self.assertIn('Came to Pony Paddock today', row)

    def test_nothing_to_add_says_so(self):
        Horse.objects.exclude(pk=self.ginger.pk).delete()
        sheet = self.sheet()
        self.assertIn('data-testid="add-empty"', sheet)
        self.assertIn('data-testid="add-submit" disabled', sheet)


class SaveTests(AddFixture):
    def test_one_save_arrives_one_horse_and_moves_another(self):
        response = self.client.post(self.url, self.data(
            self.bob, self.ash, owner=self.helen.pk, rate_type=self.box.pk,
        ), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertIn('popup:saved', response['HX-Trigger'])

        arrived = self.stay(self.bob)
        self.assertEqual(
            (arrived.location, arrived.owner, arrived.rate_type, arrived.start_date),
            (self.barn, self.helen, self.box, self.today),
        )
        moved = self.stay(self.ash)
        # The move keeps the horse's own owner and rate, not the ones chosen
        # for the arrival.
        self.assertEqual(
            (moved.location, moved.owner, moved.rate_type, moved.start_date),
            (self.barn, self.tom, self.grass, self.today),
        )
        old = self.ash.placements.get(location=self.field)
        self.assertEqual(old.end_date, self.today - timedelta(days=1))

        said = self.said(response)
        self.assertIn('1 horse arrived at Top Yard.', said)
        self.assertIn('Ash moved to Top Yard.', said)

    def test_moves_alone_need_no_owner_or_rate(self):
        response = self.client.post(self.url, self.data(self.ash), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.stay(self.ash).location, self.barn)

    def test_an_arrival_with_no_owner_or_rate_stays_in_the_form(self):
        response = self.client.post(self.url, self.data(self.bob, self.ash), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Choose the owner of King Bob.')
        self.assertContains(response, 'Choose the rate for King Bob.')
        self.assertFalse(Placement.objects.filter(horse=self.bob).exists())
        # Nothing moved either: the form is all or nothing until it is valid.
        self.assertEqual(self.stay(self.ash).location, self.field)
        # The ticks are kept.
        self.assertEqual(
            sorted(json.loads(response.context['ticked_json'])),
            sorted([str(self.bob.pk), str(self.ash.pk)]),
        )

    def test_no_horse_ticked_is_an_error(self):
        response = self.client.post(self.url, self.data(), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Choose at least one horse.')

    def test_a_new_rate_changes_the_horses_that_move_only(self):
        self.client.post(self.url, self.data(
            self.bob, self.ash, owner=self.helen.pk, rate_type=self.grass.pk,
            new_rate_type=self.box.pk,
        ), **POPUP)
        self.assertEqual(self.stay(self.ash).rate_type, self.box)
        self.assertEqual(self.stay(self.bob).rate_type, self.grass)

    def test_a_move_keeps_the_expected_departure_of_the_horse(self):
        leaving = self.today + timedelta(days=20)
        Placement.objects.filter(horse=self.ash).update(expected_departure=leaving)
        self.client.post(self.url, self.data(
            self.ash, expected_departure=(self.today + timedelta(days=5)).isoformat(),
        ), **POPUP)
        self.assertEqual(self.stay(self.ash).expected_departure, leaving)

    def test_a_forced_post_of_a_horse_that_came_today_moves_nothing(self):
        late = self.horse('Echo', self.paddock, self.helen, self.grass, days=0)
        response = self.client.post(self.url, self.data(late), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No horse was added:')
        self.assertContains(response, 'Echo:')
        self.assertEqual(self.stay(late).location, self.paddock)

    def test_one_horse_that_cannot_come_leaves_the_others_alone(self):
        late = self.horse('Echo', self.paddock, self.helen, self.grass, days=0)
        response = self.client.post(self.url, self.data(late, self.ash), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.stay(self.ash).location, self.barn)
        self.assertEqual(self.stay(late).location, self.paddock)
        self.assertTrue(any(m.startswith('Not added: Echo:') for m in self.said(response)))

    def test_a_horse_placed_by_someone_else_since_the_form_opened_moves(self):
        # Shown as "no location" in the form; placed a moment later.
        Placement.objects.create(
            horse=self.bob, owner=self.tom, location=self.paddock, rate_type=self.grass,
            start_date=self.today - timedelta(days=3),
        )
        response = self.client.post(self.url, self.data(self.bob), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.stay(self.bob).owner, self.tom)
        self.assertEqual(self.stay(self.bob).location, self.barn)

    def test_the_moved_horses_message_has_an_undo(self):
        response = self.client.post(self.url, self.data(self.ash), **POPUP)
        message = [m for m in get_messages(response.wsgi_request) if 'moved to' in str(m)][0]
        self.assertIn('undo:' + reverse('group_move_undo'), message.extra_tags)

    def test_a_future_date_is_refused(self):
        response = self.client.post(self.url, self.data(
            self.ash, arrival_date=(self.today + timedelta(days=1)).isoformat(),
        ), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.stay(self.ash).location, self.field)

    def test_going_over_the_limit_says_so(self):
        # A barn's limit is its stables in use, never a typed number
        # (core.stables.sync_barn_capacity): 3 of the 4 go out of use.
        for stable in self.barn.stables.exclude(label='1'):
            stable.in_use = False
            stable.save()
        self.barn.refresh_from_db()
        self.assertEqual(self.barn.capacity, 1)
        response = self.client.post(self.url, self.data(self.ash), **POPUP)
        self.assertIn('Top Yard now has 2 horses. Its limit is 1.', self.said(response))

    def test_a_direct_visit_saves_and_goes_to_the_location(self):
        response = self.client.post(self.url, self.data(self.ash))
        self.assertRedirects(response, reverse('location_detail', args=[self.barn.pk]), fetch_redirect_response=False)
        self.assertEqual(self.stay(self.ash).location, self.barn)

    def test_an_archived_location_in_the_sheet_closes_it_with_the_reason(self):
        self.paddock.is_archived = True
        self.paddock.archived_at = timezone.now()
        self.paddock.save()
        response = self.client.get(reverse('location_arrive', args=[self.paddock.pk]), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertIn('popup:saved', response['HX-Trigger'])
        self.assertIn('Pony Paddock is archived. Restore it before you add horses to it.', self.said(response))


class RoleTests(AddFixture):
    def test_a_role_that_cannot_move_horses_gets_only_the_horses_with_no_location(self):
        keeper = make_user_with_access('keeper', locations='full', horses='view')
        sheet = self.sheet(user=keeper)
        self.assertEqual(self.names(sheet, 'arrive'), ['King Bob'])
        self.assertEqual(self.names(sheet, 'move'), [])
        self.assertIn('data-testid="add-no-move"', sheet)
        self.assertNotIn('data-testid="add-stable"', sheet)

    def test_and_it_cannot_move_one_by_posting(self):
        keeper = make_user_with_access('keeper', locations='full', horses='view')
        self.client.force_login(keeper)
        response = self.client.post(self.url, self.data(self.ash), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.stay(self.ash).location, self.field)

    def test_a_role_without_locations_full_is_refused(self):
        looker = make_user_with_access('looker', locations='view', horses='full')
        self.client.force_login(looker)
        response = self.client.post(self.url, self.data(self.ash), **POPUP)
        self.assertIn(response.status_code, (302, 403))
        self.assertEqual(self.stay(self.ash).location, self.field)


class StableTests(AddFixture):
    def stable(self, label):
        return self.barn.stables.get(label=str(label))

    def test_a_barn_offers_its_stables(self):
        sheet = self.sheet()
        self.assertIn('data-testid="add-stable"', sheet)
        self.assertIn('name="stable"', sheet)

    def test_a_field_offers_no_stable(self):
        sheet = self.sheet(reverse('location_arrive', args=[self.paddock.pk]))
        self.assertNotIn('data-testid="add-stable"', sheet)

    def test_one_horse_and_a_stable_puts_it_in_the_stable(self):
        stable = self.stable(3)
        response = self.client.post(self.url, self.data(self.ash, stable=stable.pk), **POPUP)
        self.assertEqual(response.status_code, 204)
        stay = StableStay.objects.get(horse=self.ash, end_date__isnull=True)
        self.assertEqual(stay.stable, stable)
        self.assertIn('Ash moved to Top Yard. Ash is in stable 3.', self.said(response))

    def test_an_arrival_into_a_stable(self):
        stable = self.stable(2)
        response = self.client.post(self.url, self.data(
            self.bob, owner=self.helen.pk, rate_type=self.box.pk, stable=stable.pk,
        ), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(StableStay.objects.get(horse=self.bob, end_date__isnull=True).stable, stable)

    def test_two_horses_and_a_stable_is_refused(self):
        response = self.client.post(self.url, self.data(
            self.bob, self.ash, owner=self.helen.pk, rate_type=self.box.pk, stable=self.stable(1).pk,
        ), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A stable is for one horse at a time.')
        self.assertFalse(Placement.objects.filter(horse=self.bob).exists())

    def test_a_taken_stable_undoes_the_move(self):
        stable = self.stable(1)
        StableService.assign(self.ginger, stable, self.today)
        response = self.client.post(self.url, self.data(self.ash, stable=stable.pk), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No horse was added:')
        self.assertEqual(self.stay(self.ash).location, self.field)

    def test_a_stable_in_the_link_is_chosen(self):
        stable = self.stable(4)
        sheet = self.sheet(f'{self.url}?stable={stable.pk}')
        self.assertRegex(sheet, rf'<option value="{stable.pk}" selected>')


class EntryPointTests(AddFixture):
    def popup_link(self, html, testid):
        tag = html.split(f'data-testid="{testid}"', 1)[0].rsplit('<a ', 1)[1]
        self.assertIn('hx-target="#popup-body"', tag)
        self.assertIn('hx-select="unset"', tag)
        self.assertIn('hx-push-url="false"', tag)
        return tag

    def test_the_locations_board_opens_the_sheet(self):
        html = self.client.get(reverse('location_preview', args=[self.barn.pk]), **SHEET).content.decode()
        tag = self.popup_link(html, 'loc-arrival-link')
        self.assertIn('data-popup-title="Add horses to Top Yard"', tag)
        self.assertIn('Add horses here', html)
        empty = self.client.get(reverse('location_preview', args=[self.paddock.pk]), **SHEET).content.decode()
        self.popup_link(empty, 'loc-log-arrival')

    def test_the_location_page_opens_the_sheet(self):
        html = self.client.get(reverse('location_detail', args=[self.barn.pk])).content.decode()
        self.popup_link(html, 'location-add-horses')

    def test_an_empty_location_on_the_horse_list_opens_the_sheet(self):
        html = self.client.get(reverse('horse_list') + '?group_by=location&show_empty=1').content.decode()
        link = re.search(rf'<a href="{reverse("location_arrive", args=[self.paddock.pk])}"[^>]*>', html)
        self.assertIsNotNone(link)
        self.assertIn('hx-target="#popup-body"', link.group(0))

    def test_an_empty_stable_offers_a_horse_from_another_location(self):
        stable = self.barn.stables.get(label='4')
        html = self.client.get(
            reverse('stable_panel', args=[self.barn.pk, stable.pk]), **POPUP,
        ).content.decode()
        tag = self.popup_link(html, 'stable-bring-in')
        self.assertIn(f'?stable={stable.pk}', tag)
