"""Charge requests (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase C1).

A person with "Request charges" and not Full on Charges puts in a request,
not a charge: a cost on a health record, a recharged feed-out, or a charge
for one horse. Invoicing never sees a request. The health record keeps a
cost of 0 while its request waits, so no later save bills it. A person
with Full on Charges bills as before, and a person with neither gets no
cost field, as before.
"""

from datetime import timedelta
from decimal import Decimal

from django.contrib.contenttypes.models import ContentType
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from billing import charge_requests
from billing.models import ChargeRequest, ExtraCharge, ServiceItem
from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from health.models import VetVisit
from billing.models import FeedType


class ChargeRequestBase(TestCase):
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
        self.yard = make_user_with_access(
            'yard', health='full', feed='full', horses='view', charge_requests='full',
        )

    def _vet_data(self, **overrides):
        data = {'horse': self.horse.pk, 'date': self.today.isoformat(), 'reason': 'Lame', 'cost': '80.00'}
        data.update(overrides)
        return data

    def _vet_update(self, visit, **overrides):
        return self.client.post(reverse('vet_visit_update', args=[visit.pk]), self._vet_data(**overrides))

    def _request_data(self, **overrides):
        data = {
            'horse': self.horse.pk, 'service_item': 'other', 'charge_type': 'other',
            'date': self.today.isoformat(), 'description': 'Rug wash', 'amount': '12.50', 'notes': '',
        }
        data.update(overrides)
        return data


class AccessRuleTests(ChargeRequestBase):
    def test_request_charges_without_full_on_charges_requests(self):
        self.assertFalse(charge_requests.can_bill(self.yard))
        self.assertTrue(charge_requests.can_request(self.yard))

    def test_full_on_charges_bills_and_does_not_request(self):
        office = make_user_with_access('office', charges='full', charge_requests='full')
        self.assertTrue(charge_requests.can_bill(office))
        self.assertFalse(charge_requests.can_request(office))

    def test_view_on_charges_still_requests(self):
        user = make_user_with_access('viewer', charges='view', charge_requests='full')
        self.assertTrue(charge_requests.can_request(user))

    def test_neither_does_not_request(self):
        user = make_user_with_access('groom', health='full')
        self.assertFalse(charge_requests.can_request(user))


class HealthRecordRequestTests(ChargeRequestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.yard)

    def test_a_cost_on_a_new_record_is_a_request_not_a_charge(self):
        response = self.client.post(reverse('vet_visit_create'), self._vet_data())
        self.assertEqual(response.status_code, 302)
        visit = VetVisit.objects.get()
        self.assertEqual(visit.cost, Decimal('0.00'))
        self.assertIsNone(visit.extra_charge_id)
        self.assertFalse(ExtraCharge.all_objects.exists())
        req = ChargeRequest.objects.get()
        self.assertEqual(req.amount, Decimal('80.00'))
        self.assertEqual(req.status, ChargeRequest.Status.WAITING)
        self.assertEqual(req.record, visit)
        self.assertEqual(req.horse, self.horse)
        self.assertEqual(req.owner, self.owner)
        self.assertEqual(req.charge_type, 'vet')
        self.assertEqual(req.description, 'Vet - Lame')
        self.assertEqual(req.requested_by, self.yard)

    def test_the_form_shows_the_cost_field_with_request_help(self):
        response = self.client.get(reverse('vet_visit_create'))
        self.assertIn('cost', response.context['form'].fields)
        self.assertContains(response, 'data-testid="cost-help"')
        self.assertContains(response, 'The Office checks this cost')

    def test_an_edit_changes_the_waiting_request(self):
        self.client.post(reverse('vet_visit_create'), self._vet_data())
        visit = VetVisit.objects.get()
        self._vet_update(visit, cost='95.00', reason='Lame behind')
        req = ChargeRequest.objects.get()
        self.assertEqual(req.amount, Decimal('95.00'))
        self.assertEqual(req.description, 'Vet - Lame behind')
        visit.refresh_from_db()
        self.assertEqual(visit.cost, Decimal('0.00'))

    def test_the_edit_form_shows_the_waiting_amount(self):
        self.client.post(reverse('vet_visit_create'), self._vet_data())
        visit = VetVisit.objects.get()
        response = self.client.get(reverse('vet_visit_update', args=[visit.pk]))
        self.assertEqual(response.context['form'].initial['cost'], Decimal('80.00'))

    def test_a_cost_of_0_withdraws_the_request(self):
        self.client.post(reverse('vet_visit_create'), self._vet_data())
        visit = VetVisit.objects.get()
        response = self._vet_update(visit, cost='0')
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ChargeRequest.objects.exists())

    def test_no_cost_makes_no_request(self):
        response = self.client.post(reverse('vet_visit_create'), self._vet_data(cost='0'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(VetVisit.objects.count(), 1)
        self.assertFalse(ChargeRequest.objects.exists())

    def test_a_later_save_by_the_office_makes_no_charge(self):
        self.client.post(reverse('vet_visit_create'), self._vet_data())
        visit = VetVisit.objects.get()
        office = make_admin(username='office')
        self.client.force_login(office)
        response = self.client.get(reverse('vet_visit_update', args=[visit.pk]))
        self.assertIn(response.context['form'].initial.get('cost', visit.cost), (Decimal('0.00'), 0, None))
        response = self._vet_update(visit, cost='0', reason='Lame, rechecked')
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ExtraCharge.all_objects.exists())
        self.assertTrue(ChargeRequest.objects.filter(status=ChargeRequest.Status.WAITING).exists())

    def test_a_horse_with_no_owner_makes_no_request_and_warns(self):
        horse = Horse.objects.create(name='Stray')
        response = self.client.post(
            reverse('vet_visit_create'), self._vet_data(horse=horse.pk), follow=True,
        )
        self.assertFalse(ChargeRequest.objects.exists())
        self.assertContains(response, 'no current owner')

    def test_a_record_with_a_cost_already_hides_the_cost(self):
        visit = VetVisit.objects.create(horse=self.horse, date=self.today, reason='Teeth', cost=Decimal('40.00'))
        response = self.client.get(reverse('vet_visit_update', args=[visit.pk]))
        self.assertNotIn('cost', response.context['form'].fields)

    def test_only_one_request_waits_for_a_record(self):
        self.client.post(reverse('vet_visit_create'), self._vet_data())
        visit = VetVisit.objects.get()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ChargeRequest.objects.create(
                horse=self.horse, owner=self.owner, charge_type='vet', date=self.today,
                description='Again', amount=Decimal('5.00'), requested_by=self.yard,
                record_type=ContentType.objects.get_for_model(VetVisit), record_id=visit.pk,
            )


class UnchangedAccessTests(ChargeRequestBase):
    def test_full_on_charges_still_bills_directly(self):
        user = make_user_with_access('vetdesk', health='full', charges='full', charge_requests='full')
        self.client.force_login(user)
        self.client.post(reverse('vet_visit_create'), self._vet_data())
        self.assertEqual(ExtraCharge.objects.get().amount, Decimal('80.00'))
        self.assertFalse(ChargeRequest.objects.exists())

    def test_neither_still_has_no_cost_field(self):
        user = make_user_with_access('groom', health='full')
        self.client.force_login(user)
        response = self.client.get(reverse('vet_visit_create'))
        self.assertNotIn('cost', response.context['form'].fields)
        self.client.post(reverse('vet_visit_create'), self._vet_data())
        self.assertEqual(VetVisit.objects.get().cost, Decimal('0.00'))
        self.assertFalse(ExtraCharge.all_objects.exists())
        self.assertFalse(ChargeRequest.objects.exists())


class FeedOutRequestTests(ChargeRequestBase):
    def _feed_out(self):
        return self.client.post(reverse('feed_out_create', args=[self.location.pk]), {
            'date': self.today.isoformat(), 'feed_type': FeedType.starting('hay').pk,
            'quantity': '2 bales', 'total_cost': '30.00', 'is_recharged': 'on',
            'recharge_horses': [str(self.horse.pk)], 'notes': '',
        })

    def test_a_requester_recharging_feed_makes_requests(self):
        self.client.force_login(self.yard)
        response = self._feed_out()
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ExtraCharge.all_objects.exists())
        req = ChargeRequest.objects.get()
        self.assertEqual(req.amount, Decimal('30.00'))
        self.assertEqual(req.charge_type, 'feed')
        self.assertIsNotNone(req.feed_out)
        self.assertEqual(req.requested_by, self.yard)

    def test_full_on_charges_still_makes_charges(self):
        self.client.force_login(make_admin(username='feeder'))
        self._feed_out()
        self.assertEqual(ExtraCharge.objects.count(), 1)
        self.assertFalse(ChargeRequest.objects.exists())


class RequestPageTests(ChargeRequestBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.yard)

    def test_the_page_makes_a_request(self):
        response = self.client.post(reverse('charge_request_create'), self._request_data())
        self.assertRedirects(response, reverse('my_charge_requests'))
        req = ChargeRequest.objects.get()
        self.assertEqual(req.amount, Decimal('12.50'))
        self.assertEqual(req.owner, self.owner)
        self.assertEqual(req.requested_by, self.yard)
        self.assertIsNone(req.record_id)
        self.assertFalse(ExtraCharge.all_objects.exists())

    def test_a_price_list_item_fills_the_amount(self):
        item = ServiceItem.objects.create(name='Clip', price=Decimal('45.00'), category='other')
        self.client.post(reverse('charge_request_create'), self._request_data(
            service_item=item.pk, amount='', description='',
        ))
        req = ChargeRequest.objects.get()
        self.assertEqual(req.amount, Decimal('45.00'))
        self.assertEqual(req.list_price, Decimal('45.00'))
        self.assertTrue(req.from_price_list)

    def test_a_changed_price_is_not_from_the_price_list(self):
        item = ServiceItem.objects.create(name='Clip', price=Decimal('45.00'), category='other')
        self.client.post(reverse('charge_request_create'), self._request_data(service_item=item.pk, amount='40.00'))
        self.assertFalse(ChargeRequest.objects.get().from_price_list)

    def test_a_horse_with_no_owner_is_refused(self):
        horse = Horse.objects.create(name='Stray')
        response = self.client.post(reverse('charge_request_create'), self._request_data(horse=horse.pk))
        self.assertEqual(response.status_code, 200)
        self.assertIn('horse', response.context['form'].errors)
        self.assertFalse(ChargeRequest.objects.exists())

    def test_the_pop_up_opens_on_the_horse(self):
        response = self.client.get(
            reverse('charge_request_create'), {'horse': self.horse.pk},
            HTTP_HX_REQUEST='true', HTTP_HX_TARGET='popup-body',
        )
        self.assertTemplateUsed(response, 'includes/popup_form.html')
        self.assertContains(response, 'Send to the Office')

    def test_full_on_charges_goes_to_add_charge(self):
        office = make_user_with_access('office', charges='full', charge_requests='full')
        self.client.force_login(office)
        response = self.client.get(reverse('charge_request_create'), {'horse': self.horse.pk})
        self.assertRedirects(
            response, f"{reverse('charge_create')}?horse={self.horse.pk}", fetch_redirect_response=False,
        )

    def test_without_request_charges_the_page_is_refused(self):
        self.client.force_login(make_user_with_access('groom', health='full'))
        response = self.client.post(reverse('charge_request_create'), self._request_data())
        self.assertEqual(response.status_code, 403)
        self.assertFalse(ChargeRequest.objects.exists())


class MyRequestsTests(ChargeRequestBase):
    def _make(self, user, description):
        return ChargeRequest.objects.create(
            horse=self.horse, owner=self.owner, charge_type='other', date=self.today,
            description=description, amount=Decimal('10.00'), requested_by=user,
        )

    def test_shows_only_the_persons_own_requests(self):
        other = make_user_with_access('other', charge_requests='full')
        self._make(self.yard, 'Mine')
        self._make(other, 'Not mine')
        self.client.force_login(self.yard)
        response = self.client.get(reverse('my_charge_requests'))
        self.assertContains(response, 'Mine')
        self.assertNotContains(response, 'Not mine')

    def test_shows_a_refusal_and_its_reason(self):
        req = self._make(self.yard, 'Rug wash')
        req.status = ChargeRequest.Status.REFUSED
        req.reason = 'Already on the livery bill'
        req.save()
        self.client.force_login(self.yard)
        response = self.client.get(reverse('my_charge_requests'))
        self.assertContains(response, 'Refused')
        self.assertContains(response, 'Already on the livery bill')

    def test_without_request_charges_the_page_is_refused(self):
        self.client.force_login(make_user_with_access('groom', health='full'))
        response = self.client.get(reverse('my_charge_requests'))
        self.assertEqual(response.status_code, 302)  # core.permissions.deny: back to their home page


class HorsePageTests(ChargeRequestBase):
    def _horse_page(self, user):
        self.client.force_login(user)
        return self.client.get(reverse('horse_detail', args=[self.horse.pk]))

    def test_a_requester_sees_request_charge_and_the_menu_link(self):
        response = self._horse_page(self.yard)
        self.assertContains(response, 'data-testid="qa-request-charge"')
        self.assertContains(response, 'data-testid="my-charge-requests-link"')

    def test_full_on_charges_sees_other_charge_only(self):
        response = self._horse_page(make_admin(username='office'))
        self.assertNotContains(response, 'data-testid="qa-request-charge"')
        self.assertNotContains(response, 'data-testid="my-charge-requests-link"')
        self.assertContains(response, 'Other charge')


class InvoicingTests(ChargeRequestBase):
    def test_a_waiting_request_is_not_an_unbilled_charge(self):
        ChargeRequest.objects.create(
            horse=self.horse, owner=self.owner, charge_type='other', date=self.today,
            description='Rug wash', amount=Decimal('12.50'), requested_by=self.yard,
        )
        self.assertFalse(ExtraCharge.objects.filter(invoiced=False).exists())
