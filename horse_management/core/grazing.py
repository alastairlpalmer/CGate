"""Grazing days per field, and how each grass mix does.

A field is grazed on a day when any animal is on it: a horse that lives
there (Placement), a stabled horse turned out there by day (Turnout), or a
group of cattle or sheep (LivestockGrazing). Barns are not grazed.

Animal-days count each animal for each day: 10 sheep for 3 days are 30
sheep-days. To compare fields that carry different kinds of animal, the
animal-days are also given in livestock units (LU), with the UK rates:
a horse or a cow 1.0, a sheep 0.15 (Countryside Stewardship, Annex 6C).

The grazing of each day is put against the grass mix that was in the
field on that day (FieldSowing), so a field that was re-seeded with a new
mix counts for each mix in turn. Only days that have happened count.
"""

from collections import defaultdict
from datetime import timedelta

from django.db.models import Q
from django.utils import timezone

from .boundary_import import area_hectares
from .models import FieldSowing, LivestockGrazing, Location, Placement, Turnout

HORSE = 'horse'
CATTLE = LivestockGrazing.Kind.CATTLE.value
SHEEP = LivestockGrazing.Kind.SHEEP.value
SPECIES = (HORSE, CATTLE, SHEEP)

LIVESTOCK_UNITS = {HORSE: 1.0, CATTLE: 1.0, SHEEP: 0.15}


def _clip(start, end, w_start, w_end):
    """The part of [start, end] inside the window, or None. An open end
    runs to the end of the window."""
    s = max(start, w_start)
    e = min(end or w_end, w_end)
    return (s, e) if s <= e else None


def _overlapping(qs, w_start, w_end):
    return qs.filter(start_date__lte=w_end).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=w_start)
    )


def grazing_spans(location_ids, w_start, w_end):
    """{location_id: [(start, end, species, head)]} inside the window."""
    spans = {pk: [] for pk in location_ids}
    if not spans:
        return spans
    rows = []
    for p in _overlapping(Placement.objects.filter(location_id__in=spans), w_start, w_end).values_list(
            'location_id', 'start_date', 'end_date'):
        rows.append((*p, HORSE, 1))
    for t in _overlapping(Turnout.objects.filter(location_id__in=spans), w_start, w_end).values_list(
            'location_id', 'start_date', 'end_date'):
        rows.append((*t, HORSE, 1))
    for g in _overlapping(LivestockGrazing.objects.filter(location_id__in=spans), w_start, w_end).values_list(
            'location_id', 'start_date', 'end_date', 'kind', 'head_count'):
        rows.append(g)
    for loc_id, start, end, species, head in rows:
        clipped = _clip(start, end, w_start, w_end)
        if clipped:
            spans[loc_id].append((*clipped, species, head))
    return spans


def tally(spans, seg_start, seg_end):
    """Grazing totals for the spans inside [seg_start, seg_end]."""
    result = {'days_grazed': 0, 'lu_days': 0.0, **{f'{s}_days': 0 for s in SPECIES}}
    if seg_start > seg_end:
        return result
    pieces = []
    for start, end, species, head in spans:
        clipped = _clip(start, end, seg_start, seg_end)
        if not clipped:
            continue
        pieces.append(clipped)
        days = (clipped[1] - clipped[0]).days + 1
        result[f'{species}_days'] += days * head
        result['lu_days'] += days * head * LIVESTOCK_UNITS[species]
    # Days with any animal on: the length of the union of the pieces.
    last_end = None
    for start, end in sorted(pieces):
        if last_end is not None and start <= last_end:
            if end > last_end:
                result['days_grazed'] += (end - last_end).days
                last_end = end
            continue
        result['days_grazed'] += (end - start).days + 1
        last_end = end
    result['lu_days'] = round(result['lu_days'], 1)
    return result


def sowing_segments(sowings, w_start, w_end):
    """[(sowing or None, start, end)] covering the window.

    ``sowings`` is one field's sowings, oldest first. Each covers the days
    from its sowing to the day before the next one. Days before the first
    sowing have no mix (None).
    """
    segments = []
    cursor = w_start
    for i, sowing in enumerate(sowings):
        nxt = sowings[i + 1].sown_on if i + 1 < len(sowings) else None
        seg_end = min((nxt - timedelta(days=1)) if nxt else w_end, w_end)
        seg_start = max(sowing.sown_on, w_start)
        if seg_start > cursor and cursor <= w_end:
            segments.append((None, cursor, min(seg_start - timedelta(days=1), w_end)))
        if seg_start <= seg_end:
            segments.append((sowing, seg_start, seg_end))
        cursor = max(cursor, seg_end + timedelta(days=1))
    if cursor <= w_end:
        segments.append((None, cursor, w_end))
    return segments


def grazing_fields():
    """The active fields of the yard: every location that is not a barn."""
    return Location.objects.active().exclude(
        location_type=Location.LocationType.BARN,
    ).order_by('site', 'name')


def _days(start, end):
    return (end - start).days + 1


def grazing_report(window, locations=None, today=None):
    """Rows for each field and for each grass mix, over the window.

    ``window`` is a dict with ``start`` and ``end`` dates
    (core.views.locations.resolve_usage_window). Returns
    ``{'fields': [...], 'mixes': [...], 'reseed': [...], 'start', 'end'}``.
    """
    today = today or timezone.localdate()
    w_start, w_end = window['start'], min(window['end'], today)
    locations = list(grazing_fields() if locations is None else locations)
    ids = [loc.pk for loc in locations]
    spans = grazing_spans(ids, w_start, w_end) if w_start <= w_end else {pk: [] for pk in ids}
    sowings = defaultdict(list)
    for sowing in FieldSowing.objects.filter(location_id__in=ids).select_related('grass_mix').order_by(
            'sown_on', 'id'):
        sowings[sowing.location_id].append(sowing)

    fields, reseed = [], []
    mixes = {}
    for loc in locations:
        hectares = area_hectares(loc.boundary) if loc.boundary else None
        current = sowings[loc.pk][-1] if sowings[loc.pk] else None
        totals = tally(spans[loc.pk], w_start, w_end)
        row = {
            'location': loc,
            'hectares': hectares,
            'sowing': current,
            'age_years': current.age_years(today) if current else None,
            'reseed_due': current.reseed_due if current else None,
            'reseed_status': current.reseed_status(today) if current else None,
            **totals,
            'lu_days_per_ha': round(totals['lu_days'] / hectares, 1) if hectares else None,
        }
        fields.append(row)
        if current and row['reseed_status'] != 'ok':
            reseed.append(row)
        if w_start > w_end:
            continue
        for sowing, seg_start, seg_end in sowing_segments(sowings[loc.pk], w_start, w_end):
            if sowing is None:
                continue
            mix = sowing.grass_mix
            agg = mixes.setdefault(mix.pk, {
                'mix': mix, 'field_ids': set(), 'field_days': 0, 'days_grazed': 0,
                'lu_days': 0.0, 'lu_days_on_area': 0.0, 'hectare_share': 0.0,
                **{f'{s}_days': 0 for s in SPECIES},
            })
            seg = tally(spans[loc.pk], seg_start, seg_end)
            agg['field_ids'].add(loc.pk)
            agg['field_days'] += _days(seg_start, seg_end)
            agg['days_grazed'] += seg['days_grazed']
            agg['lu_days'] += seg['lu_days']
            for s in SPECIES:
                agg[f'{s}_days'] += seg[f'{s}_days']
            if hectares:
                agg['lu_days_on_area'] += seg['lu_days']
                # A field under this mix for half the window counts half its area.
                agg['hectare_share'] += hectares * _days(seg_start, seg_end) / _days(w_start, w_end)

    mix_rows = []
    for agg in mixes.values():
        mix_rows.append({
            'mix': agg['mix'],
            'fields': len(agg['field_ids']),
            'days_grazed': agg['days_grazed'],
            'field_days': agg['field_days'],
            'pct_grazed': round(agg['days_grazed'] / agg['field_days'] * 100) if agg['field_days'] else 0,
            'avg_days_grazed': round(agg['days_grazed'] / len(agg['field_ids']), 1),
            'lu_days': round(agg['lu_days'], 1),
            'lu_days_per_ha': (
                round(agg['lu_days_on_area'] / agg['hectare_share'], 1) if agg['hectare_share'] else None
            ),
            **{f'{s}_days': agg[f'{s}_days'] for s in SPECIES},
        })
    # The best mix first: the most livestock-unit days for each hectare
    # where the areas are known, else the most days grazed per field.
    mix_rows.sort(key=lambda r: (
        r['lu_days_per_ha'] is not None, r['lu_days_per_ha'] or 0, r['avg_days_grazed'],
    ), reverse=True)
    reseed.sort(key=lambda r: r['reseed_due'])
    return {'fields': fields, 'mixes': mix_rows, 'reseed': reseed, 'start': w_start, 'end': w_end}


def field_grazing(location, window, today=None):
    """One field's row of ``grazing_report``."""
    return grazing_report(window, locations=[location], today=today)['fields'][0]
