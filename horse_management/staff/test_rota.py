"""The rota: who is on (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase S3;
section 10 lists these tests).

The week view on a computer and one day at a time on a phone, copy last
week, the Yard figure for the chosen site, the hours next to the plan,
and the week sheet of S2 that fills from the rota.
"""

import io
import zipfile
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.dashboard import metrics
from core.roles_testutils import make_admin, make_user_with_access

from . import gdpr, hours, rota
from .models import DayMark, Shift, StaffMember, WorkDay

SITES = ['Colgate', 'Somerford']


class ChoicesTests(TestCase):
    def test_no_site_or_one_site(self):
        self.assertEqual(rota.choices([]), [('', '–'), ('all', 'All day'), ('am', 'Morning'), ('pm', 'Afternoon')])
        self.assertEqual(rota.choices(['Colgate'])[1], ('all', 'All day'))

    def test_two_sites(self):
        values = [value for value, _label in rota.choices(SITES)]
        self.assertIn('am|Somerford', values)
        self.assertEqual(len(values), 1 + 3 * 2)

    def test_parse(self):
        self.assertIsNone(rota.parse('', SITES))
        self.assertEqual(rota.parse('pm|Colgate', SITES), ('pm', 'Colgate'))
        with self.assertRaises(ValueError):
            rota.parse('night', [])
        with self.assertRaises(ValueError):
            rota.parse('night|Colgate', SITES)

    def test_a_site_that_is_gone_is_kept(self):
        self.assertEqual(rota.parse('pm|Old barn', SITES), ('pm', 'Old barn'))
        self.assertEqual(rota.label('pm|Old barn'), 'Afternoon, Old barn')


class RotaBase(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.office = make_admin(username='office')
        self.viewer = make_user_with_access('rota_viewer', staff='view')
        self.pat = StaffMember.objects.create(name='Pat Groom', usual_hours=['8', '8', '8', '8', '8', '4', ''])
        self.jo = StaffMember.objects.create(name='Jo Rider')
        self.first = hours.monday(self.today)
        self.days = [self.first + timedelta(days=n) for n in range(7)]
        patcher = mock.patch('core.dashboard.board.site_names', return_value=[])
        patcher.start()
        self.addCleanup(patcher.stop)

    def url(self, **query):
        return reverse('staff_rota') + ('?' + '&'.join(f'{k}={v}' for k, v in query.items()) if query else '')

    def post(self, cells, url=None):
        return self.client.post(url or self.url(week=self.first.isoformat()), cells)


class RotaWeekTests(RotaBase):
    def test_the_week_on_a_computer(self):
        self.client.force_login(self.office)
        response = self.client.get(self.url(week=self.first.isoformat()))
        self.assertContains(response, 'data-testid="rota-sheet"')
        self.assertContains(response, 'data-testid="rota-days"', msg_prefix='The phone list of days is there too')
        self.assertEqual([row.person for row in response.context['rows']], [self.jo, self.pat])

    def test_save_change_and_clear(self):
        self.client.force_login(self.office)
        cells = {rota.cell_name(self.pat, day): 'all' for day in self.days[:5]}
        cells[rota.cell_name(self.jo, self.days[5])] = 'am'
        self.assertEqual(self.post(cells).status_code, 302)
        self.assertEqual(Shift.objects.filter(staff=self.pat).count(), 5)
        self.assertEqual(Shift.objects.get(staff=self.jo).part, Shift.Part.MORNING)

        cells[rota.cell_name(self.pat, self.days[0])] = ''
        cells[rota.cell_name(self.jo, self.days[5])] = 'pm'
        self.post(cells)
        self.assertEqual(Shift.objects.filter(staff=self.pat).count(), 4)
        self.assertEqual(Shift.objects.get(staff=self.jo).part, Shift.Part.AFTERNOON)

    def test_a_wrong_value_saves_nothing(self):
        self.client.force_login(self.office)
        response = self.post({rota.cell_name(self.pat, self.days[0]): 'all', rota.cell_name(self.jo, self.days[0]): 'x'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Shift.objects.exists())

    def test_one_day_at_a_time_on_a_phone(self):
        Shift.objects.create(staff=self.pat, date=self.days[1], part='all')
        self.client.force_login(self.office)
        day = self.days[0].isoformat()
        response = self.client.get(self.url(day=day))
        self.assertContains(response, 'data-testid="rota-day"')
        self.assertNotContains(response, 'data-testid="rota-sheet"')
        self.assertContains(response, f'name="{rota.cell_name(self.pat, self.days[0])}"')
        self.assertNotContains(response, f'name="{rota.cell_name(self.pat, self.days[1])}"')
        # Only the day shown is saved: Tuesday's shift stays.
        self.post({rota.cell_name(self.pat, self.days[0]): 'pm', rota.cell_name(self.jo, self.days[0]): ''},
                  url=self.url(day=day))
        self.assertEqual(
            set(Shift.objects.values_list('date', 'part')),
            {(self.days[0], 'pm'), (self.days[1], 'all')},
        )

    def test_copy_last_week(self):
        before = self.first - timedelta(days=7)
        Shift.objects.create(staff=self.jo, date=before + timedelta(days=5), part='all')
        Shift.objects.create(staff=self.jo, date=before + timedelta(days=6), part='am')
        Shift.objects.create(staff=self.pat, date=before, part='all')
        Shift.objects.create(staff=self.pat, date=self.days[2], part='pm')
        self.client.force_login(self.office)
        rows = {row.person: row for row in self.client.get(self.url(week=self.first.isoformat(), fill='last')).context['rows']}
        self.assertEqual([c.value for c in rows[self.jo].cells], ['', '', '', '', '', 'all', 'am'])
        self.assertEqual([c.value for c in rows[self.pat].cells], ['', '', 'pm', '', '', '', ''],
                         'A person with a shift this week keeps their week')
        self.assertEqual(Shift.objects.filter(date__gte=self.first).count(), 1, 'Nothing is saved before Save')

    def test_holiday_shows_from_the_hours(self):
        DayMark.objects.create(staff=self.pat, date=self.days[3], kind=DayMark.Kind.HOLIDAY)
        self.client.force_login(self.office)
        row = [r for r in self.client.get(self.url()).context['rows'] if r.person == self.pat][0]
        self.assertEqual(row.cells[3].mark, 'Holiday')

    def test_a_saved_value_that_is_not_an_option_still_shows(self):
        # The yard had two sites when the shift was saved; now it has one.
        Shift.objects.create(staff=self.pat, date=self.days[0], part='am', site='Somerford')
        self.client.force_login(self.office)
        response = self.client.get(self.url())
        self.assertContains(response, '<option value="am|Somerford" selected>Morning, Somerford</option>', html=False)
        cells = {rota.cell_name(self.pat, self.days[0]): 'am|Somerford'}
        self.assertEqual(self.post(cells).status_code, 302)
        self.assertEqual(Shift.objects.get().site, 'Somerford', 'A save keeps it')

    def test_view_sees_the_rota_and_cannot_change_it(self):
        Shift.objects.create(staff=self.pat, date=self.days[0], part='am')
        self.client.force_login(self.viewer)
        response = self.client.get(self.url())
        self.assertContains(response, 'Morning')
        self.assertNotContains(response, '<select')
        self.assertEqual(self.post({rota.cell_name(self.pat, self.days[0]): ''}).status_code, 403)
        self.assertTrue(Shift.objects.exists())

    def test_hours_next_to_the_plan_only_with_staff_hours(self):
        Shift.objects.create(staff=self.pat, date=self.days[0], part='all')
        WorkDay.objects.create(staff=self.pat, date=self.days[0], hours=Decimal('7.5'))
        self.client.force_login(self.office)
        self.assertContains(self.client.get(self.url()), 'Worked 7.5 h')
        self.client.force_login(self.viewer)
        self.assertNotContains(self.client.get(self.url()), 'Worked 7.5 h')

    def test_no_staff_no_rota(self):
        nobody = make_user_with_access('rota_nobody', staff_hours='full')
        self.client.force_login(nobody)
        self.assertEqual(self.client.get(self.url()).status_code, 302)


class YardFigureTests(RotaBase):
    def test_on_today_for_the_chosen_site(self):
        Shift.objects.create(staff=self.pat, date=self.today, part='all', site='Colgate')
        Shift.objects.create(staff=self.jo, date=self.today, part='am', site='Somerford')
        self.assertEqual(rota.figure(self.today, 'Colgate'), 1)
        self.assertEqual(rota.figure(self.today, ''), 2)

    def test_a_shift_with_no_site_counts_at_every_site(self):
        Shift.objects.create(staff=self.pat, date=self.today, part='all')
        self.assertEqual(rota.figure(self.today, 'Colgate'), 1)

    def test_no_figure_when_the_rota_is_not_used_this_week(self):
        self.assertIsNone(rota.figure(self.today, ''))
        Shift.objects.create(staff=self.pat, date=self.first - timedelta(days=1), part='all')
        self.assertIsNone(rota.figure(self.today, ''))

    def test_a_leaver_is_not_on(self):
        Shift.objects.create(staff=self.pat, date=self.today, part='all')
        StaffMember.objects.filter(pk=self.pat.pk).update(is_active=False)
        self.assertEqual(rota.figure(self.today, ''), 0)

    def test_the_yard_page_shows_it(self):
        from core import sections

        Shift.objects.create(staff=self.pat, date=self.today, part='all')
        tiles = metrics.build(self.office, section=sections.SECTIONS['yard'], today=self.today)
        tile = next(t for t in tiles if t['key'] == 'on_today')
        self.assertEqual((tile['label'], tile['value']), ('On today', 1))
        groom = make_user_with_access('groom', health='full')
        tiles = metrics.build(groom, section=sections.SECTIONS['yard'], today=self.today)
        self.assertNotIn('on_today', [t['key'] for t in tiles])


class HoursFromRotaTests(RotaBase):
    def test_the_week_sheet_fills_from_the_rota(self):
        Shift.objects.create(staff=self.pat, date=self.days[0], part='all')
        Shift.objects.create(staff=self.pat, date=self.days[1], part='am')
        Shift.objects.create(staff=self.pat, date=self.days[6], part='all')
        Shift.objects.create(staff=self.jo, date=self.days[0], part='all')
        rows = {row.person: row for row in hours.week_rows(self.first, [self.pat, self.jo], fill='rota')}
        # Sunday has no usual hours: the longest usual day (8).
        self.assertEqual([c.value for c in rows[self.pat].cells], ['8', '4', '', '', '', '', '8'])
        self.assertEqual([c.value for c in rows[self.jo].cells], [''] * 7, 'No usual week: the Office types the hours')

    def test_the_week_sheet_offers_the_rota(self):
        self.client.force_login(self.office)
        url = f"{reverse('staff_hours')}?week={self.first.isoformat()}"
        self.assertNotContains(self.client.get(url), 'data-testid="fill-from-rota"')
        Shift.objects.create(staff=self.pat, date=self.days[0], part='all')
        self.assertContains(self.client.get(url), 'data-testid="fill-from-rota"')


class RotaPersonalDataTests(RotaBase):
    def test_export_holds_the_rota(self):
        Shift.objects.create(staff=self.pat, date=self.days[0], part='am', site='Colgate')
        archive = zipfile.ZipFile(io.BytesIO(gdpr.export_staff_member(self.pat)))
        text = archive.read('rota.csv').decode('utf-8-sig')
        self.assertIn(f'{self.days[0].isoformat()},Morning,Colgate', text)

    def test_retention(self):
        old = self.today.replace(year=self.today.year - 3)
        Shift.objects.create(staff=self.pat, date=old, part='all')
        Shift.objects.create(staff=self.pat, date=self.today, part='all')
        gdpr.apply_hours_retention()
        self.assertEqual(list(Shift.objects.values_list('date', flat=True)), [self.today])
