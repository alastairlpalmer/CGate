"""The rota: who is on (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S3).

A shift is one person on one day: all day, the morning or the afternoon,
at a site when the yard has more than one. Holiday, days off and absences
are not shifts: they come from S2's day marks (DayMark) and show in the
rota as they are.

The rota is a plan. The hours worked stay in S2 (WorkDay). The week sheet
of S2 can start from the rota (``hours_for``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Q

from .models import DayMark, Shift, StaffMember, WorkDay

SEPARATOR = '|'


def encode(part, site=''):
    return f'{part}{SEPARATOR}{site}' if site else part


def choices(sites):
    """The options of a rota cell: not on, or a part of the day (at each
    site, when the yard has more than one; with one site, no site)."""
    options = [('', '–')]
    for part, label in Shift.Part.choices:
        if len(sites) > 1:
            options += [(encode(part, site), f'{label}, {site}') for site in sites]
        else:
            options.append((part, label))
    return options


def label(value):
    """'am|Somerford' -> 'Morning, Somerford'; 'all' -> 'All day'."""
    part, _sep, site = (value or '').partition(SEPARATOR)
    name = dict(Shift.Part.choices).get(part, '')
    return f'{name}, {site}' if name and site else name


def parse(value, sites):
    """'am|Somerford' -> ('am', 'Somerford'); '' -> None. Raises ValueError
    for a part of the day that does not exist. A site that is not in
    ``sites`` is kept: a shift saved before the yard's sites changed
    keeps its site until someone changes it."""
    value = (value or '').strip()
    if not value:
        return None
    part, _sep, site = value.partition(SEPARATOR)
    if part not in Shift.Part.values or len(site) > 100:
        raise ValueError('Choose a part of the day from the list.')
    return part, site.strip()


def cell_name(person, day):
    return f'r-{person.pk}-{day:%Y%m%d}'


def week_shifts(people, first, last):
    """{(staff_id, date): Shift} from ``first`` to ``last``."""
    return {
        (shift.staff_id, shift.date): shift
        for shift in Shift.objects.filter(staff__in=people, date__gte=first, date__lte=last)
    }


@dataclass
class RotaCell:
    date: date
    name: str
    value: str
    label: str
    disabled: bool = False
    # The saved value is not one of the options (the sites changed): the
    # box shows it as an extra option, so a save keeps it.
    extra: bool = False
    mark: str = ''
    worked: Decimal | None = None
    error: str = ''


@dataclass
class RotaRow:
    person: StaffMember
    cells: list

    @property
    def shift_count(self):
        return sum(1 for cell in self.cells if cell.value)


def week_rows(first, people, sites, *, fill=None, data=None, errors=None, show_worked=False):
    """The rota of the week that starts on Monday ``first``.

    ``data`` (a POST that did not save) wins over what is saved. With
    ``fill='last'``, a person with no shift this week starts from last
    week's shifts. ``show_worked``: also the hours from S2, next to the
    plan (Staff hours and pay only)."""
    days = [first + timedelta(days=n) for n in range(7)]
    last = days[-1]
    saved = week_shifts(people, first, last)
    before = week_shifts(people, first - timedelta(days=7), first - timedelta(days=1)) if fill == 'last' else {}
    has_week = {staff_id for staff_id, _day in saved}
    labels = dict(choices(sites))
    marks = {
        (staff_id, day): (kind, half)
        for staff_id, day, kind, half in DayMark.objects.filter(
            staff__in=people, date__gte=first, date__lte=last,
        ).values_list('staff_id', 'date', 'kind', 'half_day')
    }
    worked = {}
    if show_worked:
        worked = {
            (staff_id, day): hours
            for staff_id, day, hours in WorkDay.objects.filter(
                staff__in=people, date__gte=first, date__lte=last,
            ).values_list('staff_id', 'date', 'hours')
        }
    kinds = dict(DayMark.Kind.choices)
    errors = errors or {}
    rows = []
    for person in people:
        cells = []
        for day in days:
            name = cell_name(person, day)
            disabled = not person.works_on(day)
            if disabled:
                value = ''
            elif data is not None and name in data:
                value = data.get(name, '')
            elif (person.pk, day) in saved:
                value = saved[(person.pk, day)].value
            elif fill == 'last' and person.pk not in has_week:
                shift = before.get((person.pk, day - timedelta(days=7)))
                value = shift.value if shift else ''
            else:
                value = ''
            kind, half = marks.get((person.pk, day), (None, False))
            mark = ''
            if kind:
                mark = kinds[kind] + (' (half day)' if half else '')
            cells.append(RotaCell(
                date=day, name=name, value=value, label=labels.get(value) or label(value), disabled=disabled,
                extra=bool(value) and value not in labels,
                mark=mark, worked=worked.get((person.pk, day)), error=errors.get(name, ''),
            ))
        rows.append(RotaRow(person=person, cells=cells))
    return rows


def save_week(first, people, data, sites):
    """Save the cells of the rota that the POST holds. A cell that is not
    in the POST (a day not shown, on a phone) does not change. Returns
    ({cell name: error}, number of changes); nothing is saved when there
    is an error."""
    days = [first + timedelta(days=n) for n in range(7)]
    new, errors = {}, {}
    for person in people:
        for day in days:
            name = cell_name(person, day)
            if name not in data or not person.works_on(day):
                continue
            try:
                new[(person, day)] = parse(data.get(name), sites)
            except ValueError as error:
                errors[name] = str(error)
    if errors:
        return errors, 0
    saved = week_shifts(people, days[0], days[-1])
    changed = 0
    with transaction.atomic():
        for (person, day), wanted in new.items():
            shift = saved.get((person.pk, day))
            if wanted is None:
                if shift:
                    shift.delete()
                    changed += 1
                continue
            part, site = wanted
            if shift is None:
                Shift.objects.create(staff=person, date=day, part=part, site=site)
                changed += 1
            elif (shift.part, shift.site) != (part, site):
                shift.part, shift.site = part, site
                shift.save(update_fields=['part', 'site'])
                changed += 1
    return {}, changed


def figure(today, site=''):
    """The Yard page's "On today" figure, for the chosen site. One query.
    None when the rota is not in use this week."""
    first = today - timedelta(days=today.weekday())
    on_today = Q(date=today, staff__is_active=True)
    if site:
        on_today &= Q(site='') | Q(site=site)
    counts = Shift.objects.filter(date__gte=first, date__lte=first + timedelta(days=6)).aggregate(
        week=Count('pk'), today=Count('pk', filter=on_today),
    )
    if not counts['week']:
        return None
    return counts['today']


def hours_for(person, shift):
    """The hours the S2 week sheet starts from, for a day on the rota: the
    usual hours of that weekday (else the person's longest usual day), or
    half of them for a morning or an afternoon. None when the person has
    no usual week: the Office types the hours."""
    base = person.usual_for(shift.date.weekday())
    if base is None:
        days = [person.usual_for(day) for day in range(7)]
        base = max((hours for hours in days if hours), default=None)
    if base is None:
        return None
    if shift.part != Shift.Part.ALL_DAY:
        base = (base / 2).quantize(Decimal('0.01'))
    return base
