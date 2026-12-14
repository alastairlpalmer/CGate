"""Owner updates in the owner's data export and erasure (core/gdpr.py).

An update sent to an owner keeps who it went to (``OwnerUpdate.sent_to``:
the owner's key, name and address). The export lists those updates; an
erasure takes the address out, and the links of the owner stop. The notes
to the owner (``OwnerUpdate.owner``) are about them only: an erasure
deletes them.
"""

from django.db.models import Q

from .models import OwnerLink, OwnerUpdate


def _sent_to(owner):
    """The sent updates with an entry for ``owner``, and that entry. The
    horses come from the owner's shares, stays and links, then a scan of
    ``sent_to`` in Python: a JSON "contains" does not work on SQLite."""
    from core.models import OwnershipShare, Placement

    horse_ids = set(OwnershipShare.objects.filter(owner=owner).values_list('horse_id', flat=True))
    horse_ids |= set(Placement.objects.filter(owner=owner).values_list('horse_id', flat=True))
    horse_ids |= set(OwnerLink.objects.filter(owner=owner).values_list('horse_id', flat=True))
    updates = (OwnerUpdate.objects
               .filter(Q(horse_id__in=horse_ids) | Q(owner=owner) | Q(kind=OwnerUpdate.Kind.NEWS),
                       status=OwnerUpdate.Status.SENT)
               .select_related('horse').order_by('sent_at'))
    for update in updates:
        for entry in update.sent_to:
            if entry.get('owner') == owner.pk:
                yield update, entry


def export_rows(owner):
    return [[u.sent_at, u.horse.name if u.horse_id else '', u.get_kind_display(), entry.get('address', ''),
             u.summary, u.comment, u.plans]
            for u, entry in _sent_to(owner)]


EXPORT_HEADER = ['Sent', 'Horse', 'Kind', 'Sent to', 'What happened', 'From the yard', 'Plans']


def forget(owner):
    """Stop the owner's links, and take their address out of the record of
    each update sent to them. The name is the owner's name as it is now
    (after an anonymisation, the anonymous one)."""
    OwnerLink.objects.filter(owner=owner).delete()
    OwnerUpdate.objects.filter(owner=owner).delete()
    for update, entry in list(_sent_to(owner)):
        entry['address'] = ''
        entry['name'] = owner.name
        OwnerUpdate.objects.filter(pk=update.pk).update(sent_to=update.sent_to)
