"""Owner updates on the dashboard (docs/OWNER_UPDATES.md): updates that
wait to be sent, and horses whose owners have heard nothing for a time.
core.dashboard.attention runs ``collect`` for a person with the Owners
feature."""

from datetime import timedelta

from django.conf import settings
from django.db.models import Max, Q
from django.urls import reverse
from django.utils import timezone

from .drafting import horses_with_owners
from .models import OwnerUpdate


def stale_horses():
    """Horses on the yard with an owner, whose owners have had no update
    for OWNER_UPDATES_STALE_DAYS: [(horse, last sent or None)], the
    longest wait first. One query."""
    since = timezone.now() - timedelta(days=settings.OWNER_UPDATES_STALE_DAYS)
    horses = (horses_with_owners()
              .annotate(last_sent=Max('owner_updates__sent_at',
                                      filter=Q(owner_updates__status=OwnerUpdate.Status.SENT)))
              .filter(Q(last_sent__isnull=True) | Q(last_sent__lt=since)))
    rows = [(h, h.last_sent) for h in horses]
    # Never sent first, then the oldest.
    rows.sort(key=lambda row: (row[1] is not None, row[1] or since))
    return rows


def collect(ctx):
    """Two rows at most: the drafts to send, and the horses with no news."""
    from core.dashboard.attention import Action, AttentionItem
    from core.permissions import LEVEL_FULL

    if not settings.OWNER_UPDATES_ENABLED:
        return []
    url = reverse('owner_updates:inbox')
    can_send = ctx.can('owners', LEVEL_FULL)
    items = []
    drafts = OwnerUpdate.objects.drafts().count()
    if drafts and can_send:
        items.append(AttentionItem(
            kind='owner_update', severity='info',
            title=f"{drafts} owner update{'s' if drafts != 1 else ''} to send",
            detail='Read, add your word, send',
            url=url, actions=[Action(label='Open', url=url)],
            key=f'owner-updates-to-send-{ctx.today:%Y%m%d}',
        ))
    stale = stale_horses()
    if stale:
        names = ', '.join(h.name for h, _ in stale[:3]) + (f' and {len(stale) - 3} more' if len(stale) > 3 else '')
        days = settings.OWNER_UPDATES_STALE_DAYS
        quick = reverse('owner_updates:quick')
        items.append(AttentionItem(
            kind='owner_update', severity='info',
            title=f"{len(stale)} horse{'s' if len(stale) != 1 else ''} with no owner update for {days} days",
            detail=names,
            url=url,
            actions=[Action(label='Quick update', url=quick)] if can_send else [],
            key=f'owner-updates-stale-{ctx.today:%Y%m%d}',
        ))
    return items
