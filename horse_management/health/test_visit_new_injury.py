"""A new injury from the vet visit form (docs/INJURY_CARE_PLAN.md, 2.3).

The owner recorded a vet visit for a new injury (6 Dec 2026). The form
asked for a reason or an injury, but it could not make a new injury: the
owner had to close it, record the injury, and start again. Now the box
"For an injury or condition" has "New injury or condition…". The form
then makes the condition and the visit in one save.
"""

import re
from datetime import timedelta

from django.contrib.messages import get_messages
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from billing.models import ServiceProvider
from core.models import Horse
from core.roles_testutils import make_user_with_access

from .forms import NEW_CONDITION, NEW_CONDITION_LABEL, VetVisitForm
from .models import MedicalCondition, VetVisit

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


@override_settings(TRAINING_ENABLED=False)
class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.otis = Horse.objects.create(name='Otis')
        self.wren = Horse.objects.create(name='Wren')
        self.vet = ServiceProvider.objects.create(name='Downland Vets', provider_type='vet')
        self.user = make_user_with_access('nurse', health='full', horses='view')
        self.client.force_login(self.user)
        self.add_url = f"{reverse('vet_visit_create')}?horse={self.otis.pk}"

    def day(self, back):
        return self.today - timedelta(days=back)

    def injury(self, horse=None, name='Cut on the knee', back=5, **more):
        values = {'kind': 'injury', 'body_part': 'near_fore', 'diagnosed_date': self.day(back), **more}
        return MedicalCondition.objects.create(horse=horse or self.otis, name=name, **values)

    def data(self, horse=None, **more):
        data = {'horse': (horse or self.otis).pk, 'date': self.today.isoformat(), 'reason': '',
                'vet': self.vet.pk, 'cost': '0', 'diagnosis': '', 'treatment': '', 'notes': '',
                'condition': NEW_CONDITION, 'new_condition_name': 'Cut on the hock',
                'new_condition_kind': 'injury', 'new_condition_body_part': 'near_hind'}
        data.update(more)
        return data

    def form(self, **more):
        return VetVisitForm(self.data(**more))


class BoxTests(Base):
    def test_the_box_has_new_for_a_horse_with_no_condition(self):
        form = VetVisitForm(initial={'horse': self.otis.pk})
        choices = [label for _, label in form.fields['condition'].choices]
        self.assertEqual(choices, ['Not for an injury or condition', NEW_CONDITION_LABEL])

    def test_new_comes_after_the_conditions_of_the_horse(self):
        self.injury()
        form = VetVisitForm(initial={'horse': self.otis.pk})
        choices = [value for value, _ in form.fields['condition'].choices]
        self.assertEqual(choices[-1], NEW_CONDITION)
        self.assertEqual(len(choices), 3)

    def test_the_sheet_shows_the_box_and_the_new_part_before_more_details(self):
        content = self.client.get(self.add_url, **POPUP).content.decode()
        part = content.index('data-testid="visit-condition-part"')
        self.assertIn('data-testid="visit-new-condition"', content)
        self.assertLess(part, content.index('More details'))
        self.assertIn(NEW_CONDITION_LABEL, content)
        self.assertEqual(content.count('name="condition"'), 1)

    def test_the_box_comes_right_after_reason(self):
        # Reason can stay empty for an injury: the box that says so is next to it.
        content = self.client.get(self.add_url, **POPUP).content.decode()
        reason = content.index('name="reason"')
        part = content.index('data-testid="visit-condition-part"')
        self.assertLess(reason, part)
        between = re.findall(r'<(?:input|select|textarea)\b[^>]*\bname="', content[reason:part])
        self.assertEqual(between, [])

    def test_the_page_shows_the_box_and_the_new_part(self):
        response = self.client.get(self.add_url)
        self.assertContains(response, 'data-testid="visit-condition-part"')
        self.assertContains(response, 'data-testid="visit-new-condition"')


class FormRuleTests(Base):
    def test_the_name_is_needed(self):
        form = self.form(new_condition_name='  ')
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['new_condition_name'], ['Say what the injury or condition is.'])

    def test_no_reason_and_no_condition_is_refused(self):
        form = self.form(condition='')
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['reason'], ['Tick what the vet did, say why the vet came, or choose an injury or condition.'])

    def test_a_reason_and_no_condition_is_good(self):
        form = self.form(condition='', reason='Teeth')
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNone(form.cleaned_data['condition'])

    def test_the_reason_comes_from_a_condition_that_was_chosen(self):
        cut = self.injury()
        form = self.form(condition=cut.pk)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['reason'], 'Cut on the knee (near fore)')

    def test_the_reason_comes_from_the_new_condition(self):
        form = self.form()
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['reason'], 'Cut on the hock (near hind)')

    def test_a_reason_that_was_typed_stays(self):
        form = self.form(reason='Lame behind')
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['reason'], 'Lame behind')

    def test_the_new_boxes_are_not_used_when_new_is_not_chosen(self):
        cut = self.injury()
        form = self.form(condition=cut.pk)
        self.assertTrue(form.is_valid(), form.errors)
        visit = form.save()
        self.assertEqual(visit.condition, cut)
        self.assertIsNone(form.new_condition)
        self.assertEqual(MedicalCondition.objects.count(), 1)

    def test_a_condition_of_another_horse_is_refused(self):
        other = self.injury(horse=self.wren, name='Sore back')
        form = self.form(condition=other.pk)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['condition'], ['Choose an injury or condition of this horse.'])


class SaveTests(Base):
    def test_one_save_makes_the_injury_and_the_visit(self):
        response = self.client.post(self.add_url, self.data(date=self.day(1).isoformat()), **POPUP)
        self.assertEqual(response.status_code, 204)
        condition = MedicalCondition.objects.get()
        self.assertEqual((condition.horse, condition.name, condition.kind, condition.body_part),
                         (self.otis, 'Cut on the hock', 'injury', 'near_hind'))
        self.assertEqual(condition.status, MedicalCondition.Status.ACTIVE)
        self.assertEqual(condition.diagnosed_date, self.day(1))
        visit = VetVisit.objects.get()
        self.assertEqual(visit.condition, condition)
        self.assertEqual(visit.reason, 'Cut on the hock (near hind)')
        sentences = [str(m) for m in get_messages(response.wsgi_request)]
        self.assertIn('Injury recorded for Otis: Cut on the hock.', sentences)

    def test_a_visit_after_today_makes_an_injury_of_today(self):
        self.client.post(self.add_url, self.data(date=(self.today + timedelta(days=3)).isoformat()), **POPUP)
        self.assertEqual(MedicalCondition.objects.get().diagnosed_date, self.today)

    def test_an_illness(self):
        self.client.post(self.add_url, self.data(new_condition_name='Cough', new_condition_kind='illness',
                                                 new_condition_body_part=''), **POPUP)
        condition = MedicalCondition.objects.get()
        self.assertEqual((condition.kind, condition.body_part), ('illness', ''))
        self.assertEqual(VetVisit.objects.get().reason, 'Cough')

    def test_a_fault_saves_nothing(self):
        response = self.client.post(self.add_url, self.data(new_condition_name=''), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Say what the injury or condition is.')
        self.assertFalse(MedicalCondition.objects.exists())
        self.assertFalse(VetVisit.objects.exists())

    def test_the_edit_form_can_make_a_new_injury_also(self):
        visit = VetVisit.objects.create(horse=self.otis, date=self.day(2), reason='Lame behind', vet=self.vet)
        response = self.client.post(reverse('vet_visit_update', args=[visit.pk]),
                                    self.data(date=self.day(2).isoformat(), reason='Lame behind'), **POPUP)
        self.assertEqual(response.status_code, 204)
        visit.refresh_from_db()
        self.assertEqual(visit.condition.name, 'Cut on the hock')
        self.assertEqual(visit.reason, 'Lame behind')
        self.assertEqual(visit.condition.diagnosed_date, self.day(2))

    def test_the_new_injury_opens_from_the_horse_page(self):
        self.client.post(self.add_url, self.data(), **POPUP)
        condition = MedicalCondition.objects.get()
        response = self.client.get(reverse('horse_detail', args=[self.otis.pk]))
        self.assertContains(response, 'Cut on the hock')
        self.assertContains(response, f'hx-get="{reverse("injury_detail", args=[condition.pk])}"')
