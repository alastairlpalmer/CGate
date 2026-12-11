"""Each model is in a group, and each yard model has its organisation key.

Multi-tenancy wave 0 (docs/MULTI_TENANCY_PLAN.md, section 7.6). If a test
here fails for a model you added: put the model in a group in
organisations/registry.py (the groups are in docs/MULTI_TENANCY_MODELS.md).
A yard model needs the key from the day it is made:

    from organisations.fields import organisation_key

    class NewThing(models.Model):
        organisation = organisation_key()
"""

from unittest.mock import patch

from django.apps import apps
from django.core.exceptions import FieldDoesNotExist
from django.db import models
from django.test import SimpleTestCase

from organisations import registry
from organisations.managers import OrgScopedManagerMixin
from organisations.models import Organisation


def key_field(model):
    """The model's ``organisation`` field, or None."""
    try:
        return model._meta.get_field(registry.KEY_FIELD)
    except FieldDoesNotExist:
        return None


class ModelGroupTests(SimpleTestCase):

    def test_every_model_is_in_a_group(self):
        missing = sorted({
            registry.label(registry.source_model(model))
            for model in registry.project_models()
            if registry.group_of(model) is None
        })
        self.assertEqual(
            missing, [],
            "Put each of these models in a group in organisations/registry.py "
            "(see docs/MULTI_TENANCY_MODELS.md).",
        )

    def test_every_listed_model_exists(self):
        unknown = []
        for name in registry.all_model_groups():
            app_label, model_name = name.split('.')
            try:
                apps.get_model(app_label, model_name)
            except LookupError:
                unknown.append(name)
        self.assertEqual(unknown, [], "Take these names out of organisations/registry.py.")

    def test_every_group_is_known(self):
        self.assertEqual(set(registry.all_model_groups().values()) - set(registry.GROUPS), set())

    def test_an_app_keeps_the_list_for_its_own_models(self):
        # C-vet keeps its list in cvet/apps.py (its tripwire test: no code
        # outside cvet names the clinical models).
        from_apps = registry.app_model_groups()
        self.assertEqual(from_apps['cvet.Practice'], registry.PRACTICE)
        self.assertEqual(from_apps['cvet.PracticeYardLink'], registry.YARD_DATA)
        self.assertFalse(any(name.startswith('cvet.') for name in registry.MODEL_GROUPS))

    def test_a_model_in_both_lists_is_an_error(self):
        with patch.dict(registry.MODEL_GROUPS, {'cvet.Practice': registry.PRACTICE}):
            with self.assertRaises(ValueError):
                registry.all_model_groups()

    def test_history_tables_follow_their_model(self):
        horse = apps.get_model('core', 'Horse')
        self.assertEqual(registry.group_of(horse.history.model), registry.YARD_DATA)
        self.assertEqual(registry.group_of(Organisation.history.model), registry.TENANCY)

    def test_only_project_apps_are_checked(self):
        app_labels = {model._meta.app_label for model in registry.project_models()}
        self.assertIn('core', app_labels)
        self.assertIn('organisations', app_labels)
        self.assertNotIn('auth', app_labels)
        self.assertNotIn('axes', app_labels)


class OrganisationKeyTests(SimpleTestCase):
    """Each yard model has the key, made by organisations.fields.organisation_key."""

    def test_yard_models_have_the_key(self):
        problems = []
        for model in registry.project_models():
            if getattr(model, 'instance_type', None):
                continue  # a history table copies the key of its model
            name = registry.label(model)
            group = registry.group_of(model)
            if group not in registry.KEY_GROUPS:
                continue
            field = key_field(model)
            if field is None:
                problems.append(f"{name}: no '{registry.KEY_FIELD}' key")
                continue
            if not isinstance(field, models.ForeignKey) or field.related_model is not Organisation:
                problems.append(f"{name}: '{registry.KEY_FIELD}' is not a key to Organisation")
                continue
            if field.remote_field.on_delete is not models.PROTECT:
                problems.append(f"{name}: the key must be on_delete=PROTECT")
            if field.editable:
                # A form must never take the yard from what a person sends.
                problems.append(f"{name}: the key must be editable=False")
            needs_value = group in registry.REQUIRED_KEY_GROUPS
            if needs_value and field.null:
                problems.append(f"{name}: the key must not be empty (null=False)")
            if not needs_value and not field.null:
                problems.append(f"{name}: the key must be able to be empty (null=True)")
        self.assertEqual(problems, [])

    def test_yard_models_use_the_yard_manager(self):
        # Every manager, not only objects: all_objects too (soft delete,
        # voided payments). organisations/managers.py.
        problems = [
            f"{registry.label(model)}.{manager.name}"
            for model in registry.project_models()
            if not getattr(model, 'instance_type', None)
            and registry.group_of(model) in registry.REQUIRED_KEY_GROUPS
            for manager in model._meta.managers
            if not isinstance(manager, OrgScopedManagerMixin)
        ]
        self.assertEqual(problems, [], "Use OrgScopedManager (organisations/managers.py) for these.")

    def test_only_models_with_the_key_use_the_yard_manager(self):
        wrong = sorted(
            registry.label(model)
            for model in registry.project_models()
            if not getattr(model, 'instance_type', None)
            and key_field(model) is None
            and any(isinstance(m, OrgScopedManagerMixin) for m in model._meta.managers)
        )
        self.assertEqual(wrong, [])

    def test_models_with_no_yard_have_no_key(self):
        # A person's or the platform's row that had the key would be hidden
        # from every yard but one.
        no_key_groups = {registry.PRACTICE, registry.PERSON, registry.REPLACED, registry.PLATFORM}
        wrong = sorted(
            registry.label(model)
            for model in registry.project_models()
            if not getattr(model, 'instance_type', None)
            and registry.group_of(model) in no_key_groups
            and key_field(model) is not None
        )
        self.assertEqual(wrong, [])
