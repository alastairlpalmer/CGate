"""A member of a vet practice cannot delete their own account; the practice
removes them first (core/account_deletion.py)."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from core import account_deletion
from cvet.models import Practice, PracticeMember

User = get_user_model()


class AccountDeletionTests(TestCase):
    def test_a_member_of_a_practice(self):
        vet = User.objects.create_user('vet@practice.co.uk', 'vet@practice.co.uk', 'pw-vet-2026')
        self.assertEqual(account_deletion.blockers(vet), [])
        PracticeMember.objects.create(practice=Practice.objects.create(name='Hill Vets'), user=vet)
        vet = User.objects.get(pk=vet.pk)
        self.assertIn('vet practice', account_deletion.blockers(vet)[0])
        with self.assertRaises(account_deletion.DeletionRefused):
            account_deletion.delete_account(vet)
        self.assertTrue(PracticeMember.objects.filter(user=vet).exists())
