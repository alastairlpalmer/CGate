"""Roles on Membership: one role for each person in each yard (wave 2, step 4)."""

import importlib
import types

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import DEFAULT_DB_ALIAS
from django.test import TestCase, override_settings

from core import mfa
from core.features import ALL_FULL, DEFAULT_LEVELS
from core.models import Role, UserRole
from core.permissions import access_map, role_name_for
from core.roles_testutils import administrator_role, make_user_with_access, viewer_role
from organisations.context import organisation_context
from organisations.models import DEFAULT_ORGANISATION_ID, Membership, Organisation
from organisations.people import members
from organisations.roles import (
    remember_roles,
    role_in_yard,
    set_role,
    with_role,
    with_role_name,
)

User = get_user_model()


def role_in(yard, name, **access):
    with organisation_context(yard):
        return Role.objects.create(name=name, access=access)


class SetRoleTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user('ann', password='pw')
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')

    def test_the_role_goes_on_the_membership_and_the_copy(self):
        set_role(self.user, viewer_role())
        membership = Membership.objects.get(user=self.user, organisation_id=DEFAULT_ORGANISATION_ID)
        self.assertEqual(membership.role, viewer_role())
        self.assertEqual(UserRole.objects.get(user=self.user).role, viewer_role())

    def test_no_role_removes_both_and_keeps_the_membership(self):
        set_role(self.user, viewer_role())
        set_role(self.user, None)
        membership = Membership.objects.get(user=self.user, organisation_id=DEFAULT_ORGANISATION_ID)
        self.assertIsNone(membership.role)
        self.assertFalse(UserRole.objects.filter(user=self.user).exists())

    def test_a_role_in_another_yard_has_no_copy(self):
        groom = role_in(self.yard_b, 'Groom', horses='view')
        set_role(self.user, viewer_role())
        set_role(self.user, groom)
        self.assertEqual(role_in_yard(self.user, self.yard_b.pk), groom)
        self.assertEqual(role_in_yard(self.user, DEFAULT_ORGANISATION_ID), viewer_role())
        # The copy is the role in organisation 1 only.
        self.assertEqual(UserRole.objects.get(user=self.user).role, viewer_role())

    def test_a_role_of_another_yard_is_refused(self):
        groom = role_in(self.yard_b, 'Groom', horses='view')
        with self.assertRaises(ValueError):
            set_role(self.user, groom, organisation_id=DEFAULT_ORGANISATION_ID)
        membership = Membership.objects.get(user=self.user, organisation_id=DEFAULT_ORGANISATION_ID)
        membership.role = groom
        with self.assertRaises(ValueError):
            membership.save()

    def test_each_change_is_in_the_membership_history(self):
        set_role(self.user, viewer_role())
        set_role(self.user, administrator_role())
        membership = Membership.objects.get(user=self.user, organisation_id=DEFAULT_ORGANISATION_ID)
        self.assertEqual(
            [record.role_id for record in membership.history.order_by('history_date')],
            [None, viewer_role().pk, administrator_role().pk],
        )


class UserRoleCopyTests(TestCase):
    """A UserRole row written directly (a test, an older script) is copied
    onto the membership in the role's yard (organisations.signals)."""

    def setUp(self):
        self.user = User.objects.create_user('ann', password='pw')

    def test_a_saved_user_role_gives_the_role(self):
        UserRole.objects.create(user=self.user, role=viewer_role())
        self.assertEqual(role_in_yard(self.user, DEFAULT_ORGANISATION_ID), viewer_role())
        assignment = UserRole.objects.get(user=self.user)
        assignment.role = administrator_role()
        assignment.save()
        self.assertEqual(role_in_yard(self.user, DEFAULT_ORGANISATION_ID), administrator_role())

    def test_a_deleted_user_role_removes_the_role(self):
        UserRole.objects.create(user=self.user, role=viewer_role())
        UserRole.objects.filter(user=self.user).delete()
        self.assertIsNone(role_in_yard(self.user, DEFAULT_ORGANISATION_ID))
        self.assertTrue(Membership.objects.filter(user=self.user).exists())


class AccessInEachYardTests(TestCase):

    def setUp(self):
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        self.user = make_user_with_access('ann', horses='full')
        set_role(self.user, role_in(self.yard_b, 'Groom', horses='view'))

    def test_access_is_read_from_the_role_in_the_current_yard(self):
        with organisation_context(DEFAULT_ORGANISATION_ID):
            self.assertEqual(access_map(self.user)['horses'], 'full')
            self.assertEqual(role_name_for(self.user), 'test-role-ann')
        with organisation_context(self.yard_b):
            self.assertEqual(access_map(self.user)['horses'], 'view')
            self.assertEqual(role_name_for(self.user), 'Groom')

    def test_with_no_current_yard_it_is_organisation_1(self):
        self.assertEqual(access_map(self.user)['horses'], 'full')

    def test_a_person_with_no_membership_in_the_yard_sees_nothing(self):
        yard_c = Organisation.objects.create(name='Yard C', slug='yard-c')
        with organisation_context(yard_c):
            self.assertEqual(access_map(self.user), DEFAULT_LEVELS)
            self.assertEqual(role_name_for(self.user), 'No role')

    def test_an_administrator_in_one_yard_only(self):
        with organisation_context(self.yard_b):
            admin_b = Role.objects.create(name='Administrator', is_system=True)
        set_role(self.user, admin_b)
        with organisation_context(self.yard_b):
            self.assertTrue(mfa.is_administrator(self.user))
            self.assertEqual(access_map(self.user), ALL_FULL)
        with organisation_context(DEFAULT_ORGANISATION_ID):
            self.assertFalse(mfa.is_administrator(self.user))

    def test_a_new_role_is_read_at_once(self):
        self.assertEqual(access_map(self.user)['horses'], 'full')
        set_role(self.user, viewer_role())
        self.assertEqual(access_map(self.user)['horses'], 'view')


class SuperuserTests(TestCase):
    """Wave 2, decision 1: a superuser has access only through a role."""

    def setUp(self):
        self.root = User.objects.create_superuser('root', password='pw')

    def test_no_role_gives_no_access_and_no_administrator(self):
        self.assertEqual(access_map(self.root), DEFAULT_LEVELS)
        self.assertFalse(mfa.is_administrator(self.root))

    @override_settings(MFA_REQUIRED_FOR_ADMINS=True)
    def test_two_step_sign_in_is_still_needed(self):
        # A superuser reaches the Django admin, with or without a role.
        self.assertTrue(mfa.mfa_required(self.root))

    def test_a_superuser_counts_as_an_administrator_only_with_the_role(self):
        set_role(self.root, administrator_role())
        self.assertTrue(mfa.is_administrator(self.root))
        self.assertEqual(access_map(self.root), ALL_FULL)


class FirstAdministratorTests(TestCase):
    """createsuperuser in a new install: someone must give the roles."""

    def setUp(self):
        self.administrator = administrator_role()

    def test_the_first_superuser_becomes_the_administrator(self):
        root = User.objects.create_superuser('root', password='pw')
        self.assertEqual(role_in_yard(root), self.administrator)
        self.assertEqual(UserRole.objects.get(user=root).role, self.administrator)

    def test_a_yard_with_an_administrator_is_not_changed(self):
        boss = User.objects.create_user('boss', password='pw')
        set_role(boss, self.administrator)
        root = User.objects.create_superuser('root', password='pw')
        self.assertIsNone(role_in_yard(root))

    def test_an_inactive_administrator_does_not_count(self):
        gone = User.objects.create_user('gone', password='pw', is_active=False)
        set_role(gone, self.administrator)
        root = User.objects.create_superuser('root', password='pw')
        self.assertEqual(role_in_yard(root), self.administrator)

    def test_a_person_who_is_not_a_superuser_gets_nothing(self):
        ann = User.objects.create_user('ann', password='pw')
        self.assertIsNone(role_in_yard(ann))


class FindPeopleByRoleTests(TestCase):

    def setUp(self):
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        self.ann = User.objects.create_user('ann', password='pw')
        self.bob = User.objects.create_user('bob', password='pw')
        set_role(self.ann, administrator_role())
        set_role(self.bob, viewer_role())
        with organisation_context(self.yard_b):
            admin_b = Role.objects.create(name='Administrator', is_system=True)
        set_role(self.bob, admin_b)

    def test_with_role_reads_the_role_in_the_current_yard(self):
        with organisation_context(DEFAULT_ORGANISATION_ID):
            self.assertEqual(list(with_role(members(), is_system=True)), [self.ann])
        with organisation_context(self.yard_b):
            self.assertEqual(list(with_role(members(), is_system=True)), [self.bob])

    def test_with_role_name(self):
        with organisation_context(DEFAULT_ORGANISATION_ID):
            names = dict(with_role_name(members()).values_list('username', 'yard_role_name'))
        self.assertEqual(names, {'ann': 'Administrator', 'bob': 'Viewer'})

    def test_remember_roles_asks_once(self):
        people = list(User.objects.filter(username__in=['ann', 'bob']).order_by('username'))
        with self.assertNumQueries(1):
            remember_roles(people, DEFAULT_ORGANISATION_ID)
        with self.assertNumQueries(0), organisation_context(DEFAULT_ORGANISATION_ID):
            self.assertEqual([role_name_for(person) for person in people], ['Administrator', 'Viewer'])


class MigrationTests(TestCase):
    """organisations 0004: the roles of today move onto the memberships."""

    def migrate(self):
        module = importlib.import_module('organisations.migrations.0004_role_in_each_yard')
        editor = types.SimpleNamespace(connection=types.SimpleNamespace(alias=DEFAULT_DB_ALIAS))
        module.copy_roles(apps, editor)

    def setUp(self):
        self.admin_role = administrator_role()
        self.viewer = viewer_role()

    def test_each_user_role_is_copied(self):
        ann = User.objects.create_user('ann', password='pw')
        UserRole.objects.create(user=ann, role=self.viewer)
        Membership.objects.filter(user=ann).update(role=None)  # as before the step
        self.migrate()
        self.assertEqual(role_in_yard(ann, DEFAULT_ORGANISATION_ID), self.viewer)

    def test_a_superuser_with_no_role_becomes_an_administrator(self):
        boss = User.objects.create_user('boss', password='pw')
        UserRole.objects.create(user=boss, role=self.admin_role)
        root = User.objects.create_superuser('root', password='pw')
        self.migrate()
        self.assertEqual(role_in_yard(root, DEFAULT_ORGANISATION_ID), self.admin_role)
        self.assertEqual(UserRole.objects.get(user=root).role, self.admin_role)

    def test_a_superuser_keeps_their_role_when_the_yard_has_an_administrator(self):
        boss = User.objects.create_user('boss', password='pw')
        UserRole.objects.create(user=boss, role=self.admin_role)
        root = User.objects.create_superuser('root', password='pw')
        UserRole.objects.create(user=root, role=self.viewer)
        self.migrate()
        self.assertEqual(role_in_yard(root, DEFAULT_ORGANISATION_ID), self.viewer)

    def test_with_no_administrator_each_active_superuser_becomes_one(self):
        root = User.objects.create_superuser('root', password='pw')
        # As before step 4 (createsuperuser now gives the first one the role).
        UserRole.objects.update_or_create(user=root, defaults={'role': self.viewer})
        gone = User.objects.create_superuser('gone', password='pw', is_active=False)
        UserRole.objects.update_or_create(user=gone, defaults={'role': self.viewer})
        self.migrate()
        self.assertEqual(role_in_yard(root, DEFAULT_ORGANISATION_ID), self.admin_role)
        self.assertEqual(role_in_yard(gone, DEFAULT_ORGANISATION_ID), self.viewer)

    def test_running_it_again_changes_nothing(self):
        root = User.objects.create_superuser('root', password='pw')
        self.migrate()
        self.migrate()
        self.assertEqual(UserRole.objects.filter(user=root).count(), 1)
        self.assertEqual(Membership.objects.filter(user=root).count(), 1)
