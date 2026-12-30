"""A page shows only the actions and links that the person's role can use.

Yard staff (Horses and Locations to view, no Owners) saw Move, Edit, Add
horses and a link on each owner's name. Each one ended at "Permission
Denied".
"""

import re
from datetime import timedelta
from decimal import Decimal
from html import unescape

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access

SHEET = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
RAIL = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'loc-rail-detail'}
TAP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_BOOSTED': 'true'}


class ActionsMatchRoleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        today = timezone.localdate()
        cls.owner = Owner.objects.create(name='Jo Bloggs')
        cls.field = Location.objects.create(name='Big Field', site='Colgate')
        cls.empty = Location.objects.create(name='Empty Field', site='Colgate')
        rate = RateType.objects.create(name='Grass Livery', daily_rate=Decimal('7.25'))
        cls.horse = Horse.objects.create(name='Dobbin')
        OwnershipShare.objects.create(
            horse=cls.horse, owner=cls.owner, share_percentage=100, is_primary_contact=True,
        )
        cls.stay = Placement.objects.create(
            horse=cls.horse, owner=cls.owner, location=cls.field, rate_type=rate,
            start_date=today - timedelta(days=10),
        )

    def pages(self):
        """The pages of a horse and of a location, by name."""
        horses = reverse('horse_list')
        field = reverse('location_detail', args=[self.field.pk])
        asked = {
            'horse list': (horses, {}),
            'horse list, by location': (f'{horses}?group_by=location&show_empty=1', {}),
            'horse list, search': (f'{horses}?search=Dobbin', {}),
            'movements': (f'{horses}?tab=movements', {}),
            'horse page': (reverse('horse_detail', args=[self.horse.pk]), {}),
            'location page': (field, {}),
            'location page, history': (f'{field}?tab=history', {}),
            'location page, feed': (f'{field}?tab=feed', {}),
            'locations list': (reverse('location_list'), {}),
            'location beside the map': (reverse('location_preview', args=[self.field.pk]), RAIL),
        }
        found = {}
        for name, (url, headers) in asked.items():
            response = self.client.get(url, **headers)
            self.assertEqual(response.status_code, 200, name)
            found[name] = response.content.decode()
        return found

    def addresses(self, html):
        """The address of each link, and if it opens in the sheet. The one
        menu of the horse list has 0 where the script puts the horse."""
        found = set()
        for attribute, url in re.findall(r'\b(href|hx-get|data-row-get|data-row-href)="(/[^"]*)"', html):
            url = unescape(url).replace('/horses/0/', f'/horses/{self.horse.pk}/')
            if not url.startswith(('/static/', '/media/')):
                found.add((url, attribute in ('hx-get', 'data-row-get')))
        return found

    def refused(self):
        """Each (page, address) that ends at "Permission Denied"."""
        answers = {}
        wrong = []
        for page, html in self.pages().items():
            for url, in_sheet in self.addresses(html):
                if (url, in_sheet) not in answers:
                    answers[url, in_sheet] = self.client.get(url, **(SHEET if in_sheet else TAP)).status_code
                if answers[url, in_sheet] == 403:
                    wrong.append((page, url))
        return sorted(wrong)

    def test_yard_staff_get_no_link_that_is_refused(self):
        self.client.force_login(make_user_with_access(
            'groom', dashboard='full', horses='view', locations='view', health='full',
            feed='full', charge_requests='full', horse_notes='full',
        ))
        self.assertEqual(self.refused(), [])

    def test_a_role_that_only_reads_gets_no_link_that_is_refused(self):
        self.client.force_login(make_user_with_access(
            'reader', dashboard='view', horses='view', locations='view',
        ))
        self.assertEqual(self.refused(), [])

    def test_the_owner_name_still_shows_without_its_link(self):
        self.client.force_login(make_user_with_access('groom', horses='view', locations='view'))
        pages = self.pages()
        for page in ('horse list', 'horse list, search', 'movements', 'horse page', 'location page',
                     'location page, history'):
            with self.subTest(page=page):
                self.assertIn('Jo Bloggs', pages[page])
                self.assertNotIn(reverse('owner_detail', args=[self.owner.pk]), pages[page])

    def test_a_role_with_full_access_keeps_each_action(self):
        self.client.force_login(make_admin())
        pages = self.pages()
        move = reverse('horse_move', args=[self.horse.pk])
        stay = reverse('placement_update', args=[self.stay.pk])
        place = reverse('location_update', args=[self.field.pk])
        owner = reverse('owner_detail', args=[self.owner.pk])
        for page, urls in {
            'horse list': (move, reverse('horse_move', args=[0]), reverse('horse_quick_edit', args=[0]), owner),
            'horse list, search': (owner,),
            'movements': (move, stay, owner),
            'horse page': (owner,),
            'location page': (move, place, owner, reverse('location_arrive', args=[self.field.pk]),
                              reverse('horse_new_arrival'), reverse('feed_out_create', args=[self.field.pk])),
            'location page, history': (stay, owner),
            'locations list': (place, reverse('feed_out_create', args=[self.field.pk])),
            'location beside the map': (place,),
        }.items():
            for url in urls:
                with self.subTest(page=page, url=url):
                    self.assertIn(url, pages[page])
