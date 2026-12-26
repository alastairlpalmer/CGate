"""The yard at a glance: the figures across the top of the dashboard.

Each figure belongs to a feature area and shows only to a role that can
see that area, so an administrator sees every figure and a groom sees the
horses and the ground, not the money. A few cheap aggregate queries; no
figure lists rows.

``build`` returns a list of tiles:

    {'key', 'label', 'value', 'meta', 'url', 'tone'}

Every figure covers the whole yard, all its sites together. The site chosen
on the dashboard narrows the calendar, the map and the Timeline, not these.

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


def build(user, *, today=None, needs_action=0, overdue=0, in_foal=None, items=None):
    """The tiles this user may see, in reading order.

    ``needs_action`` is the headline count the dashboard has already
    worked out, and ``overdue`` how many of those are late; ``in_foal`` is
    the In foal list when the dashboard has loaded it (None: count it
    here); ``items`` are the attention items the
    dashboard has read, which Staff certificates counts without a query.

    The figures of the old Yard and Office pages that show only when
    something waits (To approve, Staff certificates, Staff hours), and On
    today while the yard uses the rota, are here too
    (docs/SECTION_DASHBOARDS_PLAN.md 11, C4). They take no room otherwise.
    """
    today = today or timezone.localdate()

    def can(feature):
        return has_feature_access(user, feature, LEVEL_VIEW)

    tiles = []
    if can('horses') or can('owners'):
        stays = _open_stays()
        if can('horses'):
            tiles.append(_horses(stays))
        if can('owners'):
            tiles.append(_owners(stays))
    if can('locations'):
        tiles.append(_ground())
    if can('staff'):
        tile = _on_today(today)
        if tile:
            tiles.append(tile)
    tiles.append(_needs_action(needs_action, overdue))
    if can('breeding'):
        tile = _in_foal(user, today, in_foal)
        # Like the In foal zone, the figure shows only in the season.
        if tile['value']:
            tiles.append(tile)
    if can('invoices'):
        tiles.append(_owed(today, by_owner=can('owners')))
    if has_feature_access(user, 'charges', LEVEL_FULL):
        tile = _to_approve(today)
        if tile['value']:
            tiles.append(tile)
    if can('staff'):
        tile = _staff_certificates(items or [])
        if tile['value']:
            tiles.append(tile)
    if can('staff_hours'):
        tile = _staff_hours(today)
        if tile:
            tiles.append(tile)
    return tiles


def _count(number, word):
    return f"{number} {word}{'' if number == 1 else 's'}"


def _needs_action(needs_action, overdue):
    """The jobs that wait. The name is the name of the tab it opens."""
    if overdue:
        meta = f'{overdue} overdue'
    else:
        meta = 'Jobs to do now' if needs_action else 'Nothing to do now'
    return {
        'key': 'action', 'label': 'Needs action', 'value': needs_action, 'meta': meta,
        'url': '', 'tone': 'alert' if needs_action else '',
    }


def _on_today(today):
    """The staff on the rota today
    (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S3). One query; None when the
    rota is not in use this week."""
    from staff.rota import figure

    value = figure(today)
    if value is None:
        return None
    return {
        'key': 'on_today', 'label': 'On today', 'value': value,
        'meta': 'On the rota',
        'url': reverse('staff_rota') + f'?day={today.isoformat()}', 'tone': '',
    }


def _staff_certificates(items):
    """Staff certificates that expired or expire within 30 days
    (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1), counted from the
    dashboard's attention items."""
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


def _open_stays():
    """``(horse, owner, site)`` for every open stay of an active horse: one
    query that both the Horses and the Owners figures read."""
    from ..models import Placement

    stays = Placement.objects.filter(end_date__isnull=True, horse__is_active=True)
    return list(stays.values_list('horse_id', 'owner_id', 'location__site'))


# The sites that the Horses line names; the rest are one number.
SITES_NAMED = 3


def _horses(stays):
    """Horses on the yard, and the sites with the most of them."""
    by_site = {}
    for horse, _, name in stays:
        by_site.setdefault(name or 'No site', set()).add(horse)
    order = sorted(by_site.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    meta = 'On the yard'
    if len(order) > 1:
        # One site more than the limit is named: "1 more site" is no shorter.
        named = order if len(order) <= SITES_NAMED + 1 else order[:SITES_NAMED]
        parts = [f'{name} {len(ids)}' for name, ids in named]
        rest = order[len(named):]
        if rest:
            parts.append(f'{len(rest)} more sites {len(set().union(*(ids for _, ids in rest)))}')
        meta = ' · '.join(parts)
    return {
        'key': 'horses', 'label': 'Horses', 'value': len({horse for horse, _, _ in stays}), 'meta': meta,
        'url': reverse('horse_list'), 'tone': '',
    }


def _owners(stays):
    """Owners with a horse here, and how many owners the yard has."""
    from ..models import Owner

    with_horses = len({owner for _, owner, _ in stays if owner})
    total = Owner.objects.active().count()
    meta = 'With a horse here'
    if total != with_horses:
        meta += f' · {total} in total'
    return {
        'key': 'owners', 'label': 'Owners', 'value': with_horses, 'meta': meta,
        'url': reverse('owner_list'), 'tone': '',
    }


def _ground():
    """Free spaces: how many more horses the yard has room for.

    A location counts when horses live on it or may live on it. Horses win
    over the land use, as on the Locations board: a field that says
    "Rested" with horses on it counts. A location over its limit has no
    free space, and does not take one from another location.

    Without a limit a location has no number of spaces, so the line names
    it: its horses are not in the figure. With barns on
    (``BARNS_ENABLED``) the line splits the fields from the stables.
    """
    from django.conf import settings
    from ..models import Location

    locations = Location.objects.active().with_occupancy()
    fields = [0, 0]   # free, capacity
    stables = [0, 0]
    over = 0
    no_limit = []
    for loc in locations:
        using = loc.horse_count + loc.turnout_count
        if not loc.capacity:
            if loc.horse_count:
                no_limit.append(loc.name)
            continue
        if using > loc.capacity:
            over += 1
        # Ground for day turnout only: its horses have a place in the barn.
        if loc.usage not in Location.RESIDENT_USAGES and not loc.horse_count:
            continue
        bucket = stables if loc.is_barn else fields
        bucket[0] += max(loc.capacity - using, 0)
        bucket[1] += loc.capacity
    free = fields[0] + stables[0]
    capacity = fields[1] + stables[1]

    parts = []
    if settings.BARNS_ENABLED and stables[1]:
        parts.append(f'Fields {fields[0]} of {fields[1]}')
        parts.append(f'Stables {stables[0]} of {stables[1]}')
    elif capacity:
        parts.append(f"Of {_count(capacity, 'space')}")
    if over:
        parts.append(f"{_count(over, 'location')} over the limit")
    if len(no_limit) == 1:
        parts.append(f'{no_limit[0]} has no limit set')
    elif no_limit:
        parts.append(f'{len(no_limit)} locations have no limit set')
    return {
        'key': 'ground',
        'label': 'Free spaces',
        'value': free if capacity else '–',
        'meta': ' · '.join(parts) or 'No limits set',
        'url': reverse('location_list'),
        'tone': 'alert' if over else '',
    }


def _in_foal(user, today, entries):
    if entries is None:
        from . import breeding
        entries = breeding.in_foal(user, today=today)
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


def _owed(today, by_owner):
    """What owners owe on sent invoices, and how much of it is late.
    ``by_owner``: open the owners who owe, for a
    role that can see the owners."""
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
    unpaid = 0
    late = ZERO
    for row in rows:
        balance = row['balance'] or ZERO
        if balance <= 0:
            continue
        owed += balance
        unpaid += 1
        if row['due_date'] and row['due_date'] < today:
            late += balance
    parts = []
    if late:
        parts.append(f'{gbp(late)} overdue')
    parts.append(_count(unpaid, 'unpaid invoice') if unpaid else 'No unpaid invoices')
    return {
        'key': 'outstanding', 'label': 'Owed to you', 'value': gbp(owed),
        'meta': ' · '.join(parts),
        'url': reverse('owner_list') + '?show=owed' if by_owner else reverse('invoice_list'),
        'tone': 'alert' if late else '',
    }
