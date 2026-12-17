"""Unique rules inside one yard (wave 2, step 1).

A unique rule of a yard model must not reach across yards: if it does,
yard B cannot use a value that yard A has (a lot called "1st lot", the
invoice number INV-0001), and the refusal tells yard B that the value is
in use somewhere.
"""

import datetime

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, models, transaction
from django.test import TestCase
from django.urls import get_resolver

from core.models import Owner, Role
from invoicing.models import Invoice
from organisations import registry
from organisations.context import organisation_context
from organisations.forms import UniqueInYardFormMixin, unique_in_yard_rules
from organisations.managers import is_scoped
from organisations.models import Organisation
from training.forms import VenueForm
from training.models import Venue

# Unique for the whole install on purpose. Each value is random, or names
# one person, or is found before the code knows the yard.
INSTALL_WIDE = {
    ('core.Horse', ('uid',)): 'a random id, kept when a horse moves to another yard',
    ('invoicing.Payment', ('form_token',)): 'a random token that stops a form being sent twice',
    ('owner_updates.OwnerLink', ('key',)): "the random key in an owner's link, which finds the yard",
    ('messaging.ChatLink', ('platform', 'external_id')): 'one messaging account is one person',
    ('messaging.ChatLink', ('platform', 'user')): 'one person has one account on each platform',
    ('messaging.LinkCode', ('code_hash',)): 'a code is found before the yard is known',
    ('billing.ChargeRequest', ('record_type', 'record_id')): 'the record is one row, in one yard',
    # A login linked to one record. A person who is staff, a rider, a
    # provider or an owner in 2 yards cannot be linked in both yet.
    ('training.Rider', ('user',)): 'one login is one rider (not yet one in each yard)',
    ('staff.StaffMember', ('user',)): 'one login is one member of staff (not yet one in each yard)',
    ('billing.ServiceProvider', ('user',)): 'one login is one provider (not yet one in each yard)',
    ('core.Owner', ('user',)): 'one login is one owner (not yet one in each yard)',
}


def _unique_rules(model):
    """(field names) of each unique rule of ``model``."""
    rules = [
        (field.name,) for field in model._meta.concrete_fields
        if field.unique and not field.primary_key and not field.one_to_one
    ]
    # A one-to-one link to a login is a unique rule too: a row made for
    # each person (core.DashboardPreference, before) then exists in one
    # yard only, and the person's second yard fails.
    rules += [
        (field.name,) for field in model._meta.concrete_fields
        if field.one_to_one and field.related_model is get_user_model()
    ]
    rules += [tuple(together) for together in model._meta.unique_together]
    rules += [
        tuple(constraint.fields) for constraint in model._meta.constraints
        if isinstance(constraint, models.UniqueConstraint) and constraint.fields
        and constraint.condition != NO_YARD
    ]
    return rules


# A rule for the rows with no yard only (core.ScheduledRun: the runs of an
# install-wide task) does not reach into any yard.
NO_YARD = models.Q(**{f'{registry.KEY_FIELD}__isnull': True})


def _inside_one_yard(model, names):
    """True when the rule has the yard, or a link to a row of a yard model."""
    for name in names:
        if name == registry.KEY_FIELD:
            return True
        field = model._meta.get_field(name)
        if field.is_relation and is_scoped(field.related_model):
            return True
    return False


class EveryUniqueRuleIsInsideOneYardTests(TestCase):

    def test_each_unique_rule_of_a_yard_model_has_the_yard(self):
        found = []
        for model in registry.project_models():
            if getattr(model, 'instance_type', None) or model._meta.proxy:
                continue
            if registry.group_of(model) not in registry.KEY_GROUPS:
                continue
            for names in _unique_rules(model):
                key = (model._meta.label, names)
                if key in INSTALL_WIDE or _inside_one_yard(model, names):
                    continue
                found.append(f'{model._meta.label} {names}')
        self.assertEqual(
            found, [],
            'Make each rule unique inside one yard (organisations.fields.unique_in_yard), '
            'or add it to INSTALL_WIDE with the reason.',
        )

    def test_the_install_wide_list_has_no_old_rule(self):
        for (label, names) in INSTALL_WIDE:
            model = next(m for m in registry.project_models() if m._meta.label == label)
            self.assertIn(names, _unique_rules(model), f'{label} {names} is not a unique rule now')

    def test_each_form_with_a_rule_of_one_yard_checks_it(self):
        from django import forms

        _ = get_resolver().url_patterns  # import each app's views, and so its forms
        missing = []
        stack = list(forms.ModelForm.__subclasses__())
        seen = set()
        while stack:
            form = stack.pop()
            if form in seen:
                continue
            seen.add(form)
            stack.extend(form.__subclasses__())
            model = getattr(getattr(form, '_meta', None), 'model', None)
            app = apps.get_containing_app_config(form.__module__)
            parts = form.__module__.split('.')
            in_a_test = any(part == 'tests' or part.startswith('test') for part in parts)
            if model is None or app is None or not registry.is_project_app(app) or in_a_test:
                continue
            fields = set(form.base_fields)
            for names in unique_in_yard_rules(model):
                if set(names) <= fields and not issubclass(form, UniqueInYardFormMixin):
                    missing.append(f'{form.__module__}.{form.__name__} {names}')
        self.assertEqual(missing, [], 'Add organisations.forms.UniqueInYardFormMixin to these forms.')


class TwoYardsTests(TestCase):

    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')

    def test_two_yards_can_use_the_same_name(self):
        for yard in (self.yard_a, self.yard_b):
            with organisation_context(yard):
                Venue.objects.create(name='Gallop')
                Role.objects.create(name='Groom')
        self.assertEqual(Venue._base_manager.filter(name='Gallop').count(), 2)

    def test_one_yard_cannot_use_a_name_twice(self):
        with organisation_context(self.yard_b):
            Venue.objects.create(name='Gallop')
            with self.assertRaises(IntegrityError), transaction.atomic():
                Venue.objects.bulk_create([Venue(name='Gallop')])

    def test_the_form_says_the_name_is_in_use_in_this_yard_only(self):
        with organisation_context(self.yard_a):
            Venue.objects.create(name='Gallop')
        with organisation_context(self.yard_b):
            data = {'name': 'Gallop', 'surface': 'other', 'position': 0}
            form = VenueForm(data=data)
            self.assertTrue(form.is_valid(), form.errors)
            form.save()
            again = VenueForm(data=data)
            self.assertFalse(again.is_valid())
            self.assertEqual(again.errors['name'], ['Venue with this Name already exists.'])
            # The row's own name is not "in use".
            edit = VenueForm(data={**data, 'position': 1}, instance=Venue.objects.get())
            self.assertTrue(edit.is_valid(), edit.errors)

    def test_two_yards_can_each_have_invoice_number_1(self):
        for yard in (self.yard_a, self.yard_b):
            with organisation_context(yard):
                Invoice.objects.create(
                    owner=Owner.objects.create(name='Jo Smith'), invoice_number='INV-0001',
                    period_start=datetime.date(2026, 11, 1), period_end=datetime.date(2026, 11, 30),
                )
        self.assertEqual(Invoice._base_manager.filter(invoice_number='INV-0001').count(), 2)
