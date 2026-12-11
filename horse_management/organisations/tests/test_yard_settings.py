"""One row of settings for each yard (organisations/yard_settings.py)."""

from django.db import IntegrityError, transaction
from django.test import TestCase

from core.models import BusinessSettings
from organisations import registry
from organisations.context import organisation_context
from organisations.models import DEFAULT_ORGANISATION_ID, Organisation
from organisations.yard_settings import OneRowForEachYard
from training.models import TrainingSettings
from xero_integration.models import XeroConnection


class OneRowForEachYardTests(TestCase):

    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name="Yard B", slug="yard-b")

    def test_each_yard_has_its_own_business_settings(self):
        with organisation_context(self.yard_a):
            row = BusinessSettings.get_settings()
            row.business_name = "Hill Farm"
            row.save()
        with organisation_context(self.yard_b):
            row = BusinessSettings.get_settings()
            self.assertEqual(row.organisation_id, self.yard_b.pk)
            self.assertEqual(row.business_name, "Horse Livery")  # the default
            row.business_name = "Vale Stud"
            row.save()
        with organisation_context(self.yard_a):
            self.assertEqual(BusinessSettings.get_settings().business_name, "Hill Farm")
        self.assertEqual(BusinessSettings._base_manager.count(), 2)

    def test_a_new_copy_replaces_the_yard_s_row(self):
        # As the id 1 did for the one yard (the training tests save a copy).
        with organisation_context(self.yard_a):
            TrainingSettings(no_work_days=4).save()
        with organisation_context(self.yard_b):
            first = TrainingSettings(no_work_days=6)
            first.save()
            TrainingSettings(no_work_days=7).save()
            self.assertEqual(TrainingSettings.objects.get().pk, first.pk)
            self.assertEqual(TrainingSettings.load().no_work_days, 7)
        with organisation_context(self.yard_a):
            self.assertEqual(TrainingSettings.load().no_work_days, 4)

    def test_the_database_refuses_a_second_row_for_a_yard(self):
        BusinessSettings.get_settings()
        with self.assertRaises(IntegrityError), transaction.atomic():
            # bulk_create skips save(): only the database rule is left.
            BusinessSettings.objects.bulk_create([BusinessSettings(organisation_id=DEFAULT_ORGANISATION_ID)])

    def test_with_no_current_yard_it_is_organisation_1_s_row(self):
        with organisation_context(self.yard_b):
            BusinessSettings.get_settings()
        self.assertEqual(BusinessSettings.get_settings().organisation_id, DEFAULT_ORGANISATION_ID)

    def test_the_xero_connection_is_for_each_yard(self):
        with organisation_context(self.yard_a):
            XeroConnection.get_connection()
        with organisation_context(self.yard_b):
            connection = XeroConnection.get_connection()
        self.assertEqual(connection.organisation_id, self.yard_b.pk)
        self.assertEqual(XeroConnection._base_manager.count(), 2)

    def test_training_settings_load_never_writes(self):
        with organisation_context(self.yard_b):
            settings_row = TrainingSettings.load()
            self.assertIsNone(settings_row.pk)
            self.assertEqual(settings_row.organisation_id, self.yard_b.pk)
            settings_row.no_work_days = 5
            settings_row.save()
        with organisation_context(self.yard_a):
            self.assertEqual(TrainingSettings.load().no_work_days, 3)  # the default
        with organisation_context(self.yard_b):
            self.assertEqual(TrainingSettings.load().no_work_days, 5)

    def test_every_yard_settings_model_keeps_one_row_for_each_yard(self):
        for model in registry.project_models():
            if registry.group_of(model) != registry.YARD_SETTINGS or getattr(model, 'instance_type', None):
                continue
            with self.subTest(model=model._meta.label):
                if model._meta.label == 'core.SiteSettings':
                    continue  # one row for each site of a yard: unique rules, wave 2
                self.assertTrue(issubclass(model, OneRowForEachYard))
                self.assertIn(
                    ('organisation',),
                    [tuple(c.fields) for c in model._meta.constraints if hasattr(c, 'fields')],
                )
