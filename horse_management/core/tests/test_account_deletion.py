"""A person deletes their own account (core/account_deletion.py; Apple App
Review Guideline 5.1.1(v))."""

import time
from unittest import mock

from axes.models import AccessAttempt, AccessLog
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from core import account_deletion, mfa
from core.middleware import SESSION_STARTED_KEY
from core.models import AuditEvent, GoogleIdentity, Horse, Owner, UserProfile, UserRole
from core.roles_testutils import administrator_role, assign_role, viewer_role
from core.tests.test_account_security import enrol
from messaging.models import Capture, ChatLink, Platform
from notifications.models import AppPushDevice, Notification, PushSubscription
from organisations.context import organisation_context
from organisations.models import Membership, Organisation
from organisations.new_yard import create_yard
from staff.models import StaffMember

User = get_user_model()
PW = 'correct-horse-battery-staple'


class DeletionTestCase(TestCase):
    def setUp(self):
        cache.clear()  # the limit on tries (core.ratelimit)


def person(email, role=None, **extra):
    user = User.objects.create_user(username=email, email=email, password=PW, first_name='Sam', last_name='Carter',
                                    **extra)
    return assign_role(user, role or viewer_role())


class PageTests(DeletionTestCase):
    def setUp(self):
        super().setUp()
        self.sam = person('sam@yard.co.uk')
        self.client.force_login(self.sam)

    def test_account_security_links_to_it(self):
        self.assertContains(self.client.get(reverse('account_security')), reverse('account_delete'))

    def test_the_page_says_what_goes_and_what_stays(self):
        page = self.client.get(reverse('account_delete'))
        self.assertContains(page, 'You cannot undo this')
        self.assertContains(page, 'What the yard keeps')
        self.assertContains(page, Organisation.objects.default().name)
        self.assertContains(page, 'name="secret"')
        self.assertContains(page, 'Delete My Account')

    def test_signed_out_people_go_to_the_sign_in_page(self):
        self.client.logout()
        response = self.client.get(reverse('account_delete'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_the_page_after_needs_no_sign_in(self):
        self.client.logout()
        page = self.client.get(reverse('account_deleted'))
        self.assertContains(page, 'Your account is deleted')

    def test_the_privacy_policy_says_how(self):
        self.assertContains(self.client.get(reverse('privacy_policy')), 'Delete Your Account')


class DeleteTests(DeletionTestCase):
    def setUp(self):
        super().setUp()
        self.yard = Organisation.objects.default()
        self.sam = person('Sam@Yard.co.uk')
        self.client.force_login(self.sam)

    def delete(self, secret=PW, client=None):
        return (client or self.client).post(reverse('account_delete'), {'secret': secret})

    def test_the_account_goes(self):
        sam = self.sam
        response = self.delete()
        self.assertRedirects(response, reverse('account_deleted'))
        sam.refresh_from_db()
        self.assertEqual(sam.username, f'deleted-person-{sam.pk}')
        self.assertEqual(sam.email, '')
        self.assertEqual(sam.get_full_name(), f'Deleted person #{sam.pk}')
        self.assertFalse(sam.has_usable_password())
        self.assertFalse(sam.is_active)
        self.assertIsNone(sam.last_login)
        self.assertFalse(Membership.objects.filter(user=sam).exists())
        self.assertFalse(UserRole.objects.filter(user=sam).exists())
        # Signed out, and cannot sign in again.
        self.assertEqual(self.client.get(reverse('account_security')).status_code, 302)
        self.assertFalse(self.client.login(username='sam@yard.co.uk', password=PW))

    def test_the_personal_rows_go(self):
        sam = self.sam
        profile = UserProfile.get_for(sam)
        profile.phone = '07700 900123'
        profile.photo.save('sam.jpg', ContentFile(b'jpeg'), save=True)
        storage, photo_name = profile.photo.storage, profile.photo.name
        GoogleIdentity.objects.create(user=sam, sub='google-123', email='sam@gmail.com')
        enrol(sam)
        with organisation_context(self.yard):
            Notification.objects.create(recipient=sam, category=Notification.Category.MOVEMENT, kind='arrived',
                                        title='Comet arrived', dedupe_key='k')
        PushSubscription.objects.create(user=sam, endpoint='https://push.example/one', p256dh='key', auth='auth')
        AppPushDevice.objects.create(user=sam, token='a' * 64)
        self.assertTrue(storage.exists(photo_name))

        self.delete()
        self.assertFalse(UserProfile.objects.filter(user=sam).exists())
        self.assertFalse(storage.exists(photo_name))
        self.assertFalse(GoogleIdentity.objects.filter(user=sam).exists())
        self.assertFalse(TOTPDevice.objects.filter(user=sam).exists())
        self.assertFalse(mfa.has_mfa(sam))
        self.assertFalse(Notification._base_manager.filter(recipient=sam).exists())
        self.assertFalse(PushSubscription.objects.filter(user=sam).exists())
        self.assertFalse(AppPushDevice.objects.filter(user=sam).exists())

    def test_the_yard_keeps_its_records(self):
        sam = self.sam
        with organisation_context(self.yard):
            owner = Owner.objects.create(name='Sam Carter', email='sam@yard.co.uk', user=sam)
            staff = StaffMember.objects.create(name='Sam Carter', email='sam@yard.co.uk', user=sam)
        # A record that Sam changed: its history names the account.
        with organisation_context(self.yard), mock.patch('core.audit.request_user', return_value=sam):
            horse = Horse.objects.create(name='Comet')
        horse.history.update(history_user=sam)

        self.delete()
        with organisation_context(self.yard):
            owner.refresh_from_db()
            staff.refresh_from_db()
            self.assertEqual((owner.name, owner.email, owner.user_id), ('Sam Carter', 'sam@yard.co.uk', None))
            self.assertEqual((staff.name, staff.user_id), ('Sam Carter', None))
            self.assertTrue(Horse.objects.filter(pk=horse.pk).exists())
            self.assertEqual(horse.history.first().history_user.get_full_name(), f'Deleted person #{sam.pk}')

    def test_the_account_events_name_no_email_address(self):
        sam = self.sam
        with organisation_context(self.yard):
            AuditEvent.objects.create(organisation=self.yard, action=AuditEvent.Action.SIGNED_IN,
                                      actor=sam, actor_label='sam@yard.co.uk', target_user=sam,
                                      target_label='sam@yard.co.uk')
            AuditEvent.objects.create(organisation=self.yard, action=AuditEvent.Action.USER_INVITED,
                                      actor_label='boss@yard.co.uk', target_label='Sam@yard.co.uk',
                                      detail='Invitation sent to SAM@yard.co.uk')
        LogEntry.objects.create(user_id=sam.pk, content_type=ContentType.objects.get_for_model(User),
                                object_id=str(sam.pk), object_repr='sam@yard.co.uk', action_flag=CHANGE)

        self.delete()
        name = f'Deleted person #{sam.pk}'
        with organisation_context(self.yard):
            events = AuditEvent.objects.all()
            for event in events:
                for text in (event.actor_label, event.target_label, event.detail):
                    self.assertNotIn('sam@yard.co.uk', text.lower())
            deleted = events.get(action=AuditEvent.Action.ACCOUNT_DELETED)
            self.assertEqual((deleted.actor_label, deleted.target_label), (name, name))
            self.assertEqual(events.get(action=AuditEvent.Action.USER_INVITED).detail, f'Invitation sent to {name}')
        self.assertEqual(LogEntry.objects.get(object_id=str(sam.pk)).object_repr, name)

    def test_every_session_ends(self):
        other = Client()
        other.force_login(self.sam)
        self.assertEqual(other.get(reverse('account_security')).status_code, 200)
        self.delete()
        self.assertEqual(other.get(reverse('account_security')).status_code, 302)

    @override_settings(AXES_ENABLED=True)
    def test_the_failed_sign_ins_go(self):
        AccessAttempt.objects.create(username='sam@yard.co.uk', ip_address='10.0.0.1', user_agent='x',
                                     failures_since_start=2, get_data='', post_data='', http_accept='',
                                     path_info='/accounts/login/')
        AccessLog.objects.create(username='sam@yard.co.uk', ip_address='10.0.0.1', user_agent='x',
                                 http_accept='', path_info='/accounts/login/')
        self.delete()
        self.assertFalse(AccessAttempt.objects.filter(username='sam@yard.co.uk').exists())
        self.assertFalse(AccessLog.objects.filter(username='sam@yard.co.uk').exists())

    def test_telegram_links_go_and_saved_photos_stay(self):
        with organisation_context(self.yard):
            link = ChatLink.objects.create(user=self.sam, platform=Platform.TELEGRAM, external_id='501')
            horse = Horse.objects.create(name='Comet')
            Capture.objects.create(link=link, kind=Capture.Kind.NOTE, message_ref='m1', text='Lame', horse=horse,
                                   state=Capture.State.SAVED, saved_at=timezone.now())
        self.delete()
        self.assertFalse(ChatLink._base_manager.filter(user=self.sam).exists())
        self.assertTrue(Horse._base_manager.filter(pk=horse.pk).exists())

    def test_the_email_address_can_get_a_new_account(self):
        self.delete()
        again = User.objects.create_user(username='sam@yard.co.uk', email='sam@yard.co.uk', password='new-pw-2027')
        self.assertTrue(Client().login(username='sam@yard.co.uk', password='new-pw-2027'))
        self.assertNotEqual(again.pk, self.sam.pk)

    def test_a_wrong_password_deletes_nothing(self):
        response = self.delete('wrong')
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'Your account is not deleted', status_code=400)
        self.sam.refresh_from_db()
        self.assertTrue(self.sam.is_active)
        self.assertEqual(self.sam.email, 'Sam@yard.co.uk')

    def test_too_many_tries(self):
        for _ in range(10):
            self.delete('wrong')
        response = self.delete()
        self.assertContains(response, 'Too many tries', status_code=400)
        self.sam.refresh_from_db()
        self.assertTrue(self.sam.is_active)

    def test_a_two_step_code_works_too(self):
        _, codes = enrol(self.sam)  # a recovery code: the app's code of now was used by the set-up
        self.assertRedirects(self.delete(codes[0]), reverse('account_deleted'))

    def test_a_get_deletes_nothing(self):
        self.client.get(reverse('account_delete'), {'secret': PW})
        self.sam.refresh_from_db()
        self.assertTrue(self.sam.is_active)


class GoogleOnlyTests(DeletionTestCase):
    """No password and no two-step sign-in: a sign-in less than 10 minutes
    ago confirms it, as for "Confirm it is you" (core.reauth)."""

    def setUp(self):
        super().setUp()
        self.jo = User.objects.create_user(username='jo@yard.co.uk', email='jo@yard.co.uk')
        self.jo.set_unusable_password()
        self.jo.save()
        assign_role(self.jo, viewer_role())
        GoogleIdentity.objects.create(user=self.jo, sub='google-jo', email='jo@yard.co.uk')
        self.client.force_login(self.jo)

    def test_the_page_says_how(self):
        self.assertContains(self.client.get(reverse('account_delete')), 'no password and no two-step sign-in')

    def test_a_fresh_sign_in(self):
        session = self.client.session
        session[SESSION_STARTED_KEY] = int(time.time())
        session.save()
        self.assertRedirects(self.client.post(reverse('account_delete')), reverse('account_deleted'))

    def test_an_old_sign_in(self):
        session = self.client.session
        session[SESSION_STARTED_KEY] = int(time.time()) - 3600
        session.save()
        response = self.client.post(reverse('account_delete'))
        self.assertContains(response, 'sign in again', status_code=400)
        self.jo.refresh_from_db()
        self.assertTrue(self.jo.is_active)


class BlockerTests(DeletionTestCase):
    def setUp(self):
        super().setUp()
        self.yard = Organisation.objects.default()

    def test_the_only_administrator_of_a_yard(self):
        boss = person('boss@yard.co.uk', administrator_role())
        self.client.force_login(boss)
        page = self.client.get(reverse('account_delete'))
        self.assertContains(page, f'You are the only Administrator of {self.yard.name}')
        self.assertNotContains(page, 'name="secret"')
        self.client.post(reverse('account_delete'), {'secret': PW})
        boss.refresh_from_db()
        self.assertTrue(boss.is_active)
        with self.assertRaises(account_deletion.DeletionRefused):
            account_deletion.delete_account(boss)

    def test_with_a_second_administrator(self):
        boss = person('boss@yard.co.uk', administrator_role())
        person('second@yard.co.uk', administrator_role())
        self.assertEqual(account_deletion.blockers(boss), [])

    def test_a_second_administrator_that_is_off_does_not_count(self):
        boss = person('boss@yard.co.uk', administrator_role())
        person('second@yard.co.uk', administrator_role(), is_active=False)
        self.assertEqual(len(account_deletion.blockers(boss)), 1)

    def test_a_closed_yard_does_not_block(self):
        boss = person('boss@yard.co.uk', administrator_role())
        Organisation.objects.filter(pk=self.yard.pk).update(status=Organisation.Status.CLOSED)
        self.assertEqual(account_deletion.blockers(boss), [])

    def test_platform_staff(self):
        root = User.objects.create_superuser('root@c-gate.app', 'root@c-gate.app', PW)
        self.assertIn('platform staff', account_deletion.blockers(root)[0])


class TwoYardTests(DeletionTestCase):
    """A person in two yards: both memberships go, each yard gets the
    event, and each yard's records lose the link."""

    def test_both_yards(self):
        home = Organisation.objects.default()
        hill, boss, _ = create_yard('Hill Farm', administrator_email='boss@hillfarm.co.uk')
        sam = person('sam@yard.co.uk')
        with organisation_context(hill):
            from core.models import Role

            Membership.objects.create(user=sam, organisation=hill, role=Role.objects.get(name='Viewer'))
            owner = Owner.objects.create(name='Sam Carter', user=sam)
        account_deletion.delete_account(sam)
        self.assertFalse(Membership.objects.filter(user=sam).exists())
        for yard in (home, hill):
            with organisation_context(yard):
                self.assertTrue(AuditEvent.objects.filter(action=AuditEvent.Action.ACCOUNT_DELETED).exists())
        with organisation_context(hill):
            owner.refresh_from_db()
            self.assertIsNone(owner.user_id)
        # The other people of the yards are as before.
        self.assertTrue(Membership.objects.filter(user=boss, organisation=hill).exists())


class ReviewLoginTests(DeletionTestCase):
    """Apple's reviewer can test the deletion with the review login
    (docs/MULTI_YARD_GO_LIVE.md, part 8). setup_review_login then makes it
    again with the same email address."""

    def test_made_again_after_a_deletion(self):
        from organisations.demo import demo_role, make_login

        yard, _, _ = create_yard('Demo Yard')
        make_login(yard, 'review@c-gate.app', demo_role(yard), new_password=True)
        account_deletion.delete_account(User.objects.get(email='review@c-gate.app'))
        password = make_login(yard, 'review@c-gate.app', demo_role(yard), new_password=False)
        self.assertTrue(password)
        self.assertTrue(Client().login(username='review@c-gate.app', password=password))
