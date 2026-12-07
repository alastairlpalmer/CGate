"""A worming treatment is for an egg count
(docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.12).

The owner said (2 Dec 2026) that an egg count and a worming treatment
are connected: the count is done in and around the time of worming.
Before, they were two records with no link. Now a dose says which egg
count it was for, and the count shows its dose.
"""

from datetime import timedelta

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from core.models import Horse
from core.roles_testutils import make_user_with_access
from health.views import health_tab_url

from .egg_worming import WINDOW_DAYS, count_label, standing_count, standing_counts
from .forms import WormingTreatmentForm
from .models import WormEggCount, WormingTreatment

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}
BOX = 'name="egg_count"'


@override_settings(TRAINING_ENABLED=False)
class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.otis = Horse.objects.create(name='Otis')
        self.wren = Horse.objects.create(name='Wren')
        self.client.force_login(make_user_with_access('nurse', health='full', horses='full'))
        self.add_url = f"{reverse('worming_create')}?horse={self.otis.pk}"

    def day(self, back):
        return self.today - timedelta(days=back)

    def count(self, epg=450, back=4, horse=None):
        return WormEggCount.objects.create(horse=horse or self.otis, date=self.day(back), count=epg)

    def dose(self, back=0, horse=None, **more):
        return WormingTreatment.objects.create(horse=horse or self.otis, date=self.day(back), product_name='Equest', **more)

    def data(self, horse=None, **more):
        data = {'horse': (horse or self.otis).pk, 'date': self.today.isoformat(), 'product_name': 'Equest',
                'active_ingredient': '', 'dose': '', 'administered_by': '', 'next_due_date': '', 'cost': '0', 'notes': ''}
        data.update(more)
        return data

    def add(self, **more):
        return self.client.post(self.add_url, self.data(**more), **POPUP)

    def messages_after(self):
        page = self.client.get(reverse('horse_detail', args=[self.otis.pk]))
        return [str(message) for message in page.context['messages']]


class StandingCountTests(Base):
    """The count that a dose answers: the same rule as the dashboard's."""

    def test_a_high_count_with_no_dose_after_it(self):
        high = self.count(450, back=4)
        self.assertEqual(standing_count(self.otis.pk), high)

    def test_a_low_count_does_not_ask_for_a_dose(self):
        self.count(150, back=4)
        self.assertIsNone(standing_count(self.otis.pk))
        self.assertEqual(standing_count(self.otis.pk), None)
        self.count(200, back=3)                      # 200 is the first count that does
        self.assertEqual(standing_count(self.otis.pk).count, 200)

    def test_a_dose_on_or_after_the_count_answers_it(self):
        self.count(450, back=4)
        self.dose(back=4)
        self.assertIsNone(standing_count(self.otis.pk))

    def test_a_dose_before_the_count_does_not_answer_it(self):
        high = self.count(450, back=4)
        self.dose(back=5)
        self.assertEqual(standing_count(self.otis.pk), high)

    def test_the_newest_high_count_and_not_an_old_one(self):
        self.count(900, back=30)
        newest = self.count(450, back=4)
        self.count(600, back=WINDOW_DAYS + 1, horse=self.wren)
        self.assertEqual(standing_counts([self.otis.pk, self.wren.pk], self.today), {self.otis.pk: newest})

    def test_a_count_after_the_date_of_the_dose_is_not_its_reason(self):
        self.count(450, back=2)
        self.assertIsNone(standing_count(self.otis.pk, on=self.day(3)))

    def test_the_label_of_a_count(self):
        count = self.count(450, back=4)
        self.assertEqual(count_label(count), f"450 EPG, mild · {count.date:%a} {count.date.day} {count.date:%b %Y}")


class WormingFormTests(Base):
    def test_no_box_with_no_recent_count_or_no_horse(self):
        self.assertNotIn('egg_count', WormingTreatmentForm(initial={'horse': self.otis.pk}).fields)
        self.count(450, back=WINDOW_DAYS + 5)
        self.assertNotIn('egg_count', WormingTreatmentForm(initial={'horse': self.otis.pk}).fields)
        self.count(450, back=4)
        self.assertNotIn('egg_count', WormingTreatmentForm().fields)
        self.assertNotIn('egg_count', WormingTreatmentForm(initial={'horse': self.wren.pk}).fields)
        self.assertNotContains(self.client.get(f"{reverse('worming_create')}?horse={self.wren.pk}", **POPUP), BOX)

    def test_the_box_lists_the_recent_counts_of_the_horse_newest_first(self):
        old = self.count(300, back=60)
        new = self.count(450, back=4)
        self.count(700, back=4, horse=self.wren)
        self.count(700, back=WINDOW_DAYS + 5)
        field = WormingTreatmentForm(initial={'horse': self.otis.pk}).fields['egg_count']
        self.assertEqual(list(field.queryset), [new, old])
        self.assertEqual((field.label, field.empty_label), ('For an egg count', 'Not for an egg count'))

    def test_in_the_sheet_the_box_is_with_the_first_boxes(self):
        self.count(450, back=4)
        html = self.client.get(self.add_url, **POPUP).content.decode()
        self.assertIn(BOX, html)
        self.assertLess(html.index(BOX), html.index('data-testid="more-details"'))

    def test_the_high_count_that_the_dose_answers_is_chosen_when_the_form_opens(self):
        """The path from the dashboard: "High egg count", then "Record worming"."""
        high = self.count(450, back=4)
        response = self.client.get(self.add_url, **POPUP)
        self.assertEqual(response.context['form'].initial['egg_count'], high.pk)
        self.assertContains(response, f'<option value="{high.pk}" selected>')

    def test_a_low_count_or_a_count_with_its_dose_is_not_chosen(self):
        self.count(150, back=4)
        response = self.client.get(self.add_url, **POPUP)
        self.assertNotIn('egg_count', response.context['form'].initial)
        self.assertContains(response, BOX)                    # the person can choose it
        self.count(450, back=3)
        self.dose(back=2)
        self.assertNotIn('egg_count', self.client.get(self.add_url, **POPUP).context['form'].initial)

    def test_the_form_shows_the_last_egg_count(self):
        self.count(300, back=120)                             # of any age
        response = self.client.get(self.add_url, **POPUP)
        self.assertContains(response, 'data-testid="last-egg-count"')
        self.assertContains(response, '300 EPG')
        self.assertContains(self.client.get(self.add_url), 'data-testid="last-egg-count"')     # the full page
        other = self.client.get(f"{reverse('worming_create')}?horse={self.wren.pk}", **POPUP)
        self.assertNotContains(other, 'data-testid="last-egg-count"')

    def test_a_dose_is_saved_with_its_count(self):
        high = self.count(450, back=4)
        self.assertEqual(self.add(egg_count=high.pk).status_code, 204)
        dose = WormingTreatment.objects.get()
        self.assertEqual(dose.egg_count, high)
        self.assertEqual(list(high.treatments.all()), [dose])

    def test_a_dose_for_no_count(self):
        self.count(450, back=4)
        self.assertEqual(self.add(egg_count='').status_code, 204)
        self.assertIsNone(WormingTreatment.objects.get().egg_count)

    def test_a_count_after_the_dose_is_refused(self):
        late = self.count(450, back=1)
        response = self.add(date=self.day(3).isoformat(), egg_count=late.pk)
        self.assertContains(response, 'This egg count is after the date of the dose.')
        self.assertFalse(WormingTreatment.objects.exists())

    def test_a_count_of_another_horse_is_refused(self):
        self.count(450, back=4)
        theirs = self.count(700, back=4, horse=self.wren)
        response = self.add(egg_count=theirs.pk)
        self.assertContains(response, 'Choose an egg count of this horse.')
        self.assertFalse(WormingTreatment.objects.exists())

    def test_the_full_page_has_the_box(self):
        high = self.count(450, back=4)
        self.assertContains(self.client.get(self.add_url), BOX)
        response = self.client.post(self.add_url, self.data(egg_count=high.pk))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(WormingTreatment.objects.get().egg_count, high)


class EditTests(Base):
    def setUp(self):
        super().setUp()
        self.high = self.count(450, back=10)
        self.treatment = self.dose(back=8, egg_count=self.high)
        self.url = reverse('worming_update', args=[self.treatment.pk])

    def change(self, **more):
        data = self.data(date=self.day(8).isoformat(), egg_count=self.high.pk)
        data.update(more)
        return self.client.post(self.url, data)

    def reload(self):
        self.treatment.refresh_from_db()
        return self.treatment

    def test_edit_shows_the_count_of_the_dose(self):
        self.assertContains(self.client.get(self.url, **POPUP), f'<option value="{self.high.pk}" selected>')
        self.assertNotContains(self.client.get(self.url, **POPUP), 'data-testid="last-egg-count"')

    def test_an_old_count_stays_in_the_box_of_its_dose(self):
        WormEggCount.objects.filter(pk=self.high.pk).update(date=self.day(WINDOW_DAYS + 20))
        WormingTreatment.objects.filter(pk=self.treatment.pk).update(date=self.day(WINDOW_DAYS + 18))
        self.assertContains(self.client.get(self.url, **POPUP), f'<option value="{self.high.pk}" selected>')

    def test_edit_can_take_the_dose_out_of_the_count(self):
        self.assertEqual(self.change(egg_count='').status_code, 302)
        self.assertIsNone(self.reload().egg_count)

    def test_another_change_keeps_the_count(self):
        self.change(product_name='Pramox')
        self.assertEqual((self.reload().product_name, self.treatment.egg_count), ('Pramox', self.high))

    def test_a_dose_that_goes_to_before_its_count_is_refused(self):
        response = self.change(date=self.day(12).isoformat())
        self.assertContains(response, 'This egg count is after the date of the dose.')
        self.assertEqual(self.reload().date, self.day(8))

    def test_a_dose_that_goes_to_another_horse_loses_the_count(self):
        """Wren has no egg count, so the box is not in the form that is sent."""
        self.assertEqual(self.change(horse=self.wren.pk).status_code, 302)
        self.assertEqual((self.reload().horse, self.treatment.egg_count), (self.wren, None))

    def test_a_dose_stays_when_its_count_is_deleted(self):
        self.high.delete()
        self.assertIsNone(self.reload().egg_count)


class EggCountFormTests(Base):
    def setUp(self):
        super().setUp()
        self.count_url = f"{reverse('egg_count_create')}?horse={self.otis.pk}"

    def count_data(self, **more):
        data = {'horse': self.otis.pk, 'date': self.today.isoformat(), 'count': '450', 'lab_name': '',
                'sample_type': 'fec', 'cost': '0', 'notes': ''}
        data.update(more)
        return data

    def test_the_form_shows_the_last_dose(self):
        self.dose(back=40)
        response = self.client.get(self.count_url, **POPUP)
        self.assertContains(response, 'data-testid="last-worming"')
        self.assertContains(response, 'Equest')
        self.assertContains(self.client.get(self.count_url), 'data-testid="last-worming"')
        other = self.client.get(f"{reverse('egg_count_create')}?horse={self.wren.pk}", **POPUP)
        self.assertNotContains(other, 'data-testid="last-worming"')

    def test_a_high_count_says_that_the_horse_needs_worming(self):
        self.assertEqual(self.client.post(self.count_url, self.count_data(), **POPUP).status_code, 204)
        said = self.messages_after()
        self.assertTrue(any('450 EPG is 200 or more: Otis needs worming.' in message for message in said), said)

    def test_a_low_count_does_not(self):
        self.client.post(self.count_url, self.count_data(count='150'), **POPUP)
        self.assertEqual(self.messages_after(), ['Egg count recorded successfully.'])

    def test_then_the_worming_form_chooses_that_count(self):
        self.client.post(self.count_url, self.count_data(), **POPUP)
        form = self.client.get(self.add_url, **POPUP).context['form']
        self.assertEqual(form.initial['egg_count'], WormEggCount.objects.get().pk)

    def test_a_count_that_goes_to_another_horse_or_after_its_dose_loses_the_dose(self):
        for change in ({'horse': self.wren.pk}, {'date': self.today.isoformat()}):
            with self.subTest(change=change):
                WormingTreatment.objects.all().delete()
                WormEggCount.objects.all().delete()
                high = self.count(450, back=6)
                dose = self.dose(back=3, egg_count=high)
                url = reverse('egg_count_update', args=[high.pk])
                response = self.client.post(url, self.count_data(**{'date': self.day(6).isoformat(), **change}))
                self.assertEqual(response.status_code, 302)
                dose.refresh_from_db()
                self.assertIsNone(dose.egg_count)

    def test_another_change_to_a_count_keeps_its_dose(self):
        high = self.count(450, back=6)
        dose = self.dose(back=3, egg_count=high)
        self.client.post(reverse('egg_count_update', args=[high.pk]), self.count_data(date=self.day(6).isoformat(), count='500'))
        dose.refresh_from_db()
        self.assertEqual(dose.egg_count, high)


class SeveralHorsesTests(Base):
    """"Record for several horses": each dose is joined by itself."""

    def test_each_dose_is_joined_to_the_high_count_of_its_horse(self):
        high = self.count(450, back=4)
        self.count(150, back=4, horse=self.wren)               # low: not a reason for a dose
        response = self.client.post(reverse('bulk_health_apply'), {
            'action_type': 'worming', 'horse_ids': [self.otis.pk, self.wren.pk],
            'date': self.today.isoformat(), 'product_name': 'Equest',
        }, **POPUP)
        self.assertIn(response.status_code, (200, 204, 302), response.content[:300])
        doses = {dose.horse: dose.egg_count for dose in WormingTreatment.objects.all()}
        self.assertEqual(doses, {self.otis: high, self.wren: None})

    def test_a_count_after_the_date_of_the_doses_is_not_joined(self):
        self.count(450, back=1)
        self.client.post(reverse('bulk_health_apply'), {
            'action_type': 'worming', 'horse_ids': [self.otis.pk],
            'date': self.day(3).isoformat(), 'product_name': 'Equest',
        }, **POPUP)
        self.assertIsNone(WormingTreatment.objects.get().egg_count)


class WhereItShowsTests(Base):
    def setUp(self):
        super().setUp()
        self.high = self.count(450, back=6)
        self.treatment = self.dose(back=3, egg_count=self.high)
        self.count(100, back=40)
        self.dose(back=60)

    def test_the_timeline_joins_the_two_rows(self):
        response = self.client.get(reverse('horse_detail', args=[self.otis.pk]))
        self.assertContains(response, 'data-testid="worming-count"', count=1)
        self.assertContains(response, f'For the egg count of {self.high.date.day} {self.high.date:%b}: 450 EPG')
        self.assertContains(response, 'data-testid="count-dose"', count=1)
        self.assertContains(response, f'Wormed {self.treatment.date.day} {self.treatment.date:%b %Y}: Equest')

    def test_the_lists_of_health_say_it(self):
        for url in (reverse('worming_list'), health_tab_url('worming')):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), 'For the egg count of')
        for url in (reverse('egg_count_list'), health_tab_url('egg_counts')):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), 'Wormed ')

    def test_the_overview_leaves_egg_counts_to_their_list(self):
        # Egg counts are routine tracking: the Health overview gives them
        # one line under Active conditions (health/test_health_overview.py),
        # and this count has its dose, so there is no line.
        response = self.client.get(reverse('health_dashboard'))
        self.assertNotContains(response, 'data-testid="count-dose"')
        self.assertNotContains(response, '450 EPG')

    def test_more_records_do_not_make_more_queries(self):
        for url in (reverse('worming_list'), reverse('egg_count_list')):
            with self.subTest(url=url):
                with CaptureQueriesContext(connection) as few:
                    self.client.get(url)
                for back in range(11, 16):
                    self.dose(back=back - 1, egg_count=self.count(300, back=back))
                with CaptureQueriesContext(connection) as many:
                    self.client.get(url)
                self.assertEqual(len(many), len(few))

    def test_the_dashboard_rule_is_the_same(self):
        """A joined dose is on or after its count, so the count is answered there also."""
        self.assertIsNone(standing_count(self.otis.pk))
