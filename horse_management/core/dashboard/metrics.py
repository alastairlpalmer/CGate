"""The yard at a glance: the figures across the top of the dashboard.

Each figure belongs to a feature area and shows only to a role that can
see that area, so an administrator sees every figure and a groom sees the
horses and the ground, not the money. A few cheap aggregate queries; no
figure lists rows.

``build`` returns a list of tiles:

    {'key', 'label', 'value', 'meta', 'url', 'tone'}

``meta`` is one short line under the figure (a per-site split, what is
overdue). ``tone`` is '' or 'alert', for a figure that needs a look.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, Sum, Value
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone

from ..permissions import LEVEL_FULL, LEVEL_VIEW, has_feature_access
from core.templatetags.ui_extras import gbp

ZERO = Decimal('0')


def build(user, *, site='', today=None, needs_action=0, in_foal=None, section=None, items=None):
    """The tiles this user may see, in reading order.

    ``needs_action`` is the headline count the dashboard has already
    worked out; ``in_foal`` is the In foal list when the dashboard has
    loaded it (None: count it here). ``section`` (core.sections) is a
    section page, which has its own figures; ``items`` are the attention
    items that page has read, which its figures count without a query.
    """
    today = today or timezone.localdate()

    def can(feature):
        return has_feature_access(user, feature, LEVEL_VIEW)

    if section is not None and section.key == 'yard':
        return _yard(user, site, today, needs_action, items or [], can)
    if section is not None and section.key == 'office':
        return _office(user, site, today, needs_action, items or [], can)

    tiles = []
    if can('horses') or can('owners'):
        stays = _open_stays(site)
        if can('horses'):
            tiles.append(_horses(site, stays))
        if can('owners'):
            tiles.append(_owners(stays))
    if can('locations'):
        tiles.append(_ground(site))
    tiles.append(_notifications(needs_action))
    if can('breeding'):
        tile = _in_foal(user, site, today, in_foal)
        # Like the In foal zone, the figure shows only in the season.
        if tile['value']:
            tiles.append(tile)
    if can('invoices'):
        tiles.append(_outstanding(today))
    return tiles


def _notifications(needs_action):
    return {
        'key': 'action',
        'label': 'Notifications',
        'value': needs_action,
        'meta': 'Need action' if needs_action else 'All clear',
        'url': '',
        'tone': 'alert' if needs_action else '',
    }


# How far ahead the Yard page's "Health due" figure looks.
HEALTH_DUE_DAYS = 7
HEALTH_KINDS = frozenset({'vaccination', 'farrier', 'worming', 'vet', 'egg_count'})


def _yard(user, site, today, needs_action, items, can):
    """The Yard page's figures (docs/SECTION_DASHBOARDS_PLAN.md 5):
    Horses, Capacity, Health due, Notifications and Feed, and On today
    when the yard uses the rota (Staff, S3)."""
    tiles = []
    if can('horses'):
        tiles.append(_horses(site, _open_stays(site)))
    if can('locations'):
        tiles.append(_ground(site))
    if can('health'):
        tiles.append(_health_due(items, today))
    tiles.append(_notifications(needs_action))
    if can('feed'):
        tiles.append(_feed(items))
    if can('staff'):
        tile = _on_today(today, site)
        if tile:
            tiles.append(tile)
    return tiles


def _on_today(today, site):
    """The staff on the rota today, at the chosen site
    (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S3). One query; None when the
    rota is not in use this week."""
    from staff.rota import figure

    value = figure(today, site)
    if value is None:
        return None
    return {
        'key': 'on_today', 'label': 'On today', 'value': value,
        'meta': f'On the rota at {site}' if site else 'On the rota',
        'url': reverse('staff_rota') + f'?day={today.isoformat()}', 'tone': '',
    }


def _office(user, site, today, needs_action, items, can):
    """The Office page's figures (docs/SECTION_DASHBOARDS_PLAN.md 6): the
    Finances overview's four (Outstanding, Unbilled, Revenue and Costs this
    month), Owners, Notifications, and Xero only when it has a problem.
    To approve shows when a charge request or a farrier visit waits, and
    Staff when a staff certificate is due (from ``items``: no query), and
    Staff hours while last month is not sent to payroll (one query).
    The Money card's numbers come from the same place
    (core.dashboard.money.snapshot), so the page shows each number once,
    as figures; Outstanding keeps the card's age bar. Drafts to send are in
    Notifications."""
    from . import money

    tiles = []
    if can('owners'):
        tiles.append(_owners(_open_stays(site)))
    snap = money.snapshot(user, today=today)
    inv = snap['invoices']
    if inv is not None:
        tiles.append({
            'key': 'outstanding', 'label': 'Outstanding', 'value': gbp(inv['outstanding']),
            'meta': (f"{inv['overdue_count']} overdue · {gbp(inv['overdue_total'])}"
                     if inv['overdue_count'] else 'Nothing overdue'),
            'url': reverse('aged_debtors'), 'tone': 'alert' if inv['overdue_count'] else '',
            # The age of what is owed, as the Money card drew it.
            'bar': [b for b in inv['aged'] if b['pct']] if inv['outstanding'] else [],
        })
    if snap['unbilled'] is not None:
        tiles.append({
            'key': 'unbilled', 'label': 'Unbilled', 'value': gbp(snap['unbilled']),
            'meta': 'Not yet on an invoice', 'url': reverse('charge_list'), 'tone': '',
        })
    if has_feature_access(user, 'charges', LEVEL_FULL):
        # Only when something waits, as Xero shows only with a problem:
        # an eighth figure squeezes the others on a laptop screen.
        tile = _to_approve(today)
        if tile['value']:
            tiles.append(tile)
    if can('staff'):
        tile = _staff_certificates(items)
        if tile['value']:
            tiles.append(tile)
    if can('staff_hours'):
        tile = _staff_hours(today)
        if tile:
            tiles.append(tile)
    if can('finances'):
        from ..views.finances import month_totals
        revenue, costs = month_totals(today)
        tiles.append({
            'key': 'revenue', 'label': 'Revenue this month', 'value': gbp(revenue),
            'meta': 'Invoiced (paid and sent)', 'url': reverse('invoice_list'), 'tone': '',
        })
        tiles.append({
            'key': 'costs', 'label': 'Costs this month', 'value': gbp(costs),
            'meta': 'Charges and yard costs', 'url': reverse('costs_list'), 'tone': '',
        })
    tiles.append(_notifications(needs_action))
    xero = snap['xero']
    if xero and xero['configured'] and (not xero['connected'] or xero['errors']):
        tiles.append({
            'key': 'xero', 'label': 'Xero', 'value': xero['errors'] or 'Off',
            'meta': 'Disconnected' if not xero['connected'] else f"sync error{'s' if xero['errors'] != 1 else ''}",
            'url': reverse('xero_settings') if not xero['connected'] else reverse('invoice_list'),
            'tone': 'alert',
        })
    return tiles


def _staff_certificates(items):
    """Staff certificates that expired or expire within 30 days
    (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1), counted from the page's
    attention items."""
    certificates = [item for item in items if item.kind == 'certificate']
    expired = sum(1 for item in certificates if item.is_overdue)
    due = len(certificates) - expired
    parts = []
    if expired:
        parts.append(f'{expired} expired')
    if due:
        parts.append(f'{due} due soon')
    return {
        'key': 'staff', 'label': 'Staff certificates', 'value': len(certificates),
        'meta': ' · '.join(parts) if parts else 'All in date',
        'url': reverse('staff_list') + '?certificates=due', 'tone': 'alert' if expired else '',
    }


def _staff_hours(today):
    """Last month's staff hours, while the month is not sent to payroll
    (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S2). One query; None when
    the month has no hours or is locked."""
    from django.db.models import Exists

    from staff.hours import format_hours, month_start
    from staff.models import MonthLock, WorkDay

    first = month_start(month_start(today) - timedelta(days=1))
    last = month_start(today) - timedelta(days=1)
    total = WorkDay.objects.filter(date__gte=first, date__lte=last).exclude(
        Exists(MonthLock.objects.filter(month=first)),
    ).aggregate(total=Sum('hours'))['total']
    if not total:
        return None
    return {
        'key': 'staff_hours', 'label': 'Staff hours', 'value': format_hours(total),
        'meta': f'{first:%B}: not sent to payroll',
        'url': reverse('staff_month') + f'?month={first:%Y-%m}', 'tone': '',
    }


def _to_approve(today):
    """Charge requests and farrier visits that wait for the Office
    (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C2). Marked when a request has
    waited more than a week."""
    from django.db.models import Count, Min

    from billing.charge_requests import OLD_DAYS
    from billing.models import ChargeRequest
    from health.farrier_yard import visits_needing_attention

    waiting = ChargeRequest.objects.filter(status=ChargeRequest.Status.WAITING).aggregate(
        n=Count('pk'), oldest=Min('requested_at'),
    )
    requests, oldest = waiting['n'], waiting['oldest']
    visits = visits_needing_attention().count()
    old = oldest is not None and (today - timezone.localtime(oldest).date()).days > OLD_DAYS
    parts = []
    if requests:
        parts.append(f"{requests} request{'s' if requests != 1 else ''}")
    if visits:
        parts.append(f"{visits} farrier visit{'s' if visits != 1 else ''}")
    meta = ' · '.join(parts) if parts else 'Nothing waits'
    if old:
        meta = f'Waiting over {OLD_DAYS} days · ' + meta
    return {
        'key': 'to_approve', 'label': 'To approve', 'value': requests + visits,
        'meta': meta, 'url': reverse('charge_approvals'), 'tone': 'alert' if old else '',
    }


def _health_due(items, today):
    """Health jobs overdue or due in the next week, from the page's items."""
    from datetime import timedelta

    end = today + timedelta(days=HEALTH_DUE_DAYS)
    due = [i for i in items if i.kind in HEALTH_KINDS and i.due_date is not None and i.due_date <= end]
    overdue = sum(1 for i in due if i.due_date < today)
    return {
        'key': 'health_due', 'label': 'Health due', 'value': len(due),
        'meta': f'{overdue} overdue' if overdue else ('In the next 7 days' if due else 'Nothing this week'),
        'url': reverse('health_dashboard'), 'tone': 'alert' if overdue else '',
    }


def _feed(items):
    """Feed stock that is low or gone, from the page's items."""
    low = [i for i in items if i.kind == 'feed']
    out = sum(1 for i in low if i.severity == 'overdue')
    return {
        'key': 'feed', 'label': 'Feed low', 'value': len(low),
        'meta': f'{out} out of stock' if out else ('Running low' if low else 'Stock is fine'),
        'url': reverse('feed_dashboard'), 'tone': 'alert' if low else '',
    }


def _open_stays(site):
    """``(horse, owner, site)`` for every open stay of an active horse: one
    query that both the Horses and the Owners figures read."""
    from ..models import Placement

    stays = Placement.objects.filter(end_date__isnull=True, horse__is_active=True)
    if site:
        stays = stays.filter(location__site=site)
    return list(stays.values_list('horse_id', 'owner_id', 'location__site'))


def _horses(site, stays):
    """Horses on the yard, and how they split across sites."""
    horses = {horse for horse, _, _ in stays}
    by_site = {}
    for horse, _, name in stays:
        by_site.setdefault(name or '', set()).add(horse)
    meta = ''
    if len(by_site) > 1:
        meta = ' · '.join(
            f'{name or "No site"} {len(ids)}'
            for name, ids in sorted(by_site.items(), key=lambda kv: kv[0] or '~')
        )
    elif site:
        meta = site
    return {
        'key': 'horses', 'label': 'Horses', 'value': len(horses), 'meta': meta,
        'url': reverse('horse_list'), 'tone': '',
    }


def _owners(stays):
    """Owners with a horse on the yard, out of the owners on the books."""
    from ..models import Owner

    with_horses = len({owner for _, owner, _ in stays if owner})
    total = Owner.objects.active().count()
    return {
        'key': 'owners', 'label': 'Owners', 'value': with_horses,
        'meta': f'{total} on the books' if total != with_horses else 'All have horses here',
        'url': reverse('owner_list'), 'tone': '',
    }


def _ground(site):
    """Capacity: the places horses live in, and how many are taken.

    With barns on (``BARNS_ENABLED``) the line under the figure splits the
    fields from the stables, because they fill and empty differently.
    Otherwise it names the ground that needs a look: over capacity, and
    resting.
    """
    from django.conf import settings
    from ..models import Location

    locations = Location.objects.active().with_occupancy()
    if site:
        locations = locations.filter(site=site)
    fields = [0, 0]   # used, capacity
    stables = [0, 0]
    over = resting = 0
    for loc in locations:
        if loc.usage == Location.Usage.RESTED:
            resting += 1
        if loc.usage not in Location.HORSE_USAGES or not loc.capacity:
            continue
        if loc.horse_count + loc.turnout_count > loc.capacity:
            over += 1
        if loc.usage not in Location.RESIDENT_USAGES:
            continue
        bucket = stables if loc.is_barn else fields
        bucket[0] += loc.horse_count
        bucket[1] += loc.capacity
    used = fields[0] + stables[0]
    capacity = fields[1] + stables[1]

    if settings.BARNS_ENABLED and stables[1]:
        parts = [f'Fields {fields[0]}/{fields[1]}', f'Stables {stables[0]}/{stables[1]}']
        if over:
            parts.append(f'{over} over')
    else:
        parts = []
        if over:
            parts.append(f'{over} over capacity')
        if resting:
            parts.append(f'{resting} resting')
    return {
        'key': 'ground',
        'label': 'Capacity',
        'value': f'{used}/{capacity}' if capacity else used,
        'meta': ' · '.join(parts) or 'Nothing over capacity',
        'url': reverse('location_list'),
        'tone': 'alert' if over else '',
    }


def _in_foal(user, site, today, entries):
    if entries is None:
        from . import breeding
        entries = breeding.in_foal(user, site=site, today=today)
    meta = 'None in foal'
    upcoming = [e['due'] for e in entries if e.get('due') and e['due'] >= today]
    if upcoming:
        meta = f'Next due {min(upcoming):%-d %b}'
    elif entries:
        meta = f'{len(entries)} confirmed'
    return {
        'key': 'in_foal', 'label': 'In foal', 'value': len(entries), 'meta': meta,
        'url': reverse('breeding_list'), 'tone': '',
    }


def _outstanding(today):
    """What owners owe on sent invoices, and how much of it is late."""
    from invoicing.models import LIVE_PAYMENTS, Invoice

    rows = Invoice.objects.filter(
        status__in=[Invoice.Status.SENT, Invoice.Status.OVERDUE],
    ).annotate(
        balance=ExpressionWrapper(
            F('total') - Coalesce(Sum('payments__amount', filter=LIVE_PAYMENTS), Value(ZERO)),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        ),
    ).values('due_date', 'balance')
    owed = ZERO
    late = 0
    for row in rows:
        balance = row['balance'] or ZERO
        if balance <= 0:
            continue
        owed += balance
        if row['due_date'] and row['due_date'] < today:
            late += 1
    return {
        'key': 'outstanding', 'label': 'Outstanding', 'value': gbp(owed),
        'meta': f'{late} overdue' if late else 'Nothing overdue',
        'url': reverse('invoice_list'), 'tone': 'alert' if late else '',
    }
