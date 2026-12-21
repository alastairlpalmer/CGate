"""Live numbers from EquiTab: our own yard for the About page, every yard for Home.

Your request of 11 December 2026: show our real numbers, so the page shows
that EquiTab is in use and growing. One install serves one yard today
(organisations), so every count is our own yard. The numbers are counted
again once an hour (the cache), so the page stays fast.
"""

import logging

from django.core.cache import cache
from django.db import DatabaseError

from organisations.context import all_organisations, organisation_context
from organisations.models import DEFAULT_ORGANISATION_ID

logger = logging.getLogger(__name__)

CACHE_KEY = 'marketing:about-stats'
CACHE_SECONDS = 60 * 60
# Home: the same numbers for every yard on EquiTab (your request of 18 December 2026).
LIVE_CACHE_KEY = 'marketing:live-stats'


def _count():
    from core.models import Horse, Location, Owner
    from health.models import FarrierVisit, Treatment, Vaccination, VetVisit, WormEggCount, WormingTreatment
    from invoicing.models import Invoice

    # A site is in use when one of its places has a horse on it now: a site with
    # no horses (a name kept for later) is not counted.
    # Two yards can each have a site of the same name: a site is its yard and its name.
    sites = len({(place.organisation_id, place.site) for place in Location.objects.active().with_occupancy()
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


def _cached(key, counting, where):
    """(number, words) for each number above 0, counted once an hour; [] when the database cannot answer."""
    stats = cache.get(key)
    if stats is None:
        try:
            with counting():
                counted = _count()
        except DatabaseError:
            logger.exception('%s: the live numbers could not be counted.', where)
            return []
        stats = [(number, words if number != 1 else one) for number, words, one in counted if number]
        cache.set(key, stats, CACHE_SECONDS)
    return stats


def live_stats():
    """The numbers for Home: every yard on EquiTab together, not one yard.

    The counts are totals only: no yard's name or data is shown.
    """
    # On Home a site is called a yard (your request of 18 December 2026).
    yards = {'sites': 'yards', 'site': 'yard'}
    return [(number, yards.get(words, words)) for number, words in _cached(LIVE_CACHE_KEY, all_organisations, 'Home')]


def about_stats():
    """(number, words) for each live number above 0, or [] when the database cannot answer.

    A 0 does not show that EquiTab is in use, so a number is shown only when it is above 0.
    Always our own yard, whoever opens the page: the cache is shared, so the
    yard of one visitor must not be shown to the next.
    """
    return _cached(CACHE_KEY, lambda: organisation_context(DEFAULT_ORGANISATION_ID), 'About page')
