"""
Location views — CRUD, detail tabs, arrival/departure logging.
"""

import calendar
import json
from datetime import date, timedelta
from itertools import groupby

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, Min, OuterRef, Prefetch, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from ..forms import (
    AddStablesForm, ArrivalForm, BarnForm, ConvertToBarnForm, LocationForm,
    LocationMoveForm, LocationUsageForm, SiteSettingsForm, StableForm, StableGapForm,
    can_add_owners, name_list, save_new_owners,
)
from .. import site_choice
from ..boundary_import import area_hectares
from ..geo import coords_from_link, site_distance_warning
from ._next import safe_next
from ._popup import PopupFormMixin, is_popup_request, popup_saved_response
from ._undo import group_move_undo_url, read_group_move_token, undo_tag
from ..permissions import (
    LEVEL_FULL, LEVEL_VIEW, FeatureAccessMixin, SettingsReturnMixin, feature_required,
    has_feature_access,
)
from ..models import PRIMARY_SHARE_ORDER, Horse, Location, LocationUsagePeriod, Placement, SiteSettings, Stable

# Chart/legend colour per usage type — reuses the established design palette.
USAGE_COLORS = {
    Location.Usage.HORSES: '#1C4A4A',   # brim (primary)
    Location.Usage.MIXED: '#A0522D',    # saddle
    Location.Usage.RESTED: '#6E9A8B',   # sage (brim tint)
    Location.Usage.HAY: '#2E86AB',      # info-blue
    Location.Usage.ARABLE: '#92400E',   # amber-800
    Location.Usage.TURNOUT: '#3F7A4F',  # meadow
    Location.Usage.OTHER: '#D3E4DD',    # sage-200
}


def _tally_usage(periods, period_start, period_end):
    """Turn already-fetched usage periods into totals and timeline segments.

    Split out from the query so one location and many locations share the
    same arithmetic — see ``usage_days_for_locations``.
    """
    totals = {choice.value: 0 for choice in Location.Usage}
    segments = []
    # Count only days that have happened. An open period has no end date,
    # and until December 2026 it counted every day to the end of the
    # window: the year view said a field had been "hay" for 86 days when
    # it had been hay for 61, and the rest of the year had not come yet.
    period_end = min(period_end, timezone.localdate())
    if period_start > period_end:
        return totals, segments
    for p in periods:
        days = p.get_days_in_period(period_start, period_end)
        if days <= 0:
            continue
        totals[p.usage] = totals.get(p.usage, 0) + days
        eff_start, eff_end = p.get_effective_dates_in_period(period_start, period_end)
        segments.append({
            'usage': p.usage,
            'label': p.get_usage_display(),
            'start': eff_start.isoformat(),
            'end': eff_end.isoformat(),
            'days': days,
            'source': p.source,
        })
    return totals, segments


def _overlapping_usage_periods(period_start, period_end):
    """Every usage period that overlaps the window, oldest first."""
    return LocationUsagePeriod.objects.filter(
        start_date__lte=period_end,
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=period_start)
    ).order_by('start_date')


def usage_days_for_locations(location_ids, period_start, period_end):
    """Usage day-counts for many locations in ONE query.

    ``usage_days_for_period`` costs a query per location, which is fine on
    a tab you open now and then and not fine on a page you land on all
    day. Returns ``{location_id: (totals, segments)}``, with an entry for
    every id asked for even when it has no recorded periods.
    """
    location_ids = list(location_ids)
    by_location = {pk: [] for pk in location_ids}
    if location_ids:
        for period in _overlapping_usage_periods(
            period_start, period_end
        ).filter(location_id__in=location_ids):
            by_location[period.location_id].append(period)
    return {
        pk: _tally_usage(periods, period_start, period_end)
        for pk, periods in by_location.items()
    }


def usage_days_for_period(location, period_start, period_end):
    """Compute usage day-counts and timeline segments for a location in a period.

    Returns (totals, segments) where ``totals`` maps each usage value to its
    inclusive day count within the period, and ``segments`` is a date-ordered
    list of dicts (usage, label, start, end, days) for the timeline view.
    """
    periods = location.usage_periods.filter(
        start_date__lte=period_end,
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=period_start)
    ).order_by('start_date')
    return _tally_usage(periods, period_start, period_end)


def usage_days_for_year(location, year):
    """Backwards-compatible wrapper computing usage for a whole calendar year."""
    return usage_days_for_period(location, date(year, 1, 1), date(year, 12, 31))


def _months_ago(d, n):
    """Return the date ``n`` whole months before ``d`` (clamping the day).

    Dependency-free month arithmetic (avoids requiring python-dateutil).
    """
    month_index = (d.year * 12 + (d.month - 1)) - n
    year, month = divmod(month_index, 12)
    month += 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(d.day, last_day))


def _usage_year_choices(earliest_year):
    """Year selector range from the earliest recorded period to this year."""
    this_year = timezone.localdate().year
    if not earliest_year or earliest_year > this_year:
        earliest_year = this_year
    return list(range(this_year, earliest_year - 1, -1))


def resolve_usage_window(request, default='year', params=None):
    """Resolve the selected Usage analytics window from query params.

    Returns a dict: range ('3mo'|'6mo'|'year'), year, start, end (dates),
    label, days (inclusive day count), is_year, and what has happened of
    it so far (see ``_with_days_so_far``).

    ``params`` stands in for ``request.GET``: the Locations page passes
    the URL with the person's last choice filled in.

    ``default`` picks the window when the URL says nothing. The Locations
    analytics tab opens on the calendar year; the horse list opens on the
    last 3 months, which is what answers "has this location had a rest".
    """
    today = timezone.localdate()
    params = request.GET if params is None else params
    range_key = params.get('range', default)
    if range_key not in ('3mo', '6mo', 'year'):
        range_key = default if default in ('3mo', '6mo', 'year') else 'year'

    if range_key in ('3mo', '6mo'):
        months = 3 if range_key == '3mo' else 6
        end = today
        start = _months_ago(today, months) + timedelta(days=1)
        label = f"last {months} months"
        return _with_days_so_far({
            'range': range_key, 'year': today.year,
            'start': start, 'end': end, 'label': label,
            'days': (end - start).days + 1, 'is_year': False,
        }, today)

    try:
        year = int(params.get('year', today.year))
        # date() raises for years outside 1..9999 (?year=0 was a 500).
        start, end = date(year, 1, 1), date(year, 12, 31)
    except (TypeError, ValueError):
        year = today.year
        start, end = date(year, 1, 1), date(year, 12, 31)
    return _with_days_so_far({
        'range': 'year', 'year': year,
        # "year 2026", not "2026": the pages say "for the …" and "over the …".
        'start': start, 'end': end, 'label': f'year {year}',
        'days': 366 if calendar.isleap(year) else 365, 'is_year': True,
    }, today)


def _long_date(d, with_year=True):
    """"6 December 2026", without a leading zero on any platform."""
    text = f'{d.day} {d:%B}'
    return f'{text} {d.year}' if with_year else text


def _with_days_so_far(window, today):
    """Add what has happened of a window: ``until`` (its end, or today if
    that comes first), ``days_so_far`` and ``dates_label``.

    The usage helpers count no day after today, so a share of the window
    must be a share of the days so far: 61 days of hay in a year that is
    340 days old is 18%, not 17% of 365.
    """
    start = window['start']
    until = min(window['end'], today)
    window['until'] = until
    window['days_so_far'] = max(0, (until - start).days + 1)
    if until < start:
        window['dates_label'] = 'No days yet'
    elif start.year == until.year:
        window['dates_label'] = (
            f'{_long_date(start, with_year=False)} to {_long_date(until)}'
        )
    else:
        window['dates_label'] = f'{_long_date(start)} to {_long_date(until)}'
    return window


# Card-order options for the Locations tab. ``fullest`` (the default) puts
# the locations with the most horses first; ``default`` keeps the plain
# site/name order.
LOCATION_SORT_FULLEST = 'fullest'
LOCATION_SORT_DEFAULT = 'default'
LOCATION_SORTS = (LOCATION_SORT_FULLEST, LOCATION_SORT_DEFAULT)


def sort_grouped_locations(grouped):
    """Reorder ``[(site, locations, horse_count), ...]`` so full ones lead.

    Within each site the locations are ordered by horse count (most horses
    first), then name. Sites are ordered by their total horse count (most
    first), and ties keep their alphabetical site order.
    """
    result = []
    for site, locs, site_horse_count in grouped:
        locs = sorted(locs, key=lambda l: (-l.horse_count, l.name.lower()))
        result.append((site, locs, site_horse_count))
    result.sort(key=lambda g: (-g[2], (g[0] or '').lower()))
    return result


def _group_fields_first(grouped):
    """Split each site's cards into its fields and its barns.

    A site with both gets two headings, ``Fields`` then ``Barns``, the
    order of the Fields | Barns | All filter (docs/LOCATIONS_FILTERS_PLAN.md
    9, decision 3); the first card of each carries it as ``type_heading``.
    A site with only one of the two is left exactly as it was, with no
    heading, so a yard that has no barns sees no change. The order inside
    each half is the order the page already chose.

    Barn cards also get ``stable_summary`` — (stables, out of use) — from
    one query for the whole page.
    """
    from ..stables import barn_summaries

    barns = [loc for _site, locs, _n in grouped for loc in locs if loc.is_barn]
    summaries = barn_summaries(barns) if barns else {}
    result = []
    for site, locs, site_horse_count in grouped:
        for loc in locs:
            loc.type_heading = ''
            loc.stable_summary = summaries.get(loc.pk) if loc.is_barn else None
        site_barns = [loc for loc in locs if loc.is_barn]
        fields = [loc for loc in locs if not loc.is_barn]
        if site_barns and fields:
            fields[0].type_heading = 'Fields'
            site_barns[0].type_heading = 'Barns'
            locs = fields + site_barns
        result.append((site, locs, site_horse_count))
    return result


class _CardList(list):
    """One site's cards, with how many are fields and how many are barns,
    for the site's heading in Cards. Still a list, so a group unpacks and
    counts as it did."""

    def __init__(self, locations):
        super().__init__(locations)
        self.barns = sum(1 for loc in self if loc.is_barn)
        self.fields = len(self) - self.barns


CARD_HORSE_NAMES = 3


def _attach_horse_names(locations):
    """Give each location card the names of the first horses on it.

    One query for the whole page: ``horse_names`` holds up to
    CARD_HORSE_NAMES names in name order, ``more_horses`` the rest of the
    count. The card then says who is there, not only how many (UX plan G1).
    """
    names = {}
    for location_id, name in (
        Placement.objects.filter(
            location__in=[loc.pk for loc in locations],
            end_date__isnull=True,
            horse__is_active=True,
        ).order_by('horse__name').values_list('location_id', 'horse__name').distinct()
    ):
        names.setdefault(location_id, []).append(name)
    for loc in locations:
        found = names.get(loc.pk, [])
        loc.horse_names = found[:CARD_HORSE_NAMES]
        loc.more_horses = max(loc.horse_count - len(loc.horse_names), 0)


class LocationListView(FeatureAccessMixin, ListView):
    feature = 'locations'
    access_level = LEVEL_VIEW
    model = Location
    template_name = 'locations/location_list.html'
    context_object_name = 'locations'

    # Three views of one site choice (docs/LOCATIONS_FILTERS_PLAN.md 2.2).
    VIEW_MAP = 'map'
    VIEW_CARDS = 'cards'
    VIEW_USAGE = 'usage'
    VIEWS = (VIEW_MAP, VIEW_CARDS, VIEW_USAGE)

    # The site choice is a site name or one of these two values
    # (docs/LOCATIONS_FILTERS_PLAN.md 2.3). No site name starts with "_":
    # the location form keeps a site name as the person types it, and a
    # yard that did use one of these would only lose the menu item. The
    # choice is the person's one site choice, shared with the dashboard
    # (core.site_choice, docs/SECTION_DASHBOARDS_PLAN.md 0.2).
    SITE_ALL = site_choice.ALL
    SITE_NONE = site_choice.NONE

    def get(self, request, *args, **kwargs):
        # The movement log lives on the horse list now. Old links and
        # bookmarks keep working, filters and all — this page kept the tab
        # for a release while people found the new one.
        if request.GET.get('tab') == 'history':
            carried = request.GET.copy()
            carried.pop('tab', None)
            carried['tab'] = 'movements'
            return redirect(f"{reverse('horse_list')}?{carried.urlencode()}")
        # The map and Usage were tabs. They are views now, on one switch
        # with Cards. Old links and bookmarks land on the view, site,
        # period and all, rather than on a page that no longer exists.
        old_tab = request.GET.get('tab')
        if old_tab in ('map', 'usage'):
            carried = request.GET.copy()
            carried.pop('tab', None)
            carried['view'] = old_tab
            return redirect(f"{reverse('location_list')}?{carried.urlencode()}")
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        queryset = Location.objects.active().with_occupancy()
        search = self.request.GET.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | Q(site__icontains=search)
            )
        return queryset.order_by('site', 'name')

    # What the page remembers between visits (docs/LOCATIONS_PAGE_UI_PLAN.md
    # 2.4). The URL always wins and updates the saved choice; a visit with
    # no choice in the URL — the menu's "Locations" link — opens where the
    # person was. The site is the person's one site choice
    # (core.site_choice); the view and the usage period are kept for the
    # session. The open location, the sort and the filters are kept by
    # the browser tab instead (static/js/locations_board.js).
    SESSION_VIEW = 'locations.view'
    SESSION_USAGE = 'locations.usage'
    # The last single site: where the map of All sites opens
    # (docs/LOCATIONS_FILTERS_PLAN.md 4.1).
    SESSION_LAST_SITE = 'locations.last_site'

    def _default_site(self, names, mapped_names):
        """The single site to show when the person has not chosen one.

        The dashboard preference, then the yard's default map site
        (``DEFAULT_MAP_SITE``). Failing both, a site that actually has
        boundaries drawn: landing on the map page and being told there
        is no map is a poor first answer when the yard next door is mapped.
        """
        from ..models import DashboardPreference
        pref = DashboardPreference.objects.filter(user=self.request.user).first()
        if pref and pref.site in names:
            return pref.site
        from ..dashboard import board
        default = board.default_map_site(names, self.request)
        if default:
            return default
        if mapped_names:
            return mapped_names[0]
        return names[0] if names else ''

    def _chosen_site(self, choices, names, mapped_names):
        """The site choice the page opens on: a site name, SITE_ALL or
        SITE_NONE. The URL wins and is saved, then the person's saved
        choice (made here or on the dashboard), then ``_default_site``."""
        chosen = (self.request.GET.get('site') or '').strip()
        if chosen in choices:
            # save=0: a link that shows a site without choosing it (the
            # dashboard's Near you map) leaves the person's choice alone.
            if self.request.GET.get('save') != '0':
                site_choice.save(self.request.user, chosen)
        else:
            saved = site_choice.saved(self.request.user)
            chosen = saved if saved in choices else self._default_site(names, mapped_names)
        if chosen in names:
            self.request.session[self.SESSION_LAST_SITE] = chosen
        return chosen

    @property
    def location_view(self):
        """Map, Cards or Usage. The map is how the page opens where the
        feature is on; the cards are the layout this page had before it,
        kept a click away for anyone who reads a yard better as a list.
        With maps off there is no map view. The last choice is kept."""
        views = self.VIEWS if settings.LOCATION_MAPS_ENABLED else (self.VIEW_CARDS, self.VIEW_USAGE)
        value = self.request.GET.get('view')
        if value in views:
            self.request.session[self.SESSION_VIEW] = value
            return value
        saved = self.request.session.get(self.SESSION_VIEW)
        return saved if saved in views else views[0]

    def _site_choice(self):
        """``(bands, names, choices, chosen)``: every site's map payload
        from one board query, the site names, the values the site menu
        offers, and the one the page shows.

        All sites is a choice when there is more than one place to choose
        from. No site is a choice when some locations have no site and
        others have one: without it they would be on no map and in no
        Usage (docs/LOCATIONS_FILTERS_PLAN.md 1, problem 5). A yard with
        no site names at all keeps the page it had: cards only.
        """
        if not hasattr(self, '_site_choice_cache'):
            from ..dashboard import board
            bands = board.map_locations_by_site()
            names = sorted((name for name in bands if name), key=str.lower)
            mapped_names = [name for name in names if bands[name]['located']]
            choices = list(names)
            if names and '' in bands:
                choices.append(self.SITE_NONE)
            if len(choices) > 1:
                choices.insert(0, self.SITE_ALL)
            chosen = self._chosen_site(choices, names, mapped_names) if names else ''
            self._site_choice_cache = (bands, names, choices, chosen)
        return self._site_choice_cache

    def _chosen_bands(self):
        """The site keys of ``bands`` that the choice covers, in the order
        the page shows them: one site, or every site and then No site."""
        bands, names, _choices, chosen = self._site_choice()
        if chosen == self.SITE_ALL:
            return names + ([''] if '' in bands else [])
        if chosen == self.SITE_NONE:
            return ['']
        return [chosen] if chosen in bands else []

    def _site_label(self, value):
        if value == self.SITE_ALL:
            return 'All sites'
        if value == self.SITE_NONE or not value:
            return 'No site'
        return value

    def _site_rows(self):
        """The rows of the site menu: All sites, each site, No site.

        Each row counts its fields and its barns, so a person sees what a
        site holds before the switch (docs/LOCATIONS_FILTERS_PLAN.md 2.3).
        """
        bands, names, choices, chosen = self._site_choice()

        def row(value, keys):
            locations = [loc for key in keys for loc in bands[key]['locations']]
            barns = sum(1 for loc in locations if loc['is_barn'])
            return {
                'value': value,
                'name': self._site_label(value),
                'is_all': value == self.SITE_ALL,
                'is_none': value == self.SITE_NONE,
                'total': len(locations),
                'fields': len(locations) - barns,
                'barns': barns,
                'located': sum(bands[key]['located'] for key in keys),
                'horses': sum(bands[key]['horses'] for key in keys),
                'is_current': value == chosen,
            }

        rows = []
        for value in choices:
            if value == self.SITE_ALL:
                rows.append(row(value, names + ([''] if '' in bands else [])))
            elif value == self.SITE_NONE:
                rows.append(row(value, ['']))
            else:
                rows.append(row(value, [value]))
        return rows

    def _board_payload(self):
        """The map payload of the choice: one site's, or every site's in
        one (core.dashboard.board.all_sites_payload)."""
        from ..dashboard import board

        bands, names, _choices, chosen = self._site_choice()
        keys = self._chosen_bands()
        if not keys:
            return None
        if chosen != self.SITE_ALL:
            return bands[keys[0]]
        payload = board.all_sites_payload(bands, keys)
        # The map of All sites opens on a close view of one site: the
        # last single site the person looked at, else the yard's default
        # (docs/LOCATIONS_FILTERS_PLAN.md 4.1). A site with no shape has
        # nothing to look at, so a mapped site comes first.
        mapped_names = [name for name in names if bands[name]['located']]
        start = self.request.session.get(self.SESSION_LAST_SITE)
        if start not in names:
            start = self._default_site(names, mapped_names)
        if start not in mapped_names and mapped_names:
            start = mapped_names[0]
        payload['start_site'] = start
        return payload

    def _open_pk(self, payload):
        """``?open=<pk>``: a location of this site to open in the rail."""
        try:
            pk = int(self.request.GET.get('open', ''))
        except ValueError:
            return None
        return pk if any(loc['pk'] == pk for loc in payload['locations']) else None

    def _site_board_context(self):
        from ..dashboard import board

        _bands, names, _choices, _chosen = self._site_choice()
        if not names:
            return {}
        payload = self._board_payload()
        if payload is None:
            return {}

        from ..stables import barn_stable_use

        barns = [loc for loc in payload['locations'] if loc['is_barn']]
        stable_use = barn_stable_use(loc['pk'] for loc in barns) if barns else {}
        mapped, unmapped = [], []
        for loc in payload['locations']:
            # How full. Presentation, so it is worked out once here
            # rather than in two templates that would then have to agree.
            # A barn with stables is as full as its stables are
            # (docs/LOCATIONS_FILTERS_PLAN.md 3.3).
            capacity = loc['capacity']
            loc['stables'] = stable_use.get(loc['pk']) if loc['is_barn'] else None
            if loc['stables']:
                filled, total = loc['stables']
                loc['fill_pct'] = min(100, round(filled * 100 / total)) if total else 0
            else:
                loc['fill_pct'] = (
                    min(100, round(loc['count'] * 100 / capacity)) if capacity else 0
                )
            (mapped if loc['kind'] else unmapped).append(loc)
        # "Most horses" is the sort that is on when the page opens, and
        # fields come before barns (docs/LOCATIONS_FILTERS_PLAN.md 9,
        # decision 3). The script sorts the rows again; this order is
        # right before it runs.
        def first_order(loc):
            return (loc['is_barn'], -loc['count'], loc['name'].lower())
        mapped.sort(key=first_order)
        unmapped.sort(key=first_order)

        # The Fields | Barns | All filter, with what each part holds
        # (docs/LOCATIONS_FILTERS_PLAN.md 3). There is no filter without
        # barns: the head then says how many fields.
        fields = [loc for loc in payload['locations'] if not loc['is_barn']]
        used = [loc['stables'] for loc in barns if loc['stables']]
        kinds = {
            'field': len(fields),
            'barn': len(barns),
            'all': len(payload['locations']),
            'filter': bool(barns),
            'fields_mapped': sum(1 for loc in fields if loc['kind']),
            'barns_mapped': sum(1 for loc in barns if loc['kind']),
            'stables_filled': sum(filled for filled, _total in used),
            'stables_total': sum(total for _filled, total in used),
            'barn_horses': sum(loc['count'] for loc in barns),
        }

        from ..models import DashboardPreference
        pinned = DashboardPreference.objects.filter(
            user=self.request.user,
        ).values_list('pinned_location_id', flat=True).first()

        return {
            # The payload's site: a name, '' for No site, or SITE_ALL.
            # The map and the rail match their events on it.
            'board_site': payload['site'],
            'board_payload': payload,
            'board_pinned': pinned,
            'board_mapped': mapped,
            'board_unmapped': unmapped,
            'board_open': self._open_pk(payload),
            'rest_key': {
                key: colour for key, (_label, colour) in board.REST_STATES.items()
            },
            'board_ready': [
                loc for loc in payload['locations']
                if loc['rest_state'] == 'rested'
            ],
            'board_kinds': kinds,
            'board_parts': self._board_parts(payload, mapped, unmapped),
        }

    def _board_parts(self, payload, mapped, unmapped):
        """The rail's list, one part for each site: one part for one site,
        and for All sites a part for each, under a heading
        (docs/LOCATIONS_FILTERS_PLAN.md 4.1). ``kinds`` is true where a
        part has fields and barns on the map, so the list heads each kind
        when the filter is on All."""
        keys = [site['name'] for site in payload.get('sites', [])] or [payload['site']]
        parts = []
        for key in keys:
            part_mapped = [loc for loc in mapped if loc['site'] == key or len(keys) == 1]
            part_unmapped = [loc for loc in unmapped if loc['site'] == key or len(keys) == 1]
            if not part_mapped and not part_unmapped:
                continue
            parts.append({
                'site': key,
                'label': self._site_label(key),
                'horses': sum(loc['count'] for loc in part_mapped + part_unmapped),
                'mapped': part_mapped,
                'unmapped': part_unmapped,
                'kinds': len({loc['is_barn'] for loc in part_mapped}) > 1,
            })
        return parts

    def _usage_params(self):
        """The URL's period, or else the one last chosen in this view."""
        params = self.request.GET.copy()
        if params.get('range') not in ('3mo', '6mo', 'year'):
            saved = self.request.session.get(self.SESSION_USAGE) or {}
            for key in ('range', 'year'):
                if saved.get(key):
                    params[key] = str(saved[key])
        return params

    def _usage_context(self):
        """The Usage view: for each site of the choice, its state now, the
        rest strip, and a timeline per location
        (docs/LOCATIONS_PAGE_UI_PLAN.md 2.6; with All sites, one block for
        each site, docs/LOCATIONS_FILTERS_PLAN.md 2.4)."""
        from urllib.parse import urlencode

        from ..dashboard import board
        from . import _usage_board

        window = resolve_usage_window(self.request, params=self._usage_params())
        if self.request.GET.get('range') in ('3mo', '6mo', 'year'):
            self.request.session[self.SESSION_USAGE] = {
                'range': window['range'], 'year': window['year'],
            }

        earliest = LocationUsagePeriod.objects.aggregate(
            first=Min('start_date')
        )['first']
        context = {
            'usage_range': window['range'],
            'usage_year': window['year'],
            'usage_period_label': window['label'],
            'usage_dates_label': window['dates_label'],
            'usage_meta': [
                {'value': v, 'label': label, 'color': USAGE_COLORS.get(v, '#6E9A8B')}
                for v, label in Location.Usage.choices
            ],
            'usage_year_choices': _usage_year_choices(
                earliest.year if earliest else None
            ),
            'usage_blocks': [],
        }

        bands, _names, _choices, chosen = self._site_choice()
        keys = self._chosen_bands() or ([''] if '' in bands else [])
        if not keys:
            return context
        # A barn has no land use, so it has no row here. One query for
        # every location in the view, not one each.
        ground_ids = [
            loc['pk'] for key in keys for loc in bands[key]['locations']
            if not loc['is_barn']
        ]
        usage_by_location = usage_days_for_locations(
            ground_ids, window['start'], window['until'],
        )
        list_url = reverse('location_list')

        def board_url(loc):
            return f"{list_url}?" + urlencode(
                {'view': 'map', 'site': chosen or loc['site'], 'open': loc['pk']}
            )

        today = timezone.localdate()
        blocks = []
        for key in keys:
            built = _usage_board.build(
                bands[key], usage_by_location,
                window=window, today=today, colours=USAGE_COLORS,
                ready_days=board.REST_READY_DAYS, bar_height=_rest_bar_height,
                board_url=board_url if settings.LOCATION_MAPS_ENABLED else None,
                detail_url=lambda loc: loc['urls']['detail'],
            )
            blocks.append({
                'key': key or self.SITE_NONE,
                'label': self._site_label(key),
                'board': built,
            })
        context.update({
            'usage_blocks': blocks,
            # A heading for each block only when there is more than one.
            'usage_many': len(blocks) > 1,
            'usage_open_on_board': settings.LOCATION_MAPS_ENABLED,
            'ready_days': board.REST_READY_DAYS,
            'rest_key': {
                key: colour for key, (_label, colour) in board.REST_STATES.items()
            },
        })
        return context

    def _card_groups(self, locations):
        """``[(site, locations, horse_count), ...]``: the cards, by site,
        for the sites of the choice, in the chosen sort."""
        # A search looks in every site: a name is easier to find than to
        # place, and a match in another site must not read as no match.
        keys = set() if self.request.GET.get('search', '').strip() else set(self._chosen_bands())
        grouped = []
        for site, locs in groupby(locations, key=lambda l: l.site):
            if keys and site not in keys:
                continue
            site_locs = list(locs)
            site_horse_count = sum(l.horse_count for l in site_locs)
            grouped.append((site, site_locs, site_horse_count))
            # Prime the cached properties from the annotation so the
            # template's availability ring doesn't run one COUNT query
            # per card — and so the ring and the n/capacity number can't
            # disagree (the property counted stranded inactive horses,
            # the annotation doesn't).
            for loc in site_locs:
                loc.__dict__['current_horse_count'] = loc.horse_count
                # The ring counts everything standing on the ground:
                # the horses that live there and the stabled horses
                # turned out on it by day.
                loc.using = loc.horse_count + loc.turnout_count
                loc.__dict__['availability'] = (
                    loc.capacity - loc.using
                    if loc.capacity is not None else None
                )
        # A site name sorts before No site, as in the site menu.
        grouped.sort(key=lambda g: (not g[0], (g[0] or '').lower()))
        _attach_horse_names([loc for _site, locs, _n in grouped for loc in locs])
        sort = self.request.GET.get('sort', LOCATION_SORT_FULLEST)
        if sort not in LOCATION_SORTS:
            sort = LOCATION_SORT_FULLEST
        if sort == LOCATION_SORT_FULLEST:
            grouped = sort_grouped_locations(grouped)
        if settings.BARNS_ENABLED:
            grouped = _group_fields_first(grouped)
        grouped = [(site, _CardList(locs), n) for site, locs, n in grouped]
        return grouped, sort

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        view = context['location_view'] = self.location_view
        # The one site choice, for all three views
        # (docs/LOCATIONS_FILTERS_PLAN.md 2.3).
        _bands, _names, _choices, chosen = self._site_choice()
        context.update({
            'site_choice': chosen,
            'site_label': self._site_label(chosen),
            'site_rows': self._site_rows(),
        })

        if view == self.VIEW_USAGE:
            context.update(self._usage_context())
            return context

        # The site board: drawn from one payload on both shapes of the
        # page — a rail beside the map on a wide screen, a sheet over it
        # on a phone. Built for the map view only: elsewhere it would
        # mount a second Leaflet map nobody can see.
        if view == self.VIEW_MAP:
            context.update(self._site_board_context())
        # The cards. Also the page under the map when there is no board
        # to draw (no site names at all).
        if view == self.VIEW_CARDS or not context.get('board_payload'):
            grouped, sort = self._card_groups(context['locations'])
            context['location_sort'] = sort
            context['grouped_locations'] = grouped
            # The Fields | Barns | All filter of the cards, where there
            # are barns (docs/LOCATIONS_FILTERS_PLAN.md 3.2).
            barns = sum(locs.barns for _site, locs, _n in grouped)
            fields = sum(locs.fields for _site, locs, _n in grouped)
            context['card_kinds'] = {
                'field': fields, 'barn': barns, 'all': fields + barns,
                'filter': bool(barns),
            }
        return context


class LocationDetailView(FeatureAccessMixin, DetailView):
    feature = 'locations'
    access_level = LEVEL_VIEW
    model = Location
    template_name = 'locations/location_detail.html'
    context_object_name = 'location'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_tab'] = self.request.GET.get('tab', 'current')
        context['today'] = timezone.localdate()
        if self.object.is_barn and context['current_tab'] in ('usage', 'grazing'):
            # A barn has no land use. An old link to the tab lands on the
            # barn itself rather than on a chart with nothing in it.
            context['current_tab'] = 'current'
        if (
            self.object.is_barn and settings.BARNS_ENABLED
            and context['current_tab'] == 'current'
        ):
            from ..stables import barn_plan, mark_attention, mark_turnout
            plan = context['barn_plan'] = mark_attention(
                mark_turnout(barn_plan(self.object)),
                self.request.user, site=self.object.site,
            )
            # A link from a horse's page lands on its stable.
            wanted = self.request.GET.get('stable', '')
            context['highlight_stable'] = int(wanted) if wanted.isdigit() else None
            context['barn_tray'] = plan['has_cells']

        # Current horses (always needed for the info card counts)
        active_placements = Prefetch(
            'placements',
            queryset=Placement.objects.filter(
                end_date__isnull=True
            ).select_related('owner'),
            to_attr='active_placements',
        )
        context['horses'] = Horse.objects.filter(
            placements__location=self.object,
            placements__end_date__isnull=True
        ).distinct().prefetch_related(active_placements)
        # The rows of the table on the default tab. Everyone here, except
        # in a barn with stables, where it is only those with no stable.
        context['table_horses'] = context['horses']
        if settings.BARNS_ENABLED and not self.object.is_barn and context['current_tab'] == 'current':
            # The stabled horses that go out on this ground by day.
            from ..turnout import turnout_horses
            context['out_here'] = turnout_horses(self.object)
        if context.get('barn_tray'):
            # The table under the plan is the tray: the horses that are
            # in the barn and in no stable.
            context['table_horses'] = context['horses'].exclude(
                pk__in=context['barn_plan']['stabled_horse_ids'])

        # History tab data
        if context['current_tab'] == 'history':
            history = Placement.objects.filter(
                location=self.object
            ).select_related('horse', 'owner', 'rate_type')
            status = self.request.GET.get('status', 'all')
            if status == 'active':
                history = history.filter(end_date__isnull=True)
            elif status == 'ended':
                history = history.filter(end_date__isnull=False)
            context['history_placements'] = history.order_by('-start_date')[:50]
            context['current_status'] = status

        # Feed history tab data
        if context['current_tab'] == 'feed':
            from billing.models import FeedOut
            context['feed_outs'] = FeedOut.objects.filter(
                location=self.object
            ).select_related('yard_cost', 'feed_type').order_by('-date')[:50]

        # Grazing tab: the grass mix, its age, and the animals that grazed it.
        if context['current_tab'] == 'grazing':
            from ..grazing import field_grazing
            window = resolve_usage_window(self.request)
            context['usage_range'] = window['range']
            context['usage_year'] = window['year']
            context['usage_period_label'] = window['label']
            earliest = self.object.placements.aggregate(first=Min('start_date'))['first']
            context['usage_year_choices'] = _usage_year_choices(earliest.year if earliest else None)
            context['grazing'] = field_grazing(self.object, window)
            context['sowings'] = self.object.sowings.select_related('grass_mix')
            context['livestock_groups'] = self.object.livestock_grazings.all()[:50]

        # Usage analytics tab data
        if context['current_tab'] == 'usage':
            window = resolve_usage_window(self.request)

            totals, segments = usage_days_for_period(
                self.object, window['start'], window['end']
            )

            usage_labels = dict(Location.Usage.choices)
            summary = [
                {
                    'value': value,
                    'label': usage_labels[value],
                    'color': USAGE_COLORS.get(value, '#6E9A8B'),
                    'days': days,
                    'pct': (
                        round(days / window['days_so_far'] * 100, 1)
                        if days and window['days_so_far'] else 0
                    ),
                }
                for value, days in totals.items()
            ]

            context['usage_range'] = window['range']
            context['usage_year'] = window['year']
            context['usage_period_label'] = window['label']
            context['usage_summary'] = summary
            context['usage_total_days'] = sum(totals.values())
            context['usage_chart_data'] = {
                'labels': [row['label'] for row in summary],
                'days': [row['days'] for row in summary],
                'colors': [row['color'] for row in summary],
                'segments': [
                    {**seg, 'color': USAGE_COLORS.get(seg['usage'], '#6E9A8B')}
                    for seg in segments
                ],
            }
            earliest = self.object.usage_periods.aggregate(
                first=Min('start_date')
            )['first']
            year_choices = _usage_year_choices(
                earliest.year if earliest else None
            )
            context['usage_year_choices'] = year_choices

            # Multi-year comparison only makes sense in Year mode: up to the 5
            # most recent recorded years, chronological. Compute each year's
            # totals once, then shape a per-year table and a stacked-bar dataset.
            if window['is_year']:
                compare_years = sorted(year_choices)[-5:]
                year_totals = {cy: usage_days_for_year(self.object, cy)[0] for cy in compare_years}
                context['usage_compare_rows'] = [
                    {
                        'year': cy,
                        'days': [year_totals[cy].get(value, 0) for value, _ in Location.Usage.choices],
                        'total': sum(year_totals[cy].values()),
                    }
                    for cy in compare_years
                ]
                context['usage_compare_data'] = {
                    'years': compare_years,
                    'datasets': [
                        {
                            'label': label,
                            'color': USAGE_COLORS.get(value, '#6E9A8B'),
                            'days': [year_totals[cy].get(value, 0) for cy in compare_years],
                        }
                        for value, label in Location.Usage.choices
                    ],
                }
            context['usage_periods'] = self.object.usage_periods.order_by(
                '-start_date'
            )[:50]
            context['usage_form'] = LocationUsageForm(initial={
                'usage': self.object.usage,
                'change_date': context['today'],
            })

        return context


# ──────────────────────────────────────────────────────────────────────────
# Coordinates
#
# Every location can carry a point (and, later, a boundary). The edit form
# offers three ways in — a pasted pair, a Google Maps link, a dragged pin —
# and the site header offers the site centre. The picker itself is
# templates/locations/_coord_picker.html + static/js/coord_picker.js.
# ──────────────────────────────────────────────────────────────────────────

# Where the pin map opens when nothing better is known: roughly the middle
# of Great Britain, zoomed out far enough to find any yard.
PICKER_DEFAULT_CENTRE = {'lat': 52.5, 'lng': -1.9, 'zoom': 6}
PICKER_SITE_ZOOM = 15


def picker_centre(site, exclude_pk=None):
    """Where to open the pin map for a location on ``site``.

    The site centre when one is set; else the last saved location on the
    same site that has coordinates; else the country-wide default.
    """
    settings = SiteSettings.for_site(site)
    if settings is not None and settings.has_coordinates:
        return {
            'lat': float(settings.latitude), 'lng': float(settings.longitude),
            'zoom': PICKER_SITE_ZOOM,
        }
    if site:
        neighbour = Location.objects.active().filter(
            site=site, latitude__isnull=False,
        ).exclude(pk=exclude_pk).order_by('-updated_at').first()
        if neighbour is not None:
            return {
                'lat': float(neighbour.latitude), 'lng': float(neighbour.longitude),
                'zoom': PICKER_SITE_ZOOM,
            }
    return dict(PICKER_DEFAULT_CENTRE)


class LocationFormViewMixin(PopupFormMixin):
    """Shared by the create and edit views: the form's user, the picker's
    centre and the after-save distance warning."""

    popup_extra_template = 'locations/_location_where.html'
    popup_deferred_fields = LocationForm.COORDINATE_FIELD_NAMES

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        obj = getattr(self, 'object', None)
        site = obj.site if obj is not None and obj.pk else ''
        context['picker_centre'] = picker_centre(site, exclude_pk=obj.pk if obj else None)
        return context

    def warn_if_far_from_site(self, location):
        warning = site_distance_warning(location, SiteSettings.for_site(location.site))
        if warning:
            messages.warning(self.request, warning)


class LocationCreateView(LocationFormViewMixin, FeatureAccessMixin, CreateView):
    feature = 'locations'
    model = Location
    form_class = LocationForm
    template_name = 'locations/location_form.html'
    success_url = reverse_lazy('location_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        self.warn_if_far_from_site(self.object)
        return response


class BarnCreateView(LocationCreateView):
    """Add a barn: the same page and pop-up as a location, with BarnForm."""

    form_class = BarnForm
    # "Save & add another" suits a run of paddocks, not a building.
    popup_add_another = False

    def dispatch(self, request, *args, **kwargs):
        if not settings.BARNS_ENABLED:
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['adding_barn'] = True
        return context

    def get_success_url(self):
        return reverse('location_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        response = super().form_valid(form)
        count = self.object.stables.count()
        messages.success(
            self.request,
            f"{self.object.name} added"
            + (f" with {count} stable{'' if count == 1 else 's'}." if count else "."),
        )
        return response


class LocationUpdateView(SettingsReturnMixin, LocationFormViewMixin, FeatureAccessMixin, UpdateView):
    feature = 'locations'
    settings_group = 'set-locations'
    model = Location
    form_class = LocationForm
    template_name = 'locations/location_form.html'
    # The sheet shows the page: Convert to Barn, Archive, Restore and
    # Delete are only there.
    popup_full_page = True

    def get_form_class(self):
        # A barn is edited as a barn whether or not new ones are on offer.
        return BarnForm if self.object.is_barn else LocationForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # The edit page carries the archive/delete controls, so it needs to
        # know what is possible and why not.
        context['archive_blockers'] = self.object.archive_blockers()
        context['delete_blockers'] = self.object.delete_blockers()
        return context

    def get_success_url(self):
        if self.opened_from_settings():
            return self.settings_url()
        return reverse_lazy('location_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        from ..services import LocationUsageService

        # Detect a usage change against the stored value before saving.
        old_usage = Location.objects.filter(pk=self.object.pk).values_list(
            'usage', flat=True
        ).first()
        # A barn's form has no land use on it: nothing to change.
        new_usage = form.cleaned_data.get('usage') or old_usage

        # Let the form persist the other fields, but keep the existing usage
        # so the service stays the single writer of usage + history.
        if old_usage is not None and new_usage != old_usage:
            form.instance.usage = old_usage
        response = super().form_valid(form)
        self.warn_if_far_from_site(self.object)

        if old_usage is not None and new_usage != old_usage:
            try:
                LocationUsageService.set_usage(
                    self.object,
                    usage=new_usage,
                    change_date=timezone.localdate(),
                    source=LocationUsagePeriod.Source.MANUAL,
                    notes='Changed via location edit form.',
                )
            except ValidationError as e:
                # e.g. the current usage period also started today (horses
                # arrived onto an empty location this morning). The other
                # fields saved fine — surface why the usage didn't change
                # instead of 500ing on a half-applied edit.
                messages.warning(
                    self.request,
                    "Location saved, but the usage wasn't changed: "
                    + '; '.join(e.messages),
                )
                return response
        messages.success(self.request, f"Location '{self.object.name}' saved.")
        return response


@feature_required('locations')
def site_settings_edit(request):
    """Edit site: the site centre and radius for one ``Location.site`` name.

    ``?site=<name>`` picks the site. Serves the pop-up sheet like the
    other forms; the full page is the fallback.
    """
    site = (request.GET.get('site') or '').strip()
    if not site or not Location.objects.filter(site=site).exists():
        messages.error(request, f"No site named “{site}”.")
        return redirect('location_list')

    instance = SiteSettings.objects.filter(site=site).first() or SiteSettings(site=site)
    in_popup = is_popup_request(request)

    def render_form(form):
        context = {
            'form': form,
            'site': site,
            'object': instance,
            'in_popup': in_popup,
            'popup_submit_label': 'Save site',
            'popup_extra_template': 'locations/_coord_picker.html',
            'popup_deferred_fields': list(SiteSettingsForm.COORDINATE_FIELD_NAMES),
            'picker_centre': picker_centre(site),
            'picker_label': 'Site centre',
        }
        template = 'includes/popup_form.html' if in_popup else 'locations/site_settings_form.html'
        return render(request, template, context)

    if request.method != 'POST':
        return render_form(SiteSettingsForm(instance=instance))

    form = SiteSettingsForm(request.POST, instance=instance)
    if not form.is_valid():
        return render_form(form)
    form.save()
    messages.success(request, f"Site {site} saved.")
    if in_popup:
        return popup_saved_response()
    return redirect('location_list')


@feature_required('locations')
def location_parse_link(request):
    """JSON: the coordinates in a pasted Google Maps link, for the picker.

    Follows short links server-side (a browser cannot, cross-origin), so
    the form can show the parsed values before it is saved. The form
    parses the link again on save — this is a convenience, not the check.
    """
    link = (request.GET.get('link') or '').strip()
    if not link:
        return JsonResponse({'ok': False, 'error': 'No link.'}, status=400)
    try:
        coords, url = coords_from_link(link, timeout=5)
    except Exception:
        return JsonResponse({
            'ok': False,
            'error': "That link couldn't be opened. Paste the coordinates instead.",
        })
    if coords is None:
        return JsonResponse({
            'ok': False,
            'error': 'No coordinates in that link. Copy the two numbers after the @ '
                     'in the Google Maps address bar.',
        })
    lat, lng = coords
    return JsonResponse({'ok': True, 'latitude': str(lat), 'longitude': str(lng), 'url': url})


# Where the board's detail can land: the rail beside the map, or the
# sheet over it on a phone. Anything else is not the board asking.
BOARD_DETAIL_TARGETS = ('loc-rail-detail', 'loc-sheet-detail')

# The rest strip's bars. A bar never falls below a readable stub, and a
# field rested half a year does not tower over one rested a month — past
# a point the answer is just "long enough".
REST_BAR_MIN_PCT = 38
REST_BAR_FULL_DAYS = 36


def _rest_bar_height(rest_days):
    days = rest_days or 0
    share = round((days + 4) * 100 / REST_BAR_FULL_DAYS)
    return min(100, max(REST_BAR_MIN_PCT, share))


# How many places to offer as somewhere to move horses to.
NEIGHBOUR_LIMIT = 4


def _ready_neighbours(location):
    """The nearest ground on this site that is empty and rested.

    Nearest, not merely free: "adjacent" is the useful question when you
    are standing at a gate deciding where the horses go next, and the
    boundaries needed to answer it are already drawn. Locations with no
    point of their own cannot be ranked by distance, so they are left
    out rather than guessed at.
    """
    from ..dashboard import board
    from ..geo import haversine_m

    if location.is_barn:
        # "Where can these horses graze next" is not a barn's question.
        return []
    here = board.map_locations(location.site)
    anchor = None
    candidates = []
    for tile in here['locations']:
        if tile['pk'] == location.pk:
            anchor = tile['anchor']
            continue
        if tile['rest_state'] == 'rested' and tile['anchor']:
            candidates.append(tile)
    if anchor is None:
        return []
    for tile in candidates:
        tile['metres'] = haversine_m(
            anchor[0], anchor[1], tile['anchor'][0], tile['anchor'][1],
        )
    candidates.sort(key=lambda t: t['metres'])
    return candidates[:NEIGHBOUR_LIMIT]


@feature_required('locations', LEVEL_VIEW)
def location_preview(request, pk):
    """One location, for the site board.

    The board's list is server-rendered with the page; this is the step
    after picking one — who is on it, and the things you do about it. One
    partial serves both shells: the rail beside the map on a wide screen,
    the sheet over it on a phone. A direct visit goes to the location's
    own page, so every row and badge on the map stays an ordinary link
    without JavaScript.
    """
    htmx = getattr(request, 'htmx', None)
    if not htmx or htmx.target not in BOARD_DETAIL_TARGETS:
        return redirect('location_detail', pk=pk)

    from ..dashboard import board

    location = get_object_or_404(Location, pk=pk)
    placements = list(
        location.placements.filter(
            end_date__isnull=True, horse__is_active=True,
        ).select_related('horse', 'owner').order_by('start_date', 'horse__name')
    )
    # Stabled horses that go out here by day count against the ground
    # as the ones that live on it do.
    from ..turnout import turnout_horses
    out_here = [] if location.is_barn else turnout_horses(location)
    residents = len(placements)
    count = residents + len(out_here)
    # Horses win over the land use, as on the map (board.sites_overview).
    holds_horses = count > 0 or location.usage in Location.HORSE_USAGES
    capacity = location.capacity if holds_horses else None
    period = location.usage_periods.filter(end_date__isnull=True).first()
    rest_days = None
    if location.usage == Location.Usage.RESTED and period is not None and not count:
        rest_days = max(0, (timezone.localdate() - period.start_date).days)

    state = board.rest_state(
        count=count, capacity=capacity,
        holds_horses=holds_horses, rest_days=rest_days,
        is_barn=location.is_barn,
    )
    label, colour = board.REST_STATES[state]

    if capacity is None:
        capacity_line = ''
    elif count > capacity:
        capacity_line = f"{count - capacity} over the limit"
    else:
        spaces = capacity - count
        capacity_line = f"{spaces} space{'' if spaces == 1 else 's'} free"

    return render(request, 'locations/partials/preview.html', {
        'location': location,
        'in_rail': htmx.target == 'loc-rail-detail',
        # The size of a paddock is worth a chip; the footprint of a
        # building is not.
        'area_ha': None if location.is_barn else area_hectares(
            location.boundary, key=(location.pk, location.boundary_updated_at),
        ),
        'neighbours': _ready_neighbours(location),
        'placements': placements,
        'count': count,
        'capacity': capacity,
        'availability': capacity - count if capacity is not None else None,
        'rest_state': state,
        'rest_label': (
            'Turnout' if state == 'grazing' and location.usage == Location.Usage.TURNOUT
            else label or location.get_usage_display()
        ),
        'out_here': out_here,
        'residents': residents,
        'rest_colour': colour,
        'rest_days': rest_days,
        'rest_since': period.start_date if rest_days is not None else None,
        'capacity_line': capacity_line,
        'fill_pct': min(100, round(count * 100 / capacity)) if capacity else 0,
        'today': timezone.localdate(),
    })


def _addable_horses(location, can_move):
    """The horses "Add horses" can put in ``location``: every active horse
    that is not there now, by name.

    A horse in another location moves; that is the ``horses`` feature, so
    a role without it gets only the horses with no location, as before.
    """
    open_stay = Placement.objects.filter(horse=OuterRef('pk'), end_date__isnull=True)
    horses = Horse.objects.filter(is_active=True).exclude(
        Exists(open_stay.filter(location=location))
    )
    if not can_move:
        horses = horses.exclude(Exists(open_stay))
    return horses.order_by('name')


def _arrival_rows(horses, today, ticked):
    """One row for each horse of the "Add horses" list.

    ``stay`` is the horse's open stay (None: it arrives). A horse whose
    stay began today cannot move today, as on "Move horses": a stay cannot
    end before it began. ``owner`` is the owner the row shows, and for an
    arrival the owner the form fills in.
    """
    from ..models import OwnershipShare

    horses = list(horses)
    stays = {
        stay.horse_id: stay
        for stay in Placement.objects.filter(horse__in=horses, end_date__isnull=True)
        .select_related('location', 'owner')
    }
    # The owner on record, as Horse.primary_owner reads it: the primary
    # contact, else the largest share.
    shares = {}
    for share in (
        OwnershipShare.objects.filter(horse__in=horses)
        .select_related('owner').order_by('horse_id', *PRIMARY_SHARE_ORDER)
    ):
        shares.setdefault(share.horse_id, share)
    rows = []
    for horse in horses:
        stay = stays.get(horse.pk)
        share = shares.get(horse.pk)
        owner = stay.owner if stay is not None else (share.owner if share else None)
        can_tick = stay is None or stay.start_date < today
        rows.append({
            'horse': horse,
            'stay': stay,
            'owner': owner,
            'can_tick': can_tick,
            'ticked': can_tick and str(horse.pk) in ticked,
            # What the search box looks in: the name, the owner and the
            # location, so "bottom" finds every horse in Bottom field.
            'find': ' '.join(filter(None, [
                horse.name, owner.name if owner else '',
                stay.location.name if stay is not None else '',
            ])).lower(),
        })
    return rows


def _add_horses(request, form, location):
    """Save "Add horses": the horses with no stay arrive, the others move.

    Each horse saves in its own savepoint, so one that cannot come leaves
    the others alone. True when at least one horse came, with the messages
    queued; False when none did, with the reasons on the form.
    """
    from ..rates import KIND_WORDS, rate_mismatch
    from ..services import PlacementService
    from ..stables import StableService

    data = form.cleaned_data
    day = data['arrival_date']
    stable = data.get('stable')
    arrived, moved, errors = 0, [], []
    stable_note = ''
    try:
        # One transaction: a stable that turns out to be taken undoes the
        # arrival or the move, as on the move of one horse.
        with transaction.atomic():
            if form.arriving:
                save_new_owners(form)
                arrived, errors = PlacementService.bulk_arrive(
                    form.arriving,
                    owner=data['owner'],
                    location=location,
                    rate_type=data['rate_type'],
                    arrival_date=day,
                    expected_departure=data.get('expected_departure'),
                    notes=data['notes'],
                )
            if form.moving:
                moved, failed = PlacementService.move_group(
                    form.moving,
                    new_location=location,
                    move_date=day,
                    new_rate_type=data.get('new_rate_type'),
                    notes=data['notes'],
                )
                errors += [f'{horse.name}: {reason}' for horse, reason in failed]
            if stable is not None and (arrived or moved):
                # The form allows a stable with one horse only.
                horse = (form.arriving or form.moving)[0]
                StableService.assign(
                    Horse.objects.get(pk=horse.pk), stable, day,
                    share=bool(data.get('share_stable')),
                )
                stable_note = f' {horse.name} is in stable {stable.label}.'
    except ValidationError as e:
        form.add_error(None, e)
        return False
    except IntegrityError:
        form.add_error(None, (
            'That change clashed with another update to the same horse. '
            'Refresh and check where it is before trying again.'
        ))
        return False

    if not arrived and not moved:
        for error in errors or ['No horse was added.']:
            form.add_error(None, error)
        return False

    if arrived:
        messages.success(
            request,
            f"{arrived} horse{'s' if arrived != 1 else ''} arrived at {location.name}."
            + (stable_note if form.arriving else ''),
        )
        rate = data['rate_type']
        if rate_mismatch(rate, location):
            messages.warning(
                request,
                f"{rate.name} is not a rate for {KIND_WORDS[location.location_type]}. "
                f"Check the rate for {'these horses' if arrived != 1 else 'this horse'}.",
            )
    if moved:
        count = len(moved)
        names = name_list([placement.horse for placement in moved]) if count <= 3 else f'{count} horses'
        # Undo puts the moved horses back where they were
        # (group_move_undo). An arrival has no Undo, as before.
        undo = group_move_undo_url(request.user, moved)
        messages.success(
            request,
            f"{names} moved to {location.name}." + (stable_note if not form.arriving else ''),
            extra_tags=undo_tag(undo) if undo else '',
        )
        wrong_rate = [p for p in moved if rate_mismatch(p.rate_type, p.location)]
        if wrong_rate:
            wrong = ', '.join(p.horse.name for p in wrong_rate)
            rates = ' / '.join(sorted({p.rate_type.name for p in wrong_rate}))
            messages.warning(
                request,
                f"Check the rate: {wrong} {'is' if len(wrong_rate) == 1 else 'are'} "
                f"still on {rates}, which is not a rate for this type of location.",
            )
    for error in errors:
        messages.error(request, f'Not added: {error[:1].upper()}{error[1:]}')
    now_there = len(_horses_here(location))
    if location.capacity and now_there > location.capacity:
        messages.warning(
            request,
            f"{location.name} now has {now_there} horses. Its limit is {location.capacity}.",
        )
    return True


@feature_required('locations')
def log_arrival(request, pk):
    """Add horses to a location: "Add horses" on the Locations board, on a
    location's own page, on an empty location group of the horse list and
    "Bring a horse from another location" on a stable.

    Any active horse that is not here can be ticked. A horse with no
    location arrives, with the owner and the rate chosen here. A horse in
    another location moves here and keeps its owner and its rate, as
    "Move horses" does (docs/ADD_HORSES_HERE_PLAN.md). Until December 2026
    this form listed only the horses with no location.

    One form partial serves two shells: the pop-up sheet, and a full page
    for a direct visit. A ``?stable=`` chooses the stable of a barn.
    """
    location = get_object_or_404(Location, pk=pk)
    in_popup = is_popup_request(request)

    if location.is_archived:
        messages.error(
            request,
            f"{location.name} is archived. Restore it before you add horses to it.",
        )
        if in_popup:
            # Close the sheet: the message shows on the page beneath.
            return popup_saved_response()
        return redirect('location_detail', pk=location.pk)

    can_move = has_feature_access(request.user, 'horses', LEVEL_FULL)
    horses = _addable_horses(location, can_move)
    today = timezone.localdate()
    form_kwargs = {'location': location, 'horses': horses, 'with_stable': can_move,
                   'new_owners': can_add_owners(request.user)}

    if request.method == 'POST':
        form = ArrivalForm(request.POST, **form_kwargs)
        if form.is_valid() and _add_horses(request, form, location):
            if in_popup:
                return popup_saved_response()
            return redirect('location_detail', pk=location.pk)
        ticked = set(request.POST.getlist('horses'))
    else:
        initial = {'arrival_date': today}
        stable_id = request.GET.get('stable', '')
        if stable_id.isdigit():
            initial['stable'] = stable_id
        form = ArrivalForm(initial=initial, **form_kwargs)
        ticked = set()

    rows = _arrival_rows(horses, today, ticked)
    arrive_rows = [row for row in rows if row['stay'] is None]
    move_rows = [row for row in rows if row['stay'] is not None]
    template = (
        'locations/partials/arrive_form.html' if in_popup
        else 'locations/location_arrive.html'
    )
    return render(request, template, {
        'location': location,
        'form': form,
        'arrive_rows': arrive_rows,
        'move_rows': move_rows,
        'can_move': can_move,
        # For the form's script, as JSON. The template escapes it, and the
        # browser reads it back inside the attribute. Checkbox values are
        # text in a browser, so the ids are text here too.
        'horses_json': json.dumps({
            str(row['horse'].pk): {
                'f': row['find'],
                'm': row['stay'] is not None,
                'o': str(row['owner'].pk) if row['owner'] and row['stay'] is None else '',
            }
            for row in rows
        }),
        'ticked_json': json.dumps([str(row['horse'].pk) for row in rows if row['ticked']]),
        'stable_picker': form.stable_picker if 'stable' in form.fields else None,
        'in_popup': in_popup,
        'today': today,
    })


def _horses_here(location):
    """The open stays of the horses that live at a location, by name."""
    return list(
        location.placements.filter(end_date__isnull=True, horse__is_active=True)
        .select_related('horse', 'owner').order_by('horse__name')
    )


@feature_required('horses')
def location_move_horses(request, pk):
    """Move the horses of one location to another, as a group.

    This is "Move horses" on the Locations page, on a location's own page
    and on a location group of the horse list. Every horse of the location
    is ticked; the person unticks the ones that stay, chooses where the
    others go and saves. Each horse keeps its owner and its rate.

    A stay that began today cannot end before it began, so a horse that
    arrived here today is shown and is not ticked: it can move tomorrow.

    One form partial serves two shells, as the single move does: the
    pop-up sheet, and a full page for a direct visit.
    """
    from ..rates import rate_mismatch
    from ..services import PlacementService

    location = get_object_or_404(Location, pk=pk)
    in_popup = is_popup_request(request)
    today = timezone.localdate()
    placements = _horses_here(location)
    here = {placement.horse_id: placement for placement in placements}
    can_move = {pk for pk, placement in here.items() if placement.start_date < today}

    if request.method == 'POST':
        form = LocationMoveForm(request.POST, source=location)
        asked = [int(value) for value in request.POST.getlist('horse_ids') if value.isdigit()]
        picked = [pk for pk in asked if pk in here]
        # Ticked in the sheet, and moved or departed by someone else since.
        gone = len(asked) - len(picked)
        if form.is_valid() and not picked:
            form.add_error(None, (
                f'The horses you chose are not in {location.name} any more.' if gone
                else 'Choose at least one horse to move.'
            ))
        if form.is_valid():
            destination = form.cleaned_data['new_location']
            moved, failed = PlacementService.move_group(
                [here[pk].horse for pk in picked],
                new_location=destination,
                move_date=form.cleaned_data['move_date'],
                new_rate_type=form.cleaned_data.get('new_rate_type'),
                notes=form.cleaned_data.get('notes', ''),
                from_location=location,
            )
            if not moved:
                # Nothing moved: say why in the form, and keep it open.
                for horse, reason in failed:
                    form.add_error(None, f'{horse.name}: {reason}')
            else:
                count = len(moved)
                # Undo puts the group back (group_move_undo). A horse that
                # arrives in the wrong location today cannot be moved again
                # until tomorrow, so without it a slip costs an edit of
                # each horse's stay.
                undo = group_move_undo_url(request.user, moved)
                messages.success(
                    request,
                    f"{count} horse{'s' if count != 1 else ''} moved from "
                    f"{location.name} to {destination.name}.",
                    extra_tags=undo_tag(undo) if undo else '',
                )
                for horse, reason in failed:
                    messages.error(request, f'Not moved: {horse.name}. {reason[:1].upper()}{reason[1:]}')
                if gone:
                    messages.warning(
                        request,
                        f"{gone} horse{'s were' if gone != 1 else ' was'} not in "
                        f"{location.name} any more, and {'were' if gone != 1 else 'was'} not moved.",
                    )
                wrong_rate = [p for p in moved if rate_mismatch(p.rate_type, p.location)]
                if wrong_rate:
                    names = ', '.join(p.horse.name for p in wrong_rate)
                    rates = ' / '.join(sorted({p.rate_type.name for p in wrong_rate}))
                    messages.warning(
                        request,
                        f"Check the rate: {names} {'is' if len(wrong_rate) == 1 else 'are'} "
                        f"still on {rates}, which is not a rate for this type of location.",
                    )
                now_there = len(_horses_here(destination))
                if destination.capacity and now_there > destination.capacity:
                    messages.warning(
                        request,
                        f"{destination.name} now has {now_there} horses. Its limit is {destination.capacity}.",
                    )
                if in_popup:
                    return popup_saved_response()
                return redirect('location_detail', pk=location.pk)
        ticked = set(picked)
    else:
        form = LocationMoveForm(source=location, initial={'move_date': today})
        ticked = set(can_move)

    rows = [
        {
            'horse': placement.horse,
            'owner': placement.owner,
            'since': placement.start_date,
            'can_move': placement.horse_id in can_move,
            'ticked': placement.horse_id in ticked and placement.horse_id in can_move,
        }
        for placement in placements
    ]
    # Checkbox values are text in a browser, so the ids are text here too.
    ticked_ids = [str(row['horse'].pk) for row in rows if row['ticked']]
    movable_ids = [str(row['horse'].pk) for row in rows if row['can_move']]
    template = (
        'locations/partials/move_horses_form.html' if in_popup
        else 'locations/location_move_horses.html'
    )
    return render(request, template, {
        'location': location,
        'form': form,
        'rows': rows,
        'ticked_count': len(ticked_ids),
        'movable_count': len(movable_ids),
        # For the form's script, as JSON. The template escapes it, and
        # the browser reads it back inside the attribute.
        'ticked_json': json.dumps(ticked_ids),
        'movable_json': json.dumps(movable_ids),
        # Spaces left in each location that has a limit, for the note
        # that says a group does not fit.
        'room_json': json.dumps({str(pk): spaces for pk, spaces in form.room.items()}),
        # Empty and rested ground on this site, nearest first: one tap each.
        'neighbours': _ready_neighbours(location)[:4],
        'in_popup': in_popup,
        'today': today,
    })


@feature_required('horses')
@require_POST
def group_move_undo(request):
    """The Undo on the message of a move: "Move horses" on a location,
    "Move to Location" for ticked horses on the horse list, and the move
    of one horse (core.views.horses.horse_move).

    The link names the stays that the move made (core.views._undo). Each
    horse goes back only if nothing changed after the move; any other
    horse is named with the reason. A second tap changes nothing.
    """
    from ..services import PlacementService

    back = safe_next(request, reverse('horse_list'))
    asked = read_group_move_token(request.GET.get('t', ''), request.user)
    if asked is None:
        messages.error(
            request,
            "This move cannot be undone here any more. "
            "To put a horse back, change its stay on the horse's page.",
        )
        return redirect(back)
    restored, failed, gone = PlacementService.undo_move_group(
        asked['placement_ids'],
        destination_id=asked['destination_id'],
        move_date=asked['move_date'],
        share_owner_id=asked['share_owner_id'],
    )
    if restored:
        source = PlacementService.one_location(restored)
        if len(restored) == 1:
            where = f"in {source.name}"
            messages.success(request, f"Move undone. {restored[0].horse.name} is back {where}.")
        else:
            where = f"in {source.name}" if source is not None else "where they were"
            messages.success(request, f"Move undone. {len(restored)} horses are back {where}.")
    elif gone and not failed:
        messages.info(request, "This move was undone already.")
    for horse, reason in failed:
        messages.error(request, f"Not put back: {horse.name}. {reason[:1].upper()}{reason[1:]}")
    return redirect(back)


@feature_required('locations')
def log_departure(request, pk):
    """Log departure of selected horses from a location (POST only)."""
    location = get_object_or_404(Location, pk=pk)

    if request.method == 'POST':
        from ..services import PlacementService

        # Non-numeric ids would raise ValueError inside the pk__in filter.
        horse_ids = [
            i for i in request.POST.getlist('horse_ids') if i.isdigit()
        ]
        departure_date_str = request.POST.get('departure_date')
        notes = request.POST.get('notes', '')

        if not horse_ids:
            messages.error(request, "No horses selected.")
            return redirect('location_detail', pk=location.pk)

        if not departure_date_str:
            messages.error(request, "Departure date is required.")
            return redirect('location_detail', pk=location.pk)

        from datetime import date
        try:
            departure_date = date.fromisoformat(departure_date_str)
        except ValueError:
            messages.error(request, "Invalid date format.")
            return redirect('location_detail', pk=location.pk)

        departed, depart_errors, scheduled = PlacementService.bulk_depart(
            horse_ids, location, departure_date, notes
        )
        for err in depart_errors:
            messages.error(request, err)
        if departed:
            messages.success(
                request,
                f"{departed} horse{'s' if departed != 1 else ''} departed from {location.name}."
            )
        if scheduled:
            messages.success(
                request,
                f"{scheduled} horse{'s' if scheduled != 1 else ''} scheduled to "
                f"depart {location.name} on {departure_date.strftime('%d %b %Y')} "
                "— log the departure on the day to close the placement.",
            )
        return redirect('location_detail', pk=location.pk)

    return redirect('location_detail', pk=location.pk)


@feature_required('locations')
def set_location_usage(request, pk):
    """Record a manual change to a location's usage, optionally backdated.

    Also serves the shared pop-up sheet, so land use can be changed from
    the horse list without leaving the page. In the sheet a GET renders
    the form, an invalid post re-renders it with its errors, and a saved
    change answers 204 + ``popup:saved``.
    """
    location = get_object_or_404(Location, pk=pk)
    if location.is_barn:
        raise Http404("A barn has no usage to change.")
    in_popup = is_popup_request(request)
    full_page = redirect(
        f"{reverse('location_detail', kwargs={'pk': location.pk})}?tab=usage"
    )

    def popup_form(form):
        return render(request, 'includes/popup_form.html', {
            'form': form,
            'in_popup': True,
            'popup_submit_label': 'Save changes',
        })

    if request.method != 'POST':
        if in_popup:
            return popup_form(LocationUsageForm(initial={
                'usage': location.usage,
                'change_date': timezone.localdate(),
            }))
        return full_page

    from ..services import LocationUsageService

    form = LocationUsageForm(request.POST)
    if not form.is_valid():
        if in_popup:
            return popup_form(form)
        for errors in form.errors.values():
            for err in errors:
                messages.error(request, err)
        return full_page

    try:
        period = LocationUsageService.set_usage(
            location,
            usage=form.cleaned_data['usage'],
            change_date=form.cleaned_data['change_date'],
            source=LocationUsagePeriod.Source.MANUAL,
            notes=form.cleaned_data.get('notes', ''),
        )
    except ValidationError as e:
        if in_popup:
            # Show it on the form the user is looking at, not as a toast
            # behind a sheet that stayed open.
            form.add_error(None, '; '.join(e.messages))
            return popup_form(form)
        messages.error(request, '; '.join(e.messages))
        return full_page

    if period is None:
        messages.info(
            request,
            f"{location.name} is already set to "
            f"{location.get_usage_display()}."
        )
    else:
        messages.success(
            request,
            f"{location.name} usage set to {period.get_usage_display()} "
            f"from {period.start_date:%-d %b %Y}."
        )
    return popup_saved_response() if in_popup else full_page


# ──────────────────────────────────────────────────────────────────────────
# Barns and stables (docs/BARNS_AND_STABLES_PLAN.md, phase 1)
#
# Setting a barn up: its stables, the gaps between them, and turning a
# location that was added as ground into a barn. All of it is the
# ``locations`` feature at full access — who is *in* a stable is a horse
# move and arrives with phase 2.
#
# Every form here lives in the pop-up sheet. Opened any other way, a GET
# goes to the barn's page, where the buttons that open the sheet are.
# ──────────────────────────────────────────────────────────────────────────

def _barn_or_404(pk):
    """An unarchived barn, while barns are switched on."""
    if not settings.BARNS_ENABLED:
        raise Http404
    return get_object_or_404(
        Location.objects.active(), pk=pk, location_type=Location.LocationType.BARN,
    )


def _sheet_form(request, form, *, back, submit_label,
                template='includes/popup_form.html', **extra):
    """Render ``form`` in the pop-up sheet, or go ``back`` outside it."""
    if not is_popup_request(request):
        for errors in form.errors.values():
            for err in errors:
                messages.error(request, err)
        return redirect(back)
    return render(request, template, {
        'form': form,
        'in_popup': True,
        'popup_submit_label': submit_label,
        **extra,
    })


def _sheet_saved(request, back):
    return popup_saved_response() if is_popup_request(request) else redirect(back)


@feature_required('locations')
def stables_add(request, pk):
    """Add stables to the end of a barn."""
    from ..stables import add_stables

    barn = _barn_or_404(pk)
    back = reverse('location_detail', kwargs={'pk': barn.pk})
    form = AddStablesForm(request.POST or None, barn=barn)
    if request.method == 'POST' and form.is_valid():
        added = add_stables(barn, form.cleaned_data['count'])
        if len(added) == 1:
            messages.success(request, f"Stable {added[0].label} added to {barn.name}.")
        else:
            messages.success(
                request,
                f"Stables {added[0].label} to {added[-1].label} added to {barn.name}.",
            )
        return _sheet_saved(request, back)
    return _sheet_form(request, form, back=back, submit_label='Add stables')


@feature_required('locations')
def stable_add_gap(request, pk):
    """Put a tack room, feed room or doorway into a barn's order."""
    from ..stables import add_gap

    barn = _barn_or_404(pk)
    back = reverse('location_detail', kwargs={'pk': barn.pk})
    form = StableGapForm(request.POST or None, barn=barn)
    if request.method == 'POST' and form.is_valid():
        gap = add_gap(barn, form.cleaned_data['label'], after=form.cleaned_data['after'])
        messages.success(request, f"{gap.label} added to {barn.name}.")
        return _sheet_saved(request, back)
    return _sheet_form(request, form, back=back, submit_label='Add to plan')


@feature_required('locations')
def stable_edit(request, pk, stable_pk):
    """Rename a stable, leave a note on it, or take it out of use."""
    from ..stables import sync_barn_capacity

    barn = _barn_or_404(pk)
    stable = get_object_or_404(Stable, pk=stable_pk, location=barn)
    back = reverse('location_detail', kwargs={'pk': barn.pk})
    form = StableForm(request.POST or None, instance=stable)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            stable = form.save()
            sync_barn_capacity(barn)
        what = stable.label if stable.is_gap else f"Stable {stable.label}"
        messages.success(request, f"{what} saved.")
        return _sheet_saved(request, back)
    return _sheet_form(
        request, form, back=back, submit_label='Save changes',
        template='locations/partials/stable_form.html', stable=stable,
    )


@feature_required('locations')
@require_POST
def stable_delete(request, pk, stable_pk):
    """Remove a stable or a gap from a barn."""
    from ..stables import remove_stable

    barn = _barn_or_404(pk)
    stable = get_object_or_404(Stable, pk=stable_pk, location=barn)
    what = stable.label if stable.is_gap else f"Stable {stable.label}"
    try:
        remove_stable(stable)
    except ValidationError as e:
        messages.error(request, '; '.join(e.messages))
    else:
        messages.success(request, f"{what} removed from {barn.name}.")
    return _sheet_saved(request, reverse('location_detail', kwargs={'pk': barn.pk}))


@feature_required('locations')
def location_convert_to_barn(request, pk):
    """Turn a location that was added as ground into a barn.

    One way only: there is no turning a barn back. The page that offers
    this says so before the form opens.
    """
    from ..stables import convert_to_barn

    if not settings.BARNS_ENABLED:
        raise Http404
    location = get_object_or_404(
        Location.objects.active(), pk=pk, location_type=Location.LocationType.FIELD,
    )
    back = reverse('location_detail', kwargs={'pk': location.pk})
    form = ConvertToBarnForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        first = form.cleaned_data.get('first_number')
        convert_to_barn(
            location,
            layout=form.cleaned_data['layout'],
            stable_count=form.cleaned_data.get('stable_count') or 0,
            first_number=1 if first is None else first,
        )
        messages.success(request, f"{location.name} is now a barn.")
        return _sheet_saved(request, back)
    return _sheet_form(request, form, back=back, submit_label='Convert to barn')


# ──────────────────────────────────────────────────────────────────────────
# Archive / restore / delete
#
# Archiving is the normal way to retire a location or a site: the records
# stay, so history, invoices and usage analytics keep working, but the
# location drops out of every list and picker. Deleting is only for ones
# added by mistake — blocked as soon as any placement or feed record points
# at the location.
# ──────────────────────────────────────────────────────────────────────────

def _archive_location(location):
    """Archive one location. Returns the blocking reasons (empty = archived)."""
    blockers = location.archive_blockers()
    if blockers:
        return blockers
    location.is_archived = True
    location.archived_at = timezone.now()
    location.save(update_fields=['is_archived', 'archived_at', 'updated_at'])
    return []


@feature_required('locations')
@require_POST
def location_archive(request, pk):
    """Archive a location: hide it from lists and pickers, keep its history."""
    location = get_object_or_404(Location, pk=pk)
    fallback = reverse('location_detail', kwargs={'pk': location.pk})

    if location.is_archived:
        messages.info(request, f"{location.name} is already archived.")
        return redirect(safe_next(request, fallback))

    blockers = _archive_location(location)
    if blockers:
        messages.error(
            request,
            f"{location.name} can't be archived. " + ' '.join(blockers),
        )
    else:
        messages.success(
            request,
            f"{location.name} archived. Its history is kept, and you can "
            "restore it from Settings.",
        )
    return redirect(safe_next(request, fallback))


@feature_required('locations')
@require_POST
def location_restore(request, pk):
    """Bring an archived location back into use."""
    location = get_object_or_404(Location, pk=pk)
    if location.is_archived:
        location.is_archived = False
        location.archived_at = None
        location.save(update_fields=['is_archived', 'archived_at', 'updated_at'])
        messages.success(request, f"{location.name} restored.")
    else:
        messages.info(request, f"{location.name} is already in use.")
    return redirect(safe_next(
        request, reverse('location_detail', kwargs={'pk': location.pk})
    ))


@feature_required('locations')
@require_POST
def location_delete(request, pk):
    """Delete a location permanently — only when no records point at it."""
    location = get_object_or_404(Location, pk=pk)
    blockers = location.delete_blockers()
    if blockers:
        messages.error(
            request,
            f"{location.name} can't be deleted. " + ' '.join(blockers)
            + " Archive it instead to keep the records.",
        )
        return redirect(safe_next(
            request, reverse('location_detail', kwargs={'pk': location.pk})
        ))

    name = location.name
    location.delete()
    messages.success(request, f"{name} deleted.")
    return redirect(safe_next(request, reverse('location_list')))


@feature_required('locations')
@require_POST
def site_archive(request):
    """Archive every location on a site in one step."""
    site = (request.POST.get('site') or '').strip()
    locations = list(Location.objects.active().filter(site=site))
    fallback = reverse('location_list')

    if not locations:
        messages.error(request, f"No locations in use on site “{site}”.")
        return redirect(safe_next(request, fallback))

    archived, blocked = 0, []
    for location in locations:
        if _archive_location(location):
            blocked.append(location.name)
        else:
            archived += 1

    if archived:
        messages.success(
            request,
            f"{archived} location{'s' if archived != 1 else ''} on {site} archived.",
        )
    if blocked:
        messages.error(
            request,
            "These locations still have horses on them, so they stay in use: "
            f"{', '.join(blocked)}.",
        )
    return redirect(safe_next(request, fallback))


@feature_required('locations')
@require_POST
def site_restore(request):
    """Bring every archived location on a site back into use."""
    site = (request.POST.get('site') or '').strip()
    restored = Location.objects.archived().filter(site=site).update(
        is_archived=False, archived_at=None,
    )
    if restored:
        messages.success(
            request,
            f"{restored} location{'s' if restored != 1 else ''} on {site} restored.",
        )
    else:
        messages.error(request, f"No archived locations on site “{site}”.")
    return redirect(safe_next(request, reverse('location_list')))


@feature_required('locations')
@require_POST
def site_delete(request):
    """Delete a whole site — only when every location on it is deletable."""
    site = (request.POST.get('site') or '').strip()
    locations = list(Location.objects.filter(site=site))
    fallback = reverse('location_list')

    if not locations:
        messages.error(request, f"No site named “{site}”.")
        return redirect(safe_next(request, fallback))

    blocked = [loc.name for loc in locations if loc.delete_blockers()]
    if blocked:
        messages.error(
            request,
            f"{site} can't be deleted — these locations have records: "
            f"{', '.join(blocked)}. Archive the site instead.",
        )
        return redirect(safe_next(request, fallback))

    count = len(locations)
    with transaction.atomic():
        Location.objects.filter(site=site).delete()
    messages.success(
        request,
        f"Site {site} deleted with its {count} location{'s' if count != 1 else ''}.",
    )
    return redirect(safe_next(request, fallback))
