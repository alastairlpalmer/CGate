"""Organisation 1, memberships, and the current organisation of a request."""

import threading

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.urls import include, path

from core.models import BusinessSettings, UserRole
from core.roles_testutils import administrator_role, assign_role, viewer_role
from organisations.context import current_organisation_id, organisation_context
from organisations.middleware import CurrentOrganisationMiddleware
from organisations.models import DEFAULT_ORGANISATION_ID, FALLBACK_NAME, Membership, Organisation

User = get_user_model()


def _show_organisation(request):
    return HttpResponse(f"{current_organisation_id()}|{request.organisation_id}")


urlpatterns = [
    path('organisation-now/', _show_organisation),
    # The signed-in middleware (sign-in security) reverses the app's URLs.
    path('', include('horse_management.urls')),
]


class ContextTests(SimpleTestCase):

    def test_none_by_default(self):
        self.assertIsNone(current_organisation_id())

    def test_block_sets_and_restores(self):
        with organisation_context(5):
            self.assertEqual(current_organisation_id(), 5)
            with organisation_context(7):
                self.assertEqual(current_organisation_id(), 7)
            self.assertEqual(current_organisation_id(), 5)
        self.assertIsNone(current_organisation_id())

    def test_restored_after_an_error(self):
        with self.assertRaises(ValueError):
            with organisation_context(5):
                raise ValueError
        self.assertIsNone(current_organisation_id())

    def test_takes_an_organisation(self):
        with organisation_context(Organisation(pk=3)):
            self.assertEqual(current_organisation_id(), 3)

    def test_refuses_other_values(self):
        for value in ('1', 1.0, True, Organisation()):
            with self.subTest(value=value), self.assertRaises(TypeError):
                with organisation_context(value):
                    pass

    def test_other_threads_do_not_see_it(self):
        seen = []
        with organisation_context(5):
            thread = threading.Thread(target=lambda: seen.append(current_organisation_id()))
            thread.start()
            thread.join()
        self.assertEqual(seen, [None])


class MiddlewareTests(SimpleTestCase):

    def test_a_request_with_no_person_has_no_yard(self):
        # Wave 2, step 5: a page with no signed-in person gets its yard
        # from the row it opens (middleware.use_yard_of), else none.
        seen = []

        def view(request):
            seen.append((current_organisation_id(), request.organisation_id))
            return HttpResponse()

        CurrentOrganisationMiddleware(view)(RequestFactory().get('/'))
        self.assertEqual(seen, [(None, None)])
        self.assertIsNone(current_organisation_id())

    def test_cleared_after_an_error_in_the_view(self):
        def view(request):
            raise RuntimeError

        with self.assertRaises(RuntimeError):
            CurrentOrganisationMiddleware(view)(RequestFactory().get('/'))
        self.assertIsNone(current_organisation_id())

    @override_settings(ROOT_URLCONF=__name__)
    def test_in_the_middleware_list(self):
        response = self.client.get('/organisation-now/')
        self.assertEqual(response.content.decode(), "None|None")


class SignedInMiddlewareTests(TestCase):

    @override_settings(ROOT_URLCONF=__name__)
    def test_a_signed_in_person_works_in_their_yard(self):
        self.client.force_login(User.objects.create_user('ann', password='pw'))
        response = self.client.get('/organisation-now/')
        self.assertEqual(response.content.decode(), f"{DEFAULT_ORGANISATION_ID}|{DEFAULT_ORGANISATION_ID}")


class DefaultOrganisationTests(TestCase):

    def test_exists_in_every_test(self):
        # post_migrate (organisations.signals) makes it in the test database.
        self.assertTrue(Organisation.objects.filter(pk=DEFAULT_ORGANISATION_ID).exists())

    def test_made_with_the_business_name(self):
        Organisation.objects.filter(pk=DEFAULT_ORGANISATION_ID).delete()
        BusinessSettings.objects.create(pk=1, business_name="Hill Farm Stud")
        organisation = Organisation.objects.default()
        self.assertEqual(organisation.pk, DEFAULT_ORGANISATION_ID)
        self.assertEqual(organisation.name, "Hill Farm Stud")
        self.assertEqual(organisation.slug, "hill-farm-stud")
        self.assertEqual(organisation.status, Organisation.Status.ACTIVE)

    def test_fallback_name_with_no_settings(self):
        Organisation.objects.filter(pk=DEFAULT_ORGANISATION_ID).delete()
        self.assertEqual(Organisation.objects.default().name, FALLBACK_NAME)

    def test_made_once(self):
        first = Organisation.objects.default()
        BusinessSettings.objects.create(pk=1, business_name="A new name")
        self.assertEqual(Organisation.objects.default(), first)
        self.assertEqual(Organisation.objects.default().name, first.name)
        self.assertEqual(Organisation.objects.count(), 1)


class AfterFlushTests(TransactionTestCase):
    """A TransactionTestCase empties every table after each test. Then
    post_migrate makes organisation 1 again, so the next test has it."""

    def test_1_exists(self):
        self.assertTrue(Organisation.objects.filter(pk=DEFAULT_ORGANISATION_ID).exists())

    def test_2_exists_again_after_the_tables_were_emptied(self):
        self.assertTrue(Organisation.objects.filter(pk=DEFAULT_ORGANISATION_ID).exists())
        self.assertEqual(Organisation.objects.count(), 1)

    def test_next_organisation_gets_a_new_id(self):
        # PostgreSQL: the id counter moves past the row saved with id 1.
        Organisation.objects.filter(pk=DEFAULT_ORGANISATION_ID).delete()
        Organisation.objects.default()
        second = Organisation.objects.create(name="Second yard", slug="second-yard")
        self.assertNotEqual(second.pk, DEFAULT_ORGANISATION_ID)

    def test_a_new_organisation_starts_in_trial(self):
        organisation = Organisation.objects.create(name="New yard", slug="new-yard")
        self.assertEqual(organisation.status, Organisation.Status.TRIAL)

    def test_slug_is_unique(self):
        Organisation.objects.create(name="One", slug="same")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Organisation.objects.create(name="Two", slug="same")


class MembershipTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username="groom", password="pw")

    def memberships(self):
        return list(Membership.objects.filter(user=self.user).values_list('organisation_id', flat=True))

    def test_a_new_person_is_a_member_of_organisation_1(self):
        # Made with no current yard (createsuperuser, a command): wave 0 to 2.
        self.assertEqual(self.memberships(), [DEFAULT_ORGANISATION_ID])

    def test_a_person_made_in_a_yard_is_a_member_of_that_yard(self):
        other = Organisation.objects.create(name="Other yard", slug="other-yard")
        with organisation_context(other):
            user = User.objects.create_user(username="farrier", password="pw")
        self.assertEqual(
            list(Membership.objects.filter(user=user).values_list('organisation_id', flat=True)),
            [other.pk])

    def test_a_role_keeps_one_membership(self):
        assign_role(self.user, viewer_role())
        assign_role(self.user, administrator_role())
        self.assertEqual(self.memberships(), [DEFAULT_ORGANISATION_ID])

    def test_removing_the_role_keeps_the_membership(self):
        # A membership gives no access by itself: the role does.
        assign_role(self.user, viewer_role())
        UserRole.objects.filter(user=self.user).delete()
        self.assertEqual(self.memberships(), [DEFAULT_ORGANISATION_ID])

    def test_one_membership_for_each_person_and_yard(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Membership.objects.create(user=self.user, organisation=Organisation.objects.default())

    def test_a_yard_with_members_is_not_deleted(self):
        assign_role(self.user, viewer_role())
        with self.assertRaises(IntegrityError), transaction.atomic():
            Organisation.objects.default().delete()

    def test_deleting_the_person_removes_the_membership(self):
        assign_role(self.user, viewer_role())
        self.user.delete()
        self.assertFalse(Membership.objects.exists())

    def test_history_is_kept(self):
        # The membership is made, then it gets the role (wave 2, step 4).
        assign_role(self.user, viewer_role())
        membership = Membership.objects.get(user=self.user)
        self.assertEqual(membership.history.count(), 2)
        self.assertEqual(membership.history.first().role_id, viewer_role().pk)
