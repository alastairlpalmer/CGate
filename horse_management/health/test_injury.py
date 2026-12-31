"""An injury: the kind and the body part on a condition, and the one form
that records an injury (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.6)."""

from datetime import timedelta

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from billing.models import ServiceProvider
from core.models import Horse
from core.roles_testutils import make_user_with_access
from training import board, services
from training.models import Activity, HorseTraining, Lot, WorkType

from . import injury
from .models import MedicalCondition, VetVisit

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.kestrel = Horse.objects.create(name='Kestrel')
        self.user = make_user_with_access('trainer', training='full', horses='view', health='full')
        self.client.force_login(self.user)
        self.url = reverse('injury_create', args=[self.kestrel.pk])
        self.canter = WorkType.objects.create(name='Canter', kind='ridden', effort=2)
        self.lot = Lot.objects.create(name='1st lot', usual_work_type=self.canter)

    def day(self, back):
        return self.today - timedelta(days=back)

    def in_work_on_boards(self):
        """In a lot, with a board today and a board tomorrow."""
        services.add_to_lot(self.lot, [self.kestrel])
        board.start_board(self.today, user=self.user, source='lots')
        board.start_board(self.today + timedelta(days=1), user=self.user, source='lots')

    def post(self, **data):
        payload = {'name': 'Tendon strain', 'body_part': 'near_fore', 'date': self.today.isoformat(),
                   'notes': '', 'status': 'box_rest', 'not_worked': 'on'}
        payload.update(data)
        return self.client.post(self.url, payload, **POPUP)


class KindTests(Base):
    def test_a_condition_has_a_kind_and_a_body_part(self):
        old = MedicalCondition.objects.create(horse=self.kestrel, name='Sweet itch')
        self.assertEqual((old.kind, old.body_part, old.kind_label, old.is_injury), ('other', '', 'Condition', False))
        new = MedicalCondition.objects.create(horse=self.kestrel, name='Cut', kind='injury', body_part='off_hind')
        self.assertEqual((new.kind_label, new.get_body_part_display(), new.is_injury), ('Injury', 'Off hind', True))

    def test_the_condition_form_takes_them(self):
        response = self.client.post(reverse('condition_create'), {
            'horse': self.kestrel.pk, 'name': 'Colic', 'kind': 'illness', 'body_part': '', 'status': 'active', 'notes': '',
        }, **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(MedicalCondition.objects.get().kind, 'illness')

    def test_a_form_that_sends_no_kind_records_other(self):
        response = self.client.post(reverse('condition_create'), {
            'horse': self.kestrel.pk, 'name': 'Sweet itch', 'status': 'active', 'notes': '',
        }, **POPUP)
        self.assertEqual(response.status_code, 204)
        self.assertEqual(MedicalCondition.objects.get().kind, 'other')

    def test_the_conditions_list_filters_by_kind(self):
        MedicalCondition.objects.create(horse=self.kestrel, name='Sweet itch')
        MedicalCondition.objects.create(horse=self.kestrel, name='Tendon strain', kind='injury', body_part='near_fore')
        response = self.client.get(reverse('health_dashboard'), {'type': 'conditions', 'kind': 'injury'})
        self.assertEqual([c.name for c in response.context['conditions']], ['Tendon strain'])
        self.assertContains(response, 'Near fore')
        everything = self.client.get(reverse('health_dashboard'), {'type': 'conditions', 'kind': 'nonsense'})
        self.assertEqual(len(everything.context['conditions']), 2)

    def test_the_horse_page_names_an_injury(self):
        MedicalCondition.objects.create(horse=self.kestrel, name='Tendon strain', kind='injury',
                                        body_part='near_fore', diagnosed_date=self.today)
        response = self.client.get(reverse('horse_detail', args=[self.kestrel.pk]))
        self.assertContains(response, 'Injury')
        self.assertContains(response, 'Near fore')
        self.assertContains(response, reverse('injury_create', args=[self.kestrel.pk]))


class InjuryFormTests(Base):
    def test_one_save_does_every_step(self):
        self.in_work_on_boards()
        vet = ServiceProvider.objects.create(name='Tim Vet', provider_type='vet')
        response = self.post(notes='Heat and swelling.', review_on=(self.today + timedelta(days=7)).isoformat(),
                             vet_visit='on', vet=vet.pk, treatment='Cold hosing.',
                             follow_up_date=(self.today + timedelta(days=5)).isoformat())
        self.assertEqual(response.status_code, 204)
        condition = MedicalCondition.objects.get()
        self.assertEqual(
            (condition.kind, condition.body_part, condition.status, condition.diagnosed_date, condition.notes),
            ('injury', 'near_fore', 'active', self.today, 'Heat and swelling.'))
        visit = VetVisit.objects.get()
        self.assertEqual((visit.vet, visit.reason, visit.treatment, visit.cost), (vet, 'Tendon strain (near fore)', 'Cold hosing.', 0))
        self.assertIsNone(visit.extra_charge)                    # no cost, so no charge
        status = HorseTraining.objects.get(horse=self.kestrel)
        self.assertEqual((status.status, status.status_since, status.review_on, status.notes),
                         ('box_rest', self.today, self.today + timedelta(days=7), 'Tendon strain, near fore'))
        today_row = Activity.objects.get(horse=self.kestrel, date=self.today)
        self.assertEqual((today_row.status, today_row.reason), ('not_done', 'unsound'))
        self.assertFalse(Activity.objects.filter(horse=self.kestrel, date__gt=self.today).exists())   # off tomorrow's board

    def test_the_form_shows_the_three_parts(self):
        self.in_work_on_boards()
        response = self.client.get(self.url, **POPUP)
        for text in ('What is the injury?', 'Part of the body', 'Training status from this date', 'Now: In work.',
                     'A vet saw the horse', 'Record the injury'):
            self.assertContains(response, text)
        self.assertEqual(response.context['initial_status'], 'box_rest')

    def test_a_horse_that_is_not_in_work_keeps_its_status_by_default(self):
        response = self.client.get(self.url, **POPUP)
        self.assertEqual(response.context['initial_status'], '')
        self.assertContains(response, 'Now: Not in training.')

    def test_no_change_keeps_the_status_and_the_later_boards(self):
        self.in_work_on_boards()
        self.post(status='')
        self.assertEqual(HorseTraining.objects.get(horse=self.kestrel).status, 'in_work')
        self.assertEqual(Activity.objects.get(horse=self.kestrel, date=self.today).status, 'not_done')
        self.assertTrue(Activity.objects.filter(horse=self.kestrel, date__gt=self.today, status='planned').exists())

    def test_light_work_keeps_the_horse_on_the_boards(self):
        self.in_work_on_boards()
        self.post(status='light', not_worked='')
        self.assertEqual(HorseTraining.objects.get(horse=self.kestrel).status, 'light')
        self.assertEqual(Activity.objects.filter(horse=self.kestrel, status='planned').count(), 2)

    def test_work_already_done_stays_done(self):
        self.in_work_on_boards()
        services.mark_done([Activity.objects.get(horse=self.kestrel, date=self.today).pk], user=self.user)
        self.post()
        self.assertEqual(Activity.objects.get(horse=self.kestrel, date=self.today).status, 'done')

    def test_an_injury_from_two_days_ago_marks_the_work_since_then(self):
        services.add_to_lot(self.lot, [self.kestrel])
        for back in (3, 2, 1):
            board.start_board(self.day(back), user=self.user, source='lots')
        self.post(date=self.day(2).isoformat())
        by_day = {a.date: (a.status, a.reason) for a in Activity.objects.filter(horse=self.kestrel)}
        self.assertEqual(by_day[self.day(3)], ('planned', ''))                 # before the injury: not changed
        self.assertEqual(by_day[self.day(2)], ('not_done', 'unsound'))
        self.assertEqual(by_day[self.day(1)], ('not_done', 'unsound'))
        self.assertEqual(HorseTraining.objects.get(horse=self.kestrel).status_since, self.day(2))

    def test_no_vet_tick_makes_no_vet_visit(self):
        self.post(treatment='Left in the box by mistake.', follow_up_date='')
        self.assertFalse(VetVisit.objects.exists())

    def test_the_dates_are_checked(self):
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        self.assertContains(self.post(date=tomorrow), 'An injury cannot have a date after today.')
        self.assertContains(self.post(review_on=self.today.isoformat()),
                            'The review date must be after the date of the injury.')
        self.assertContains(self.post(vet_visit='on', follow_up_date=self.today.isoformat()),
                            'The follow-up date must be after the date of the injury.')
        self.assertFalse(MedicalCondition.objects.exists())

    def test_a_fault_in_one_part_saves_no_part(self):
        self.in_work_on_boards()

        def broken(*args, **kwargs):
            raise RuntimeError('the boards failed')

        original = board.apply_status_to_boards
        board.apply_status_to_boards = broken
        try:
            with self.assertRaises(RuntimeError):
                injury.record_injury(
                    self.kestrel, {'name': 'Cut', 'date': self.today, 'status': 'box_rest', 'not_worked': True},
                    user=self.user, with_training=True)
        finally:
            board.apply_status_to_boards = original
        self.assertFalse(MedicalCondition.objects.exists())
        self.assertEqual(HorseTraining.objects.get(horse=self.kestrel).status, 'in_work')
        self.assertEqual(Activity.objects.get(horse=self.kestrel, date=self.today).status, 'planned')

    def test_the_page_form_works_with_no_script(self):
        response = self.client.post(self.url, {'name': 'Cut', 'date': self.today.isoformat(), 'status': ''})
        self.assertRedirects(response, reverse('horse_detail', args=[self.kestrel.pk]), fetch_redirect_response=False)
        self.assertEqual(self.client.get(self.url).status_code, 200)


class AccessTests(Base):
    def test_health_view_cannot_record_an_injury(self):
        self.client.force_login(make_user_with_access('lad', training='full', health='view', horses='view'))
        self.assertIn(self.client.get(self.url).status_code, (302, 403))
        self.assertIn(self.post().status_code, (302, 403))
        self.assertFalse(MedicalCondition.objects.exists())

    def test_with_no_training_access_the_form_is_the_health_part(self):
        self.in_work_on_boards()
        self.client.force_login(make_user_with_access('office', health='full', horses='view'))
        response = self.client.get(self.url, **POPUP)
        self.assertNotContains(response, 'Training status from this date')
        self.assertContains(response, 'A vet saw the horse')
        self.post()                                              # the training inputs are not read
        self.assertEqual(MedicalCondition.objects.get().kind, 'injury')
        self.assertEqual(HorseTraining.objects.get(horse=self.kestrel).status, 'in_work')
        self.assertEqual(Activity.objects.get(horse=self.kestrel, date=self.today).status, 'planned')

    @override_settings(TRAINING_ENABLED=False)
    def test_with_training_off_the_form_is_the_health_part(self):
        response = self.client.get(self.url, **POPUP)
        self.assertNotContains(response, 'Training status from this date')
        self.assertEqual(self.post().status_code, 204)
        self.assertEqual(MedicalCondition.objects.get().name, 'Tendon strain')

    def test_the_board_and_the_profile_offer_the_form(self):
        self.in_work_on_boards()
        self.assertContains(self.client.get(reverse('training_board')), self.url)
        self.assertContains(self.client.get(reverse('training_horse_profile', args=[self.kestrel.pk])), self.url)

    def test_a_role_with_no_health_is_not_offered_it(self):
        self.in_work_on_boards()
        self.client.force_login(make_user_with_access('rider', training='full', horses='view'))
        self.assertNotContains(self.client.get(reverse('training_board')), self.url)
        self.assertNotContains(self.client.get(reverse('training_horse_profile', args=[self.kestrel.pk])), self.url)
