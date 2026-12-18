"""The week sheet and the month view (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S2).

A cell of the week sheet holds the hours of one person on one day, or a
mark: H (holiday), O (day off) or A (absent). "H/2" and "A/2" are half a
day, and a half day can have hours too: "4 H/2".

A week starts from each person's usual week (or from last week). Nothing
is saved before the Office saves the week, so a week that nobody saved
shows as "not entered". A change to a month that was sent to payroll
(MonthLock) needs a reason, kept in the record history.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q

from .models import DayMark, EnteredWeek, MonthLock, StaffMember, WorkDay

LETTERS = {'H': DayMark.Kind.HOLIDAY, 'O': DayMark.Kind.DAY_OFF, 'A': DayMark.Kind.ABSENT}

CELL_RE = re.compile(
    r'^(?:(?P<hours>\d{1,2}(?:[.,]\d{1,2}|:[0-5]\d)?)\s*)?(?:(?P<mark>[HOA])\s*(?P<half>/\s*2|½)?)?$',
    re.IGNORECASE,
)

HELP = 'Enter hours (for example 7.5), or H, O or A. H/2 is half a day of holiday.'


class CellError(ValueError):
    pass


def format_hours(hours):
    """Decimal('7.50') -> '7.5'; Decimal('8.00') -> '8'."""
    if hours is None:
        return ''
    text = f'{hours.normalize():f}'
    return text


@dataclass(frozen=True)
class Cell:
    hours: Decimal | None = None
    mark: str | None = None
    half: bool = False

    @property
    def is_empty(self):
        return self.hours is None and self.mark is None

    def text(self):
        parts = []
        if self.hours is not None:
            parts.append(format_hours(self.hours))
        if self.mark:
            letter = DayMark.LETTER[self.mark]
            parts.append(f'{letter}/2' if self.half else letter)
        return ' '.join(parts)


def parse_cell(text):
    """'7.5' -> Cell(7.5); 'H' -> holiday; '4 H/2' -> 4 hours and half a
    day of holiday; '' -> an empty Cell. Raises CellError."""
    text = (text or '').strip()
    if not text:
        return Cell()
    match = CELL_RE.match(text)
    if not match or not (match['hours'] or match['mark']):
        raise CellError(HELP)
    hours = None
    if match['hours']:
        raw = match['hours']
        try:
            if ':' in raw:
                whole, minutes = raw.split(':')
                hours = (Decimal(whole) + Decimal(minutes) / 60).quantize(Decimal('0.01'))
            else:
                hours = Decimal(raw.replace(',', '.'))
        except InvalidOperation:
            raise CellError(HELP) from None
        if hours > 24:
            raise CellError('A day has 24 hours at most.')
        if hours == 0:
            hours = None
    mark = LETTERS[match['mark'].upper()] if match['mark'] else None
    half = bool(match['half'])
    if mark == DayMark.Kind.DAY_OFF and (half or hours is not None):
        raise CellError('A day off has no hours. Enter O only.')
    if mark and not half and hours is not None:
        raise CellError('Hours and H or A need a half day, for example 4 H/2.')
    return Cell(hours, mark, half)


def monday(day):
    return day - timedelta(days=day.weekday())


def month_start(day):
    return day.replace(day=1)


def next_month(first):
    return (first.replace(day=28) + timedelta(days=4)).replace(day=1)


def people_between(first, last):
    """The staff who worked at the yard on a day from ``first`` to ``last``."""
    return StaffMember.objects.filter(
        Q(start_date__isnull=True) | Q(start_date__lte=last),
        Q(end_date__isnull=True) | Q(end_date__gte=first),
    ).order_by('name')


def saved_cells(people, first, last):
    """{(staff_id, date): Cell} of what is saved from ``first`` to ``last``."""
    ids = [person.pk for person in people]
    hours = {
        (staff_id, day): value
        for staff_id, day, value in WorkDay.objects.filter(
            staff_id__in=ids, date__gte=first, date__lte=last,
        ).values_list('staff_id', 'date', 'hours')
    }
    marks = {
        (staff_id, day): (kind, half)
        for staff_id, day, kind, half in DayMark.objects.filter(
            staff_id__in=ids, date__gte=first, date__lte=last,
        ).values_list('staff_id', 'date', 'kind', 'half_day')
    }
    cells = {}
    for key in set(hours) | set(marks):
        kind, half = marks.get(key, (None, False))
        cells[key] = Cell(hours.get(key), kind, half)
    return cells


def usual_cell(person, day):
    return Cell(person.usual_for(day.weekday()))


def cell_name(person, day):
    return f'c-{person.pk}-{day:%Y%m%d}'


@dataclass
class DayCell:
    date: date
    name: str
    value: str
    usual: str
    differs: bool = False
    disabled: bool = False
    error: str = ''


@dataclass
class Row:
    person: StaffMember
    cells: list
    entered: bool
    total: Decimal = Decimal('0')
    warnings: list = field(default_factory=list)

    @property
    def has_error(self):
        return any(cell.error for cell in self.cells)


def _differs(value, usual, person):
    if not person.has_usual_week:
        return False
    try:
        return parse_cell(value) != usual
    except CellError:
        return True


def week_rows(first, people, *, fill='usual', data=None, errors=None):
    """The rows of the week sheet that starts on Monday ``first``.

    ``data`` (a POST that did not save) wins over what is saved. A person
    whose week is not entered starts from the usual week, from last week
    with ``fill='last'``, or from the rota (S3) with ``fill='rota'``. With
    ``fill=None`` (View only) it stays empty: a week that nobody saved is
    not shown as usual hours."""
    from . import rota, rules

    days = [first + timedelta(days=n) for n in range(7)]
    last = days[-1]
    saved = saved_cells(people, first, last)
    entered = set(EnteredWeek.objects.filter(
        week_start=first, staff__in=people,
    ).values_list('staff_id', flat=True))
    before = saved_cells(people, first - timedelta(days=7), first - timedelta(days=1)) if fill == 'last' else {}
    shifts = rota.week_shifts(people, first, last) if fill == 'rota' else {}
    errors = errors or {}
    rows = []
    for person in people:
        cells = []
        total = Decimal('0')
        for day in days:
            name = cell_name(person, day)
            usual = usual_cell(person, day)
            disabled = not person.works_on(day)
            if disabled:
                value = ''
            elif data is not None:
                value = data.get(name, '')
            elif person.pk in entered:
                value = saved.get((person.pk, day), Cell()).text()
            elif fill == 'last':
                value = before.get((person.pk, day - timedelta(days=7)), Cell()).text()
            elif fill == 'rota':
                shift = shifts.get((person.pk, day))
                value = Cell(rota.hours_for(person, shift)).text() if shift else ''
            elif fill == 'usual':
                value = usual.text()
            else:
                value = ''
            try:
                hours = parse_cell(value).hours
            except CellError:
                hours = None
            total += hours or 0
            cells.append(DayCell(
                date=day, name=name, value=value, usual=usual.text(),
                differs=not disabled and _differs(value, usual, person),
                disabled=disabled, error=errors.get(name, ''),
            ))
        row = Row(person=person, cells=cells, entered=person.pk in entered, total=total)
        if person.pk in entered and person.is_active:
            row.warnings = rules.warnings(person, min(last, date.today()))
        rows.append(row)
    return rows


@dataclass
class SaveResult:
    errors: dict = field(default_factory=dict)
    locked_months: list = field(default_factory=list)
    changed: int = 0
    saved_people: int = 0

    @property
    def needs_reason(self):
        return bool(self.locked_months)


def save_week(first, people, data, user, reason=''):
    """Save the rows of ``people`` from a POST of the week sheet.

    Only rows that the form sent are saved (a "row-<pk>" input). Returns
    a SaveResult: cell errors, or the locked months that need a reason,
    or what changed. Nothing is saved when there is an error.
    """
    days = [first + timedelta(days=n) for n in range(7)]
    people = [person for person in people if f'row-{person.pk}' in data]
    result = SaveResult()
    new = {}
    for person in people:
        for day in days:
            if not person.works_on(day):
                continue
            name = cell_name(person, day)
            try:
                new[(person, day)] = parse_cell(data.get(name, ''))
            except CellError as error:
                result.errors[name] = str(error)
    if result.errors:
        return result

    old = saved_cells(people, days[0], days[-1])
    changes = [
        (person, day, cell) for (person, day), cell in new.items()
        if old.get((person.pk, day), Cell()) != cell
    ]
    locked = set(MonthLock.objects.filter(
        month__in={month_start(day) for day in days},
    ).values_list('month', flat=True))
    touched = sorted({month_start(day) for _person, day, _cell in changes} & locked)
    reason = (reason or '').strip()
    if touched and not reason:
        result.locked_months = touched
        return result

    with transaction.atomic():
        for person, day, cell in changes:
            _apply(person, day, cell, reason if month_start(day) in locked else None)
        for person in people:
            EnteredWeek.objects.update_or_create(
                staff=person, week_start=first, defaults={'saved_by': user},
            )
    result.changed = len(changes)
    result.saved_people = len(people)
    return result


def _apply(person, day, cell, reason):
    work = WorkDay.objects.filter(staff=person, date=day).first()
    if cell.hours is not None:
        if work is None:
            work = WorkDay(staff=person, date=day, hours=cell.hours)
        work.hours = cell.hours
        work._change_reason = reason
        work.save()
    elif work is not None:
        work._change_reason = reason
        work.delete()

    mark = DayMark.objects.filter(staff=person, date=day).first()
    if cell.mark:
        if mark is None:
            mark = DayMark(staff=person, date=day)
        if mark.pk is None or (mark.kind, mark.half_day) != (cell.mark, cell.half):
            mark.kind, mark.half_day = cell.mark, cell.half
            mark._change_reason = reason
            mark.save()
    elif mark is not None:
        mark._change_reason = reason
        mark.delete()


# ── The month ───────────────────────────────────────────────────────────────

@dataclass
class MonthRow:
    person: StaffMember
    cells: list
    hours: Decimal
    holiday_days: Decimal
    absent_days: Decimal
    weeks_not_entered: int
    extras: str = ''
    changes: list = field(default_factory=list)


def month_rows(first, today=None):
    """Each person's month: a cell for each day, the totals, and how many
    of the weeks they worked in are not entered. A week that has not
    started by ``today`` is not counted."""
    today = today or date.today()
    last = next_month(first) - timedelta(days=1)
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    people = list(people_between(first, last))
    saved = saved_cells(people, first, last)
    mondays = sorted({monday(day) for day in days if monday(day) <= today})
    entered = set(EnteredWeek.objects.filter(
        staff__in=people, week_start__in=mondays,
    ).values_list('staff_id', 'week_start'))
    rows = []
    for person in people:
        cells, hours = [], Decimal('0')
        holiday_days = absent_days = Decimal('0')
        for day in days:
            cell = saved.get((person.pk, day), Cell())
            cells.append((day, cell.text(), not person.works_on(day)))
            hours += cell.hours or 0
            share = Decimal('0.5') if cell.half else Decimal('1')
            if cell.mark == DayMark.Kind.HOLIDAY:
                holiday_days += share
            elif cell.mark == DayMark.Kind.ABSENT:
                absent_days += share
        weeks_missing = sum(
            1 for week in mondays
            if (person.pk, week) not in entered
            and any(person.works_on(day) for day in days if monday(day) == week)
        )
        rows.append(MonthRow(person, cells, hours, holiday_days, absent_days, weeks_missing))
    from .models import MonthNote
    extras = dict(MonthNote.objects.filter(staff__in=people, month=first).values_list('staff_id', 'extras'))
    changes = month_changes(people, first, last)
    for row in rows:
        row.extras = extras.get(row.person.pk, '')
        row.changes = changes.get(row.person.pk, [])
    return days, rows


def save_extras(first, people, data):
    """Save the Extras column of Payroll from a POST: an ``extras-<pk>``
    input for each person. Returns how many changed."""
    from .models import MonthNote

    saved = {note.staff_id: note for note in MonthNote.objects.filter(staff__in=people, month=first)}
    changed = 0
    for person in people:
        name = f'extras-{person.pk}'
        if name not in data:
            continue
        text = (data.get(name) or '').strip()[:300]
        note = saved.get(person.pk)
        if note is None:
            if text:
                MonthNote.objects.create(staff=person, month=first, extras=text)
                changed += 1
        elif note.extras != text:
            if text:
                note.extras = text
                note.save()
            else:
                note.delete()
            changed += 1
    return changed


def csv_rows(first):
    """Hours only, one row for each person and day with something saved:
    no pay (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, 6.2)."""
    last = next_month(first) - timedelta(days=1)
    people = list(people_between(first, last))
    saved = saved_cells(people, first, last)
    names = {person.pk: person.name for person in people}
    labels = dict(DayMark.Kind.choices)
    rows = []
    for (staff_id, day), cell in sorted(saved.items(), key=lambda item: (names[item[0][0]].lower(), item[0][1])):
        mark = ''
        if cell.mark:
            mark = labels[cell.mark] + (' (half day)' if cell.half else '')
        rows.append([names[staff_id], day.isoformat(), format_hours(cell.hours), mark])
    return rows


# ── Payroll (owners and staff feedback, December 2026) ──────────────────────

def month_changes(people, first, last):
    """{staff_id: [text]}: what payroll needs to know changed in the month
    from ``first`` to ``last``. A start, a leave, a change of hourly or
    salary, and hours changed after the month was sent to payroll (a
    change with a reason, staff.hours.save_week)."""
    from datetime import datetime, time

    from django.utils import timezone

    ids = [person.pk for person in people]
    changes = {pk: [] for pk in ids}
    for person in people:
        if person.start_date and first <= person.start_date <= last:
            changes[person.pk].append(f'Started {person.start_date.day} {person.start_date:%b}')
        if person.end_date and first <= person.end_date <= last:
            changes[person.pk].append(f'Left {person.end_date.day} {person.end_date:%b}')

    # Hourly or salary changed in the month: compare each version with
    # the one before it.
    start = timezone.make_aware(datetime.combine(first, time.min))
    end = timezone.make_aware(datetime.combine(last + timedelta(days=1), time.min))
    history = StaffMember.history.model.objects.filter(id__in=ids, history_date__lt=end).order_by('id', 'history_date')
    labels = dict(StaffMember.PayType.choices)
    before = {}
    for version in history.only('id', 'history_date', 'pay_type'):
        old = before.get(version.id)
        if old is not None and old != version.pay_type and version.history_date >= start:
            changes[version.id].append(f'Pay now {labels.get(version.pay_type, "not given").lower()}')
        before[version.id] = version.pay_type

    # Days changed after the month was sent to payroll.
    late = {}
    for model in (WorkDay, DayMark):
        for staff_id, day in model.history.model.objects.filter(
            staff_id__in=ids, date__gte=first, date__lte=last,
        ).exclude(history_change_reason__isnull=True).exclude(history_change_reason='').values_list('staff_id', 'date'):
            late.setdefault(staff_id, set()).add(day)
    for staff_id, days in late.items():
        changes[staff_id].append(f'{len(days)} day{"s" if len(days) != 1 else ""} changed after sending')
    return changes
