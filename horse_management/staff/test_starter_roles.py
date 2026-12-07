"""Starter roles (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, section 7, phase R).

The tests run without migrations, so they call the migration's function
with the app registry.
"""

from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from core import sections
from core.features import FEATURES
from core.models import Role, UserRole

starter = import_module('staff.migrations.0002_starter_roles')
# S2: Staff hours and pay in the starter roles.
with_hours = import_module('staff.migrations.0004_starter_roles_staff_hours')


def _user_with(role, username):
    user = get_user_model().objects.create_user(username=username, password='pw')
    UserRole.objects.create(user=user, role=role)
    return user


class StarterRoleTests(TestCase):
    def setUp(self):
        starter.add_starter_roles(apps, None)
        with_hours.add_staff_hours(apps, None)

    def test_the_three_roles_are_added(self):
        names = set(Role.objects.values_list('name', flat=True))
        self.assertTrue({'Yard staff', 'Yard manager', 'Office'} <= names)

    def test_each_role_names_every_feature(self):
        # The maps are frozen in the migrations: a new feature needs a
        # migration that adds it to the starter roles (as 0004 does).
        keys = {feature['key'] for feature in FEATURES}
        for name, _description, _access in starter.STARTER_ROLES:
            access = Role.objects.get(name=name).access
            self.assertEqual(set(access) - keys, set(), name)
            self.assertEqual(keys - set(access), set(), name)

    def test_yard_staff_opens_on_the_yard_page(self):
        groom = _user_with(Role.objects.get(name='Yard staff'), 'groom')
        self.assertEqual(sections.home_section(groom).key, 'yard')
        levels = Role.objects.get(name='Yard staff').resolved_access()
        self.assertEqual(levels['health'], 'full')
        self.assertEqual(levels['horses'], 'view')
        self.assertEqual(levels['charge_requests'], 'full')
        self.assertEqual(levels['charges'], 'hidden')

    @override_settings(TRAINING_ENABLED=True)
    def test_yard_manager_opens_on_the_main_dashboard(self):
        manager = _user_with(Role.objects.get(name='Yard manager'), 'manager')
        self.assertIsNone(sections.home_section(manager))
        shown = {s.key for s in sections.SECTIONS.values() if sections.visible_to(manager, s)}
        self.assertEqual(shown, {'yard', 'manage', 'office'})
        levels = Role.objects.get(name='Yard manager').resolved_access()
        self.assertEqual(levels['staff'], 'view')
        self.assertEqual(levels['owners'], 'view')
        self.assertEqual(levels['charges'], 'hidden')

    def test_office_opens_on_the_office_page(self):
        office = _user_with(Role.objects.get(name='Office'), 'office')
        self.assertEqual(sections.home_section(office).key, 'office')
        levels = Role.objects.get(name='Office').resolved_access()
        for key in ('owners', 'invoices', 'charges', 'costs', 'finances', 'xero', 'staff', 'staff_hours'):
            self.assertEqual(levels[key], 'full', key)
        self.assertEqual(levels['charge_requests'], 'hidden')

    def test_a_role_that_exists_is_not_changed(self):
        Role.objects.filter(name__in=['Yard staff', 'Office']).delete()
        own = Role.objects.create(name='office', description='Our own', access={'invoices': 'view'})
        starter.add_starter_roles(apps, None)
        own.refresh_from_db()
        self.assertEqual(own.access, {'invoices': 'view'})
        self.assertEqual(own.description, 'Our own')
        self.assertFalse(Role.objects.filter(name='Office').exists())
        self.assertTrue(Role.objects.filter(name='Yard staff').exists())

    def test_running_twice_adds_nothing(self):
        count = Role.objects.count()
        starter.add_starter_roles(apps, None)
        self.assertEqual(Role.objects.count(), count)

    def test_staff_hours_only_for_an_unchanged_starter_role(self):
        changed = Role.objects.get(name='Office')
        changed.access = {key: level for key, level in changed.access.items() if key != 'staff_hours'}
        changed.access['xero'] = 'view'
        changed.save()
        with_hours.add_staff_hours(apps, None)
        changed.refresh_from_db()
        self.assertNotIn('staff_hours', changed.access)
        self.assertEqual(Role.objects.get(name='Yard manager').access['staff_hours'], 'hidden')

    def test_reverse_removes_only_unused_unchanged_roles(self):
        with_hours.remove_staff_hours(apps, None)
        self.assertNotIn('staff_hours', Role.objects.get(name='Office').access)
        _user_with(Role.objects.get(name='Office'), 'office')
        changed = Role.objects.get(name='Yard manager')
        changed.access = {**changed.access, 'charges': 'full'}
        changed.save()
        starter.remove_starter_roles(apps, None)
        self.assertEqual(
            set(Role.objects.filter(name__in=['Yard staff', 'Yard manager', 'Office']).values_list('name', flat=True)),
            {'Yard manager', 'Office'},
        )
