"""The day of a trainer: clear messages, and pickers that stay open
(nightly journey check of 31 December 2026)."""

from datetime import timedelta

from django.contrib.messages import get_messages
from django.urls import reverse

from . import services
from .models import Activity, Rider
from .test_planner import POPUP, Base


class RowMessageTests(Base):
    def mark(self, name, **data):
        response = self.client.post(reverse('training_activity_mark', args=[self.row(name).pk]), data)
        return [str(m) for m in get_messages(response.wsgi_request)]

    def test_each_message_names_the_horse(self):
        self.assertEqual(self.mark('Quill', action='done'), ['Quill marked Done.'])
        self.assertIn('Quill marked Planned again.', self.mark('Quill', action='undo_done'))
        self.assertIn('Quill marked Did not work: Lame or sore.',
                      self.mark('Quill', action='not_done', reason=Activity.Reason.UNSOUND))
        self.assertIn('Quill marked Planned again.', self.mark('Quill', action='planned'))

    def test_many_rows_give_a_count(self):
        ids = [self.row(name).pk for name in ('Ballybrook', 'Red Kite')]
        response = self.client.post(reverse('training_log_mark'), {'ids': ids, 'rows': ids, 'action': 'done'})
        self.assertIn('2 records marked Done.', [str(m) for m in get_messages(response.wsgi_request)])


class PickerTests(Base):
    def test_a_save_with_no_tick_keeps_the_sheet_open_and_says_why(self):
        for url in (reverse('training_lot_add_horses', args=[self.first.pk]),
                    reverse('training_lot_day_horses', args=[self.lot1.pk])):
            with self.subTest(url):
                self.assertNotContains(self.client.get(url, **POPUP), 'Tick at least one horse.')
                response = self.client.post(url, **POPUP)
                self.assertContains(response, 'role="alert">Tick at least one horse.')
                self.assertContains(response, 'name="horses"')
                self.assertNotIn('HX-Trigger', response.headers)
                self.assertContains(self.client.post(url), 'Tick at least one horse.')     # the full page too

    def test_a_tick_still_adds_the_horse(self):
        services.remove_from_lot(self.horses['Quill'])
        url = reverse('training_lot_add_horses', args=[self.first.pk])
        response = self.client.post(url, {'horses': [self.horses['Quill'].pk]}, **POPUP)
        self.assertEqual(response.headers['HX-Trigger'], 'popup:saved')
        self.assertEqual(services.standing_lot(self.horses['Quill']), self.first)


class NoRiderTests(Base):
    def test_nobody_leads_the_horses_that_have_no_rider(self):
        Activity.objects.filter(lot_day=self.lot1).update(rider=None)
        page = self.page(view='rider')
        column = next(c for c in page.context['rider_columns'] if c.key == 'none')
        self.assertEqual([(r.horse.name, r.leads) for r in column.rows], [('Ballybrook', False), ('Red Kite', False)])
        self.assertNotIn('leads', page.context['share_text'])

    def test_the_link_to_add_riders_opens_the_riders_part(self):
        Rider.objects.update(is_active=False)
        day = (self.today + timedelta(days=1)).isoformat()
        link = reverse('training_setup') + '#riders'
        self.assertContains(self.client.get(reverse('training_board_day', args=[day])), f'href="{link}"')
        self.assertContains(self.client.get(reverse('training_setup')), 'id="riders"')
