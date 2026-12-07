"""
The money of the Office page (docs/SECTION_DASHBOARDS_PLAN.md 6): the
revenue/cost trend with its forecast, the site capacity chart, and the
month's revenue and costs for its figures. The Finances overview page was
here; /finances/ now sends people to the Office page.
"""

import calendar
import logging
from datetime import date, timedelta
from decimal import Decimal

from core.permissions import feature_required
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce, TruncMonth
from django.shortcuts import redirect, render
from django.utils import timezone

from billing.models import ExtraCharge, YardCost
from invoicing.models import Invoice, Payment

from ..models import Location, Placement

logger = logging.getLogger(__name__)


def _to_date(val):
    return val.date() if hasattr(val, 'date') and callable(val.date) else val


def revenue_by_month(since):
    """``{first of month: revenue}`` from ``since``: invoices paid, sent or
    overdue, by the month their period ends, net of VAT and of credit notes.
    The Office page's revenue chart and its "Revenue this month" figure."""
    revenue_qs = (
        Invoice.objects.filter(
            # Overdue is invoiced revenue that is not yet paid, the same as
            # sent. Leaving it out made the chart disagree with Xero.
            status__in=['paid', 'sent', 'overdue'],
            period_end__gte=since,
        )
        .annotate(month=TruncMonth('period_end'))
        .values('month')
        # Net of VAT, as costs and the forecast are: VAT is owed to HMRC,
        # not earned.
        .annotate(total=Sum('subtotal'))
        .order_by('month')
    )
    revenue_map = {_to_date(r['month']): float(r['total']) for r in revenue_qs}
    # A credit note takes revenue back: net of its VAT share, in the month
    # of the invoice it credits.
    credits = Payment.objects.filter(
        method=Payment.Method.CREDIT_NOTE,
        invoice__status__in=['paid', 'sent', 'overdue'],
        invoice__period_end__gte=since,
    ).values_list('amount', 'invoice__period_end', 'invoice__subtotal', 'invoice__total')
    for amount, period_end, subtotal, total in credits:
        net = amount * subtotal / total if total else amount
        month = period_end.replace(day=1)
        revenue_map[month] = revenue_map.get(month, 0) - float(net)
    return revenue_map


def costs_by_month(since):
    """``{first of month: costs}`` from ``since``: charges (what the yard
    paid) and yard costs. The cost chart and "Costs this month"."""
    # .order_by() clears the models' Meta.ordering ('-date'): an ORDER BY
    # inside a UNION arm is a DatabaseError on SQLite and breaks the
    # month grouping everywhere else.
    charge_qs = (
        # Feed recharges pass on a cost already in YardCost: leave them out.
        ExtraCharge.objects.filter(date__gte=since, feed_out__isnull=True)
        .annotate(month=TruncMonth('date'))
        .values('month')
        # What the yard paid: cost_amount when a margin was added (the
        # amount then includes the margin, which is income, not cost).
        .annotate(total=Sum(Coalesce('cost_amount', 'amount')))
        .order_by()
    )
    yard_qs = (
        YardCost.objects.filter(date__gte=since)
        .annotate(month=TruncMonth('date'))
        .values('month')
        .annotate(total=Sum('amount'))
        .order_by()
    )
    cost_map = {}
    # Single round trip for both cost sources; months can repeat across the
    # two arms (all=True), merged below.
    for c in charge_qs.union(yard_qs, all=True):
        d = _to_date(c['month'])
        cost_map[d] = cost_map.get(d, 0) + float(c['total'])
    return cost_map


def month_totals(today):
    """``(revenue, costs)`` of the month of ``today``, by the charts' rules."""
    month = today.replace(day=1)
    return revenue_by_month(month).get(month, 0), costs_by_month(month).get(month, 0)


@login_required
def finances(request):
    """The Finances overview is the Office page now (docs/SECTION_DASHBOARDS_PLAN.md 6).
    Old links and bookmarks land there."""
    return redirect('office_dashboard')


@feature_required('finances')
def office_charts(request):
    """HTMX partial: the revenue and capacity charts of the Office page,
    loaded after first paint. A fault says so: a chart of zeros read as
    "no money moved" (pre-launch review)."""
    try:
        context = chart_context(timezone.localdate())
    except Exception:
        logger.exception("Office charts error")
        context = {'load_failed': True}
    return render(request, 'partials/finances/office_charts.html', context)


def chart_context(today):
    """The data of the revenue chart (12 months and a 6-month forecast) and
    of the capacity chart (horses and places for each site)."""
    twelve_months_ago = today.replace(day=1) - timedelta(days=365)
    revenue_map = revenue_by_month(twelve_months_ago)
    cost_map = costs_by_month(twelve_months_ago)

    month_labels = []
    revenue_data = []
    cost_data = []
    for i in range(12):
        m_offset = 11 - i
        m = today.month - m_offset
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        d = date(y, m, 1)
        month_labels.append(d.strftime('%b %y'))
        revenue_data.append(revenue_map.get(d, 0))
        cost_data.append(cost_map.get(d, 0))

    active_placements = list(Placement.objects.filter(
        end_date__isnull=True
    ).select_related('rate_type').prefetch_related('rate_type__prices')
     .only('expected_departure', 'rate_type__daily_rate'))
    forecast_labels = []
    forecast_revenue = []
    forecast_cost = []
    avg_cost = sum(cost_data[-3:]) / 3 if any(cost_data[-3:]) else 0
    for i in range(1, 7):
        m = today.month + i
        y = today.year
        while m > 12:
            m -= 12
            y += 1
        d = date(y, m, 1)
        days_in_month = calendar.monthrange(y, m)[1]
        forecast_labels.append(d.strftime('%b %y'))
        month_rev = Decimal('0')
        for p in active_placements:
            if p.expected_departure and p.expected_departure < d:
                continue
            # The price planned for that month (RatePrice), not today's.
            month_rev += p.rate_type.price_on(d) * days_in_month
        forecast_revenue.append(float(month_rev))
        forecast_cost.append(round(avg_cost, 2))

    chart_data = {
        'monthly': {
            'labels': month_labels + forecast_labels,
            'revenue': revenue_data + forecast_revenue,
            'costs': cost_data + forecast_cost,
            'forecastStart': len(month_labels),
        },
    }

    # ── Site Capacity Data ──────────────────────────────────────
    # One query: per-location counts (correct under the placements join),
    # then sum per site in Python. Annotating Sum(capacity) and the
    # placement Count together would inflate capacity across joined rows.
    location_rows = Location.objects.active().filter(
        usage__in=Location.RESIDENT_USAGES,
    ).annotate(
        horse_count=Count(
            'placements__horse',
            filter=Q(
                placements__end_date__isnull=True,
                placements__horse__is_active=True,
            ),
            distinct=True,
        ),
    ).values('site', 'capacity', 'horse_count')
    site_capacity = {}
    site_horses = {}
    for row in location_rows:
        site_capacity[row['site']] = site_capacity.get(row['site'], 0) + (row['capacity'] or 0)
        site_horses[row['site']] = site_horses.get(row['site'], 0) + row['horse_count']
    sites = sorted(site_capacity.keys())
    capacity_data = {
        'labels': sites,
        'horses': [site_horses.get(s, 0) for s in sites],
        'capacity': [site_capacity.get(s, 0) for s in sites],
    }

    return {'chart_data': chart_data, 'capacity_data': capacity_data}
