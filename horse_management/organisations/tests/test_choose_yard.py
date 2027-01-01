"""Choose the yard (wave 2, step 5)."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from core import audit, mfa
from core.models import AuditEvent, BusinessSettings, DashboardPreference, Owner, Role
from core.roles_testutils import administrator_role, make_admin, viewer_role
from organisations.context import (
    all_organisations,
    current_organisation_id,
    organisation_context,
    reads_all_organisations,
)
from organisations.context_processors import yards
from organisations.middleware import SESSION_KEY, organisation_id_for_request, yards_of
from organisations.models import DEFAULT_ORGANISATION_ID, Membership, Organisation
from organisations.roles import role_in_yard, set_role

User = get_user_model()


def administrator_of(yard):
    with organisation_context(yard):
        return Role.objects.get_or_create(name='Administrator', defaults={'is_system': True})[0]


class YardTestCase(TestCase):

    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')


class WhichYardTests(YardTestCase):

    def request_for(self, user, chosen=None):
        request = RequestFactory().get('/')
        request.user = user
        request.session = {} if chosen is None else {SESSION_KEY: chosen}
        return request

    def test_a_person_in_one_yard_works_in_it(self):
        ann = User.objects.create_user('ann', password='pw')
        request = self.request_for(ann)
        self.assertEqual(organisation_id_for_request(request), self.yard_a.pk)
        # Only a choice writes the session: a background poll changes nothing.
        self.assertNotIn(SESSION_KEY, request.session)

    def test_it_keeps_the_role_for_the_access_checks(self):
        from core.permissions import role_for

        ann = make_admin('ann')
        request = self.request_for(ann)
        organisation_id_for_request(request)
        with organisation_context(self.yard_a), self.assertNumQueries(0):
            role = role_for(ann)
        self.assertEqual(role, administrator_role())

    def test_the_first_yard_with_a_role_comes_first(self):
        ann = User.objects.create_user('ann', password='pw')  # yard A, no role
        set_role(ann, administrator_of(self.yard_b))
        self.assertEqual(yards_of(ann), [self.yard_b.pk, self.yard_a.pk])
        self.assertEqual(organisation_id_for_request(self.request_for(ann)), self.yard_b.pk)

    def test_the_chosen_yard_counts_while_they_are_a_member(self):
        ann = User.objects.create_user('ann', password='pw')
        set_role(ann, administrator_of(self.yard_b))
        self.assertEqual(organisation_id_for_request(self.request_for(ann, self.yard_a.pk)), self.yard_a.pk)
        Membership.objects.filter(user=ann, organisation=self.yard_a).delete()
        self.assertEqual(organisation_id_for_request(self.request_for(ann, self.yard_a.pk)), self.yard_b.pk)

    def test_a_yard_they_are_not_in_is_never_used(self):
        ann = User.objects.create_user('ann', password='pw')
        self.assertEqual(organisation_id_for_request(self.request_for(ann, self.yard_b.pk)), self.yard_a.pk)

    def test_a_person_with_no_membership_has_no_yard(self):
        ann = User.objects.create_user('ann', password='pw')
        Membership.objects.filter(user=ann).delete()
        self.assertIsNone(organisation_id_for_request(self.request_for(ann)))


class SwitcherTests(YardTestCase):

    def setUp(self):
        super().setUp()
        self.ann = make_admin('ann')
        set_role(self.ann, administrator_of(self.yard_b))
        self.client.force_login(self.ann)

    def test_a_member_switches_to_their_other_yard(self):
        response = self.client.post(reverse('switch_yard'), {'organisation': self.yard_b.pk})
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(self.client.session[SESSION_KEY], self.yard_b.pk)

    def test_no_one_switches_to_a_yard_they_are_not_in(self):
        yard_c = Organisation.objects.create(name='Yard C', slug='yard-c')
        self.client.post(reverse('switch_yard'), {'organisation': self.yard_a.pk})
        self.client.post(reverse('switch_yard'), {'organisation': yard_c.pk})
        self.assertEqual(self.client.session[SESSION_KEY], self.yard_a.pk)

    def test_the_dashboard_and_settings_open_in_each_yard(self):
        # Each yard keeps its own dashboard layout for the person. Before,
        # the layout row of the first yard blocked a row in the second, and
        # the second yard's dashboard and Settings failed.
        for yard in (self.yard_a, self.yard_b):
            self.client.post(reverse('switch_yard'), {'organisation': yard.pk})
            self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)
            self.assertEqual(self.client.get(reverse('app_settings')).status_code, 200)
        self.assertEqual(
            DashboardPreference._base_manager.filter(user=self.ann).count(), 2,
        )

    def test_the_menu_offers_the_other_yards_only(self):
        request = RequestFactory().get('/')
        request.user = self.ann
        request.organisation_id = self.yard_a.pk
        context = yards(request)
        self.assertEqual(context['current_yard'], self.yard_a.name)
        self.assertEqual(context['other_yards'], [(self.yard_b.pk, 'Yard B')])

    def test_a_person_in_one_yard_gets_no_switcher(self):
        bob = make_admin('bob')
        request = RequestFactory().get('/')
        request.user = bob
        request.organisation_id = self.yard_a.pk
        self.assertEqual(yards(request)['other_yards'], [])


class TwoStepSignInTests(YardTestCase):

    @override_settings(MFA_REQUIRED_FOR_ADMINS=True)
    def test_an_administrator_of_any_yard_needs_it(self):
        ann = User.objects.create_user('ann', password='pw')
        set_role(ann, viewer_role())
        self.assertFalse(mfa.mfa_required(ann))
        set_role(ann, administrator_of(self.yard_b))
        self.assertTrue(mfa.mfa_required(ann))


class AllOrganisationsTests(YardTestCase):

    @override_settings(ORGANISATION_SCOPE='strict')
    def test_a_reviewed_lookup_reads_every_yard(self):
        with organisation_context(self.yard_b):
            Owner.objects.create(name='Bea')
        with all_organisations():
            self.assertTrue(reads_all_organisations())
            self.assertEqual(Owner.objects.filter(name='Bea').count(), 1)
            with organisation_context(self.yard_a):
                self.assertFalse(reads_all_organisations())
                self.assertEqual(Owner.objects.filter(name='Bea').count(), 0)
        self.assertFalse(reads_all_organisations())
        self.assertIsNone(current_organisation_id())

    def test_the_database_setting_reads_every_yard(self):
        from organisations import rls

        with all_organisations():
            self.assertEqual(rls._setting_sql(), rls._ALL_YARDS)


class PagesWithNoOneSignedInTests(YardTestCase):

    def test_an_unsubscribe_link_works_in_the_owner_s_yard(self):
        from notifications.mail import unsubscribe_token

        with organisation_context(self.yard_b):
            owner = Owner.objects.create(name='Bea', email='bea@example.com', email_health_reminders=True)
        url = reverse('email_unsubscribe', args=[unsubscribe_token(owner)])
        self.assertEqual(self.client.post(url).status_code, 200)
        owner.refresh_from_db()
        self.assertFalse(owner.email_health_reminders)

    def test_a_bounced_address_is_marked_in_every_yard(self):
        from notifications.views import mark_bounced

        with organisation_context(self.yard_a):
            Owner.objects.create(name='Al', email='same@example.com')
        with organisation_context(self.yard_b):
            Owner.objects.create(name='Bea', email='same@example.com')
        self.assertEqual(mark_bounced('same@example.com', 'Bounced'), 2)

    def test_the_farrier_qr_code_finds_its_yard(self):
        from health.farrier import yard_of_qr_token

        with organisation_context(self.yard_b):
            settings_b = BusinessSettings.get_settings()
            settings_b.farrier_qr_token = 'secret-of-yard-b'
            settings_b.save()
        self.assertEqual(yard_of_qr_token('secret-of-yard-b'), self.yard_b.pk)
        self.assertIsNone(yard_of_qr_token('not-a-secret'))
        self.assertIsNone(yard_of_qr_token(''))


class AccountEventTests(YardTestCase):

    def test_an_event_with_no_yard_is_copied_to_each_yard_of_the_person(self):
        ann = User.objects.create_user('ann', password='pw')
        set_role(ann, administrator_of(self.yard_b))  # yard A and yard B
        audit.record(AuditEvent.Action.SIGNED_IN, actor=ann, target=ann)
        self.assertEqual(
            sorted(AuditEvent.objects.values_list('organisation_id', flat=True)),
            [self.yard_a.pk, self.yard_b.pk],
        )

    def test_a_person_in_no_yard_gets_one_row_for_the_platform(self):
        staff = User.objects.create_user('staff', password='pw')
        Membership.objects.filter(user=staff).delete()
        audit.record(AuditEvent.Action.SIGNED_IN, actor=staff, target=staff)
        self.assertEqual(list(AuditEvent.objects.values_list('organisation_id', flat=True)), [None])

    def test_an_event_with_no_yard_is_seen_by_each_yard_of_the_person(self):
        ann = User.objects.create_user('ann', password='pw')  # yard A
        bob = User.objects.create_user('bob', password='pw')
        Membership.objects.filter(user=bob).update(organisation=self.yard_b)
        audit.record(AuditEvent.Action.SIGNED_IN, actor=ann, target=ann)
        audit.record(AuditEvent.Action.SIGNED_IN, actor=bob, target=bob)
        # One copy in each yard of the person: none with no yard.
        self.assertEqual(AuditEvent.objects.filter(organisation__isnull=True).count(), 0)
        with organisation_context(self.yard_a):
            self.assertEqual([e.target_user for e in audit.yard_events()], [ann])
        with organisation_context(self.yard_b):
            self.assertEqual([e.target_user for e in audit.yard_events()], [bob])

    def test_another_yard_s_event_about_a_shared_person_stays_there(self):
        ann = User.objects.create_user('ann', password='pw')
        set_role(ann, administrator_of(self.yard_b))
        with organisation_context(self.yard_b):
            audit.record(AuditEvent.Action.USER_UPDATED, target=ann, detail='Role: Boss')
        with organisation_context(self.yard_a):
            self.assertEqual(audit.events_for_user(ann), [])
        with organisation_context(self.yard_b):
            self.assertEqual(len(audit.events_for_user(ann)), 1)


class SharedPersonTests(YardTestCase):
    """Yard B changes only the role of a person who is also in yard A."""

    def setUp(self):
        super().setUp()
        self.boss_b = User.objects.create_user('boss-b', password='pw')
        Membership.objects.filter(user=self.boss_b).delete()
        set_role(self.boss_b, administrator_of(self.yard_b))
        self.ann = make_admin('ann', email='ann@example.com')  # yard A's Administrator
        with organisation_context(self.yard_b):
            self.viewer_b = Role.objects.create(name='Viewer', access={'dashboard': 'full'})
        set_role(self.ann, self.viewer_b)
        self.client.force_login(self.boss_b)
        self.url = reverse('user_update', args=[self.ann.pk])

    def test_yard_b_cannot_set_their_password(self):
        response = self.client.post(self.url, {
            'set_password': '1', 'password1': 'taken-over-77', 'password2': 'taken-over-77',
        })
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.ann.refresh_from_db()
        self.assertTrue(self.ann.check_password('pw'))

    def test_yard_b_cannot_turn_off_their_sign_in(self):
        self.client.post(self.url, {'toggle_active': '1'})
        self.ann.refresh_from_db()
        self.assertTrue(self.ann.is_active)

    def test_yard_b_changes_the_role_but_not_the_name_or_email(self):
        with organisation_context(self.yard_b):
            groom = Role.objects.create(name='Groom', access={'horses': 'view'})
        self.client.post(self.url, {
            'save_details': '1', 'first_name': 'Taken', 'last_name': 'Over',
            'email': 'attacker@example.com', 'role': groom.pk,
        })
        self.ann.refresh_from_db()
        self.assertEqual(self.ann.email, 'ann@example.com')
        self.assertEqual(self.ann.first_name, '')
        self.assertEqual(role_in_yard(self.ann, self.yard_b.pk), groom)
        self.assertEqual(role_in_yard(self.ann, self.yard_a.pk), administrator_role())

    def test_yard_b_removes_them_from_yard_b_only(self):
        response = self.client.post(self.url, {'remove_from_yard': '1'})
        self.assertRedirects(response, reverse('app_settings'), fetch_redirect_response=False)
        self.assertFalse(Membership.objects.filter(user=self.ann, organisation=self.yard_b).exists())
        self.assertTrue(Membership.objects.filter(user=self.ann, organisation=self.yard_a).exists())
        self.ann.refresh_from_db()
        self.assertTrue(self.ann.is_active)


class AddExistingPersonTests(YardTestCase):

    def setUp(self):
        super().setUp()
        self.boss_b = User.objects.create_user('boss-b', password='pw')
        Membership.objects.filter(user=self.boss_b).delete()
        set_role(self.boss_b, administrator_of(self.yard_b))
        self.ann = make_admin('ann@example.com', email='ann@example.com')
        with organisation_context(self.yard_b):
            self.groom = Role.objects.create(name='Groom', access={'horses': 'view'})
        self.client.force_login(self.boss_b)

    def post(self, **extra):
        data = {
            'first_name': 'Ann', 'last_name': 'Other', 'email': 'ANN@example.com',
            'role': self.groom.pk, 'password1': '', 'password2': '', **extra,
        }
        return self.client.post(reverse('user_create'), data)

    def test_a_person_with_a_sign_in_is_added_with_it(self):
        response = self.post()
        self.assertRedirects(response, reverse('app_settings'), fetch_redirect_response=False)
        self.assertEqual(User.objects.filter(email__iexact='ann@example.com').count(), 1)
        self.assertEqual(role_in_yard(self.ann, self.yard_b.pk), self.groom)
        self.ann.refresh_from_db()
        self.assertEqual(self.ann.last_name, '')  # their name stays theirs

    def test_no_password_is_set_for_them(self):
        response = self.post(password1='taken-over-77', password2='taken-over-77')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already has a EquiTab sign-in')
        self.ann.refresh_from_db()
        self.assertTrue(self.ann.check_password('pw'))
        self.assertFalse(Membership.objects.filter(user=self.ann, organisation=self.yard_b).exists())


    def test_their_own_mobile_number_does_not_stop_it(self):
        from core.models import UserProfile

        profile = UserProfile.get_for(self.ann)
        profile.sign_in_phone = '+447700900123'
        profile.save()
        response = self.post(mobile='07700 900123')
        self.assertRedirects(response, reverse('app_settings'), fetch_redirect_response=False)
        self.assertEqual(role_in_yard(self.ann, self.yard_b.pk), self.groom)
        profile.refresh_from_db()
        self.assertEqual(profile.sign_in_phone, '+447700900123')

    def test_a_person_with_a_sign_in_gets_no_invitation(self):
        self.post()
        self.assertEqual(mail.outbox, [])
        page = self.client.get(reverse('user_update', args=[self.ann.pk]))
        self.assertNotContains(page, 'Send Invitation Again')
        self.client.post(reverse('user_update', args=[self.ann.pk]), {'resend_invite': '1'})
        self.assertEqual(mail.outbox, [])
        self.ann.refresh_from_db()
        self.assertTrue(self.ann.check_password('pw'))

    def test_a_person_who_has_not_accepted_yet_gets_an_invitation(self):
        # Yard A invited Ann. Her link can be old, and she has no password.
        self.ann.set_unusable_password()
        self.ann.save()
        self.post()
        self.assertEqual([m.to for m in mail.outbox], [['ann@example.com']])
        self.assertIn('/invite/', mail.outbox[0].body)

        # Each of her yards can send it again.
        url = reverse('user_update', args=[self.ann.pk])
        for boss in (self.boss_b, make_admin('boss-a')):
            self.client.force_login(boss)
            mail.outbox.clear()
            self.assertContains(self.client.get(url), 'Send Invitation Again')
            self.client.post(url, {'resend_invite': '1'})
            self.assertEqual([m.to for m in mail.outbox], [['ann@example.com']])


class DeployCommandTests(YardTestCase):

    def test_start_audit_trail_runs_with_two_yards(self):
        # It runs on each deploy (railway/web.json): it must not ask for a yard.
        with organisation_context(self.yard_b):
            Owner.objects.create(name='Bea')
        call_command('start_audit_trail', stdout=StringIO())
        self.assertTrue(Owner.history.filter(organisation_id=self.yard_b.pk).exists())
        self.assertEqual(DEFAULT_ORGANISATION_ID, self.yard_a.pk)
