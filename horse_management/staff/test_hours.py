"""Hours, work days and pay (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase S2;
section 10 lists these tests).

The week sheet (from the usual week, the marks, copy last week), the
month lock and its reason, the warnings (48 hours, days off), holiday,
the CSV, the link from a Staff/Wages cost to a person, and the access
split between Staff and Staff hours and pay.
"""

import io
import zipfile
from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from billing.forms import YardCostForm
from billing.models import YardCost
from core.dashboard import metrics
from core.roles_testutils import make_admin, make_user_with_access

from . import gdpr, hours, rules
from .models import DayMark, EnteredWeek, MonthLock, StaffMember, WorkDay

USUAL = ['8', '8', '8', '8', '8', '4', '']


def cell(person, day):
    return hours.cell_name(person, day)


class ParseCellTests(TestCase):
    def test_hours(self):
        self.assertEqual(hours.parse_cell('7.5').hours, Decimal('7.5'))
        self.assertEqual(hours.parse_cell('7,5').hours, Decimal('7.5'))
        self.assertEqual(hours.parse_cell('7:30').hours, Decimal('7.50'))
        self.assertEqual(hours.parse_cell(' 8 ').hours, Decimal('8'))

    def test_marks(self):
        self.assertEqual(hours.parse_cell('h'), hours.Cell(None, DayMark.Kind.HOLIDAY, False))
        self.assertEqual(hours.parse_cell('H/2'), hours.Cell(None, DayMark.Kind.HOLIDAY, True))
        self.assertEqual(hours.parse_cell('O'), hours.Cell(None, DayMark.Kind.DAY_OFF, False))
        self.assertEqual(hours.parse_cell('a/2'), hours.Cell(None, DayMark.Kind.ABSENT, True))
        self.assertEqual(hours.parse_cell('4 H/2'), hours.Cell(Decimal('4'), DayMark.Kind.HOLIDAY, True))

    def test_empty_and_zero(self):
        self.assertTrue(hours.parse_cell('').is_empty)
        self.assertTrue(hours.parse_cell('0').is_empty)

    def test_errors(self):
        for text in ('x', '25', '4 H', 'O/2', '3 O', '7.5.5', 'H H'):
            with self.subTest(text=text), self.assertRaises(hours.CellError):
                hours.parse_cell(text)

    def test_text_round_trip(self):
        for text in ('7.5', 'H', 'H/2', '4 A/2', 'O'):
            self.assertEqual(hours.parse_cell(text).text(), text)


class HoursBase(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.office = make_admin(username='office')
        self.viewer = make_user_with_access('hours_viewer', staff='view', staff_hours='view')
        self.staff_only = make_user_with_access('staff_only', staff='full', costs='full')
        self.hours_only = make_user_with_access('hours_only', staff_hours='full')
        self.person = StaffMember.objects.create(name='Pat Groom', usual_hours=USUAL)
        # A week in the past: its days are all before today.
        self.first = hours.monday(self.today) - timedelta(days=14)
        self.days = [self.first + timedelta(days=n) for n in range(7)]

    def week_url(self, first=None, **query):
        params = '&'.join(f'{k}={v}' for k, v in query.items())
        return f"{reverse('staff_hours')}?week={(first or self.first).isoformat()}" + (f'&{params}' if params else '')

    def post_week(self, values, person=None, first=None, **extra):
        person = person or self.person
        first = first or self.first
        data = {f'row-{person.pk}': '1'}
        for n, value in enumerate(values):
            data[cell(person, first + timedelta(days=n))] = value
        data.update(extra)
        return self.client.post(self.week_url(first), data)


class WeekSheetTests(HoursBase):
    def test_a_new_week_starts_from_the_usual_week(self):
        self.client.force_login(self.office)
        response = self.client.get(self.week_url())
        row = response.context['rows'][0]
        self.assertFalse(row.entered)
        self.assertEqual([c.value for c in row.cells], USUAL)
        self.assertFalse(any(c.differs for c in row.cells))
        self.assertContains(response, 'Not entered')
        self.assertFalse(WorkDay.objects.exists(), 'Nothing is saved before the Office saves the week')

    def test_save_marks_each_change(self):
        self.client.force_login(self.office)
        response = self.post_week(['8', '6', '8', '8', 'H', '4', ''])
        self.assertEqual(response.status_code, 302)
        self.assertTrue(EnteredWeek.objects.filter(staff=self.person, week_start=self.first).exists())
        self.assertEqual(WorkDay.objects.filter(staff=self.person).count(), 5)
        self.assertEqual(WorkDay.objects.get(date=self.days[1]).hours, Decimal('6'))
        self.assertEqual(DayMark.objects.get(date=self.days[4]).kind, DayMark.Kind.HOLIDAY)

        row = self.client.get(self.week_url()).context['rows'][0]
        self.assertTrue(row.entered)
        self.assertEqual([c.differs for c in row.cells], [False, True, False, False, True, False, False])
        self.assertEqual(row.total, Decimal('34'))

    def test_marks_save_as_day_marks(self):
        self.client.force_login(self.office)
        self.post_week(['O', 'A', 'A/2', '4 H/2', 'H', '', ''])
        marks = {m.date: (m.kind, m.half_day) for m in DayMark.objects.all()}
        self.assertEqual(marks, {
            self.days[0]: (DayMark.Kind.DAY_OFF, False),
            self.days[1]: (DayMark.Kind.ABSENT, False),
            self.days[2]: (DayMark.Kind.ABSENT, True),
            self.days[3]: (DayMark.Kind.HOLIDAY, True),
            self.days[4]: (DayMark.Kind.HOLIDAY, False),
        })
        self.assertEqual(WorkDay.objects.get().hours, Decimal('4'))

    def test_a_second_save_changes_and_clears(self):
        self.client.force_login(self.office)
        self.post_week(['8', '8', '8', '8', 'H', '4', ''])
        self.post_week(['8', '', '8', '8', '7', '4', ''])
        self.assertFalse(WorkDay.objects.filter(date=self.days[1]).exists())
        self.assertFalse(DayMark.objects.exists())
        self.assertEqual(WorkDay.objects.get(date=self.days[4]).hours, Decimal('7'))

    def test_a_wrong_cell_saves_nothing(self):
        self.client.force_login(self.office)
        response = self.post_week(['8', 'x', '8', '8', '8', '4', ''])
        self.assertEqual(response.status_code, 200)
        self.assertFalse(WorkDay.objects.exists())
        self.assertFalse(EnteredWeek.objects.exists())
        row = response.context['rows'][0]
        self.assertTrue(row.cells[1].error)
        self.assertEqual(row.cells[1].value, 'x', 'The typed value stays in the cell')

    def test_copy_last_week(self):
        other = StaffMember.objects.create(name='Casey Casual')
        self.client.force_login(self.office)
        before = self.first - timedelta(days=7)
        self.post_week(['', '', '', '', '', '5', '6'], person=other, first=before)
        response = self.client.get(self.week_url(fill='last'))
        rows = {row.person.pk: row for row in response.context['rows']}
        self.assertEqual([c.value for c in rows[other.pk].cells], ['', '', '', '', '', '5', '6'])

    def test_days_before_the_start_are_not_in_the_sheet(self):
        self.person.start_date = self.days[3]
        self.person.save()
        self.client.force_login(self.office)
        row = self.client.get(self.week_url()).context['rows'][0]
        self.assertEqual([c.disabled for c in row.cells], [True, True, True, False, False, False, False])
        self.post_week(['8', '8', '8', '8', '8', '4', ''])
        self.assertEqual(WorkDay.objects.count(), 3)

    def test_one_person_at_a_time(self):
        other = StaffMember.objects.create(name='Casey Casual')
        self.client.force_login(self.office)
        response = self.client.get(self.week_url(person=self.person.pk))
        self.assertEqual([row.person for row in response.context['rows']], [self.person])
        self.assertContains(response, 'data-testid="week-person"')
        self.post_week(['8'] * 5 + ['', ''])
        self.assertFalse(EnteredWeek.objects.filter(staff=other).exists(), 'Only the rows sent are saved')

    def test_view_sees_saved_hours_only_and_cannot_save(self):
        self.client.force_login(self.viewer)
        row = self.client.get(self.week_url()).context['rows'][0]
        self.assertEqual([c.value for c in row.cells], [''] * 7, 'A week nobody saved is not shown as usual hours')
        self.assertEqual(self.post_week(['8'] * 7).status_code, 403)
        self.assertFalse(WorkDay.objects.exists())


class MonthLockTests(HoursBase):
    def setUp(self):
        super().setUp()
        for month in {hours.month_start(day) for day in self.days}:
            MonthLock.objects.create(month=month, locked_by=self.office)

    def test_a_change_to_a_locked_month_needs_a_reason(self):
        self.client.force_login(self.office)
        response = self.post_week(['8', '6', '8', '8', '8', '4', ''])
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['result'].needs_reason)
        self.assertFalse(WorkDay.objects.exists())

        response = self.post_week(['8', '6', '8', '8', '8', '4', ''], reason='Timesheet corrected')
        self.assertEqual(response.status_code, 302)
        record = WorkDay.history.filter(date=self.days[1]).first()
        self.assertEqual(record.history_change_reason, 'Timesheet corrected')

    def test_saving_with_no_change_needs_no_reason(self):
        self.client.force_login(self.office)
        self.post_week(['8', '6', '8', '8', '8', '4', ''], reason='First entry')
        response = self.post_week(['8', '6', '8', '8', '8', '4', ''])
        self.assertEqual(response.status_code, 302)

    def test_lock_and_open_again(self):
        MonthLock.objects.all().delete()
        month = hours.month_start(self.first)
        self.client.force_login(self.office)
        self.client.post(reverse('staff_month_lock'), {'month': f'{month:%Y-%m}'})
        lock = MonthLock.objects.get()
        self.assertEqual((lock.month, lock.locked_by), (month, self.office))
        self.client.post(reverse('staff_month_lock'), {'month': f'{month:%Y-%m}', 'action': 'unlock'})
        self.assertFalse(MonthLock.objects.exists())

    def test_view_cannot_lock(self):
        self.client.force_login(self.viewer)
        response = self.client.post(reverse('staff_month_lock'), {'month': '2026-01'})
        self.assertEqual(response.status_code, 403)


class MonthTests(HoursBase):
    def test_month_totals_and_weeks_not_entered(self):
        self.client.force_login(self.office)
        self.post_week(['8', '8', 'H', 'A/2', '8', '4', ''])
        month = hours.month_start(self.days[0])
        response = self.client.get(reverse('staff_month') + f'?month={month:%Y-%m}')
        row = response.context['rows'][0]
        in_month = [d for d in self.days if d.month == month.month]
        self.assertEqual(row.hours, sum(
            (v for d, v in zip(self.days, [8, 8, 0, 0, 8, 4, 0]) if d in in_month), 0,
        ))
        self.assertGreaterEqual(row.weeks_not_entered, 1, 'Other weeks of the month are not entered')

    def test_csv_holds_hours_only(self):
        self.client.force_login(self.office)
        self.post_week(['7.5', '8', 'H/2', '', '', '', ''])
        YardCost.objects.create(
            category=YardCost.CostCategory.STAFF, date=self.days[0], description='Wages',
            amount=Decimal('512.34'), staff=self.person,
        )
        month = hours.month_start(self.days[0])
        response = self.client.get(reverse('staff_month_csv') + f'?month={month:%Y-%m}')
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        text = response.content.decode('utf-8-sig')
        self.assertIn('Name,Date,Hours,Day', text)
        if self.days[0].month == month.month:
            self.assertIn(f'Pat Groom,{self.days[0].isoformat()},7.5,', text)
        self.assertNotIn('512', text)
        self.assertNotIn('£', text)


class WarningTests(TestCase):
    def setUp(self):
        self.last = date(2026, 11, 29)
        self.person = StaffMember.objects.create(name='Pat Groom')

    def _work(self, days, hours_each=Decimal('8'), first=None):
        first = first or self.last - timedelta(weeks=rules.REFERENCE_WEEKS) + timedelta(days=1)
        WorkDay.objects.bulk_create([
            WorkDay(staff=self.person, date=first + timedelta(days=n), hours=hours_each) for n in range(days)
        ])

    def keys(self):
        return {w.key for w in rules.warnings(self.person, self.last)}

    def test_48_hours_at_the_limit_is_no_warning(self):
        self._work(102)  # 816 hours in 17 weeks: 48 a week.
        self.assertEqual(rules.average_weekly_hours(self.person, self.last), Decimal('48.0'))
        self.assertNotIn('hours_48', self.keys())

    def test_48_hours_one_hour_over(self):
        self._work(102)
        day = WorkDay.objects.order_by('date').first()
        day.hours += 1
        day.save()
        self.assertIn('hours_48', self.keys())

    def test_48_hours_with_an_opt_out(self):
        self._work(110)
        self.person.opted_out_48h = True
        self.assertNotIn('hours_48', self.keys())

    def test_fewer_than_2_days_off_in_14(self):
        self._work(13, first=self.last - timedelta(days=13))
        self.assertIn('rest_14', self.keys())

    def test_2_days_off_in_14_is_no_warning(self):
        self._work(12, first=self.last - timedelta(days=13))
        self.assertNotIn('rest_14', self.keys())

    def test_no_rest_warning_for_a_new_starter(self):
        self.person.start_date = self.last - timedelta(days=5)
        self._work(6, first=self.person.start_date)
        self.assertNotIn('rest_14', self.keys())


class HolidayTests(TestCase):
    def test_irregular_hours_build_up_at_12_07_percent(self):
        person = StaffMember.objects.create(name='Casey Casual', irregular_hours=True)
        # 100 hours in the leave year: 5 days of 20.
        for n in range(5):
            WorkDay.objects.create(staff=person, date=date(2026, 3, 2) + timedelta(days=n * 30), hours=Decimal('20'))
        result = rules.holiday(person, date(2026, 6, 30))
        self.assertEqual(result['kind'], 'hours')
        self.assertTrue(result['rate_applies'])
        self.assertEqual(result['worked'], Decimal('100'))
        self.assertEqual(result['built_up'], Decimal('12.07'))

    def test_regular_hours_count_days_left(self):
        person = StaffMember.objects.create(name='Pat Groom', holiday_allowance=Decimal('28'), leave_year_start=4)
        DayMark.objects.create(staff=person, date=date(2026, 3, 31), kind=DayMark.Kind.HOLIDAY)
        DayMark.objects.create(staff=person, date=date(2026, 4, 1), kind=DayMark.Kind.HOLIDAY)
        DayMark.objects.create(staff=person, date=date(2026, 4, 2), kind=DayMark.Kind.HOLIDAY, half_day=True)
        DayMark.objects.create(staff=person, date=date(2026, 4, 3), kind=DayMark.Kind.ABSENT)
        result = rules.holiday(person, date(2026, 6, 30))
        self.assertEqual((result['first'], result['last']), (date(2026, 4, 1), date(2027, 3, 31)))
        self.assertEqual(result['used'], Decimal('1.5'))
        self.assertEqual(result['left'], Decimal('26.5'))


class PayAndAccessTests(HoursBase):
    def test_a_wages_cost_links_to_a_person_and_shows_on_their_page(self):
        self.client.force_login(self.office)
        response = self.client.post(reverse('yard_cost_create'), {
            'category': 'staff', 'date': self.today.isoformat(), 'supplier': '', 'description': 'November wages',
            'amount': '850.00', 'vat_amount': '0', 'staff': self.person.pk, 'notes': '',
        })
        self.assertEqual(response.status_code, 302)
        cost = YardCost.objects.get()
        self.assertEqual(cost.staff, self.person)
        page = self.client.get(reverse('staff_detail', args=[self.person.pk]))
        self.assertContains(page, 'data-testid="person-hours"')
        self.assertContains(page, 'November wages')
        self.assertEqual(page.context['hours_months'][0]['paid'], Decimal('850.00'))

    def test_only_a_wages_cost_can_have_a_person(self):
        form = YardCostForm(data={
            'category': 'hay', 'date': self.today.isoformat(), 'description': 'Hay', 'amount': '10',
            'vat_amount': '0', 'staff': self.person.pk,
        }, show_staff=True)
        self.assertFalse(form.is_valid())
        self.assertIn('staff', form.errors)

    def test_without_staff_hours_the_cost_form_keeps_the_link(self):
        cost = YardCost.objects.create(
            category='staff', date=self.today, description='Wages', amount=Decimal('100'), staff=self.person,
        )
        self.client.force_login(self.staff_only)
        page = self.client.get(reverse('yard_cost_update', args=[cost.pk]))
        self.assertNotIn('staff', page.context['form'].fields)
        self.client.post(reverse('yard_cost_update', args=[cost.pk]), {
            'category': 'staff', 'date': self.today.isoformat(), 'supplier': '', 'description': 'Wages (changed)',
            'amount': '100', 'vat_amount': '0', 'notes': '',
        })
        cost.refresh_from_db()
        self.assertEqual((cost.description, cost.staff), ('Wages (changed)', self.person))

    def test_staff_without_staff_hours_sees_no_hours_and_no_pay(self):
        YardCost.objects.create(
            category='staff', date=self.today, description='Secret wages', amount=Decimal('100'), staff=self.person,
        )
        self.client.force_login(self.staff_only)
        page = self.client.get(reverse('staff_detail', args=[self.person.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'data-testid="person-hours"')
        self.assertNotContains(page, 'Secret wages')
        self.assertNotContains(page, 'data-testid="hours-tab"')
        self.assertEqual(self.client.get(reverse('staff_hours')).status_code, 302)
        self.assertEqual(self.client.get(reverse('staff_month_csv')).status_code, 302)

    def test_staff_hours_without_staff(self):
        self.client.force_login(self.hours_only)
        page = self.client.get(reverse('staff_hours'))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, f'href="{reverse("staff_hours")}" data-nav="staff"')
        self.assertEqual(self.client.get(reverse('staff_detail', args=[self.person.pk])).status_code, 302)
        own = self.client.get(reverse('staff_person_hours', args=[self.person.pk]))
        self.assertEqual(own.status_code, 200)
        self.assertContains(own, 'data-testid="person-hours"')
        self.assertNotContains(own, 'data-testid="add-payment"', msg_prefix='Add a payment needs Full on Costs too')

    def test_hours_settings(self):
        self.client.force_login(self.office)
        url = reverse('staff_hours_settings', args=[self.person.pk])
        response = self.client.post(url, {
            'usual_0': '7.5', 'usual_1': '7.5', 'usual_2': '', 'usual_3': '', 'usual_4': '', 'usual_5': '',
            'usual_6': '', 'holiday_allowance': '20', 'leave_year_start': '4', 'opted_out_48h': 'on',
            'opt_out_date': '',
        })
        self.assertEqual(response.status_code, 200, 'An opt-out needs a date')
        self.assertIn('opt_out_date', response.context['form'].errors)
        response = self.client.post(url, {
            'usual_0': '7.5', 'usual_1': '7.5', 'usual_2': '', 'usual_3': '', 'usual_4': '', 'usual_5': '',
            'usual_6': '', 'holiday_allowance': '20', 'leave_year_start': '4', 'opted_out_48h': 'on',
            'opt_out_date': (self.today - timedelta(days=3)).isoformat(),
        })
        self.assertEqual(response.status_code, 302)
        self.person.refresh_from_db()
        self.assertEqual(self.person.usual_hours, ['7.5', '7.5', '', '', '', '', ''])
        self.assertTrue(self.person.opted_out_48h)
        self.assertEqual(self.person.leave_year_start, 4)

    def test_view_cannot_change_settings(self):
        self.client.force_login(self.viewer)
        response = self.client.post(reverse('staff_hours_settings', args=[self.person.pk]), {'usual_0': '1'})
        self.assertEqual(response.status_code, 403)


class OfficeFigureTests(HoursBase):
    def test_staff_hours_figure_until_the_month_is_locked(self):
        last_month = hours.month_start(hours.month_start(self.today) - timedelta(days=1))
        WorkDay.objects.create(staff=self.person, date=last_month + timedelta(days=2), hours=Decimal('7.5'))
        tile = metrics._staff_hours(self.today)
        self.assertEqual(tile['value'], '7.5')
        self.assertIn(f'{last_month:%B}: not sent to payroll', tile['meta'])
        MonthLock.objects.create(month=last_month)
        self.assertIsNone(metrics._staff_hours(self.today))

    def test_no_figure_with_no_hours(self):
        self.assertIsNone(metrics._staff_hours(self.today))


class PersonalDataTests(HoursBase):
    def test_export_holds_hours_and_payments(self):
        WorkDay.objects.create(staff=self.person, date=self.days[0], hours=Decimal('8'))
        DayMark.objects.create(staff=self.person, date=self.days[1], kind=DayMark.Kind.HOLIDAY, half_day=True)
        YardCost.objects.create(
            category='staff', date=self.days[0], description='Wages', amount=Decimal('80'), staff=self.person,
        )
        archive = zipfile.ZipFile(io.BytesIO(gdpr.export_staff_member(self.person)))
        hours_csv = archive.read('hours.csv').decode('utf-8-sig')
        self.assertIn(f'{self.days[0].isoformat()},8,', hours_csv)
        self.assertIn('Holiday (half day)', hours_csv)
        self.assertIn('Wages', archive.read('payments.csv').decode('utf-8-sig'))
        self.assertIn('hours_settings.csv', archive.namelist())

    def test_delete_removes_hours_and_their_history(self):
        WorkDay.objects.create(staff=self.person, date=self.days[0], hours=Decimal('8'))
        DayMark.objects.create(staff=self.person, date=self.days[1], kind=DayMark.Kind.ABSENT)
        cost = YardCost.objects.create(
            category='staff', date=self.days[0], description='Wages', amount=Decimal('80'), staff=self.person,
        )
        pk = self.person.pk
        gdpr.delete_staff_member(self.person)
        self.assertFalse(WorkDay.history.filter(staff_id=pk).exists())
        self.assertFalse(DayMark.history.filter(staff_id=pk).exists())
        cost.refresh_from_db()
        self.assertIsNone(cost.staff, 'The cost stays: it is the yard\'s record')

    def test_hours_retention(self):
        old = self.today.replace(year=self.today.year - 7)
        WorkDay.objects.create(staff=self.person, date=old, hours=Decimal('8'))
        DayMark.objects.create(staff=self.person, date=old + timedelta(days=1), kind=DayMark.Kind.HOLIDAY)
        EnteredWeek.objects.create(staff=self.person, week_start=hours.monday(old))
        WorkDay.objects.create(staff=self.person, date=self.days[0], hours=Decimal('8'))
        self.assertEqual(gdpr.apply_hours_retention(), 2)
        self.assertEqual(list(WorkDay.objects.values_list('date', flat=True)), [self.days[0]])
        self.assertFalse(WorkDay.history.filter(date=old).exists())
        self.assertFalse(EnteredWeek.objects.exists())
