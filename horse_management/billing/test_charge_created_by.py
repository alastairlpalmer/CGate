"""Who added a charge, and the charge's history (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C0).

Every way a charge is made records the signed-in person: the Charges
form (one horse and many), a cost on a health record, and a feed-out.
A charge made outside a request (a scheduled task) has no one. Charges
are in the audit trail, and the charge's edit page shows who added it
and every change since.
"""

from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from billing.models import ExtraCharge
from core import audit
from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from billing.models import FeedType


class ChargeCreatedByBase(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.location = Location.objects.create(name='Top Field', site='Main')
        rate = RateType.objects.create(name='Full', daily_rate=10)
        self.owner = Owner.objects.create(name='Jo Bloggs')
        self.horse = Horse.objects.create(name='Alaska')
        OwnershipShare.objects.create(
            horse=self.horse, owner=self.owner, share_percentage=100, is_primary_contact=True,
        )
        Placement.objects.create(
            horse=self.horse, owner=self.owner, location=self.location, rate_type=rate,
            start_date=self.today - timedelta(days=30),
        )

    def _charge_data(self, **overrides):
        data = {
            'service_item': 'other',
            'horses': [self.horse.pk],
            'owner': '',
            'service_provider': '',
            'charge_type': 'other',
            'date': self.today.isoformat(),
            'description': 'Rug wash',
            'amount': '12.50',
            'notes': '',
        }
        data.update(overrides)
        return data


class CreatedByTests(ChargeCreatedByBase):
    def test_charges_form_records_the_person(self):
        admin = make_admin(username='office')
        self.client.force_login(admin)
        self.client.post(reverse('charge_create'), self._charge_data())
        self.assertEqual(ExtraCharge.objects.get().created_by, admin)

    def test_each_charge_of_a_many_horse_charge_records_the_person(self):
        other = Horse.objects.create(name='Bramble')
        admin = make_admin(username='office')
        self.client.force_login(admin)
        self.client.post(
            reverse('charge_create'),
            self._charge_data(horses=[self.horse.pk, other.pk], owner=self.owner.pk),
        )
        charges = ExtraCharge.objects.all()
        self.assertEqual(charges.count(), 2)
        self.assertEqual({c.created_by for c in charges}, {admin})

    def test_a_cost_on_a_health_record_records_the_person(self):
        user = make_user_with_access('vetdesk', health='full', charges='full')
        self.client.force_login(user)
        self.client.post(reverse('vet_visit_create'), {
            'horse': self.horse.pk, 'date': self.today.isoformat(),
            'reason': 'Lame', 'cost': '80.00',
        })
        charge = ExtraCharge.objects.get()
        self.assertEqual(charge.amount, Decimal('80.00'))
        self.assertEqual(charge.created_by, user)

    def test_a_recharged_feed_out_records_the_person(self):
        admin = make_admin(username='feeder')
        self.client.force_login(admin)
        response = self.client.post(reverse('feed_out_create', args=[self.location.pk]), {
            'date': self.today.isoformat(), 'feed_type': FeedType.starting('hay').pk,
            'quantity': '2 bales', 'total_cost': '30.00', 'is_recharged': 'on',
            'recharge_horses': [str(self.horse.pk)], 'notes': '',
        })
        self.assertEqual(response.status_code, 302)
        charge = ExtraCharge.objects.get()
        self.assertEqual(charge.feed_out.total_cost, Decimal('30.00'))
        self.assertEqual(charge.created_by, admin)

    def test_an_edit_does_not_change_who_added_it(self):
        office = make_admin(username='office')
        self.client.force_login(office)
        self.client.post(reverse('charge_create'), self._charge_data())
        charge = ExtraCharge.objects.get()

        other = make_admin(username='other')
        self.client.force_login(other)
        self.client.post(reverse('charge_update', args=[charge.pk]), {
            'horse': self.horse.pk, 'owner': self.owner.pk, 'service_item': 'other',
            'service_provider': '', 'charge_type': 'other', 'date': self.today.isoformat(),
            'description': 'Rug wash and dry', 'amount': '15.00', 'notes': '',
        })
        charge.refresh_from_db()
        self.assertEqual(charge.description, 'Rug wash and dry')
        self.assertEqual(charge.created_by, office)

    def test_a_charge_made_outside_a_request_has_no_one(self):
        charge = ExtraCharge.objects.create(
            horse=self.horse, owner=self.owner, date=self.today,
            description='Livery adjustment', amount=Decimal('5.00'),
        )
        self.assertIsNone(charge.created_by)


class ChargeHistoryTests(ChargeCreatedByBase):
    def setUp(self):
        super().setUp()
        self.admin = make_admin(username='office', email='office@example.com')
        self.client.force_login(self.admin)
        self.client.post(reverse('charge_create'), self._charge_data())
        self.charge = ExtraCharge.objects.get()

    def _edit(self, **overrides):
        data = {
            'horse': self.horse.pk, 'owner': self.owner.pk, 'service_item': 'other',
            'service_provider': '', 'charge_type': 'other', 'date': self.today.isoformat(),
            'description': 'Rug wash', 'amount': '12.50', 'notes': '',
        }
        data.update(overrides)
        return self.client.post(reverse('charge_update', args=[self.charge.pk]), data)

    def test_a_change_is_in_the_audit_log(self):
        self._edit(amount='20.00')
        entries, _ = audit.timeline(category='charges')
        self.assertEqual([e.what for e in entries], ['Changed charge', 'Created charge'])
        changed = entries[0]
        self.assertEqual(changed.who, 'office@example.com')
        self.assertIn(('12.50', '20.00'), [(c.old, c.new) for c in changed.changes])

    def test_the_audit_log_page_filters_on_charges(self):
        response = self.client.get(reverse('audit_log'), {'category': 'charges'})
        self.assertContains(response, 'Created charge')

    def test_a_delete_and_a_restore_are_in_the_history(self):
        self.client.post(reverse('charge_delete', args=[self.charge.pk]))
        self.client.post(reverse('charge_restore', args=[self.charge.pk]))
        self.assertEqual(self.charge.history.count(), 3)

    def test_the_edit_page_shows_who_added_it_and_the_history(self):
        self.admin.first_name, self.admin.last_name = 'Sam', 'Jones'
        self.admin.save()
        self._edit(amount='20.00')
        response = self.client.get(reverse('charge_update', args=[self.charge.pk]))
        self.assertContains(response, 'by Sam Jones')
        self.assertContains(response, 'data-testid="history-panel"')
        self.assertEqual(len(response.context['history_entries']), 2)

    def test_the_pop_up_has_the_history_also(self):
        """The sheet has no link to the full page, so it shows the page."""
        response = self.client.get(
            reverse('charge_update', args=[self.charge.pk]), HTTP_HX_REQUEST='true',
            HTTP_HX_TARGET='popup-body',
        )
        self.assertContains(response, 'class="popup-page"')
        self.assertContains(response, 'data-testid="history-panel"')
        self.assertTrue(response.context['history_entries'])

    def test_the_add_page_has_no_history(self):
        response = self.client.get(reverse('charge_create'))
        self.assertNotContains(response, 'data-testid="history-panel"')
        self.assertNotContains(response, 'data-testid="charge-added-by"')


class PurgeTests(TestCase):
    def test_a_purged_charge_takes_its_history_with_it(self):
        owner = Owner.objects.create(name='Jo Bloggs')
        horse = Horse.objects.create(name='Alaska')
        kept = ExtraCharge.objects.create(
            horse=horse, owner=owner, date=timezone.localdate(),
            description='Hay', amount=Decimal('8.00'),
        )
        charge = ExtraCharge.objects.create(
            horse=horse, owner=owner, date=timezone.localdate(),
            description='Rug wash', amount=Decimal('12.50'),
        )
        charge.soft_delete()
        pk = charge.pk

        charge.purge()

        self.assertFalse(ExtraCharge.all_objects.filter(pk=pk).exists())
        self.assertFalse(ExtraCharge.history.filter(id=pk).exists())
        self.assertEqual(kept.history.count(), 1)


class BaselineTests(TestCase):
    def test_baseline_includes_a_charge_in_recently_deleted(self):
        owner = Owner.objects.create(name='Jo Bloggs')
        horse = Horse.objects.create(name='Alaska')
        charge = ExtraCharge.objects.create(
            horse=horse, owner=owner, date=timezone.localdate(),
            description='Rug wash', amount=Decimal('12.50'),
        )
        charge.soft_delete()
        ExtraCharge.history.all().delete()  # As if the rows predate the audit trail.

        call_command('start_audit_trail', stdout=StringIO())

        self.assertEqual(charge.history.count(), 1)
        charge.restore()
        [entry] = audit.history_for(charge)
        self.assertEqual(entry.what, 'Changed charge')
        self.assertTrue(entry.changes)
