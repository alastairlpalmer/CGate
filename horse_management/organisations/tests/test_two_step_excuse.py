"""An excuse from two-step sign-in is for one yard: each yard decides for
its own Administrators (core/mfa.py, Membership.two_step_excused)."""

import importlib
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from core import mfa
from core.models import AuditEvent, MFAExemption
from core.roles_testutils import administrator_role, assign_role, make_admin, viewer_role
from organisations.context import organisation_context
from organisations.middleware import SESSION_KEY
from organisations.models import Membership, Organisation
from organisations.roles import remove_from_yard, set_role
from organisations.tests.test_choose_yard import administrator_of

User = get_user_model()


@override_settings(MFA_REQUIRED_FOR_ADMINS=True)
class ExcuseForOneYardTests(TestCase):

    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        self.ann = make_admin('ann', email='ann@example.com')
        self.client_a = self.administrator('boss-a', self.yard_a, administrator_role())
        self.client_b = self.administrator('boss-b', self.yard_b, administrator_of(self.yard_b))

    def administrator(self, name, yard, role):
        """A signed-in Administrator of ``yard`` only, past two-step sign-in."""
        user = User.objects.create_user(name, f'{name}@example.com', 'pw')
        if yard != self.yard_a:
            remove_from_yard(user, self.yard_a.pk)
        set_role(user, role)
        client = Client()
        client.force_login(user, backend=mfa.GOOGLE_BACKEND)
        session = client.session
        session[SESSION_KEY] = yard.pk
        session.save()
        return client

    def excuse(self, client, value='1'):
        return client.post(reverse('user_update', args=[self.ann.pk]), {'mfa_exempt': value}, follow=True)

    def held(self):
        """True when Ann, signed in with her password, must set up a code."""
        client = Client()
        client.force_login(User.objects.get(pk=self.ann.pk), backend='core.auth_backends.EmailOrUsernameBackend')
        response = client.get(reverse('dashboard'))
        return response.status_code == 302 and response['Location'].startswith(reverse('mfa_setup'))

    def test_an_excuse_of_one_yard_does_not_count_at_another(self):
        self.excuse(self.client_a)
        self.assertFalse(self.held())
        set_role(self.ann, administrator_of(self.yard_b))
        self.assertTrue(self.held())

    def test_the_other_yard_can_excuse_a_person_of_both_and_end_it(self):
        self.excuse(self.client_a)
        set_role(self.ann, administrator_of(self.yard_b))
        page = self.client_b.get(reverse('user_update', args=[self.ann.pk]))
        self.assertContains(page, 'data-testid="shared-account"')
        self.assertContains(page, 'name="mfa_exempt" value="1"')
        self.excuse(self.client_b)
        self.assertFalse(self.held())
        self.assertTrue(AuditEvent.objects.filter(
            organisation=self.yard_b, action=AuditEvent.Action.MFA_EXEMPTED, target_user=self.ann).exists())
        self.excuse(self.client_b, '0')
        self.assertTrue(self.held())
        # Yard A's own excuse is as it was.
        self.assertTrue(Membership.objects.get(user=self.ann, organisation=self.yard_a).two_step_excused)

    def test_a_yard_without_the_role_does_not_need_it(self):
        set_role(self.ann, viewer_role())
        self.assertFalse(self.held())

    def test_the_excuse_ends_when_the_person_leaves_the_yard(self):
        with organisation_context(self.yard_a):
            self.assertTrue(mfa.set_exempt(self.ann, True))
        set_role(self.ann, administrator_of(self.yard_b))
        remove_from_yard(self.ann, self.yard_a.pk)
        set_role(self.ann, administrator_role())
        self.excuse(self.client_b)
        self.assertTrue(self.held())

    @override_settings(ORGANISATION_SCOPE='strict')
    def test_the_need_is_found_before_the_yard_is_chosen(self):
        with organisation_context(self.yard_b):
            set_role(self.ann, administrator_of(self.yard_b))
        with organisation_context(self.yard_a):
            remove_from_yard(self.ann, self.yard_a.pk)
        self.assertTrue(mfa.mfa_required(User.objects.get(pk=self.ann.pk)))


class CopyExcusesTests(TestCase):
    """Migration 0008: each excuse goes to the yard that gave it."""

    def copy(self):
        module = importlib.import_module('organisations.migrations.0008_two_step_excused')
        module.copy_excuses(apps, SimpleNamespace(connection=connection))

    def excused_yards(self, user):
        return set(Membership.objects.filter(user=user, two_step_excused=True)
                   .values_list('organisation_id', flat=True))

    def test_the_yard_of_the_event_else_the_first_yard(self):
        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        people = [assign_role(User.objects.create_user(name), administrator_role()) for name in ('ann', 'bob', 'cat')]
        ann, bob, cat = people
        for person in people:
            set_role(person, administrator_of(yard_b))
        MFAExemption.objects.create(user=ann)
        MFAExemption.objects.create(user=bob)
        with organisation_context(yard_b):
            AuditEvent.objects.create(
                action=AuditEvent.Action.MFA_EXEMPTED, target_user=ann, organisation=yard_b)
        self.copy()
        self.assertEqual(self.excused_yards(ann), {yard_b.pk})
        self.assertEqual(self.excused_yards(bob), {yard_a.pk})
        self.assertEqual(self.excused_yards(cat), set())
        self.assertEqual(MFAExemption.objects.count(), 2)  # the old rows stay
