"""C-vet with more than one yard: a practice is set up by its own yard only.

A practice has no yard key (organisations/registry.py). Its link to a yard
(``PracticeYardLink``) says which yard it is for, also after the link is
closed. These tests use two yards.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from core.models import Horse, Role
from core.roles_testutils import make_admin
from organisations.context import organisation_context
from organisations.models import Membership, Organisation
from organisations.roles import set_role

from . import access, setup
from .models import Practice, PracticeMember, PracticeYardLink
from .testutils import VET_ACCESS, make_practice, make_vet

User = get_user_model()

APP = '/c-vet/'
SESSION = '/c-vet/api/session/'
SETUP = '/c-vet/setup/'


@override_settings(CVET_ENABLED=True)
class TwoYardsTests(TestCase):
    def setUp(self):
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        self.practice = make_practice()
        Practice.objects.filter(pk=self.practice.pk).update(bank_details='Account of Hill Vets')
        self.vet = make_vet('vet', practice=self.practice, email='vet@example.com')
        with organisation_context(self.yard_b):
            self.boss_role = Role.objects.create(name='Administrator', is_system=True)
            self.vet_role_b = Role.objects.create(name='Vet', access=VET_ACCESS)
        self.boss_b = self.person_of_b('boss-b', self.boss_role)

    def person_of_b(self, username, role):
        user = User.objects.create_user(username, password='pw', email=f'{username}@example.com')
        Membership.objects.filter(user=user).delete()
        set_role(user, role)
        return user

    def post(self, **data):
        return self.client.post(SETUP, {'name': 'Dale Vets', 'bill_to': 'yard', **data})

    def test_the_set_up_page_shows_only_the_yards_own_practice(self):
        self.client.force_login(self.boss_b)
        response = self.client.get(SETUP)
        self.assertNotContains(response, 'Hill Vets')
        self.assertIsNone(response.context['practice'])
        self.assertNotContains(self.client.get('/settings/'), 'Hill Vets')

    def test_a_save_makes_the_yards_own_practice(self):
        self.client.force_login(self.boss_b)
        self.assertRedirects(self.post(link_open='on', bank_details='Account of Dale Vets'), SETUP)
        self.practice.refresh_from_db()
        self.assertEqual(self.practice.name, 'Hill Vets')
        self.assertEqual(self.practice.bank_details, 'Account of Hill Vets')
        made = Practice.objects.get(name='Dale Vets')
        self.assertEqual(made.yard_link.organisation_id, self.yard_b.pk)
        self.assertContains(self.client.get(SETUP), 'Dale Vets')

    def test_each_yard_keeps_its_own_page_with_two_practices(self):
        self.client.force_login(self.boss_b)
        self.post(link_open='on')
        self.client.force_login(make_admin('boss-a', email='boss-a@example.com'))
        response = self.client.get(SETUP)
        self.assertEqual(response.context['practice'], self.practice)
        self.assertNotContains(response, 'Dale Vets')

    def test_a_practice_made_with_the_link_closed_is_still_the_yards(self):
        self.client.force_login(self.boss_b)
        self.post()
        made = Practice.objects.get(name='Dale Vets')
        self.assertFalse(made.yard_link.is_open)
        self.assertEqual(self.client.get(SETUP).context['practice'], made)
        with organisation_context(self.yard_a):
            self.assertEqual(access.only_practice(), self.practice)

    def test_a_vet_login_joins_only_a_practice_of_its_yard(self):
        PracticeMember.objects.all().delete()  # the first member is let in at once
        self.client.force_login(self.person_of_b('vet-b', self.vet_role_b))
        self.assertEqual(self.client.get(APP).status_code, 403)
        self.assertEqual(self.client.get(SESSION).status_code, 403)
        self.assertFalse(PracticeMember.objects.exists())

    def test_the_vet_login_of_a_yard_opens_its_own_practice(self):
        self.client.force_login(self.boss_b)
        self.post(link_open='on')
        vet_b = self.person_of_b('vet-b', self.vet_role_b)
        self.client.force_login(vet_b)
        self.assertEqual(self.client.get(APP).status_code, 200)
        self.assertEqual(PracticeMember.objects.get(user=vet_b).practice.name, 'Dale Vets')

    def test_a_vet_of_the_second_yard_only_keeps_the_long_sign_in(self):
        from core.middleware import SESSION_ABSOLUTE_AGE_KEY

        self.client.force_login(self.boss_b)
        self.post(link_open='on')
        self.person_of_b('vet-b', self.vet_role_b)
        self.client.logout()
        self.assertTrue(self.client.login(username='vet-b', password='pw'))
        self.assertEqual(self.client.get(APP).status_code, 200)
        self.assertEqual(self.client.session.get(SESSION_ABSOLUTE_AGE_KEY), settings.CVET_SESSION_ABSOLUTE_AGE)

    def test_a_yard_cannot_take_a_member_of_another_yards_practice(self):
        set_role(self.vet, self.vet_role_b)
        self.client.force_login(self.boss_b)
        response = self.post(link_open='on', logins=[self.vet.pk])
        self.assertContains(response, 'works for another practice')
        member = PracticeMember.objects.get(user=self.vet)
        self.assertEqual(member.practice, self.practice)
        self.assertTrue(member.is_active)
        self.assertTrue(member.is_approved)
        # Not ticked: saved, and the member of the other practice stays as it is.
        self.assertRedirects(self.post(link_open='on'), SETUP)
        member.refresh_from_db()
        self.assertEqual(member.practice, self.practice)
        self.assertTrue(member.is_active)

    def test_a_practice_is_open_only_in_its_own_yard(self):
        Horse.objects.create(name='Horse of A')
        with organisation_context(self.yard_b):
            Horse.objects.create(name='Horse of B')
        set_role(self.vet, self.vet_role_b)
        with organisation_context(self.yard_b):
            vet = User.objects.get(pk=self.vet.pk)
            self.assertIsNone(access.practice_for(vet))
            self.assertFalse(access.horses_for(self.practice).exists())
            self.assertTrue(setup.login_gap(vet))
        with organisation_context(self.yard_a):
            vet = User.objects.get(pk=self.vet.pk)
            self.assertEqual(access.practice_for(vet), self.practice)
            self.assertEqual([h.name for h in access.horses_for(self.practice)], ['Horse of A'])
        self.client.force_login(self.vet)
        self.assertEqual(self.client.get(APP).status_code, 200)

    def test_a_practice_with_no_link_is_the_first_yards(self):
        PracticeYardLink.objects.all().delete()
        with organisation_context(self.yard_a):
            self.assertEqual(access.only_practice(), self.practice)
        with organisation_context(self.yard_b):
            self.assertIsNone(access.only_practice())
