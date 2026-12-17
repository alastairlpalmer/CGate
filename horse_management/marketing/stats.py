"""Live numbers from our own yard on EquiTab, for the About page.

Your request of 11 December 2026: show our real numbers, so the page shows
that EquiTab is in use and growing. One install serves one yard today
(organisations), so every count is our own yard. The numbers are counted
again once an hour (the cache), so the page stays fast.
"""

import logging

from django.core.cache import cache
from django.db import DatabaseError

from organisations.context import organisation_context
from organisations.models import DEFAULT_ORGANISATION_ID

logger = logging.getLogger(__name__)

CACHE_KEY = 'marketing:about-stats'
CACHE_SECONDS = 60 * 60


def _count():
    from core.models import Horse, Location, Owner
    from health.models import FarrierVisit, Treatment, Vaccination, VetVisit, WormEggCount, WormingTreatment
    from invoicing.models import Invoice

    # A site is in use when one of its places has a horse on it now: a site with
    # no horses (a name kept for later) is not counted.
    sites = len({place.site for place in Location.objects.active().with_occupancy()
                 if place.horse_count and place.site})
    health = sum(model.objects.count() for model in (Vaccination, VetVisit, FarrierVisit, WormingTreatment,
                                                     WormEggCount, Treatment))
    return [
        (sites, 'sites', 'site'),
        (Location.objects.active().barns().count(), 'barns', 'barn'),
        (Location.objects.active().fields().count(), 'fields', 'field'),
        (Horse.objects.count(), 'horses on EquiTab', 'horse on EquiTab'),
        (Owner.objects.count(), 'owners', 'owner'),
        (health, 'health records', 'health record'),
        (Invoice.objects.count(), 'invoices generated', 'invoice generated'),
    ]


def about_stats():
    """(number, words) for each live number above 0, or [] when the database cannot answer.

    A 0 does not show that EquiTab is in use, so a number is shown only when it is above 0.
    """
    stats = cache.get(CACHE_KEY)
    if stats is None:
        try:
            # Always our own yard, whoever opens the page: the cache is
            # shared, so the yard of one visitor must not be shown to the next.
            with organisation_context(DEFAULT_ORGANISATION_ID):
                counted = _count()
        except DatabaseError:
            logger.exception('About page: the live numbers could not be counted.')
            return []
        stats = [(number, words if number != 1 else one) for number, words, one in counted if number]
        cache.set(CACHE_KEY, stats, CACHE_SECONDS)
    return stats
