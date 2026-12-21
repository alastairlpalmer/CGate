"""Messaging capture: the rules, with no messaging app (messaging/capture.py)."""

import io
import shutil
import tempfile
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from core.models import Horse, HorseNote, HorsePhoto, Role
from core.roles_testutils import make_admin, make_user_with_access
from messaging import capture
from messaging.models import Capture, ChatLink, LinkCode, Platform
from training.models import TrainingNote

MEDIA = tempfile.mkdtemp(prefix='messaging-capture-')


def jpeg():
    data = io.BytesIO()
    Image.new('RGB', (40, 30), 'brown').save(data, 'JPEG')
    return data.getvalue()


def fetch(file_ref):
    return jpeg(), 'photo.jpg'


def no_fetch(file_ref):
    raise AssertionError('No file is needed here.')


def data_of(reply, label):
    """The data of the button whose label starts with ``label``."""
    for row in reply.buttons:
        for text, data in row:
            if text.startswith(label):
                return data
    raise AssertionError(f'No button {label!r} in {reply.buttons}')


def labels(reply):
    return [text for row in reply.buttons for text, _ in row]


@override_settings(MEDIA_ROOT=MEDIA)
class CaptureCase(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.user = make_admin('sam', first_name='Sam', last_name='Reed')
        self.link = ChatLink.objects.create(user=self.user, platform=Platform.TELEGRAM, external_id='501')
        self.bella = Horse.objects.create(name='Bella')
        self.kestrel = Horse.objects.create(name='Kestrel')
        self.gone = Horse.objects.create(name='Bellamy', is_active=False)

    def save_photo(self, ref='m1', horse=None, category='condition', caption=''):
        horse = horse or self.bella
        reply = capture.new_photo(self.link, 'file-1', caption, ref)
        reply = capture.press(self.link, self.pick(reply, horse), no_fetch)
        return capture.press(self.link, data_of(reply, dict(HorsePhoto.Category.choices)[category]), fetch)

    def pick(self, reply, horse):
        """The data of the horse's button. Searches by name if it is not shown."""
        if horse.name not in labels(reply):
            reply = capture.new_text(self.link, horse.name, 'search')
        return data_of(reply, horse.name)


class PhotoTests(CaptureCase):

    def test_photo_is_saved_to_the_selected_horse_with_the_persons_name(self):
        reply = capture.new_photo(self.link, 'file-1', 'Looks well', 'm1')
        self.assertIn('Which horse is this photo for?', reply.text)
        self.assertFalse(HorsePhoto.objects.exists())

        reply = capture.new_text(self.link, 'bel', 'm2')
        # A horse that has left is not offered.
        self.assertEqual(labels(reply), ['Bella', 'Cancel'])

        reply = capture.press(self.link, data_of(reply, 'Bella'), no_fetch)
        self.assertIn('What type of photo of Bella', reply.text)
        self.assertTrue(reply.replace)
        self.assertNotIn('Vet visit', labels(reply))

        reply = capture.press(self.link, data_of(reply, 'Injury'), fetch)
        self.assertEqual(reply.text, 'Saved: Injury photo of Bella.')
        self.assertEqual(labels(reply), ['Undo'])
        photo = HorsePhoto.objects.get()
        self.assertEqual((photo.horse, photo.category, photo.caption, photo.uploaded_by),
                         (self.bella, 'injury', 'Looks well', self.user))
        self.assertTrue(photo.image.name)
        self.assertEqual(Capture.objects.get().state, Capture.State.SAVED)
        self.assertIsNotNone(ChatLink.objects.get().last_used_at)

    def test_a_horse_named_in_the_caption_is_offered_first(self):
        reply = capture.new_photo(self.link, 'file-1', 'kestrel after work', 'm1')
        self.assertEqual(labels(reply), ['Kestrel', 'Cancel'])

    def test_part_of_a_word_is_not_a_name(self):
        Horse.objects.create(name='Art')
        reply = capture.new_photo(self.link, 'file-1', 'a good start', 'm1')
        self.assertEqual(labels(reply), ['Cancel'])

    def test_search_with_no_match(self):
        capture.new_photo(self.link, 'file-1', '', 'm1')
        reply = capture.new_text(self.link, 'zzz', 'm2')
        self.assertIn('No horse has "zzz" in its name', reply.text)
        self.assertFalse(Capture.objects.filter(kind=Capture.Kind.NOTE).exists())

    def test_the_same_message_two_times_makes_one_capture(self):
        self.assertIsNotNone(capture.new_photo(self.link, 'file-1', '', 'm1'))
        self.assertIsNone(capture.new_photo(self.link, 'file-1', '', 'm1'))
        self.assertEqual(Capture.objects.count(), 1)

    def test_two_presses_save_one_photo(self):
        reply = capture.new_photo(self.link, 'file-1', '', 'm1')
        reply = capture.press(self.link, self.pick(reply, self.bella), no_fetch)
        data = data_of(reply, 'Condition')
        capture.press(self.link, data, fetch)
        again = capture.press(self.link, data, fetch)
        self.assertTrue(again.notice)
        self.assertEqual(HorsePhoto.objects.count(), 1)

    def test_recent_horses_and_same_again(self):
        self.save_photo('m1', self.kestrel, 'markings')
        reply = capture.new_photo(self.link, 'file-2', '', 'm2')
        self.assertEqual(labels(reply), ['Same again: Kestrel · Markings', 'Kestrel', 'Cancel'])
        reply = capture.press(self.link, data_of(reply, 'Same again'), fetch)
        self.assertEqual(reply.text, 'Saved: Markings photo of Kestrel.')
        self.assertEqual(HorsePhoto.objects.filter(horse=self.kestrel, category='markings').count(), 2)

    def test_same_again_stops_after_ten_minutes(self):
        self.save_photo('m1', self.kestrel)
        Capture.objects.update(saved_at=timezone.now() - timedelta(minutes=11))
        reply = capture.new_photo(self.link, 'file-2', '', 'm2')
        self.assertEqual(labels(reply), ['Kestrel', 'Cancel'])

    def test_cancel(self):
        reply = capture.new_photo(self.link, 'file-1', '', 'm1')
        reply = capture.press(self.link, data_of(reply, 'Cancel'), no_fetch)
        self.assertEqual(reply.text, 'Cancelled. Nothing is saved.')
        self.assertEqual(Capture.objects.get().state, Capture.State.CANCELLED)
        # The next text is a new note, not a search.
        reply = capture.new_text(self.link, 'Bella ate up', 'm2')
        self.assertIn('Which horse is this note for?', reply.text)

    def test_a_file_that_is_not_an_image_is_refused(self):
        reply = capture.new_photo(self.link, 'file-1', '', 'm1')
        reply = capture.press(self.link, self.pick(reply, self.bella), no_fetch)
        reply = capture.press(self.link, data_of(reply, 'Other'), lambda ref: (b'not an image', 'x.jpg'))
        self.assertIn('EquiTab cannot use this file', reply.text)
        self.assertFalse(HorsePhoto.objects.exists())

    def test_a_failed_download_keeps_the_capture_open(self):
        def broken(ref):
            raise capture.FetchError('EquiTab could not get the photo from Telegram.')

        reply = capture.new_photo(self.link, 'file-1', '', 'm1')
        reply = capture.press(self.link, self.pick(reply, self.bella), no_fetch)
        data = data_of(reply, 'Condition')
        failed = capture.press(self.link, data, broken)
        self.assertTrue(failed.notice)
        self.assertEqual(Capture.objects.get().state, Capture.State.NEEDS_CATEGORY)
        self.assertEqual(capture.press(self.link, data, fetch).text, 'Saved: Condition photo of Bella.')

    def test_undo_is_a_soft_delete(self):
        reply = self.save_photo()
        reply = capture.press(self.link, data_of(reply, 'Undo'), no_fetch)
        self.assertEqual(reply.text, 'Undone. The photo of Bella is removed.')
        self.assertFalse(HorsePhoto.objects.exists())
        self.assertEqual(HorsePhoto.all_objects.deleted().get().deleted_by, self.user)
        again = capture.press(self.link, f'c:{Capture.objects.get().pk}:u', no_fetch)
        self.assertTrue(again.notice)

    def test_undo_stops_after_24_hours(self):
        reply = self.save_photo()
        Capture.objects.update(saved_at=timezone.now() - timedelta(hours=25))
        reply = capture.press(self.link, data_of(reply, 'Undo'), no_fetch)
        self.assertTrue(reply.notice)
        self.assertTrue(HorsePhoto.objects.exists())

    def test_a_button_of_a_different_person_does_nothing(self):
        reply = self.save_photo()
        other = ChatLink.objects.create(user=make_admin('alex'), platform=Platform.TELEGRAM, external_id='777')
        answer = capture.press(other, data_of(reply, 'Undo'), no_fetch)
        self.assertEqual(answer.text, capture.GONE)
        self.assertTrue(HorsePhoto.objects.exists())

    def test_data_that_is_not_a_button_does_nothing(self):
        for data in ('', None, 'c:1', 'c:abc:u', 'x:1:u', 'c:1:k:../etc', 'c:99999:x'):
            self.assertEqual(capture.press(self.link, data, no_fetch).text, capture.GONE)

    def test_a_horse_that_left_cannot_be_selected(self):
        reply = capture.new_photo(self.link, 'file-1', '', 'm1')
        pk = Capture.objects.get().pk
        answer = capture.press(self.link, f'c:{pk}:h:{self.gone.pk}', no_fetch)
        self.assertTrue(answer.notice)
        self.assertIsNone(Capture.objects.get().horse)
        self.assertIsNotNone(reply)


class NoteTests(CaptureCase):

    def test_note_is_saved_to_the_selected_horse(self):
        reply = capture.new_text(self.link, 'Bella was a little stiff behind today.', 'm1')
        self.assertEqual(labels(reply), ['Bella', 'Cancel'])
        reply = capture.press(self.link, data_of(reply, 'Bella'), no_fetch)
        self.assertEqual(reply.text, 'Saved: note for Bella.')
        note = HorseNote.objects.get()
        self.assertEqual((note.horse, note.text, note.created_by),
                         (self.bella, 'Bella was a little stiff behind today.', self.user))
        self.assertFalse(TrainingNote.objects.exists())

    def test_undo_deletes_the_note(self):
        reply = capture.new_text(self.link, 'Bella ate up.', 'm1')
        reply = capture.press(self.link, data_of(reply, 'Bella'), no_fetch)
        reply = capture.press(self.link, data_of(reply, 'Undo'), no_fetch)
        self.assertEqual(reply.text, 'Undone. The note for Bella is removed.')
        self.assertFalse(HorseNote.objects.exists())

    def test_undo_of_a_note_from_before_the_diary(self):
        # Before 12 Dec 2026 a note was saved as a training note.
        old = TrainingNote.objects.create(horse=self.bella, text='Old note.', created_by=self.user)
        saved = Capture.objects.create(
            link=self.link, kind=Capture.Kind.NOTE, message_ref='old', text='Old note.', horse=self.bella,
            note=old, state=Capture.State.SAVED, saved_at=timezone.now(),
        )
        reply = capture.press(self.link, f'c:{saved.pk}:u', no_fetch)
        self.assertEqual(reply.text, 'Undone. The note for Bella is removed.')
        self.assertFalse(TrainingNote.objects.exists())

    def test_a_note_that_is_too_long(self):
        reply = capture.new_text(self.link, 'x' * 2001, 'm1')
        self.assertIn('too long', reply.text)
        self.assertFalse(Capture.objects.exists())

    @override_settings(TRAINING_ENABLED=False)
    def test_notes_do_not_need_training(self):
        reply = capture.new_text(self.link, 'Bella ate up.', 'm1')
        capture.press(self.link, data_of(reply, 'Bella'), no_fetch)
        self.assertTrue(HorseNote.objects.exists())


class RoleTests(CaptureCase):

    def link_for(self, name, **levels):
        user = make_user_with_access(name, **levels)
        return ChatLink.objects.create(user=user, platform=Platform.TELEGRAM, external_id=name)

    def test_view_only_cannot_add(self):
        link = self.link_for('viewer', horses='view', training='view')
        self.assertIn('cannot add photos', capture.new_photo(link, 'f', '', 'm1').text)
        self.assertIn('cannot add notes or photos', capture.new_text(link, 'Bella ate up.', 'm2').text)
        self.assertFalse(Capture.objects.exists())

    def test_horses_full_adds_photos_and_notes(self):
        link = self.link_for('groom', horses='full')
        self.assertIn('Which horse', capture.new_photo(link, 'f', '', 'm1').text)
        capture.cancel_open(link)
        self.assertIn('Which horse', capture.new_text(link, 'Bella ate up.', 'm2').text)

    def test_training_access_alone_adds_nothing(self):
        link = self.link_for('rider', training='full')
        self.assertIn('cannot add notes or photos', capture.new_text(link, 'Bella ate up.', 'm3').text)
        self.assertIn('cannot add photos', capture.new_photo(link, 'f', '', 'm4').text)

    def test_the_role_is_read_again_at_save(self):
        link = self.link_for('groom', horses='full')
        reply = capture.new_photo(link, 'f', 'bella', 'm1')
        reply = capture.press(link, data_of(reply, 'Bella'), no_fetch)
        Role.objects.filter(name='test-role-groom').update(access={'horses': 'view'})
        link = ChatLink.objects.get(pk=link.pk)
        reply = capture.press(link, data_of(reply, 'Condition'), fetch)
        self.assertIn('cannot add photos now', reply.text)
        self.assertFalse(HorsePhoto.objects.exists())


class LinkTests(CaptureCase):

    def test_a_code_links_one_time(self):
        user = make_admin('jo', first_name='Jo')
        code = LinkCode.issue(user, Platform.TELEGRAM)
        self.assertFalse(LinkCode.objects.filter(code_hash=code).exists())
        reply = capture.link_account(Platform.TELEGRAM, 900, 'Jo (@jo)', code)
        self.assertIn('Linked. You are Jo in EquiTab.', reply.text)
        link = capture.find_link(Platform.TELEGRAM, 900)
        self.assertEqual((link.user, link.display_name), (user, 'Jo (@jo)'))
        self.assertEqual(capture.link_account(Platform.TELEGRAM, 901, '', code).text, capture.BAD_CODE)
        self.assertIsNone(capture.find_link(Platform.TELEGRAM, 901))

    def test_an_old_code_and_a_wrong_code_are_refused(self):
        code = LinkCode.issue(self.user, Platform.TELEGRAM)
        LinkCode.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(capture.link_account(Platform.TELEGRAM, 900, '', code).text, capture.BAD_CODE)
        self.assertEqual(capture.link_account(Platform.TELEGRAM, 900, '', 'wrong').text, capture.BAD_CODE)

    def test_a_new_code_stops_the_one_before(self):
        first = LinkCode.issue(self.user, Platform.TELEGRAM)
        LinkCode.issue(self.user, Platform.TELEGRAM)
        self.assertEqual(capture.link_account(Platform.TELEGRAM, 900, '', first).text, capture.BAD_CODE)

    def test_tries_are_limited(self):
        for _ in range(5):
            capture.link_account(Platform.TELEGRAM, 900, '', 'wrong')
        code = LinkCode.issue(self.user, Platform.TELEGRAM)
        self.assertIn('Too many tries', capture.link_account(Platform.TELEGRAM, 900, '', code).text)

    def test_a_new_link_replaces_the_old_one(self):
        code = LinkCode.issue(self.user, Platform.TELEGRAM)
        capture.link_account(Platform.TELEGRAM, 900, '', code)
        self.assertIsNone(capture.find_link(Platform.TELEGRAM, 501))
        self.assertEqual(capture.find_link(Platform.TELEGRAM, 900).user, self.user)

    def test_a_user_who_is_not_active_has_no_link(self):
        code = LinkCode.issue(self.user, Platform.TELEGRAM)
        self.user.is_active = False
        self.user.save()
        self.assertIsNone(capture.find_link(Platform.TELEGRAM, 501))
        self.assertEqual(capture.link_account(Platform.TELEGRAM, 900, '', code).text, capture.BAD_CODE)

    def test_unlink(self):
        capture.unlink(self.link)
        self.assertIsNone(capture.find_link(Platform.TELEGRAM, 501))
