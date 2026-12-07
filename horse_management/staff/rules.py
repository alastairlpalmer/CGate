"""The working time and holiday numbers, in one place
(docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, 6.2). A change in the law is a
change here. The app shows warnings only: it never blocks, and it does not
give legal advice. The yard decides.

Each number has its source and the date it was checked.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum

# Working Time Regulations 1998, regulation 4: no more than 48 hours a
# week on average, normally over 17 weeks, unless the worker opts out.
# GOV.UK "Maximum weekly working hours". Checked 7 December 2026.
MAX_AVERAGE_WEEKLY_HOURS = Decimal('48')
REFERENCE_WEEKS = 17

# Working Time Regulations 1998, regulation 11: weekly rest of 24 hours
# in each 7 days, or 48 hours in each 14 days. The app has hours for each
# day, not start and finish times, so a day with no work is the nearest it
# can check: at least 2 such days in each 14. GOV.UK "Rest breaks at
# work". Checked 7 December 2026.
REST_PERIOD_DAYS = 14
MIN_DAYS_OFF_IN_PERIOD = 2

# Holiday for irregular hours and part-year workers, for leave years that
# start on or after 1 April 2024: 12.07% of the hours worked in each pay
# period. GOV.UK "Holiday entitlement: irregular hours and part-year
# workers". Checked 7 December 2026.
IRREGULAR_HOLIDAY_RATE = Decimal('0.1207')
IRREGULAR_HOLIDAY_FROM = date(2024, 4, 1)
IRREGULAR_HOLIDAY_GUIDANCE = 'https://www.gov.uk/holiday-entitlement-rights'

# How long the hours, the day marks and the opt-out are kept. Minimum wage
# records made on or after 1 April 2021: at least 6 years (HMRC). Working
# time records: 2 years (regulation 9). The longer rule wins. The period
# itself is the setting STAFF_RECORDS_YEARS. Checked 7 December 2026.


@dataclass(frozen=True)
class Warning:
    key: str
    text: str


def hours_between(person, first, last):
    """Total hours worked from ``first`` to ``last``, both included."""
    from .models import WorkDay

    total = WorkDay.objects.filter(staff=person, date__gte=first, date__lte=last).aggregate(t=Sum('hours'))['t']
    return total or Decimal('0')


def average_weekly_hours(person, last_day):
    """The average hours a week over the REFERENCE_WEEKS that end on
    ``last_day``. Weeks before the person started do not count."""
    first = last_day - timedelta(weeks=REFERENCE_WEEKS) + timedelta(days=1)
    weeks = Decimal(REFERENCE_WEEKS)
    if person.start_date and person.start_date > first:
        first = person.start_date
        days = (last_day - first).days + 1
        if days <= 0:
            return Decimal('0')
        weeks = max(Decimal(days) / 7, Decimal('1'))
    return (hours_between(person, first, last_day) / weeks).quantize(Decimal('0.1'))


def days_off(person, last_day, worked_days=None):
    """Days with no work in the REST_PERIOD_DAYS that end on ``last_day``.

    ``worked_days``: the dates with hours, when the caller has them."""
    from .models import WorkDay

    first = last_day - timedelta(days=REST_PERIOD_DAYS - 1)
    if worked_days is None:
        worked_days = set(WorkDay.objects.filter(
            staff=person, date__gte=first, date__lte=last_day,
        ).values_list('date', flat=True))
    days = [first + timedelta(days=n) for n in range(REST_PERIOD_DAYS)]
    return sum(1 for day in days if day not in worked_days and person.works_on(day))


def warnings(person, last_day):
    """The warnings for a person on ``last_day`` (show only)."""
    found = []
    if not person.opted_out_48h:
        average = average_weekly_hours(person, last_day)
        if average > MAX_AVERAGE_WEEKLY_HOURS:
            found.append(Warning(
                'hours_48',
                f'{average:g} hours a week on average over {REFERENCE_WEEKS} weeks: more than '
                f'{MAX_AVERAGE_WEEKLY_HOURS:g}, and no opt-out.',
            ))
    # Only when the whole period is in the person's time at the yard.
    first = last_day - timedelta(days=REST_PERIOD_DAYS - 1)
    if person.works_on(first) and person.works_on(last_day):
        off = days_off(person, last_day)
        if off < MIN_DAYS_OFF_IN_PERIOD:
            found.append(Warning(
                'rest_14',
                f'{off} day{"s" if off != 1 else ""} with no work in the {REST_PERIOD_DAYS} days to '
                f'{last_day.day} {last_day:%b}: fewer than {MIN_DAYS_OFF_IN_PERIOD}.',
            ))
    return found


def leave_year(person, day):
    """The first and last day of the person's leave year that holds ``day``."""
    month = person.leave_year_start or 1
    year = day.year if day.month >= month else day.year - 1
    first = date(year, month, 1)
    try:
        next_first = date(year + 1, month, 1)
    except ValueError:  # pragma: no cover - month is 1 to 12
        next_first = first + timedelta(days=365)
    return first, next_first - timedelta(days=1)


def holiday(person, day):
    """The holiday of the leave year that holds ``day``.

    Regular hours: {'kind': 'days', 'allowance', 'used', 'left'}.
    Irregular hours: {'kind': 'hours', 'worked', 'built_up', 'used_days'}:
    12.07% of the hours worked, for leave years from 1 April 2024.
    """
    from .models import DayMark

    first, last = leave_year(person, day)
    marks = DayMark.objects.filter(
        staff=person, kind=DayMark.Kind.HOLIDAY, date__gte=first, date__lte=last,
    )
    used = sum((mark.days for mark in marks), Decimal('0'))
    result = {'first': first, 'last': last, 'used': used}
    if person.irregular_hours:
        worked = hours_between(person, first, min(last, day))
        rate_applies = first >= IRREGULAR_HOLIDAY_FROM
        result.update({
            'kind': 'hours',
            'worked': worked,
            'rate_applies': rate_applies,
            'built_up': (worked * IRREGULAR_HOLIDAY_RATE).quantize(Decimal('0.01')) if rate_applies else None,
        })
    else:
        allowance = person.holiday_allowance
        result.update({
            'kind': 'days',
            'allowance': allowance,
            'left': (allowance - used) if allowance is not None else None,
        })
    return result
