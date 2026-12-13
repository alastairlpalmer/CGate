"""Home dashboard views.

The page is six zones (see ``core.dashboard_widgets``). The first response
carries the headline, the yard's figures, the calendar, the Near you map
and the In foal block; Money and the Timeline load afterwards
through their own endpoints so the page paints fast. The data comes from
``core.dashboard``; these views only assemble it.
"""

import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..dashboard import activity as activity_data
from .. import sections, setup_checklist, site_choice
from ..dashboard import attention, board, breeding, dismissals, metrics
from ..dashboard import calendar as calendar_data
from ..dashboard import money as money_data
from ..dashboard import upcoming as upcoming_data
from ..models import BusinessSettings, DashboardPreference, Horse, Location, Owner, SiteSettings
from ..permissions import deny, feature_required, has_feature_access
from ..search import is_fuzzy_match

logger = logging.getLogger(__name__)


def _greeting():
    """Time-of-day greeting for the dashboard subtitle."""
    hour = timezone.localtime().hour
    if hour < 12:
        return "Good morning"
    if hour < 18:
        return "Good afternoon"
    return "Good evening"


def _headline(things, site, sites):
    """The page title is the yard's state, not a greeting."""
    if things == 0:
        if site:
            return f"All clear at {site}"
        return "All clear across the yard" if len(sites) > 1 else "All clear on the yard"
    if things == 1:
        return "1 thing needs doing"
    return f"{things} things need doing"


def _site_context(request, pref):
    """Resolve the site switch.

    ``?site=<name>`` saves the choice on the user's preference; blank, or
    a name that no longer exists, saves All sites. It is the one site
    choice that Locations reads too (core.site_choice). A choice that is
    not a site here (All sites, Locations' No site, none yet) shows every
    site. Returns ``(site, site_names)``.
    """
    names = board.site_names()
    if 'site' in request.GET:
        chosen = request.GET.get('site', '').strip()
        site_choice.save(request.user, chosen if chosen in names else site_choice.ALL, pref=pref)
    site = pref.site if pref.site in names else ''
    return site, names


def near_you_payload(request):
    """The data the nearest-location chip needs, or None when it is off.

    Every active location with a point, every site centre, and the URLs
    the chip links to. Emitted with ``json_script``; the browser does the
    distance maths (static/js/geo.js), so there is no endpoint and no
    fetch. Two queries, only with the feature on and Locations visible.
    """
    if not settings.LOCATION_MAPS_ENABLED:
        return None
    if not has_feature_access(request.user, 'locations'):
        return None
    active = Location.objects.active()
    locations = [
        {'pk': pk, 'name': name, 'site': site, 'lat': float(lat), 'lng': float(lng)}
        for pk, name, site, lat, lng in active.filter(latitude__isnull=False)
        .order_by('site', 'name').values_list('pk', 'name', 'site', 'latitude', 'longitude')
    ]
    counts = {}
    all_pks = []
    for pk, site in active.values_list('pk', 'site'):
        all_pks.append(pk)
        counts[site] = counts.get(site, 0) + 1
    sites = [
        {
            'name': row.site,
            'lat': float(row.latitude) if row.latitude is not None else None,
            'lng': float(row.longitude) if row.longitude is not None else None,
            'radius_m': row.radius_m,
            'count': counts.get(row.site, 0),
        }
        for row in SiteSettings.objects.exclude(site='').order_by('site')
        if row.site in counts
    ]
    return {
        'locations': locations,
        'sites': sites,
        'all_pks': all_pks,
        'near_radius_m': settings.LOCATION_NEAR_RADIUS_M,
        # 'dashboard': the page a site choice stays on (the dashboard, or a
        # section page such as /yard/), for the GPS chip's site link.
        'urls': {'horses': reverse('horse_list'), 'dashboard': request.path},
    }


def near_you_card(request, pref, sites, payload):
    """Everything the Near you card needs, or None when it cannot show.

    The card is one slot filled by two independent ladders (plan 6.7)
    that the browser runs, because the first rung of each is GPS. The
    server settles what it can: the dashboard's chosen site as the
    default (failing that the yard's ``DEFAULT_MAP_SITE``, then the pinned
    location's site, then the site with the most horses), the pinned location, and
    a map payload per site (``map_locations`` — the same shaping as the
    Map tab). With no site to fall back on and no GPS the card hides.
    """
    if payload is None:
        return None
    if not sites:
        return None
    default_site = pref.site if pref.site in sites else board.default_map_site(sites)
    pinned = pref.pinned_location
    if pinned is not None and (pinned.is_archived or pinned.site not in sites):
        pinned = None
    maps = {name: data for name, data in board.map_locations_by_site().items() if name in sites}
    if not default_site:
        # "All sites" with no yard default: the map still shows, so the
        # page keeps its shape. The pinned location's site, else the site
        # with the most horses on it. GPS, in the browser, still comes
        # first; the card names the site it shows.
        if pinned is not None:
            default_site = pinned.site
        elif maps:
            default_site = max(
                sites, key=lambda name: (sum(loc['count'] for loc in maps[name]['locations']), -sites.index(name)))
    return {
        'locations': payload['locations'],
        'sites': payload['sites'],
        'near_radius_m': payload['near_radius_m'],
        'site_names': sites,
        'default_site': default_site,
        'site_counts': {name: maps[name]['total'] for name in sites},
        'unlocated': [
            {'pk': loc['pk'], 'site': name}
            for name in sites for loc in maps[name]['locations'] if not loc['kind']
        ],
        'pinned': {'pk': pinned.pk, 'name': pinned.name, 'site': pinned.site} if pinned else None,
        # True when the site ladder settles without GPS (a chosen site, or one
        # site): the dashboard then lays out around the card from first paint
        # instead of waiting for the browser to say whether it shows.
        'shows_without_gps': bool(default_site) or len(sites) == 1,
        'urls': {'map': reverse('location_list')},
        'maps': maps,
    }


def _empty_context(request):
    """Safe zero-context used when the dashboard view errors out."""
    return {
        'greeting': _greeting(),
        'today': timezone.localdate(),
        'headline': 'Dashboard',
        'error': True,
        'site': '',
        'sites': [],
        'visible': set(),
        'rows': [],
        'summary': {'things': 0, 'overdue': 0, 'today': 0, 'upcoming': 0, 'money': 0, 'health': 0, 'yard': 0},
        'upcoming': None,
        'in_foal': [],
        'metrics': [],
        'departure_ids': [],
    }


@feature_required('dashboard')
def dashboard(request):
    """Main dashboard view. A role that can open only one section opens on
    that section's page instead (core.sections.home_section, plan
    section 8); a site choice in the address goes with it."""
    home = sections.home_section(request.user)
    if home is not None:
        target = reverse(home.url_name)
        return redirect(f'{target}?{request.GET.urlencode()}' if request.GET else target)
    try:
        return _dashboard_inner(request)
    except Exception:
        if settings.DEBUG:
            raise
        logger.exception("Dashboard error")
        return render(request, 'dashboard.html', _empty_context(request))


@feature_required('dashboard')
def section_dashboard(request, section):
    """A section page: the dashboard filtered to one sidebar group
    (core.sections, docs/SECTION_DASHBOARDS_PLAN.md). The role needs the
    dashboard and at least one area of the section."""
    chosen = sections.get(section)
    if chosen is None:
        raise Http404
    if not sections.visible_to(request.user, chosen):
        return deny(request)
    try:
        if chosen.key == 'manage':
            return _manage_page(request, chosen)
        return _dashboard_inner(request, chosen)
    except Exception:
        if settings.DEBUG:
            raise
        logger.exception("Section page error: %s", section)
        context = _empty_context(request)
        context.update(section=chosen.key, section_label=chosen.label)
        return render(request, 'dashboard.html', context)


def _manage_page(request, section):
    """The light Manage page (core.dashboard.manage, plan section 7): the
    figures, then a card for Training and one for Breeding, each only when
    the yard uses it."""
    from ..dashboard import manage as manage_data

    today = timezone.localdate()
    pref = DashboardPreference.get_for(request.user)
    site, sites = _site_context(request, pref)
    items = attention.collect(request.user, site=site, today=today, section=section)
    items, _ = dismissals.without_dismissed(items)
    inbox_items, upcoming_items = attention.split(items, today)
    summary = attention.summary(attention.rows(inbox_items, request.user), upcoming_items, today)
    data = manage_data.build(
        request.user, site=site, today=today, items=items, needs_action=summary['things'])
    return render(request, 'manage.html', {
        **data,
        'today': today,
        'site': site,
        'sites': sites,
        'section': section.key,
        'section_label': section.label,
        'is_home': _is_home(request.user, section),
        # The figures' phone line (partials/dashboard/_yard_counts.html).
        'visible': {'metrics'},
        'metrics_quiet': not any(m['tone'] for m in data['metrics']),
    })


def _section_widgets(user, section):
    """The parts a section page shows: its own list, less the parts the
    role's access or the yard's settings leave out. The dashboard's
    per-person switches in Settings are for the main dashboard only."""
    from ..dashboard_widgets import WIDGETS_BY_KEY, widget_available
    from ..permissions import LEVEL_VIEW
    shown = set()
    for key in section.widgets:
        if key in sections.PAGE_PARTS:
            if has_feature_access(user, sections.PAGE_PARTS[key], LEVEL_VIEW):
                shown.add(key)
        elif (has_feature_access(user, WIDGETS_BY_KEY[key]['feature'], LEVEL_VIEW)
              and widget_available(WIDGETS_BY_KEY[key])):
            shown.add(key)
    return shown


def _scope(request):
    """The section a partial is for (``?section=yard``), or None for the
    main dashboard. A section the role cannot see is a denial."""
    section = sections.get(request.GET.get('section'))
    if section is not None and not sections.visible_to(request.user, section):
        raise PermissionDenied
    return section


def _dashboard_inner(request, section=None):
    today = timezone.localdate()
    pref = DashboardPreference.get_for(request.user)
    visible = pref.visible_keys() if section is None else _section_widgets(request.user, section)
    site, sites = _site_context(request, pref)

    # The headline counts what needs doing, so the list is always read.
    # The calendar shows this month, so the collectors look to its end.
    month = today.replace(day=1)
    items = attention.collect(
        request.user, site=site, today=today,
        horizon_days=max(attention.HORIZON_DAYS, calendar_data.horizon_days(month, today)),
        section=section,
    )
    # What an Administrator dismissed leaves the dashboard, for everyone.
    items, dismissed_count = dismissals.without_dismissed(items)
    inbox_items, upcoming_items = attention.split(items, today)

    rows = attention.rows(inbox_items, request.user)
    summary = attention.summary(rows, upcoming_items, today)

    upcoming = None
    month_calendar = None
    if 'upcoming' in visible:
        upcoming = upcoming_data.build(items, request.user, today)
        month_calendar = calendar_data.build(items, today, month)

    in_foal = []
    if 'in_foal' in visible:
        in_foal = breeding.in_foal(request.user, site=site, today=today)

    yard_metrics = []
    if 'metrics' in visible:
        yard_metrics = metrics.build(
            request.user, site=site, today=today, needs_action=summary['things'],
            in_foal=in_foal if 'in_foal' in visible else None,
            section=section, items=items,
        )

    departure_ids = [
        str(item.horse_id) for item in inbox_items
        if item.kind == 'departure' and item.horse_id is not None
    ]

    near_you = near_you_payload(request)
    near_you_card_data = None
    near_you_maps = {}
    if 'near_you' in visible:
        near_you_card_data = near_you_card(request, pref, sites, near_you)
        if near_you_card_data:
            # The maps are rendered by the compact partials, each with its
            # own json_script; keep them out of the card's JSON or every
            # parcel is sent twice.
            near_you_maps = near_you_card_data.pop('maps')

    context = {
        'greeting': _greeting(),
        'today': today,
        'headline': _headline(summary['things'], site, sites),
        'site': site,
        'sites': sites,
        'visible': visible,
        'rows': rows,
        'can_dismiss': dismissals.can_dismiss(request.user),
        'dismissed_count': dismissed_count,
        'summary': summary,
        'upcoming': upcoming,
        'calendar': month_calendar,
        'in_foal': in_foal,
        'metrics': yard_metrics,
        # No figure needs a look: a phone then shows no strip of figures.
        'metrics_quiet': not any(m['tone'] for m in yard_metrics),
        'departure_ids': departure_ids,
        'near_you': near_you,
        'near_you_card': near_you_card_data,
        'near_you_maps': near_you_maps,
        # A section page (core.sections): its key and name, '' on the
        # main dashboard. The template names the page by it, and the parts
        # that load later ask for the same section.
        'section': section.key if section else '',
        'section_label': section.label if section else '',
        # The person's home page: the main dashboard, or the one section
        # page a one-section role opens on. The install card shows there.
        'is_home': _is_home(request.user, section),
        # A new yard's setup checklist (core/setup_checklist.py): the main
        # dashboard only, while the yard is in its trial.
        'setup_steps': setup_checklist.steps(request) if section is None else None,
    }
    return render(request, 'dashboard.html', context)


@login_required
@require_POST
@feature_required('settings', 'full')
def setup_checklist_hide(request):
    """Hide the setup checklist for the yard (an Administrator)."""
    business = BusinessSettings.get_settings()
    business.setup_checklist_hidden = True
    business.save(update_fields=['setup_checklist_hidden'])
    messages.success(request, "The setup list is hidden. Settings has each part.")
    return redirect('dashboard')


def _is_home(user, section):
    """True when the page is the person's home page (core.sections.home_section)."""
    if section is None:
        return True
    home = sections.home_section(user)
    return home is not None and home.key == section.key


@login_required
@require_POST
def attention_dismiss(request):
    """Dismiss Needs action items from the dashboard. Administrators only."""
    if not dismissals.can_dismiss(request.user):
        raise PermissionDenied
    made = dismissals.dismiss(request.POST.getlist('item'), request.user)
    if made:
        from notifications.centre import resync_soon
        resync_soon()
        messages.success(
            request,
            "Dismissed. It no longer shows on the dashboard for anyone."
            if made == 1 else
            f"Dismissed {made} items. They no longer show on the dashboard for anyone.",
        )
    # Back to the page the button was on: a section page, or the main dashboard.
    section = sections.get(request.POST.get('section'))
    if section is not None and sections.visible_to(request.user, section):
        return redirect(section.url_name)
    return redirect('dashboard')


@login_required
@require_POST
def attention_restore(request):
    """Bring every dismissed item back. Administrators only."""
    if not dismissals.can_dismiss(request.user):
        raise PermissionDenied
    if dismissals.restore_all():
        from notifications.centre import resync_soon
        resync_soon()
        messages.success(request, "Dismissed items are back on the dashboard.")
    return redirect('dashboard')


@feature_required('dashboard')
def dashboard_calendar(request):
    """HTMX partial: the calendar card for another month, or another day.
    ``?section=yard`` is the calendar of a section page."""
    pref = DashboardPreference.get_for(request.user)
    section = _scope(request)
    if section is None and 'upcoming' not in pref.visible_keys():
        return HttpResponse('')
    today = timezone.localdate()
    month = calendar_data.parse_month(request.GET.get('month'), today)
    selected = calendar_data.parse_day(request.GET.get('day'), month)
    site = pref.site if pref.site in board.site_names() else ''
    items = attention.collect(
        request.user, site=site, today=today,
        horizon_days=max(attention.HORIZON_DAYS, calendar_data.horizon_days(month, today)),
        section=section,
    )
    items, _ = dismissals.without_dismissed(items)
    return render(request, 'partials/dashboard/calendar.html', {
        'section': section.key if section else '',
        'calendar': calendar_data.build(items, today, month, selected),
        'upcoming': upcoming_data.build(items, request.user, today),
        'can_dismiss': dismissals.can_dismiss(request.user),
        'today': today,
        # A phone opens the card as a list of the next 7 days. Someone who
        # chose a day or a month is using the grid, so it stays open.
        'grid_open': 'month' in request.GET or 'day' in request.GET,
    })


@feature_required('dashboard')
def dashboard_money(request):
    """HTMX partial: the month's billing position, loaded after first paint."""
    pref = DashboardPreference.get_for(request.user)
    if 'money' not in pref.visible_keys():
        return HttpResponse('')
    today = timezone.localdate()
    return render(request, 'partials/dashboard/money.html', {
        'money': money_data.snapshot(request.user, today=today),
        'today': today,
    })


@feature_required('dashboard')
def dashboard_activity(request):
    """HTMX partial: the Timeline, loaded after first paint.
    ``?section=yard`` reads only that section's records."""
    pref = DashboardPreference.get_for(request.user)
    section = _scope(request)
    if section is None and 'activity' not in pref.visible_keys():
        return HttpResponse('')
    today = timezone.localdate()
    # The saved choice can be All sites ('_all'), No site ('_none') or a
    # site that has gone: only a site that exists narrows the Timeline,
    # as it does the rest of the dashboard (core.site_choice).
    site = pref.site if pref.site in board.site_names() else ''
    days = activity_data.recent(
        request.user, site=site, today=today, limit=TIMELINE_ROWS, max_rows=TIMELINE_ROWS,
        sources=section.timeline if section else None)
    return render(request, 'partials/dashboard/activity.html', {
        'days': days,
        'groups': activity_data.groups(days),
        'folded_count': _fold_activity(days),
        'site': site,
    })


# The Timeline is as tall as the calendar and map beside it and scrolls,
# so it reads further back than the old card. The first ACTIVITY_SHOWN
# rows show; the rest fold behind "Show N earlier changes".
TIMELINE_ROWS = 30
ACTIVITY_SHOWN = 14


def _fold_activity(days, shown=ACTIVITY_SHOWN):
    """Mark every event after the first ``shown`` as ``folded``, and a day
    as folded when all its events are. Returns how many are folded.

    The card shows the newest changes and a "Show all" button for the rest,
    so a busy week cannot make it far taller than the cards beside it
    (UX plan D4).
    """
    seen = 0
    for day in days:
        for event in day['events']:
            event.folded = seen >= shown
            seen += 1
        day['folded'] = all(event.folded for event in day['events'])
    return max(seen - shown, 0)


# ── Quick find ──────────────────────────────────────────────────────────────

QUICK_FIND_MIN_CHARS = 2
QUICK_FIND_PER_GROUP = 4


def _find(queryset, query, fields, columns, key=None):
    """Rows of ``queryset`` matching ``query``, best effort then typo-tolerant.

    The database answers the common case: someone typing "bel" wants Bella,
    and SQL can find that without waking Python. Only when that comes up
    short do we scan every row with difflib — the path that catches
    "alihnter" for ALIHUNTER, and the one that costs real time once a yard
    has thousands of records.
    """
    def rows(qs):
        return [dict(zip(columns, values)) for values in qs.values_list(*columns)]

    exact = Q()
    for field in fields:
        exact |= Q(**{f'{field}__icontains': query})
    found = rows(queryset.filter(exact)[:QUICK_FIND_PER_GROUP * 3])

    # Fuzzy only rescues a query the database could not answer at all.
    # Falling back whenever there were merely "few" matches meant the scan
    # ran on nearly every keystroke, since most searches have one or two
    # hits — and a row containing what you typed beats one that resembles
    # it anyway.
    if not found:
        found = [
            row for row in rows(queryset)
            if any(is_fuzzy_match(query, row[field]) for field in fields)
        ]

    if key:
        found.sort(key=key)
    return found[:QUICK_FIND_PER_GROUP]


@login_required
def quick_find(request):
    """HTMX partial: typo-tolerant search across horses, owners and locations,
    plus invoices by number and health records by what they are about.

    Runs on every keystroke from the app bar, so the database does the
    obvious matching first and difflib only picks up what it missed — see
    ``_find``.

    Logging in is the only gate. It used to need the dashboard feature,
    from when this was the dashboard's own search — which left a role with
    the dashboard hidden looking at a search box in the app bar that
    silently did nothing. Each group below is gated on its own area, so
    nothing leaks either way.
    """
    query = request.GET.get('q', '').strip()
    if len(query) < QUICK_FIND_MIN_CHARS:
        return HttpResponse('')

    from ..permissions import has_feature_access

    # Include departed horses (labelled) — searching by name for a horse
    # that left last month should still find its record. Groups the user's
    # role can't view are skipped entirely so hidden areas don't leak here.
    horses = []
    if has_feature_access(request.user, 'horses'):
        horses = _find(
            Horse.objects.all(), query, ('name', 'registered_name'),
            ('pk', 'name', 'is_active', 'registered_name'),
            key=lambda h: not h['is_active'],  # active horses first
        )

    owners = []
    if has_feature_access(request.user, 'owners'):
        # Archived owners last, and labelled: they used to come first and
        # push active owners out of the four places.
        owners = _find(
            Owner.objects.order_by('is_archived', 'name'), query, ('name',),
            ('pk', 'name', 'is_archived'),
            key=lambda o: o['is_archived'],
        )

    locations = []
    if has_feature_access(request.user, 'locations'):
        locations = _find(
            Location.objects.active(), query, ('name', 'site'),
            ('pk', 'name', 'site'),
        )

    has_digit = any(ch.isdigit() for ch in query)

    # A horse by the number on its passport or microchip: the vet reads a
    # chip and the yard needs to know whose it is. Four characters with a
    # digit, so a name search does not pay for it.
    if has_feature_access(request.user, 'horses') and has_digit and len(query) >= 4:
        seen = {h['pk'] for h in horses}
        compact = query.replace(' ', '')
        by_number = Horse.objects.filter(
            Q(microchip__icontains=compact) | Q(passport_number__icontains=compact)
            | Q(ueln__icontains=compact)
        ).order_by('-is_active', 'name').values('pk', 'name', 'is_active', 'microchip', 'ueln')
        for row in by_number[:QUICK_FIND_PER_GROUP]:
            if row['pk'] in seen or len(horses) >= QUICK_FIND_PER_GROUP:
                continue
            chip, ueln = (row.pop('microchip') or '').lower(), (row.pop('ueln') or '').lower()
            row['matched'] = ('Microchip' if compact.lower() in chip
                              else 'UELN' if compact.lower() in ueln else 'Passport')
            horses.append(row)

    # A horse by where it is stabled: "top barn 7" is how a yard says it.
    # The last word is the stable, the words before it the barn.
    if (
        settings.BARNS_ENABLED and ' ' in query
        and has_feature_access(request.user, 'horses')
        and has_feature_access(request.user, 'locations')
    ):
        from ..models import StableStay
        barn_words, _space, label = query.rpartition(' ')
        barn_words = barn_words.strip()
        if barn_words.lower().endswith(' stable'):
            barn_words = barn_words[:-len(' stable')].strip()
        if len(barn_words) >= 2 and label:
            seen = {h['pk'] for h in horses}
            stays = StableStay.objects.filter(
                end_date__isnull=True, horse__is_active=True,
                stable__label__iexact=label,
                stable__location__name__icontains=barn_words,
                stable__location__is_archived=False,
            ).select_related('horse', 'stable__location').order_by('horse__name')
            for stay in stays[:QUICK_FIND_PER_GROUP]:
                if stay.horse_id in seen or len(horses) >= QUICK_FIND_PER_GROUP:
                    continue
                horses.append({
                    'pk': stay.horse_id, 'name': stay.horse.name, 'is_active': True,
                    'matched': f'{stay.stable.location.name} · {stay.stable.label}',
                })

    # An invoice by its number. Numbers only: an owner's name already
    # finds the owner, whose page lists their invoices.
    invoices = []
    if has_digit and has_feature_access(request.user, 'invoices'):
        from invoicing.models import Invoice
        invoices = list(
            Invoice.objects.filter(invoice_number__icontains=query.replace(' ', ''))
            .order_by('-period_end', '-pk')
            .values('pk', 'invoice_number', 'owner__name', 'status')[:QUICK_FIND_PER_GROUP]
        )
        labels = dict(Invoice._meta.get_field('status').choices)
        for row in invoices:
            row['status_label'] = labels.get(row['status'], row['status'])

    # Health records by what they are about: a condition's name, or the
    # reason for a vet visit. Each opens the horse it belongs to.
    records = []
    if len(query) >= 3 and has_feature_access(request.user, 'health'):
        from health.models import MedicalCondition, VetVisit
        for row in (
            MedicalCondition.objects.filter(name__icontains=query, horse__is_active=True)
            .order_by('status', 'horse__name')
            .values('horse_id', 'horse__name', 'name')[:QUICK_FIND_PER_GROUP]
        ):
            records.append({'horse_pk': row['horse_id'], 'horse': row['horse__name'], 'what': row['name'], 'kind': 'Condition'})
        if len(records) < QUICK_FIND_PER_GROUP:
            for row in (
                VetVisit.objects.filter(reason__icontains=query, horse__is_active=True)
                .order_by('-date')
                .values('horse_id', 'horse__name', 'reason', 'date')[:QUICK_FIND_PER_GROUP - len(records)]
            ):
                records.append({
                    'horse_pk': row['horse_id'], 'horse': row['horse__name'], 'what': row['reason'],
                    'kind': 'Vet visit', 'date': row['date'],
                })

    return render(request, 'partials/dashboard/quick_find_results.html', {
        'query': query,
        'horses': horses,
        'owners': owners,
        'locations': locations,
        'invoices': invoices,
        'records': records,
        'has_results': bool(horses or owners or locations or invoices or records),
    })
