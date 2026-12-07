"""The rota page (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S3).

Feature ``staff``: View sees who is on; Full makes the rota. The hours
worked show next to the plan only with Staff hours and pay.
"""

from datetime import date, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from core.permissions import LEVEL_FULL, LEVEL_VIEW, deny, feature_required, has_feature_access

from . import hours, rota


def _day(text):
    try:
        return date.fromisoformat(text or '')
    except ValueError:
        return None


def _rota_url(**query):
    query = {key: value for key, value in query.items() if value}
    return reverse('staff_rota') + (f'?{urlencode(query)}' if query else '')


@feature_required('staff', LEVEL_VIEW)
def rota_week(request):
    """The week: people down the side, days across the top. On a phone,
    one day at a time (``?day=``)."""
    from core.dashboard.board import site_names

    today = timezone.localdate()
    single_day = _day(request.GET.get('day'))
    first = hours.monday(single_day or _day(request.GET.get('week')) or today)
    last = first + timedelta(days=6)
    days = [first + timedelta(days=n) for n in range(7)]
    can_edit = has_feature_access(request.user, 'staff', LEVEL_FULL)
    sites = site_names()
    people = list(hours.people_between(first, last))
    fill = 'last' if request.GET.get('fill') == 'last' and can_edit else None

    errors = None
    if request.method == 'POST':
        if not can_edit:
            return deny(request)
        errors, changed = rota.save_week(first, people, request.POST, sites)
        if not errors:
            messages.success(request, f'Rota saved. {changed} change{"s" if changed != 1 else ""}.' if changed
                             else 'Rota saved. Nothing changed.')
            if single_day:
                return redirect(_rota_url(day=single_day.isoformat()))
            return redirect(_rota_url(week=first.isoformat()))

    rows = rota.week_rows(
        first, people, sites, fill=fill,
        data=request.POST if errors else None, errors=errors,
        show_worked=has_feature_access(request.user, 'staff_hours', LEVEL_VIEW),
    )
    on_each_day = [sum(1 for row in rows if row.cells[n].value) for n in range(7)]
    day_index = days.index(single_day) if single_day else None
    context = {
        'nav': 'staff',
        'first': first,
        'last': last,
        'days': list(zip(days, on_each_day)),
        'today': today,
        'rows': rows,
        'options': rota.choices(sites),
        'can_edit': can_edit,
        'fill': fill,
        'has_errors': bool(errors),
        'single_day': single_day,
        'day_index': day_index,
        'prev_url': _rota_url(week=(first - timedelta(days=7)).isoformat()),
        'next_url': _rota_url(week=(first + timedelta(days=7)).isoformat()),
        'this_week_url': _rota_url(),
        'copy_url': _rota_url(week=first.isoformat(), fill='last'),
        'week_url': _rota_url(week=first.isoformat()),
        'hours_url': f"{reverse('staff_hours')}?{urlencode({'week': first.isoformat(), 'fill': 'rota'})}",
    }
    if single_day:
        context.update({
            'prev_day_url': _rota_url(day=(single_day - timedelta(days=1)).isoformat()),
            'next_day_url': _rota_url(day=(single_day + timedelta(days=1)).isoformat()),
            'today_url': _rota_url(day=today.isoformat()),
        })
    return render(request, 'staff/rota_week.html', context)
