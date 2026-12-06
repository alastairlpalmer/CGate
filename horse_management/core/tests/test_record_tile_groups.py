"""The Record tiles of the horse page are in groups
(docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.10).

The owner said (2 Dec 2026) that the tiles showed connected records as
separate things: a vaccination is a task of the vet, and an egg count
goes with worming. Now the vet's records are one group, Worming and Egg
count are one group, and the rest is one group.
"""

import re

from django.test import TestCase
from django.urls import reverse

from core.models import Horse
from core.roles_testutils import make_user_with_access

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
ITEM = re.compile(r'data-testid="record-group">([^<]+)</h3>|<span class="qa-tile-label">([^<]+)</span>')


def items(html):
    """The headings (in capitals here) and the tiles, in the order of the page."""
    return [(group.upper() if group else label) for group, label in ITEM.findall(html)]


class RecordTileGroupTests(TestCase):
    def setUp(self):
        self.horse = Horse.objects.create(name='Thunder', sex='gelding')
        self.sheet = reverse('horse_record_actions', args=[self.horse.pk])

    def login(self, **levels):
        self.client.force_login(make_user_with_access(f"user-{len(levels)}-{'-'.join(levels)}", **levels))

    def test_the_tiles_are_in_three_groups(self):
        self.login(health='full', horses='full', charges='full')
        html = self.client.get(self.sheet, **POPUP).content.decode()
        self.assertEqual(items(html), [
            # Treatment: care that the yard gives itself (docs/INJURY_CARE_PLAN.md, 2.2).
            'VET AND HEALTH', 'Vet visit', 'Vaccination', 'Injury', 'Condition', 'Treatment',
            'WORMS', 'Worming', 'Egg count',
            'OTHER', 'Farrier', 'Weight', 'Photo', 'Other charge',
        ])

    def test_the_record_card_of_a_computer_has_the_same_groups(self):
        self.login(health='full', horses='full')
        html = self.client.get(reverse('horse_detail', args=[self.horse.pk])).content.decode()
        card = html.split('id="quick-actions"', 1)[1].split('</div>\n            </div>', 1)[0]
        self.assertEqual(items(card)[:9], [
            'VET AND HEALTH', 'Vet visit', 'Vaccination', 'Injury', 'Condition', 'Treatment',
            'WORMS', 'Worming', 'Egg count',
        ])

    def test_a_heading_goes_across_the_two_columns(self):
        self.login(health='full', horses='view')
        html = self.client.get(self.sheet, **POPUP).content.decode()
        headings = re.findall(r'<h3 class="([^"]+)" data-testid="record-group">', html)
        self.assertEqual(len(headings), 3)
        for classes in headings:
            self.assertIn('col-span-2', classes.split())

    def test_a_mare_has_covering_in_the_last_group(self):
        mare = Horse.objects.create(name='Bella', sex='mare')
        self.login(health='full', horses='view', breeding='full')
        html = self.client.get(reverse('horse_record_actions', args=[mare.pk]), **POPUP).content.decode()
        self.assertEqual(items(html)[-4:], ['OTHER', 'Farrier', 'Weight', 'Covering'])

    def test_a_role_with_no_full_on_health_has_its_tiles_and_no_heading(self):
        self.login(health='view', horses='full', charges='full')
        html = self.client.get(self.sheet, **POPUP).content.decode()
        self.assertEqual(items(html), ['Photo', 'Other charge'])

    def test_the_phone_row_has_the_two_records_of_the_vet_together(self):
        self.login(health='full', horses='view')
        html = self.client.get(reverse('horse_detail', args=[self.horse.pk])).content.decode()
        row = html.split('class="qa-strip lg:hidden"', 1)[1].split('</div>', 1)[0]
        self.assertEqual(items(row), ['Vet visit', 'Vaccination', 'Farrier', 'More'])
