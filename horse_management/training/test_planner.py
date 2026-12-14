"""Planner phase 1 (docs/TRAINING_PLANNER_PLAN.md): one plan, three views;
the Not planned tray; Move or give; share and print by rider; the setting."""

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Horse
from core.roles_testutils import make_user_with_access

from . import board, planner, services, share
from .models import Activity, HorseTraining, Lot, Rider, TrainingSettings, WorkType

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.canter = WorkType.objects.create(name='Canter', kind='ridden', effort=2)
        self.hack = WorkType.objects.create(name='Hack', kind='ridden', effort=1)
        self.first = Lot.objects.create(name='1st lot', usual_work_type=self.canter, position=0)
        self.second = Lot.objects.create(name='2nd lot', usual_work_type=self.hack, position=1)
        self.sam = Rider.objects.create(name='Sam')
        self.jo = Rider.objects.create(name='Jo')
        self.user = make_user_with_access('trainer', training='full', horses='view')
        self.client.force_login(self.user)
        self.horses = {n: Horse.objects.create(name=n) for n in ('Ballybrook', 'Red Kite', 'Quill')}
        services.add_to_lot(self.first, [self.horses['Ballybrook'], self.horses['Red Kite']])
        services.add_to_lot(self.second, [self.horses['Quill']])
        services.set_defaults(self.horses['Ballybrook'], rider=self.sam)
        services.set_defaults(self.horses['Quill'], rider=self.sam)
        services.set_defaults(self.horses['Red Kite'], rider=self.jo)
        board.start_board(self.today, user=self.user, source='lots')
        self.lot1 = self.first.days.get(date=self.today)
        self.lot2 = self.second.days.get(date=self.today)

    def row(self, name):
        return Activity.objects.get(horse=self.horses[name], date=self.today)

    def page(self, **params):
        return self.client.get(reverse('training_board'), params)

    def place_url(self):
        return reverse('training_board_place', args=[self.today.isoformat()])


class ViewTests(Base):
    def horse_names(self, response):
        context = response.context
        if context['view'] == 'rider':
            return sorted(r.horse.name for c in context['rider_columns'] for r in c.rows)
        if context['view'] == 'grid':
            return sorted(r.horse.name for c, cells in context['grid_rows'] for _, cell in cells for r in cell)
        return sorted(r.horse.name for ld in context['lot_days'] for r in ld.rows)

    def test_three_views_show_the_same_rows(self):
        names = [self.horse_names(self.page(view=v)) for v in ('lot', 'rider', 'grid')]
        self.assertEqual(names[0], ['Ballybrook', 'Quill', 'Red Kite'])
        self.assertEqual(names[0], names[1])
        self.assertEqual(names[0], names[2])

    def test_rider_columns(self):
        columns = self.page(view='rider').context['rider_columns']
        self.assertEqual([c.name for c in columns], ['Jo', 'Sam', 'No rider yet'])
        sam = next(c for c in columns if c.name == 'Sam')
        self.assertEqual([r.horse.name for r in sam.rows], ['Ballybrook', 'Quill'])   # lot order

    def test_owner_column_and_leads(self):
        Activity.objects.filter(pk=self.row('Red Kite').pk).update(rider=self.sam)
        quill = self.row('Quill')
        Activity.objects.filter(pk=quill.pk).update(rider=None, rider_is_owner=True)
        columns = self.page(view='rider').context['rider_columns']
        sam = next(c for c in columns if c.name == 'Sam')
        self.assertEqual([r.leads for r in sam.rows], [False, True])
        self.assertIn('The owner', [c.name for c in columns])

    def test_grid_cells(self):
        grid = self.page(view='grid').context['grid_rows']
        sam_cells = next(cells for column, cells in grid if column.name == 'Sam')
        self.assertEqual([[r.horse.name for r in cell] for _, cell in sam_cells], [['Ballybrook'], ['Quill']])

    def test_view_choice_is_kept_on_the_device_and_yard_default_used(self):
        response = self.page(view='rider')
        self.assertEqual(response.cookies[planner.COOKIE].value, 'rider')
        self.assertEqual(self.page().context['view'], 'rider')      # the cookie
        self.client.cookies.pop(planner.COOKIE)
        settings_row = TrainingSettings.load()
        settings_row.plan_view = 'grid'
        settings_row.save()
        self.assertEqual(self.page().context['view'], 'grid')
        self.assertEqual(self.page(view='nonsense').context['view'], 'grid')

    def test_view_role_sees_views_without_place_links(self):
        self.client.force_login(make_user_with_access('viewer', training='view'))
        for view in ('lot', 'rider', 'grid'):
            response = self.page(view=view)
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, self.place_url())


class TrayTests(Base):
    def test_tray_lists_horses_in_work_not_on_the_board(self):
        moon = Horse.objects.create(name='Dancing Moon')
        services.set_status(moon, HorseTraining.Status.IN_WORK, self.today)
        rest = Horse.objects.create(name='Juniper')
        services.set_status(rest, HorseTraining.Status.BOX_REST, self.today)
        gone = Horse.objects.create(name='Gone', is_active=False)
        services.set_status(gone, HorseTraining.Status.IN_WORK, self.today)
        tray = self.page().context['tray']
        self.assertEqual([h.name for h, _ in tray], ['Dancing Moon'])

    def test_plan_a_tray_horse_into_a_lot_with_a_rider(self):
        moon = Horse.objects.create(name='Dancing Moon')
        services.set_status(moon, HorseTraining.Status.IN_WORK, self.today)
        response = self.client.post(self.place_url(), {
            'horse': moon.pk, 'lot_day': self.lot2.pk, 'who': str(self.jo.pk),
        }, **POPUP)
        self.assertEqual(response.status_code, 204)
        row = Activity.objects.get(horse=moon, date=self.today)
        self.assertEqual((row.lot_day, row.rider, row.work_type), (self.lot2, self.jo, self.hack))
        self.assertEqual(self.page().context['tray'], [])


class PlaceTests(Base):
    def post(self, **data):
        return self.client.post(self.place_url(), data, **POPUP)

    def test_move_to_another_lot_keeps_the_rider(self):
        self.post(row=self.row('Ballybrook').pk, lot_day=self.lot2.pk, who=str(self.sam.pk))
        row = self.row('Ballybrook')
        self.assertEqual((row.lot_day, row.rider), (self.lot2, self.sam))

    def test_give_to_another_rider_keeps_the_lot(self):
        self.post(row=self.row('Ballybrook').pk, lot_day=self.lot1.pk, who=str(self.jo.pk))
        row = self.row('Ballybrook')
        self.assertEqual((row.lot_day, row.rider), (self.lot1, self.jo))

    def test_owner_and_no_rider(self):
        self.post(row=self.row('Quill').pk, lot_day=self.lot2.pk, who='owner')
        row = self.row('Quill')
        self.assertEqual((row.rider, row.rider_is_owner), (None, True))
        self.post(row=self.row('Quill').pk, lot_day=self.lot2.pk, who='')
        row = self.row('Quill')
        self.assertEqual((row.rider, row.rider_is_owner), (None, False))

    def test_a_done_lot_takes_no_horse(self):
        board.mark_lot_done(self.lot2, user=self.user, today=self.today)
        response = self.client.post(self.place_url(), {
            'row': self.row('Ballybrook').pk, 'lot_day': self.lot2.pk, 'who': str(self.sam.pk),
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.row('Ballybrook').lot_day, self.lot1)

    def test_rider_of_a_done_horse_can_change(self):
        board.mark_lot_done(self.lot2, user=self.user, today=self.today)
        quill = self.row('Quill')
        self.post(row=quill.pk, lot_day=self.lot2.pk, who=str(self.jo.pk))
        self.assertEqual(self.row('Quill').rider, self.jo)

    def test_service_refuses_another_date(self):
        tomorrow = self.today + timezone.timedelta(days=1)
        with self.assertRaises(planner.PlaceError):
            planner.place(tomorrow, user=self.user, activity=self.row('Quill'), lot_day=None, who='')

    def test_view_role_cannot_place(self):
        self.client.force_login(make_user_with_access('viewer', training='view'))
        response = self.client.post(self.place_url(), {'row': self.row('Quill').pk, 'lot_day': self.lot1.pk})
        self.assertIn(response.status_code, (302, 403))
        self.assertEqual(self.row('Quill').lot_day, self.lot2)

    def test_sheet_opens(self):
        response = self.client.get(self.place_url(), {'row': self.row('Quill').pk}, **POPUP)
        self.assertContains(response, '1st lot')
        self.assertContains(response, 'The owner')
        self.assertTemplateUsed(response, 'training/partials/place_form.html')

    def test_bad_input(self):
        self.assertEqual(self.client.get(self.place_url()).status_code, 400)


class ShareTests(Base):
    def test_rider_text(self):
        Activity.objects.filter(pk=self.row('Ballybrook').pk).update(instructions='Sit in behind Quill')
        response = self.page(view='rider')
        text = response.context['share_text']
        self.assertTrue(text.startswith('Riders, '))
        self.assertIn('Sam: 1st lot Ballybrook (Sit in behind Quill) · 2nd lot Quill', text)
        self.assertIn('Jo: 1st lot Red Kite', text)

    def test_leads_joins_the_first_horse(self):
        Activity.objects.filter(pk=self.row('Red Kite').pk).update(rider=self.sam)
        columns = planner.rider_columns(self.page(view='lot').context['lot_days'])
        text = share.rider_text(self.today, columns)
        self.assertIn('Sam: 1st lot Ballybrook, leads Red Kite · 2nd lot Quill', text)

    def test_print_by_rider(self):
        response = self.client.get(reverse('training_board_sheet', args=[self.today.isoformat(), 'print']), {'view': 'rider'})
        self.assertContains(response, 'Riders, ')
        self.assertTrue(response.context['by_rider'])


class SettingTests(Base):
    def test_set_up_saves_the_first_view_and_a_form_without_it_keeps_it(self):
        url = reverse('training_setup')
        self.client.post(url, {'board_source': 'lots', 'no_work_days': 3, 'plan_view': 'rider'})
        self.assertEqual(TrainingSettings.load().plan_view, 'rider')
        self.client.post(url, {'board_source': 'lots', 'no_work_days': 3})
        self.assertEqual(TrainingSettings.load().plan_view, 'rider')


class DragTests(Base):
    """Phase 2: the script's JSON answers, the place in a lot, and Undo."""

    def drag(self, **data):
        return self.client.post(self.place_url(), data, HTTP_ACCEPT='application/json')

    def test_json_answer_with_undo_of_the_old_place(self):
        row = self.row('Ballybrook')
        response = self.drag(row=row.pk, lot_day=self.lot2.pk)
        self.assertEqual(response.status_code, 200)
        answer = response.json()
        self.assertTrue(answer['ok'])
        self.assertEqual(answer['message'], 'Ballybrook: 2nd lot, Sam.')
        self.assertEqual(answer['undo'], {'row': row.pk, 'lot_day': self.lot1.pk, 'who': str(self.sam.pk), 'position': 0})
        # Undo puts it back, in its old place.
        self.drag(**{k: v for k, v in answer['undo'].items()})
        row.refresh_from_db()
        self.assertEqual((row.lot_day, row.rider), (self.lot1, self.sam))
        self.assertEqual(list(self.lot1.activities.order_by('position').values_list('horse__name', flat=True)),
                         ['Ballybrook', 'Red Kite'])

    def test_position_in_a_lot(self):
        response = self.drag(row=self.row('Red Kite').pk, lot_day=self.lot1.pk, position=0)
        self.assertTrue(response.json()['ok'])
        self.assertEqual(list(self.lot1.activities.order_by('position').values_list('horse__name', flat=True)),
                         ['Red Kite', 'Ballybrook'])

    def test_drop_on_a_rider_keeps_the_lot(self):
        self.drag(row=self.row('Quill').pk, who=str(self.jo.pk))
        row = self.row('Quill')
        self.assertEqual((row.lot_day, row.rider), (self.lot2, self.jo))

    def test_refused_move_is_a_json_error(self):
        board.mark_lot_done(self.lot2, user=self.user, today=self.today)
        response = self.drag(row=self.row('Ballybrook').pk, lot_day=self.lot2.pk)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['ok'])
        self.assertEqual(self.row('Ballybrook').lot_day, self.lot1)

    def test_undo_of_a_tray_horse_removes_the_planned_row(self):
        moon = Horse.objects.create(name='Dancing Moon')
        services.set_status(moon, HorseTraining.Status.IN_WORK, self.today)
        answer = self.drag(horse=moon.pk, lot_day=self.lot1.pk).json()
        self.assertTrue(answer['ok'])
        self.assertEqual(answer['undo']['remove'], 1)
        self.drag(**answer['undo'])
        self.assertFalse(Activity.objects.filter(horse=moon, date=self.today).exists())

    def test_undo_does_not_remove_a_row_with_a_note(self):
        moon = Horse.objects.create(name='Dancing Moon')
        services.set_status(moon, HorseTraining.Status.IN_WORK, self.today)
        answer = self.drag(horse=moon.pk, lot_day=self.lot1.pk).json()
        Activity.objects.filter(pk=answer['undo']['row']).update(instructions='Easy')
        response = self.drag(**answer['undo'])
        self.assertEqual(response.status_code, 400)
        self.assertTrue(Activity.objects.filter(horse=moon, date=self.today).exists())

    def test_board_loads_the_script_only_for_full_access(self):
        self.assertContains(self.page(), 'js/planner_drag.js')
        self.assertContains(self.page(), 'data-planner')
        self.client.force_login(make_user_with_access('viewer', training='view'))
        response = self.page()
        self.assertNotContains(response, 'js/planner_drag.js')
        self.assertNotContains(response, 'data-grip')


class NewLotTests(Base):
    """Phase 3 (PL5): + New lot, for this day only or every day."""

    def new_lot(self, **data):
        values = {'name': 'Light canters', 'work_type': self.canter.pk, 'start_time': '11:00', 'keep': 'today'}
        values.update(data)
        return self.client.post(reverse('training_board_new_lot', args=[self.today.isoformat()]), values, **POPUP)

    def test_a_lot_for_this_day_only(self):
        self.assertEqual(self.new_lot().status_code, 204)
        lot = Lot.objects.get(name='Light canters')
        self.assertTrue(lot.one_day)
        lot_day = lot.days.get(date=self.today)
        self.assertEqual((lot_day.work_type, lot_day.start_time.strftime('%H:%M')), (self.canter, '11:00'))
        lots = self.client.get(reverse('training_lots')).context
        self.assertNotIn(lot, lots['lots'] + lots['archived_lots'])
        tomorrow = self.today + timezone.timedelta(days=1)
        board.start_board(tomorrow, user=self.user, source='lots')
        self.assertFalse(lot.days.filter(date=tomorrow).exists())
        self.assertContains(self.page(), 'This day only')

    def test_the_same_one_day_name_is_used_again_on_another_day(self):
        self.new_lot()
        tomorrow = self.today + timezone.timedelta(days=1)
        self.client.post(reverse('training_board_new_lot', args=[tomorrow.isoformat()]),
                         {'name': 'light canters', 'work_type': self.hack.pk, 'keep': 'today'}, **POPUP)
        self.assertEqual(Lot.objects.filter(name__iexact='light canters').count(), 1)
        self.assertEqual(Lot.objects.get(name='Light canters').days.get(date=tomorrow).work_type, self.hack)

    def test_a_standing_lot_of_the_same_name_is_refused(self):
        response = self.new_lot(name='1st lot')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A lot called')

    def test_every_day_makes_a_standing_lot_and_keep_as_a_lot(self):
        self.new_lot(name='Schooling', keep='every_day')
        self.assertFalse(Lot.objects.get(name='Schooling').one_day)
        self.new_lot()
        lot = Lot.objects.get(name='Light canters')
        self.client.post(reverse('training_lot_keep', args=[lot.pk]))
        lot.refresh_from_db()
        self.assertFalse(lot.one_day)
        self.assertIn(lot, self.client.get(reverse('training_lots')).context['lots'])


class NoLotTests(TestCase):
    """Phase 3 (PL6): a yard with no lots plans a day by rider and marks it done."""

    def setUp(self):
        self.today = timezone.localdate()
        self.canter = WorkType.objects.create(name='Canter', kind='ridden', effort=2)
        self.sam = Rider.objects.create(name='Sam')
        self.user = make_user_with_access('trainer', training='full', horses='view')
        self.client.force_login(self.user)
        self.horse = Horse.objects.create(name='Ballybrook')
        services.set_status(self.horse, HorseTraining.Status.IN_WORK, self.today)
        self.url = reverse('training_board_place', args=[self.today.isoformat()])

    def test_plan_by_rider_with_no_lots_and_mark_done(self):
        response = self.client.get(reverse('training_board'), {'view': 'grid'})
        self.assertEqual(response.context['view'], 'rider')        # no lots: no grid
        self.assertEqual([h.name for h, _ in response.context['tray']], ['Ballybrook'])
        answer = self.client.post(self.url, {'horse': self.horse.pk, 'lot_day': 'none', 'who': str(self.sam.pk)},
                                  HTTP_ACCEPT='application/json').json()
        self.assertTrue(answer['ok'])
        self.assertEqual(answer['message'], 'Ballybrook: no lot, Sam.')
        row = Activity.objects.get(horse=self.horse, date=self.today)
        self.assertEqual((row.lot_day, row.rider, row.work_type, row.source), (None, self.sam, self.canter, 'board'))
        response = self.client.get(reverse('training_board'), {'view': 'rider'})
        self.assertEqual(response.context['tray'], [])
        sam = next(c for c in response.context['rider_columns'] if c.name == 'Sam')
        self.assertEqual([r.horse.name for r in sam.rows], ['Ballybrook'])
        self.assertIn('Sam: Ballybrook (Canter)', response.context['share_text'])
        self.client.post(reverse('training_activity_mark', args=[row.pk]), {'action': 'done'})
        row.refresh_from_db()
        self.assertEqual(row.status, 'done')
        # Undo of a tray horse removes the planned row; not now, as it is Done.
        response = self.client.post(self.url, {'row': row.pk, 'remove': 1}, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 400)

    def test_a_status_change_reaches_a_row_in_no_lot(self):
        planner.place(self.today, user=self.user, horse=self.horse, lot_day=planner.NO_LOT, who='')
        board.apply_status_to_boards(self.horse, 'resting', self.today, user=self.user)
        row = Activity.objects.get(horse=self.horse, date=self.today)
        self.assertEqual((row.status, row.reason), ('not_done', 'resting'))

    def test_rider_order_of_horses_in_no_lot(self):
        quill = Horse.objects.create(name='Quill')
        services.set_status(quill, HorseTraining.Status.IN_WORK, self.today)
        first = planner.place(self.today, user=self.user, horse=self.horse, lot_day=planner.NO_LOT, who=str(self.sam.pk))
        second = planner.place(self.today, user=self.user, horse=quill, lot_day=planner.NO_LOT, who=str(self.sam.pk))
        planner.place(self.today, user=self.user, activity=second, who=str(self.sam.pk), position=0)
        order = list(board.free_rows(self.today).values_list('horse__name', flat=True))
        self.assertEqual(order, ['Quill', 'Ballybrook'])
        self.assertNotEqual(first.pk, second.pk)


class InAndOutOfALotTests(Base):
    def test_planned_row_leaves_its_lot_and_comes_back(self):
        row = self.row('Ballybrook')
        planner.place(self.today, user=self.user, activity=row, lot_day=planner.NO_LOT)
        row.refresh_from_db()
        self.assertIsNone(row.lot_day)
        self.assertIn(row.horse_id, board.horses_on_board(self.today))
        grid = self.page(view='grid').context['grid_rows']
        sam_cells = next(cells for column, cells in grid if column.name == 'Sam')
        self.assertEqual([r.horse.name for r in sam_cells[-1][1]], ['Ballybrook'])     # the No lot column
        self.assertContains(self.page(view='lot'), 'Not in a lot')
        planner.place(self.today, user=self.user, activity=row, lot_day=self.lot2)
        row.refresh_from_db()
        self.assertEqual((row.lot_day, row.work_type, row.follows_lot), (self.lot2, self.hack, True))

    def test_done_work_stays_in_its_lot(self):
        board.mark_lot_done(self.lot1, user=self.user, today=self.today)
        with self.assertRaises(planner.PlaceError):
            planner.place(self.today, user=self.user, activity=self.row('Ballybrook'), lot_day=planner.NO_LOT)


class ReviewFixTests(Base):
    """Bugs found in the planner review of 2026-12-14 (plan, section 11)."""

    def json(self, **data):
        return self.client.post(self.place_url(), data, HTTP_ACCEPT='application/json')

    def test_undo_of_a_stale_tray_drop_does_not_delete_the_existing_row(self):
        row = self.row('Quill')            # on the board already, in lot 2
        answer = self.json(horse=self.horses['Quill'].pk, lot_day=self.lot1.pk).json()
        self.assertTrue(answer['ok'])
        self.assertNotIn('remove', answer['undo'])
        self.json(**answer['undo'])
        row.refresh_from_db()
        self.assertEqual(row.lot_day, self.lot2)

    def test_start_skips_a_horse_planned_in_no_lot(self):
        tomorrow = self.today + timezone.timedelta(days=1)
        planner.place(tomorrow, user=self.user, horse=self.horses['Quill'], lot_day=planner.NO_LOT, who='')
        board.start_board(tomorrow, user=self.user, source='lots')
        self.assertEqual(Activity.objects.filter(horse=self.horses['Quill'], date=tomorrow).count(), 1)

    def test_copy_keeps_a_horse_that_was_in_a_one_day_lot(self):
        light = Lot.objects.create(name='Light', usual_work_type=self.canter, one_day=True)
        light_day = board.add_lot_to_board(light, self.today, user=self.user)
        planner.place(self.today, user=self.user, activity=self.row('Quill'), lot_day=light_day)
        tomorrow = self.today + timezone.timedelta(days=1)
        board.start_board(tomorrow, user=self.user, source='copy')
        row = Activity.objects.get(horse=self.horses['Quill'], date=tomorrow)
        self.assertEqual(row.lot_day.lot, self.second)        # its standing lot

    def test_one_day_lots_are_not_standing_choices(self):
        light = Lot.objects.create(name='Light', usual_work_type=self.canter, one_day=True)
        from training.forms import HorseTrainingForm
        self.assertNotIn(light, HorseTrainingForm().fields['lot'].queryset)
        from training import plan
        lots = [row['lot'] if isinstance(row, dict) else getattr(row, 'lot', row) for row in plan.build(self.today, today=self.today).get('lots', [])]
        self.assertNotIn(light, lots)
        self.assertEqual(self.client.get(reverse('training_lot_week_plan', args=[light.pk])).status_code, 404)

    def test_add_horse_to_a_lot_moves_its_row_in_no_lot(self):
        quill = self.row('Quill')
        planner.place(self.today, user=self.user, activity=quill, lot_day=planner.NO_LOT)
        board.add_horses(self.lot1, [self.horses['Quill']], user=self.user)
        self.assertEqual(Activity.objects.filter(horse=self.horses['Quill'], date=self.today).count(), 1)
        quill.refresh_from_db()
        self.assertEqual(quill.lot_day, self.lot1)

    def test_done_work_in_no_lot_does_not_move_into_a_lot(self):
        quill = self.row('Quill')
        planner.place(self.today, user=self.user, activity=quill, lot_day=planner.NO_LOT)
        Activity.objects.filter(pk=quill.pk).update(status='done')
        quill.refresh_from_db()
        with self.assertRaises(planner.PlaceError):
            planner.place(self.today, user=self.user, activity=quill, lot_day=self.lot1)

    def test_overview_and_horse_card_show_a_horse_in_no_lot(self):
        quill = self.row('Quill')
        planner.place(self.today, user=self.user, activity=quill, lot_day=planner.NO_LOT, who=str(self.jo.pk))
        # The horse page shows the card only for a horse with a done record.
        Activity.objects.create(horse=self.horses['Quill'], date=self.today - timezone.timedelta(days=1),
                                work_type=self.hack, status=Activity.Status.DONE)
        riders = dict(self.client.get(reverse('training_home')).context['today_data']['riders'])
        self.assertIn('Quill', riders.get('Jo', []))
        self.assertContains(self.client.get(reverse('horse_detail', args=[self.horses['Quill'].pk])), 'No lot')
