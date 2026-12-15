"""Updates, owner first (December 2026, docs/OWNER_UPDATES.md "By owner"):
each owner with their horses beneath, and one owner's workspace in the
right-hand pane, where the yard adds its word and photos to each horse in
place, looks at the email and sends it."""

import json
from pathlib import Path

from django.conf import settings
from django.core import mail
from django.test import override_settings
from django.urls import reverse

from core.models import HorsePhoto
from core.roles_testutils import make_user_with_access

from owner_updates import sending, workspace
from owner_updates.models import OwnerLink, OwnerUpdate

from .test_owner_updates import ON, Yard, jpeg

PANE = {'HX-Request': 'true', 'HX-Target': 'update-preview-body'}


def events(response):
    return json.loads(response.get('HX-Trigger', '{}'))


@override_settings(**ON)
class OwnerListTests(Yard):
    """Comet has two owners (Ann, Bob); Dash has Cat, with no email."""

    def rows(self, **params):
        response = self.client.get(reverse('owner_updates:inbox'), params)
        self.assertEqual(response.status_code, 200)
        return response, response.context['rows']

    def test_each_owner_with_their_horses_beneath(self):
        self.draft(self.comet, held_for=['A vet visit'])
        _response, rows = self.rows()
        by_name = {row.owner.name: row for row in rows}
        # A horse with two owners is under each of them, with the same update.
        self.assertEqual([line.horse.name for line in by_name['Ann Able'].horses], ['Comet'])
        self.assertEqual([line.horse.name for line in by_name['Bob Baker'].horses], ['Comet'])
        self.assertEqual(by_name['Ann Able'].horses[0].co_owners, [self.bob])
        self.assertEqual(by_name['Ann Able'].horses[0].state, workspace.WORD)
        # Dash has had no update: no news.
        self.assertEqual(by_name['Cat Cole'].horses[0].state, workspace.STALE)

    def test_the_most_urgent_owners_first(self):
        self.draft(self.dash)                                   # Cat: ready
        self.draft(self.comet, held_for=['A vet visit'])        # Ann and Bob: a word
        _response, rows = self.rows()
        self.assertEqual([row.owner.name for row in rows], ['Ann Able', 'Bob Baker', 'Cat Cole'])
        self.assertEqual([row.state_key for row in rows], [workspace.WORD, workspace.WORD, workspace.READY])

    def test_the_filters(self):
        self.draft(self.dash)
        self.draft(self.comet, held_for=['A vet visit'])
        response, _rows = self.rows()
        counts = {f['key']: f['count'] for f in response.context['filters']}
        # Each horse has an update waiting, so none is "no news".
        self.assertEqual(counts, {'todo': 3, 'word': 2, 'ready': 1, 'stale': 0, 'all': 3})
        self.assertEqual([r.owner.name for r in self.rows(show='ready')[1]], ['Cat Cole'])
        self.assertEqual([r.owner.name for r in self.rows(show='word')[1]], ['Ann Able', 'Bob Baker'])
        OwnerUpdate.objects.filter(horse=self.dash).update(status=OwnerUpdate.Status.SKIPPED)
        self.assertEqual([r.owner.name for r in self.rows(show='stale')[1]], ['Cat Cole'])

    def test_an_owner_with_news_sent_lately_is_not_to_do(self):
        sending.send([self.draft(self.comet, comment='Well.')], self.admin)
        _response, rows = self.rows()
        self.assertEqual([r.owner.name for r in rows], ['Cat Cole'])
        _response, rows = self.rows(show='all')
        ann = next(r for r in rows if r.owner == self.ann)
        self.assertEqual(ann.horses[0].state, workspace.SENT)

    def test_a_note_puts_its_owner_in_the_list(self):
        OwnerUpdate.objects.create(kind=OwnerUpdate.Kind.NOTE, owner=self.ann, comment='Call us.')
        sending.send([self.draft(self.comet, comment='Well.')], self.admin)
        _response, rows = self.rows()
        ann = next(r for r in rows if r.owner == self.ann)
        self.assertEqual(ann.state_key, workspace.READY)
        self.assertEqual([u.comment for u in ann.ready], ['Call us.'])

    def test_the_page_carries_its_own_script_and_the_list_refreshes_itself(self):
        page = self.client.get(reverse('owner_updates:inbox')).content.decode()
        self.assertIn('data-page-script="', page)
        self.assertIn('js/owner_updates_page.js', page)
        self.assertIn('hx-trigger="updates:changed from:body"', page)
        self.assertIn(f'data-preview-url="{reverse("owner_updates:owner_work", args=[0])}"', page)
        # Every other page does not load it (core/tests/test_phone_speed.py).
        bundle = (Path(settings.BASE_DIR) / 'static' / 'js' / 'bundle.txt').read_text()
        self.assertNotIn('owner_updates_page', bundle)
        self.assertNotIn('owner_updates_page.js', self.client.get(reverse('owner_list')).content.decode())


@override_settings(**ON)
class WorkspaceTests(Yard):

    def pane(self, owner):
        return self.client.get(reverse('owner_updates:owner_work', args=[owner.pk]), headers=PANE)

    def test_the_pane_and_the_page(self):
        update = self.draft(self.comet, held_for=['A vet visit'])
        response = self.pane(self.ann)
        page = response.content.decode()
        self.assertIn('id="update-preview-content"', page)
        self.assertNotIn('<html', page)
        self.assertIn('Also goes to Bob Baker', page)
        self.assertIn('Needs your word first', page)
        self.assertIn(reverse('owner_updates:card', args=[update.pk]), page)
        self.assertIn('Nothing ready to send', page)
        # The page of its own, for Open full page and no JavaScript.
        full = self.client.get(reverse('owner_updates:owner_work', args=[self.ann.pk]))
        self.assertContains(full, '<html')
        self.assertContains(full, 'id="update-preview-body"')

    def test_an_owner_with_no_email_shares_from_the_phone(self):
        self.draft(self.dash)
        page = self.pane(self.cat).content.decode()
        self.assertIn('No email that works', page)
        self.assertIn('Share from phone', page)
        self.assertIn('No email to send to', page)

    def test_how_they_like_to_hear_and_the_notes(self):
        self.ann.preferred_channel = 'whatsapp'
        self.ann.notes = 'Call after 6pm.'
        self.ann.save()
        page = self.pane(self.ann).content.decode()
        self.assertIn('WhatsApp', page)
        self.assertIn('Call after 6pm.', page)

    def test_a_horse_with_no_update_can_start_one(self):
        page = self.pane(self.ann).content.decode()
        self.assertIn(reverse('owner_updates:owner_start', args=[self.ann.pk, self.comet.pk]), page)

    def test_view_access_reads_but_has_no_send(self):
        self.draft(self.comet)
        self.client.force_login(make_user_with_access('viewer', owners='view'))
        page = self.pane(self.ann).content.decode()
        self.assertIn('id="update-preview-content"', page)
        self.assertNotIn('data-testid="owner-send"', page)
        self.assertNotIn('data-testid="add-word"', page)


@override_settings(**ON)
class InPlaceTests(Yard):

    def card(self, update, data=None, **params):
        url = reverse('owner_updates:card', args=[update.pk])
        if data is None:
            return self.client.get(url, params, headers=PANE)
        return self.client.post(url, data, headers=PANE)

    def test_the_form_opens_in_place(self):
        update = self.draft(self.comet, held_for=['A vet visit'])
        page = self.card(update, edit='1', **{'for': self.bob.pk}).content.decode()
        self.assertIn('id="update-horse-{}"'.format(self.comet.pk), page)
        self.assertIn('data-testid="update-form"', page)
        self.assertIn(f'name="for" value="{self.bob.pk}"', page)
        self.assertIn('Also goes to Ann Able', page)    # the workspace is Bob's

    def test_a_word_saved_in_place(self):
        update = self.draft(self.comet, held_for=['A vet visit'])
        response = self.card(update, {'for': self.ann.pk, 'comment': 'Fine now.', 'plans': '', 'summary': 'Vet.'})
        page = response.content.decode()
        update.refresh_from_db()
        self.assertEqual(update.comment, 'Fine now.')
        self.assertTrue(update.can_send)
        self.assertIn('data-testid="saved"', page)
        self.assertIn('data-testid="update-view"', page)
        # The list is read again, and Send has its number (oob).
        self.assertEqual(events(response), {'updates:changed': True})
        self.assertIn(f'id="update-send-{self.ann.pk}"', page)
        self.assertIn('hx-swap-oob="true"', page)
        self.assertIn("Send Ann Able's email (1)", page)

    def test_a_form_with_a_mistake_stays_open(self):
        update = self.draft(self.comet)
        photos = [HorsePhoto.objects.create(horse=self.comet, image=jpeg(f'p{i}.jpg')) for i in range(7)]
        response = self.card(update, {'for': self.ann.pk, 'comment': 'Hi', 'summary': 'x',
                                      'photos': [p.pk for p in photos]})
        page = response.content.decode()
        self.assertIn('data-testid="update-form"', page)
        self.assertIn('6 photos at most', page)
        self.assertNotIn('updates:changed', response.get('HX-Trigger', ''))

    def test_skip_and_shared_in_place(self):
        one = self.draft(self.comet)
        response = self.card(one, {'for': self.ann.pk, 'do': 'skip'})
        one.refresh_from_db()
        self.assertEqual(one.status, OwnerUpdate.Status.SKIPPED)
        self.assertIn('Start update', response.content.decode())
        two = self.draft(self.dash)
        self.card(two, {'for': self.cat.pk, 'do': 'shared'})
        two.refresh_from_db()
        self.assertEqual(two.status, OwnerUpdate.Status.SENT)

    def test_the_fragment_alone_goes_to_the_page(self):
        update = self.draft(self.comet)
        response = self.client.get(reverse('owner_updates:card', args=[update.pk]), {'for': self.ann.pk})
        self.assertRedirects(response, reverse('owner_updates:owner_work', args=[self.ann.pk]))

    def test_start_an_update(self):
        url = reverse('owner_updates:owner_start', args=[self.ann.pk, self.comet.pk])
        response = self.client.post(url, headers=PANE)
        update = OwnerUpdate.objects.get(horse=self.comet)
        self.assertEqual(update.kind, OwnerUpdate.Kind.WEEKLY)    # this week's, from the records
        self.assertIn('data-testid="update-form"', response.content.decode())
        # This week's went already: an empty one, for the yard's own words.
        update.status = OwnerUpdate.Status.SENT
        update.save()
        self.client.post(url, headers=PANE)
        self.assertTrue(OwnerUpdate.objects.filter(horse=self.comet, kind=OwnerUpdate.Kind.QUICK,
                                                   status=OwnerUpdate.Status.DRAFT).exists())

    def test_start_only_for_a_horse_of_theirs(self):
        response = self.client.post(reverse('owner_updates:owner_start', args=[self.cat.pk, self.comet.pk]),
                                    headers=PANE)
        self.assertEqual(response.status_code, 404)

    def test_a_note_in_place(self):
        url = reverse('owner_updates:owner_note_card', args=[self.ann.pk])
        self.assertIn('data-testid="note-form"', self.client.get(url, {'edit': '1'}, headers=PANE).content.decode())
        response = self.client.post(url, {'comment': 'We will call.', 'plans': ''}, headers=PANE)
        note = OwnerUpdate.objects.get(kind=OwnerUpdate.Kind.NOTE, owner=self.ann)
        self.assertEqual(note.comment, 'We will call.')
        self.assertIn('In this email', response.content.decode())
        self.assertEqual(events(response), {'updates:changed': True})
        self.client.post(url, {'do': 'skip'}, headers=PANE)
        note.refresh_from_db()
        self.assertEqual(note.status, OwnerUpdate.Status.SKIPPED)

    def test_view_access_cannot_change(self):
        update = self.draft(self.comet)
        self.client.force_login(make_user_with_access('viewer', owners='view'))
        self.card(update, {'for': self.ann.pk, 'comment': 'No.', 'summary': 'x'})
        update.refresh_from_db()
        self.assertEqual(update.comment, '')


@override_settings(**ON)
class PhotoTests(Yard):

    def send_photo(self, update, photo):
        return self.client.post(reverse('owner_updates:photo', args=[update.pk]), {'photo': photo})

    def test_a_photo_goes_on_the_horse_and_is_ticked(self):
        update = self.draft(self.comet)
        response = self.send_photo(update, jpeg())
        self.assertEqual(response.status_code, 200)
        photo = HorsePhoto.objects.get(horse=self.comet)
        self.assertEqual(list(update.photos.all()), [photo])
        page = response.content.decode()
        self.assertIn(f'name="photos" value="{photo.pk}"', page)
        self.assertIn(' checked', page)

    def test_six_at_most(self):
        update = self.draft(self.comet)
        update.photos.set([HorsePhoto.objects.create(horse=self.comet, image=jpeg(f'p{i}.jpg')) for i in range(6)])
        response = self.send_photo(update, jpeg())
        self.assertEqual(response.status_code, 400)
        self.assertIn('6 photos at most', response.content.decode())

    def test_only_a_photo(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        update = self.draft(self.comet)
        response = self.send_photo(update, SimpleUploadedFile('a.jpg', b'not a photo', content_type='image/jpeg'))
        self.assertEqual(response.status_code, 400)
        self.assertFalse(HorsePhoto.objects.exists())

    def test_not_for_a_sent_update_or_yard_news(self):
        sent = self.draft(self.comet, status=OwnerUpdate.Status.SENT)
        self.assertEqual(self.send_photo(sent, jpeg()).status_code, 404)
        news = OwnerUpdate.objects.create(kind=OwnerUpdate.Kind.NEWS, comment='Hi')
        self.assertEqual(self.send_photo(news, jpeg()).status_code, 404)

    def test_view_access_cannot_add(self):
        update = self.draft(self.comet)
        self.client.force_login(make_user_with_access('viewer', owners='view'))
        self.assertNotEqual(self.send_photo(update, jpeg()).status_code, 200)
        self.assertFalse(HorsePhoto.objects.exists())


@override_settings(**ON)
class EmailPreviewTests(Yard):

    def test_the_email_as_the_owner_gets_it_with_no_links_made(self):
        update = self.draft(self.comet, comment='She looks well.')
        self.client.post(reverse('owner_updates:photo', args=[update.pk]), {'photo': jpeg()})
        response = self.client.get(reverse('owner_updates:owner_email', args=[self.ann.pk]))
        page = response.content.decode()
        self.assertIn('Dear Ann Able', page)
        self.assertIn('She looks well.', page)
        self.assertIn('Subject: <strong>Comet: news from the yard</strong>', page)
        self.assertNotIn('cid:', page)
        self.assertIn(settings.MEDIA_URL, page)
        self.assertFalse(OwnerLink.objects.exists())
        # Framed by this site only.
        self.assertEqual(response['X-Frame-Options'], 'SAMEORIGIN')
        self.assertEqual(response['Cache-Control'], 'private, no-store')

    def test_nothing_ready_says_so(self):
        self.draft(self.comet, held_for=['A vet visit'])
        page = self.client.get(reverse('owner_updates:owner_email', args=[self.ann.pk])).content.decode()
        self.assertIn('Nothing is ready to go to Ann Able yet', page)

    def test_the_email_that_goes_is_unchanged(self):
        update = self.draft(self.comet, comment='Well.')
        sending.send([update], self.admin)
        email = next(m for m in mail.outbox if m.to == ['ann@example.com'])
        html = email.alternatives[0][0] if email.alternatives else email.body
        self.assertNotIn('Subject:', html)
        self.assertIn('/o/', html)      # a real link to the owner's page


@override_settings(**ON)
class SendFromThePaneTests(Yard):

    def test_send_shows_the_owner_again_and_moves_on(self):
        self.draft(self.comet, comment='Well.')
        response = self.client.post(reverse('owner_updates:owner_send', args=[self.ann.pk]), headers=PANE)
        page = response.content.decode()
        self.assertIn('id="update-preview-content"', page)
        self.assertIn('hx-swap-oob="innerHTML"', page)      # the toast
        self.assertIn('Ann Able: 1 update sent', page)
        self.assertEqual(events(response), {'updates:changed': True, 'updates:sent': {'owner': self.ann.pk}})
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ['ann@example.com', 'bob.updates@example.com'])

    def test_nothing_ready_does_not_move_on(self):
        self.draft(self.comet, held_for=['A vet visit'])
        response = self.client.post(reverse('owner_updates:owner_send', args=[self.ann.pk]), headers=PANE)
        self.assertEqual(events(response), {'updates:changed': True})
        self.assertEqual(mail.outbox, [])
