"""The Diary card of the horse page (core/views/notes.py)."""

from django.test import TestCase
from django.urls import reverse

from core.models import Horse, HorseNote
from core.roles_testutils import make_admin, make_user_with_access


class DiaryTests(TestCase):

    def setUp(self):
        self.user = make_admin('sam', first_name='Sam', last_name='Reed')
        self.client.force_login(self.user)
        self.horse = Horse.objects.create(name='Bella')
        self.page = reverse('horse_detail', args=[self.horse.pk])

    def test_add_a_note(self):
        response = self.client.post(reverse('horse_note_add', args=[self.horse.pk]), {'text': '  Did not eat up. '})
        self.assertRedirects(response, self.page + '#diary', fetch_redirect_response=False)
        note = HorseNote.objects.get()
        self.assertEqual((note.horse, note.text, note.created_by), (self.horse, 'Did not eat up.', self.user))
        response = self.client.get(self.page)
        self.assertContains(response, 'Did not eat up.')
        self.assertContains(response, 'Sam Reed')

    def test_empty_and_long_notes_are_refused(self):
        url = reverse('horse_note_add', args=[self.horse.pk])
        self.client.post(url, {'text': '   '})
        self.client.post(url, {'text': 'x' * 2001})
        self.assertFalse(HorseNote.objects.exists())

    def test_the_text_is_escaped(self):
        HorseNote.objects.create(horse=self.horse, text='<script>alert(1)</script>')
        response = self.client.get(self.page)
        self.assertNotContains(response, '<script>alert(1)</script>')
        self.assertContains(response, '&lt;script&gt;alert(1)&lt;/script&gt;')

    def test_delete(self):
        note = HorseNote.objects.create(horse=self.horse, text='A note.')
        self.assertEqual(self.client.get(reverse('horse_note_delete', args=[note.pk])).status_code, 405)
        self.client.post(reverse('horse_note_delete', args=[note.pk]))
        self.assertFalse(HorseNote.objects.exists())
        self.assertEqual(HorseNote.history.filter(history_type='-').count(), 1)

    def test_only_the_ten_newest_show(self):
        for number in range(12):
            HorseNote.objects.create(horse=self.horse, text=f'Note number {number:02d}.')
        response = self.client.get(self.page)
        # The card shows 10. The Timeline shows all 12 (core/horse_record.py).
        self.assertEqual([note.text for note in response.context['diary_notes']][-1], 'Note number 02.')
        self.assertContains(response, 'Note number 11.')
        self.assertContains(response, 'Note number 01.', count=1)
        self.assertContains(response, 'The 10 newest notes are shown.')

    def test_view_only_reads_and_cannot_change(self):
        note = HorseNote.objects.create(horse=self.horse, text='A note to read.')
        self.client.force_login(make_user_with_access('viewer', horses='view', dashboard='full'))
        response = self.client.get(self.page)
        self.assertContains(response, 'A note to read.')
        self.assertNotContains(response, 'data-testid="diary-add"')
        self.assertNotContains(response, reverse('horse_note_delete', args=[note.pk]))
        self.client.post(reverse('horse_note_add', args=[self.horse.pk]), {'text': 'No.'})
        self.client.post(reverse('horse_note_delete', args=[note.pk]))
        self.assertEqual(list(HorseNote.objects.values_list('text', flat=True)), ['A note to read.'])

    def test_yard_staff_add_a_note_and_delete_only_their_own(self):
        theirs = HorseNote.objects.create(horse=self.horse, text='A note of Sam.', created_by=self.user)
        no_name = HorseNote.objects.create(horse=self.horse, text='A note with no person.')
        groom = make_user_with_access('groom', horses='view', horse_notes='full', dashboard='full')
        self.client.force_login(groom)
        self.assertContains(self.client.get(self.page), 'data-testid="diary-add"')
        self.client.post(reverse('horse_note_add', args=[self.horse.pk]), {'text': 'Lost a shoe.'})
        mine = HorseNote.objects.get(created_by=groom)
        response = self.client.get(self.page)
        self.assertContains(response, reverse('horse_note_delete', args=[mine.pk]))
        for note in (theirs, no_name):
            self.assertNotContains(response, reverse('horse_note_delete', args=[note.pk]))
            self.assertEqual(self.client.post(reverse('horse_note_delete', args=[note.pk])).status_code, 403)
        self.client.post(reverse('horse_note_delete', args=[mine.pk]))
        self.assertEqual(set(HorseNote.objects.all()), {theirs, no_name})

    def test_add_notes_needs_view_on_horses(self):
        self.client.force_login(make_user_with_access('odd', horse_notes='full', dashboard='full'))
        self.assertEqual(self.client.post(reverse('horse_note_add', args=[self.horse.pk]), {'text': 'No.'}).status_code, 403)
        self.assertFalse(HorseNote.objects.exists())

    def test_no_card_for_view_only_with_no_notes(self):
        self.client.force_login(make_user_with_access('viewer', horses='view', dashboard='full'))
        self.assertNotContains(self.client.get(self.page), 'data-testid="diary-card"')
