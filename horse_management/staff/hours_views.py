"""Hours, holiday and pay (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S2).

Feature ``staff_hours``, kept apart from ``staff`` so that a yard manager
can see the phone list without the pay. View: the hours, the pay and the
month, and the download. Full: type and change hours, lock a month, and
change a person's usual week, holiday and opt-out.

The app records time and what was paid. It does not calculate pay.
"""

from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import UpdateView

from core.csv_export import csv_bytes
from core.permissions import LEVEL_FULL, LEVEL_VIEW, FeatureAccessMixin, deny, feature_required, has_feature_access
from core.views._popup import PopupFormMixin

from . import hours, rules
from .forms import USUAL_FIELDS, StaffHoursForm
from .models import DayMark, MonthLock, Shift, StaffMember, WorkDay

MONTHS_ON_PAGE = 6


def _day(text, default):
    try:
        return date.fromisoformat(text or '')
    except ValueError:
        return default


def _month(text, default):
    """'2026-11' -> date(2026, 11, 1)."""
    try:
        year, month = (int(part) for part in (text or '').split('-'))
        return date(year, month, 1)
    except ValueError:
        return default


def _person_url(user, person):
    """The person's page when the user can open it; else their hours."""
    if has_feature_access(user, 'staff', LEVEL_VIEW):
        return reverse('staff_detail', args=[person.pk])
    return reverse('staff_person_hours', args=[person.pk])


def _week_url(first, **extra):
    query = {'week': first.isoformat(), **{key: value for key, value in extra.items() if value}}
    return f"{reverse('staff_hours')}?{urlencode(query)}"


@feature_required('staff_hours', LEVEL_VIEW)
def week(request):
    """The week sheet: people down the side, days across the top."""
    today = timezone.localdate()
    first = hours.monday(_day(request.GET.get('week'), today))
    last = first + timedelta(days=6)
    can_edit = has_feature_access(request.user, 'staff_hours', LEVEL_FULL)
    people = list(hours.people_between(first, last))

    single = None
    person_id = request.GET.get('person', '')
    if person_id:
        if not person_id.isdigit():
            raise Http404
        single = next((person for person in people if person.pk == int(person_id)), None)
        if single is None:
            person = get_object_or_404(StaffMember, pk=int(person_id))
            messages.info(request, f'{person.name} did not work at the yard in this week.')
            return redirect(_week_url(first))
    shown = [single] if single else people
    fill = request.GET.get('fill') if request.GET.get('fill') in ('last', 'rota') else 'usual'

    result = None
    if request.method == 'POST':
        if not can_edit:
            return deny(request)
        result = hours.save_week(first, shown, request.POST, request.user, request.POST.get('reason', ''))
        if not result.errors and not result.needs_reason:
            changed = result.changed
            messages.success(request, (
                f'Week saved for {result.saved_people} '
                f'{"person" if result.saved_people == 1 else "people"}. '
                + (f'{changed} day{"s" if changed != 1 else ""} changed.' if changed else 'Nothing changed.')
            ))
            return redirect(_week_url(first, person=single.pk if single else None))

    rows = hours.week_rows(
        first, shown,
        fill=fill if can_edit else None,
        data=request.POST if result else None,
        errors=result.errors if result else None,
    )
    for row in rows:
        row.url = _person_url(request.user, row.person)
    days = [first + timedelta(days=n) for n in range(7)]
    locked = list(MonthLock.objects.filter(month__in={hours.month_start(day) for day in days}).order_by('month'))
    return render(request, 'staff/hours_week.html', {
        'nav': 'staff',
        'staff_tab': 'week',
        'first': first,
        'last': last,
        'days': days,
        'today': today,
        'rows': rows,
        'single': single,
        'can_edit': can_edit,
        'fill': fill,
        'locked': locked,
        'result': result,
        'reason': request.POST.get('reason', '') if result else '',
        'any_not_entered': any(not row.entered for row in rows),
        'week_total': sum((row.total for row in rows), Decimal('0')),
        'prev_url': _week_url(first - timedelta(days=7), person=single.pk if single else None),
        'next_url': _week_url(first + timedelta(days=7), person=single.pk if single else None),
        'this_week_url': _week_url(hours.monday(today), person=single.pk if single else None),
        'copy_url': _week_url(first, person=single.pk if single else None, fill='last'),
        'rota_url': _week_url(first, person=single.pk if single else None, fill='rota'),
        'has_rota': can_edit and Shift.objects.filter(staff__in=shown, date__gte=first, date__lte=last).exists(),
        'all_url': _week_url(first),
        'usual_url': _week_url(first, person=single.pk if single else None),
        'month_url': f"{reverse('staff_month')}?month={first:%Y-%m}",
        'help_text': hours.HELP,
    })


@feature_required('staff_hours', LEVEL_VIEW)
def month(request):
    """Payroll (owners and staff feedback, December 2026): for each
    person, hourly or salary, the hours, holiday, sick days, the extras
    the Office typed, and what changed. Full can save the extras and send
    the month to payroll."""
    today = timezone.localdate()
    first = _month(request.GET.get('month'), hours.month_start(today))
    can_edit = has_feature_access(request.user, 'staff_hours', LEVEL_FULL)
    if request.method == 'POST':
        if not can_edit:
            return deny(request)
        last = hours.next_month(first) - timedelta(days=1)
        changed = hours.save_extras(first, list(hours.people_between(first, last)), request.POST)
        messages.success(request, f'Extras saved. {changed} changed.' if changed else 'Extras saved. Nothing changed.')
        return redirect(f"{reverse('staff_month')}?month={first:%Y-%m}")
    days, rows = hours.month_rows(first, today)
    for row in rows:
        row.url = _person_url(request.user, row.person)
    from . import xero_payroll
    xero = xero_payroll.readiness([row.person for row in rows])
    if xero.on:
        sent = xero_payroll.last_sent(first, [row.person for row in rows])
        for row in rows:
            row.xero = sent.get(row.person.pk)
    lock = MonthLock.objects.filter(month=first).select_related('locked_by').first()
    previous = hours.month_start(first - timedelta(days=1))
    following = hours.next_month(first)
    return render(request, 'staff/hours_month.html', {
        'nav': 'staff',
        'staff_tab': 'payroll',
        'first': first,
        'days': days,
        'rows': rows,
        'lock': lock,
        'xero': xero,
        'xero_send_url': reverse('staff_month_xero'),
        'xero_setup_url': f"{reverse('staff_xero_setup')}?month={first:%Y-%m}",
        'can_edit': can_edit,
        'total_hours': sum((row.hours for row in rows), Decimal('0')),
        'weeks_missing': sum(row.weeks_not_entered for row in rows),
        'people_missing': sum(1 for row in rows if row.weeks_not_entered),
        'is_over': hours.next_month(first) <= today,
        'prev_url': f"{reverse('staff_month')}?month={previous:%Y-%m}",
        'next_url': f"{reverse('staff_month')}?month={following:%Y-%m}",
        'csv_url': f"{reverse('staff_month_csv')}?month={first:%Y-%m}",
        'week_url': _week_url(hours.monday(first)),
    })


@feature_required('staff_hours', LEVEL_VIEW)
def month_csv(request):
    """A plain CSV for the payroll software or the accountant: hours only,
    no pay (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, 6.2)."""
    first = _month(request.GET.get('month'), hours.month_start(timezone.localdate()))
    data = csv_bytes(['Name', 'Date', 'Hours', 'Day'], hours.csv_rows(first))
    response = HttpResponse(data, content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="staff-hours-{first:%Y-%m}.csv"'
    response['Cache-Control'] = 'no-store'
    return response


@require_POST
@feature_required('staff_hours', LEVEL_FULL)
def month_lock(request):
    """Mark a month as sent to payroll, or undo it."""
    first = _month(request.POST.get('month'), None)
    if first is None:
        raise Http404
    if request.POST.get('action') == 'unlock':
        MonthLock.objects.filter(month=first).delete()
        messages.success(request, f'{first:%B %Y} is open again. Changes need no reason.')
    else:
        MonthLock.objects.get_or_create(month=first, defaults={'locked_by': request.user})
        messages.success(request, f'{first:%B %Y} sent to payroll. A change to its hours now needs a reason.')
    return redirect(f"{reverse('staff_month')}?month={first:%Y-%m}")


@require_POST
@feature_required('staff_hours', LEVEL_FULL)
def month_xero(request):
    """Send the month to Xero Payroll as timesheets (staff/xero_payroll.py)."""
    from xero_integration.client import XeroAPIError

    from . import xero_payroll

    first = _month(request.POST.get('month'), None)
    if first is None:
        raise Http404
    back = f"{reverse('staff_month')}?month={first:%Y-%m}"
    if hours.next_month(first) > timezone.localdate():
        messages.error(request, f'{first:%B %Y} is not over yet. Send it to Xero when it is over.')
        return redirect(back)
    if MonthLock.objects.filter(month=first).exists():
        messages.info(request, f'{first:%B %Y} was sent already. To send it again, open it again first.')
        return redirect(back)
    from django.conf import settings

    if not xero_payroll.readiness(list(hours.people_between(first, hours.next_month(first) - timedelta(days=1)))).ready:
        messages.warning(request, 'Nothing was sent. Finish the Xero Payroll setup first.')
        return redirect(back)
    if getattr(settings, 'INVOICE_SEND_ASYNC', False):
        # Paced for Xero's limit, so it can take a minute: a worker does it.
        from xero_integration.tasks import send_payroll_month_to_xero
        send_payroll_month_to_xero.delay(first.isoformat(), request.user.pk)
        messages.success(request, (
            f'Sending {first:%B %Y} to Xero in the background. It takes about 5 seconds a person. '
            'Each line shows "In Xero" when it is done. Refresh the page to see it.'
        ))
        return redirect(back)
    try:
        result = xero_payroll.send_month(first, request.user)
    except XeroAPIError as error:
        messages.error(request, f'Xero did not take the month: {error}')
        return redirect(back)
    if result.sent:
        total = sum((hours_sent for _person, hours_sent in result.sent), Decimal('0'))
        messages.success(request, (
            f'{len(result.sent)} timesheet{"s" if len(result.sent) != 1 else ""} sent to Xero '
            f'({hours.format_hours(total)} hours), as drafts. Approve them in Xero Payroll.'
        ))
    for person, message in result.failed:
        messages.error(request, f'{person.name}: not sent. {message}')
    if result.locked:
        messages.info(request, f'{first:%B %Y} is marked as sent. A change to its hours now needs a reason.')
    elif not result.sent and not result.failed:
        messages.warning(request, 'Nothing was sent. Finish the Xero Payroll setup first.')
    return redirect(back)


@feature_required('staff_hours', LEVEL_FULL)
def xero_setup(request):
    """Xero Payroll setup: the pay item for hours, and the Xero employee of
    each person paid hourly (staff/xero_payroll.py)."""
    from django.conf import settings

    from xero_integration.client import XeroAPIError, XeroClient
    from xero_integration.models import XeroConnection, XeroEmployeeMapping

    from . import xero_payroll

    if not settings.XERO_PAYROLL_ENABLED:
        raise Http404
    first = _month(request.GET.get('month'), hours.month_start(timezone.localdate()))
    back = f"{reverse('staff_month')}?month={first:%Y-%m}"
    conn = XeroConnection.for_payroll()
    if not conn.has_payroll:
        messages.info(request, 'Connect Xero again to let EquiTab send timesheets to Xero Payroll.')
        return redirect(back)
    client = XeroClient(conn)
    try:
        employees = client.payroll_employees()
        rates = client.payroll_earnings_rates()
    except XeroAPIError as error:
        messages.error(request, f'Could not read Xero Payroll: {error}')
        return redirect(back)
    last = hours.next_month(first) - timedelta(days=1)
    people = [person for person in hours.people_between(first, last)
              if person.pay_type == StaffMember.PayType.HOURLY]
    if request.method == 'POST':
        rate = next((r for r in rates if r['id'] == request.POST.get('rate')), None)
        if rate:
            conn.payroll_earnings_rate_id, conn.payroll_earnings_rate_name = rate['id'], rate['name']
            conn.save(update_fields=['payroll_earnings_rate_id', 'payroll_earnings_rate_name'])
        changed = xero_payroll.save_links(people, employees, request.POST)
        messages.success(request, 'Xero Payroll setup saved.' + (f' {changed} link{"s" if changed != 1 else ""} changed.'
                                                                  if changed else ''))
        return redirect(back)
    links = {m.staff_id: m.xero_employee_id for m in XeroEmployeeMapping.objects.filter(staff__in=people)}
    for person in people:
        person.xero_choice = links.get(person.pk) or xero_payroll.suggested(person, employees)
        person.xero_suggested = person.pk not in links and bool(person.xero_choice)
    return render(request, 'staff/xero_setup.html', {
        'nav': 'staff',
        'first': first,
        'people': people,
        'employees': employees,
        'rates': rates,
        'rate_id': conn.payroll_earnings_rate_id,
        'back_url': back,
        'tenant_name': conn.xero_tenant_name,
    })


# ── One person ──────────────────────────────────────────────────────────────

def person_hours_context(user, person):
    """The "Hours and pay" part of a person's page: the last months, the
    holiday, the warnings and the opt-out."""
    today = timezone.localdate()
    this_month = hours.month_start(today)
    first = this_month
    for _ in range(MONTHS_ON_PAGE - 1):
        first = hours.month_start(first - timedelta(days=1))
    worked = dict(
        WorkDay.objects.filter(staff=person, date__gte=first)
        .annotate(m=TruncMonth('date')).values('m').annotate(total=Sum('hours')).values_list('m', 'total')
    )
    marks = {}
    for mark in DayMark.objects.filter(staff=person, date__gte=first).exclude(kind=DayMark.Kind.DAY_OFF):
        key = (hours.month_start(mark.date), mark.kind)
        marks[key] = marks.get(key, Decimal('0')) + mark.days
    payments = list(person.payments.filter(date__gte=first).order_by('-date'))
    paid = {}
    for cost in payments:
        key = hours.month_start(cost.date)
        paid[key] = paid.get(key, Decimal('0')) + cost.amount
    months = []
    month = this_month
    while month >= first:
        months.append({
            'month': month,
            'hours': worked.get(month) or Decimal('0'),
            'holiday': marks.get((month, DayMark.Kind.HOLIDAY), Decimal('0')),
            'absent': marks.get((month, DayMark.Kind.ABSENT), Decimal('0')),
            'paid': paid.get(month),
            'url': f"{reverse('staff_month')}?month={month:%Y-%m}",
        })
        month = hours.month_start(month - timedelta(days=1))
    can_edit = has_feature_access(user, 'staff_hours', LEVEL_FULL)
    last_day = min(today, person.end_date) if person.end_date else today
    return {
        'hours_months': months,
        'hours_payments': payments,
        'hours_holiday': rules.holiday(person, last_day),
        'hours_warnings': rules.warnings(person, last_day) if person.is_active else [],
        'hours_usual': ' · '.join(
            f'{name} {hours.format_hours(person.usual_for(day))}'
            for day, name in enumerate(('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'))
            if person.usual_for(day)
        ),
        'hours_can_edit': can_edit,
        'hours_can_add_payment': can_edit and has_feature_access(user, 'costs', LEVEL_FULL),
        'hours_can_open_costs': has_feature_access(user, 'costs', LEVEL_FULL),
        'hours_guidance': rules.IRREGULAR_HOLIDAY_GUIDANCE,
        'hours_rate': f'{rules.IRREGULAR_HOLIDAY_RATE * 100:g}%',
        'hours_week_url': _week_url(hours.monday(today), person=person.pk),
    }


@feature_required('staff_hours', LEVEL_VIEW)
def person_hours(request, pk):
    """One person's hours and pay, for a user with Staff hours and no
    Staff (the person's page holds the same part)."""
    person = get_object_or_404(StaffMember, pk=pk)
    if has_feature_access(request.user, 'staff', LEVEL_VIEW):
        return redirect(f"{reverse('staff_detail', args=[pk])}#hours")
    context = {'person': person, 'nav': 'staff'}
    context.update(person_hours_context(request.user, person))
    return render(request, 'staff/person_hours.html', context)


class HoursSettingsView(PopupFormMixin, FeatureAccessMixin, UpdateView):
    """The usual week, holiday and the 48-hour opt-out of one person."""

    feature = 'staff_hours'
    model = StaffMember
    form_class = StaffHoursForm
    template_name = 'staff/hours_settings_form.html'
    popup_add_another = False
    popup_main_fields = ('pay_type', *USUAL_FIELDS, 'irregular_hours', 'holiday_allowance')

    def get_success_url(self):
        return _person_url(self.request.user, self.object) + '#hours'

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'{self.object.name}: hours settings saved.')
        return response


@feature_required('staff_hours', LEVEL_FULL)
def opt_out_open(request, pk):
    """The signed opt-out form (Full only), never cached."""
    person = get_object_or_404(StaffMember, pk=pk)
    if not person.opt_out_file:
        raise Http404
    response = redirect(person.opt_out_file.url)
    response['Cache-Control'] = 'no-store'
    return response
