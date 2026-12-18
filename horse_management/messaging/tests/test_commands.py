"""Short commands in a message (messaging/commands.py), the day of a feed
out, and a document for a horse."""

import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from billing.models import FeedOut
from core.models import Document, Horse, HorseNote, Location, Owner, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from health.models import HorseMeasurement
from messaging import capture
from messaging.models import Capture, ChatLink, Platform

from .test_capture import data_of, labels, no_fetch
from billing.models import FeedType

MEDIA = tempfile.mkdtemp(prefix='messaging-commands-')
PDF = b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n'


@override_settings(MEDIA_ROOT=MEDIA, SITE_URL='https://yard.example')
class Case(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.today = timezone.localdate()
        self.user = make_admin('sam', first_name='Sam', last_name='Reed')
        self.link = ChatLink.objects.create(user=self.user, platform=Platform.TELEGRAM, external_id='501')
        self.top = Location.objects.create(name='Top Field', site='Home')
        self.low = Location.objects.create(name='Low Field', site='Home')
        self.owner = Owner.objects.create(name='Pat Lane')
        self.rate = RateType.objects.create(name='Grass', daily_rate='10.00')
        self.bella = self.horse('Bella', self.low)
        self.kestrel = self.horse('Kestrel', self.low)
        self.ref = 0

    def horse(self, name, place=None):
        horse = Horse.objects.create(name=name)
        if place is not None:
            Placement.objects.create(horse=horse, owner=self.owner, location=place, rate_type=self.rate,
                                     start_date=self.today - timedelta(days=30))
        return horse

    def other(self, name, **levels):
        user = make_user_with_access(name, **levels)
        return ChatLink.objects.create(user=user, platform=Platform.TELEGRAM, external_id=f'9{user.pk}')

    def send(self, text, link=None):
        self.ref += 1
        return capture.new_text(link or self.link, text, f'm{self.ref}')

    def press(self, reply, label, link=None, fetch=no_fetch):
        return capture.press(link or self.link, data_of(reply, label), fetch)


class QuestionTests(Case):

    def test_where_gives_the_field_the_owner_and_the_last_note(self):
        HorseNote.objects.create(horse=self.bella, text='Ate all of her feed.')
        reply = self.send('where bella')
        self.assertIn('Bella\nField: Low Field · Home', reply.text)
        self.assertIn('Owner: Pat Lane', reply.text)
        self.assertIn('Ate all of her feed.', reply.text)
        self.assertEqual(reply.buttons, [])
        self.assertFalse(Capture.objects.exists())
        self.assertIn('Kestrel', self.send('Where is Kestrel?').text)

    def test_where_with_no_horse_and_with_no_access(self):
        self.assertIn('No horse on the yard has "zebra"', self.send('where zebra').text)
        reply = self.send('where bella', self.other('feeder', feed='full'))
        self.assertEqual(reply.text, 'Your role in EquiTab cannot see horses.')

    def test_due_lists_the_work(self):
        self.assertEqual(self.send('due').text, 'Nothing needs action now.')
        Placement.objects.filter(horse=self.bella).update(expected_departure=self.today)
        reply = self.send('Due')
        self.assertIn('Needs action: 1', reply.text)
        self.assertIn('Bella', reply.text)
        self.assertEqual(reply.buttons, [[('Open in EquiTab', 'https://yard.example/?notifications=action')]])

    def test_due_shows_only_what_the_role_can_see(self):
        Placement.objects.filter(horse=self.bella).update(expected_departure=self.today)
        reply = self.send('due', self.other('feeder', feed='full'))
        self.assertEqual(reply.text, 'Nothing needs action now.')

    def test_field_gives_the_horses_and_the_last_feed(self):
        FeedOut.objects.create(location=self.low, date=self.today, feed_type=FeedType.starting('hay'), quantity='1 large bale',
                               quantity_numeric=1, unit='large_bales')
        reply = self.send('field low')
        self.assertIn('Low Field · Home', reply.text)
        self.assertIn('Horses (2): Bella, Kestrel', reply.text)
        self.assertIn('1 large bale of hay', reply.text)
        self.assertIn('Horses: none', self.send('field top field').text)
        self.assertIn('More than one field has "field"', self.send('field field').text)

    def test_field_leaves_out_what_the_role_cannot_see(self):
        reply = self.send('field low', self.other('mapper', locations='view'))
        self.assertEqual(reply.text, 'Low Field · Home')

    def test_a_long_message_that_starts_with_a_command_word_is_a_note(self):
        reply = self.send('Where the fence is down, Bella got out again this morning')
        self.assertIn('Which horse is this note for?', reply.text)
        capture.cancel_open(self.link)   # or the next text is the name of the horse
        reply = self.send('Move the water trough before Kestrel comes back in tonight please')
        self.assertIn('Which horse is this note for?', reply.text)

    def test_a_short_message_that_is_not_in_a_format_gets_the_formats(self):
        self.assertIn('The formats are', self.send('weight bella').text)
        self.assertIn('The formats are', self.send('due tomorrow').text)


class WeightTests(Case):

    def test_a_weight_is_saved_after_save_and_undo_removes_it(self):
        reply = self.send('weight bella 512.5')
        self.assertIn('Weight, not saved yet:\nBella: 512.5 kg', reply.text)
        self.assertEqual(labels(reply), ['Save', 'Cancel'])
        self.assertFalse(HorseMeasurement.objects.exists())
        ask = reply
        reply = self.press(ask, 'Save')
        self.assertEqual(reply.text, 'Saved: Bella 512.5 kg.')
        row = HorseMeasurement.objects.get()
        self.assertEqual((row.horse, row.date, row.weight_kg), (self.bella, self.today, Decimal('512.5')))
        self.assertEqual(row.notes, 'Sent from Telegram by Sam Reed.')
        self.assertTrue(self.press(ask, 'Save').notice)
        self.assertEqual(HorseMeasurement.objects.count(), 1)
        reply = self.press(reply, 'Undo')
        self.assertEqual(reply.text, 'Undone. The weight of Bella is removed.')
        self.assertFalse(HorseMeasurement.objects.exists())

    def test_kg_in_the_message_and_a_name_of_two_words(self):
        self.horse('Red Kite')
        self.assertIn('Red Kite: 480 kg', self.send('weight red kite 480kg').text)

    def test_the_limits_the_role_and_the_name(self):
        self.assertIn('must be from 20 kg to 1500 kg', self.send('weight bella 5').text)
        self.assertIn('No horse has "zebra"', self.send('weight zebra 500').text)
        self.horse('Bellamy')
        self.assertIn('Bella: 500 kg', self.send('weight bella 500').text)  # the exact name wins
        self.assertIn('More than one horse has "bel"', self.send('weight bel 500').text)
        reply = self.send('weight bella 500', self.other('groom', horses='full', health='view'))
        self.assertIn('cannot record a weight', reply.text)
        self.assertEqual(Capture.objects.filter(kind='weight').count(), 1)

    def test_the_role_is_read_again_at_save(self):
        link = self.other('nurse', health='full', horses='view')
        reply = self.send('weight bella 500', link)
        from core.models import Role
        Role.objects.filter(name='test-role-nurse').update(access={'health': 'view'})
        cache.clear()
        reply = self.press(reply, 'Save', ChatLink.objects.select_related('user').get(pk=link.pk))
        self.assertIn('cannot record a weight now', reply.text)
        self.assertFalse(HorseMeasurement.objects.exists())


class MoveTests(Case):

    def test_a_move_is_saved_after_save_and_undo_puts_the_horse_back(self):
        reply = self.send('move bella to top field')
        self.assertIn('Move, not saved yet:\nBella: Low Field to Top Field · Home', reply.text)
        self.assertEqual(self.bella.current_placement.location, self.low)
        reply = self.press(reply, 'Save')
        self.assertEqual(reply.text, 'Saved: Bella moved to Top Field.')
        stay = Horse.objects.get(pk=self.bella.pk).current_placement
        self.assertEqual((stay.location, stay.start_date, stay.owner, stay.rate_type),
                         (self.top, self.today, self.owner, self.rate))
        self.assertEqual(stay.notes, 'Sent from Telegram by Sam Reed.')
        self.assertEqual(Placement.objects.filter(horse=self.bella).count(), 2)
        saved = reply
        reply = self.press(saved, 'Undo')
        self.assertEqual(reply.text, 'Undone. Bella is back in Low Field.')
        stay = Horse.objects.get(pk=self.bella.pk).current_placement
        self.assertEqual((stay.location, stay.end_date), (self.low, None))
        self.assertEqual(Placement.objects.filter(horse=self.bella).count(), 1)
        self.assertTrue(self.press(saved, 'Undo').notice)

    def test_the_word_to_is_not_needed(self):
        self.horse('Red Kite', self.low)
        self.assertIn('Red Kite: Low Field to Top Field', self.send('move red kite top field').text)
        self.assertIn('Bella: Low Field to Top Field', self.send('move bella top').text)

    def test_what_cannot_be_moved(self):
        self.assertIn('is in Low Field already', self.send('move bella to low field').text)
        self.horse('Drifter')
        self.assertIn('has no stay on the yard now', self.send('move drifter to top field').text)
        self.assertIn('No horse has "zebra"', self.send('move zebra to top field').text)
        self.assertIn('No field has "moon"', self.send('move bella to moon').text)
        self.assertIn('More than one field has "field"', self.send('move bella to field').text)
        self.assertFalse(Capture.objects.exists())

    def test_the_role(self):
        reply = self.send('move bella to top field', self.other('viewer', horses='view', locations='view'))
        self.assertIn('cannot move a horse', reply.text)

    def test_a_move_that_the_app_refuses_saves_nothing(self):
        # A horse that arrived today cannot move again today.
        Placement.objects.filter(horse=self.bella).update(start_date=self.today)
        reply = self.press(self.send('move bella to top field'), 'Save')
        self.assertIn('EquiTab cannot make this move', reply.text)
        self.assertEqual(Horse.objects.get(pk=self.bella.pk).current_placement.location, self.low)
        self.assertEqual(Capture.objects.get().state, Capture.State.CANCELLED)

    def test_undo_does_not_put_back_a_horse_that_moved_again(self):
        reply = self.press(self.send('move bella to top field'), 'Save')
        Placement.objects.filter(horse=self.bella, end_date__isnull=True).update(location=self.low)
        answer = self.press(reply, 'Undo')
        self.assertTrue(answer.notice)
        self.assertIn('Not put back', answer.text)


class FeedDayTests(Case):

    def test_fed_yesterday(self):
        reply = self.send('fed yesterday 1 large bale top field')
        yesterday = self.today - timedelta(days=1)
        self.assertIn(f'Date: {yesterday:%a} {yesterday.day} {yesterday:%b %Y}', reply.text)
        self.press(reply, 'Save')
        self.assertEqual(FeedOut.objects.get().date, yesterday)

    def test_fed_today_is_the_list(self):
        self.assertEqual(self.send('fed today').text, 'No feed out is recorded for today.')
        self.press(self.send('fed 1 large bale top field'), 'Save')
        self.press(self.send('fed today 2 small bales of haylage low field'), 'Save')
        reply = self.send('Fed today?')
        self.assertEqual(
            reply.text, 'Feed out today: 2\n• Low Field: 2 small bales of haylage\n• Top Field: 1 large bale of hay')
        self.assertEqual(self.send('fed today', self.other('groom', horses='full')).text,
                         'Your role in EquiTab cannot see feed.')


class DocumentTests(Case):

    def fetch(self, file_ref):
        return PDF, 'file_7.pdf'

    def test_a_pdf_goes_to_the_documents_of_the_horse(self):
        reply = capture.new_document(self.link, 'file-9', 'Insurance 2027.pdf', 'Insurance cover', 'd1')
        self.assertIn('Which horse is this document for?', reply.text)
        reply = capture.new_text(self.link, 'bella', 'd2')
        reply = self.press(reply, 'Bella', fetch=self.fetch)
        self.assertEqual(reply.text, 'Saved: document "Insurance cover" for Bella.')
        document = Document.objects.get()
        self.assertEqual((document.horse, document.uploaded_by, document.doc_type), (self.bella, self.user, 'other'))
        self.assertTrue(document.file.name.endswith('.pdf'))
        reply = self.press(reply, 'Undo')
        self.assertEqual(reply.text, 'Undone. The document for Bella is removed.')
        self.assertFalse(Document.objects.exists())

    def test_with_no_caption_the_title_is_the_name_of_the_file(self):
        capture.new_document(self.link, 'file-9', 'Passport scan.pdf', None, 'd1')
        self.press(capture.new_text(self.link, 'bella', 'd2'), 'Bella', fetch=self.fetch)
        self.assertEqual(Document.objects.get().title, 'Passport scan')

    def test_a_file_of_a_different_type_is_refused(self):
        for name in ('run.exe', 'archive.zip', 'noextension', ''):
            reply = capture.new_document(self.link, 'file-9', name, None, f'd-{name}')
            self.assertIn('PDF or a Word file', reply.text)
        self.assertFalse(Capture.objects.exists())

    def test_a_file_that_is_not_what_its_name_says_is_refused(self):
        capture.new_document(self.link, 'file-9', 'fake.pdf', None, 'd1')
        reply = self.press(capture.new_text(self.link, 'bella', 'd2'), 'Bella',
                           fetch=lambda ref: (b'MZ this is a program', 'x.pdf'))
        self.assertIn('EquiTab cannot use this file', reply.text)
        self.assertFalse(Document.objects.exists())

    def test_the_role(self):
        reply = capture.new_document(self.other('viewer', horses='view'), 'file-9', 'a.pdf', None, 'd1')
        self.assertIn('cannot add documents', reply.text)
