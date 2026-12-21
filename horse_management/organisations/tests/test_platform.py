"""The platform's view of each yard: track it, manage it, pause it.

- the Django admin, Organisations: the numbers, the overview, the actions;
- a suspended or closed yard: its people see the "paused" page, and its
  public links stop;
- the yard on each error (Sentry) and each measurement (PostHog).
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from core import analytics
from core.models import BusinessSettings, Horse, Owner
from core.monitoring import tag_yard
from organisations.context import organisation_context
from organisations.middleware import SESSION_KEY, organisation_id_for_request
from organisations.models import Membership, Organisation, is_open_yard
from organisations.new_yard import create_yard
from organisations.overview import numbers, yard_overview

User = get_user_model()
SUSPENDED = Organisation.Status.SUSPENDED
CLOSED = Organisation.Status.CLOSED


def staff_user(username='staff'):
    """EquiTab platform staff: a superuser in no yard."""
    staff = User.objects.create_superuser(username, f'{username}@cgate.example', 'pw')
    Membership.objects.filter(user=staff).delete()
    return staff


class OpenYardTests(TestCase):

    def test_trial_and_active_yards_are_open(self):
        for status, is_open in (
            (Organisation.Status.TRIAL, True), (Organisation.Status.ACTIVE, True),
            (SUSPENDED, False), (CLOSED, False),
        ):
            yard = Organisation(name='X', slug='x', status=status)
            self.assertEqual(yard.is_open, is_open, status)

    def test_is_open_yard_reads_the_database(self):
        yard, _boss, _made = create_yard('Hill Farm', administrator_email='boss@hillfarm.example')
        self.assertTrue(is_open_yard(yard.pk))
        Organisation.objects.filter(pk=yard.pk).update(status=SUSPENDED)
        self.assertFalse(is_open_yard(yard.pk))
        self.assertFalse(is_open_yard(None))
        self.assertFalse(is_open_yard(999999))


class PausedYardTests(TestCase):

    def setUp(self):
        self.yard, self.boss, _made = create_yard('Hill Farm', administrator_email='boss@hillfarm.example')
        with organisation_context(self.yard):
            Owner.objects.create(name='Bea of Hill Farm')
        self.client.force_login(self.boss)

    def pause(self, status=SUSPENDED):
        self.yard.status = status
        self.yard.save(update_fields=['status'])

    def test_an_open_yard_works(self):
        self.assertEqual(self.client.get(reverse('owner_list')).status_code, 200)

    def test_its_people_see_the_paused_page_and_no_yard_data(self):
        self.pause()
        response = self.client.get(reverse('owner_list'))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, 'data-testid="yard-paused"', status_code=403)
        self.assertContains(response, 'Hill Farm', status_code=403)
        self.assertContains(response, 'Nothing is deleted', status_code=403)
        self.assertNotContains(response, 'Bea of Hill Farm', status_code=403)

    def test_a_closed_yard_says_its_data_is_kept(self):
        # Nothing deletes the data of a closed yard automatically, so the
        # page does not give a date.
        self.pause(CLOSED)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Its data is kept until the yard asks EquiTab to delete it.', status_code=403)
        self.assertNotContains(response, '30 days', status_code=403)

    @override_settings(PLATFORM_SUPPORT_EMAIL='help@cgate.example')
    def test_the_page_gives_the_support_email(self):
        self.pause()
        self.assertContains(self.client.get(reverse('dashboard')), 'help@cgate.example', status_code=403)

    def test_an_htmx_request_reloads_the_whole_page(self):
        self.pause()
        response = self.client.get(reverse('owner_list'), headers={'HX-Request': 'true'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['HX-Redirect'], reverse('dashboard'))
        self.assertNotContains(response, 'Bea of Hill Farm')

    def test_a_form_is_refused_too(self):
        self.pause()
        response = self.client.post(reverse('owner_create'), {'name': 'New owner'})
        self.assertEqual(response.status_code, 403)
        with organisation_context(self.yard):
            self.assertFalse(Owner.objects.filter(name='New owner').exists())

    def test_they_can_still_sign_out(self):
        self.pause()
        response = self.client.post(reverse('logout'))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_a_person_in_two_yards_works_in_the_open_one(self):
        other, _person, _made = create_yard('Low Farm', administrator_email='boss@hillfarm.example')
        self.pause()
        request = RequestFactory().get('/')
        request.user = self.boss
        request.session = {}
        self.assertEqual(organisation_id_for_request(request), other.pk)
        self.assertIn((self.yard.pk, 'Hill Farm (paused)'), request._cgate_yards)
        self.assertEqual(request._cgate_open_yards, [(other.pk, 'Low Farm')])

    def test_the_paused_page_offers_the_open_yards_and_the_switch_works(self):
        other, _person, _made = create_yard('Low Farm', administrator_email='boss@hillfarm.example')
        self.pause()
        session = self.client.session
        session[SESSION_KEY] = self.yard.pk  # they chose Hill Farm before
        session.save()
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, f'data-testid="paused-switch-{other.pk}"', status_code=403)
        self.client.post(reverse('switch_yard'), {'organisation': other.pk})
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)

    def test_support_login_opens_a_paused_yard(self):
        self.pause()
        staff = staff_user()
        self.client.force_login(staff)
        self.client.post(reverse('support_start'), {
            'organisation': self.yard.pk, 'reason': 'The yard asked for its data.', 'minutes': 30,
        })
        self.assertContains(self.client.get(reverse('owner_list')), 'Bea of Hill Farm')

    def test_the_staff_page_offers_support_login(self):
        Membership.objects.create(user=staff_user(), organisation=self.yard)
        self.pause()
        self.client.force_login(User.objects.get(username='staff'))
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, reverse('support_page'), status_code=403)
        # Platform staff can still manage the yard in the Django admin.
        changelist = reverse('admin:organisations_organisation_changelist')
        self.assertEqual(self.client.get(changelist).status_code, 200)

    def test_the_farrier_qr_code_stops(self):
        from health.farrier import yard_of_qr_token

        with organisation_context(self.yard):
            settings = BusinessSettings.get_settings()
            settings.farrier_qr_token = 'secret-of-hill-farm'
            settings.save()
        self.assertEqual(yard_of_qr_token('secret-of-hill-farm'), self.yard.pk)
        self.pause()
        self.assertIsNone(yard_of_qr_token('secret-of-hill-farm'))


class AdminAccessTests(TestCase):

    def setUp(self):
        self.yard, self.boss, _made = create_yard('Hill Farm', administrator_email='boss@hillfarm.example')
        self.changelist = reverse('admin:organisations_organisation_changelist')
        self.change = reverse('admin:organisations_organisation_change', args=[self.yard.pk])

    def test_platform_staff_only(self):
        self.boss.is_staff = True  # a yard's Administrator with the admin
        self.boss.save()
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(self.changelist).status_code, 403)
        self.assertEqual(self.client.get(self.change).status_code, 403)

    def test_a_yard_is_never_deleted(self):
        self.client.force_login(staff_user())
        response = self.client.get(self.changelist)
        self.assertNotContains(response, 'value="delete_selected"')
        delete = reverse('admin:organisations_organisation_delete', args=[self.yard.pk])
        self.assertEqual(self.client.post(delete, {'post': 'yes'}).status_code, 403)
        self.assertTrue(Organisation.objects.filter(pk=self.yard.pk).exists())

    def test_a_click_cannot_make_a_real_yard_a_demo_yard(self):
        # A demo yard sends no email to its owners (core/outbound.py).
        self.client.force_login(staff_user())
        self.assertContains(self.client.get(self.changelist), 'Demo yard')
        page = self.client.get(self.change)
        self.assertContains(page, 'Demo yard')
        self.assertNotContains(page, 'name="is_demo"')  # shown, not a field of the form
        self.assertNotIn('is_demo', page.context['adminform'].form.fields)


class NumbersTests(TestCase):

    def setUp(self):
        self.default = Organisation.objects.default()
        self.yard, self.boss, _made = create_yard('Hill Farm', administrator_email='boss@hillfarm.example')
        Horse.objects.create(name='Default horse')
        with organisation_context(self.yard):
            Horse.objects.create(name='Comet')
            Horse.objects.create(name='Dash')
            Horse.objects.create(name='Old', is_active=False)
            Owner.objects.create(name='Ann')
            Owner.objects.create(name='Gone', is_archived=True)

    def test_each_yard_has_its_own_numbers(self):
        found = numbers()
        self.assertEqual(found[self.yard.pk]['horses'], 2)
        self.assertEqual(found[self.yard.pk]['owners'], 1)
        self.assertEqual(found[self.yard.pk]['people'], 1)
        self.assertEqual(found[self.yard.pk]['recent_sign_ins'], 0)
        self.assertIsNone(found[self.yard.pk]['last_sign_in'])
        self.assertEqual(found[self.default.pk]['horses'], 1)
        self.assertEqual(found[self.default.pk]['owners'], 0)

    def test_the_queries_do_not_grow_with_the_yards(self):
        for n in range(3):
            create_yard(f'Yard {n}', administrator_email=f'boss{n}@example.com')
        with self.assertNumQueries(4):
            numbers()

    def test_a_sign_in_counts(self):
        self.client.force_login(self.boss)  # sets last_login
        found = numbers()[self.yard.pk]
        self.assertEqual(found['recent_sign_ins'], 1)
        self.assertIsNotNone(found['last_sign_in'])

    def test_the_overview_of_a_yard(self):
        overview = yard_overview(self.yard)
        self.assertEqual(overview['numbers']['horses'], 2)
        self.assertEqual([p['email'] for p in overview['people']], ['boss@hillfarm.example'])
        self.assertEqual(overview['invited'], 1)
        self.assertGreater(len(overview['steps']), 0)
        self.assertEqual(overview['open_failures'], 0)


class AdminPagesTests(TestCase):

    def setUp(self):
        self.yard, self.boss, _made = create_yard('Hill Farm', administrator_email='boss@hillfarm.example')
        self.staff = staff_user()
        self.client.force_login(self.staff)
        self.changelist = reverse('admin:organisations_organisation_changelist')

    def act(self, action, *yards):
        return self.client.post(self.changelist, {
            'action': action, '_selected_action': [yard.pk for yard in yards],
        }, follow=True)

    def test_the_list_shows_the_numbers(self):
        response = self.client.get(self.changelist)
        self.assertContains(response, 'Hill Farm')
        self.assertContains(response, 'Signed in, 30 days')
        self.assertContains(response, 'Invoices, 30 days')
        self.assertContains(response, 'Never')  # the boss has not signed in yet

    def test_the_page_of_a_yard_shows_its_overview(self):
        response = self.client.get(reverse('admin:organisations_organisation_change', args=[self.yard.pk]))
        self.assertContains(response, 'boss@hillfarm.example')
        self.assertContains(response, 'Invited, has not signed in yet')
        self.assertContains(response, 'data-testid="overview-support"')
        self.assertContains(response, f'{reverse("support_page")}?yard={self.yard.pk}')

    def test_suspend_and_make_active_are_kept_in_the_history(self):
        response = self.act('suspend', self.yard)
        self.assertContains(response, '1 yard(s) suspended.')
        self.yard.refresh_from_db()
        self.assertEqual(self.yard.status, SUSPENDED)
        latest = self.yard.history.order_by('-history_date').first()
        self.assertEqual((latest.status, latest.history_user), (SUSPENDED, self.staff))
        self.act('make_active', self.yard)
        self.yard.refresh_from_db()
        self.assertEqual(self.yard.status, Organisation.Status.ACTIVE)
        history = reverse('admin:organisations_organisation_history', args=[self.yard.pk])
        self.assertEqual(self.client.get(history).status_code, 200)

    def test_an_action_with_no_change_counts_none(self):
        self.yard.status = SUSPENDED
        self.yard.save()
        self.assertContains(self.act('suspend', self.yard), '0 yard(s) suspended.')

    def test_send_the_invitation_again(self):
        signed_in, _person, _made = create_yard('Low Farm', administrator_email='jo@lowfarm.example')
        User.objects.filter(email='jo@lowfarm.example').update(last_login='2026-12-01T10:00:00Z')
        mail.outbox.clear()
        response = self.act('send_invitations_again', self.yard, signed_in)
        self.assertContains(response, '1 invitation(s) sent again.')
        self.assertEqual([message.to for message in mail.outbox], [['boss@hillfarm.example']])

    def test_support_page_chooses_the_yard_from_the_overview(self):
        response = self.client.get(reverse('support_page'), {'yard': self.yard.pk})
        self.assertContains(response, f'<option value="{self.yard.pk}" selected>')
        self.assertEqual(self.client.get(reverse('support_page'), {'yard': 'x'}).status_code, 200)

    def test_the_menu_has_all_yards_for_platform_staff_only(self):
        from core.models import Role

        with organisation_context(self.yard):
            role = Role.objects.get(name='Administrator')
        Membership.objects.create(user=self.staff, organisation=self.yard, role=role)
        response = self.client.get(reverse('owner_list'))
        self.assertContains(response, 'data-testid="all-yards-link"')
        self.client.force_login(self.boss)
        self.assertNotContains(self.client.get(reverse('owner_list')), 'data-testid="all-yards-link"')


class YardTagTests(TestCase):

    def test_sentry_gets_the_yard(self):
        with patch('sentry_sdk.set_tag') as set_tag:
            tag_yard(7)
            tag_yard(None)
            tag_yard(8, support=True)
        self.assertEqual(
            [call.args for call in set_tag.call_args_list],
            [('organisation', '7'), ('organisation', 'none'), ('organisation', '8'), ('support_login', 'yes')],
        )

    def test_each_request_is_tagged(self):
        yard, boss, _made = create_yard('Hill Farm', administrator_email='boss@hillfarm.example')
        self.client.force_login(boss)
        with patch('core.monitoring.tag_yard') as tag:
            self.client.get(reverse('dashboard'))
        tag.assert_called_with(yard.pk, support=False)

    def test_analytics_yard(self):
        yard = Organisation(pk=5, name='X', slug='x', status=SUSPENDED, plan='')
        self.assertEqual(
            analytics.yard_for(SimpleNamespace(organisation=yard)),
            {'id': 5, 'status': SUSPENDED, 'plan': ''},
        )
        self.assertIsNone(analytics.yard_for(SimpleNamespace(organisation=None)))
        # Support login is not the yard's own use.
        self.assertIsNone(analytics.yard_for(SimpleNamespace(organisation=yard, _cgate_support={'id': 1})))

    @override_settings(POSTHOG_API_KEY='phc_test')
    def test_each_event_carries_its_yard(self):
        client = MagicMock()
        with patch.object(analytics, 'get_client', return_value=client):
            analytics.capture(None, 'no_yard')
            with organisation_context(Organisation.objects.default()):
                analytics.capture(None, 'in_a_yard')
        first, second = client.capture.call_args_list
        self.assertNotIn('groups', first.kwargs)
        self.assertNotIn('organisation_id', first.kwargs['properties'])
        default_id = Organisation.objects.default().pk
        self.assertEqual(second.kwargs['groups'], {'organisation': str(default_id)})
        self.assertEqual(second.kwargs['properties']['organisation_id'], default_id)
