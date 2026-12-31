"""The vet visit form after the yard's feedback of 18 December 2026.

- "What did the vet do?": a tick list (Coggins, EVA, strangles, bloods,
  dental, Hemo-15), with a reason box for Coggins and notes for dental.
- The Vet box has no farrier.
- Bandaging and dressings used, with no price yet.
- Remove a photo from a visit, and delete a visit.
- Clear a vet follow-up from the Due list.
"""

from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from billing.models import ExtraCharge, ServiceProvider
from core.models import Horse, Owner
from core.roles_testutils import make_user_with_access

from .forms import VetVisitForm
from .models import Vaccination, VaccinationType, VetVisit
from health.views import health_tab_url

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


@override_settings(TRAINING_ENABLED=False)
class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.otis = Horse.objects.create(name='Otis')
        self.vet = ServiceProvider.objects.create(name='Downland Vets', provider_type='vet')
        self.farrier = ServiceProvider.objects.create(name='Shoe Co', provider_type='farrier')
        self.dentist = ServiceProvider.objects.create(name='Tooth Ltd', provider_type='dentist')
        self.client.force_login(make_user_with_access('nurse', health='full', horses='view'))
        self.add_url = f"{reverse('vet_visit_create')}?horse={self.otis.pk}"

    def data(self, **more):
        data = {'horse': self.otis.pk, 'date': self.today.isoformat(), 'reason': '',
                'vet': self.vet.pk, 'cost': '0', 'diagnosis': '', 'treatment': '', 'notes': ''}
        data.update(more)
        return data

    def add(self, **more):
        return self.client.post(self.add_url, self.data(**more), **POPUP)

    def visit(self, **values):
        values = {'horse': self.otis, 'date': self.today, 'reason': 'Check', 'vet': self.vet, **values}
        return VetVisit.objects.create(**values)


class ChecksTests(Base):
    def test_the_ticks_are_in_the_sheet_in_place_of_reason(self):
        html = self.client.get(self.add_url, **POPUP).content.decode()
        for name in ('Coggins (EIA)', 'EVA', 'Strangles swab', 'Strangles blood',
                     'Routine blood sample', 'Dental examination', 'Hemo-15'):
            self.assertIn(name, html)
        self.assertLess(html.index('data-testid="visit-checks"'), html.index('name="reason"'))
        self.assertEqual(html.count('name="reason"'), 1)

    def test_more_than_one_tick_makes_the_reason(self):
        self.assertEqual(self.add(checks=['eva', 'coggins'], coggins_reason='Export to France').status_code, 204)
        visit = VetVisit.objects.get()
        self.assertEqual(visit.checks, ['coggins', 'eva'])
        self.assertEqual(visit.reason, 'Coggins (EIA), EVA')
        self.assertEqual(visit.coggins_reason, 'Export to France')

    def test_a_typed_reason_comes_after_the_ticks(self):
        self.add(checks=['routine_blood'], reason='Weight loss')
        self.assertEqual(VetVisit.objects.get().reason, 'Routine blood sample, Weight loss')

    def test_the_notes_of_a_check_that_is_not_ticked_are_not_kept(self):
        self.add(checks=['eva'], coggins_reason='Sale', dental_notes='Hooks')
        visit = VetVisit.objects.get()
        self.assertEqual((visit.coggins_reason, visit.dental_notes), ('', ''))

    def test_dental_notes_are_kept_with_the_dental_tick(self):
        self.add(checks=['dental'], dental_notes='Hooks rasped, check in 6 months')
        self.assertEqual(VetVisit.objects.get().dental_notes, 'Hooks rasped, check in 6 months')

    def test_no_tick_no_reason_and_no_condition_is_refused(self):
        response = self.add()
        self.assertContains(response, 'Tick what the vet did')
        self.assertFalse(VetVisit.objects.exists())

    def test_on_edit_the_reason_box_has_only_the_typed_words(self):
        visit = self.visit(reason='EVA, Sale check', checks=['eva'])
        form = VetVisitForm(instance=visit)
        self.assertEqual(form['reason'].value(), 'Sale check')
        self.assertEqual(form.checks_ticked(), ['eva'])
        # A save with nothing changed keeps the same reason.
        response = self.client.post(reverse('vet_visit_update', args=[visit.pk]),
                                    self.data(checks=['eva'], reason='Sale check'), **POPUP)
        self.assertEqual(response.status_code, 204)
        visit.refresh_from_db()
        self.assertEqual(visit.reason, 'EVA, Sale check')


class VetBoxTests(Base):
    def test_a_farrier_is_not_in_the_vet_box(self):
        names = [str(p) for p in VetVisitForm().fields['vet'].queryset]
        self.assertNotIn(str(self.farrier), names)
        self.assertIn(str(self.dentist), names)
        self.assertEqual(names[0], str(self.vet))

    def test_a_visit_with_a_farrier_from_before_keeps_it(self):
        visit = self.visit(vet=self.farrier)
        self.assertIn(self.farrier, VetVisitForm(instance=visit).fields['vet'].queryset)


class SuppliesTests(Base):
    def test_the_numbers_are_kept_and_shown(self):
        self.add(reason='Bandage change', supply_cohesive_bandage='2', supply_gamgee='1', supply_hydrogel='0')
        visit = VetVisit.objects.get()
        self.assertEqual(visit.supplies, {'cohesive_bandage': 2, 'gamgee': 1})
        self.assertEqual(visit.supply_lines, [('Cohesive bandage (Vetwrap)', 2), ('Gamgee', 1)])
        # No charge: the yard's prices come later.
        self.assertIsNone(visit.extra_charge)
        page = self.client.get(health_tab_url('vet_visits')).content.decode()
        self.assertIn('2 &times; Cohesive bandage (Vetwrap)', page)

    def test_the_list_is_under_treatment(self):
        html = self.client.get(self.add_url, **POPUP).content.decode()
        self.assertLess(html.index('name="treatment"'), html.index('data-testid="visit-supplies"'))
        self.assertLess(html.index('data-testid="visit-supplies"'), html.index('name="follow_up_date"'))


class VaccinationDoseTests(Base):
    def test_a_six_month_booster_is_due_in_six_months(self):
        VaccinationType.objects.create(name='Flu', interval_months=12)
        self.assertEqual(self.add(reason='Jabs', vaccinated='on', vaccination_dose='booster_6m').status_code, 204)
        given = Vaccination.objects.get()
        self.assertEqual(given.next_due_date, Vaccination._add_months(self.today, 6))
        self.assertEqual(given.get_course_stage_display(), '6 month booster')


class DeleteTests(Base):
    def test_a_visit_is_deleted_and_its_vaccinations_stay(self):
        visit = self.visit()
        flu = VaccinationType.objects.create(name='Flu')
        dose = Vaccination.objects.create(horse=self.otis, vaccination_type=flu, date_given=self.today, vet_visit=visit)
        response = self.client.post(reverse('vet_visit_delete', args=[visit.pk]), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(VetVisit.objects.exists())
        dose.refresh_from_db()
        self.assertIsNone(dose.vet_visit)

    def test_an_unbilled_charge_goes_to_recently_deleted(self):
        owner = Owner.objects.create(name='Jo Bloggs')
        charge = ExtraCharge.objects.create(horse=self.otis, owner=owner, date=self.today,
                                            description='Vet', amount=Decimal('50.00'))
        visit = self.visit(extra_charge=charge, cost=Decimal('50.00'))
        self.client.post(reverse('vet_visit_delete', args=[visit.pk]), **POPUP)
        self.assertFalse(VetVisit.objects.exists())
        charge.refresh_from_db()
        self.assertTrue(charge.is_deleted)

    def test_a_visit_on_an_invoice_is_not_deleted(self):
        owner = Owner.objects.create(name='Jo Bloggs')
        charge = ExtraCharge.objects.create(horse=self.otis, owner=owner, date=self.today,
                                            description='Vet', amount=Decimal('50.00'), invoiced=True)
        visit = self.visit(extra_charge=charge, cost=Decimal('50.00'))
        self.client.post(reverse('vet_visit_delete', args=[visit.pk]), **POPUP)
        self.assertTrue(VetVisit.objects.filter(pk=visit.pk).exists())

    def test_the_edit_sheet_has_delete(self):
        visit = self.visit()
        html = self.client.get(reverse('vet_visit_update', args=[visit.pk]), **POPUP).content.decode()
        self.assertIn(reverse('vet_visit_delete', args=[visit.pk]), html)
        self.assertNotIn('data-testid="visit-delete"', self.client.get(self.add_url, **POPUP).content.decode())

    def test_a_get_deletes_nothing(self):
        visit = self.visit()
        self.client.get(reverse('vet_visit_delete', args=[visit.pk]))
        self.assertTrue(VetVisit.objects.filter(pk=visit.pk).exists())


class ClearFollowUpTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(make_user_with_access('boss', health='full', horses='full'))

    def test_clear_takes_the_follow_up_off_the_due_list(self):
        visit = self.visit(date=self.today - timezone.timedelta(days=20),
                           follow_up_date=self.today - timezone.timedelta(days=14), reason='Bandage change')
        page = reverse('horse_detail', args=[self.otis.pk])
        html = self.client.get(page).content.decode()
        self.assertIn('Vet follow-up · Bandage change', html)
        self.assertIn(reverse('vet_follow_up_clear', args=[visit.pk]), html)
        self.client.post(reverse('vet_follow_up_clear', args=[visit.pk]))
        visit.refresh_from_db()
        self.assertTrue(visit.follow_up_cleared)
        self.assertEqual(visit.follow_up_date, self.today - timezone.timedelta(days=14))
        self.assertNotIn('Vet follow-up · Bandage change', self.client.get(page).content.decode())

    def test_a_new_follow_up_date_is_due_again(self):
        visit = self.visit(follow_up_date=self.today, follow_up_cleared=True)
        self.client.post(reverse('vet_visit_update', args=[visit.pk]),
                         self.data(reason='Check', follow_up_date=(self.today + timezone.timedelta(days=7)).isoformat()), **POPUP)
        visit.refresh_from_db()
        self.assertFalse(visit.follow_up_cleared)
