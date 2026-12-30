"""The board, the plan and the messages say what is true (nightly check of 30 December 2026)."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from billing.models import ExtraCharge
from core.models import Horse
from core.roles_testutils import make_user_with_access

from . import board, plan, planner, services
from .models import Activity, Lot
from .test_planner import Base


class LeadsTests(Base):
    """Sam rides Ballybrook in the 1st lot, and Red Kite and Quill in the 2nd."""

    def setUp(self):
        super().setUp()
        kite = self.row('Red Kite')
        planner.place(self.today, user=self.user, activity=kite, lot_day=self.lot2, who=str(self.sam.pk), position=0)
        services.mark_not_done([kite], Activity.Reason.UNSOUND, user=self.user)

    def test_the_shared_text_puts_the_other_horse_in_its_own_lot(self):
        text = self.page(view='rider').context['share_text']
        self.assertIn('Sam: 1st lot Ballybrook · 2nd lot Quill', text)
        self.assertNotIn('leads', text)

    def test_a_second_horse_that_goes_out_is_still_led(self):
        services.mark_planned([self.row('Red Kite')], user=self.user)
        self.assertIn('2nd lot Red Kite, leads Quill', self.page(view='rider').context['share_text'])


class ArchivedRiderTests(Base):
    def setUp(self):
        super().setUp()
        self.tomorrow = self.today + timedelta(days=1)
        self.client.post(reverse('training_setup_archive', args=['rider', self.sam.pk]))

    def riders(self, day):
        return {row.horse.name: row.rider for row in Activity.objects.filter(date=day)}

    def test_a_new_board_does_not_use_an_archived_rider(self):
        for days, source in ((1, 'lots'), (2, 'week_plan'), (3, 'copy')):
            day = self.today + timedelta(days=days)
            if source == 'copy':        # the board of today, which has Sam
                Activity.objects.filter(date__gt=self.today).delete()
                board.LotDay.objects.filter(date__gt=self.today).delete()
            with self.subTest(source):
                board.start_board(day, user=self.user, source=source)
                self.assertEqual(self.riders(day), {'Ballybrook': None, 'Quill': None, 'Red Kite': self.jo})

    def test_a_record_that_has_the_rider_keeps_them(self):
        self.assertEqual(self.riders(self.today)['Quill'], self.sam)

    def test_a_rider_who_is_back_is_used_again(self):
        self.client.post(reverse('training_setup_archive', args=['rider', self.sam.pk]))
        board.start_board(self.tomorrow, user=self.user, source='lots')
        self.assertEqual(self.riders(self.tomorrow)['Quill'], self.sam)


class ChangeHorseTests(Base):
    def change(self, row, **values):
        data = {'horse': row.horse_id, 'date': row.date.isoformat(), 'work_type': row.work_type_id,
                'status': row.status, **values}
        return self.client.post(reverse('training_activity_update', args=[row.pk]), data)

    def test_a_horse_that_is_in_the_lot_already_gives_a_message(self):
        row = self.row('Ballybrook')
        response = self.change(row, horse=self.horses['Red Kite'].pk)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], 'horse', 'Red Kite is already in 1st lot on this date.')

    def test_another_horse_or_another_date_is_saved(self):
        spare = Horse.objects.create(name='Spare')
        row = self.row('Ballybrook')
        self.assertEqual(self.change(row, horse=spare.pk).status_code, 302)
        row.refresh_from_db()
        self.assertEqual((row.horse, row.lot_day), (spare, self.lot1))
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        self.assertEqual(self.change(row, horse=self.horses['Red Kite'].pk, date=tomorrow).status_code, 302)
        row.refresh_from_db()
        self.assertEqual((row.horse, row.lot_day), (self.horses['Red Kite'], None))


class PlanTests(Base):
    def test_a_lot_for_one_day_is_not_the_usual_work_of_the_other_days(self):
        monday = self.today - timedelta(days=self.today.weekday()) + timedelta(days=7)
        light = Lot.objects.create(name='Light', usual_work_type=self.hack, one_day=True)
        board.add_lot_to_board(light, monday, user=self.user)
        columns = plan.build(monday, today=self.today)['columns']
        cells = [next(cell for cell in column['cells'] if cell['lot'] == light) for column in columns]
        self.assertIn('lot_day', cells[0])
        self.assertTrue(all(cell.get('off') and not cell.get('usual') for cell in cells[1:]))
        self.assertTrue(all(column['can_start'] for column in columns[1:]))


class NoOwnerTests(Base):
    """A priced session of a horse with no owner makes no charge, and the
    office must know (module plan, P5)."""

    WARNING = 'No training charge made for 1 horse: no current owner to bill.'

    def setUp(self):
        super().setUp()
        self.canter.price = self.hack.price = Decimal('25.00')
        self.canter.save()
        self.hack.save()
        self.office = make_user_with_access('office', training='full', charges='view', horses='full', health='full')

    def said(self, url, data, user=None):
        self.client.force_login(user or self.office)
        said = [str(m) for m in get_messages(self.client.post(url, data).wsgi_request)]
        self.assertFalse(ExtraCharge.objects.exists())
        return said

    def test_done_on_one_row(self):
        url = reverse('training_activity_mark', args=[self.row('Quill').pk])
        self.assertIn(self.WARNING, self.said(url, {'action': 'done'}))

    def test_a_person_who_cannot_see_charges_is_not_told(self):
        url = reverse('training_activity_mark', args=[self.row('Quill').pk])
        self.assertNotIn(self.WARNING, self.said(url, {'action': 'done'}, user=self.user))

    def test_done_in_the_log(self):
        self.assertIn(self.WARNING, self.said(
            reverse('training_log_mark'), {'action': 'done', 'ids': [self.row('Quill').pk]}))

    def test_a_horse_added_to_a_lot_that_is_done(self):
        board.LotDay.objects.filter(pk=self.lot2.pk).update(status='done')
        self.assertIn(self.WARNING, self.said(
            reverse('training_lot_day_horses', args=[self.lot2.pk]), {'horses': [Horse.objects.create(name='Spare').pk]}))

    def test_the_same_work_for_many_horses(self):
        self.assertIn(self.WARNING, self.said(reverse('bulk_health_apply'), {
            'action_type': 'training', 'horse_ids': [self.horses['Quill'].pk], 'date': timezone.localdate().isoformat(),
            'work_type': self.hack.pk, 'status': 'done'}))
