"""A vaccination that the vet gives at a vet visit
(docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.11).

The owner said (2 Dec 2026) that a vaccination is a task that the vet
does. Before, the vet visit and the vaccination were two records with no
link, typed in two forms. Now the vet visit form has "The vet vaccinated
the horse": each vaccination that is ticked is a vaccination record in
the same save, joined to the visit.
"""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from billing.models import ServiceProvider
from core.models import Horse
from core.roles_testutils import make_user_with_access
from health.views import health_tab_url

from . import visit_vaccinations
from .forms import VetVisitForm
from .models import MedicalCondition, Vaccination, VaccinationType, VetVisit

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
PART = 'data-testid="visit-vaccinations"'


@override_settings(TRAINING_ENABLED=False)
class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.otis = Horse.objects.create(name='Otis')
        self.wren = Horse.objects.create(name='Wren')
        self.vet = ServiceProvider.objects.create(name='Downland Vets', provider_type='vet')
        self.flu = VaccinationType.objects.create(name='Flu', interval_months=6)
        self.tetanus = VaccinationType.objects.create(name='Tetanus', interval_months=24)
        self.old = VaccinationType.objects.create(name='Old vaccine', is_active=False)
        self.client.force_login(make_user_with_access('nurse', health='full', horses='view'))
        self.add_url = f"{reverse('vet_visit_create')}?horse={self.otis.pk}"

    def day(self, back):
        return self.today - timedelta(days=back)

    def data(self, horse=None, **more):
        data = {'horse': (horse or self.otis).pk, 'date': self.today.isoformat(), 'reason': 'Annual check',
                'vet': self.vet.pk, 'cost': '0', 'diagnosis': '', 'treatment': '', 'notes': '',
                'vaccination_dose': 'booster'}
        data.update(more)
        return data

    def add(self, **more):
        return self.client.post(self.add_url, self.data(**more), **POPUP)

    def messages_after(self):
        page = self.client.get(reverse('horse_detail', args=[self.otis.pk]))
        return [str(message) for message in page.context['messages']]


class FormTests(Base):
    def test_the_part_is_in_the_sheet_below_more_details(self):
        html = self.client.get(self.add_url, **POPUP).content.decode()
        self.assertIn(PART, html)
        self.assertIn('The vet vaccinated the horse', html)
        self.assertLess(html.index('data-testid="more-details"'), html.index(PART))
        # The boxes of the part are not in the grid above also.
        self.assertEqual(html.count('name="vaccinated"'), 1)

    def test_it_lists_the_vaccinations_of_the_yard_that_are_in_use(self):
        form = VetVisitForm(initial={'horse': self.otis.pk})
        self.assertEqual(list(form.fields['vaccination_types'].queryset), [self.flu, self.tetanus])
        html = self.client.get(self.add_url, **POPUP).content.decode()
        self.assertIn('Tetanus', html)
        self.assertNotIn('Old vaccine', html)

    def test_the_full_page_has_the_part(self):
        self.assertContains(self.client.get(self.add_url), PART)

    def test_a_yard_with_no_vaccination_type_gives_flu(self):
        VaccinationType.objects.update(is_active=False)
        form = VetVisitForm(initial={'horse': self.otis.pk})
        self.assertIn('vaccinated', form.fields)
        self.assertNotIn('vaccination_types', form.fields)
        self.assertEqual(self.add(vaccinated='on').status_code, 204)
        self.assertEqual(Vaccination.objects.get().vaccination_type.name.lower(), 'flu')

    def test_a_yard_with_one_vaccine_gives_it_with_no_question(self):
        self.tetanus.is_active = False
        self.tetanus.save()
        form = VetVisitForm(initial={'horse': self.otis.pk})
        self.assertNotIn('vaccination_types', form.fields)
        self.assertEqual(self.add(vaccinated='on').status_code, 204)
        self.assertEqual(Vaccination.objects.get().vaccination_type, self.flu)

    def test_the_doses_are_the_five_of_the_yard(self):
        form = VetVisitForm(initial={'horse': self.otis.pk})
        self.assertEqual([label for _value, label in form.fields['vaccination_dose'].choices], [
            'Annual booster (12 months)', '6 month booster', 'Primary course 1 (V1)',
            'V2 (21-60 days after V1)', 'V3 (120-180 days after V2)',
        ])

    def test_a_dose_is_needed(self):
        response = self.add(vaccinated='on', vaccination_types=[self.flu.pk], vaccination_dose='')
        self.assertContains(response, 'Choose which dose the vet gave.')
        self.assertFalse(VetVisit.objects.exists())

    def test_the_dose_sets_the_next_due_date(self):
        for dose, due in (
            ('primary_1', self.today + timedelta(days=60)),
            ('primary_2', self.today + timedelta(days=180)),
            ('booster_6m', Vaccination._add_months(self.today, 6)),
        ):
            Vaccination.objects.all().delete()
            VetVisit.objects.all().delete()
            self.assertEqual(self.add(vaccinated='on', vaccination_types=[self.tetanus.pk], vaccination_dose=dose).status_code, 204)
            given = Vaccination.objects.get()
            self.assertEqual((given.course_stage, given.next_due_date), (dose, due))


class GiveTests(Base):
    def test_a_tick_makes_the_vaccination_in_the_same_save(self):
        response = self.add(vaccinated='on', vaccination_types=[self.flu.pk])
        self.assertEqual(response.status_code, 204)
        visit = VetVisit.objects.get()
        dose = Vaccination.objects.get()
        self.assertEqual((dose.horse, dose.vaccination_type, dose.date_given, dose.vet, dose.vet_visit),
                         (self.otis, self.flu, self.today, self.vet, visit))
        # The next due date is worked out from the type, as for a vaccination that is recorded by itself.
        self.assertEqual(dose.next_due_date, Vaccination._add_months(self.today, 6))
        # No cost and no charge: the cost of the visit is on the visit.
        self.assertEqual((dose.cost, dose.extra_charge), (Decimal('0.00'), None))
        self.assertEqual(list(visit.vaccinations.all()), [dose])

    def test_the_person_is_told_what_was_recorded(self):
        self.add(vaccinated='on', vaccination_types=[self.flu.pk])
        due = Vaccination._add_months(self.today, 6)
        said = self.messages_after()
        self.assertIn(f"Vaccination recorded: Flu (next due {due.day} {due:%b %Y}).", said)
        self.assertIn('Vet visit recorded successfully.', said)

    def test_two_ticks_make_two_vaccinations(self):
        self.add(vaccinated='on', vaccination_types=[self.flu.pk, self.tetanus.pk])
        visit = VetVisit.objects.get()
        self.assertEqual(sorted(v.vaccination_type.name for v in visit.vaccinations.all()), ['Flu', 'Tetanus'])
        self.assertTrue(any(said.startswith('Vaccinations recorded: Flu') for said in self.messages_after()))

    def test_a_visit_with_no_tick_is_as_before(self):
        self.assertEqual(self.add().status_code, 204)
        self.assertEqual((VetVisit.objects.count(), Vaccination.objects.count()), (1, 0))

    def test_a_type_that_is_ticked_with_the_part_closed_is_not_a_vaccination(self):
        self.add(vaccination_types=[self.flu.pk])
        self.assertEqual((VetVisit.objects.count(), Vaccination.objects.count()), (1, 0))

    def test_the_tick_with_no_vaccination_is_a_fault_and_saves_nothing(self):
        response = self.add(vaccinated='on')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tick each vaccine that the vet gave.')
        self.assertFalse(VetVisit.objects.exists())
        # The part stays open, so the person sees the list and the message.
        self.assertContains(response, 'x-data="{ vaccinated: true }"')

    def test_a_vaccination_cannot_have_a_date_after_today(self):
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        response = self.add(date=tomorrow, vaccinated='on', vaccination_types=[self.flu.pk])
        self.assertContains(response, 'A vaccination cannot have a date after today.')
        self.assertFalse(VetVisit.objects.exists())
        # A visit that is planned, with no vaccination, is as before.
        self.assertEqual(self.add(date=tomorrow).status_code, 204)

    def test_a_vaccination_type_that_is_not_in_use_is_refused(self):
        response = self.add(vaccinated='on', vaccination_types=[self.old.pk])
        self.assertEqual(response.status_code, 200)
        self.assertFalse(VetVisit.objects.exists())
        self.assertFalse(Vaccination.objects.exists())

    def test_a_vaccination_that_is_recorded_for_that_day_is_joined_not_made_again(self):
        """The person recorded the vaccination first, with its batch number, and then the visit."""
        first = Vaccination.objects.create(
            horse=self.otis, vaccination_type=self.flu, date_given=self.today, batch_number='AB123', cost=Decimal('30.00'))
        self.add(vaccinated='on', vaccination_types=[self.flu.pk, self.tetanus.pk])
        visit = VetVisit.objects.get()
        first.refresh_from_db()
        self.assertEqual((first.vet_visit, first.batch_number, first.cost), (visit, 'AB123', Decimal('30.00')))
        self.assertEqual(Vaccination.objects.filter(vaccination_type=self.flu).count(), 1)
        self.assertEqual(visit.vaccinations.count(), 2)
        self.assertIn('Flu: recorded before for this day, and now joined to the visit.', self.messages_after())

    def test_a_vaccination_of_another_day_or_another_horse_is_not_joined(self):
        yesterday = Vaccination.objects.create(horse=self.otis, vaccination_type=self.flu, date_given=self.day(1))
        theirs = Vaccination.objects.create(horse=self.wren, vaccination_type=self.flu, date_given=self.today)
        self.add(vaccinated='on', vaccination_types=[self.flu.pk])
        for dose in (yesterday, theirs):
            dose.refresh_from_db()
            self.assertIsNone(dose.vet_visit)
        self.assertEqual(Vaccination.objects.filter(horse=self.otis, date_given=self.today).count(), 1)

    def test_a_vaccination_of_another_visit_of_that_day_stays_there(self):
        morning = VetVisit.objects.create(horse=self.otis, date=self.today, reason='Morning visit')
        dose = Vaccination.objects.create(horse=self.otis, vaccination_type=self.flu, date_given=self.today, vet_visit=morning)
        self.add(vaccinated='on', vaccination_types=[self.flu.pk])
        dose.refresh_from_db()
        self.assertEqual(dose.vet_visit, morning)
        self.assertEqual(Vaccination.objects.count(), 1)
        self.assertIn('Flu: recorded for this day in another vet visit. Nothing changed.', self.messages_after())

    def test_a_fault_in_a_vaccination_saves_no_visit(self):
        with mock.patch.object(visit_vaccinations, 'give', side_effect=RuntimeError('stop')):
            with self.assertRaises(RuntimeError):
                self.add(vaccinated='on', vaccination_types=[self.flu.pk])
        self.assertFalse(VetVisit.objects.exists())

    def test_outside_the_sheet_it_works_the_same(self):
        response = self.client.post(self.add_url, self.data(vaccinated='on', vaccination_types=[self.flu.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Vaccination.objects.get().vet_visit, VetVisit.objects.get())

    def test_a_visit_for_an_injury_can_have_a_vaccination_also(self):
        cut = MedicalCondition.objects.create(horse=self.otis, name='Cut', kind='injury', diagnosed_date=self.day(2))
        url = f"{self.add_url}&condition={cut.pk}"
        response = self.client.post(url, self.data(condition=cut.pk, vaccinated='on', vaccination_types=[self.tetanus.pk]), **POPUP)
        self.assertEqual(response.headers['HX-Trigger'], 'popup:changed')      # the injury pop-out again
        visit = VetVisit.objects.get()
        self.assertEqual((visit.condition, visit.vaccinations.get().vaccination_type), (cut, self.tetanus))


class EditTests(Base):
    def setUp(self):
        super().setUp()
        self.visit = VetVisit.objects.create(horse=self.otis, date=self.day(3), reason='Annual check', vet=self.vet)
        self.dose = Vaccination.objects.create(
            horse=self.otis, vaccination_type=self.flu, date_given=self.day(3), vet_visit=self.visit)
        self.url = reverse('vet_visit_update', args=[self.visit.pk])

    def change(self, **more):
        data = self.data(date=self.day(3).isoformat())
        data.update(more)
        return self.client.post(self.url, data, **POPUP)

    def test_the_form_lists_the_vaccinations_of_the_visit(self):
        response = self.client.get(self.url, **POPUP)
        self.assertContains(response, 'data-testid="visit-vaccinations-given"')
        self.assertContains(response, 'Vaccinations at this visit')
        self.assertContains(response, reverse('vaccination_update', args=[self.dose.pk]))
        self.assertContains(response, 'The vet gave one more vaccination')

    def test_a_tick_on_edit_adds_one_more(self):
        self.assertEqual(self.change(vaccinated='on', vaccination_types=[self.tetanus.pk]).status_code, 204)
        self.assertEqual(sorted(v.vaccination_type.name for v in self.visit.vaccinations.all()), ['Flu', 'Tetanus'])
        self.assertEqual(Vaccination.objects.get(vaccination_type=self.tetanus).date_given, self.day(3))

    def test_the_same_tick_a_second_time_makes_no_second_vaccination(self):
        self.change(vaccinated='on', vaccination_types=[self.flu.pk])
        self.assertEqual(Vaccination.objects.count(), 1)

    def test_a_save_with_no_tick_keeps_the_vaccinations(self):
        self.change(reason='Annual check and teeth')
        self.assertEqual(list(self.visit.vaccinations.all()), [self.dose])

    def test_another_date_for_the_visit_does_not_move_the_vaccinations(self):
        due = self.dose.next_due_date
        self.change(date=self.day(2).isoformat())
        self.dose.refresh_from_db()
        self.assertEqual((self.dose.date_given, self.dose.next_due_date, self.dose.vet_visit), (self.day(3), due, self.visit))
        self.assertIn('The 1 vaccination of this visit keep their date. Edit each vaccination if its date is wrong.', self.messages_after())

    def test_a_visit_that_goes_to_another_horse_loses_its_vaccinations(self):
        response = self.client.post(self.url, self.data(horse=self.wren, date=self.day(3).isoformat()))
        self.assertEqual(response.status_code, 302)
        self.dose.refresh_from_db()
        self.assertEqual((self.dose.horse, self.dose.vet_visit), (self.otis, None))
        self.assertTrue(any('are not joined to the visit now' in said for said in self.messages_after()))

    def test_a_vaccination_stays_when_its_visit_is_deleted(self):
        self.visit.delete()
        self.dose.refresh_from_db()
        self.assertIsNone(self.dose.vet_visit)

    def test_a_vaccination_that_goes_to_another_horse_leaves_the_visit(self):
        url = reverse('vaccination_update', args=[self.dose.pk])
        response = self.client.post(url, {
            'horse': self.wren.pk, 'vaccination_type': self.flu.pk, 'date_given': self.day(3).isoformat(),
            'course_stage': '', 'next_due_date': '', 'batch_number': '', 'cost': '0', 'notes': '',
        })
        self.assertEqual(response.status_code, 302)
        self.dose.refresh_from_db()
        self.assertEqual((self.dose.horse, self.dose.vet_visit), (self.wren, None))

    def test_another_change_to_a_vaccination_keeps_its_visit(self):
        url = reverse('vaccination_update', args=[self.dose.pk])
        self.client.post(url, {
            'horse': self.otis.pk, 'vaccination_type': self.flu.pk, 'date_given': self.day(3).isoformat(),
            'course_stage': '', 'next_due_date': '', 'batch_number': 'AB123', 'cost': '0', 'notes': '',
        })
        self.dose.refresh_from_db()
        self.assertEqual((self.dose.batch_number, self.dose.vet_visit), ('AB123', self.visit))


class WhereItShowsTests(Base):
    def setUp(self):
        super().setUp()
        self.visit = VetVisit.objects.create(horse=self.otis, date=self.today, reason='Annual check')
        for vaccination_type in (self.flu, self.tetanus):
            Vaccination.objects.create(horse=self.otis, vaccination_type=vaccination_type, date_given=self.today, vet_visit=self.visit)
        VetVisit.objects.create(horse=self.otis, date=self.day(9), reason='Teeth')

    def test_the_timeline_says_what_the_vet_gave_on_the_visit(self):
        response = self.client.get(reverse('horse_detail', args=[self.otis.pk]))
        self.assertContains(response, 'data-testid="visit-vaccinations"', count=1)
        self.assertContains(response, 'Vaccinated: Flu, Tetanus')

    def test_the_vet_visit_lists_say_it(self):
        for url in (reverse('vet_visit_list'), health_tab_url('vet_visits')):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), 'Vaccinated: Flu, Tetanus')

    def test_more_visits_do_not_make_more_queries(self):
        url = reverse('vet_visit_list')
        with CaptureQueriesContext(connection) as few:
            self.client.get(url)
        for back in range(1, 6):
            visit = VetVisit.objects.create(horse=self.otis, date=self.day(back), reason=f'Visit {back}')
            Vaccination.objects.create(horse=self.otis, vaccination_type=self.flu, date_given=self.day(back), vet_visit=visit)
        with CaptureQueriesContext(connection) as many:
            self.client.get(url)
        self.assertEqual(len(many), len(few))
