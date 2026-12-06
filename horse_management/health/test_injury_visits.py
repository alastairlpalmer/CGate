"""A vet visit is for an injury or a condition
(docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.9).

The owner recorded a vet visit, and then looked for a way to join it to
the injury (2 Dec 2026). There was no link: the two were only near each
other on the Timeline. Now ``VetVisit.condition`` joins them, and the
injury shows its vet visits.
"""

import importlib
from datetime import timedelta
from decimal import Decimal

from django.apps import apps
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from billing.models import ServiceProvider
from core.models import Horse
from core.roles_testutils import make_user_with_access
from health.views import health_tab_url

from .forms import VetVisitForm
from .injury_visits import JOIN_WINDOW_DAYS, condition_label, reason_for
from .models import MedicalCondition, VetVisit

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
MIGRATION = importlib.import_module('health.migrations.0019_vet_visit_condition')


@override_settings(TRAINING_ENABLED=False)
class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.otis = Horse.objects.create(name='Otis')
        self.wren = Horse.objects.create(name='Wren')
        self.vet = ServiceProvider.objects.create(name='Downland Vets', provider_type='vet')
        self.user = make_user_with_access('nurse', health='full', horses='view')
        self.client.force_login(self.user)

    def day(self, back):
        return self.today - timedelta(days=back)

    def injury(self, horse=None, name='Cut on the knee', back=5, **more):
        fields = {'kind': 'injury', 'body_part': 'near_fore', 'diagnosed_date': self.day(back), **more}
        return MedicalCondition.objects.create(horse=horse or self.otis, name=name, **fields)

    def visit(self, horse=None, back=0, reason='Lame near fore', **more):
        return VetVisit.objects.create(horse=horse or self.otis, date=self.day(back), reason=reason, **more)

    def visit_data(self, horse=None, **more):
        data = {'horse': (horse or self.otis).pk, 'date': self.today.isoformat(), 'reason': 'Recheck',
                'cost': '0', 'diagnosis': '', 'treatment': '', 'notes': ''}
        data.update(more)
        return data


class ModelTests(Base):
    def test_an_injury_has_its_vet_visits(self):
        cut = self.injury()
        first = self.visit(back=5, condition=cut)
        recheck = self.visit(back=1, condition=cut)
        self.visit(back=2)                                   # for nothing
        self.assertEqual(list(cut.vet_visits.order_by('date')), [first, recheck])

    def test_a_visit_stays_when_its_injury_is_deleted(self):
        cut = self.injury()
        visit = self.visit(condition=cut)
        cut.delete()
        visit.refresh_from_db()
        self.assertIsNone(visit.condition)

    def test_the_label_of_a_condition(self):
        self.assertEqual(condition_label(self.injury(back=5)),
                         f"Cut on the knee (injury, since {self.day(5).day} {self.day(5):%b %Y})")
        self.assertEqual(condition_label(self.injury(name='Old strain', status='resolved')), 'Old strain (injury, resolved)')
        self.assertEqual(condition_label(MedicalCondition.objects.create(horse=self.otis, name='Sweet itch')), 'Sweet itch')

    def test_the_reason_of_a_visit_for_an_injury(self):
        self.assertEqual(reason_for(self.injury()), 'Cut on the knee (near fore)')
        self.assertEqual(reason_for(self.injury(name='Colic', body_part='')), 'Colic')


class MigrationTests(Base):
    """The visits that the injury form made before the link was there."""

    def join(self):
        MIGRATION.join_visits_of_the_injury_form(apps, None)

    def test_the_visit_of_the_injury_form_is_joined(self):
        cut = self.injury()
        made = self.visit(back=5, reason='Cut on the knee (near fore)')
        self.join()
        made.refresh_from_db()
        self.assertEqual(made.condition, cut)

    def test_only_the_exact_visit_is_joined(self):
        self.injury()
        other_day = self.visit(back=4, reason='Cut on the knee (near fore)')
        other_reason = self.visit(back=5, reason='Lame near fore')
        other_horse = self.visit(horse=self.wren, back=5, reason='Cut on the knee (near fore)')
        self.join()
        for visit in (other_day, other_reason, other_horse):
            visit.refresh_from_db()
            self.assertIsNone(visit.condition)

    def test_two_injuries_that_fit_join_nothing(self):
        self.injury()
        self.injury()
        made = self.visit(back=5, reason='Cut on the knee (near fore)')
        self.join()
        made.refresh_from_db()
        self.assertIsNone(made.condition)

    def test_a_visit_that_is_joined_keeps_its_condition(self):
        cut = self.injury()
        other = self.injury(name='Sore back', body_part='back')
        made = self.visit(back=5, reason='Cut on the knee (near fore)', condition=other)
        self.join()
        made.refresh_from_db()
        self.assertEqual(made.condition, other)
        self.assertEqual(cut.vet_visits.count(), 0)


class InjuryFormTests(Base):
    def setUp(self):
        super().setUp()
        self.url = reverse('injury_create', args=[self.otis.pk])

    def post(self, **data):
        payload = {'name': 'Cut on the knee', 'body_part': 'near_fore', 'date': self.today.isoformat(), 'notes': ''}
        payload.update(data)
        return self.client.post(self.url, payload, **POPUP)

    def test_the_visit_that_the_form_makes_is_joined_to_the_injury(self):
        self.assertEqual(self.post(vet_visit='on', vet=self.vet.pk, treatment='Cleaned').status_code, 204)
        cut = MedicalCondition.objects.get()
        visit = VetVisit.objects.get()
        self.assertEqual((visit.condition, visit.reason, visit.vet), (cut, 'Cut on the knee (near fore)', self.vet))

    def test_a_horse_with_no_recorded_visit_has_the_form_as_before(self):
        response = self.client.get(self.url, **POPUP)
        self.assertNotContains(response, 'data-testid="injury-existing-visits"')
        self.assertContains(response, 'A vet saw the horse')
        self.assertNotContains(response, 'that visit is not recorded')

    def test_a_recorded_visit_is_offered(self):
        """What the owner did: the vet visit first, then the injury."""
        visit = self.visit(reason='Lame near fore', vet=self.vet)
        response = self.client.get(self.url, **POPUP)
        self.assertContains(response, 'data-testid="injury-existing-visits"')
        self.assertContains(response, 'Lame near fore · Downland Vets')
        self.assertContains(response, f'name="existing_visits" value="{visit.pk}"')
        # The tick for a new visit says that it is for a visit that is not recorded.
        self.assertContains(response, 'A vet saw the horse, and that visit is not recorded')
        # Not ticked for the person: a wrong link must not be made without a tap.
        self.assertNotContains(response, f'value="{visit.pk}" class="form-checkbox" checked')

    def test_a_tick_joins_the_recorded_visit_and_makes_no_second_one(self):
        visit = self.visit(reason='Lame near fore', cost=Decimal('60.00'))
        response = self.post(existing_visits=[visit.pk])
        self.assertEqual(response.status_code, 204)
        cut = MedicalCondition.objects.get()
        visit.refresh_from_db()
        self.assertEqual((visit.condition, visit.reason, visit.cost), (cut, 'Lame near fore', Decimal('60.00')))
        self.assertEqual(VetVisit.objects.count(), 1)
        page = self.client.get(reverse('horse_detail', args=[self.otis.pk]))
        self.assertContains(page, '1 vet visit joined.')

    def test_a_tick_and_a_new_visit_can_go_together(self):
        visit = self.visit(back=2)
        self.post(existing_visits=[visit.pk], vet_visit='on')
        cut = MedicalCondition.objects.get()
        self.assertEqual(cut.vet_visits.count(), 2)

    def test_what_is_not_offered(self):
        old = self.visit(back=JOIN_WINDOW_DAYS + 1, reason='Old visit')
        joined = self.visit(reason='Joined visit', condition=self.injury(name='Other injury'))
        other_horse = self.visit(horse=self.wren, reason='Visit of Wren')
        self.visit(back=JOIN_WINDOW_DAYS, reason='Edge visit')      # the last day that is offered
        response = self.client.get(self.url, **POPUP)
        self.assertContains(response, 'Edge visit')
        for visit in (old, joined, other_horse):
            self.assertNotContains(response, visit.reason)

    def test_a_visit_of_another_horse_cannot_be_joined_by_a_made_up_request(self):
        self.visit()                                         # so the list is in the form
        theirs = self.visit(horse=self.wren)
        response = self.post(existing_visits=[theirs.pk])
        self.assertEqual(response.status_code, 200)          # the form comes back with a fault
        self.assertFalse(MedicalCondition.objects.exists())
        theirs.refresh_from_db()
        self.assertIsNone(theirs.condition)


class VetVisitFormTests(Base):
    def setUp(self):
        super().setUp()
        self.add_url = reverse('vet_visit_create')

    def test_the_box_lists_the_conditions_of_the_horse_open_ones_first(self):
        resolved = self.injury(name='Old strain', back=1, status='resolved')
        cut = self.injury(back=5)
        itch = MedicalCondition.objects.create(horse=self.otis, name='Sweet itch', diagnosed_date=self.day(90))
        self.injury(horse=self.wren, name='Injury of Wren')
        form = VetVisitForm(initial={'horse': self.otis.pk})
        field = form.fields['condition']
        self.assertEqual(list(field.queryset), [cut, itch, resolved])
        self.assertEqual(field.empty_label, 'Not for an injury or condition')
        self.assertEqual(field.label, 'For an injury or condition')

    def test_the_box_is_always_there_with_a_new_choice(self):
        """With no condition, or no horse yet, the box still offers a new
        injury (docs/INJURY_CARE_PLAN.md, 2.3). Only the horse's own
        conditions are listed."""
        def values(form):
            return [str(value) for value, _ in form.fields['condition'].choices]

        self.assertEqual(values(VetVisitForm(initial={'horse': self.otis.pk})), ['', 'new'])
        cut = self.injury()
        self.assertEqual(values(VetVisitForm()), ['', 'new'])
        self.assertEqual(values(VetVisitForm(initial={'horse': self.wren.pk})), ['', 'new'])
        self.assertEqual(values(VetVisitForm(initial={'horse': self.otis.pk})), ['', str(cut.pk), 'new'])

    def test_in_the_sheet_the_box_is_with_the_first_boxes(self):
        self.injury()
        html = self.client.get(f'{self.add_url}?horse={self.otis.pk}', **POPUP).content.decode()
        self.assertIn('name="condition"', html)
        self.assertLess(html.index('name="condition"'), html.index('data-testid="more-details"'))
        self.assertIn('Not for an injury or condition', html)

    def test_a_new_visit_can_be_for_an_injury(self):
        cut = self.injury()
        response = self.client.post(f'{self.add_url}?horse={self.otis.pk}', self.visit_data(condition=cut.pk), **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(VetVisit.objects.get().condition, cut)

    def test_a_new_visit_can_be_for_nothing(self):
        self.injury()
        self.client.post(f'{self.add_url}?horse={self.otis.pk}', self.visit_data(condition=''), **POPUP)
        self.assertIsNone(VetVisit.objects.get().condition)

    def test_a_condition_of_another_horse_is_refused(self):
        self.injury()
        theirs = self.injury(horse=self.wren, name='Injury of Wren')
        response = self.client.post(f'{self.add_url}?horse={self.otis.pk}', self.visit_data(condition=theirs.pk), **POPUP)
        self.assertContains(response, 'Choose an injury or condition of this horse.')
        self.assertFalse(VetVisit.objects.exists())

    def test_edit_can_join_a_visit_and_take_it_out_again(self):
        cut = self.injury()
        visit = self.visit()
        url = reverse('vet_visit_update', args=[visit.pk])
        self.assertContains(self.client.get(url, **POPUP), 'name="condition"')
        self.client.post(url, self.visit_data(condition=cut.pk, reason='Lame near fore'), **POPUP)
        visit.refresh_from_db()
        self.assertEqual(visit.condition, cut)
        self.client.post(url, self.visit_data(condition='', reason='Lame near fore'), **POPUP)
        visit.refresh_from_db()
        self.assertIsNone(visit.condition)

    def test_a_visit_that_goes_to_another_horse_cannot_keep_the_injury_of_the_first_horse(self):
        cut = self.injury()
        visit = self.visit(condition=cut)
        url = reverse('vet_visit_update', args=[visit.pk])
        # Wren has no condition. The box is always there now, so the form
        # refuses the injury of Otis, as it does when Wren has conditions.
        response = self.client.post(url, self.visit_data(horse=self.wren, condition=cut.pk))
        self.assertContains(response, 'Choose an injury or condition of this horse.')
        # With "Not for an injury or condition" it saves, with no condition.
        response = self.client.post(url, self.visit_data(horse=self.wren, condition=''))
        self.assertEqual(response.status_code, 302)
        visit.refresh_from_db()
        self.assertEqual((visit.horse, visit.condition), (self.wren, None))

    def test_a_visit_cannot_keep_an_injury_of_the_first_horse_when_the_new_horse_has_conditions(self):
        cut = self.injury()
        self.injury(horse=self.wren, name='Injury of Wren')
        visit = self.visit(condition=cut)
        response = self.client.post(
            reverse('vet_visit_update', args=[visit.pk]), self.visit_data(horse=self.wren, condition=cut.pk))
        self.assertContains(response, 'Choose an injury or condition of this horse.')
        visit.refresh_from_db()
        self.assertEqual((visit.horse, visit.condition), (self.otis, cut))


class ConditionMovesTests(Base):
    def test_a_condition_that_goes_to_another_horse_loses_the_visits_of_the_first_horse(self):
        cut = self.injury()
        visit = self.visit(condition=cut)
        response = self.client.post(reverse('condition_update', args=[cut.pk]), {
            'horse': self.wren.pk, 'name': cut.name, 'kind': 'injury', 'body_part': 'near_fore',
            'diagnosed_date': cut.diagnosed_date.isoformat(), 'status': 'active', 'notes': '',
        })
        self.assertEqual(response.status_code, 302)
        cut.refresh_from_db()
        visit.refresh_from_db()
        self.assertEqual((cut.horse, visit.horse, visit.condition), (self.wren, self.otis, None))

    def test_another_change_to_a_condition_keeps_its_visits(self):
        cut = self.injury()
        visit = self.visit(condition=cut)
        self.client.post(reverse('condition_update', args=[cut.pk]), {
            'horse': self.otis.pk, 'name': cut.name, 'kind': 'injury', 'body_part': 'near_fore',
            'diagnosed_date': cut.diagnosed_date.isoformat(), 'status': 'resolved', 'notes': '',
        })
        visit.refresh_from_db()
        self.assertEqual(visit.condition, cut)


class AddFromTheInjuryTests(Base):
    """"Add a vet visit" in the injury pop-out."""

    def setUp(self):
        super().setUp()
        self.cut = self.injury()
        self.url = f"{reverse('vet_visit_create')}?horse={self.otis.pk}&condition={self.cut.pk}"

    def test_the_form_opens_with_the_injury_chosen_and_its_name_as_the_reason(self):
        response = self.client.get(self.url, **POPUP)
        form = response.context['form']
        self.assertEqual((form.initial['condition'], form.initial['reason']), (self.cut.pk, 'Cut on the knee (near fore)'))
        self.assertContains(response, f'<option value="{self.cut.pk}" selected>')

    def test_a_save_shows_the_injury_again_with_the_visit(self):
        response = self.client.post(self.url, self.visit_data(
            condition=self.cut.pk, reason='Recheck', vet=self.vet.pk, treatment='Stitches out'), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['HX-Trigger'], 'popup:changed')
        self.assertContains(response, 'Vet visit recorded.')
        self.assertContains(response, 'data-testid="injury-visit"', count=1)
        self.assertContains(response, 'Stitches out')
        self.assertEqual(VetVisit.objects.get().condition, self.cut)

    def test_a_save_for_nothing_closes_the_sheet_as_a_usual_vet_visit_does(self):
        response = self.client.post(self.url, self.visit_data(condition=''), **POPUP)
        self.assertEqual((response.status_code, response.headers['HX-Trigger']), (204, 'popup:saved'))

    def test_save_and_add_another_gives_a_new_form(self):
        response = self.client.post(self.url, self.visit_data(condition=self.cut.pk, save_and_add='1'), **POPUP)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<form')
        self.assertNotContains(response, 'data-injury=')

    def test_outside_the_sheet_a_save_goes_where_a_vet_visit_goes(self):
        response = self.client.post(self.url, self.visit_data(condition=self.cut.pk))
        self.assertRedirects(response, reverse('horse_detail', args=[self.otis.pk]), fetch_redirect_response=False)
        self.assertEqual(VetVisit.objects.get().condition, self.cut)

    def test_an_injury_of_another_horse_in_the_address_is_ignored(self):
        theirs = self.injury(horse=self.wren, name='Injury of Wren')
        url = f"{reverse('vet_visit_create')}?horse={self.otis.pk}&condition={theirs.pk}"
        form = self.client.get(url, **POPUP).context['form']
        self.assertNotIn('condition', form.initial)
        self.assertNotIn('reason', form.initial)
        for bad in ('abc', '', '999999'):
            response = self.client.get(f"{reverse('vet_visit_create')}?horse={self.otis.pk}&condition={bad}", **POPUP)
            self.assertEqual(response.status_code, 200)


class PopOutTests(Base):
    def setUp(self):
        super().setUp()
        self.cut = self.injury(back=5)
        self.url = reverse('injury_detail', args=[self.cut.pk])
        self.join_url = reverse('injury_visit_join', args=[self.cut.pk])

    def test_it_lists_the_visits_of_the_injury_oldest_first(self):
        self.visit(back=1, reason='Recheck', condition=self.cut, follow_up_date=self.today + timedelta(days=7))
        self.visit(back=5, reason='Cut on the knee (near fore)', condition=self.cut, vet=self.vet, treatment='Cleaned and dressed')
        response = self.client.get(self.url, **POPUP)
        self.assertEqual([visit.date for visit in response.context['visits']], [self.day(5), self.day(1)])
        self.assertContains(response, 'data-testid="injury-visit"', count=2)
        self.assertContains(response, 'Downland Vets')
        self.assertContains(response, 'Cleaned and dressed')
        self.assertContains(response, 'Follow-up:')
        # A reason that only says the name of the injury again is not shown; another reason is.
        self.assertContains(response, 'Recheck')
        self.assertNotContains(response, '<p class="text-sm text-charcoal">Cut on the knee (near fore)</p>', html=True)

    def test_an_injury_with_no_visit_says_so_and_offers_to_add_one(self):
        response = self.client.get(self.url, **POPUP)
        self.assertContains(response, 'No vet visit is joined to this injury.')
        self.assertContains(response, 'data-testid="injury-add-visit"')
        self.assertContains(response, f'?horse={self.otis.pk}&amp;condition={self.cut.pk}')

    def test_it_offers_the_recorded_visits_of_the_horse_from_the_date_of_the_injury(self):
        on_the_day = self.visit(back=5, reason='On the day')
        after = self.visit(back=0, reason='After it')
        self.visit(back=6, reason='Before the injury')
        self.visit(horse=self.wren, reason='Visit of Wren')
        self.visit(reason='Joined to another', condition=self.injury(name='Other'))
        response = self.client.get(self.url, **POPUP)
        self.assertEqual(response.context['loose_visits'], [after, on_the_day])
        self.assertContains(response, 'data-testid="injury-loose-visits"')
        for text in ('Before the injury', 'Visit of Wren', 'Joined to another'):
            self.assertNotContains(response, text)

    def test_join_joins_the_visit_and_shows_the_injury_again(self):
        visit = self.visit(reason='Lame near fore')
        response = self.client.post(self.join_url, {'visit': visit.pk}, **POPUP)
        self.assertEqual(response.headers['HX-Trigger'], 'popup:changed')
        self.assertContains(response, 'Vet visit joined.')
        self.assertContains(response, 'data-testid="injury-visit"', count=1)
        self.assertNotContains(response, 'data-testid="injury-loose-visits"')
        visit.refresh_from_db()
        self.assertEqual(visit.condition, self.cut)

    def test_a_second_tap_changes_nothing(self):
        visit = self.visit()
        self.client.post(self.join_url, {'visit': visit.pk}, **POPUP)
        response = self.client.post(self.join_url, {'visit': visit.pk}, **POPUP)
        self.assertContains(response, 'Nothing changed.')
        self.assertEqual(self.cut.vet_visits.count(), 1)

    def test_join_refuses_what_is_not_a_loose_visit_of_this_horse(self):
        theirs = self.visit(horse=self.wren)
        other = self.injury(name='Other')
        taken = self.visit(condition=other)
        for value in (theirs.pk, taken.pk, 'abc', '', 999999):
            response = self.client.post(self.join_url, {'visit': value}, **POPUP)
            self.assertContains(response, 'Nothing changed.')
        theirs.refresh_from_db()
        taken.refresh_from_db()
        self.assertEqual((theirs.condition, taken.condition), (None, other))

    def test_join_outside_the_sheet_goes_to_the_page_of_the_injury(self):
        visit = self.visit()
        response = self.client.post(self.join_url, {'visit': visit.pk})
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.assertContains(self.client.get(self.url), 'Vet visit joined.')

    def test_join_is_a_post_only(self):
        self.assertEqual(self.client.get(self.join_url).status_code, 405)

    def test_view_on_health_sees_the_visits_and_cannot_change_them(self):
        joined = self.visit(reason='Recheck', condition=self.cut)
        loose = self.visit(reason='Loose visit')
        self.client.force_login(make_user_with_access('groom', health='view', horses='view'))
        response = self.client.get(self.url, **POPUP)
        self.assertContains(response, 'Recheck')
        for text in ('Loose visit', 'data-testid="injury-add-visit"', 'injury-loose-visits', reverse('vet_visit_update', args=[joined.pk])):
            self.assertNotContains(response, text)
        refused = self.client.post(self.join_url, {'visit': loose.pk}, **POPUP)
        self.assertEqual(refused.status_code, 403)
        loose.refresh_from_db()
        self.assertIsNone(loose.condition)

    def test_the_visits_do_not_cost_a_query_each(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.visit(condition=self.cut, vet=self.vet)
        with CaptureQueriesContext(connection) as few:
            self.client.get(self.url, **POPUP)
        for back in range(4):
            self.visit(back=back, condition=self.cut, vet=self.vet)
            self.visit(back=back, vet=self.vet)
        with CaptureQueriesContext(connection) as many:
            self.client.get(self.url, **POPUP)
        self.assertEqual(len(many), len(few))


class WhereItShowsTests(Base):
    def setUp(self):
        super().setUp()
        self.cut = self.injury()
        self.visit(reason='Recheck', condition=self.cut)
        self.visit(reason='Vaccination day')

    def test_the_timeline_names_the_injury_of_a_visit_with_a_link(self):
        response = self.client.get(reverse('horse_detail', args=[self.otis.pk]))
        self.assertContains(response, 'data-testid="visit-condition"', count=1)
        self.assertContains(response, f'hx-get="{reverse("injury_detail", args=[self.cut.pk])}"')

    def test_the_vet_visit_lists_name_it(self):
        for url in (reverse('vet_visit_list'), health_tab_url('vet_visits')):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, 'For Cut on the knee')
