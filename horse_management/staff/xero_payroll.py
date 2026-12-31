"""Send the Payroll month to Xero Payroll (UK) as timesheets
(docs/OWNERS_AND_STAFF_FEEDBACK_PLAN.md, 5).

For each person paid hourly and linked to a Xero employee: a line for
each day with hours, on the pay item the yard chose ("Ordinary hours"),
in the timesheet of each of their pay periods in the month. A pay period
that starts in the month before already has its timesheet (sent then):
the days of this month are added to it.

Salaried people get no timesheet: Xero pays the salary, and hours on a
pay item for hours would add to it. Holiday, days off and absences are
not sent: leave is managed in Xero.

The lines EquiTab made in Xero are kept (XeroTimesheetPush.made), so a
second send of the same month, after it was opened again, takes them away
first. So are the lines that Xero did not answer for: it can have them.
Only lines are taken away, never a timesheet: a timesheet that EquiTab
made can hold the next month's days too. Only draft timesheets are
changed: an approved one is the payroll's.
"""

from __future__ import annotations

import calendar
import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction

from . import hours
from .models import MonthLock, StaffMember, WorkDay

logger = logging.getLogger(__name__)

# Days in each kind of Xero pay calendar; the others go by months.
PERIOD_DAYS = {'Weekly': 7, 'Fortnightly': 14, 'FourWeekly': 28}
PERIOD_MONTHS = {'Monthly': 1, 'Quarterly': 3, 'Annual': 12}


def _add_months(day, months):
    month = day.month - 1 + months
    year = day.year + month // 12
    month = month % 12 + 1
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def periods(calendar_type, anchor, first, last):
    """The pay periods [(start, end)] of a Xero calendar that overlap the
    days ``first`` to ``last``. ``anchor`` is the start of one period."""
    if calendar_type in PERIOD_DAYS:
        length = PERIOD_DAYS[calendar_type]
        start = anchor + timedelta(days=((first - anchor).days // length) * length)
        result = []
        while start <= last:
            result.append((start, start + timedelta(days=length - 1)))
            start += timedelta(days=length)
        return result
    if calendar_type in PERIOD_MONTHS:
        step = PERIOD_MONTHS[calendar_type]
        start = anchor
        while start > first:
            start = _add_months(start, -step)
        result = []
        while start <= last:
            following = _add_months(start, step)
            if following > first:
                result.append((start, following - timedelta(days=1)))
            start = following
        return result
    raise ValueError(f'EquiTab cannot read the Xero pay calendar "{calendar_type or "unknown"}".')


# ── What is missing before a send ────────────────────────────────────────────

@dataclass
class Readiness:
    on: bool = False              # XERO_PAYROLL_ENABLED and Xero connected
    has_payroll: bool = False     # the connection may send timesheets
    rate_name: str = ''           # the pay item chosen, or ''
    to_send: list = field(default_factory=list)
    not_linked: list = field(default_factory=list)
    no_pay_type: list = field(default_factory=list)
    salaried: list = field(default_factory=list)

    @property
    def ready(self):
        return self.has_payroll and bool(self.rate_name) and not self.not_linked and not self.no_pay_type


def readiness(people):
    from django.conf import settings

    from xero_integration.models import XeroConnection, XeroEmployeeMapping

    result = Readiness()
    if not getattr(settings, 'XERO_PAYROLL_ENABLED', False):
        return result
    conn = XeroConnection.for_payroll()
    result.on = conn.is_connected
    result.has_payroll = conn.has_payroll
    result.rate_name = conn.payroll_earnings_rate_name if conn.payroll_earnings_rate_id else ''
    linked = set(XeroEmployeeMapping.objects.filter(
        staff__in=people, xero_tenant_id=conn.xero_tenant_id,
    ).values_list('staff_id', flat=True))
    for person in people:
        if person.pay_type == StaffMember.PayType.SALARY:
            result.salaried.append(person)
        elif person.pay_type != StaffMember.PayType.HOURLY:
            result.no_pay_type.append(person)
        elif person.pk not in linked:
            result.not_linked.append(person)
        else:
            result.to_send.append(person)
    return result


# ── The send ─────────────────────────────────────────────────────────────────

@dataclass
class SendResult:
    sent: list = field(default_factory=list)       # (person, hours)
    failed: list = field(default_factory=list)     # (person, message)
    skipped: list = field(default_factory=list)    # (person, why)
    locked: bool = False


def _number(hours_value):
    value = Decimal(hours_value).normalize()
    return int(value) if value == value.to_integral() else float(value)


def _undo(client, push):
    """Take away what an earlier send made in Xero. A timesheet or line
    that is gone already is fine."""
    from xero_integration.client import XeroAPIError

    for item in push.made or []:
        for line_id in [*(item.get('lines') or []), *_lines_with_no_answer(client, item)]:
            try:
                client.delete_timesheet_line(item['timesheet'], line_id)
            except XeroAPIError as error:
                if error.status_code != 404:
                    raise


def _lines_with_no_answer(client, item):
    """The ids of the lines that an earlier send asked Xero for, with no
    answer (``item['asked']``): Xero can have them. Without this, the next
    send added the same hours again."""
    asked = item.get('asked')
    if not asked:
        return []
    if not item['timesheet']:
        found = client.payroll_timesheets(
            item['employee'], date.fromisoformat(item['start']), date.fromisoformat(item['end']))
        if not found:
            return []
        item['timesheet'] = found[0]['timesheetID']

    def same(line):
        return (line['date'][:10], line['earningsRateID'], Decimal(str(line['numberOfUnits'])))

    left = [line for line in client.payroll_timesheet_lines(item['timesheet'])
            if line['timesheetLineID'] not in (item.get('lines') or [])]
    ids = []
    for line in asked:
        match = next((other for other in left if same(other) == same(line)), None)
        if match is not None:
            left.remove(match)
            ids.append(match['timesheetLineID'])
    return ids


def _ask(push, item, lines, call, *args, **kwargs):
    """Make ``call``, which gives ``lines`` to Xero. ``item['asked']`` holds
    them until Xero answers."""
    from xero_integration.client import XeroAPIError

    item['asked'] = lines
    push.save(update_fields=['made'])
    try:
        answer = call(*args, **kwargs)
    except XeroAPIError as error:
        if error.status_code is not None and error.status_code < 500:
            # Xero refused, so it made nothing.
            del item['asked']
            push.save(update_fields=['made'])
        raise
    del item['asked']
    return answer


def _send_person(client, person, mapping, first, last, rate_id, push, calendars):
    """Send one person's month. Returns the hours sent. Records what was
    made in ``push.made`` as it goes, so a failure half way can be undone
    by the next send."""
    from xero_integration.client import XeroAPIError

    days = list(WorkDay.objects.filter(staff=person, date__gte=first, date__lte=last).order_by('date'))
    if not mapping.payroll_calendar_id:
        raise XeroAPIError(f'{mapping.xero_employee_name or person.name} has no pay calendar in Xero.')
    if mapping.payroll_calendar_id not in calendars:
        calendars[mapping.payroll_calendar_id] = client.payroll_calendar(mapping.payroll_calendar_id)
    cal = calendars[mapping.payroll_calendar_id]
    anchor = date.fromisoformat(cal['start']) if cal['start'] else first
    total = Decimal('0')
    for start, end in periods(cal['type'], anchor, first, last):
        lines = [
            {'date': day.date.isoformat(), 'earningsRateID': rate_id, 'numberOfUnits': _number(day.hours)}
            for day in days if start <= day.date <= end
        ]
        if not lines:
            continue
        key = f'cgate-{person.organisation_id}-{person.pk}-{first:%Y%m}-{start:%Y%m%d}-{push.push_round}'
        existing = client.payroll_timesheets(mapping.xero_employee_id, start, end)
        if existing:
            sheet = existing[0]
            if (sheet.get('status') or 'Draft') != 'Draft':
                raise XeroAPIError(
                    f'The Xero timesheet for {start.day} {start:%b} to {end.day} {end:%b} is '
                    f'{(sheet.get("status") or "").lower()}. Change it to draft in Xero, then send again.'
                )
            item = {'timesheet': sheet['timesheetID'], 'created': False, 'lines': []}
            push.made = [*push.made, item]
            for n, line in enumerate(lines):
                made = _ask(push, item, [line], client.add_timesheet_line,
                            sheet['timesheetID'], line, idempotency_key=f'{key}-{n}')
                if made.get('timesheetLineID'):
                    item['lines'].append(made['timesheetLineID'])
                push.save(update_fields=['made'])
        else:
            item = {'timesheet': '', 'created': True, 'lines': [], 'employee': mapping.xero_employee_id,
                    'start': start.isoformat(), 'end': end.isoformat()}
            push.made = [*push.made, item]
            body = {
                'payrollCalendarID': mapping.payroll_calendar_id,
                'employeeID': mapping.xero_employee_id,
                'startDate': start.isoformat(),
                'endDate': end.isoformat(),
                'timesheetLines': lines,
            }
            sheet = _ask(push, item, lines, client.create_timesheet, body, idempotency_key=key)
            item['timesheet'] = sheet['timesheetID']
            item['lines'] = [line['timesheetLineID'] for line in sheet.get('timesheetLines') or []
                             if isinstance(line, dict) and line.get('timesheetLineID')]
            push.save(update_fields=['made'])
        total += sum((day.hours for day in days if start <= day.date <= end), Decimal('0'))
    return total


def send_month(first, user):
    """Send the month that starts on ``first`` to Xero Payroll. Locks the
    month (MonthLock) when every person who should go went."""
    from xero_integration.client import XeroAPIError, XeroClient, paced_calls
    from xero_integration.models import XeroConnection, XeroEmployeeMapping, XeroTimesheetPush

    last = hours.next_month(first) - timedelta(days=1)
    people = list(hours.people_between(first, last))
    state = readiness(people)
    result = SendResult()
    result.skipped = [(person, 'Salary: Xero pays it') for person in state.salaried]
    if not state.ready:
        return result
    conn = XeroConnection.for_payroll()
    client = XeroClient(conn)
    calendars = {}
    mappings = {m.staff_id: m for m in XeroEmployeeMapping.objects.filter(staff__in=state.to_send)}
    # Xero allows 60 calls a minute: about 3 a person.
    with paced_calls(1.1):
        for person in state.to_send:
            push, _ = XeroTimesheetPush.objects.get_or_create(
                staff=person, month=first, defaults={'status': XeroTimesheetPush.Status.FAILED},
            )
            try:
                if push.xero_tenant_id in ('', conn.xero_tenant_id):  # not one in the other account
                    _undo(client, push)
                push.made = []
                push.push_round += 1
                push.xero_tenant_id = conn.xero_tenant_id
                push.save(update_fields=['made', 'push_round', 'xero_tenant_id'])
                total = _send_person(client, person, mappings[person.pk], first, last,
                                     conn.payroll_earnings_rate_id, push, calendars)
            except XeroAPIError as error:
                logger.warning('Xero Payroll: the month of staff member %s was not sent: %s', person.pk, error)
                push.status = XeroTimesheetPush.Status.FAILED
                push.error_message = str(error)[:500]
                push.save(update_fields=['status', 'error_message'])
                result.failed.append((person, push.error_message))
                continue
            push.status = XeroTimesheetPush.Status.SENT
            push.error_message = ''
            push.hours = total
            push.save(update_fields=['status', 'error_message', 'hours'])
            result.sent.append((person, total))
    if not result.failed:
        with transaction.atomic():
            MonthLock.objects.get_or_create(month=first, defaults={'locked_by': user})
        result.locked = True
    return result


def save_links(people, employees, data):
    """Save the Xero employee chosen for each person (an ``employee-<pk>``
    input; '' takes the link away). ``employees`` is
    XeroClient.payroll_employees(). Returns how many changed."""
    from xero_integration.models import XeroConnection, XeroEmployeeMapping

    tenant = XeroConnection.for_payroll().xero_tenant_id
    known = {employee['id']: employee for employee in employees}
    changed = 0
    for person in people:
        name = f'employee-{person.pk}'
        if name not in data:
            continue
        chosen = data.get(name) or ''
        current = XeroEmployeeMapping.objects.filter(staff=person).first()
        if not chosen:
            if current:
                current.delete()
                changed += 1
            continue
        employee = known.get(chosen)
        if employee is None:
            continue
        if current and (current.xero_employee_id, current.payroll_calendar_id, current.xero_tenant_id) == (
                employee['id'], employee['calendar'], tenant):
            continue
        XeroEmployeeMapping.objects.update_or_create(staff=person, defaults={
            'xero_employee_id': employee['id'], 'xero_employee_name': employee['name'],
            'payroll_calendar_id': employee['calendar'], 'xero_tenant_id': tenant,
        })
        changed += 1
    return changed


def suggested(person, employees):
    """The Xero employee with the same name as ``person``, or ''."""
    name = ' '.join(person.name.lower().split())
    matches = [e['id'] for e in employees if ' '.join(e['name'].lower().split()) == name]
    return matches[0] if len(matches) == 1 else ''


def last_sent(first, people):
    """{staff_id: XeroTimesheetPush} for the month."""
    from xero_integration.models import XeroTimesheetPush
    return {push.staff_id: push for push in XeroTimesheetPush.objects.filter(staff__in=people, month=first)}

