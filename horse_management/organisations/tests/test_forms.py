"""Every form's list of yard rows is for the current yard.

The wave 1 work list (docs/MULTI_TENANCY_MODELS.md, section 5) had 55
places where Python makes a form's list of yard rows when it imports the
module. The yard manager reads the yard when the query runs
(organisations/managers.py), so each list is for the yard of the request
that shows the form. This test checks each such list in every form of the
project, and fails for a list that does not use the yard manager.
"""

import copy

from django import forms
from django.apps import apps
from django.core.exceptions import EmptyResultSet
from django.test import SimpleTestCase
from django.urls import get_resolver

from organisations import registry
from organisations.context import organisation_context
from organisations.managers import is_scoped

# Not a real organisation: the SQL is made, never run.
SOME_YARD = 987654


def _subclasses(cls):
    for subclass in cls.__subclasses__():
        yield subclass
        yield from _subclasses(subclass)


def project_forms():
    """Every form class of the project's apps, after every view is imported."""
    _ = get_resolver().url_patterns  # imports each view, and so each form
    names = {config.name for config in apps.get_app_configs() if registry.is_project_app(config)}
    return {
        form for form in _subclasses(forms.BaseForm)
        if form.__module__.split('.')[0] in names
    }


class FormListTests(SimpleTestCase):

    def test_each_list_of_yard_rows_is_for_the_current_yard(self):
        checked = 0
        for form in sorted(project_forms(), key=lambda f: f'{f.__module__}.{f.__qualname__}'):
            for name, field in form.base_fields.items():
                queryset = getattr(field, 'queryset', None)
                if queryset is None or registry.group_of(queryset.model) not in registry.KEY_GROUPS:
                    continue
                with self.subTest(form=f'{form.__module__}.{form.__qualname__}', field=name):
                    self.assertTrue(
                        is_scoped(queryset.model),
                        f'{queryset.model._meta.label} has no yard manager')
                    with organisation_context(SOME_YARD):
                        # A form copies its fields for each use (BaseForm.__init__).
                        try:
                            sql, params = copy.deepcopy(field).queryset.query.sql_with_params()
                        except EmptyResultSet:
                            continue  # .none(): the form's __init__ sets the list
                    self.assertIn('organisation_id', sql)
                    self.assertIn(SOME_YARD, params)
                    checked += 1
        # The forms of the work list, and more: the test is not empty.
        self.assertGreater(checked, 60)
