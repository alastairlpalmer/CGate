"""A person in 2 yards can be linked to a record in each yard.

Before, the links from a login to a member of staff, a rider, a service
provider and an owner were one-to-one: a link in yard A blocked a link in
yard B. The pickers left the person out, and the provider form failed.
"""

from django.core.cache import cache
from django.test import TestCase

from billing.models import ServiceProvider
from core.models import Owner
from core.roles_testutils import make_admin
from notifications import centre
from organisations.context import organisation_context
from organisations.roles import set_role
from organisations.tests.test_choose_yard import YardTestCase, administrator_of
from staff.forms import StaffMemberForm
from staff.models import StaffMember
from training.forms import RiderForm
from training.models import Rider


class OneLinkInEachYardTests(YardTestCase):

    def setUp(self):
        super().setUp()
        self.ann = make_admin('ann')
        set_role(self.ann, administrator_of(self.yard_b))

    def test_a_login_is_linked_in_each_yard(self):
        for yard in (self.yard_a, self.yard_b):
            with organisation_context(yard):
                StaffMember.objects.create(name='Ann', user=self.ann)
                Rider.objects.create(name='Ann', user=self.ann)
                ServiceProvider.objects.create(name='Ann', provider_type='farrier', user=self.ann)
                Owner.objects.create(name='Ann', user=self.ann)
        self.assertEqual(StaffMember._base_manager.filter(user=self.ann).count(), 2)
        self.assertEqual(Rider._base_manager.filter(user=self.ann).count(), 2)
        self.assertEqual(ServiceProvider._base_manager.filter(user=self.ann).count(), 2)
        self.assertEqual(Owner._base_manager.filter(user=self.ann).count(), 2)

    def test_staff_of_another_yard_can_be_picked_here(self):
        with organisation_context(self.yard_a):
            StaffMember.objects.create(name='Ann', user=self.ann)
            self.assertNotIn(self.ann, StaffMemberForm().fields['user'].queryset)
        with organisation_context(self.yard_b):
            self.assertIn(self.ann, StaffMemberForm().fields['user'].queryset)

    def test_a_rider_of_another_yard_can_be_picked_here(self):
        with organisation_context(self.yard_a):
            Rider.objects.create(name='Ann', user=self.ann)
            self.assertNotIn(self.ann, RiderForm().fields['user'].queryset)
        with organisation_context(self.yard_b):
            self.assertIn(self.ann, RiderForm().fields['user'].queryset)

    def test_the_form_keeps_the_record_s_own_login(self):
        with organisation_context(self.yard_a):
            member = StaffMember.objects.create(name='Ann', user=self.ann)
            self.assertIn(self.ann, StaffMemberForm(instance=member).fields['user'].queryset)


class NotificationSyncTests(TestCase):

    def setUp(self):
        cache.clear()

    def test_the_throttle_is_kept_for_each_yard(self):
        from organisations.models import Organisation

        yard_a = Organisation.objects.default()
        yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        with organisation_context(yard_a):
            key_a = centre._sync_key(7)
        with organisation_context(yard_b):
            key_b = centre._sync_key(7)
        self.assertNotEqual(key_a, key_b)


class TimelineLabelTests(YardTestCase):

    def test_a_provider_of_another_yard_is_a_person_here(self):
        from core import horse_record

        ann = make_admin('ann', first_name='Ann')
        set_role(ann, administrator_of(self.yard_b))
        with organisation_context(self.yard_a):
            ServiceProvider.objects.create(name='Hoof Co', provider_type='farrier', user=ann)
            self.assertEqual(horse_record.who(ann).name, 'Hoof Co')
        with organisation_context(self.yard_b):
            self.assertEqual(horse_record.who(ann).group, 'yard')
