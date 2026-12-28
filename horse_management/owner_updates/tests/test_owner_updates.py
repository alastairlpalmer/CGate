"""Owner updates (docs/OWNER_UPDATES.md): drafts, the yard's word,
sending to every owner, quiet hours, links, quick updates and races."""

import io
import shutil
import tempfile
from datetime import date, datetime, timedelta
from decimal import Decimal
from unittest import mock

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from billing.models import ExtraCharge
from core.models import Horse, HorsePhoto, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from health.models import FarrierVisit, MedicalCondition, VetVisit, WormingTreatment

from owner_updates import sending
from owner_updates.attention import stale_horses
from owner_updates.drafting import draft_for_race, draft_weekly, week_to
from owner_updates.models import OwnerLink, OwnerUpdate, RaceEntry
from owner_updates.news import week_news
from owner_updates.privacy import export_rows, forget

ON = dict(
    OWNER_UPDATES_ENABLED=True, SITE_URL='https://yard.example',
    # No quiet hours, unless a test asks for them.
    OWNER_UPDATES_QUIET_START=0, OWNER_UPDATES_QUIET_END=0,
)
TODAY = date(2026, 12, 11)   # a Friday
START, END = week_to(TODAY)


def jpeg(name='photo.jpg'):
    buffer = io.BytesIO()
    Image.new('RGB', (40, 40), 'green').save(buffer, 'JPEG')
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


def m4a(name='note.m4a'):
    return SimpleUploadedFile(name, b'\x00\x00\x00\x18ftypM4A ' + b'\x00' * 64, content_type='audio/mp4')


def local(y, m, d, h):
    return timezone.make_aware(datetime(y, m, d, h, 0))


class Yard(TestCase):
    """Two horses on the yard. Comet has two owners; Dash has one with no
    email. Lonely is not on the yard."""

    # Each class has its own media folder: a folder for the whole module
    # was deleted by one class while another process of a parallel run
    # still used it. It is undone in a class cleanup, as Django undoes the
    # class's own override_settings: cleanups run last first, so the
    # settings come back as they were before the class.
    @classmethod
    def setUpClass(cls):
        media = tempfile.mkdtemp(prefix='owner-updates-tests-')
        override = override_settings(MEDIA_ROOT=media)
        override.enable()
        cls.addClassCleanup(shutil.rmtree, media, ignore_errors=True)
        cls.addClassCleanup(override.disable)
        super().setUpClass()

    @classmethod
    def setUpTestData(cls):
        cls.admin = make_admin()
        cls.ann = Owner.objects.create(name='Ann Able', email='ann@example.com')
        cls.bob = Owner.objects.create(name='Bob Baker', email='bob@example.com', updates_email='bob.updates@example.com')
        cls.cat = Owner.objects.create(name='Cat Cole')   # no email
        location = Location.objects.create(name='Top yard', site='Home')
        rate = RateType.objects.create(name='Full', daily_rate=Decimal('30.00'))
        cls.comet = Horse.objects.create(name='Comet')
        cls.dash = Horse.objects.create(name='Dash')
        cls.lonely = Horse.objects.create(name='Lonely')
        OwnershipShare.objects.create(horse=cls.comet, owner=cls.ann, share_percentage=60, is_primary_contact=True)
        OwnershipShare.objects.create(horse=cls.comet, owner=cls.bob, share_percentage=40)
        OwnershipShare.objects.create(horse=cls.dash, owner=cls.cat, share_percentage=100, is_primary_contact=True)
        for horse, owner in ((cls.comet, cls.ann), (cls.dash, cls.cat)):
            Placement.objects.create(horse=horse, owner=owner, location=location, rate_type=rate,
                                     start_date=TODAY - timedelta(days=60))

    def setUp(self):
        self.client.force_login(self.admin)

    def draft(self, horse, **fields):
        fields.setdefault('summary', '- Worked 5 times.')
        return OwnerUpdate.objects.create(horse=horse, kind=OwnerUpdate.Kind.QUICK, **fields)


@override_settings(**ON)
class DraftingTests(Yard):

    def test_a_draft_for_each_horse_on_the_yard_and_only_once(self):
        self.assertEqual(draft_weekly(TODAY), 2)
        self.assertEqual(draft_weekly(TODAY), 0)
        weekly = OwnerUpdate.objects.filter(kind=OwnerUpdate.Kind.WEEKLY)
        self.assertEqual(sorted(u.horse.name for u in weekly), ['Comet', 'Dash'])
        self.assertTrue(all(u.status == OwnerUpdate.Status.DRAFT for u in weekly))
        self.assertEqual({u.period_end for u in weekly}, {END})

    def test_a_week_with_nothing_recorded_waits_for_a_word(self):
        draft_weekly(TODAY)
        update = OwnerUpdate.objects.get(horse=self.comet)
        self.assertEqual(update.held_for, ['Nothing was recorded this week'])
        self.assertTrue(update.needs_word)
        self.assertFalse(update.can_send)

    def test_a_vet_visit_holds_the_draft_until_the_yard_writes(self):
        VetVisit.objects.create(horse=self.comet, date=END - timedelta(days=1), reason='Lame left fore')
        draft_weekly(TODAY)
        update = OwnerUpdate.objects.get(horse=self.comet)
        self.assertIn('Seen by the vet', update.summary)
        self.assertTrue(any('vet visit' in why for why in update.held_for))
        self.assertFalse(update.can_send)
        update.comment = 'Mild bruise, back in work Monday.'
        self.assertTrue(update.can_send)

    def test_injury_photos_are_not_added_by_the_app(self):
        HorsePhoto.objects.create(horse=self.comet, image=jpeg(), category=HorsePhoto.Category.CONDITION)
        HorsePhoto.objects.create(horse=self.comet, image=jpeg('cut.jpg'), category=HorsePhoto.Category.INJURY)
        photos = HorsePhoto.objects.filter(horse=self.comet)
        photos.update(uploaded_at=timezone.make_aware(datetime.combine(END, datetime.min.time())) + timedelta(hours=9))
        draft_weekly(TODAY)
        update = OwnerUpdate.objects.get(horse=self.comet)
        self.assertEqual([p.category for p in update.photos.all()], [HorsePhoto.Category.CONDITION])

    def test_each_horse_gets_its_own_news(self):
        rate = RateType.objects.get()
        paddock = Location.objects.create(name='Paddock', site='Home')
        Placement.objects.filter(horse=self.dash).update(end_date=START)
        Placement.objects.create(horse=self.dash, owner=self.cat, location=paddock, rate_type=rate,
                                 start_date=START + timedelta(days=1))
        FarrierVisit.objects.create(horse=self.comet, date=START)
        FarrierVisit.objects.create(horse=self.comet, date=START - timedelta(days=1))   # the week before
        WormingTreatment.objects.create(horse=self.dash, date=END, product_name='Wormer')
        WormingTreatment.objects.create(horse=self.dash, date=END + timedelta(days=1), product_name='Wormer')
        MedicalCondition.objects.create(horse=self.dash, name='Cough', diagnosed_date=END)
        MedicalCondition.objects.create(horse=self.comet, name='Old splint', diagnosed_date=START - timedelta(days=9))
        written_down = MedicalCondition.objects.create(horse=self.comet, name='Scar')
        MedicalCondition.objects.filter(pk=written_down.pk).update(created_at=local(END.year, END.month, END.day, 23))
        ExtraCharge.objects.create(horse=self.comet, owner=self.ann, date=END, description='Scan',
                                   amount=Decimal('5000.00'))
        draft_weekly(TODAY)
        comet, dash = (OwnerUpdate.objects.get(horse=horse) for horse in (self.comet, self.dash))
        self.assertEqual(comet.summary.count('farrier'), 1)
        self.assertIn('New condition: Scar', comet.summary)
        self.assertEqual(len(comet.summary.splitlines()), 2)
        self.assertEqual(comet.held_for, ['A new condition: Scar', 'A cost of £5,000.00 (Scan)'])
        self.assertEqual([line.split(' on ')[0] for line in dash.summary.splitlines()][:2],
                         ['- Moved to Paddock', '- Wormed'])
        self.assertIn('New condition: Cough', dash.summary)
        self.assertEqual(len(dash.summary.splitlines()), 3)
        self.assertEqual(dash.held_for, ['A new condition: Cough'])

    def test_the_newest_six_photos_of_each_horse(self):
        for horse in (self.comet, self.dash):
            for n in range(8):
                photo = HorsePhoto.objects.create(horse=horse, image='horse_photos/a.jpg', thumb='horse_photos/b.jpg',
                                                  category=HorsePhoto.Category.CONDITION, caption=str(n))
                HorsePhoto.objects.filter(pk=photo.pk).update(
                    uploaded_at=local(END.year, END.month, END.day, 8 + n))
        draft_weekly(TODAY)
        for horse in (self.comet, self.dash):
            photos = OwnerUpdate.objects.get(horse=horse).photos.all()
            self.assertEqual({p.horse_id for p in photos}, {horse.pk})
            self.assertEqual(sorted(p.caption for p in photos), ['2', '3', '4', '5', '6', '7'])

    def test_reading_the_news_takes_the_same_queries_for_more_horses(self):
        def reads(horses):
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(len(week_news(horses, START, END)), len(horses))
            return len(queries)

        reads([self.comet])    # the yard's modules are kept after the first read
        one = reads([self.comet])
        self.assertLessEqual(one, 9)    # one for each kind of record
        more = [Horse.objects.create(name=f'Horse {n}') for n in range(8)]
        for horse in more:
            FarrierVisit.objects.create(horse=horse, date=START)
            VetVisit.objects.create(horse=horse, date=START, reason='Check')
        self.assertEqual(reads([self.comet, self.dash, *more]), one)
        with self.assertNumQueries(0):
            self.assertEqual(week_news([], START, END), {})

    def test_draft_now_button(self):
        response = self.client.post(reverse('owner_updates:draft_now'))
        self.assertRedirects(response, reverse('owner_updates:inbox'))
        self.assertEqual(OwnerUpdate.objects.count(), 2)


@override_settings(**ON)
class SendingTests(Yard):

    def test_every_owner_gets_it_and_each_owner_one_email(self):
        first = self.draft(self.comet, comment='Looks great.', plans='Aim for Newbury in March.')
        second = self.draft(self.comet, summary='- Saw the farrier.')
        result = sending.send([first, second], self.admin)
        self.assertEqual(len(result.sent), 2)
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ['ann@example.com', 'bob.updates@example.com'])
        body = mail.outbox[0].alternatives[0][0] if mail.outbox[0].alternatives else mail.outbox[0].body
        self.assertIn('Aim for Newbury in March.', body)
        self.assertIn('https://yard.example/o/', body)
        first.refresh_from_db()
        self.assertEqual(first.status, OwnerUpdate.Status.SENT)
        self.assertEqual(sorted(e['owner'] for e in first.sent_to), sorted([self.ann.pk, self.bob.pk]))

    def test_replies_go_to_the_yard(self):
        from core.models import BusinessSettings
        business = BusinessSettings.get_settings()
        business.email = 'office@yard.example'
        business.save()
        sending.send([self.draft(self.comet)], self.admin)
        self.assertEqual(mail.outbox[0].reply_to, ['office@yard.example'])

    def test_photos_show_in_the_email(self):
        update = self.draft(self.comet)
        update.photos.add(HorsePhoto.objects.create(horse=self.comet, image=jpeg()))
        sending.send([update], self.admin)
        email = mail.outbox[0]
        self.assertEqual(email.mixed_subtype, 'related')
        self.assertTrue(any('cid:photo-' in alt[0] for alt in email.alternatives) or 'cid:photo-' in email.body)

    def test_a_held_draft_never_goes(self):
        held = self.draft(self.comet, held_for=['A vet visit'])
        result = sending.send([held], self.admin)
        self.assertEqual(result.sent, [])
        self.assertEqual(mail.outbox, [])

    def test_no_email_stays_a_draft_to_share_from_a_phone(self):
        update = self.draft(self.dash)
        result = sending.send([update], self.admin)
        update.refresh_from_db()
        self.assertEqual(update.status, OwnerUpdate.Status.DRAFT)
        self.assertEqual(result.no_email[0][1], [self.cat])
        self.assertIn('Cat Cole', result.message())
        response = self.client.post(reverse('owner_updates:shared', args=[update.pk]))
        self.assertRedirects(response, reverse('owner_updates:inbox'))
        update.refresh_from_db()
        self.assertEqual(update.status, OwnerUpdate.Status.SENT)

    def test_a_bounced_address_counts_as_no_email(self):
        Owner.objects.filter(pk=self.ann.pk).update(email_bounced_at=timezone.now(),
                                                    email_bounced_address='ann@example.com')
        sending.send([self.draft(self.comet)], self.admin)
        self.assertEqual([m.to[0] for m in mail.outbox], ['bob.updates@example.com'])

    def test_send_all_sends_the_ready_and_keeps_the_held(self):
        ready = self.draft(self.comet)
        held = self.draft(self.comet, held_for=['A vet visit'])
        self.client.post(reverse('owner_updates:send_all'))
        ready.refresh_from_db()
        held.refresh_from_db()
        self.assertEqual(ready.status, OwnerUpdate.Status.SENT)
        self.assertEqual(held.status, OwnerUpdate.Status.DRAFT)

    def test_send_one_refuses_a_held_draft(self):
        held = self.draft(self.comet, held_for=['A vet visit'])
        self.client.post(reverse('owner_updates:send', args=[held.pk]))
        held.refresh_from_db()
        self.assertEqual(held.status, OwnerUpdate.Status.DRAFT)
        self.assertEqual(mail.outbox, [])

    def test_skip(self):
        update = self.draft(self.comet)
        self.client.post(reverse('owner_updates:skip', args=[update.pk]))
        update.refresh_from_db()
        self.assertEqual(update.status, OwnerUpdate.Status.SKIPPED)


@override_settings(**{**ON, 'OWNER_UPDATES_QUIET_START': 21, 'OWNER_UPDATES_QUIET_END': 7})
class QuietHoursTests(Yard):

    def test_quiet_hours_wrap_midnight(self):
        self.assertTrue(sending.in_quiet_hours(local(2026, 12, 8, 22)))
        self.assertTrue(sending.in_quiet_hours(local(2026, 12, 9, 3)))
        self.assertFalse(sending.in_quiet_hours(local(2026, 12, 9, 7)))
        self.assertFalse(sending.in_quiet_hours(local(2026, 12, 9, 20)))

    def test_sent_late_it_waits_for_the_morning_then_goes(self):
        from owner_updates.tasks import send_queued_owner_updates

        update = self.draft(self.comet)
        result = sending.send([update], self.admin, now=local(2026, 12, 8, 22))
        update.refresh_from_db()
        self.assertEqual(update.status, OwnerUpdate.Status.QUEUED)
        self.assertEqual(timezone.localtime(update.send_after), local(2026, 12, 9, 7))
        self.assertIn('07:00', result.message())
        self.assertEqual(mail.outbox, [])

        # The job sends what is due, as the person who sent it.
        OwnerUpdate.objects.filter(pk=update.pk).update(send_after=timezone.now() - timedelta(minutes=1))
        with override_settings(OWNER_UPDATES_QUIET_START=0, OWNER_UPDATES_QUIET_END=0):
            self.assertEqual(send_queued_owner_updates(), 1)
        update.refresh_from_db()
        self.assertEqual(update.status, OwnerUpdate.Status.SENT)
        self.assertEqual(update.sent_by, self.admin)
        self.assertEqual(len(mail.outbox), 2)

    def test_the_first_run_after_quiet_hours_sends_it(self):
        # Beat runs the job every 15 minutes, and each run takes its own
        # claim (settings.QUARTER_HOURLY_SCHEDULED_TASKS). With one claim a
        # day, the 00:00 run took the day and the 07:00 run did nothing.
        from organisations.background import HEADER
        from owner_updates.tasks import send_queued_owner_updates

        # The yard's copy of the task (organisations/background.py).
        yard = {HEADER: self.comet.organisation_id}
        update = self.draft(self.comet)
        sending.send([update], self.admin, now=local(2026, 12, 8, 22))
        for hour, minute, sent in ((0, 0, 0), (6, 45, 0), (7, 0, 1)):
            moment = timezone.make_aware(datetime(2026, 12, 9, hour, minute))
            with mock.patch('django.utils.timezone.now', return_value=moment):
                self.assertEqual(send_queued_owner_updates.apply(headers=yard).result, sent, f'{hour:02d}:{minute:02d}')
        update.refresh_from_db()
        self.assertEqual(update.status, OwnerUpdate.Status.SENT)
        self.assertEqual(len(mail.outbox), 2)


@override_settings(**ON)
class EditTests(Yard):

    def test_the_yard_adds_its_word_plans_photos_and_a_voice_note(self):
        update = self.draft(self.comet, held_for=['A vet visit'])
        response = self.client.post(reverse('owner_updates:edit', args=[update.pk]), {
            'summary': update.summary, 'comment': 'Nothing to worry about.',
            'plans': 'Aim for Newbury in March.', 'new_photos': [jpeg()], 'new_voice_note': m4a(),
        })
        self.assertRedirects(response, reverse('owner_updates:inbox'))
        update.refresh_from_db()
        self.assertEqual(update.plans, 'Aim for Newbury in March.')
        self.assertEqual(update.photos.count(), 1)
        self.assertTrue(update.voice_note)
        self.assertTrue(update.can_send)
        self.assertEqual(update.status, OwnerUpdate.Status.DRAFT)

    def test_save_and_send(self):
        update = self.draft(self.comet)
        self.client.post(reverse('owner_updates:edit', args=[update.pk]), {
            'summary': update.summary, 'comment': 'Great week.', 'plans': '', 'then': 'send'})
        update.refresh_from_db()
        self.assertEqual(update.status, OwnerUpdate.Status.SENT)

    def test_a_file_that_is_not_sound_is_refused(self):
        update = self.draft(self.comet)
        response = self.client.post(reverse('owner_updates:edit', args=[update.pk]), {
            'summary': update.summary, 'comment': '', 'plans': '',
            'new_voice_note': SimpleUploadedFile('note.m4a', b'not a sound file at all', content_type='audio/mp4'),
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('not a sound recording', response.content.decode())

    def test_the_pop_up_answers_with_saved(self):
        update = self.draft(self.comet)
        response = self.client.post(
            reverse('owner_updates:edit', args=[update.pk]),
            {'summary': update.summary, 'comment': 'Fine.', 'plans': ''},
            HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body')
        self.assertEqual(response.status_code, 204)


@override_settings(**ON)
class QuickUpdateTests(Yard):

    def test_one_message_for_many_horses_each_owner_gets_only_theirs(self):
        response = self.client.post(reverse('owner_updates:quick'), {
            'horses': [self.comet.pk, self.dash.pk], 'comment': 'All turned out in the sun today.',
            'photos': [jpeg()],
        })
        self.assertRedirects(response, reverse('owner_updates:inbox'))
        updates = OwnerUpdate.objects.filter(kind=OwnerUpdate.Kind.QUICK)
        self.assertEqual(updates.count(), 2)
        # Each horse gets its own copy of the photo.
        self.assertEqual(sorted(p.horse.name for u in updates for p in u.photos.all()), ['Comet', 'Dash'])
        # Comet's owners got email; Dash's owner has none, so it waits to be shared.
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ['ann@example.com', 'bob.updates@example.com'])
        self.assertEqual(updates.get(horse=self.dash).status, OwnerUpdate.Status.DRAFT)

    def test_save_as_drafts(self):
        self.client.post(reverse('owner_updates:quick'), {
            'horses': [self.comet.pk], 'comment': 'Quiet week.', 'then': 'draft'})
        self.assertEqual(OwnerUpdate.objects.get().status, OwnerUpdate.Status.DRAFT)
        self.assertEqual(mail.outbox, [])

    def test_a_horse_from_the_link_is_ticked(self):
        response = self.client.get(reverse('owner_updates:quick') + f'?horse={self.comet.pk}')
        self.assertContains(response, f'value="{self.comet.pk}" class="form-checkbox" checked')


@override_settings(**ON)
class OwnerPageTests(Yard):

    def setUp(self):
        super().setUp()
        self.update = self.draft(self.comet, comment='Lovely week.')
        self.photo = HorsePhoto.objects.create(horse=self.comet, image=jpeg())
        self.update.photos.add(self.photo)
        sending.send([self.update], self.admin)
        self.link = OwnerLink.objects.get(owner=self.ann, horse=self.comet)
        self.client.logout()

    def page(self, link=None):
        return self.client.get(reverse('owner_updates:owner_page', args=[(link or self.link).key]))

    def test_each_owner_has_their_own_link(self):
        self.assertEqual(OwnerLink.objects.filter(horse=self.comet).count(), 2)

    def test_the_page_opens_with_no_sign_in_and_keeps_the_key_private(self):
        response = self.page()
        self.assertContains(response, 'Lovely week.')
        self.assertEqual(response['Referrer-Policy'], 'no-referrer')
        self.assertIn('no-store', response['Cache-Control'])
        self.link.refresh_from_db()
        self.assertIsNotNone(self.link.last_opened_at)

    def test_only_sent_updates_show(self):
        self.draft(self.comet, comment='A draft nobody has read.')
        self.assertNotContains(self.page(), 'A draft nobody has read.')

    def test_a_photo_of_a_sent_update_opens_and_no_other(self):
        url = reverse('owner_updates:owner_photo', args=[self.link.key, self.photo.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        other = HorsePhoto.objects.create(horse=self.comet, image=jpeg('private.jpg'))
        url = reverse('owner_updates:owner_photo', args=[self.link.key, other.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_a_link_that_ran_out_or_was_stopped_does_not_open(self):
        OwnerLink.objects.filter(pk=self.link.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        response = self.page()
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'This link has stopped working', status_code=404)

    def test_stop_their_links(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('owner_updates:stop_links', args=[self.ann.pk]))
        self.assertRedirects(response, reverse('owner_detail', args=[self.ann.pk]))
        self.assertEqual(self.page().status_code, 404)
        # Bob's link still works.
        self.assertEqual(self.page(OwnerLink.objects.get(owner=self.bob)).status_code, 200)

    def test_a_paused_yard_s_links_stop(self):
        from organisations.models import Organisation

        Organisation.objects.filter(pk=self.link.organisation_id).update(status=Organisation.Status.SUSPENDED)
        self.assertEqual(self.page().status_code, 404)
        Organisation.objects.filter(pk=self.link.organisation_id).update(status=Organisation.Status.ACTIVE)
        self.assertEqual(self.page().status_code, 200)

    def test_a_sold_share_ends_the_link(self):
        OwnershipShare.objects.filter(horse=self.comet, owner=self.bob).delete()
        self.assertEqual(self.page(OwnerLink.objects.get(owner=self.bob)).status_code, 404)

    def test_the_next_update_brings_a_new_link_after_a_stop(self):
        OwnerLink.objects.filter(owner=self.ann).update(revoked_at=timezone.now())
        sending.send([self.draft(self.comet)], self.admin)
        live = OwnerLink.objects.live().get(owner=self.ann, horse=self.comet)
        self.assertNotEqual(live.key, self.link.key)

    def test_a_voice_note_plays_from_the_page(self):
        update = self.draft(self.comet)
        update.voice_note.save('note.m4a', m4a(), save=True)
        sending.send([update], self.admin)
        url = reverse('owner_updates:owner_voice', args=[self.link.key, update.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'audio/mp4')

    def test_erasure_stops_the_links_and_takes_the_address_out(self):
        self.assertEqual(len(export_rows(self.ann)), 1)
        forget(self.ann)
        self.assertFalse(OwnerLink.objects.filter(owner=self.ann).exists())
        self.update.refresh_from_db()
        entry = next(e for e in self.update.sent_to if e['owner'] == self.ann.pk)
        self.assertEqual(entry['address'], '')


@override_settings(**ON)
class RaceTests(Yard):

    def entry(self, **fields):
        fields = {'horse': self.comet, 'race_date': TODAY + timedelta(days=10), 'course': 'Newbury', **fields}
        return RaceEntry.objects.create(**fields)

    def test_each_status_says_its_news(self):
        entry = self.entry(race_name='Novice Hurdle', distance='2m 4f')
        self.assertIn('is entered for the Novice Hurdle at Newbury', draft_for_race(entry).summary)
        entry.status = RaceEntry.Status.RAN
        entry.position, entry.runners = 2, 12
        self.assertIn('finished 2nd of 12', draft_for_race(entry).summary)

    def test_two_changes_before_a_send_make_one_draft(self):
        entry = self.entry()
        draft_for_race(entry)
        entry.status = RaceEntry.Status.DECLARED
        draft_for_race(entry)
        self.assertEqual(OwnerUpdate.objects.filter(race_entry=entry).count(), 1)

    def test_a_non_runner_waits_for_a_word(self):
        entry = self.entry(status=RaceEntry.Status.NON_RUNNER)
        self.assertTrue(draft_for_race(entry).needs_word)

    def test_the_form_starts_a_draft_when_the_status_changes(self):
        data = {'horse': self.comet.pk, 'race_date': (TODAY + timedelta(days=10)).isoformat(),
                'course': 'Newbury', 'status': 'entered'}
        self.client.post(reverse('owner_updates:race_add'), data)
        entry = RaceEntry.objects.get()
        self.assertEqual(OwnerUpdate.objects.filter(race_entry=entry).count(), 1)
        # Saved again with no change: no new news.
        OwnerUpdate.objects.filter(race_entry=entry).update(status=OwnerUpdate.Status.SENT)
        self.client.post(reverse('owner_updates:race_edit', args=[entry.pk]), data)
        self.assertEqual(OwnerUpdate.objects.filter(race_entry=entry).count(), 1)
        self.client.post(reverse('owner_updates:race_edit', args=[entry.pk]), {**data, 'status': 'declared'})
        self.assertEqual(OwnerUpdate.objects.filter(race_entry=entry).count(), 2)

    def test_a_place_needs_a_run(self):
        response = self.client.post(reverse('owner_updates:race_add'), {
            'horse': self.comet.pk, 'race_date': TODAY.isoformat(), 'course': 'Newbury',
            'status': 'entered', 'position': 1})
        self.assertContains(response, 'A place is for a horse that ran')


@override_settings(**ON)
class InboxAndDashboardTests(Yard):

    def test_owners_that_need_a_word_first_then_ready_with_send_all(self):
        self.draft(self.comet, held_for=['A vet visit'])
        self.draft(self.dash)
        response = self.client.get(reverse('owner_updates:inbox'))
        # Comet's two owners need a word; Cat's Dash is ready. Owner first,
        # the horses beneath (owner_updates/tests/test_by_owner.py).
        self.assertEqual([row.owner.name for row in response.context['rows']], ['Ann Able', 'Bob Baker', 'Cat Cole'])
        self.assertContains(response, 'Send all ready (1)')

    def test_horses_with_no_update_for_14_days(self):
        names = [h.name for h, _last in stale_horses()]
        self.assertEqual(names, ['Comet', 'Dash'])    # Lonely is not on the yard
        update = self.draft(self.comet)
        sending.send([update], self.admin)
        self.assertEqual([h.name for h, _last in stale_horses()], ['Dash'])

    def test_the_dashboard_lists_them(self):
        from core.dashboard.attention import collect
        self.draft(self.comet)
        items = [i for i in collect(self.admin, include_muted=True) if i.kind == 'owner_update']
        self.assertEqual(len(items), 2)
        self.assertIn('1 owner update to send', [i.title for i in items])

    def test_the_menu_shows_the_link(self):
        self.assertContains(self.client.get(reverse('owner_list')), f'href="{reverse("owner_updates:inbox")}"')


class SwitchAndAccessTests(Yard):

    def test_everything_is_404_while_the_switch_is_off(self):
        self.assertEqual(self.client.get(reverse('owner_updates:inbox')).status_code, 404)
        link = OwnerLink.objects.create(horse=self.comet, owner=self.ann)
        self.assertEqual(self.client.get(reverse('owner_updates:owner_page', args=[link.key])).status_code, 404)
        self.assertNotContains(self.client.get(reverse('owner_list')), f'href="{reverse("owner_updates:inbox")}"')

    def test_the_notification_topic_shows_only_while_the_switch_is_on(self):
        from notifications import topics
        topic = topics.BY_KEY['owner_updates']
        self.assertFalse(topics.may_get(self.admin, topic))
        with override_settings(OWNER_UPDATES_ENABLED=True):
            self.assertTrue(topics.may_get(self.admin, topic))

    @override_settings(**ON)
    def test_view_access_reads_but_cannot_send(self):
        self.client.force_login(make_user_with_access('viewer', owners='view'))
        self.assertEqual(self.client.get(reverse('owner_updates:inbox')).status_code, 200)
        update = self.draft(self.comet)
        self.client.post(reverse('owner_updates:send', args=[update.pk]))
        update.refresh_from_db()
        self.assertEqual(update.status, OwnerUpdate.Status.DRAFT)
        self.assertNotEqual(self.client.get(reverse('owner_updates:quick')).status_code, 200)

    @override_settings(**ON)
    def test_no_owners_access_no_page(self):
        self.client.force_login(make_user_with_access('groom', horses='full'))
        self.assertNotEqual(self.client.get(reverse('owner_updates:inbox')).status_code, 200)
