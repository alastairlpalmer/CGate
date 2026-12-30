"""Starter roles (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, section 7, phase R).

The tests run without migrations, so they call the migration's function
with the app registry.
"""

from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from core import sections
from core.features import FEATURES
from core.models import Role, UserRole

starter = import_module('staff.migrations.0002_starter_roles')
# S2: Staff hours and pay in the starter roles.
with_hours = import_module('staff.migrations.0004_starter_roles_staff_hours')
# Yard staff add notes and photos to a horse.
with_notes = import_module('staff.migrations.0013_staff_add_horse_notes')
# The section pages went (docs/SECTION_DASHBOARDS_PLAN.md 11, C9).
role_text = import_module('staff.migrations.0009_starter_role_text')


def _user_with(role, username):
    user = get_user_model().objects.create_user(username=username, password='pw')
    UserRole.objects.create(user=user, role=role)
    return user


class StarterRoleTests(TestCase):
    def setUp(self):
        starter.add_starter_roles(apps, None)
        with_hours.add_staff_hours(apps, None)
        with_notes.add_horse_notes(apps, None)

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

    def test_yard_staff_opens_on_the_dashboard(self):
        # docs/SECTION_DASHBOARDS_PLAN.md 11: Yard opens Horses; no Office group.
        groom = _user_with(Role.objects.get(name='Yard staff'), 'groom')
        self.assertEqual(sections.home_url(groom), reverse('dashboard'))
        self.assertEqual(sections.first_url(groom, 'yard'), reverse('horse_list'))
        self.assertEqual(sections.first_url(groom, 'office'), '')
        self.assertEqual(sections.first_url(groom, 'manage'), '')
        levels = Role.objects.get(name='Yard staff').resolved_access()
        self.assertEqual(levels['health'], 'full')
        self.assertEqual(levels['horses'], 'view')
        self.assertEqual(levels['charge_requests'], 'full')
        self.assertEqual(levels['charges'], 'hidden')
        self.assertEqual(levels['horse_notes'], 'full')

    @override_settings(TRAINING_ENABLED=True)
    def test_yard_manager_opens_on_the_dashboard(self):
        manager = _user_with(Role.objects.get(name='Yard manager'), 'manager')
        self.assertEqual(sections.home_url(manager), reverse('dashboard'))
        shown = {s.key for s in sections.SECTIONS.values() if sections.visible_to(manager, s)}
        self.assertEqual(shown, {'yard', 'manage', 'office'})
        self.assertEqual(sections.first_url(manager, 'manage'), reverse('training_home'))
        self.assertEqual(sections.first_url(manager, 'office'), reverse('owner_list'))
        levels = Role.objects.get(name='Yard manager').resolved_access()
        self.assertEqual(levels['staff'], 'view')
        self.assertEqual(levels['owners'], 'view')
        self.assertEqual(levels['charges'], 'hidden')

    def test_office_opens_on_the_dashboard(self):
        office = _user_with(Role.objects.get(name='Office'), 'office')
        self.assertEqual(sections.home_url(office), reverse('dashboard'))
        self.assertEqual(sections.first_url(office, 'office'), reverse('owner_list'))
        self.assertEqual(sections.first_url(office, 'yard'), '')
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

    def test_the_text_names_no_section_page(self):
        # The test database starts with the roles of the migrations; these
        # are added again here with the text of 0002.
        Role.objects.filter(name__in=['Yard staff', 'Office']).delete()
        starter.add_starter_roles(apps, None)
        self.assertIn('Opens on the Yard page', Role.objects.get(name='Yard staff').description)
        role_text.forwards(apps, None)
        for name in ('Yard staff', 'Yard manager', 'Office'):
            with self.subTest(role=name):
                self.assertNotIn('Opens on', Role.objects.get(name=name).description)
        role_text.backwards(apps, None)
        self.assertIn('Opens on the Office page', Role.objects.get(name='Office').description)

    def test_a_text_the_yard_changed_stays(self):
        Role.objects.filter(name='Office').update(description='Our office. Opens on the Office page.')
        role_text.forwards(apps, None)
        self.assertEqual(Role.objects.get(name='Office').description, 'Our office. Opens on the Office page.')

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

    def test_horse_notes_for_the_staff_roles_that_see_horses(self):
        def role(name, **access):
            Role.objects.filter(name=name).delete()
            return Role.objects.create(name=name, access=access)

        own = role('Stable Staff ', horses='view')
        chosen = role('Yard staff', horses='view', horse_notes='hidden')
        manager = role('Yard manager', horses='view')
        other = role('Riders', horses='view')
        with_notes.add_horse_notes(apps, None)
        levels = {}
        for each in (own, chosen, manager, other):
            each.refresh_from_db()
            levels[each.name.strip()] = each.access.get('horse_notes')
        self.assertEqual(levels, {'Stable Staff': 'full', 'Yard staff': 'hidden', 'Yard manager': None, 'Riders': None})
        no_horses = role('yard staff', health='full')
        with_notes.add_horse_notes(apps, None)
        no_horses.refresh_from_db()
        self.assertNotIn('horse_notes', no_horses.access)
        with_notes.remove_horse_notes(apps, None)
        own.refresh_from_db()
        self.assertEqual(own.access, {'horses': 'view'})

    def test_reverse_removes_only_unused_unchanged_roles(self):
        with_notes.remove_horse_notes(apps, None)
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
