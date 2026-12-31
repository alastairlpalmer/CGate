"""A date with no board: the preview of what Start makes, and the Start
card (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.4).

The preview and ``start_board`` use one plan and the same row builders.
The first tests prove it for each way to start: the preview of a date is
compared with the board that Start then makes for it.
"""

from datetime import time, timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from core.models import Horse
from core.roles_testutils import make_user_with_access

from . import board, services
from .models import (
    Activity, HorseTraining, Lot, LotDay, LotWeekPlan, Rider, TrainingSettings, Venue, WorkType,
)

ROW = ('horse_id', 'work_type_id', 'venue_id', 'follows_lot', 'rider_id', 'rider_is_owner', 'gear',
       'minutes', 'effort', 'position', 'status')


def lot_shape(lot_day, rows):
    return (
        lot_day.lot.name, lot_day.work_type.name, lot_day.venue_id, lot_day.start_time, lot_day.notes,
        [tuple(getattr(row, name) for name in ROW) for row in rows],
    )


class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.canter = WorkType.objects.create(name='Canter', kind='ridden', effort=2)
        self.walk = WorkType.objects.create(name='Walk', kind='ridden', effort=1)
        self.gallop = Venue.objects.create(name='Woodchip gallop', surface='woodchip')
        self.sam = Rider.objects.create(name='Sam')
        self.first = Lot.objects.create(name='1st lot', usual_work_type=self.canter, usual_time=time(7, 30), position=0)
        self.second = Lot.objects.create(name='2nd lot', usual_work_type=self.walk, position=1)
        self.user = make_user_with_access('trainer', training='full', horses='view')
        self.client.force_login(self.user)
        self.kestrel, self.quill, self.wren, self.alder = (
            Horse.objects.create(name=n) for n in ('Kestrel', 'Quill', 'Wren', 'Alder'))
        services.add_to_lot(self.first, [self.kestrel, self.quill])
        services.add_to_lot(self.second, [self.wren, self.alder])
        services.set_defaults(self.kestrel, rider=self.sam, gear='Martingale')
        services.set_defaults(self.wren, rider_is_owner=True)
        services.set_status(self.alder, HorseTraining.Status.BOX_REST)      # in a lot, not on a board

    def page(self, day=None, **params):
        url = reverse('training_board_day', args=[day.isoformat()]) if day else reverse('training_board')
        return self.client.get(url, params)


class PreviewIsWhatStartMakesTests(Base):
    def check(self, day, source):
        preview = board.preview_board(day, source)
        self.assertFalse(LotDay.objects.filter(date=day).exists())      # the preview saved nothing
        self.assertFalse(Activity.objects.filter(date=day).exists())
        expected = [lot_shape(lot_day, lot_day.rows) for lot_day in preview.lot_days]
        result = board.start_board(day, user=self.user, source=source)
        made = [
            lot_shape(lot_day, lot_day.activities.order_by('position', 'pk'))
            for lot_day in board.board_days(day)
        ]
        self.assertEqual(expected, made)
        self.assertEqual(preview.source, result.source)
        self.assertEqual(preview.horse_count, Activity.objects.filter(date=day).count())
        return preview

    def test_from_the_lots(self):
        preview = self.check(self.today, 'lots')
        self.assertEqual([len(lot_day.rows) for lot_day in preview.lot_days], [2, 1])
        kestrel = preview.lot_days[0].rows[0]
        self.assertEqual((kestrel.horse.name, kestrel.who, kestrel.gear), ('Kestrel', 'Sam', 'Martingale'))
        self.assertEqual(preview.lot_days[1].rows[0].who, 'The owner')
        self.assertEqual(preview.off, [('Alder', 'Box rest')])

    def test_from_the_week_plan(self):
        LotWeekPlan.objects.create(lot=self.first, weekday=self.today.weekday(), work_type=self.walk, venue=self.gallop)
        LotWeekPlan.objects.create(lot=self.second, weekday=self.today.weekday(), no_lot=True)
        preview = self.check(self.today, 'week_plan')
        self.assertEqual([(ld.lot.name, ld.work_type.name, ld.venue.name) for ld in preview.lot_days],
                         [('1st lot', 'Walk', 'Woodchip gallop')])
        self.assertIn('2nd lot', preview.note)

    def test_copy_the_last_board(self):
        yesterday = self.today - timedelta(days=1)
        board.start_board(yesterday, user=self.user, source='lots')
        old = LotDay.objects.get(date=yesterday, lot=self.first)
        board.set_lot_work(old, work_type=self.walk, start_time=time(8, 0), notes='Two steady canters.',
                           venue=self.gallop, user=self.user)
        # A horse's own work, a new lot since, a horse now off the board, and
        # a lot whose work type is archived now.
        Activity.objects.filter(horse=self.quill, date=yesterday).update(
            work_type=self.canter, follows_lot=False, minutes=20, effort=3, gear='Boots')
        third = Lot.objects.create(name='3rd lot', usual_work_type=self.canter, position=2)
        services.add_to_lot(third, [Horse.objects.create(name='Sorrel')])
        services.set_status(self.wren, HorseTraining.Status.RESTING)
        WorkType.objects.filter(pk=self.walk.pk).update(is_active=False)
        preview = self.check(self.today, 'copy')
        self.assertEqual(preview.copy_from, yesterday)
        quill = next(row for row in preview.lot_days[0].rows if row.horse_id == self.quill.pk)
        self.assertEqual((quill.follows_lot, quill.work_type, quill.minutes), (False, self.canter, 20))
        self.assertEqual([len(lot_day.rows) for lot_day in preview.lot_days], [2, 0, 1])

    def test_empty(self):
        preview = self.check(self.today, 'empty')
        self.assertEqual([len(lot_day.rows) for lot_day in preview.lot_days], [0, 0])
        self.assertEqual(preview.off, [])

    def test_copy_with_no_earlier_board_starts_from_the_lots(self):
        preview = self.check(self.today, 'copy')
        self.assertEqual(preview.source, 'lots')

    def test_a_week_plan_with_no_lots_that_day_makes_nothing(self):
        for lot in (self.first, self.second):
            LotWeekPlan.objects.create(lot=lot, weekday=self.today.weekday(), no_lot=True)
        preview = board.preview_board(self.today, 'week_plan')
        self.assertTrue(preview.nothing)
        self.assertEqual(preview.lot_days, [])
        self.assertFalse(board.start_board(self.today, user=self.user, source='week_plan').created)

    def test_the_queries_do_not_grow_with_the_horses(self):
        # 8: one is the horses already on the board in no lot (planner phase 3).
        with self.assertNumQueries(8):
            board.preview_board(self.today, 'lots')
        services.add_to_lot(self.second, [Horse.objects.create(name=f'Horse {i}') for i in range(25)])
        with self.assertNumQueries(8):
            board.preview_board(self.today, 'lots')

    def add_lots(self, count):
        for number in range(count):
            lot = Lot.objects.create(name=f'Extra {number}', usual_work_type=self.canter, position=5 + number)
            services.add_to_lot(lot, [Horse.objects.create(name=f'Extra {number}.{i}') for i in range(2)])

    def test_the_queries_do_not_grow_with_the_lots(self):
        self.add_lots(8)
        with self.assertNumQueries(8):
            preview = board.preview_board(self.today, 'lots')
        self.assertEqual([len(lot_day.rows) for lot_day in preview.lot_days], [2, 1] + [2] * 8)

    def test_new_lots_on_a_copied_board_do_not_add_queries(self):
        board.start_board(self.today - timedelta(days=1), user=self.user, source='lots')
        self.add_lots(1)
        with CaptureQueriesContext(connection) as one:
            board.preview_board(self.today, 'copy')
        Lot.objects.filter(name__startswith='Extra').update(name='First extra')
        self.add_lots(8)
        with self.assertNumQueries(len(one)):
            board.preview_board(self.today, 'copy')

    def test_the_page_of_a_copied_board_does_not_read_each_venue(self):
        yesterday = self.today - timedelta(days=1)
        board.start_board(yesterday, user=self.user, source='lots')
        self.page(self.today, source='copy')
        with CaptureQueriesContext(connection) as none:
            self.page(self.today, source='copy')
        LotDay.objects.filter(date=yesterday).update(venue=self.gallop)
        with self.assertNumQueries(len(none)):
            response = self.page(self.today, source='copy')
        self.assertContains(response, 'Woodchip gallop')

    def test_the_page_of_a_started_board_does_not_read_each_venue(self):
        board.start_board(self.today, user=self.user, source='lots')
        self.page()
        with CaptureQueriesContext(connection) as none:
            self.page()
        LotDay.objects.filter(date=self.today).update(venue=self.gallop)
        with self.assertNumQueries(len(none)):
            response = self.page()
        self.assertContains(response, 'Woodchip gallop')


class StartCardTests(Base):
    def test_the_page_shows_what_the_board_starts_with(self):
        response = self.page()
        self.assertContains(response, f"No board for {self.today:%a} {self.today.day} {self.today:%b} yet.")
        for name in ('Kestrel', 'Quill', 'Wren', 'Martingale', 'The owner', 'Not started'):
            self.assertContains(response, name)
        self.assertContains(response, 'In a lot, but not in work')
        self.assertContains(response, '<input type="hidden" name="source" value="lots">', html=True)
        self.assertContains(response, 'Start the board')
        self.assertFalse(LotDay.objects.exists())               # principle 5.3
        self.assertFalse(TrainingSettings.objects.exists())

    def test_each_way_to_start_is_a_link_and_the_usual_way_is_marked(self):
        response = self.page()
        self.assertEqual([s['value'] for s in response.context['start_sources'] if s['usual']], ['lots'])
        for value in ('week_plan', 'lots', 'empty'):
            self.assertContains(response, f'href="?source={value}"')
        self.assertNotContains(response, 'href="?source=copy"')         # no earlier board
        self.assertContains(response, 'Copy the last board (there is none yet)')

    def test_a_chosen_way_changes_the_preview_and_what_start_sends(self):
        response = self.page(source='empty')
        self.assertEqual(response.context['preview'].source, 'empty')
        # The name is in the list to choose from, but not in a lot.
        self.assertEqual([lot_day.rows for lot_day in response.context['preview'].lot_days], [[], []])
        self.assertNotContains(response, reverse('training_horse_profile', args=[self.kestrel.pk]))
        self.assertContains(response, '<input type="hidden" name="source" value="empty">', html=True)
        self.client.post(reverse('training_board_start', args=[self.today.isoformat()]), {'source': 'empty'})
        self.assertEqual(LotDay.objects.filter(date=self.today).count(), 2)
        self.assertFalse(Activity.objects.exists())

    def test_copy_names_the_board_it_copies(self):
        yesterday = self.today - timedelta(days=1)
        board.start_board(yesterday, user=self.user, source='lots')
        response = self.page(source='copy')
        self.assertContains(response, f"Copy {yesterday:%a} {yesterday.day} {yesterday:%b}")
        self.assertEqual(response.context['preview'].source, 'copy')

    def test_a_source_that_is_not_one_uses_the_usual_way(self):
        self.assertEqual(self.page(source='nonsense').context['preview'].source, 'lots')

    def test_a_week_plan_with_no_lots_has_no_start(self):
        for lot in (self.first, self.second):
            LotWeekPlan.objects.create(lot=lot, weekday=self.today.weekday(), no_lot=True)
        response = self.page(source='week_plan')
        self.assertContains(response, f"The week plan has no lots on {self.today:%A}.")
        self.assertNotContains(response, 'Start the board')

    def test_a_yard_with_no_lots_plans_by_rider(self):
        # Planner phase 3 (PL6): no start card; the planner, with a pointer
        # to the Lots tab for a yard that uses lots.
        Lot.objects.update(is_active=False)
        response = self.page()
        self.assertTrue(response.context['planning'])
        self.assertTrue(response.context['no_lots'])
        self.assertContains(response, 'No lots: give each rider their horses.')
        self.assertNotContains(response, 'Start the board')

    def test_a_view_role_sees_the_preview_and_cannot_start_or_choose(self):
        self.client.force_login(make_user_with_access('viewer', training='view'))
        response = self.page(source='empty')
        self.assertEqual(response.context['preview'].source, 'lots')    # the yard's usual way, not the address
        self.assertContains(response, 'Kestrel')
        self.assertContains(response, 'Someone with full access to Training starts it.')
        self.assertNotContains(response, 'Start the board')
        self.assertNotContains(response, 'href="?source=')
        self.assertNotContains(response, reverse('training_day_note', args=[self.today.isoformat()]))

    def test_a_day_with_a_board_has_no_start_card(self):
        board.start_board(self.today, user=self.user, source='lots')
        response = self.page()
        self.assertNotIn('preview', response.context)
        self.assertNotContains(response, 'Not started')


class ChooseHorsesBeforeTheStartTests(Base):
    """Horses put in a lot, or taken out of one, before the board starts."""

    def start(self, day=None, **data):
        day = day or self.today
        return self.client.post(
            reverse('training_board_start', args=[day.isoformat()]), {'source': 'lots', **data}, follow=True)

    def names(self, lot, day=None):
        rows = Activity.objects.filter(lot_day__lot=lot, date=day or self.today).order_by('position', 'pk')
        return [row.horse.name for row in rows.select_related('horse')]

    def test_the_page_offers_every_horse_with_its_status(self):
        response = self.page()
        self.assertContains(response, 'data-testid="choose-horses"', count=2)
        choices = response.context['start_choices']
        self.assertEqual([(h['name'], h['status']) for h in choices['horses']],
                         [('Alder', 'Box rest'), ('Kestrel', ''), ('Quill', ''), ('Wren', '')])
        self.assertEqual([lot['base'] for lot in choices['lots']], [[self.kestrel.pk, self.quill.pk], [self.wren.pk]])
        self.assertFalse(LotDay.objects.exists())

    def test_a_role_with_view_gets_no_choice(self):
        self.client.force_login(make_user_with_access('looker', training='view'))
        response = self.page()
        self.assertNotContains(response, 'choose-horses')
        self.assertIsNone(response.context['start_choices'])

    def test_added_and_removed_horses_are_on_the_board_for_the_day_only(self):
        self.start(add=[f'{self.second.pk}:{self.kestrel.pk}', f'{self.second.pk}:{self.alder.pk}'],
                   remove=[f'{self.first.pk}:{self.kestrel.pk}'])
        self.assertEqual(self.names(self.first), ['Quill'])
        self.assertEqual(self.names(self.second), ['Wren', 'Kestrel', 'Alder'])
        # The added horse has its usual rider and the work of its new lot.
        row = Activity.objects.get(horse=self.kestrel, date=self.today)
        self.assertEqual((row.rider, row.gear, row.work_type), (self.sam, 'Martingale', self.walk))
        # The lots themselves do not change.
        self.assertEqual(set(self.first.members.values_list('horse_id', flat=True)), {self.kestrel.pk, self.quill.pk})

    def test_horses_for_an_empty_board(self):
        self.start(source='empty', add=[f'{self.first.pk}:{self.wren.pk}'])
        self.assertEqual((self.names(self.first), self.names(self.second)), (['Wren'], []))

    def test_a_horse_that_left_is_not_added_and_bad_values_change_nothing(self):
        Horse.objects.filter(pk=self.alder.pk).update(is_active=False)
        response = self.start(add=[f'{self.first.pk}:{self.alder.pk}', 'x:1', '5', f'{self.first.pk}:999999', '²:³'])
        self.assertContains(response, 'they have left the yard: Alder')
        self.assertEqual(self.names(self.first), ['Kestrel', 'Quill'])

    def test_a_board_that_started_before_keeps_its_horses(self):
        board.start_board(self.today, user=self.user, source='lots')
        response = self.start(remove=[f'{self.first.pk}:{self.quill.pk}'])
        self.assertContains(response, 'Someone started this board before you')
        self.assertEqual(self.names(self.first), ['Kestrel', 'Quill'])

    def test_a_chosen_rider_is_on_the_board_for_the_day_only(self):
        jo = Rider.objects.create(name='Jo')
        self.start(
            add=[f'{self.first.pk}:{self.alder.pk}'],
            rider=[f'{self.first.pk}:{self.quill.pk}:{jo.pk}', f'{self.first.pk}:{self.alder.pk}:owner',
                   f'{self.first.pk}:{self.kestrel.pk}:'],
        )
        rows = {r.horse.name: (r.rider, r.rider_is_owner) for r in Activity.objects.select_related('horse', 'rider')}
        self.assertEqual(rows, {
            'Quill': (jo, False), 'Alder': (None, True), 'Kestrel': (None, False), 'Wren': (None, True),
        })
        # The usual rider of the horse does not change.
        self.assertEqual(HorseTraining.objects.get(horse=self.kestrel).default_rider, self.sam)

    def test_a_rider_archived_since_and_bad_values_change_nothing(self):
        gone = Rider.objects.create(name='Gone', is_active=False)
        first, kestrel = self.first.pk, self.kestrel.pk
        self.start(rider=[f'{first}:{kestrel}:{gone.pk}', f'{first}:{kestrel}', f'{first}:{self.quill.pk}:abc', 'x:y:z', f'{first}:{self.wren.pk}:owner'])
        self.assertEqual(Activity.objects.get(horse=self.kestrel).rider, self.sam)

    def test_the_page_starts_each_horse_on_its_usual_rider(self):
        response = self.page()
        choices = response.context['start_choices']
        self.assertEqual(choices['lots'][0]['who'], {self.kestrel.pk: str(self.sam.pk), self.quill.pk: ''})
        self.assertContains(response, 'aria-label="Rider for Kestrel"')
        self.assertContains(response, f'<option value="{self.sam.pk}" selected>Sam</option>', count=1, html=True)
