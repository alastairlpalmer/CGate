"""A feed out from a message: "fed 1 large bale top field" (messaging/feed.py)."""

from datetime import timedelta
from decimal import Decimal

from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from billing.models import ChargeRequest, ExtraCharge, FeedOut, FeedStock, YardCost
from core.models import Horse, HorseNote, Location, Role
from core.roles_testutils import make_admin, make_user_with_access
from messaging import capture, feed
from messaging.models import Capture, ChatLink, Platform

from .test_capture import data_of, labels, no_fetch
from billing.models import FeedType


class ParseTests(SimpleTestCase):
    def test_the_fixed_format(self):
        cases = {
            'fed 1 large bale whitaker': (Decimal('1'), 'large_bales', 'Hay', 'whitaker'),
            'Fed 2 small bales of haylage to Top Field': (Decimal('2'), 'small_bales', 'Haylage', 'Top Field'),
            'feed 1.5 round bales in the long acre.': (Decimal('1.5'), 'round_bales', 'Hay', 'long acre'),
            'fed half a large square bale top': (Decimal('0.5'), 'large_square', 'Hay', 'top'),
            'fed a bale top field': (Decimal('1'), '', 'Hay', 'top field'),
            'fed two hay bales top field': (Decimal('2'), '', 'Hay', 'top field'),
            'fed 3 bags of hard feed at Top Field': (Decimal('3'), 'bags', 'Hard Feed', 'Top Field'),
            'fed 10kg top field': (Decimal('10'), 'kg', '', 'top field'),
            'fed 0,5 tonne hay top field': (Decimal('0.5'), 'tonnes', 'Hay', 'top field'),
            'fed: 1 big bale Top Field': (Decimal('1'), 'large_bales', 'Hay', 'Top Field'),
            'fed 1 large bale': (Decimal('1'), 'large_bales', 'Hay', ''),
            'fed 2 small bales of straw to Top Field': (Decimal('2'), 'small_bales', 'Straw', 'Top Field'),
            'fed a straw bale top field': (Decimal('1'), '', 'Straw', 'top field'),
        }
        for text, expected in cases.items():
            with self.subTest(text):
                self.assertEqual(feed.parse(text), expected)

    def test_a_note_is_not_a_feed_out(self):
        for text in ('Fed up with the mud today', 'Bella fed well', 'Feed changed to cubes for Bella',
                     'fed a carrot to Bella', 'federal', 'fed 2 carrots to Bella', ''):
            with self.subTest(text):
                self.assertIsNone(feed.parse(text))


class FeedCase(TestCase):
    def setUp(self):
        cache.clear()
        self.user = make_admin('sam', first_name='Sam', last_name='Reed')
        self.link = ChatLink.objects.create(user=self.user, platform=Platform.TELEGRAM, external_id='501')
        self.field = Location.objects.create(name='Top Field', site='Home')
        self.other = Location.objects.create(name='Low Field', site='Home')
        self.today = timezone.localdate()
        self.ref = 0

    def send(self, text, link=None):
        self.ref += 1
        return capture.new_text(link or self.link, text, f'm{self.ref}')

    def press(self, reply, label, link=None):
        return capture.press(link or self.link, data_of(reply, label), no_fetch)


class SaveTests(FeedCase):
    def test_a_full_message_asks_to_confirm_then_saves(self):
        reply = self.send('fed 1 large bale top field')
        self.assertIn('not saved yet', reply.text)
        self.assertIn('1 large bale of hay', reply.text)
        self.assertIn('Top Field', reply.text)
        self.assertEqual(labels(reply), ['Save', 'Change the feed', 'Cancel'])
        self.assertFalse(FeedOut.objects.exists())
        reply = self.press(reply, 'Save')
        self.assertEqual(reply.text, 'Saved: 1 large bale of hay fed to Top Field.')
        self.assertEqual(labels(reply), ['Undo'])
        record = FeedOut.objects.get()
        self.assertEqual(
            (record.location, record.date, record.feed_type, record.unit, record.quantity_numeric, record.quantity),
            (self.field, self.today, FeedType.starting('hay'), 'large_bales', Decimal('1'), '1 large bale'))
        self.assertEqual(record.notes, 'Sent from Telegram by Sam Reed.')
        self.assertFalse(record.is_recharged)
        self.assertEqual(record.total_cost, Decimal('0.00'))
        self.assertFalse(YardCost.objects.exists())
        saved = Capture.objects.get()
        self.assertEqual((saved.state, saved.feed_out), (Capture.State.SAVED, record))

    def test_a_second_tap_on_save_makes_one_record(self):
        reply = self.send('fed 2 small bales low field')
        self.press(reply, 'Save')
        again = self.press(reply, 'Save')
        self.assertTrue(again.notice)
        self.assertEqual(FeedOut.objects.count(), 1)

    def test_the_same_message_two_times_is_one_feed_out(self):
        first = capture.new_text(self.link, 'fed 1 large bale top field', 'same')
        self.assertIsNotNone(first)
        self.assertIsNone(capture.new_text(self.link, 'fed 1 large bale top field', 'same'))
        self.assertEqual(Capture.objects.count(), 1)

    def test_the_cost_comes_from_the_latest_delivery_and_makes_no_yard_cost(self):
        FeedStock.objects.create(site='Home', feed_type=FeedType.starting('hay'), date=self.today, quantity=10,
                                 unit='large_bales', cost=Decimal('400.00'))
        costs = YardCost.objects.count()
        self.press(self.send('fed 2 large bales top field'), 'Save')
        self.assertEqual(FeedOut.objects.get().total_cost, Decimal('80.00'))
        self.assertEqual(YardCost.objects.count(), costs)
        self.assertFalse(ExtraCharge.objects.exists())
        self.assertFalse(ChargeRequest.objects.exists())

    def test_bale_alone_asks_the_size(self):
        reply = self.send('fed 1 bale top field')
        self.assertEqual(reply.text, 'What size of bale?')
        self.assertEqual(labels(reply)[:4], ['Small bale', 'Large bale', 'Round bale', 'Large square bale'])
        reply = self.press(reply, 'Round bale')
        self.assertIn('1 round bale of hay', reply.text)
        self.assertTrue(reply.replace)
        self.press(reply, 'Save')
        self.assertEqual(FeedOut.objects.get().unit, 'round_bales')

    def test_bags_with_no_feed_ask_the_feed(self):
        reply = self.send('fed 3 bags top field')
        self.assertEqual(reply.text, 'What feed?')
        reply = self.press(reply, 'Hard Feed')
        self.assertIn('3 bags of hard feed', reply.text)
        self.press(reply, 'Save')
        self.assertEqual(FeedOut.objects.get().feed_type.name, 'Hard Feed')

    def test_change_the_feed(self):
        reply = self.send('fed 1 large bale top field')
        reply = self.press(reply, 'Change the feed')
        self.assertEqual(reply.text, 'What feed?')
        reply = self.press(reply, 'Haylage')
        self.assertIn('1 large bale of haylage', reply.text)
        self.press(reply, 'Save')
        self.assertEqual(FeedOut.objects.get().feed_type.name, 'Haylage')

    def test_cancel_saves_nothing(self):
        reply = self.press(self.send('fed 1 large bale top field'), 'Cancel')
        self.assertEqual(reply.text, 'Cancelled. Nothing is saved.')
        self.assertFalse(FeedOut.objects.exists())
        self.assertEqual(Capture.objects.get().state, Capture.State.CANCELLED)


class FieldTests(FeedCase):
    def test_part_of_a_name_that_two_fields_have_asks_which(self):
        reply = self.send('fed 1 large bale field')
        self.assertEqual(reply.text, 'Which field?')
        self.assertEqual(labels(reply), ['Low Field', 'Top Field', 'Cancel'])
        reply = self.press(reply, 'Low Field')
        self.assertIn('Field: Low Field', reply.text)
        self.press(reply, 'Save')
        self.assertEqual(FeedOut.objects.get().location, self.other)

    def test_the_same_name_at_two_sites_shows_the_site(self):
        Location.objects.create(name='Top Field', site='Away')
        reply = self.send('fed 1 large bale top field')
        self.assertEqual(labels(reply), ['Top Field · Away', 'Top Field · Home', 'Cancel'])

    def test_an_exact_name_wins_over_a_longer_name(self):
        Location.objects.create(name='Top Field Annexe', site='Home')
        reply = self.send('fed 1 large bale top field')
        self.assertIn('not saved yet', reply.text)

    def test_an_unknown_field_saves_nothing(self):
        reply = self.send('fed 1 large bale whitaker')
        self.assertIn('No field has "whitaker" in its name', reply.text)
        self.assertFalse(Capture.objects.exists())

    def test_an_archived_field_is_not_found(self):
        Location.objects.filter(pk=self.field.pk).update(is_archived=True)
        reply = self.send('fed 1 large bale top field')
        self.assertIn('No field has', reply.text)

    def test_a_field_that_is_archived_before_save(self):
        reply = self.send('fed 1 large bale top field')
        Location.objects.filter(pk=self.field.pk).update(is_archived=True)
        reply = self.press(reply, 'Save')
        self.assertIn('Nothing is saved', reply.text)
        self.assertFalse(FeedOut.objects.exists())

    def test_no_field_and_a_mistake_give_the_format(self):
        self.assertIn('Which field?', self.send('fed 1 large bale').text)
        self.assertIn('To record feed, send for example', self.send('fed 2 buckets top field').text)
        self.assertFalse(Capture.objects.exists())


class RuleTests(FeedCase):
    def test_a_role_with_no_feed_access_cannot_record(self):
        groom = make_user_with_access('groom', horses='full', feed='view')
        link = ChatLink.objects.create(user=groom, platform=Platform.TELEGRAM, external_id='502')
        reply = self.send('fed 1 large bale top field', link)
        self.assertIn('cannot record feed', reply.text)
        self.assertFalse(Capture.objects.exists())

    def test_the_role_is_read_again_at_save(self):
        feeder = make_user_with_access('feeder', feed='full')
        link = ChatLink.objects.create(user=feeder, platform=Platform.TELEGRAM, external_id='503')
        reply = self.send('fed 1 large bale top field', link)
        Role.objects.filter(name='test-role-feeder').update(access={'feed': 'view'})
        cache.clear()
        reply = self.press(reply, 'Save', ChatLink.objects.select_related('user').get(pk=link.pk))
        self.assertIn('cannot record feed now', reply.text)
        self.assertFalse(FeedOut.objects.exists())

    def test_another_person_cannot_press_the_button(self):
        reply = self.send('fed 1 large bale top field')
        other = ChatLink.objects.create(
            user=make_admin('pat'), platform=Platform.TELEGRAM, external_id='504')
        answer = self.press(reply, 'Save', other)
        self.assertTrue(answer.notice)
        self.assertFalse(FeedOut.objects.exists())

    def test_a_note_that_starts_with_fed_is_a_note(self):
        Horse.objects.create(name='Bella')
        reply = self.send('Fed up with the mud, Bella was fine')
        self.assertIn('Which horse is this note for?', reply.text)
        self.press(reply, 'Bella')
        self.assertEqual(HorseNote.objects.count(), 1)

    def test_a_feed_out_is_not_taken_as_the_name_of_a_horse(self):
        Horse.objects.create(name='Bella')
        self.send('Bella ate well')  # a note that waits for its horse
        reply = self.send('fed 1 large bale top field')
        self.assertIn('not saved yet', reply.text)

    def test_cancel_open_stops_a_feed_out(self):
        self.send('fed 1 large bale top field')
        self.assertEqual(capture.cancel_open(self.link), 1)

    def test_the_quantity_has_a_limit(self):
        self.assertIn('Nothing is saved', self.send('fed 0 large bales top field').text)
        self.assertIn('Nothing is saved', self.send('fed 100000 large bales top field').text)
        self.assertFalse(Capture.objects.exists())


class UndoTests(FeedCase):
    def saved(self):
        return self.press(self.send('fed 1 large bale top field'), 'Save')

    def test_undo_deletes_the_feed_out(self):
        reply = self.press(self.saved(), 'Undo')
        self.assertEqual(reply.text, 'Undone. The feed out for Top Field is removed.')
        self.assertFalse(FeedOut.objects.exists())
        self.assertEqual(Capture.objects.get().state, Capture.State.UNDONE)
        self.assertTrue(self.press(self.saved_reply(), 'Undo').notice)

    def saved_reply(self):
        pk = Capture.objects.get().pk
        return capture.Reply('', [[('Undo', f'c:{pk}:u')]])

    def test_undo_stops_after_24_hours(self):
        reply = self.saved()
        Capture.objects.update(saved_at=timezone.now() - timedelta(hours=25))
        self.assertIn('Undo stops after 24 hours', self.press(reply, 'Undo').text)
        self.assertTrue(FeedOut.objects.exists())

    def test_undo_does_not_remove_a_feed_out_that_now_bills_owners(self):
        reply = self.saved()
        FeedOut.objects.update(is_recharged=True)
        self.assertIn('now has charges', self.press(reply, 'Undo').text)
        self.assertTrue(FeedOut.objects.exists())
