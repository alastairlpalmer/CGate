"""The organisation key on yard models (organisations/fields.py), wave 0."""

from django import forms
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from core.models import AuditEvent, BusinessSettings, Role
from organisations.context import organisation_context
from organisations.models import DEFAULT_ORGANISATION_ID, Organisation
from training.models import Venue


class VenueForm(forms.ModelForm):
    class Meta:
        model = Venue
        fields = '__all__'


class OrganisationKeyTests(TestCase):

    def setUp(self):
        self.other = Organisation.objects.create(name="Other yard", slug="other-yard")

    def test_a_row_made_with_no_current_organisation_is_organisation_1s(self):
        venue = Venue.objects.create(name="Gallops")
        self.assertEqual(venue.organisation_id, DEFAULT_ORGANISATION_ID)

    def test_a_row_made_in_a_request_is_the_current_organisation_s(self):
        with organisation_context(self.other):
            venue = Venue.objects.create(name="Gallops")
        self.assertEqual(Venue.objects.get(pk=venue.pk).organisation_id, self.other.pk)

    def test_the_value_comes_from_when_the_row_is_made(self):
        with organisation_context(self.other):
            venue = Venue(name="Gallops")
        venue.save()
        self.assertEqual(venue.organisation_id, self.other.pk)

    def test_the_database_fills_in_organisation_1(self):
        # The old code, which runs while the release migrates, inserts rows
        # without the column.
        fields = [f for f in Venue._meta.concrete_fields if f.name not in ('id', 'organisation')]
        Venue._base_manager._insert([Venue(name="Gallops")], fields=fields)
        self.assertEqual(Venue.objects.get(name="Gallops").organisation_id, DEFAULT_ORGANISATION_ID)

    def test_a_required_key_is_not_empty(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Venue.objects.create(name="Gallops", organisation=None)

    def test_a_platform_row_can_have_no_yard(self):
        event = AuditEvent.objects.create(action='signed_in', organisation=None)
        self.assertIsNone(AuditEvent.objects.get(pk=event.pk).organisation_id)

    def test_a_form_does_not_take_the_key(self):
        self.assertNotIn('organisation', VenueForm().fields)
        form = VenueForm(data={
            'name': "Gallops", 'surface': Venue.Surface.OTHER, 'position': 0,
            'is_active': True, 'organisation': self.other.pk,
        })
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().organisation_id, DEFAULT_ORGANISATION_ID)

    def test_a_yard_with_rows_is_not_deleted(self):
        with organisation_context(self.other):
            Venue.objects.create(name="Gallops")
        with self.assertRaises(ProtectedError):
            self.other.delete()

    def test_the_settings_row_is_organisation_1s(self):
        self.assertEqual(BusinessSettings.get_settings().organisation_id, DEFAULT_ORGANISATION_ID)

    def test_history_rows_copy_the_key(self):
        with organisation_context(self.other):
            role = Role.objects.create(name="Head groom")
        self.assertEqual(role.history.get().organisation_id, self.other.pk)
