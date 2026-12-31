"""Send the Payroll month to Xero Payroll (UK) as timesheets
(staff/xero_payroll.py; docs/OWNERS_AND_STAFF_FEEDBACK_PLAN.md, 5).
Xero is a fake here: these tests check what EquiTab asks of it."""

import base64
import json
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.roles_testutils import make_admin
from xero_integration.client import XeroAPIError
from xero_integration.models import XeroConnection, XeroEmployeeMapping, XeroTimesheetPush

from . import xero_payroll
from .models import MonthLock, StaffMember, WorkDay

FIRST = date(2026, 10, 1)
LAST = date(2026, 10, 31)


def token(scopes):
    payload = base64.urlsafe_b64encode(json.dumps({'scope': scopes}).encode()).decode().rstrip('=')
    return f'e30.{payload}.sig'


def connect(scopes=('accounting.invoices', 'payroll.timesheets'), rate='rate-1'):
    conn = XeroConnection.get_connection()
    conn.access_token = token(list(scopes))
    conn.refresh_token = 'refresh'
    conn.token_expires_at = timezone.now() + timedelta(minutes=20)
    conn.connected_at = timezone.now()
    conn.is_active = True
    conn.xero_tenant_id = 'tenant-1'
    conn.xero_tenant_name = 'Hawthorn Livery'
    conn.payroll_earnings_rate_id = rate
    conn.payroll_earnings_rate_name = 'Ordinary hours' if rate else ''
    conn.save()
    return conn


class FakeXero:
    """What Xero Payroll holds, and every call EquiTab made."""

    calendars = {'cal-month': {'type': 'Monthly', 'start': '2026-12-01'},
                 'cal-week': {'type': 'Weekly', 'start': '2026-12-14'}}

    def __init__(self):
        self.sheets = {}
        self.calls = []
        self.fail_for = set()
        # The next call of this name works in Xero, but its answer is lost.
        self.lose_reply_of = ''
        self.next_id = 0

    def _id(self, kind):
        self.next_id += 1
        return f'{kind}-{self.next_id}'

    def _lose_reply(self, name):
        if self.lose_reply_of == name:
            self.lose_reply_of = ''
            raise XeroAPIError('Network error talking to Xero: timed out')

    def __call__(self, connection=None):
        return self

    def payroll_employees(self):
        return [{'id': 'emp-ella', 'name': 'Ella Hughes', 'calendar': 'cal-month'},
                {'id': 'emp-sam', 'name': 'Sam Patel', 'calendar': 'cal-week'}]

    def payroll_earnings_rates(self):
        return [{'id': 'rate-1', 'name': 'Ordinary hours', 'type': 'RatePerUnit'}]

    def payroll_calendar(self, calendar_id):
        self.calls.append(('calendar', calendar_id))
        return self.calendars[calendar_id]

    def payroll_timesheets(self, employee_id, start, end):
        return [s for s in self.sheets.values() if s['employeeID'] == employee_id and s['startDate'] == start.isoformat()]

    def create_timesheet(self, body, idempotency_key=None):
        if body['employeeID'] in self.fail_for:
            raise XeroAPIError('Xero API error: 400 (The employee is not on this calendar)', status_code=400)
        self.calls.append(('create', body['employeeID'], body['startDate'], len(body['timesheetLines'])))
        sheet = {**body, 'timesheetID': self._id('ts'), 'status': 'Draft',
                 'timesheetLines': [{**line, 'timesheetLineID': self._id('line')} for line in body['timesheetLines']]}
        self.sheets[sheet['timesheetID']] = sheet
        self._lose_reply('create')
        return sheet

    def payroll_timesheet_lines(self, timesheet_id):
        return list(self.sheets[timesheet_id]['timesheetLines'])

    def add_timesheet_line(self, timesheet_id, line, idempotency_key=None):
        self.calls.append(('add', timesheet_id, line['date']))
        made = {**line, 'timesheetLineID': self._id('line')}
        self.sheets[timesheet_id]['timesheetLines'].append(made)
        self._lose_reply('add')
        return made

    def delete_timesheet_line(self, timesheet_id, line_id):
        self.calls.append(('delete-line', timesheet_id, line_id))
        sheet = self.sheets[timesheet_id]
        sheet['timesheetLines'] = [line for line in sheet['timesheetLines'] if line['timesheetLineID'] != line_id]


class PeriodTests(TestCase):
    def test_monthly(self):
        self.assertEqual(xero_payroll.periods('Monthly', date(2026, 12, 1), FIRST, LAST), [(FIRST, LAST)])

    def test_monthly_from_the_15th(self):
        self.assertEqual(xero_payroll.periods('Monthly', date(2026, 12, 15), FIRST, LAST), [
            (date(2026, 9, 15), date(2026, 10, 14)), (date(2026, 10, 15), date(2026, 11, 14))])

    def test_weekly(self):
        weeks = xero_payroll.periods('Weekly', date(2026, 12, 14), FIRST, LAST)
        self.assertEqual(weeks[0], (date(2026, 9, 28), date(2026, 10, 4)))
        self.assertEqual(weeks[-1], (date(2026, 10, 26), date(2026, 11, 1)))
        self.assertEqual(len(weeks), 5)

    def test_unknown(self):
        with self.assertRaises(ValueError):
            xero_payroll.periods('Lunar', FIRST, FIRST, LAST)


@override_settings(XERO_PAYROLL_ENABLED=True, INVOICE_SEND_ASYNC=False)
class SendMonthTests(TestCase):
    def setUp(self):
        self.office = make_admin(username='office')
        self.client.force_login(self.office)
        self.ella = StaffMember.objects.create(name='Ella Hughes', pay_type='hourly', start_date=date(2025, 1, 1))
        self.sam = StaffMember.objects.create(name='Sam Patel', pay_type='hourly', start_date=date(2025, 1, 1))
        self.josh = StaffMember.objects.create(name='Josh Reed', pay_type='salary', start_date=date(2025, 1, 1))
        for person in (self.ella, self.sam, self.josh):
            for day in (date(2026, 10, 1), date(2026, 10, 2), date(2026, 10, 30)):
                WorkDay.objects.create(staff=person, date=day, hours=Decimal('7.5'))
        connect()
        for person, employee, cal in ((self.ella, 'emp-ella', 'cal-month'), (self.sam, 'emp-sam', 'cal-week')):
            XeroEmployeeMapping.objects.create(staff=person, xero_employee_id=employee, xero_employee_name=person.name,
                                               payroll_calendar_id=cal, xero_tenant_id='tenant-1')
        self.xero = FakeXero()
        patcher = patch('xero_integration.client.XeroClient', self.xero)
        patcher.start()
        self.addCleanup(patcher.stop)

    def send(self):
        return self.client.post(reverse('staff_month_xero'), {'month': '2026-10'}, follow=True)

    def test_hourly_staff_get_draft_timesheets_and_the_month_locks(self):
        page = self.send()
        self.assertContains(page, '2 timesheets sent to Xero (45 hours), as drafts.')
        creates = [call for call in self.xero.calls if call[0] == 'create']
        # Ella: one monthly sheet with 3 lines. Sam: weekly, 2 weeks with hours.
        self.assertIn(('create', 'emp-ella', '2026-10-01', 3), creates)
        self.assertIn(('create', 'emp-sam', '2026-09-28', 2), creates)
        self.assertIn(('create', 'emp-sam', '2026-10-26', 1), creates)
        self.assertNotIn('emp-josh', str(self.xero.calls))
        self.assertTrue(MonthLock.objects.filter(month=FIRST).exists())
        push = XeroTimesheetPush.objects.get(staff=self.ella)
        self.assertEqual((push.status, push.hours), ('sent', Decimal('22.5')))
        line = next(iter(self.xero.sheets.values()))['timesheetLines'][0]
        self.assertEqual((line['earningsRateID'], line['numberOfUnits']), ('rate-1', 7.5))

    def test_a_period_from_the_month_before_gets_lines_added(self):
        # Sam's week 28 Sep to 4 Oct was sent with September.
        self.xero.sheets['ts-old'] = {'timesheetID': 'ts-old', 'employeeID': 'emp-sam', 'startDate': '2026-09-28',
                                      'status': 'Draft', 'timesheetLines': []}
        self.send()
        self.assertIn(('add', 'ts-old', '2026-10-01'), self.xero.calls)
        self.assertEqual(len(self.xero.sheets['ts-old']['timesheetLines']), 2)

    def test_an_approved_timesheet_is_not_changed(self):
        self.xero.sheets['ts-old'] = {'timesheetID': 'ts-old', 'employeeID': 'emp-sam', 'startDate': '2026-09-28',
                                      'status': 'Approved', 'timesheetLines': []}
        page = self.send()
        self.assertContains(page, 'Sam Patel: not sent.')
        self.assertContains(page, 'is approved. Change it to draft in Xero')
        self.assertFalse(MonthLock.objects.exists())

    def test_a_failure_leaves_the_month_open_and_says_why(self):
        self.xero.fail_for.add('emp-ella')
        page = self.send()
        self.assertContains(page, 'Ella Hughes: not sent.')
        self.assertContains(page, 'The employee is not on this calendar')
        self.assertFalse(MonthLock.objects.exists())
        self.assertEqual(XeroTimesheetPush.objects.get(staff=self.ella).status, 'failed')

    def test_a_second_send_takes_the_first_lines_away(self):
        self.send()
        MonthLock.objects.all().delete()  # Opened again.
        WorkDay.objects.filter(staff=self.ella, date=date(2026, 10, 30)).delete()
        self.send()
        deleted = [call for call in self.xero.calls if call[0] == 'delete-line']
        self.assertEqual(len(deleted), 6)  # Ella 3, Sam 2 + 1.
        ella_sheet = next(s for s in self.xero.sheets.values() if s['employeeID'] == 'emp-ella')
        self.assertEqual(len(ella_sheet['timesheetLines']), 2)
        self.assertEqual(XeroTimesheetPush.objects.get(staff=self.ella).push_round, 2)

    def hours_in_xero(self, employee):
        return sorted((line['date'], line['numberOfUnits']) for sheet in self.xero.sheets.values()
                      if sheet['employeeID'] == employee for line in sheet['timesheetLines'])

    OCTOBER = [('2026-10-01', 7.5), ('2026-10-02', 7.5), ('2026-10-30', 7.5)]

    def test_a_lost_answer_to_a_new_timesheet_does_not_double_the_hours(self):
        self.xero.lose_reply_of = 'create'
        self.assertContains(self.send(), 'Ella Hughes: not sent.')
        self.send()
        self.assertEqual(self.hours_in_xero('emp-ella'), self.OCTOBER)
        self.assertTrue(MonthLock.objects.filter(month=FIRST).exists())

    def test_a_lost_answer_to_an_added_line_does_not_double_the_hours(self):
        self.xero.sheets['ts-old'] = {'timesheetID': 'ts-old', 'employeeID': 'emp-sam', 'startDate': '2026-09-28',
                                      'status': 'Draft', 'timesheetLines': []}
        self.xero.lose_reply_of = 'add'
        self.assertContains(self.send(), 'Sam Patel: not sent.')
        self.send()
        self.assertEqual(self.hours_in_xero('emp-sam'), self.OCTOBER)

    def test_no_answer_and_nothing_made_in_xero_sends_the_hours_once(self):
        with patch.object(self.xero, 'create_timesheet', side_effect=XeroAPIError('Network error talking to Xero')):
            self.assertContains(self.send(), 'Ella Hughes: not sent.')
        self.send()
        self.assertEqual(self.hours_in_xero('emp-ella'), self.OCTOBER)
        self.assertEqual(self.hours_in_xero('emp-sam'), self.OCTOBER)

    def test_a_lost_answer_keeps_a_line_that_the_yard_typed_in_xero(self):
        self.xero.lose_reply_of = 'create'
        self.send()
        sheet = next(s for s in self.xero.sheets.values() if s['employeeID'] == 'emp-ella')
        sheet['timesheetLines'].append({'timesheetLineID': 'typed', 'date': '2026-10-01T00:00:00',
                                        'earningsRateID': 'rate-overtime', 'numberOfUnits': 2})
        self.send()
        self.assertEqual(self.hours_in_xero('emp-ella'), sorted([*self.OCTOBER, ('2026-10-01T00:00:00', 2)]))

    def test_with_a_worker_it_goes_in_the_background(self):
        with override_settings(INVOICE_SEND_ASYNC=True):
            page = self.send()
        self.assertContains(page, 'Sending October 2026 to Xero in the background.')
        # The tests run the task at once: the lines show the result.
        self.assertTrue(MonthLock.objects.filter(month=FIRST).exists())
        page = self.client.get(f"{reverse('staff_month')}?month=2026-10")
        self.assertContains(page, 'In Xero: 22.5 h')

    def test_a_sent_month_is_not_sent_twice(self):
        MonthLock.objects.create(month=FIRST)
        page = self.send()
        self.assertContains(page, 'was sent already')
        self.assertEqual(self.xero.calls, [])

    def test_a_month_not_over_is_not_sent(self):
        this_month = timezone.localdate().replace(day=1)
        page = self.client.post(reverse('staff_month_xero'), {'month': f'{this_month:%Y-%m}'}, follow=True)
        self.assertContains(page, 'is not over yet')

    def test_the_payroll_page_shows_the_button(self):
        page = self.client.get(f"{reverse('staff_month')}?month=2026-10")
        self.assertContains(page, 'Send October to Xero</button>')
        self.assertContains(page, 'Mark as sent, without Xero')

    def test_not_ready_points_at_the_setup(self):
        XeroEmployeeMapping.objects.filter(staff=self.sam).delete()
        self.josh.pay_type = ''
        self.josh.save()
        page = self.client.get(f"{reverse('staff_month')}?month=2026-10")
        self.assertContains(page, 'data-testid="xero-not-ready"')
        self.assertContains(page, 'Link 1 person to Xero.')
        self.assertContains(page, 'Set hourly or salary for Josh Reed.')
        self.assertNotContains(page, 'data-testid="send-to-xero"')

    def test_an_old_connection_asks_to_connect_again(self):
        connect(scopes=('accounting.invoices',))
        page = self.client.get(f"{reverse('staff_month')}?month=2026-10")
        self.assertContains(page, 'data-testid="xero-reconnect"')
        # A full page load: Xero's sign-in cannot open inside the page (htmx).
        self.assertContains(page, 'hx-boost="false" data-testid="xero-reconnect-link"')

    def test_setup_links_people_by_name_and_saves_the_rate(self):
        XeroEmployeeMapping.objects.all().delete()
        connect(rate='')
        url = f"{reverse('staff_xero_setup')}?month=2026-10"
        page = self.client.get(url)
        self.assertContains(page, '(same name in Xero)', count=2)
        self.assertNotContains(page, 'Josh Reed')
        self.client.post(url, {'rate': 'rate-1', f'employee-{self.ella.pk}': 'emp-ella', f'employee-{self.sam.pk}': ''})
        conn = XeroConnection.get_connection()
        self.assertEqual(conn.payroll_earnings_rate_name, 'Ordinary hours')
        mapping = XeroEmployeeMapping.objects.get(staff=self.ella)
        self.assertEqual((mapping.xero_employee_id, mapping.payroll_calendar_id), ('emp-ella', 'cal-month'))
        self.assertFalse(XeroEmployeeMapping.objects.filter(staff=self.sam).exists())


class OffByDefaultTests(TestCase):
    def test_no_xero_on_payroll_when_off(self):
        self.client.force_login(make_admin(username='office'))
        connect()
        page = self.client.get(f"{reverse('staff_month')}?month=2026-10")
        self.assertNotContains(page, 'Xero</button>')
        self.assertEqual(self.client.get(reverse('staff_xero_setup')).status_code, 404)

    def test_connect_asks_for_payroll_only_when_on(self):
        from xero_integration.client import XeroClient
        self.assertNotIn('payroll', XeroClient.get_authorization_url('s'))
        with override_settings(XERO_PAYROLL_ENABLED=True):
            self.assertIn('payroll.timesheets', XeroClient.get_authorization_url('s'))
