"""The people of the current yard (organisations/people.py), wave 1 step 2."""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Role
from core.roles_testutils import VIEWER_ACCESS, administrator_role, assign_role, viewer_role
from notifications.centre import _recipients
from organisations import managers
from organisations.context import organisation_context
from organisations.managers import OrganisationNotSet
from organisations.models import Membership, Organisation
from organisations.people import members
from staff.forms import StaffMemberForm
from training.forms import RiderForm

User = get_user_model()
PW = "horse-yard-2026"


class TwoYardPeopleTestCase(TestCase):
    """Yard A (organisation 1, the request's yard) and yard B, each with people."""

    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name="Yard B", slug="yard-b")
        # No yard is current: a new person belongs to organisation 1.
        self.admin_a = assign_role(
            User.objects.create_user("admin-a", "admin-a@example.com", PW), administrator_role())
        self.groom_a = User.objects.create_user("groom-a", "groom-a@example.com", PW,
                                                first_name="Gill")
        with organisation_context(self.yard_b):
            # A person made in a request of yard B belongs to yard B.
            self.groom_b = User.objects.create_user("groom-b", "groom-b@example.com", PW,
                                                    first_name="Bea")
            # Role names are unique on the whole platform until wave 2.
            self.admin_b = assign_role(
                User.objects.create_user("admin-b", "admin-b@example.com", PW),
                Role.objects.create(name="Administrator of yard B", is_system=True))

    def usernames(self, queryset):
        return sorted(queryset.values_list('username', flat=True))


class MembersTests(TwoYardPeopleTestCase):

    def test_a_new_person_belongs_to_the_current_yard(self):
        self.assertEqual(
            list(Membership.objects.filter(user=self.groom_a).values_list('organisation', flat=True)),
            [self.yard_a.pk])
        self.assertEqual(
            list(Membership.objects.filter(user=self.groom_b).values_list('organisation', flat=True)),
            [self.yard_b.pk])

    def test_members_are_the_current_yard_s_people(self):
        with organisation_context(self.yard_a):
            self.assertEqual(self.usernames(members()), ["admin-a", "groom-a"])
        with organisation_context(self.yard_b):
            self.assertEqual(self.usernames(members()), ["admin-b", "groom-b"])

    def test_other_filters_are_kept(self):
        self.groom_a.is_active = False
        self.groom_a.save()
        with organisation_context(self.yard_a):
            self.assertEqual(self.usernames(members(User.objects.filter(is_active=True))),
                             ["admin-a"])

    def test_the_yard_is_read_when_the_query_runs(self):
        people = members()  # no yard is current
        with organisation_context(self.yard_b):
            self.assertEqual(self.usernames(people), ["admin-b", "groom-b"])

    @override_settings(ORGANISATION_SCOPE='strict')
    def test_strict_refuses_a_list_of_people_with_no_yard(self):
        with self.assertRaises(OrganisationNotSet):
            list(members())

    @override_settings(ORGANISATION_SCOPE='warn')
    def test_warn_gives_every_person_and_logs_the_place(self):
        with patch.object(managers, '_logged_call_sites', set()), \
                self.assertLogs('organisations.scope', 'WARNING') as logs:
            self.assertEqual(members().count(), 4)
        self.assertIn('auth.User', logs.records[0].getMessage())


class YardPagesShowOnlyTheYardsPeopleTests(TwoYardPeopleTestCase):
    """The request's yard is organisation 1 (yard A) in wave 1."""

    def setUp(self):
        super().setUp()
        self.client.login(username="admin-a@example.com", password=PW)

    def test_settings_lists_only_the_yard_s_people(self):
        # Read the page, not the context: a queryset read after the request
        # has no yard (organisations/context.py).
        page = self.client.get(reverse('app_settings')).content.decode()
        self.assertIn("groom-a@example.com", page)
        self.assertNotIn("groom-b@example.com", page)
        self.assertNotIn("admin-b@example.com", page)

    def test_another_yard_s_person_is_not_found(self):
        self.assertEqual(self.client.get(reverse('user_update', args=[self.groom_a.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('user_update', args=[self.groom_b.pk])).status_code, 404)

    def test_another_yard_s_administrator_does_not_count_here(self):
        # Yard A has one Administrator: yard B's does not make admin-a "not the last".
        from core.views.users import _is_last_administrator
        with organisation_context(self.yard_a):
            self.assertTrue(_is_last_administrator(self.admin_a))


class PickersOfferOnlyTheYardsPeopleTests(TwoYardPeopleTestCase):

    def test_staff_and_rider_logins(self):
        with organisation_context(self.yard_a):
            for form in (StaffMemberForm(), RiderForm()):
                with self.subTest(form=type(form).__name__):
                    self.assertEqual(self.usernames(form.fields['user'].queryset),
                                     ["admin-a", "groom-a"])

    def test_notifications_go_only_to_the_yard_s_people(self):
        viewer = assign_role(self.groom_a, viewer_role())
        with organisation_context(self.yard_b):
            assign_role(self.groom_b, Role.objects.create(name="Viewer of yard B", access=VIEWER_ACCESS))
        with organisation_context(self.yard_a):
            people = [user for user, *_ in _recipients('movement', 'moved', 'horses', None)]
        self.assertIn(viewer, people)
        self.assertNotIn(self.groom_b, people)
        self.assertNotIn(self.admin_b, people)
