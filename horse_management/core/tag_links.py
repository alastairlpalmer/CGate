"""The secret address in a door tag's QR code: ``/t/<key>/``
(docs/DOOR_TAG_QR_PLAN.md, section 3).

A key is made the first time a tag with a QR code is printed. It never
shows the horse's id, so nobody can guess the address of another horse.
A new key stops the old code (a lost tag, or a code that went too far).
"""

from __future__ import annotations

import hmac

from django.db import IntegrityError, transaction
from django.urls import reverse

from .models import HorseTagLink, new_tag_key


def key_for(horse) -> str:
    """The horse's key, made on first use."""
    return keys_for([horse])[horse.pk]


def keys_for(horses) -> dict:
    """``{horse pk: key}`` for each horse, with the missing keys made.

    Two queries for any number of horses (a print of a whole barn).
    """
    horses = list(horses)
    if not horses:
        return {}
    keys = dict(HorseTagLink.objects.filter(horse__in=horses).values_list('horse_id', 'key'))
    missing = [horse for horse in horses if horse.pk not in keys]
    if missing:
        rows = [
            HorseTagLink(horse=horse, organisation_id=horse.organisation_id, key=new_tag_key())
            for horse in missing
        ]
        try:
            with transaction.atomic():
                HorseTagLink.objects.bulk_create(rows)
        except IntegrityError:
            # Another print made some of them at the same moment: read again.
            return dict(HorseTagLink.objects.filter(horse__in=horses).values_list('horse_id', 'key'))
        keys.update({row.horse_id: row.key for row in rows})
    return keys


def new_key(horse) -> str:
    """A new key for one horse. The old QR code stops."""
    link, made = HorseTagLink.objects.get_or_create(
        horse=horse, defaults={'organisation_id': horse.organisation_id})
    if not made:
        link.key = new_tag_key()
        link.save(update_fields=['key'])
    return link.key


def new_keys_for_yard() -> int:
    """A new key for each horse of the current yard that has one. Every
    old QR code of the yard stops. Returns the number of keys changed."""
    links = list(HorseTagLink.objects.all())
    for link in links:
        link.key = new_tag_key()
    HorseTagLink.objects.bulk_update(links, ['key'])
    return len(links)


def find(key):
    """The ``HorseTagLink`` of ``key`` in any yard, with its horse, or None.

    The scan opens with no one signed in, so the key finds its yard. A
    closed or paused yard's codes stop.
    """
    from organisations.context import all_organisations
    from organisations.models import is_open_yard

    if not key or len(key) > 32:
        return None
    with all_organisations():
        link = HorseTagLink._base_manager.select_related('horse').filter(key=str(key)).first()
    if link is None or not hmac.compare_digest(str(key), link.key):
        return None
    if not is_open_yard(link.organisation_id):
        return None
    return link


def scan_url(request, key) -> str:
    """The full address that the QR code holds."""
    return request.build_absolute_uri(reverse('horse_scan', args=[key]))
