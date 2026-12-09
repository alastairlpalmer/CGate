"""The light Manage page (docs/SECTION_DASHBOARDS_PLAN.md 7).

It shows only what the yard uses: Training, Breeding, or both. Few yards
do both, so each part is a figure or two and one short list, with a link
to its own page. No calendar, no Timeline and no map.

- **Training** shows when Training is switched on, the role can view it,
  and the yard has horses in work.
- **Breeding** shows when the role can view it, and the yard has a mare in
  foal or a breeding record from the last 12 months.
- With neither, the page is one set-up card with a link for each area the
  role can open.

``build`` returns ``{'training', 'breeding', 'setup', 'metrics'}``. The
figures (core.dashboard.metrics tiles) are one strip across the top, as on
every section page (design rule D2); Notifications counts the Manage items
the dashboard already counts (training and breeding reminders).
"""

from __future__ import annotations

from datetime import timedelta

from django.urls import reverse

from ..sections import feature_on

# How far ahead "Scans and checks" looks, as the dashboard's strip does.
DUE_DAYS = 14
BREEDING_KINDS = frozenset({'scan', 'ehv', 'foal_check', 'foal_passport'})


def build(user, *, site, today, items, needs_action):
    training = _training(user, today) if feature_on(user, 'training') else None
    breeding = _breeding(user, site, today, items) if feature_on(user, 'breeding') else None

    metrics = []
    if training:
        metrics += training['metrics']
    if breeding:
        metrics += breeding['metrics']
    if training or breeding:
        from .metrics import _notifications
        metrics.append(_notifications(needs_action))

    setup = []
    if not training and feature_on(user, 'training'):
        setup.append({
            'label': 'Training', 'text': 'Put horses in work to plan their lots and see today here.',
            'url': reverse('training_home'), 'action': 'Open Training',
        })
    if not breeding and feature_on(user, 'breeding'):
        setup.append({
            'label': 'Breeding', 'text': 'Add a breeding record to follow mares in foal here.',
            'url': reverse('breeding_list'), 'action': 'Open Breeding',
        })
    return {
        'training': training,
        'breeding': breeding,
        # A set-up card only when the page would otherwise be empty.
        'setup': setup if not (training or breeding) else [],
        'metrics': metrics,
    }


def _training(user, today):
    """Horses in work and today's lots, or None when no horse is in work."""
    from training import board, overview
    from training.models import HorseTraining

    in_work = HorseTraining.objects.filter(
        status__in=HorseTraining.ON_BOARD, horse__is_active=True,
    ).count()
    if not in_work:
        return None
    today_data = overview.today_block(today, board.board_days(today))
    lots = today_data['lot_days']
    nxt = today_data['next']
    return {
        'today_data': today_data,
        'metrics': [
            {
                'key': 'in_work', 'label': 'Horses in work', 'value': in_work,
                'meta': 'On the board', 'url': reverse('training_lots'), 'tone': '',
            },
            {
                'key': 'lots', 'label': "Today's lots",
                'value': f"{today_data['done_count']} of {len(lots)}" if lots else '–',
                'meta': (f"Next: {nxt.lot.name}" if nxt else 'All done') if lots else 'Board not started',
                'url': reverse('training_board'), 'tone': '' if lots else 'alert',
            },
        ],
    }


def _breeding(user, site, today, items):
    """Mares in foal and the checks due, or None when the yard has no
    breeding this season."""
    from health.models import BreedingRecord

    from . import breeding as breeding_data

    in_foal = breeding_data.in_foal(user, site=site, today=today)
    if not in_foal and not BreedingRecord.objects.filter(
            date_covered__gte=today - timedelta(days=365)).exists():
        return None
    upcoming = [e['due'] for e in in_foal if e.get('due') and e['due'] >= today]
    soon = today + timedelta(days=DUE_DAYS)
    checks = [i for i in items if i.kind in BREEDING_KINDS and i.due_date and i.due_date <= soon]
    overdue = sum(1 for i in checks if i.due_date < today)
    return {
        'in_foal': in_foal,
        'metrics': [
            {
                'key': 'in_foal', 'label': 'In foal', 'value': len(in_foal),
                'meta': 'Confirmed pregnancies' if in_foal else 'None in foal',
                'url': reverse('breeding_list'), 'tone': '',
            },
            {
                'key': 'next_foal', 'label': 'Next foal due',
                'value': f"{min(upcoming):%-d %b}" if upcoming else '–',
                'meta': f"In {(min(upcoming) - today).days} days" if upcoming else 'None due',
                'url': reverse('breeding_calendar'), 'tone': '',
            },
            {
                'key': 'checks', 'label': 'Scans and checks', 'value': len(checks),
                'meta': f'{overdue} overdue' if overdue else f'In the next {DUE_DAYS} days',
                'url': reverse('breeding_list'), 'tone': 'alert' if overdue else '',
            },
        ],
    }
