"""The Staff tabs after the December 2026 feedback
(docs/OWNERS_AND_STAFF_FEEDBACK_PLAN.md): This week | Payroll | People,
hourly or salary, the extras and the changes of a month, and no payroll
secrets in the app.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from core.roles_testutils import make_admin, make_user_with_access

from . import gdpr, hours
from .models import MonthLock, MonthNote, StaffMember, WorkDay

FIRST = date(2026, 10, 1)
LAST = date(2026, 10, 31)


def payroll_url(first=FIRST):
    return f"{reverse('staff_month')}?month={first:%Y-%m}"


class StaffTabsTests(TestCase):
    def setUp(self):
        self.office = make_admin(username='office')
        self.staff_only = make_user_with_access('staff_only', staff='full')
        self.hours_only = make_user_with_access('hours_only', staff_hours='full')
        self.person = StaffMember.objects.create(name='Ella Hughes', pay_type='hourly', start_date=date(2025, 3, 1))

    def tabs(self, page):
        html = page.content.decode()
        return [label for label, testid in (('This week', 'week-tab'), ('Payroll', 'payroll-tab'),
                                            ('People', 'people-tab')) if f'data-testid="{testid}"' in html]

    def test_three_tabs_with_this_week_first(self):
        self.client.force_login(self.office)
        page = self.client.get(reverse('staff_list'))
        self.assertEqual(self.tabs(page), ['This week', 'Payroll', 'People'])
        html = page.content.decode()
        self.assertLess(html.index('week-tab'), html.index('payroll-tab'))
        self.assertLess(html.index('payroll-tab'), html.index('people-tab'))

    def test_hours_and_rota_are_one_tab(self):
        self.client.force_login(self.office)
        for name in ('staff_hours', 'staff_rota'):
            page = self.client.get(reverse(name))
            self.assertContains(page, 'data-testid="week-switch"')
            self.assertContains(page, 'aria-current="page">This week</a>')

    def test_a_role_without_hours_gets_the_rota_and_people(self):
        self.client.force_login(self.staff_only)
        page = self.client.get(reverse('staff_list'))
        self.assertEqual(self.tabs(page), ['This week', 'People'])
        self.assertContains(page, f'href="{reverse("staff_rota")}" data-testid="week-tab"')
        self.assertNotContains(page, 'data-testid="week-switch"')
        self.assertNotContains(page, 'data-testid="staff-pay"')

    def test_a_role_with_hours_only_gets_this_week_and_payroll(self):
        self.client.force_login(self.hours_only)
        page = self.client.get(reverse('staff_hours'))
        self.assertEqual(self.tabs(page), ['This week', 'Payroll'])

    def test_the_sidebar_opens_this_week(self):
        self.client.force_login(self.office)
        page = self.client.get(reverse('staff_list')).content.decode()
        self.assertIn(f'href="{reverse("staff_hours")}" data-nav="staff"', page)

    def test_the_week_sheet_shows_hourly_or_salary(self):
        self.client.force_login(self.office)
        page = self.client.get(reverse('staff_hours'))
        self.assertContains(page, 'data-testid="week-pay-type">Hourly</span>')

    def test_people_shows_joined_pay_and_log_in(self):
        self.client.force_login(self.office)
        page = self.client.get(reverse('staff_list'))
        self.assertContains(page, '<th>Joined</th>')
        self.assertContains(page, '<th>Log in</th>')
        self.assertContains(page, 'data-testid="staff-joined">Mar 2025</td>')
        self.assertContains(page, 'data-testid="staff-pay">Hourly</td>')

    def test_pay_type_is_set_in_the_hours_settings(self):
        self.client.force_login(self.office)
        url = reverse('staff_hours_settings', args=[self.person.pk])
        page = self.client.get(url)
        self.assertContains(page, 'The rate, NI number, tax code and bank details stay in Xero.')
        self.client.post(url, {'pay_type': 'salary', 'leave_year_start': 1})
        self.person.refresh_from_db()
        self.assertEqual(self.person.pay_type, 'salary')


class PayrollTests(TestCase):
    def setUp(self):
        self.office = make_admin(username='office')
        self.viewer = make_user_with_access('viewer', staff='view', staff_hours='view')
        self.ella = StaffMember.objects.create(name='Ella Hughes', pay_type='hourly', start_date=date(2026, 10, 6))
        self.josh = StaffMember.objects.create(name='Josh Reed', pay_type='salary', start_date=date(2024, 1, 1))
        WorkDay.objects.create(staff=self.ella, date=date(2026, 10, 7), hours=Decimal('8'))
        self.client.force_login(self.office)

    def test_the_columns(self):
        page = self.client.get(payroll_url())
        for heading in ('Name', 'Pay', 'Hours', 'Holiday', 'Sick', 'Extras this month', 'Changes'):
            self.assertContains(page, f'>{heading}</th>')
        self.assertContains(page, 'Payroll')
        self.assertContains(page, 'Started 6 Oct')

    def test_save_the_extras(self):
        self.client.post(payroll_url(), {
            f'extras-{self.ella.pk}': ' 4 h overtime ', f'extras-{self.josh.pk}': '',
        })
        self.assertEqual(MonthNote.objects.get(staff=self.ella, month=FIRST).extras, '4 h overtime')
        self.assertFalse(MonthNote.objects.filter(staff=self.josh).exists())
        page = self.client.get(payroll_url())
        self.assertContains(page, 'value="4 h overtime"')
        # Emptied: the note goes.
        self.client.post(payroll_url(), {f'extras-{self.ella.pk}': ''})
        self.assertFalse(MonthNote.objects.exists())

    def test_view_cannot_save_extras(self):
        self.client.force_login(self.viewer)
        self.client.post(payroll_url(), {f'extras-{self.ella.pk}': 'Bonus'})
        self.assertFalse(MonthNote.objects.exists())
        self.assertNotContains(self.client.get(payroll_url()), 'data-testid="extras-input"')

    def test_the_send_button_names_the_month(self):
        self.assertContains(self.client.get(payroll_url()), 'Send October to payroll</button>')

    def test_changes_hours_after_sending(self):
        MonthLock.objects.create(month=FIRST)
        monday = hours.monday(date(2026, 10, 7))
        data = {f'row-{self.ella.pk}': '1', hours.cell_name(self.ella, date(2026, 10, 7)): '6'}
        result = hours.save_week(monday, [self.ella], data, self.office, 'Timesheet corrected')
        self.assertEqual(result.changed, 1)
        changes = hours.month_changes([self.ella, self.josh], FIRST, LAST)
        self.assertIn('1 day changed after sending', changes[self.ella.pk])
        self.assertEqual(changes[self.josh.pk], [])

    def test_changes_pay_type_and_leave(self):
        self.josh.pay_type = 'hourly'
        self.josh.save()
        changes = hours.month_changes([self.josh], date.today().replace(day=1), date.today() + timedelta(days=1))
        self.assertIn('Pay now hourly', changes[self.josh.pk])
        self.josh.end_date = date(2026, 10, 20)
        changes = hours.month_changes([self.josh], FIRST, LAST)
        self.assertIn('Left 20 Oct', changes[self.josh.pk])

    def test_the_extras_are_in_the_export_and_go_with_the_person(self):
        MonthNote.objects.create(staff=self.ella, month=FIRST, extras='£50 bonus')
        import io
        import zipfile
        archive = zipfile.ZipFile(io.BytesIO(gdpr.export_staff_member(self.ella)))
        self.assertIn('£50 bonus', archive.read('payroll_extras.csv').decode())
        gdpr.delete_staff_member(self.ella)
        self.assertFalse(MonthNote.objects.exists())
        self.assertFalse(MonthNote.history.model.objects.exists())


class NoPayrollSecretsTests(TestCase):
    """The NI number, tax code, rate and bank details stay in Xero."""

    def test_the_staff_models_hold_none(self):
        names = {field.name for field in StaffMember._meta.get_fields()}
        for secret in ('ni_number', 'national_insurance', 'tax_code', 'sort_code', 'account_number',
                       'bank_details', 'pay_rate', 'salary'):
            self.assertNotIn(secret, names)
