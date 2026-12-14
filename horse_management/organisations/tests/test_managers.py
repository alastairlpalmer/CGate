"""The yard manager (organisations/managers.py)."""

from unittest.mock import patch

from django import forms
from django.http import HttpResponse, StreamingHttpResponse
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import include, path

from billing.models import ExtraCharge
from core.models import Location, Stable
from invoicing.models import Payment
from organisations import managers
from organisations.context import organisation_context
from organisations.managers import OrganisationNotSet, OrgScopedManagerMixin
from organisations.models import Membership, Organisation
from training.models import Venue


def _venue_names(request):
    return HttpResponse(','.join(Venue.objects.order_by('name').values_list('name', flat=True)))


def _streamed_venue_names(request):
    # The queryset runs while the response sends its body: after the view,
    # and after the middleware has returned.
    names = Venue.objects.order_by('name').values_list('name', flat=True)
    return StreamingHttpResponse(f'{name}\n' for name in names)


urlpatterns = [
    path('venue-names/', _venue_names),
    path('streamed-venue-names/', _streamed_venue_names),
    # The signed-in middleware (sign-in security) reverses the app's URLs.
    path('', include('horse_management.urls')),
]


# Python makes these lists when it imports this module: no yard is current.
class VenueChoiceForm(forms.Form):
    venue = forms.ModelChoiceField(queryset=Venue.objects.all())


class StableForm(forms.ModelForm):
    class Meta:
        model = Stable
        fields = ['location', 'label', 'position']


class TwoYardsTestCase(TestCase):

    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name="Yard B", slug="yard-b")
        with organisation_context(self.yard_a):
            self.venue_a = Venue.objects.create(name="A gallop")
            self.location_a = Location.objects.create(
                name="A barn", site="A", location_type=Location.LocationType.BARN)
            Stable.objects.create(location=self.location_a, label="A box", position=1)
        with organisation_context(self.yard_b):
            self.venue_b = Venue.objects.create(name="B gallop")
            self.location_b = Location.objects.create(
                name="B barn", site="B", location_type=Location.LocationType.BARN)
            # A row of yard B that points to yard A's location: the related
            # manager must not show it in yard A. The save guard refuses
            # such a row (test_guards.py); bulk_create does not check it.
            Stable.objects.bulk_create([
                Stable(location=self.location_a, label="B box", position=2)])


class YardManagerTests(TwoYardsTestCase):

    def names(self):
        return sorted(Venue.objects.values_list('name', flat=True))

    def test_only_the_current_yard_s_rows(self):
        with organisation_context(self.yard_a):
            self.assertEqual(self.names(), ["A gallop"])
        with organisation_context(self.yard_b):
            self.assertEqual(self.names(), ["B gallop"])

    def test_another_yard_s_row_is_not_found(self):
        with organisation_context(self.yard_a), self.assertRaises(Venue.DoesNotExist):
            Venue.objects.get(pk=self.venue_b.pk)

    def test_a_related_manager_is_scoped(self):
        with organisation_context(self.yard_a):
            labels = sorted(self.location_a.stables.values_list('label', flat=True))
        self.assertEqual(labels, ["A box"])

    def test_the_query_set_s_own_methods_are_kept(self):
        Venue.objects.filter(pk=self.venue_a.pk).update(is_active=False)
        with organisation_context(self.yard_a):
            self.assertEqual(list(Venue.objects.active()), [])
        with organisation_context(self.yard_b):
            self.assertEqual(list(Venue.objects.active()), [self.venue_b])

    def test_soft_delete_and_payment_managers_are_scoped(self):
        with organisation_context(self.yard_b):
            for queryset in (
                ExtraCharge.objects.all(), ExtraCharge.all_objects.all(),
                Payment.objects.all(), Payment.all_objects.all(),
            ):
                with self.subTest(queryset=queryset.model.__name__):
                    self.assertIn('organisation_id', str(queryset.query))
            # The soft-delete and void filters are still there.
            self.assertIn('deleted_at', str(ExtraCharge.objects.all().query))
            self.assertIn('voided_at', str(Payment.objects.all().query))
        self.assertIsInstance(ExtraCharge._default_manager, OrgScopedManagerMixin)

    @override_settings(ROOT_URLCONF=__name__)
    def test_a_request_sees_only_its_yard(self):
        # CurrentOrganisationMiddleware makes the person's yard current.
        ann = get_user_model().objects.create_user('ann', password='pw')  # a member of yard A
        self.client.force_login(ann)
        self.assertEqual(self.client.get('/venue-names/').content.decode(), "A gallop")
        bob = get_user_model().objects.create_user('bob', password='pw')
        Membership.objects.filter(user=bob).update(organisation=self.yard_b)
        self.client.force_login(bob)
        self.assertEqual(self.client.get('/venue-names/').content.decode(), "B gallop")


class RunTimeScopeTests(TwoYardsTestCase):
    """The yard is read when the query runs, not when Python makes it."""

    def test_a_list_made_with_no_yard_is_filtered_when_it_runs(self):
        venues = Venue.objects.all()  # no yard is current
        with organisation_context(self.yard_b):
            self.assertEqual([v.name for v in venues.all()], ["B gallop"])
        with organisation_context(self.yard_a):
            self.assertEqual([v.name for v in venues.all()], ["A gallop"])

    def test_the_yard_of_the_run_counts_not_the_yard_of_the_build(self):
        with organisation_context(self.yard_a):
            venues = Venue.objects.all()
        with organisation_context(self.yard_b):
            self.assertEqual([v.name for v in venues], ["B gallop"])

    def test_a_list_inside_another_query_is_filtered(self):
        with organisation_context(self.yard_b):
            stables = Stable.objects.filter(location__in=Location.objects.all())
            self.assertEqual(stables.count(), 0)  # yard B's box is at yard A's field

    def test_a_form_field_made_at_import_offers_only_the_yard_s_rows(self):
        with organisation_context(self.yard_b):
            form = VenueChoiceForm()
            self.assertEqual(list(form.fields['venue'].queryset), [self.venue_b])
            self.assertFalse(VenueChoiceForm({'venue': self.venue_a.pk}).is_valid())
            self.assertTrue(VenueChoiceForm({'venue': self.venue_b.pk}).is_valid())

    def test_a_model_form_made_at_import_offers_only_the_yard_s_rows(self):
        with organisation_context(self.yard_b):
            form = StableForm()
            self.assertEqual(list(form.fields['location'].queryset), [self.location_b])
            data = {'label': "Box", 'position': 3}
            self.assertFalse(StableForm({**data, 'location': self.location_a.pk}).is_valid())
            self.assertTrue(StableForm({**data, 'location': self.location_b.pk}).is_valid())

    @override_settings(ROOT_URLCONF=__name__, ORGANISATION_SCOPE='strict')
    def test_a_streaming_response_s_body_is_made_in_the_request_s_yard(self):
        self.client.force_login(get_user_model().objects.create_user('ann', password='pw'))
        response = self.client.get('/streamed-venue-names/')
        self.assertEqual(b''.join(response.streaming_content), b"A gallop\n")


class NoCurrentOrganisationTests(TestCase):

    def setUp(self):
        # Each test starts with no place logged.
        patcher = patch.object(managers, '_logged_call_sites', set())
        patcher.start()
        self.addCleanup(patcher.stop)
        other = Organisation.objects.create(name="Yard B", slug="yard-b")
        Venue.objects.create(name="A gallop")
        with organisation_context(other):
            Venue.objects.create(name="B gallop")

    @override_settings(ORGANISATION_SCOPE='warn')
    def test_warn_returns_every_row_and_logs_the_place_once(self):
        with self.assertLogs('organisations.scope', 'WARNING') as logs:
            for _ in range(3):
                names = sorted(Venue.objects.values_list('name', flat=True))
        self.assertEqual(names, ["A gallop", "B gallop"])
        self.assertEqual(len(logs.records), 1)
        message = logs.records[0].getMessage()
        self.assertIn('training.Venue', message)
        self.assertIn('organisations/tests/test_managers.py:', message)

    @override_settings(ORGANISATION_SCOPE='warn')
    def test_the_place_is_the_caller_not_a_manager(self):
        # core/softdelete.py's manager is not the place: this test is.
        with self.assertLogs('organisations.scope', 'WARNING') as logs:
            list(ExtraCharge.objects.all())
        self.assertIn('organisations/tests/test_managers.py:', logs.records[0].getMessage())
        self.assertNotIn('softdelete', logs.records[0].getMessage())

    @override_settings(ORGANISATION_SCOPE='quiet')
    def test_quiet_returns_every_row_with_no_log(self):
        with self.assertNoLogs('organisations.scope', 'WARNING'):
            self.assertEqual(Venue.objects.count(), 2)

    @override_settings(ORGANISATION_SCOPE='strict')
    def test_strict_refuses_the_query_when_it_runs(self):
        venues = Venue.objects.all()  # making the list is not a query
        with self.assertRaises(OrganisationNotSet):
            list(venues)
        with organisation_context(Organisation.objects.default()):
            self.assertEqual(venues.count(), 1)
