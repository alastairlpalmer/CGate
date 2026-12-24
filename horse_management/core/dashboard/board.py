"""Sites and their locations at a glance: occupancy, land use and rest."""

from __future__ import annotations

from django.db.models import Count, Q
from django.utils import timezone


def sites_overview(*, site='', today=None, flagged=frozenset()):
    """One band per site, one tile per active location.

    ``flagged`` is a set of ``(site, location name)`` pairs that have an
    attention item; their tiles get a marker. It may also be a dict from
    those pairs to the reasons (short lines such as "Bella: vaccination"),
    which the tile carries as ``flag_reasons`` so the board can say why
    (UX plan D4). Two queries regardless of the number of locations.
    """
    from ..models import Location, LocationUsagePeriod

    today = today or timezone.localdate()

    locations = Location.objects.active().with_occupancy().order_by('site', 'name')
    if site:
        locations = locations.filter(site=site)
    locations = list(locations)

    open_periods = {
        period.location_id: period
        for period in LocationUsagePeriod.objects.filter(
            end_date__isnull=True,
            location_id__in=[loc.pk for loc in locations],
        )
    }

    # How many of each barn's horses have a stable, for its tile.
    from django.conf import settings
    in_stables = {}
    if settings.BARNS_ENABLED and any(loc.is_barn for loc in locations):
        from ..models import StableStay
        in_stables = dict(
            StableStay.objects.filter(
                end_date__isnull=True, horse__is_active=True,
                stable__location_id__in=[loc.pk for loc in locations if loc.is_barn],
            ).values('stable__location_id').annotate(n=Count('horse', distinct=True))
            .values_list('stable__location_id', 'n')
        )

    sites = {}
    for loc in locations:
        period = open_periods.get(loc.pk)
        # What stands on it: the horses that live here, and the stabled
        # horses that go out here by day. The tile and its ring show both;
        # the site's total (below) counts residents only, because a
        # turnout horse is already counted in its barn.
        using = loc.horse_count + loc.turnout_count
        # Horses win over the land use. A location can say "Rested" or
        # "Hay" with horses on it: a move dated on or before the day that
        # land use began does not change it (LocationUsageService). It
        # then had no ring here, and a busy map hid its badge.
        holds_horses = using > 0 or loc.usage in Location.HORSE_USAGES
        rest_days = None
        if loc.usage == Location.Usage.RESTED and period is not None and not using:
            rest_days = max(0, (today - period.start_date).days)
        capacity = loc.capacity if holds_horses else None
        availability = (capacity - using) if capacity is not None else None
        pct = 0
        if capacity:
            pct = min(100, round(using * 100 / capacity))
        tile = {
            'location': loc,
            'count': using,
            'residents': loc.horse_count,
            'turnout': loc.turnout_count,
            'capacity': capacity,
            'availability': availability,
            'pct': pct,
            'usage': loc.usage,
            'usage_label': loc.get_usage_display(),
            'holds_horses': holds_horses,
            'is_barn': loc.is_barn,
            # A barn's tile says how its horses are housed.
            'in_stables': in_stables.get(loc.pk, 0),
            'no_stable': max(loc.horse_count - in_stables.get(loc.pk, 0), 0),
            'rest_days': rest_days,
            'rest_since': period.start_date if rest_days is not None else None,
            # When the land use it has now began, whatever it is.
            'usage_since': period.start_date if period is not None else None,
            'flagged': (loc.site, loc.name) in flagged,
            'flag_reasons': list(flagged.get((loc.site, loc.name), [])) if isinstance(flagged, dict) else [],
        }
        band = sites.setdefault(loc.site, {
            'name': loc.site,
            'tiles': [],
            'horses': 0,
            'capacity': 0,
            'has_capacity': False,
            'resting': 0,
            'flagged': 0,
        })
        band['tiles'].append(tile)
        band['horses'] += loc.horse_count
        # Ground used only for day turnout adds no capacity to the site:
        # the horses on it have their place in the barn.
        if capacity is not None and loc.usage in Location.RESIDENT_USAGES:
            band['capacity'] += capacity
            band['has_capacity'] = True
        if loc.usage == Location.Usage.RESTED and not using:
            band['resting'] += 1
        if tile['flagged']:
            band['flagged'] += 1

    return list(sites.values())


# Colour encodes capacity and nothing else — the three states of
# templates/horses/_capacity_ring.html, with the ring's default for a
# location that has no capacity to fill.
MAP_COLOURS = {
    'over': '#C0392B',
    'near': '#1C4A4A',
    'ok': '#6E9A8B',
    None: '#6E9A8B',
}

# A location with a point but no boundary draws as a circle scaled by
# capacity, clamped so a two-horse pen stays tappable and a forty-horse
# field does not swamp the view. Metres, so it scales with the map.
CIRCLE_MIN_M, CIRCLE_MAX_M, CIRCLE_PER_HORSE_M, CIRCLE_DEFAULT_M = 18, 70, 2.5, 25
# A barn is a building, not ground: twenty stables are not a 68 m circle.
BARN_CIRCLE_M = 15


def capacity_state(capacity, availability):
    """``over`` / ``near`` / ``ok`` per the ring partial, or None with no capacity."""
    if not capacity or availability is None:
        return None
    if availability <= 0:
        return 'over'
    if availability <= 2:
        return 'near'
    return 'ok'


# ── Rest and rotation, for the phone map ──────────────────────────────
# The desktop map colours by capacity alone (MAP_COLOURS). In the field
# the question is the rotation: which ground is carrying horses, which is
# over its limit, and which has rested long enough to take them back. A
# fortnight is the point most yards call a field ready again.
REST_READY_DAYS = 14

REST_STATES = {
    'over': ('Over capacity', '#C0392B'),
    'grazing': ('Grazing', '#4F6F64'),
    'rested': ('Rested', '#8B968F'),
    'recovering': ('Recovering', '#A08343'),
    'empty': ('Empty', '#B4D0C5'),
    'other': ('', '#6E9A8B'),
    # A barn with horses in it. The colour of ``grazing`` — it is the same
    # fact, somewhere carrying horses — but never the word: nothing grazes
    # in a stable.
    'housed': ('In use', '#4F6F64'),
}


def rest_state(*, count, capacity, holds_horses, rest_days, is_barn=False):
    """Where one location sits in the rotation.

    ``other`` is ground that is not grazing at all — hay, arable — and it
    carries no label of its own here: the tile prints the land use, which
    says more than a second word for "not horses" would.

    A barn is outside the rotation altogether: it is over, in use or
    empty, and never rested or recovering.
    """
    if capacity and count > capacity:
        return 'over'
    if is_barn:
        return 'housed' if count > 0 else 'empty'
    if count > 0:
        return 'grazing'
    if rest_days is not None:
        return 'rested' if rest_days >= REST_READY_DAYS else 'recovering'
    return 'empty' if holds_horses else 'other'


def circle_radius_m(capacity, is_barn=False):
    if is_barn:
        return BARN_CIRCLE_M
    if not capacity:
        return CIRCLE_DEFAULT_M
    return int(max(CIRCLE_MIN_M, min(CIRCLE_MAX_M, CIRCLE_MIN_M + capacity * CIRCLE_PER_HORSE_M)))


def map_locations(site):
    """The Yard board's tiles for one site, shaped for the map.

    The **only** place map data is built: it reuses ``sites_overview`` so
    the counts, capacities and land-use rules are the board's, and adds
    per tile the point, the boundary, a server-computed ``anchor`` for the
    badge (``representative_point`` inside a polygon — never the
    centroid, which can fall outside a concave field — or the circle's
    centre), the render ``kind`` and the capacity colour. A location with
    no point is included with ``kind`` None so the page can count it, but
    the map draws nothing for it.
    """
    bands = sites_overview(site=site)
    band = bands[0] if bands else {'name': site, 'tiles': [], 'horses': 0}
    return _shape_band(band)


def map_locations_by_site():
    """``{site: map_locations(site)}`` for every site, from one board query."""
    return {band['name']: _shape_band(band) for band in sites_overview()}


ALL_SITES = '_all'


def all_sites_payload(bands, keys):
    """The payloads of the sites in ``keys`` as one, for All sites on the
    Locations page (docs/LOCATIONS_FILTERS_PLAN.md 4). ``bands`` is
    ``map_locations_by_site()``, so this costs no query. Each location
    keeps its ``site``; the payload's own site is ``ALL_SITES``.

    ``sites`` lists each site in order with its counts, for the rail's
    site parts and the map's first view.
    """
    from django.urls import reverse

    parts = [bands[key] for key in keys]
    return {
        'urls': {'list': reverse('location_list')},
        'site': ALL_SITES,
        'horses': sum(part['horses'] for part in parts),
        'total': sum(part['total'] for part in parts),
        'located': sum(part['located'] for part in parts),
        'unlocated': sum(part['unlocated'] for part in parts),
        'locations': [loc for part in parts for loc in part['locations']],
        'sites': [
            {
                'name': part['site'],
                'horses': part['horses'],
                'total': part['total'],
                'located': part['located'],
            }
            for part in parts
        ],
    }


def _shape_band(band):
    from django.urls import reverse
    from ..boundary_import import anchor_for, area_hectares, display_geometry

    locations = []
    located = 0
    for tile in band['tiles']:
        loc = tile['location']
        kind = anchor = None
        if loc.boundary:
            anchor = anchor_for(loc.boundary)
            if anchor is not None:
                kind = 'polygon'
        if kind is None and loc.has_coordinates:
            kind = 'circle'
            anchor = (float(loc.latitude), float(loc.longitude))
        if kind:
            located += 1
        state = capacity_state(tile['capacity'], tile['availability'])
        rest = rest_state(
            count=tile['count'], capacity=tile['capacity'],
            holds_horses=tile['holds_horses'], rest_days=tile['rest_days'],
            is_barn=tile['is_barn'],
        )
        locations.append({
            'pk': loc.pk,
            'name': loc.name,
            'site': loc.site,
            'count': tile['count'],
            'capacity': tile['capacity'],
            'availability': tile['availability'],
            'usage': tile['usage'],
            'usage_label': tile['usage_label'],
            'holds_horses': tile['holds_horses'],
            # Not "kind": that key is how the shape is drawn (below).
            'is_barn': tile['is_barn'],
            'rest_days': tile['rest_days'],
            # The Usage tab's "Grazing 60 days". ISO text: the payload
            # goes to the page as JSON.
            'usage_since': (
                tile['usage_since'].isoformat() if tile['usage_since'] else None
            ),
            'lat': float(loc.latitude) if loc.latitude is not None else None,
            'lng': float(loc.longitude) if loc.longitude is not None else None,
            'boundary': (
                display_geometry(loc.boundary, key=(loc.pk, loc.boundary_updated_at))
                if kind == 'polygon' else None
            ),
            'anchor': list(anchor) if anchor else None,
            'area_ha': (
                area_hectares(loc.boundary, key=(loc.pk, loc.boundary_updated_at))
                if kind == 'polygon' else None
            ),
            'kind': kind,
            'state': state,
            'colour': MAP_COLOURS[state],
            'rest_state': rest,
            # Ground carrying only day turnout is in use, but nothing
            # lives on it: say which.
            'rest_label': (
                'Turnout' if rest == 'grazing' and tile['usage'] == 'turnout'
                else REST_STATES[rest][0] or tile['usage_label']
            ),
            'residents': tile['residents'],
            'turnout': tile['turnout'],
            'rest_colour': REST_STATES[rest][1],
            'radius_m': circle_radius_m(tile['capacity'], tile['is_barn']) if kind == 'circle' else None,
            'urls': {
                'detail': reverse('location_detail', kwargs={'pk': loc.pk}),
            },
        })
    return {
        'urls': {'list': reverse('location_list')},
        'site': band['name'],
        'horses': band['horses'],
        'total': len(locations),
        'located': located,
        'unlocated': len(locations) - located,
        'locations': locations,
    }


def on_a_phone(request):
    """True for a phone's browser. Browsers on phones put ``Mobi`` in the
    User-Agent header; tablets and computers do not."""
    return 'Mobi' in (request.headers.get('User-Agent') or '')


def default_map_site(names, request=None):
    """The yard's default map site (``DEFAULT_MAP_SITE``) when it is one of
    ``names``, else ''. Matched without regard to capitals, and returned as
    the site is spelt in ``names``. Callers ask only when the person has
    not chosen a site themselves.

    With ``request``, for a computer only: a page the server lays out
    cannot know where a phone is, and someone on a phone is usually
    standing on the yard, so the phone keeps the first mapped site as
    before. Without it (the Near you card), for any device: the browser
    tries GPS first, so the default is only reached by someone who is not
    on or near a site, miles away included.
    """
    from django.conf import settings
    wanted = (getattr(settings, 'DEFAULT_MAP_SITE', '') or '').strip().lower()
    if not wanted or (request is not None and on_a_phone(request)):
        return ''
    for name in names:
        if name.lower() == wanted:
            return name
    return ''


def site_names():
    """Distinct site names with an active location, for the site switch."""
    from ..models import Location
    return list(
        Location.objects.active().exclude(site='')
        .order_by('site').values_list('site', flat=True).distinct()
    )
