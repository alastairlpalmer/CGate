"""The Usage tab of the Locations page, for one site.

Pure: it takes what the view already fetched and returns what the
template shows, so the arithmetic is tested without a request.

What it answers, top to bottom (docs/LOCATIONS_PAGE_UI_PLAN.md 2.6):
  - now: which ground is ready, recovering, grazing, and how much of the
    period's grazing days were rest
  - the rest strip: every location's days of rest, longest first
  - one row per location: its state now, a timeline of the period, and the
    days grazed and rested
"""

from __future__ import annotations

from datetime import date, timedelta

# Land uses that put horses on the ground. Rest is measured against these:
# hay and arable are neither grazing nor rest.
GRAZING_USAGES = ('horses', 'mixed', 'turnout')
RESTED_USAGE = 'rested'

# How many names a "now" fact lists before it says "and N more".
FACT_NAMES = 3


def _pct(part, whole):
    return round(part * 100 / whole, 2) if whole else 0


# A month's label this near the right end would sit on "Today".
TICK_LABEL_MAX_LEFT = 88
# Past this many months, a phone labels only the quarters.
TICKS_ALL_LABELLED = 6


def month_ticks(start, until):
    """The first of each month inside the window, placed on the track.

    The window's own first day gets no tick: the track's left edge already
    marks it. Labels are three letters; January also carries its year, so
    a window that crosses a new year says so. Each tick says whether its
    label shows (``labelled``: not crowding "Today" at the right end) and
    whether a phone shows it too (``minor`` is False for a quarter, or
    for every month of a short window).
    """
    span = (until - start).days + 1
    if span <= 0:
        return []
    ticks = []
    month = date(start.year, start.month, 1)
    while True:
        # The first day of the next month.
        month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
        if month > until:
            break
        label = month.strftime('%b')
        if month.month == 1:
            label = f'{label} {month.year}'
        left = _pct((month - start).days, span)
        ticks.append({
            'label': label,
            'left': left,
            'month': month.month,
            'labelled': left <= TICK_LABEL_MAX_LEFT,
        })
    many = len(ticks) > TICKS_ALL_LABELLED
    for tick in ticks:
        month_no = tick.pop('month')
        tick['minor'] = many and month_no not in (1, 4, 7, 10)
    return ticks


def timeline(segments, start, until, colours):
    """Usage segments as bands on a track from ``start`` to ``until``.

    ``segments`` are ``_tally_usage``'s: ISO dates already clipped to the
    window. A day with no record has no band, so the gap shows.
    """
    span = (until - start).days + 1
    bands = []
    for seg in segments:
        seg_start = date.fromisoformat(seg['start'])
        seg_end = date.fromisoformat(seg['end'])
        if seg_end < start or seg_start > until:
            continue
        seg_start = max(seg_start, start)
        seg_end = min(seg_end, until)
        days = (seg_end - seg_start).days + 1
        bands.append({
            'usage': seg['usage'],
            'label': seg['label'],
            'colour': colours.get(seg['usage'], '#6A8990'),
            'days': days,
            'start': seg_start,
            'end': seg_end,
            'left': _pct((seg_start - start).days, span),
            'width': _pct(days, span),
        })
    return bands


def _names(locations):
    names = [loc['name'] for loc in locations[:FACT_NAMES]]
    more = len(locations) - len(names)
    text = ', '.join(names)
    return f'{text} and {more} more' if more > 0 else text


def now_facts(ground, *, ready_days):
    """The four facts at the top of the tab, from the board's payload."""
    ready = sorted(
        (loc for loc in ground if loc['rest_state'] == 'rested'),
        key=lambda loc: (-(loc['rest_days'] or 0), loc['name']),
    )
    recovering = sorted(
        (loc for loc in ground if loc['rest_state'] == 'recovering'),
        key=lambda loc: (-(loc['rest_days'] or 0), loc['name']),
    )
    grazing = [loc for loc in ground if loc['rest_state'] in ('grazing', 'over')]
    over = [loc for loc in grazing if loc['rest_state'] == 'over']
    with_room = [loc for loc in grazing if loc['capacity']]

    next_ready = None
    if recovering:
        soonest = recovering[0]
        next_ready = {
            'name': soonest['name'],
            'days': max(1, ready_days - (soonest['rest_days'] or 0)),
        }
    return {
        'ready': {'count': len(ready), 'names': _names(ready)},
        'recovering': {'count': len(recovering), 'next': next_ready},
        'grazing': {
            'count': len(grazing),
            'horses': sum(loc['count'] for loc in grazing),
            'spaces': sum(loc['capacity'] for loc in with_room),
            'has_spaces': bool(with_room),
            'over': len(over),
        },
    }


def rest_strip(ground, *, bar_height, board_url, detail_url):
    """The rest strip that was in the rail: one bar per location, longest
    rested first, and the line that says what it adds up to."""
    order = sorted(ground, key=lambda loc: (-(loc['rest_days'] or 0), loc['name']))
    bars = []
    for loc in order:
        bars.append({
            'pk': loc['pk'],
            'name': loc['name'],
            'colour': loc['rest_colour'],
            'height': bar_height(loc['rest_days']),
            'rest_label': loc['rest_label'],
            'rest_days': loc['rest_days'],
            'url': board_url(loc) if board_url else detail_url(loc),
        })
    counts = {state: 0 for state in ('rested', 'recovering', 'over')}
    for loc in ground:
        if loc['rest_state'] in counts:
            counts[loc['rest_state']] += 1
    parts = []
    if counts['rested']:
        parts.append(f"{counts['rested']} ready")
    if counts['recovering']:
        parts.append(f"{counts['recovering']} recovering")
    if counts['over']:
        parts.append(f"{counts['over']} over")
    return {'bars': bars, 'summary': ' · '.join(parts)}


def usage_rows(ground, usage_by_location, *, start, until, today, colours):
    """One row per location: the state now, the timeline, and the totals."""
    rows = []
    for loc in ground:
        totals, segments = usage_by_location.get(loc['pk'], ({}, []))
        grazed = sum(totals.get(usage, 0) for usage in GRAZING_USAGES)
        rested = totals.get(RESTED_USAGE, 0)
        other = sum(totals.values()) - grazed - rested
        since = date.fromisoformat(loc['usage_since']) if loc.get('usage_since') else None
        bands = timeline(segments, start, until, colours)
        rows.append({
            'pk': loc['pk'],
            'name': loc['name'],
            'state': loc['rest_state'],
            'state_label': loc['rest_label'] or loc['usage_label'],
            'state_colour': loc['rest_colour'],
            # Days in the land use it has now: "Grazing 60 days" says as
            # much as "Rested 14 days" does.
            'state_days': (today - since).days if since else None,
            'count': loc['count'],
            'capacity': loc['capacity'],
            'holds_horses': loc['holds_horses'],
            'area_ha': loc.get('area_ha'),
            'bands': bands,
            # What the band says, for a screen reader.
            'track_text': ', then '.join(
                f"{band['label']} {band['days']} day{'s' if band['days'] != 1 else ''}"
                for band in bands
            ),
            'grazed': grazed,
            'rested': rested,
            'other': other,
            'tracked': grazed + rested + other,
            'rest_share': round(rested * 100 / (grazed + rested)) if grazed + rested else None,
        })
    return rows


def build(payload, usage_by_location, *, window, today, colours,
          ready_days, bar_height, board_url, detail_url):
    """Everything the Usage tab shows for one site.

    ``payload`` is ``board.map_locations(site)``; a barn has no land use,
    so it is left out. ``usage_by_location`` is
    ``usage_days_for_locations`` for the window. ``board_url`` is None
    when the map is off: a bar then opens the location's own page.
    """
    ground = [loc for loc in payload['locations'] if not loc['is_barn']]
    start, until = window['start'], window['until']
    rows = usage_rows(
        ground, usage_by_location,
        start=start, until=until, today=today, colours=colours,
    )
    grazed = sum(row['grazed'] for row in rows)
    rested = sum(row['rested'] for row in rows)
    facts = now_facts(ground, ready_days=ready_days)
    facts['rest_share'] = {
        'pct': round(rested * 100 / (grazed + rested)) if grazed + rested else None,
        'rested': rested,
        'days': grazed + rested,
    }
    used = []
    for row in rows:
        for band in row['bands']:
            if band['usage'] not in used:
                used.append(band['usage'])
    return {
        'site': payload['site'],
        'facts': facts,
        # The land uses that appear, so the legend lists only those.
        'used': used,
        'ends_today': until == today,
        'strip': rest_strip(
            ground, bar_height=bar_height,
            board_url=board_url, detail_url=detail_url,
        ),
        'rows': rows,
        'ticks': month_ticks(start, until),
        'has_days': until >= start,
    }
