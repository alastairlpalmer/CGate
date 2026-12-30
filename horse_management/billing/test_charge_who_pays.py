"""A charge is billed one time, to the person that its page names."""

from decimal import Decimal

from django.urls import reverse

from billing.models import ExtraCharge
from core.models import Horse, OwnershipShare
from core.tests.test_owner_change_date import OwnerChangeBase
from health.models import FarrierVisit
from health.views import sync_record_charge
from invoicing.services import InvoiceService


class WhoPaysTests(OwnerChangeBase):
    def setUp(self):
        super().setUp()
        self.alice_share = self.share(self.alice, 100, primary=True)

    def charge(self):
        return ExtraCharge.objects.create(
            horse=self.horse, owner=self.alice, charge_type='farrier',
            date=self.day(10), description='Full set', amount=Decimal('90.00'),
        )

    def sell_to_ben(self):
        self.post([
            (self.alice_share, self.alice, '100', True, True),
            (None, self.ben, '100', True, False),
        ], owners_from=self.day(20))

    def horse_of_cara(self):
        horse = Horse.objects.create(name='Clover')
        OwnershipShare.objects.create(
            horse=horse, owner=self.cara, share_percentage=100, is_primary_contact=True)
        return horse

    def form_data(self, split=True, **more):
        data = {
            'service_item': 'other', 'charge_type': 'farrier', 'date': self.day(10).isoformat(),
            'description': 'Full set', 'amount': '90.00',
        }
        if split:
            data['split_by_ownership'] = 'on'      # the box is ticked when the page opens
        data.update(more)
        return data

    def edit(self, charge, **more):
        data = {'horse': charge.horse_id, 'owner': charge.owner_id, **more}
        response = self.client.post(reverse('charge_update', args=[charge.pk]), self.form_data(**data))
        self.assertRedirects(response, reverse('charge_list'))

    def unbilled(self):
        """``[(owner, amount), ...]`` of every line that an invoice run would make."""
        return [
            (owner.name, line['amount'])
            for owner in (self.alice, self.ben, self.cara)
            for line in InvoiceService.get_unbilled_charges(owner, self.month_end)
        ]

    def test_a_charge_from_before_a_sale_that_is_no_longer_split_is_billed_once(self):
        charge = self.charge()
        self.sell_to_ben()
        self.edit(charge, split=False)
        self.assertEqual(self.unbilled(), [('Alice Archer', Decimal('90.00'))])
        self.assertEqual(self.bill_last_month()['Alice Archer'], Decimal('190.00') + Decimal('90.00'))

    def test_a_charge_from_before_a_sale_given_to_the_new_owner(self):
        charge = self.charge()
        self.sell_to_ben()
        self.edit(charge, owner=self.ben.pk)
        self.assertEqual(self.unbilled(), [('Ben Brook', Decimal('90.00'))])

    def test_a_charge_from_before_a_sale_moved_to_another_horse(self):
        charge = self.charge()
        self.sell_to_ben()
        self.edit(charge, horse=self.horse_of_cara().pk, owner=self.cara.pk)
        self.assertEqual(self.unbilled(), [('Cara Cole', Decimal('90.00'))])

    def test_a_record_from_before_a_sale_moved_to_another_horse(self):
        record = FarrierVisit.objects.create(
            horse=self.horse, date=self.day(10), work_done='full_set', cost=Decimal('90.00'))
        sync_record_charge(record)
        self.sell_to_ben()
        record = FarrierVisit.objects.get(pk=record.pk)
        record.horse = self.horse_of_cara()
        record.save()
        self.assertEqual(sync_record_charge(record), 'updated')
        self.assertEqual(self.unbilled(), [('Cara Cole', Decimal('90.00'))])

    def test_another_change_to_a_charge_keeps_who_pays(self):
        charge = self.charge()
        self.sell_to_ben()
        self.edit(charge, amount='95.00')
        self.assertEqual(self.unbilled(), [('Alice Archer', Decimal('95.00'))])

    def test_bill_to_a_person_who_does_not_own_the_horse(self):
        clover = self.horse_of_cara()
        response = self.client.post(reverse('charge_create'), self.form_data(
            horses=[self.horse.pk, clover.pk], owner=self.cara.pk))
        self.assertRedirects(response, reverse('charge_list'))
        self.assertEqual(self.unbilled(), [('Cara Cole', Decimal('90.00'))] * 2)
        # The owner of a horse is still one of the people it splits between.
        self.assertTrue(ExtraCharge.objects.get(horse=clover).split_by_ownership)

    def test_a_saved_charge_given_to_a_person_who_does_not_own_the_horse(self):
        self.edit(self.charge(), owner=self.cara.pk)
        self.assertEqual(self.unbilled(), [('Cara Cole', Decimal('90.00'))])

    def test_bill_to_a_co_owner_still_splits(self):
        self.alice_share.share_percentage = 60
        self.alice_share.save()
        self.share(self.ben, 40)
        self.client.post(reverse('charge_create'), self.form_data(horses=[self.horse.pk], owner=self.ben.pk))
        self.assertEqual(self.unbilled(), [
            ('Alice Archer', Decimal('54.00')), ('Ben Brook', Decimal('36.00')),
        ])
