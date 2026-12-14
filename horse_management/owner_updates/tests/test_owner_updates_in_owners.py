"""Owner updates in the Owners page (December 2026): the [Owners | Updates]
switch, each owner's updates in their panel and page, a note to one
owner, yard news for every owner, one quick message about several horses,
and the Contact part's preferences and notes (docs/OWNER_UPDATES.md)."""

from datetime import timedelta
from decimal import Decimal

from django.core import mail
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_user_with_access

from owner_updates import sending
from owner_updates.models import OwnerLink, OwnerUpdate
from owner_updates.privacy import export_rows, forget

from .test_owner_updates import END, ON, TODAY, Yard, jpeg, m4a


def pane(client, owner):
    return client.get(reverse('owner_preview', args=[owner.pk]),
                      headers={'HX-Request': 'true', 'HX-Target': 'owner-preview-body'}).content.decode()


class MoreYard(Yard):
    """The Yard, and Echo: Ann's second horse on the yard. Dee owns a horse
    that left, so yard news does not go to her."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        location = Location.objects.first()
        rate = RateType.objects.first()
        cls.echo = Horse.objects.create(name='Echo')
        OwnershipShare.objects.create(horse=cls.echo, owner=cls.ann, share_percentage=100, is_primary_contact=True)
        Placement.objects.create(horse=cls.echo, owner=cls.ann, location=location, rate_type=rate,
                                 start_date=TODAY - timedelta(days=10))
        cls.dee = Owner.objects.create(name='Dee Dale', email='dee@example.com')
        OwnershipShare.objects.create(horse=cls.lonely, owner=cls.dee, share_percentage=100, is_primary_contact=True)

    def note(self, owner, text='We will call about the vet bill.'):
        return OwnerUpdate.objects.create(kind=OwnerUpdate.Kind.NOTE, owner=owner, comment=text)

    def news(self, text='The farrier comes on Tuesday.'):
        return OwnerUpdate.objects.create(kind=OwnerUpdate.Kind.NEWS, comment=text)


@override_settings(**ON)
class KindsTests(MoreYard):

    def test_each_kind_has_the_right_horse_or_owner(self):
        bad = (
            dict(kind=OwnerUpdate.Kind.NOTE, horse=self.comet, owner=self.ann),   # a note has no horse
            dict(kind=OwnerUpdate.Kind.NOTE),                                     # a note has its owner
            dict(kind=OwnerUpdate.Kind.NEWS, owner=self.ann),                     # news is for everyone
            dict(kind=OwnerUpdate.Kind.QUICK),                                    # a quick update has a horse
            dict(kind=OwnerUpdate.Kind.WEEKLY, horse=self.comet, owner=self.ann),
        )
        for fields in bad:
            with self.subTest(fields=fields), self.assertRaises(IntegrityError), transaction.atomic():
                OwnerUpdate.objects.create(comment='x', **fields)

    def test_titles_and_names(self):
        self.assertEqual(self.note(self.ann).title, 'A note from the yard')
        self.assertEqual(str(self.note(self.bob)), 'Note to Bob Baker')
        self.assertEqual(self.news().title, 'News from the yard')
        self.assertEqual(str(self.news()), 'Yard news')

    def test_who_gets_each_kind(self):
        self.assertEqual(sending.recipients(self.note(self.bob)), [self.bob])
        self.assertEqual(sending.recipients(self.draft(self.comet)), [self.ann, self.bob])
        # Yard news: every owner with a horse on the yard, once each, A to Z.
        # Dee's horse left the yard.
        self.assertEqual(sending.recipients(self.news()), [self.ann, self.bob, self.cat])


@override_settings(**ON)
class SendingTests(MoreYard):

    def test_a_note_goes_first_in_the_owners_email_and_to_them_only(self):
        sending.send([self.draft(self.comet), self.note(self.ann)], self.admin)
        to = {m.to[0]: m for m in mail.outbox}
        self.assertEqual(set(to), {'ann@example.com', 'bob.updates@example.com'})
        ann = to['ann@example.com'].alternatives[0][0]
        self.assertLess(ann.index('A note from the yard'), ann.index('Comet: news from the yard'))
        self.assertIn('We will call about the vet bill.', ann)
        self.assertNotIn('vet bill', to['bob.updates@example.com'].alternatives[0][0])

    def test_a_note_alone_has_its_own_subject(self):
        from core.models import BusinessSettings
        name = BusinessSettings.get_settings().business_name
        sending.send([self.note(self.bob)], self.admin)
        self.assertEqual([m.subject for m in mail.outbox], [f'A note from {name}'])
        self.assertEqual(OwnerUpdate.objects.get(kind='note').sent_to[0]['owner'], self.bob.pk)

    def test_yard_news_goes_once_to_every_owner_on_the_yard(self):
        news = self.news()
        result = sending.send([news], self.admin)
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ['ann@example.com', 'bob.updates@example.com'])
        # Cat has no email: the yard can share it from a phone.
        self.assertEqual(result.no_email, [(news, [self.cat])])
        news.refresh_from_db()
        self.assertEqual(news.status, OwnerUpdate.Status.SENT)
        self.assertEqual({e['owner'] for e in news.sent_to}, {self.ann.pk, self.bob.pk})

    def test_one_quick_message_about_two_of_my_horses_is_in_my_email_once(self):
        self.client.post(reverse('owner_updates:quick'), {
            'about': 'horses', 'horses': [self.comet.pk, self.echo.pk], 'comment': 'Both had a roll in the sand.',
        })
        updates = OwnerUpdate.objects.filter(kind=OwnerUpdate.Kind.QUICK)
        self.assertEqual(updates.count(), 2)
        self.assertEqual(len({u.batch for u in updates}), 1)
        self.assertTrue(updates[0].batch)
        to = {m.to[0]: m.alternatives[0][0] for m in mail.outbox}
        ann = to['ann@example.com']
        self.assertEqual(ann.count('Both had a roll in the sand.'), 1)
        self.assertIn('Comet and Echo: news from the yard', ann)
        # A link to each horse's page.
        self.assertEqual(ann.count('/o/'), 2)
        # Bob owns Comet only.
        self.assertIn('Comet: news from the yard', to['bob.updates@example.com'])
        self.assertNotIn('Echo', to['bob.updates@example.com'])

    def test_a_voice_note_with_yard_news_is_on_the_owners_page(self):
        news = self.news()
        news.voice_note.save('note.m4a', m4a(), save=True)
        sending.send([news], self.admin)
        link = OwnerLink.objects.get(owner=self.ann)
        page = self.client.get(reverse('owner_updates:owner_page', args=[link.key])).content.decode()
        self.assertIn('The farrier comes on Tuesday.', page)
        self.assertEqual(self.client.get(reverse('owner_updates:owner_voice', args=[link.key, news.pk])).status_code, 200)


@override_settings(**ON)
class QuickNewsTests(MoreYard):

    def test_yard_news_from_the_quick_update(self):
        response = self.client.post(reverse('owner_updates:quick'), {
            'about': 'everyone', 'comment': 'Closed on Christmas Day.', 'then': 'draft'})
        self.assertRedirects(response, reverse('owner_updates:inbox'))
        news = OwnerUpdate.objects.get()
        self.assertEqual((news.kind, news.horse, news.owner), (OwnerUpdate.Kind.NEWS, None, None))
        self.assertEqual(news.status, OwnerUpdate.Status.DRAFT)
        page = self.client.get(reverse('owner_updates:inbox')).content.decode()
        self.assertIn('To every owner with a horse on the yard (3)', page)

    def test_yard_news_has_no_photos(self):
        response = self.client.post(reverse('owner_updates:quick'), {
            'about': 'everyone', 'comment': 'Party!', 'photos': [jpeg()]})
        self.assertEqual(response.status_code, 200)
        self.assertIn('photos', response.context['form'].errors)
        self.assertFalse(OwnerUpdate.objects.exists())

    def test_horses_still_need_a_horse(self):
        response = self.client.post(reverse('owner_updates:quick'), {'about': 'horses', 'comment': 'Hi'})
        self.assertIn('horses', response.context['form'].errors)

    def test_the_edit_form_of_news_has_no_photos(self):
        news = self.news()
        page = self.client.get(reverse('owner_updates:edit', args=[news.pk])).content.decode()
        self.assertIn('Every owner with a horse on the yard gets this once', page)
        self.assertNotIn('Photos to send', page)


@override_settings(**ON)
class OwnersSwitchTests(MoreYard):

    def test_the_owners_page_has_the_switch_with_the_number_waiting(self):
        self.draft(self.comet)
        self.note(self.bob)
        page = self.client.get(reverse('owner_list')).content.decode()
        self.assertIn('data-testid="owners-switch"', page)
        self.assertIn('aria-label="2 waiting"', page)
        self.assertIn(f'href="{reverse("owner_updates:inbox")}"', page)

    def test_updates_is_the_other_view_of_the_owners_page(self):
        response = self.client.get(reverse('owner_updates:inbox'))
        page = response.content.decode()
        self.assertEqual(response.context['nav'], 'owners')
        self.assertIn('data-testid="owners-switch"', page)
        self.assertIn('data-testid="owners-switch-updates"', page)
        self.assertIn('aria-current="page" data-testid="owners-switch-updates"', page)
        for name in ('owner_updates:quick', 'owner_updates:races'):
            self.assertIn('data-testid="owners-switch"', self.client.get(reverse(name)).content.decode())

    def test_the_menu_has_no_link_of_its_own(self):
        page = self.client.get(reverse('owner_list')).content.decode()
        self.assertNotIn('data-nav="owner_updates"', page)
        from core.nav import active_key
        self.assertEqual(active_key('/updates/'), 'owners')

    @override_settings(OWNER_UPDATES_ENABLED=False)
    def test_no_switch_while_updates_are_off(self):
        self.assertNotIn('owners-switch', self.client.get(reverse('owner_list')).content.decode())


@override_settings(**ON)
class OwnerPanelTests(MoreYard):

    def test_the_panel_lists_what_waits_to_go_to_the_owner(self):
        self.draft(self.comet)              # Ann and Bob
        self.draft(self.dash)               # Cat
        self.note(self.ann)
        body = pane(self.client, self.ann)
        self.assertIn('data-testid="owner-updates"', body)
        self.assertEqual(body.count('data-testid="owner-update-row"'), 2)
        self.assertIn('Note to Ann Able', body)
        self.assertIn('Comet: news from the yard', body)
        self.assertNotIn('Dash', body.split('data-testid="owner-updates"')[1].split('</section>')[0])
        # A co-owner sees the horse's update in their panel too.
        self.assertIn('Comet: news from the yard', pane(self.client, self.bob))

    def test_the_owner_page_has_the_same_section(self):
        self.note(self.ann)
        page = self.client.get(reverse('owner_detail', args=[self.ann.pk])).content.decode()
        self.assertIn('data-testid="owner-updates"', page)
        self.assertIn('Note to Ann Able', page)

    def test_the_last_updates_they_got(self):
        sending.send([self.draft(self.comet, comment='Lovely week.')], self.admin)
        self.assertIn('Last sent to them', pane(self.client, self.bob))
        self.assertNotIn('Last sent to them', pane(self.client, self.cat))

    def test_a_note_from_the_panel(self):
        url = reverse('owner_updates:owner_note', args=[self.bob.pk])
        response = self.client.post(url, {'comment': 'Bills go out on Monday.'},
                                    headers={'HX-Request': 'true', 'HX-Target': 'popup-body'})
        self.assertEqual(response.status_code, 204)
        note = OwnerUpdate.objects.get()
        self.assertEqual((note.kind, note.owner, note.status), (OwnerUpdate.Kind.NOTE, self.bob, OwnerUpdate.Status.DRAFT))
        self.assertEqual(note.created_by, self.admin)
        # The button opens the same note again, to add to it.
        page = self.client.get(url, headers={'HX-Request': 'true', 'HX-Target': 'popup-body'}).content.decode()
        self.assertIn('Bills go out on Monday.', page)
        self.client.post(url, {'comment': 'Bills go out on Monday. Thanks!'})
        self.assertEqual(OwnerUpdate.objects.get().comment, 'Bills go out on Monday. Thanks!')
        self.assertIn('Change the note', pane(self.client, self.bob))

    def test_a_note_needs_words(self):
        response = self.client.post(reverse('owner_updates:owner_note', args=[self.bob.pk]), {'comment': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(OwnerUpdate.objects.exists())

    def test_save_and_send_a_note(self):
        self.client.post(reverse('owner_updates:owner_note', args=[self.bob.pk]),
                         {'comment': 'Welcome to the yard.', 'then': 'send'})
        self.assertEqual([m.to for m in mail.outbox], [['bob.updates@example.com']])
        self.assertEqual(OwnerUpdate.objects.get().status, OwnerUpdate.Status.SENT)

    def test_send_theirs_sends_only_what_goes_to_them(self):
        comet, dash, note, news = self.draft(self.comet), self.draft(self.dash), self.note(self.ann), self.news()
        response = self.client.post(reverse('owner_updates:owner_send', args=[self.ann.pk]),
                                    headers={'Referer': 'http://testserver/owners/?sort=name'})
        self.assertRedirects(response, '/owners/?sort=name', fetch_redirect_response=False)
        for update, status in ((comet, 'sent'), (note, 'sent'), (dash, 'draft'), (news, 'draft')):
            update.refresh_from_db()
            self.assertEqual(update.status, status, update)
        # Comet's update went to its co-owner Bob too.
        self.assertIn(['bob.updates@example.com'], [m.to for m in mail.outbox])

    def test_draft_this_weeks_for_their_horses_only(self):
        with self.settings(**ON):
            self.client.post(reverse('owner_updates:owner_draft', args=[self.ann.pk]))
        weekly = OwnerUpdate.objects.filter(kind=OwnerUpdate.Kind.WEEKLY)
        self.assertEqual(sorted(u.horse.name for u in weekly), ['Comet', 'Echo'])

    def test_a_role_that_may_only_look_has_no_buttons(self):
        self.note(self.ann)
        self.client.force_login(make_user_with_access('looker', owners='view'))
        body = pane(self.client, self.ann)
        self.assertIn('Note to Ann Able', body)
        for testid in ('owner-note', 'owner-send', 'owner-draft', 'contact-notes-edit'):
            self.assertNotIn(f'data-testid="{testid}"', body)
        for name in ('owner_updates:owner_send', 'owner_updates:owner_draft'):
            self.assertEqual(self.client.post(reverse(name, args=[self.ann.pk])).status_code, 403)

    @override_settings(OWNER_UPDATES_ENABLED=False)
    def test_nothing_while_updates_are_off(self):
        self.assertNotIn('owner-updates', pane(self.client, self.ann))
        self.assertEqual(self.client.get(reverse('owner_updates:owner_note', args=[self.ann.pk])).status_code, 404)


@override_settings(**ON)
class OwnersOwnPageTests(MoreYard):

    def test_a_note_and_yard_news_are_on_each_of_their_horse_pages(self):
        sending.send([self.draft(self.comet, comment='Good week.'), self.note(self.ann), self.news()], self.admin)
        link = OwnerLink.objects.get(owner=self.ann, horse=self.comet)
        page = self.client.get(reverse('owner_updates:owner_page', args=[link.key])).content.decode()
        for text in ('Good week.', 'We will call about the vet bill.', 'The farrier comes on Tuesday.'):
            self.assertIn(text, page)
        # Bob's page has the news, not Ann's note.
        bob = OwnerLink.objects.get(owner=self.bob, horse=self.comet)
        page = self.client.get(reverse('owner_updates:owner_page', args=[bob.key])).content.decode()
        self.assertIn('The farrier comes on Tuesday.', page)
        self.assertNotIn('vet bill', page)

    def test_a_voice_note_of_news_that_did_not_reach_them_is_not_served(self):
        news = self.news()
        news.voice_note.save('note.m4a', m4a(), save=False)
        news.status, news.sent_at, news.sent_to = OwnerUpdate.Status.SENT, timezone.now(), []
        news.save()
        link = OwnerLink.objects.create(horse=self.comet, owner=self.ann)
        self.assertEqual(self.client.get(reverse('owner_updates:owner_voice', args=[link.key, news.pk])).status_code, 404)


@override_settings(**ON)
class PrivacyTests(MoreYard):

    def test_the_export_lists_notes_and_news(self):
        sending.send([self.note(self.ann), self.news()], self.admin)
        rows = export_rows(self.ann)
        self.assertEqual(sorted(row[2] for row in rows), ['Note to the owner', 'Yard news'])
        self.assertEqual({row[1] for row in rows}, {''})

    def test_an_erasure_deletes_the_notes_to_the_owner(self):
        sending.send([self.note(self.ann), self.news()], self.admin)
        self.note(self.ann, 'Another one')
        forget(self.ann)
        self.assertFalse(OwnerUpdate.objects.filter(kind='note').exists())
        news = OwnerUpdate.objects.get(kind='news')
        self.assertEqual([e['address'] for e in news.sent_to if e['owner'] == self.ann.pk], [''])


@override_settings(**ON)
class ContactNotesTests(MoreYard):

    def test_the_contact_part_shows_preferences_and_notes(self):
        self.ann.notes = 'Call before 9.'
        self.ann.preferred_channel = Owner.Channel.WHATSAPP
        self.ann.save()
        body = pane(self.client, self.ann)
        self.assertIn('Call before 9.', body)
        self.assertIn('WhatsApp', body)
        self.assertIn('data-testid="contact-notes-edit"', body)
        page = self.client.get(reverse('owner_detail', args=[self.ann.pk])).content.decode()
        self.assertIn('Call before 9.', page)

    def test_edit_them_from_the_pop_up(self):
        url = reverse('owner_contact_notes', args=[self.cat.pk])
        form = self.client.get(url, headers={'HX-Request': 'true', 'HX-Target': 'popup-body'})
        self.assertIn('data-testid="contact-notes-form"', form.content.decode())
        response = self.client.post(url, {'preferred_channel': 'phone', 'notes': 'Not on race days.'},
                                    headers={'HX-Request': 'true', 'HX-Target': 'popup-body'})
        self.assertEqual(response.status_code, 204)
        self.cat.refresh_from_db()
        self.assertEqual((self.cat.preferred_channel, self.cat.notes), ('phone', 'Not on race days.'))

    def test_a_role_that_may_only_look_cannot_edit_them(self):
        self.client.force_login(make_user_with_access('looker2', owners='view'))
        url = reverse('owner_contact_notes', args=[self.cat.pk])
        self.assertEqual(self.client.post(url, {'preferred_channel': 'phone', 'notes': 'x'}).status_code, 403)
