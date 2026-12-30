"""Charge requests, the Office side (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase C2).

A person with Full on Charges approves a request or refuses it with a
reason. To approve, the approver chooses who pays: the owner (the charge is
made; the approver can change the amount and the owner) or the yard (no
charge; optionally a yard cost). A request for a health record bills through ``sync_record_charge``.
The To approve tab lists requests and farrier visits to check; the Office
page, Notifications and the invoice run say when requests wait. Also: a
person without Full on Charges or Request charges cannot recharge feed
(the feed gap).
"""

from datetime import timedelta
from decimal import Decimal

from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from billing import charge_requests
from billing.models import ChargeRequest, ExtraCharge, FeedOut, ServiceProvider, YardCost
from core.dashboard import attention, metrics
from core.models import Horse, Location, Owner, OwnershipShare, Placement, RateType
from core.roles_testutils import make_admin, make_user_with_access
from health.models import ProviderVisit, VetVisit
from billing.models import FeedType

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class C2Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.location = Location.objects.create(name='Top Field', site='Main')
        self.rate = RateType.objects.create(name='Full', daily_rate=10)
        self.owner = Owner.objects.create(name='Jo Bloggs')
        self.other_owner = Owner.objects.create(name='Sam Payer')
        self.horse = Horse.objects.create(name='Alaska')
        OwnershipShare.objects.create(
            horse=self.horse, owner=self.owner, share_percentage=100, is_primary_contact=True,
        )
        Placement.objects.create(
            horse=self.horse, owner=self.owner, location=self.location, rate_type=self.rate,
            start_date=self.today - timedelta(days=30),
        )
        self.yard = make_user_with_access(
            'yard', health='full', feed='full', horses='view', charge_requests='full',
        )
        self.yard.first_name, self.yard.last_name = 'Pat', 'Groom'
        self.yard.save()
        self.office = make_admin(username='office')

    def _plain_request(self, **overrides):
        fields = {
            'horse': self.horse, 'owner': self.owner, 'charge_type': 'other', 'date': self.today,
            'description': 'Rug wash', 'amount': Decimal('12.50'), 'requested_by': self.yard,
        }
        fields.update(overrides)
        return ChargeRequest.objects.create(**fields)

    def _record_request(self, horse=None, amount='80.00'):
        """A vet visit, put in by the requester with a cost."""
        self.client.force_login(self.yard)
        self.client.post(reverse('vet_visit_create'), {
            'horse': (horse or self.horse).pk, 'date': self.today.isoformat(),
            'reason': 'Lame', 'cost': amount,
        })
        visit = VetVisit.objects.latest('pk')
        return visit, ChargeRequest.objects.get(record_id=visit.pk)


class FeedGapTests(C2Base):
    def _feed_out(self):
        return self.client.post(reverse('feed_out_create', args=[self.location.pk]), {
            'date': self.today.isoformat(), 'feed_type': FeedType.starting('hay').pk,
            'quantity': '2 bales', 'total_cost': '30.00', 'is_recharged': 'on',
            'recharge_horses': [str(self.horse.pk)], 'notes': '',
        })

    def test_feed_only_has_no_recharge_option(self):
        self.client.force_login(make_user_with_access('feeder', feed='full'))
        response = self.client.get(reverse('feed_out_create', args=[self.location.pk]))
        self.assertNotIn('is_recharged', response.context['form'].fields)
        self.assertNotContains(response, 'data-testid="feed-recharge"')

    def test_feed_only_cannot_recharge_by_post(self):
        self.client.force_login(make_user_with_access('feeder', feed='full'))
        response = self._feed_out()
        self.assertEqual(response.status_code, 302)
        feed_out = FeedOut.objects.get()
        self.assertFalse(feed_out.is_recharged)
        self.assertFalse(ExtraCharge.all_objects.filter(charge_type='feed').exists())
        self.assertFalse(ChargeRequest.objects.exists())

    def test_view_on_charges_cannot_recharge(self):
        self.client.force_login(make_user_with_access('feeder', feed='full', charges='view'))
        self._feed_out()
        self.assertFalse(FeedOut.objects.get().is_recharged)
        self.assertFalse(ExtraCharge.all_objects.filter(charge_type='feed').exists())

    def test_a_requester_sees_the_recharge_with_the_office_note(self):
        self.client.force_login(self.yard)
        response = self.client.get(reverse('feed_out_create', args=[self.location.pk]))
        self.assertContains(response, 'data-testid="feed-recharge"')
        self.assertContains(response, "The Office checks each owner")

    def test_full_on_charges_still_recharges(self):
        self.client.force_login(self.office)
        self._feed_out()
        self.assertEqual(ExtraCharge.objects.filter(charge_type='feed').count(), 1)


class ApproveTests(C2Base):
    def test_approving_a_plain_request_makes_the_charge(self):
        req = self._plain_request(notes='Two rugs')
        self.client.force_login(self.office)
        response = self.client.post(reverse('charge_request_approve', args=[req.pk]), {
            'outcome': 'bill', 'amount': '12.50', 'owner': self.owner.pk,
        })
        self.assertRedirects(response, reverse('charge_approvals'), fetch_redirect_response=False)
        req.refresh_from_db()
        charge = ExtraCharge.objects.get()
        self.assertEqual(req.status, ChargeRequest.Status.APPROVED)
        self.assertEqual(req.decided_by, self.office)
        self.assertIsNotNone(req.decided_at)
        self.assertEqual(req.charge, charge)
        self.assertEqual(charge.amount, Decimal('12.50'))
        self.assertEqual(charge.owner, self.owner)
        self.assertEqual(charge.description, 'Rug wash')
        self.assertEqual(charge.notes, 'Two rugs')
        self.assertTrue(charge.split_by_ownership)
        self.assertEqual(charge.created_by, self.office)
        self.assertFalse(charge.invoiced)

    def test_the_approver_can_change_the_amount_and_who_pays(self):
        req = self._plain_request()
        self.client.force_login(self.office)
        self.client.post(reverse('charge_request_approve', args=[req.pk]), {
            'outcome': 'bill', 'amount': '10.00', 'owner': self.other_owner.pk,
        })
        charge = ExtraCharge.objects.get()
        self.assertEqual(charge.amount, Decimal('10.00'))
        self.assertEqual(charge.owner, self.other_owner)
        # Another owner pays all of it, not by the horse's shares.
        self.assertFalse(charge.split_by_ownership)

    def test_approving_a_health_record_request_bills_the_record(self):
        visit, req = self._record_request()
        self.client.force_login(self.office)
        self.client.post(reverse('charge_request_approve', args=[req.pk]), {
            'outcome': 'bill', 'amount': '75.00', 'owner': self.owner.pk,
        })
        visit.refresh_from_db()
        req.refresh_from_db()
        self.assertEqual(visit.cost, Decimal('75.00'))
        self.assertIsNotNone(visit.extra_charge)
        self.assertEqual(ExtraCharge.objects.count(), 1)
        self.assertEqual(visit.extra_charge.amount, Decimal('75.00'))
        self.assertEqual(visit.extra_charge.charge_type, 'vet')
        self.assertEqual(req.status, ChargeRequest.Status.APPROVED)
        self.assertEqual(req.charge, visit.extra_charge)

    def test_a_later_save_of_the_approved_record_keeps_one_charge(self):
        visit, req = self._record_request()
        charge_requests.approve(req.pk, self.office)
        self.client.force_login(self.office)
        self.client.post(reverse('vet_visit_update', args=[visit.pk]), {
            'horse': self.horse.pk, 'date': self.today.isoformat(), 'reason': 'Lame, rechecked', 'cost': '80.00',
        })
        self.assertEqual(ExtraCharge.objects.count(), 1)

    def test_approving_a_feed_share_makes_a_feed_charge(self):
        self.client.force_login(self.yard)
        self.client.post(reverse('feed_out_create', args=[self.location.pk]), {
            'date': self.today.isoformat(), 'feed_type': FeedType.starting('hay').pk,
            'quantity': '2 bales', 'total_cost': '30.00', 'is_recharged': 'on',
            'recharge_horses': [str(self.horse.pk)], 'notes': '',
        })
        req = ChargeRequest.objects.get()
        status, _ = charge_requests.approve(req.pk, self.office)
        self.assertEqual(status, 'approved')
        charge = ExtraCharge.objects.get(charge_type='feed')
        self.assertEqual(charge.feed_out, req.feed_out)
        self.assertEqual(charge.amount, Decimal('30.00'))

    def test_a_second_approval_does_nothing(self):
        req = self._plain_request()
        self.assertEqual(charge_requests.approve(req.pk, self.office)[0], 'approved')
        self.assertEqual(charge_requests.approve(req.pk, self.office)[0], 'decided')
        self.assertEqual(ExtraCharge.objects.count(), 1)

    def test_a_horse_with_no_owner_cannot_be_billed_and_the_request_waits(self):
        horse = Horse.objects.create(name='Stray')
        req = self._plain_request(horse=horse, owner=None)
        status, req = charge_requests.approve(req.pk, self.office)
        self.assertEqual(status, 'no_owner')
        self.assertEqual(req.status, ChargeRequest.Status.WAITING)
        self.assertFalse(ExtraCharge.objects.exists())

    def test_a_record_on_a_horse_with_no_owner_rolls_back(self):
        horse = Horse.objects.create(name='Stray')
        visit = VetVisit.objects.create(horse=horse, date=self.today, reason='Lame')
        req = ChargeRequest.objects.create(
            horse=horse, charge_type='vet', date=self.today, description='Vet - Lame',
            amount=Decimal('80.00'), requested_by=self.yard,
            record_type=ContentType.objects.get_for_model(VetVisit), record_id=visit.pk,
        )
        status, req = charge_requests.approve(req.pk, self.office, owner=self.owner)
        self.assertEqual(status, 'no_owner')
        visit.refresh_from_db()
        req.refresh_from_db()
        self.assertEqual(visit.cost, Decimal('0.00'))
        self.assertIsNone(visit.extra_charge)
        self.assertEqual(req.status, ChargeRequest.Status.WAITING)
        self.assertFalse(ExtraCharge.objects.exists())

    def test_a_deleted_record_cannot_be_approved(self):
        visit, req = self._record_request()
        visit.delete()
        status, req = charge_requests.approve(req.pk, self.office)
        self.assertEqual(status, 'record_gone')
        self.assertEqual(req.status, ChargeRequest.Status.WAITING)
        self.assertFalse(ExtraCharge.objects.exists())

    def test_the_pop_up_closes_on_approve(self):
        req = self._plain_request()
        self.client.force_login(self.office)
        response = self.client.get(reverse('charge_request_approve', args=[req.pk]), **POPUP)
        self.assertTemplateUsed(response, 'includes/popup_form.html')
        self.assertContains(response, 'data-testid="charge-request-summary"')
        self.assertContains(response, 'Who pays')
        response = self.client.post(
            reverse('charge_request_approve', args=[req.pk]), {'outcome': 'bill', 'amount': '12.50', 'owner': self.owner.pk}, **POPUP,
        )
        self.assertEqual(response.status_code, 204)

    def test_a_decided_request_cannot_be_opened_again(self):
        req = self._plain_request()
        charge_requests.approve(req.pk, self.office)
        self.client.force_login(self.office)
        response = self.client.get(reverse('charge_request_approve', args=[req.pk]))
        self.assertRedirects(response, reverse('charge_approvals'), fetch_redirect_response=False)


class OfficeTypesTheCostTests(C2Base):
    def test_a_cost_typed_by_the_office_closes_the_waiting_request(self):
        visit, req = self._record_request()
        self.client.force_login(self.office)
        response = self.client.get(reverse('vet_visit_update', args=[visit.pk]))
        self.assertContains(response, 'Pat Groom asked for £80.00')
        self.client.post(reverse('vet_visit_update', args=[visit.pk]), {
            'horse': self.horse.pk, 'date': self.today.isoformat(), 'reason': 'Lame', 'cost': '70.00',
        })
        visit.refresh_from_db()
        req.refresh_from_db()
        self.assertEqual(req.status, ChargeRequest.Status.APPROVED)
        self.assertEqual(req.charge, visit.extra_charge)
        self.assertEqual(req.decided_by, self.office)
        # Approving afterwards cannot bill the record a second time.
        self.assertEqual(charge_requests.approve(req.pk, self.office)[0], 'decided')
        self.assertEqual(ExtraCharge.objects.count(), 1)
        self.assertEqual(ExtraCharge.objects.get().amount, Decimal('70.00'))


class RecordMovesTests(C2Base):
    """The Office corrects the horse of a record that a request waits for."""

    def _move(self, visit, horse):
        self.client.force_login(self.office)
        response = self.client.post(reverse('vet_visit_update', args=[visit.pk]), {
            'horse': horse.pk, 'date': self.today.isoformat(), 'reason': 'Lame', 'cost': '0',
        })
        self.assertEqual(response.status_code, 302)

    def test_the_owner_of_the_correct_horse_pays(self):
        bracken = Horse.objects.create(name='Bracken')
        OwnershipShare.objects.create(
            horse=bracken, owner=self.other_owner, share_percentage=100, is_primary_contact=True,
        )
        visit, req = self._record_request()

        self._move(visit, bracken)

        req.refresh_from_db()
        self.assertEqual((req.status, req.horse, req.owner), ('waiting', bracken, self.other_owner))
        self.assertEqual(charge_requests.approve(req.pk, self.office)[0], 'approved')
        charge = ExtraCharge.objects.get()
        self.assertEqual((charge.horse, charge.owner, charge.amount), (bracken, self.other_owner, Decimal('80.00')))
        self.assertTrue(charge.split_by_ownership)

    def test_a_horse_with_no_owner_names_nobody(self):
        visit, req = self._record_request()
        self._move(visit, Horse.objects.create(name='Stray'))
        req.refresh_from_db()
        self.assertEqual((req.status, req.horse.name, req.owner), ('waiting', 'Stray', None))
        self.assertEqual(charge_requests.approve(req.pk, self.office)[0], 'no_owner')
        self.assertFalse(ExtraCharge.objects.exists())

    def test_a_decided_request_does_not_change(self):
        visit, req = self._record_request()
        charge_requests.refuse(req.pk, self.office, 'Not ours')
        self._move(visit, Horse.objects.create(name='Stray'))
        req.refresh_from_db()
        self.assertEqual((req.status, req.horse, req.owner), ('refused', self.horse, self.owner))


class RefuseTests(C2Base):
    def test_refusing_keeps_the_reason_and_bills_nothing(self):
        visit, req = self._record_request()
        self.client.force_login(self.office)
        self.client.post(reverse('charge_request_refuse', args=[req.pk]), {'reason': 'On the livery bill already'})
        req.refresh_from_db()
        visit.refresh_from_db()
        self.assertEqual(req.status, ChargeRequest.Status.REFUSED)
        self.assertEqual(req.reason, 'On the livery bill already')
        self.assertEqual(req.decided_by, self.office)
        self.assertEqual(visit.cost, Decimal('0.00'))
        self.assertFalse(ExtraCharge.objects.exists())

    def test_a_reason_is_needed(self):
        req = self._plain_request()
        self.client.force_login(self.office)
        response = self.client.post(reverse('charge_request_refuse', args=[req.pk]), {'reason': ''})
        self.assertEqual(response.status_code, 200)
        self.assertIn('reason', response.context['form'].errors)
        req.refresh_from_db()
        self.assertEqual(req.status, ChargeRequest.Status.WAITING)

    def test_the_requester_sees_an_approved_change_of_amount(self):
        req = self._plain_request()
        charge_requests.approve(req.pk, self.office, amount=Decimal('10.00'))
        self.client.force_login(self.yard)
        response = self.client.get(reverse('my_charge_requests'))
        self.assertContains(response, 'Approved at £10.00')


class YardPaysTests(C2Base):
    """The approver can let the yard pay: no charge to the owner."""

    def _absorb(self, req, **data):
        self.client.force_login(self.office)
        fields = {'outcome': 'absorb', 'amount': str(req.amount), 'owner': '', 'note': ''}
        fields.update(data)
        return self.client.post(reverse('charge_request_approve', args=[req.pk]), fields)

    def test_the_yard_pays_and_nothing_is_billed(self):
        req = self._plain_request()
        response = self._absorb(req, note='Our mistake, the rug tore in the wash')
        self.assertRedirects(response, reverse('charge_approvals'), fetch_redirect_response=False)
        req.refresh_from_db()
        self.assertEqual(req.status, ChargeRequest.Status.ABSORBED)
        self.assertEqual(req.decided_by, self.office)
        self.assertEqual(req.reason, 'Our mistake, the rug tore in the wash')
        self.assertIsNone(req.charge)
        self.assertIsNone(req.yard_cost)
        self.assertFalse(ExtraCharge.all_objects.exists())
        self.assertFalse(YardCost.objects.exists())
        self.assertFalse(charge_requests.waiting().exists())

    def test_the_yard_pays_needs_no_owner(self):
        horse = Horse.objects.create(name='Stray')
        req = self._plain_request(horse=horse, owner=None)
        self._absorb(req)
        req.refresh_from_db()
        self.assertEqual(req.status, ChargeRequest.Status.ABSORBED)

    def test_billing_the_owner_needs_an_owner(self):
        req = self._plain_request()
        self.client.force_login(self.office)
        response = self.client.post(reverse('charge_request_approve', args=[req.pk]), {
            'outcome': 'bill', 'amount': '12.50', 'owner': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('owner', response.context['form'].errors)
        req.refresh_from_db()
        self.assertEqual(req.status, ChargeRequest.Status.WAITING)

    def test_the_yard_pays_and_adds_a_yard_cost(self):
        provider = ServiceProvider.objects.create(name='Hill Vets', provider_type='vet')
        visit, req = self._record_request()
        req.service_provider = provider
        req.save(update_fields=['service_provider'])
        self._absorb(req, amount='75.00', add_yard_cost='on')
        req.refresh_from_db()
        visit.refresh_from_db()
        cost = YardCost.objects.get()
        self.assertEqual(req.status, ChargeRequest.Status.ABSORBED)
        self.assertEqual(req.yard_cost, cost)
        self.assertEqual(cost.category, 'professional')
        self.assertEqual(cost.amount, Decimal('75.00'))
        self.assertEqual(cost.date, req.date)
        self.assertEqual(cost.supplier, 'Hill Vets')
        self.assertIn('Alaska', cost.description)
        # The record is not billed: its cost stays 0 and it has no charge.
        self.assertEqual(visit.cost, Decimal('0.00'))
        self.assertIsNone(visit.extra_charge)
        self.assertFalse(ExtraCharge.all_objects.exists())

    def test_a_feed_share_has_no_yard_cost_box(self):
        self.client.force_login(self.yard)
        self.client.post(reverse('feed_out_create', args=[self.location.pk]), {
            'date': self.today.isoformat(), 'feed_type': FeedType.starting('hay').pk,
            'quantity': '2 bales', 'total_cost': '30.00', 'is_recharged': 'on',
            'recharge_horses': [str(self.horse.pk)], 'notes': '',
        })
        req = ChargeRequest.objects.get()
        self.client.force_login(self.office)
        response = self.client.get(reverse('charge_request_approve', args=[req.pk]))
        self.assertNotIn('add_yard_cost', response.context['form'].fields)
        costs_before = YardCost.objects.count()
        # Even a forced value makes no second yard cost for the feed.
        status, req = charge_requests.absorb(req.pk, self.office, yard_cost=True)
        self.assertEqual(status, 'absorbed')
        self.assertIsNone(req.yard_cost)
        self.assertEqual(YardCost.objects.count(), costs_before)
        self.assertFalse(ExtraCharge.all_objects.filter(charge_type='feed').exists())

    def test_a_decided_request_cannot_be_absorbed(self):
        req = self._plain_request()
        charge_requests.approve(req.pk, self.office)
        self.assertEqual(charge_requests.absorb(req.pk, self.office)[0], 'decided')
        req.refresh_from_db()
        self.assertEqual(req.status, ChargeRequest.Status.APPROVED)

    def test_the_pop_up_closes(self):
        req = self._plain_request()
        self.client.force_login(self.office)
        response = self.client.post(reverse('charge_request_approve', args=[req.pk]), {
            'outcome': 'absorb', 'amount': '12.50', 'owner': '', 'note': '',
        }, **POPUP)
        self.assertEqual(response.status_code, 204)

    def test_the_requester_sees_that_the_yard_pays(self):
        req = self._plain_request()
        charge_requests.absorb(req.pk, self.office, note='Our mistake')
        self.client.force_login(self.yard)
        response = self.client.get(reverse('my_charge_requests'))
        self.assertContains(response, 'Approved: the yard pays')
        self.assertContains(response, 'Note: Our mistake')


class AccessTests(C2Base):
    def test_a_requester_cannot_approve(self):
        req = self._plain_request()
        self.client.force_login(self.yard)
        self.assertEqual(self.client.get(reverse('charge_approvals')).status_code, 302)
        response = self.client.post(
            reverse('charge_request_approve', args=[req.pk]), {'outcome': 'bill', 'amount': '12.50', 'owner': self.owner.pk},
        )
        self.assertEqual(response.status_code, 403)
        req.refresh_from_db()
        self.assertEqual(req.status, ChargeRequest.Status.WAITING)

    def test_view_on_charges_cannot_refuse(self):
        req = self._plain_request()
        self.client.force_login(make_user_with_access('viewer', charges='view'))
        response = self.client.post(reverse('charge_request_refuse', args=[req.pk]), {'reason': 'No'})
        self.assertEqual(response.status_code, 403)

    def test_view_on_charges_has_no_to_approve_tab(self):
        self.client.force_login(make_user_with_access('viewer', charges='view', costs='view'))
        response = self.client.get(reverse('charge_list'))
        self.assertNotContains(response, 'data-testid="to-approve-tab"')


class ToApprovePageTests(C2Base):
    def test_lists_waiting_requests_and_marks_old_ones(self):
        fresh = self._plain_request(description='Fresh one')
        old = self._plain_request(description='Old one')
        ChargeRequest.objects.filter(pk=old.pk).update(requested_at=timezone.now() - timedelta(days=9))
        self._plain_request(description='Done one', status=ChargeRequest.Status.REFUSED)
        self.client.force_login(self.office)
        response = self.client.get(reverse('charge_approvals'))
        self.assertContains(response, 'Fresh one')
        self.assertContains(response, 'Old one')
        self.assertNotContains(response, 'Done one')
        self.assertContains(response, 'data-testid="request-old"', count=1)
        self.assertEqual([r.pk for r in response.context['charge_requests']], [old.pk, fresh.pk])

    def test_lists_farrier_visits_to_check(self):
        farrier = ServiceProvider.objects.create(name='Ben Shoes', provider_type='farrier')
        ProviderVisit.objects.create(provider=farrier, status='finished', finished_at=timezone.now())
        self.client.force_login(self.office)
        response = self.client.get(reverse('charge_approvals'))
        self.assertContains(response, 'Ben Shoes')

    def test_the_tab_shows_the_count(self):
        self._plain_request()
        self._plain_request()
        self.client.force_login(self.office)
        response = self.client.get(reverse('charge_list'))
        self.assertContains(response, 'data-testid="to-approve-tab"')
        self.assertContains(response, '<span class="badge-warning ml-1">2</span>', html=True)


class OfficeAndNotificationTests(C2Base):
    def _items(self, user):
        return [i for i in attention.collect(user, include_muted=True) if i.kind == 'charge_request']

    def test_notifications_has_one_row_for_the_office(self):
        self._plain_request()
        self._plain_request(amount=Decimal('7.50'))
        items = self._items(self.office)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, '2 charge requests to approve')
        self.assertEqual(items[0].severity, 'info')
        self.assertEqual(items[0].amount, Decimal('20.00'))

    def test_the_row_is_overdue_after_a_week(self):
        req = self._plain_request()
        ChargeRequest.objects.filter(pk=req.pk).update(requested_at=timezone.now() - timedelta(days=8))
        self.assertEqual(self._items(self.office)[0].severity, 'overdue')

    def test_a_requester_does_not_get_the_row(self):
        self._plain_request()
        self.assertEqual(self._items(self.yard), [])

    def test_the_row_is_on_the_dashboard(self):
        self._plain_request()
        items = attention.collect(self.office)
        self.assertIn('charge_request', [i.kind for i in items])

    def test_the_dashboard_figure(self):
        # The Office page's figure is on the Dashboard (docs/SECTION_DASHBOARDS_PLAN.md 11, C4).
        req = self._plain_request()
        tiles = {t['key']: t for t in metrics.build(self.office)}
        self.assertEqual(tiles['to_approve']['value'], 1)
        self.assertEqual(tiles['to_approve']['tone'], '')
        ChargeRequest.objects.filter(pk=req.pk).update(requested_at=timezone.now() - timedelta(days=8))
        tiles = {t['key']: t for t in metrics.build(self.office)}
        self.assertEqual(tiles['to_approve']['tone'], 'alert')

    def test_no_figure_when_nothing_waits(self):
        tiles = {t['key'] for t in metrics.build(self.office)}
        self.assertNotIn('to_approve', tiles)

    def test_no_figure_without_full_on_charges(self):
        self._plain_request()
        user = make_user_with_access('clerk', invoices='full', charges='view', owners='view')
        tiles = {t['key'] for t in metrics.build(user)}
        self.assertNotIn('to_approve', tiles)


class InvoiceRunTests(C2Base):
    def test_the_run_page_says_what_waits(self):
        self._plain_request()
        self.client.force_login(self.office)
        response = self.client.get(reverse('invoice_generate'))
        self.assertContains(response, 'data-testid="waiting-requests-warning"')
        self.assertContains(response, '1 request')

    def test_the_run_warns_about_its_month(self):
        self._plain_request()
        self.client.force_login(self.office)
        response = self.client.post(
            reverse('invoice_generate'), {'year': self.today.year, 'month': self.today.month}, follow=True,
        )
        self.assertContains(response, '1 charge request for this month still waits for approval')
