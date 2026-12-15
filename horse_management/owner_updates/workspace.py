"""The Updates view of the Owners page, owner first (docs/OWNER_UPDATES.md,
"By owner"): each owner, with their horses beneath and the state of each
horse's update; and one owner's workspace, in the right-hand pane, where
the yard adds its word and photos to each horse and sends the owner's
email.

A horse with more than one owner is under each of its owners. Its update
is one update: a change made under one owner shows under the others, and
each owner gets it in their own email.
"""

from dataclasses import dataclass, field
from datetime import timedelta

from django.conf import settings
from django.db.models import Max, Q
from django.utils import timezone

from core.models import Horse, OwnershipShare, Placement, PRIMARY_SHARE_ORDER

from .drafting import horses_with_owners
from .models import OwnerUpdate

# What a horse's update needs, the most urgent first. An owner takes the
# most urgent state of their horses and their note.
WORD, READY, DRAFT, STALE, QUEUED, SENT = 'word', 'ready', 'draft', 'stale', 'queued', 'sent'
RANK = {WORD: 0, READY: 1, DRAFT: 2, STALE: 3, QUEUED: 4, SENT: 5}
# The states the yard has something to do for.
TO_DO = {WORD, READY, DRAFT, STALE}

# The filters of the list: (key, label). "To do" is the first view.
FILTERS = [
    ('todo', 'To do'),
    ('word', 'Needs your word'),
    ('ready', 'Ready'),
    ('stale', 'No news'),
    ('all', 'All'),
]
FILTER_KEYS = {key for key, _label in FILTERS}


def owners_by_horse(horse_ids):
    """``{horse pk: [owner, ...]}``, primary contact first, in two queries.
    A horse with no shares has the owner of its open stay."""
    owners = {}
    shares = (OwnershipShare.objects.filter(horse_id__in=horse_ids).select_related('owner')
              .order_by('horse_id', *PRIMARY_SHARE_ORDER))
    for share in shares:
        owners.setdefault(share.horse_id, []).append(share.owner)
    rest = [pk for pk in horse_ids if pk not in owners]
    if rest:
        for stay in Placement.objects.filter(horse_id__in=rest, end_date__isnull=True, owner__isnull=False) \
                .select_related('owner'):
            owners.setdefault(stay.horse_id, [stay.owner])
    return owners


def state_of(updates, last_sent, since):
    """The state of one horse: its updates that wait (drafts and queued),
    and when it last had one sent."""
    drafts = [u for u in updates if u.status == OwnerUpdate.Status.DRAFT]
    if any(u.needs_word for u in drafts):
        return WORD
    if any(u.can_send for u in drafts):
        return READY
    if drafts:
        return DRAFT       # started, with no words yet
    if any(u.status == OwnerUpdate.Status.QUEUED for u in updates):
        return QUEUED
    if last_sent is None or last_sent < since:
        return STALE
    return SENT


@dataclass
class HorseLine:
    """One horse under one owner."""
    horse: Horse
    updates: list           # its drafts and queued updates, oldest first
    state: str
    last_sent: object       # a datetime, or None
    co_owners: list         # its other owners, who get the same update

    @property
    def rank(self):
        return RANK[self.state]

    @property
    def goes_at(self):
        """When a queued update goes (the end of the quiet hours)."""
        return next((u.send_after for u in self.updates if u.status == OwnerUpdate.Status.QUEUED), None)


@dataclass
class OwnerRow:
    """One owner, their horses beneath, and a note to them."""
    owner: object
    horses: list = field(default_factory=list)      # [HorseLine], the most urgent first
    note: object = None                             # their note that waits, or None

    @property
    def state(self):
        ranks = [line.rank for line in self.horses]
        if self.note is not None:
            ranks.append(RANK[READY] if self.note.can_send else RANK[DRAFT])
        return min(ranks, default=RANK[SENT])

    @property
    def state_key(self):
        return next(key for key, rank in RANK.items() if rank == self.state)

    @property
    def ready(self):
        """The updates their email has now: what Send sends."""
        found = [u for line in self.horses for u in line.updates if u.can_send]
        if self.note is not None and self.note.can_send:
            found.insert(0, self.note)
        return found

    @property
    def word_count(self):
        return sum(1 for line in self.horses if line.state == WORD)

    @property
    def stale_count(self):
        return sum(1 for line in self.horses if line.state == STALE)

    def shows_in(self, key):
        if key == 'all':
            return True
        if key == 'word':
            return self.word_count > 0
        if key == 'ready':
            return bool(self.ready)
        if key == 'stale':
            return self.stale_count > 0
        return self.state_key in TO_DO


def _last_sent(horse_ids):
    return dict(
        Horse.objects.filter(pk__in=horse_ids)
        .annotate(last=Max('owner_updates__sent_at', filter=Q(owner_updates__status=OwnerUpdate.Status.SENT)))
        .values_list('pk', 'last')
    )


def owner_rows(photos=False, only=None):
    """Every owner with a horse on the yard or a note that waits, A to Z,
    with their horses and the state of each. ``only``: one owner's pk,
    for their workspace. ``photos``: with the photos of each update."""
    since = timezone.now() - timedelta(days=settings.OWNER_UPDATES_STALE_DAYS)
    waiting = (OwnerUpdate.objects.filter(status__in=[OwnerUpdate.Status.DRAFT, OwnerUpdate.Status.QUEUED])
               .exclude(kind=OwnerUpdate.Kind.NEWS)
               .select_related('horse', 'owner', 'race_entry').order_by('created_at'))
    if photos:
        waiting = waiting.prefetch_related('photos')
    waiting = list(waiting)
    by_horse, notes = {}, {}
    for update in waiting:
        if update.is_note:
            notes.setdefault(update.owner_id, update)
        elif update.horse_id:
            by_horse.setdefault(update.horse_id, []).append(update)

    # The horses on the yard with an owner, and any other horse with an
    # update that waits (one that left this week).
    horses = {h.pk: h for h in horses_with_owners()}
    others = set(by_horse) - set(horses)
    if others:
        horses.update({h.pk: h for h in Horse.objects.filter(pk__in=others)})
    owners = owners_by_horse(list(horses))
    if only is not None:
        horses = {pk: h for pk, h in horses.items() if any(o.pk == only for o in owners.get(pk, []))}
    last = _last_sent(list(horses))

    rows = {}
    for pk, horse in horses.items():
        updates = by_horse.get(pk, [])
        state = state_of(updates, last.get(pk), since)
        horse_owners = owners.get(pk, [])
        for owner in horse_owners:
            if only is not None and owner.pk != only:
                continue
            row = rows.setdefault(owner.pk, OwnerRow(owner=owner))
            row.horses.append(HorseLine(
                horse=horse, updates=updates, state=state, last_sent=last.get(pk),
                co_owners=[o for o in horse_owners if o.pk != owner.pk]))
    for owner_pk, note in notes.items():
        if only is not None and owner_pk != only:
            continue
        rows.setdefault(owner_pk, OwnerRow(owner=note.owner)).note = note
    for row in rows.values():
        row.horses.sort(key=lambda line: (line.rank, line.horse.name.lower()))
    return sorted(rows.values(), key=lambda row: (row.state, row.owner.name.lower()))


def owner_row(owner):
    """One owner's row, with photos: what their workspace shows. An owner
    with nothing on the yard has an empty one."""
    found = owner_rows(photos=True, only=owner.pk)
    return found[0] if found else OwnerRow(owner=owner)


def filter_counts(rows):
    return {key: sum(1 for row in rows if row.shows_in(key)) for key in FILTER_KEYS}
