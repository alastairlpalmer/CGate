"""The save guard (organisations/guards.py)."""

from django.db import transaction
from django.db.models.signals import pre_save
from django.test import TestCase

from core.models import Horse, HorsePhoto, Location, Stable
from organisations import registry
from organisations.context import organisation_context
from organisations.guards import OrganisationMismatch
from organisations.managers import is_scoped
from organisations.models import Organisation
from owner_updates.models import OwnerUpdate


class SaveGuardTests(TestCase):

    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name="Yard B", slug="yard-b")
        with organisation_context(self.yard_a):
            self.field_a = Location.objects.create(name="A field", site="A")
        with organisation_context(self.yard_b):
            self.field_b = Location.objects.create(name="B field", site="B")

    def test_a_row_is_saved_in_its_own_yard(self):
        with organisation_context(self.yard_b):
            self.field_b.name = "B paddock"
            self.field_b.save()
        self.field_b.refresh_from_db()
        self.assertEqual(self.field_b.name, "B paddock")

    def test_another_yard_s_row_is_not_saved(self):
        with organisation_context(self.yard_a):
            self.field_b.name = "Taken"
            with self.assertRaises(OrganisationMismatch):
                self.field_b.save()
        self.field_b.refresh_from_db()
        self.assertEqual(self.field_b.name, "B field")

    def test_with_no_current_yard_the_row_s_yard_is_not_checked(self):
        # A Celery task or a command, until wave 2 sets the yard for each.
        self.field_b.name = "B paddock"
        self.field_b.save()

    def test_a_link_to_another_yard_s_row_is_refused(self):
        with organisation_context(self.yard_b), self.assertRaises(OrganisationMismatch):
            Stable.objects.create(location=self.field_a, label="Box", position=1)
        # Also with no current yard.
        stable = Stable(location=self.field_a, label="Box", position=1,
                        organisation=self.yard_b)
        with self.assertRaises(OrganisationMismatch):
            stable.save()
        self.assertFalse(Stable._base_manager.exists())

    def test_a_link_inside_the_yard_is_saved(self):
        with organisation_context(self.yard_b):
            Stable.objects.create(location=self.field_b, label="Box", position=1)
            self.assertEqual(Stable.objects.count(), 1)

    def test_a_many_to_many_link_to_another_yard_s_row_is_refused(self):
        with organisation_context(self.yard_a):
            update = OwnerUpdate.objects.create(horse=Horse.objects.create(name="Comet"))
        with organisation_context(self.yard_b):
            photo = HorsePhoto.objects.create(
                horse=Horse.objects.create(name="Dash"), image='photos/dash.jpg',
                thumb='photos/dash-thumb.jpg')  # no file: no thumbnail to make
        # Each add runs in its own transaction, as in a request.
        with self.assertRaises(OrganisationMismatch), transaction.atomic():
            update.photos.add(photo)
        with self.assertRaises(OrganisationMismatch), transaction.atomic():
            photo.owner_updates.add(update)
        self.assertFalse(update.photos.through.objects.exists())

    def test_every_yard_model_has_the_guard(self):
        # The dispatch_uid of each receiver is the first part of its key.
        uids = {key[0] for key, *_ in pre_save.receivers}
        for model in registry.project_models():
            if getattr(model, 'instance_type', None):
                continue  # a history table copies a row that was checked
            with self.subTest(model=model._meta.label):
                uid = f'organisations_check_save_{model._meta.label_lower}'
                self.assertEqual(uid in uids, is_scoped(model))
