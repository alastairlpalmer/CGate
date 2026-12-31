"""What needs doing on the yard, as one list.

This is the single source of truth for "needs attention". The home dashboard
renders it as the Needs action inbox, the Next 14 days strip and the
headline count; the Health overview renders the health kinds as its Action
Required and Coming Up lists. Because both pages call the same collectors,
they can never disagree about what is overdue.

Every collector is gated on the requesting user's feature access, so a role
with Invoices hidden never sees (or queries) an invoice. Items know which
location and site their horse stands on, so the dashboard's site switch can
narrow the list.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from urllib.parse import urlencode
from decimal import Decimal

from django.db.models import (
    Count, DecimalField, Exists, ExpressionWrapper, F, Min, OuterRef, Q, Sum, Value,
)
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone

from ..permissions import LEVEL_FULL, LEVEL_VIEW, has_feature_access
from core.templatetags.ui_extras import gbp

HORIZON_DAYS = 14

# Ordered most urgent first. ``info`` is for rows that need a decision but
# have no date (a high egg count, low feed stock).
SEVERITY_ORDER = {'overdue': 0, 'due': 1, 'info': 2}

# Kinds that belong in the inbox whatever their date: they have no natural
# "day" and would otherwise never surface.
INBOX_ALWAYS = frozenset({
    'egg_count', 'document', 'departure', 'feed', 'rate', 'capacity', 'training_no_work', 'charge_request',
    'certificate', 'owner_update', 'door_tags',
})

# Kinds the health bulk form can record for several horses at once.
BULK_ACTION_TYPES = {
    'vaccination': 'vaccination',
    'farrier': 'farrier',
    # A yard worms its horses together, so a day's doses are one job
    # with one form, the same way a farrier's morning is one booking.
    'worming': 'worming',
}

# Which tab of the health dashboard a grouped row opens. Named per kind
# rather than decided with an either/or: when worming joined the bulk
# kinds, an either/or sent its row to the vaccination tab.
def _health_tab_url(tab):
    # The farrier tab has its own address, /health/farrier/.
    if tab == 'farrier':
        return reverse('health_dashboard') + '?type=farrier'
    from health.views import health_tab_url
    return health_tab_url(tab)


VISIT_ROW_TAB = {
    'vaccination': 'vaccinations',
    'farrier': 'farrier',
    'worming': 'worming',
}

# How many horses a grouped row names before it counts the rest. Twelve
# names is a wall of text on a phone and tells you no more than three and
# a number does.
TITLE_NAMES = 3

KIND_LABELS = {
    'vaccination': 'Vaccination',
    'farrier': 'Farrier',
    'worming': 'Worming',
    'vet': 'Vet follow-up',
    'egg_count': 'Egg count',
    'ehv': 'EHV vaccination',
    'foal': 'Foal due',
    'scan': 'Pregnancy scan',
    'foal_check': 'Newborn check',
    'foal_passport': 'Foal passport',
    'document': 'Document',
    'departure': 'Departure to confirm',
    'departure_expected': 'Expected departure',
    'invoice': 'Invoice',
    'charge_request': 'Charge requests',
    'owner_update': 'Owner updates',
    'door_tags': 'Door tags',
    'certificate': 'Staff certificate',
    'feed': 'Feed stock',
    'capacity': 'Over capacity',
    'calendar': 'Calendar item',
    'rate': 'Rate to check',
    'training_board': 'Lot board',
    'training_unconfirmed': 'Lot not confirmed',
    'training_no_work': 'No work',
    'training_review': 'Review due',
}

CATEGORY_OF_KIND = {
    'vaccination': 'health', 'farrier': 'health', 'vet': 'health',
    'worming': 'health',
    'egg_count': 'health', 'ehv': 'health',
    'foal': 'yard', 'departure': 'yard', 'departure_expected': 'yard',
    'scan': 'health', 'foal_check': 'health', 'foal_passport': 'documents',
    'feed': 'yard',
    'capacity': 'yard',
    'calendar': 'yard',
    'training_board': 'yard', 'training_unconfirmed': 'yard', 'training_no_work': 'yard',
    'training_review': 'yard',
    'rate': 'money',
    'document': 'documents',
    'invoice': 'money',
    'charge_request': 'money',
    'owner_update': 'yard',
    'door_tags': 'yard',
    'certificate': 'documents',
}


@dataclass
class Action:
    """One button on an item row.

    ``popup_title`` set: the link opens in the pop-up sheet (hx-get).
    ``method == 'post'``: rendered as a one-click form (confirm, mark paid).
    Otherwise a plain link.
    """

    label: str
    url: str
    popup_title: str = ''
    method: str = 'get'
    style: str = 'ghost'  # 'primary' | 'ghost'


@dataclass
class AttentionItem:
    kind: str
    severity: str
    title: str
    detail: str
    url: str
    due_date: date | None = None
    delta: int | None = None  # days from today; negative = overdue
    horse: object = None
    horse_id: int | None = None
    location: str = ''
    site: str = ''
    amount: Decimal | None = None
    actions: list = field(default_factory=list)
    key: str = ''

    @property
    def category(self):
        return CATEGORY_OF_KIND.get(self.kind, 'yard')

    @property
    def label(self):
        return KIND_LABELS.get(self.kind, self.kind)

    @property
    def is_overdue(self):
        return self.severity == 'overdue'

    @property
    def sort_key(self):
        return (SEVERITY_ORDER[self.severity], self.due_date or date.max, self.title.lower())


@dataclass
class Row:
    """A rendered inbox row: one horse, one shared visit, or one loose item."""

    kind: str  # 'horse' | 'visit' | 'single'
    severity: str
    title: str
    subtitle: str
    items: list
    url: str = ''
    horse: object = None
    horses: list = field(default_factory=list)
    action: Action | None = None
    key: str = ''

    @property
    def due_date(self):
        dates = [i.due_date for i in self.items if i.due_date]
        return min(dates) if dates else None

    @property
    def sort_key(self):
        return (SEVERITY_ORDER[self.severity], self.due_date or date.max, self.title.lower())


class _Context:
    """Per-call state shared by the collectors: dates, access, placements."""

    def __init__(self, user, today, horizon_days, horse_id=None):
        self.user = user
        self.horse_id = horse_id
        self.today = today
        self.horizon = today + timedelta(days=horizon_days)
        self._placements = None

    def can(self, feature, level=LEVEL_VIEW):
        return has_feature_access(self.user, feature, level)

    def of_horse(self, records):
        """``records`` of the one horse asked for, or all of them."""
        return records if self.horse_id is None else records.filter(horse_id=self.horse_id)

    @property
    def placements(self):
        """``{horse_id: (location name, site)}`` for every open placement."""
        if self._placements is None:
            from ..models import Placement
            self._placements = {
                horse_id: (name, site)
                for horse_id, name, site in self.of_horse(Placement.objects.filter(
                    end_date__isnull=True, horse__is_active=True,
                )).values_list('horse_id', 'location__name', 'location__site')
            }
        return self._placements

    def where(self, horse_id):
        return self.placements.get(horse_id, ('', ''))

    def severity_for(self, due):
        if due is None:
            return 'info'
        return 'overdue' if due < self.today else 'due'

    def delta(self, due):
        return (due - self.today).days if due else None

    def horse_item(self, kind, horse, *, due, detail, actions=(), amount=None, key=''):
        location, site = self.where(horse.pk)
        return AttentionItem(
            kind=kind,
            severity=self.severity_for(due),
            title=horse.name,
            detail=detail,
            url=reverse('horse_detail', args=[horse.pk]),
            due_date=due,
            delta=self.delta(due),
            horse=horse,
            horse_id=horse.pk,
            location=location,
            site=site,
            amount=amount,
            actions=list(actions),
            key=key or f'{kind}-{horse.pk}',
        )

    def record_action(self, url_name, horse, label, popup_title, primary=False, vaccination_type=None):
        """The pop-up quick action shared by the health kinds.

        ``vaccination_type``: the pk of the type that is due. The form then
        starts with it. Without it the form starts at flu, and a save
        leaves the vaccination that is due on the list.
        """
        query = f'?horse={horse.pk}'
        if vaccination_type:
            query += f'&vaccination_type={vaccination_type}'
        return Action(
            label=label,
            url=reverse(url_name) + query,
            popup_title=f'{popup_title} for {horse.name}',
            style='primary' if primary else 'ghost',
        )


# ── Collectors ───────────────────────────────────────────────────────────────

def _vaccinations(ctx):
    from health.models import Vaccination, current_vaccinations

    # A course dose (V1, V2, booster) has a window for the next one. It is
    # listed from the day the window opens, not only near the deadline: the
    # owner reminder goes out then, and a dose before it does not count.
    qs = current_vaccinations(ctx.of_horse(Vaccination.objects).filter(
        horse__is_active=True,
        next_due_date__isnull=False,
    ).filter(
        Q(next_due_date__lte=ctx.horizon) | Q(due_from__lte=ctx.horizon)
    )).filter(
        # An inactive type is no longer given at the yard: not due.
        vaccination_type__is_active=True,
    ).select_related('horse', 'vaccination_type').order_by('next_due_date')
    full = ctx.can('health', LEVEL_FULL)
    items = []
    for vax in qs:
        deadline = vax.next_due_date
        opens = vax.due_from
        waiting = opens is not None and opens > ctx.today
        # Before the window opens the row is dated by its opening day (so
        # the 14-day strip shows it then); once open, by the deadline.
        due = opens if waiting else deadline
        detail = f'Vaccination · {vax.vaccination_type.name}'
        if opens is not None:
            dose = vax.next_dose_label or 'Next dose'
            if waiting:
                detail += f' · {dose} not before {_short(opens)}, due by {_short(deadline)}'
            else:
                detail += f' · {dose} due by {_short(deadline)}'
        actions = []
        if full:
            actions.append(ctx.record_action(
                'vaccination_create', vax.horse, 'Record vaccination', 'Record vaccination',
                primary=deadline < ctx.today, vaccination_type=vax.vaccination_type_id,
            ))
        items.append(ctx.horse_item(
            'vaccination', vax.horse, due=due,
            detail=detail,
            actions=actions, key=f'vaccination-{vax.pk}',
        ))
    return items


def _short(day):
    """'9 Dec': a date in the same short form the rows use."""
    return f'{day.day} {day:%b}'



def _farrier(ctx):
    from health.models import FarrierVisit, current_farrier_visits

    qs = current_farrier_visits(ctx.of_horse(FarrierVisit.objects).filter(
        horse__is_active=True,
        next_due_date__isnull=False,
        next_due_date__lte=ctx.horizon,
    )).select_related('horse').order_by('next_due_date')
    full = ctx.can('health', LEVEL_FULL)
    items = []
    for visit in qs:
        due = visit.next_due_date
        actions = []
        if full:
            actions.append(ctx.record_action(
                'farrier_create', visit.horse, 'Record farrier visit', 'Record farrier visit',
                primary=due < ctx.today,
            ))
        items.append(ctx.horse_item(
            'farrier', visit.horse, due=due,
            detail=f'Farrier · {visit.get_work_done_display()}',
            actions=actions, key=f'farrier-{visit.pk}',
        ))
    return items


def _vet_follow_ups(ctx):
    from django.db.models import Exists, OuterRef

    from health.models import VetVisit

    # A follow-up is done once the horse has another vet visit on or after
    # its date. Without this check every follow-up ever recorded stayed
    # "overdue" for ever.
    seen_since = VetVisit.objects.filter(
        horse_id=OuterRef('horse_id'),
        date__gte=OuterRef('follow_up_date'),
    ).exclude(pk=OuterRef('pk'))
    qs = ctx.of_horse(VetVisit.objects).filter(
        horse__is_active=True,
        follow_up_date__isnull=False,
        follow_up_date__lte=ctx.horizon,
        # Cleared from the Due list by a person: done, or not needed.
        follow_up_cleared=False,
    ).exclude(Exists(seen_since)).select_related('horse').order_by('follow_up_date')
    full = ctx.can('health', LEVEL_FULL)
    items = []
    for visit in qs:
        due = visit.follow_up_date
        reason = (visit.reason or '').strip()
        actions = []
        if full:
            actions.append(ctx.record_action(
                'vet_visit_create', visit.horse, 'Record vet visit', 'Record vet visit',
                primary=due < ctx.today,
            ))
            actions.append(Action(
                label='Clear', url=reverse('vet_follow_up_clear', args=[visit.pk]), method='post',
            ))
        items.append(ctx.horse_item(
            'vet', visit.horse, due=due,
            detail='Vet follow-up' + (f' · {reason[:60]}' if reason else ''),
            actions=actions, key=f'vet-{visit.pk}',
        ))
    return items


def _standing_egg_counts(ctx):
    """The latest high egg count per horse that has not been answered.

    Over 200 EPG in the last 90 days, with no worming treatment recorded
    on or after the test. Shared with ``_worming``: a horse the yard has
    already been told to worm does not also need telling that its routine
    interval has come round.
    """
    from health.models import WormEggCount, WormingTreatment

    cached = getattr(ctx, '_standing_eggs', None)
    if cached is not None:
        return cached

    since = ctx.today - timedelta(days=90)
    counts = ctx.of_horse(WormEggCount.objects).filter(
        horse__is_active=True, date__gte=since,
        count__gte=WormEggCount.TREATMENT_THRESHOLD,
    ).select_related('horse').order_by('-date', '-pk')
    if not counts:
        ctx._standing_eggs = {}
        return {}
    treated = defaultdict(list)
    for horse_id, treated_on in ctx.of_horse(WormingTreatment.objects).filter(
        horse__is_active=True, date__gte=since,
    ).values_list('horse_id', 'date'):
        treated[horse_id].append(treated_on)

    standing = {}
    for ec in counts:
        if ec.horse_id in standing:
            continue
        if any(d >= ec.date for d in treated.get(ec.horse_id, ())):
            continue
        standing[ec.horse_id] = ec
    ctx._standing_eggs = standing
    return standing


def _worming(ctx):
    """Routine worming that has come round.

    WormingTreatment carries the date the next dose is due — thirteen
    weeks after the last one unless the yard says otherwise — and until
    now nothing read it. A horse already flagged by an egg count is left
    to that: it is the sharper reason to worm the same horse, and it
    already carries the same button.
    """
    from health.models import WormingTreatment, current_worming_treatments

    qs = current_worming_treatments(ctx.of_horse(WormingTreatment.objects).filter(
        horse__is_active=True,
        next_due_date__isnull=False,
        next_due_date__lte=ctx.horizon,
    )).select_related('horse').order_by('next_due_date')
    flagged = set(_standing_egg_counts(ctx))
    full = ctx.can('health', LEVEL_FULL)
    items = []
    for treatment in qs:
        if treatment.horse_id in flagged:
            continue
        due = treatment.next_due_date
        product = (treatment.product_name or '').strip()
        actions = []
        if full:
            actions.append(ctx.record_action(
                'worming_create', treatment.horse, 'Record dose', 'Record worming',
                primary=due < ctx.today,
            ))
        items.append(ctx.horse_item(
            'worming', treatment.horse, due=due,
            detail='Worming' + (f' · last was {product}' if product else ''),
            actions=actions, key=f'worming-{treatment.pk}',
        ))
    return items


def _egg_counts(ctx):
    """High counts (over 200 EPG) in the last 90 days, latest per horse,
    dropped once a worming treatment is recorded on or after the test."""
    full = ctx.can('health', LEVEL_FULL)
    items = []
    for ec in _standing_egg_counts(ctx).values():
        actions = []
        if full:
            actions.append(ctx.record_action(
                'worming_create', ec.horse, 'Record worming', 'Record worming',
                primary=True,
            ))
        items.append(ctx.horse_item(
            'egg_count', ec.horse, due=None,
            detail=f'Egg count {ec.count} EPG on {ec.date:%-d %b}',
            actions=actions, key=f'egg-{ec.pk}',
        ))
    return items


def _breeding(ctx):
    """EHV jabs inside their window and foals due, for mares in foal.

    The EHV window (14 days before to 7 days after months 5, 7 and 9 from
    covering) is the one the reminder email uses, so the page and the inbox
    agree with what the owner was told.
    """
    from health.models import BreedingRecord, VaccinationType

    records = list(BreedingRecord.objects.filter(
        status__in=BreedingRecord.ACTIVE_STATUSES, mare__is_active=True,
    ).select_related('mare'))
    health_full = ctx.can('health', LEVEL_FULL)
    breeding_full = ctx.can('breeding', LEVEL_FULL)
    include_ehv = ctx.can('health')
    # Read once for every mare, when the first dose is due: the doses that
    # were given, and the type to record (BreedingRecord.ehv_dates_given
    # counts a type with EHV in its name).
    ehv_given = ehv_type = None
    items = []
    for record in records:
        mare = record.mare
        # Scans: the 14-day scan 14 days after the last covering, the
        # heartbeat scan 28 days after it. Shown from the day they fall due.
        scan_due = None
        next_scan = record.next_scan
        if next_scan == '14-day':
            scan_due = (record.date_covered + timedelta(days=SCAN_14_DAYS), '14-day scan')
        elif next_scan == 'heartbeat':
            scan_due = (record.date_covered + timedelta(days=SCAN_HEARTBEAT_DAYS), 'Heartbeat scan')
        if scan_due and scan_due[0] <= ctx.horizon:
            due, label = scan_due
            actions = []
            if breeding_full:
                actions.append(Action(
                    label='Scan result', url=reverse('breeding_scan', args=[record.pk]),
                    popup_title=f'Scan result for {mare.name}',
                    style='primary' if due <= ctx.today else 'ghost',
                ))
            items.append(ctx.horse_item(
                'scan', mare, due=due,
                detail=f'{label} · covered {record.date_covered:%d %b}',
                actions=actions, key=f'scan-{record.pk}',
            ))
        if record.status != BreedingRecord.Status.CONFIRMED:
            continue
        if include_ehv:
            done = None
            for month, due in sorted(record.ehv_vaccination_dates.items()):
                if due - timedelta(days=14) <= ctx.today <= due + timedelta(days=7):
                    if done is None:
                        if ehv_given is None:
                            ehv_given = BreedingRecord.ehv_dates_given(records)
                            ehv_type = VaccinationType.objects.filter(
                                name__icontains='EHV', is_active=True,
                            ).order_by('pk').values_list('pk', flat=True).first()
                        done = record.ehv_months_done(ehv_given.get(record.mare_id, ()))
                    if month in done:
                        continue
                    actions = []
                    if health_full:
                        actions.append(ctx.record_action(
                            'vaccination_create', mare, 'Record vaccination', 'Record EHV vaccination',
                            primary=due < ctx.today, vaccination_type=ehv_type,
                        ))
                    items.append(ctx.horse_item(
                        'ehv', mare, due=due,
                        detail=f'EHV vaccination · month {month} of pregnancy',
                        actions=actions, key=f'ehv-{record.pk}-{month}',
                    ))
        due = record.date_foal_due
        if due and due <= ctx.horizon:
            overdue = due < ctx.today
            actions = []
            if breeding_full:
                actions.append(Action(
                    label='Record foaling',
                    url=reverse('breeding_foaling', args=[record.pk]),
                    popup_title=f'Record foaling for {mare.name}',
                    style='primary' if overdue else 'ghost',
                ))
            items.append(ctx.horse_item(
                'foal', mare, due=due,
                detail=(
                    'Foal due date passed · record the foaling'
                    if overdue else f'Foal due · by {record.stallion_name}'
                    if record.stallion_name else 'Foal due'
                ),
                actions=actions, key=f'foal-{record.pk}',
            ))
    items.extend(_foals(ctx))
    return items


# Pregnancy scan timing from the last covering, and the foal deadlines.
SCAN_14_DAYS = 14
SCAN_HEARTBEAT_DAYS = 28
FOAL_CHECK_DAYS = 1
FOAL_PASSPORT_MONTHS = 6


def _foals(ctx):
    """This season's foals: a newborn vet check within a day of birth, and
    the passport and microchip due six months from birth."""
    from ..models import Horse
    from health.models import VetVisit

    season_start = ctx.today - timedelta(days=FOAL_PASSPORT_MONTHS * 31 + 7)
    foals = Horse.objects.filter(
        is_active=True, birth_record__isnull=False, date_of_birth__gte=season_start,
    ).annotate(
        checked=Exists(VetVisit.objects.filter(
            horse=OuterRef('pk'), date__gte=OuterRef('date_of_birth'),
        )),
    ).distinct()
    health_full = ctx.can('health', LEVEL_FULL)
    horses_full = ctx.can('horses', LEVEL_FULL)
    items = []
    for foal in foals:
        dob = foal.date_of_birth
        check_due = dob + timedelta(days=FOAL_CHECK_DAYS)
        if not foal.checked and check_due <= ctx.horizon and ctx.can('health'):
            actions = []
            if health_full:
                actions.append(ctx.record_action(
                    'vet_visit_create', foal, 'Record vet visit', f'Vet visit for {foal.name}',
                    primary=True,
                ))
            items.append(ctx.horse_item(
                'foal_check', foal, due=check_due,
                detail='Newborn vet check · IgG and first examination',
                actions=actions, key=f'foal-check-{foal.pk}',
            ))
        if not foal.has_passport and ctx.can('horses'):
            passport_due = _add_months(dob, FOAL_PASSPORT_MONTHS)
            if passport_due <= ctx.horizon + timedelta(days=30):
                actions = []
                if horses_full:
                    actions.append(Action(
                        label='Add passport', url=reverse('horse_photo_add', args=[foal.pk]) + '?category=passport',
                        popup_title=f'Add passport for {foal.name}',
                        style='primary' if passport_due <= ctx.today else 'ghost',
                    ))
                items.append(ctx.horse_item(
                    'foal_passport', foal, due=passport_due,
                    detail=f'Passport and microchip · within 6 months of birth ({dob:%d %b %Y})',
                    actions=actions, key=f'foal-passport-{foal.pk}',
                ))
    return items


def _add_months(day, months):
    month = day.month - 1 + months
    year = day.year + month // 12
    month = month % 12 + 1
    import calendar
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def _documents(ctx):
    """Passports, insurance and other documents expired or expiring within
    30 days. The yard gets an email for these; the inbox is where they get
    dealt with."""
    from ..models import Document, documents_needing_renewal

    qs = documents_needing_renewal(Document.objects.filter(
        expiry_date__isnull=False,
        expiry_date__lte=ctx.today + timedelta(days=30),
    ), today=ctx.today).select_related('horse', 'owner').order_by('expiry_date')
    # An owner's documents follow Owners access (as their files do).
    owners_ok = ctx.can('owners')
    items = []
    for doc in qs:
        if not doc.horse_id and not owners_ok:
            continue
        due = doc.expiry_date
        if doc.horse_id:
            location, site = ctx.where(doc.horse_id)
            subject = doc.horse.name
            url = reverse('horse_detail', args=[doc.horse_id])
        else:
            location, site = '', ''
            subject = doc.owner.name if doc.owner_id else ''
            url = reverse('owner_detail', args=[doc.owner_id]) if doc.owner_id else reverse('horse_list')
        state = 'expired' if due < ctx.today else 'expires'
        items.append(AttentionItem(
            kind='document',
            severity=ctx.severity_for(due),
            title=subject or doc.title,
            detail=f'{doc.get_doc_type_display()} {state} · {doc.title}',
            url=url,
            due_date=due,
            delta=ctx.delta(due),
            horse=doc.horse if doc.horse_id else None,
            horse_id=doc.horse_id,
            location=location,
            site=site,
            key=f'document-{doc.pk}',
        ))
    return items


def _departures_to_confirm(ctx):
    """Horses still flagged active whose last placement has ended.

    A horse with an open placement must never appear here: every move
    leaves a closed placement behind, and confirming those rows would
    depart horses that are still on the yard.
    """
    from ..models import Placement

    has_open = Placement.objects.filter(horse=OuterRef('horse'), end_date__isnull=True)
    closed = Placement.objects.filter(
        end_date__isnull=False,
        end_date__lte=ctx.today,
        horse__is_active=True,
    ).annotate(
        horse_is_placed=Exists(has_open),
    ).filter(
        horse_is_placed=False,
    ).select_related('horse', 'owner', 'location').order_by('-end_date', '-pk')

    latest = {}
    for placement in closed:
        latest.setdefault(placement.horse_id, placement)

    full = ctx.can('horses', LEVEL_FULL)
    items = []
    for placement in latest.values():
        horse = placement.horse
        actions = []
        if full:
            actions.append(Action(
                label='Confirm departed',
                url=reverse('confirm_departure', args=[horse.pk]),
                method='post', style='primary',
            ))
            actions.append(Action(
                label='Cancel departure',
                url=reverse('cancel_departure', args=[horse.pk]),
                method='post',
            ))
        owner = placement.owner.name if placement.owner_id else ''
        items.append(AttentionItem(
            kind='departure',
            severity='due',
            title=horse.name,
            detail=f'Left {placement.location.name} on {placement.end_date:%-d %b}'
                   + (f' · {owner}' if owner else ''),
            url=reverse('horse_detail', args=[horse.pk]),
            due_date=placement.end_date,
            delta=ctx.delta(placement.end_date),
            horse=horse,
            horse_id=horse.pk,
            location=placement.location.name,
            site=placement.location.site,
            actions=actions,
            key=f'departure-{horse.pk}',
        ))
    return items


def _expected_departures(ctx):
    """Stays with an expected departure date in the horizon, and stays
    whose expected date has passed with the horse still on the yard.

    A passed date asks "Did it leave?" (Dev board, 21 Nov 2026): Yes, it
    left closes the stay on that date; Still here clears the date; Change
    date opens the stay. Before, the row went quiet the day after, and the
    horse stayed on the yard and on the bill.
    """
    from ..models import Placement

    qs = Placement.objects.filter(
        expected_departure__isnull=False,
        expected_departure__lte=ctx.horizon,
        end_date__isnull=True,
        horse__is_active=True,
    ).select_related('horse', 'owner', 'location').order_by('expected_departure')
    full = ctx.can('horses', LEVEL_FULL)
    items = []
    for placement in qs:
        owner = placement.owner.name if placement.owner_id else ''
        passed = placement.expected_departure < ctx.today
        actions = []
        if passed and full:
            actions = [
                Action(label='Yes, it left', url=reverse('expected_departure_left', args=[placement.pk]),
                       method='post', style='primary'),
                Action(label='Still here', url=reverse('expected_departure_stays', args=[placement.pk]),
                       method='post'),
                Action(label='Change date', url=reverse('placement_update', args=[placement.pk]),
                       popup_title=f'Edit the stay of {placement.horse.name}'),
            ]
        if passed:
            detail = (f'Was due to leave {placement.location.name} on '
                      f'{placement.expected_departure:%-d %b}. Did it leave?')
        else:
            detail = f'Expected to leave {placement.location.name}'
        items.append(AttentionItem(
            kind='departure_expected',
            severity='overdue' if passed else 'due',
            title=placement.horse.name,
            detail=detail + (f' · {owner}' if owner else ''),
            url=reverse('horse_detail', args=[placement.horse_id]),
            due_date=placement.expected_departure,
            delta=ctx.delta(placement.expected_departure),
            horse=placement.horse,
            horse_id=placement.horse_id,
            location=placement.location.name,
            site=placement.location.site,
            actions=actions,
            key=f'expected-{placement.pk}',
        ))
    return items


def _rates(ctx):
    """Horses on a rate that belongs to the other type of location.

    The safety net under the move form's rate suggestion. The form covers
    one path; a bulk move, a foaling, an edited placement and the admin
    all change where a horse is or what it is on without asking. Whatever
    the path, a horse in a barn on a field rate (or the reverse) lands
    here, before it lands on an invoice.

    Only for someone who moves horses (``horses`` at full access). The
    fix is to correct the rate on the stay itself — it was wrong from the
    day the horse got there — which is the placement's own edit sheet, so
    the button is offered to those who may open it. The line names the
    rate and never its price. A yard with every rate type on "Fields and
    barns" gets nothing.
    """
    if not ctx.can('horses', LEVEL_FULL):
        return []
    can_correct = ctx.can('locations', LEVEL_FULL)
    from ..rates import mismatch_text, mismatched_placements

    items = []
    for placement in mismatched_placements().order_by('horse__name'):
        horse = placement.horse
        items.append(AttentionItem(
            kind='rate',
            severity='info',
            title=horse.name,
            detail=mismatch_text(placement.rate_type, placement.location),
            url=reverse('horse_detail', args=[horse.pk]),
            horse=horse,
            horse_id=horse.pk,
            location=placement.location.name,
            site=placement.location.site,
            actions=[Action(
                label='Correct rate',
                url=reverse('placement_update', args=[placement.pk]),
                popup_title=f'Correct the rate for {horse.name}',
                style='primary',
            )] if can_correct else [],
            key=f'rate-{placement.pk}',
        ))
    return items


def _invoices(ctx):
    """Open invoices due within the horizon or already overdue, with the
    balance still owed (part-payments count)."""
    from invoicing.models import LIVE_PAYMENTS, Invoice

    qs = Invoice.objects.filter(
        status__in=[Invoice.Status.SENT, Invoice.Status.OVERDUE],
        due_date__lte=ctx.horizon,
    ).select_related('owner').annotate(
        balance=ExpressionWrapper(
            F('total') - Coalesce(Sum('payments__amount', filter=LIVE_PAYMENTS), Value(Decimal('0.00'))),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        ),
    ).order_by('due_date')
    full = ctx.can('invoices', LEVEL_FULL)
    items = []
    for invoice in qs:
        if invoice.balance <= 0:
            continue
        due = invoice.due_date
        actions = []
        if full:
            actions.append(Action(
                label='Record payment',
                url=reverse('payment_create', args=[invoice.pk]),
                popup_title=f'Record payment for {invoice.invoice_number}',
                style='primary' if due < ctx.today else 'ghost',
            ))
            actions.append(Action(
                label='Mark paid',
                url=reverse('invoice_mark_paid', args=[invoice.pk]),
                method='post',
            ))
        partial = ' of £{:,.2f}'.format(invoice.total) if invoice.balance != invoice.total else ''
        items.append(AttentionItem(
            kind='invoice',
            severity=ctx.severity_for(due),
            title=invoice.invoice_number,
            detail=f'{invoice.owner.name} · {gbp(invoice.balance)}{partial} outstanding',
            url=reverse('invoice_detail', args=[invoice.pk]),
            due_date=due,
            delta=ctx.delta(due),
            amount=invoice.balance,
            actions=actions,
            key=f'invoice-{invoice.pk}',
        ))
    return items


def _charge_requests(ctx):
    """Charge requests that wait for the Office, as one row
    (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C2). Only a person who can
    approve them (Full on Charges) sees it. Overdue when the oldest has
    waited more than a week, so it does not sit unseen.
    """
    from billing.charge_requests import OLD_DAYS
    from billing.models import ChargeRequest

    if not ctx.can('charges', LEVEL_FULL):
        return []
    waiting = ChargeRequest.objects.filter(status=ChargeRequest.Status.WAITING)
    total = waiting.aggregate(n=Count('pk'), amount=Sum('amount'), oldest=Min('requested_at'))
    count = total['n']
    if not count:
        return []
    days = (ctx.today - timezone.localtime(total['oldest']).date()).days
    old = days > OLD_DAYS
    url = reverse('charge_approvals')
    return [AttentionItem(
        kind='charge_request',
        severity='overdue' if old else 'info',
        title=f"{count} charge request{'s' if count != 1 else ''} to approve",
        detail=f"{gbp(total['amount'])} in all · the oldest waits {days} day{'s' if days != 1 else ''}",
        url=url,
        amount=total['amount'],
        actions=[Action(label='Review', url=url, style='primary' if old else 'ghost')],
        key='charge-requests',
    )]


def _owner_updates(ctx):
    """Owner updates to send, and horses with no update for a time
    (docs/OWNER_UPDATES.md). Nothing while the switch is off."""
    from owner_updates.attention import collect as collect_owner_updates
    return collect_owner_updates(ctx)


def _door_tags(ctx):
    """Racing yards, in the first week of January: print the door tags again."""
    from racing.attention import collect as collect_door_tags
    return collect_door_tags(ctx)


def _staff_certificates(ctx):
    """Staff certificates that expired, or expire within 30 days
    (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1). Only the newest of each
    certificate counts: a renewed one hides the old one."""
    from staff.certificates import needing_renewal

    full = ctx.can('staff', LEVEL_FULL)
    items = []
    for cert in needing_renewal(ctx.today):
        due = cert.expiry_date
        days = (due - ctx.today).days
        if days < 0:
            when = f'expired {-days} day{"s" if days != -1 else ""} ago'
        elif days == 0:
            when = 'expires today'
        else:
            when = f'expires in {days} day{"s" if days != 1 else ""}'
        url = reverse('staff_detail', args=[cert.staff_id])
        actions = []
        if full:
            actions.append(Action(
                label='Update', url=reverse('certificate_update', args=[cert.pk]),
                popup_title=f'{cert.label}: {cert.staff.name}',
            ))
        items.append(AttentionItem(
            kind='certificate',
            severity=ctx.severity_for(due),
            title=cert.staff.name,
            detail=f'{cert.label} {when}',
            url=url,
            due_date=due,
            delta=days,
            actions=actions,
            key=f'certificate-{cert.pk}',
        ))
    return items


LOW_STOCK_THRESHOLD = 10


def _feed(ctx):
    """Feed stock that is low or gone, per site and feed type. Uses the same
    arithmetic and thresholds as the Feed Store page."""
    from billing.models import FeedOut, FeedStock, FeedType, FeedUnit

    stock_in = FeedStock.objects.values('site', 'feed_type', 'unit').annotate(total=Sum('quantity'))
    if not stock_in:
        return []
    stock_out = FeedOut.objects.filter(
        quantity_numeric__isnull=False, unit__gt='',
    ).values('location__site', 'feed_type', 'unit').annotate(total=Sum('quantity_numeric'))

    balances = {}
    for row in stock_in:
        key = (row['site'] or 'Unassigned', row['feed_type'], row['unit'])
        balances[key] = float(row['total'] or 0)
    for row in stock_out:
        key = (row['location__site'] or 'Unassigned', row['feed_type'], row['unit'])
        if key in balances:
            balances[key] -= float(row['total'] or 0)

    type_labels = dict(FeedType.objects.values_list('pk', 'name'))
    unit_labels = dict(FeedUnit.choices)
    full = ctx.can('feed', LEVEL_FULL)
    items = []
    ordered = sorted(balances.items(), key=lambda item: (item[0][0], type_labels.get(item[0][1], ''), item[0][2]))
    for (site, feed_type, unit), balance in ordered:
        if balance >= LOW_STOCK_THRESHOLD:
            continue
        actions = []
        if full:
            actions.append(Action(
                label='Log delivery', url=reverse('feed_stock_create'),
                style='primary' if balance <= 0 else 'ghost',
            ))
        left = f'{balance:g} {unit_labels.get(unit, unit).lower()} left' if balance > 0 else 'Out of stock'
        items.append(AttentionItem(
            kind='feed',
            severity='overdue' if balance <= 0 else 'info',
            title=f'{type_labels.get(feed_type, "Feed")} · {site}',
            detail=f'Feed stock · {left}',
            url=reverse('feed_dashboard') + '?' + urlencode({'site': site, 'feed_type': feed_type}),
            site=site if site != 'Unassigned' else '',
            actions=actions,
            key=f'feed-{site}-{feed_type}-{unit}',
        ))
    return items


def _capacity(ctx):
    """Locations with more horses on them than their capacity.

    Counts what stands on the ground the way the location's ring does:
    the horses that live there and the stabled horses that go out there
    by day. A full location (8 of 8) is not over and is not listed. The
    key carries the count, so a dismissed row comes back when one more
    horse arrives.
    """
    from ..models import Location

    locations = (
        Location.objects.active().with_occupancy()
        .filter(usage__in=Location.HORSE_USAGES, capacity__gt=0)
        .order_by('site', 'name')
    )
    items = []
    for loc in locations:
        count = loc.horse_count + loc.turnout_count
        if count <= loc.capacity:
            continue
        items.append(AttentionItem(
            kind='capacity',
            severity='info',
            title=f'{loc.name} · {loc.site}' if loc.site else loc.name,
            detail=f'Over capacity · {count} horses, room for {loc.capacity}',
            url=reverse('location_detail', args=[loc.pk]),
            location=loc.name,
            site=loc.site or '',
            key=f'capacity-{loc.pk}-{count}',
        ))
    return items


# Training (training/attention.py). Each is empty while the switch is off.

def _training(ctx):
    """Lot board not started, lots not confirmed, horses with no work."""
    from training.attention import collect as training_items
    return training_items(ctx)


# How far back the calendar can show a general item: the grid goes a year
# back (core.dashboard.calendar.MONTHS_BACK), plus the days of a month.
CALENDAR_LOOKBACK_DAYS = 400


def _calendar_entries(ctx):
    """General items people put on the calendar (core.models.CalendarEntry).

    One item per day an entry falls on, from a year back to the end of the
    horizon: a repeating entry gives one item for each of its days. An
    entry is never overdue: a day that has passed is history, not a job
    left undone, so a past day is ``info`` and stays on its calendar day
    only. On its own day it is due, so it is in the notification centre
    that day.
    """
    from django.db.models import Q

    from ..models import CalendarEntry

    start = ctx.today - timedelta(days=CALENDAR_LOOKBACK_DAYS)
    end = ctx.horizon
    entries = (
        CalendarEntry.objects.filter(
            Q(repeat='', date__gte=start, date__lte=end)
            | (~Q(repeat='') & Q(date__lte=end) & (Q(repeat_until__isnull=True) | Q(repeat_until__gte=start)))
        )
        .select_related('location', 'horse')
    )
    edit = ctx.can('dashboard', LEVEL_FULL)
    items = []
    for entry in entries:
        location = entry.location.name if entry.location_id else ''
        site = entry.location.site if entry.location_id else ''
        if entry.horse_id and not entry.location_id:
            location, site = ctx.where(entry.horse_id)
        parts = []
        if entry.time:
            parts.append(entry.time.strftime('%H:%M'))
        if entry.horse_id:
            parts.append(entry.horse.name)
        if entry.repeat:
            parts.append(entry.get_repeat_display())
        if entry.notes:
            parts.append(entry.notes.splitlines()[0][:80])
        detail = ' · '.join(parts)
        base_url = reverse('calendar_entry_edit', args=[entry.pk])
        for day in entry.occurrences(start, end):
            # A repeating item's link names its day, so the form can take
            # that one day off ("Delete this day only").
            url = f'{base_url}?on={day:%Y-%m-%d}' if entry.repeat else base_url
            actions = []
            if edit:
                actions.append(Action(label='Edit', url=url, popup_title='Edit calendar item'))
            items.append(AttentionItem(
                kind='calendar',
                severity='due' if day >= ctx.today else 'info',
                title=entry.title,
                detail=detail,
                url=url,
                due_date=day,
                delta=ctx.delta(day),
                location=location,
                site=site,
                actions=actions,
                key=f'calendar-{entry.pk}-{day:%Y%m%d}' if entry.repeat else f'calendar-{entry.pk}',
            ))
    return items


COLLECTORS = (
    ('vaccination', 'health', _vaccinations),
    ('farrier', 'health', _farrier),
    ('worming', 'health', _worming),
    ('vet', 'health', _vet_follow_ups),
    ('egg_count', 'health', _egg_counts),
    ('breeding', 'breeding', _breeding),
    ('document', 'horses', _documents),
    ('departure', 'horses', _departures_to_confirm),
    ('departure_expected', 'horses', _expected_departures),
    ('rate', 'horses', _rates),
    ('invoice', 'invoices', _invoices),
    ('charge_request', 'charges', _charge_requests),
    ('owner_update', 'owners', _owner_updates),
    ('door_tags', 'horses', _door_tags),
    ('certificate', 'staff', _staff_certificates),
    ('feed', 'feed', _feed),
    ('capacity', 'locations', _capacity),
    ('calendar', 'dashboard', _calendar_entries),
    ('training', 'training', _training),
)


# ── Public API ───────────────────────────────────────────────────────────────

def collect(user, *, site='', today=None, horizon_days=HORIZON_DAYS, kinds=None,
            placements=None, include_muted=False, horse_id=None):
    """Every attention item the user may see, most urgent first.

    ``site`` keeps items standing on that site plus items with no site
    (an invoice belongs to an owner, not a location). ``kinds`` limits the
    collectors that run, for callers that only want the health kinds.
    ``placements`` (``{horse_id: (location name, site)}``) saves the
    placements query for a caller that has them loaded already.
    ``horse_id`` gives the items of one horse only; the health kinds then
    read the records of that horse and not of the whole yard.

    Kinds the yard switched off in Settings (core/reminders.py) are left
    out, so the dashboard and the horse list stay quiet about them. A
    caller that names its ``kinds`` is a page about those kinds (Health,
    Farrier) and gets them whatever the switch says; ``include_muted``
    does the same for a caller that wants everything.
    """
    today = today or timezone.localdate()
    ctx = _Context(user, today, horizon_days, horse_id)
    if placements is not None:
        ctx._placements = placements
    muted = frozenset()
    if kinds is None and not include_muted:
        from ..reminders import muted_collectors
        muted = muted_collectors()
    items = []
    for kind, feature, collector in COLLECTORS:
        if kinds is not None and kind not in kinds:
            continue
        if kind in muted:
            continue
        if not ctx.can(feature):
            continue
        items.extend(collector(ctx))
    if horse_id is not None:
        # For the kinds that do not use ``ctx.of_horse``.
        items = [item for item in items if item.horse_id == horse_id]
    if site:
        items = at_site(items, site)
    items.sort(key=lambda item: item.sort_key)
    return items


def at_site(items, site):
    """The items of one site, in the same order: those standing on that
    site plus those with no site. ``site=""`` is all sites: every item."""
    if not site:
        return items
    return [item for item in items if not item.site or item.site == site]


def is_inbox(item, today):
    """Inbox rows are overdue, due today, or of a kind with no natural day."""
    return (
        item.severity == 'overdue'
        or item.kind in INBOX_ALWAYS
        or (item.due_date is not None and item.due_date == today)
    )


def split(items, today):
    """``(inbox, upcoming)``: what needs doing now, and what is dated in the
    horizon (today included, so the strip and the inbox agree on today)."""
    inbox = [item for item in items if is_inbox(item, today)]
    upcoming = [
        item for item in items
        if item.due_date is not None and item.due_date >= today
    ]
    return inbox, upcoming


def _bulk_action(kind, horses, user):
    """"Record for N" through the health bulk form, in the pop-up sheet."""
    if not has_feature_access(user, 'health', LEVEL_FULL):
        return None
    action_type = BULK_ACTION_TYPES.get(kind)
    if not action_type or len(horses) < 2:
        return None
    ids = '&'.join(f'horse_ids={h.pk}' for h in horses)
    label = {
        'farrier': 'farrier visit',
        'worming': 'worming',
    }.get(kind, 'vaccination')
    return Action(
        label=f'Record for {len(horses)}',
        url=reverse('bulk_health_form') + f'?action_type={action_type}&{ids}',
        popup_title=f'Record {label} for {len(horses)} horses',
        style='primary',
    )


def _names(horses):
    """Up to TITLE_NAMES of them, then how many are left."""
    shown = ', '.join(h.name for h in horses[:TITLE_NAMES])
    rest = len(horses) - TITLE_NAMES
    return f'{shown} and {rest} more' if rest > 0 else shown


def rows(items, user):
    """Group inbox items into rows.

    1. Vaccinations or farrier visits due the same day for two or more
       horses become one *visit* row with a "Record for N" action, because
       that is one booking, not N.
    2. Everything else groups by horse, so a horse with two things due is
       one row with two actions.
    3. Items without a horse (invoices, feed, owner documents) stand alone.
    """
    used = set()
    result = []

    by_visit = defaultdict(list)
    for item in items:
        if item.kind in BULK_ACTION_TYPES and item.due_date and item.horse is not None:
            by_visit[(item.kind, item.due_date)].append(item)
    for (kind, due), group in by_visit.items():
        horses = []
        seen = set()
        for item in group:
            if item.horse_id not in seen:
                seen.add(item.horse_id)
                horses.append(item.horse)
        if len(horses) < 2:
            continue
        for item in group:
            used.add(item.key)
        severity = min(group, key=lambda i: SEVERITY_ORDER[i.severity]).severity
        details = sorted({item.detail for item in group})
        result.append(Row(
            kind='visit',
            severity=severity,
            title=_names(horses),
            subtitle=(details[0] if len(details) == 1 else f'{KIND_LABELS[kind]} · {len(horses)} horses'),
            items=group,
            url=_health_tab_url(VISIT_ROW_TAB.get(kind, 'overview')),
            horses=horses,
            action=_bulk_action(kind, horses, user),
            key=f'visit-{kind}-{due:%Y%m%d}',
        ))

    by_horse = defaultdict(list)
    for item in items:
        if item.key in used:
            continue
        if item.horse_id is None:
            # The detail renders on the item line; no subtitle, or it reads twice.
            result.append(Row(
                kind='single', severity=item.severity, title=item.title,
                subtitle='', items=[item], url=item.url, key=item.key,
            ))
        else:
            by_horse[item.horse_id].append(item)
    for horse_id, group in by_horse.items():
        group.sort(key=lambda i: i.sort_key)
        first = group[0]
        where = ' · '.join(part for part in (first.location, first.site) if part)
        result.append(Row(
            kind='horse',
            severity=min(group, key=lambda i: SEVERITY_ORDER[i.severity]).severity,
            title=first.horse.name,
            subtitle=where,
            items=group,
            url=reverse('horse_detail', args=[horse_id]),
            horse=first.horse,
            key=f'horse-{horse_id}',
        ))

    result.sort(key=lambda row: row.sort_key)
    return _collapse_invoice_rows(result)


# Overdue invoices shown one row each before the rest fold into one row. A
# yard with 400 overdue invoices rendered 400 rows (a 1 MB page).
INVOICE_ROWS_SHOWN = 5


def _collapse_invoice_rows(rows_):
    invoice_rows = [
        row for row in rows_
        if row.kind == 'single' and row.items and row.items[0].kind == 'invoice'
    ]
    if len(invoice_rows) <= INVOICE_ROWS_SHOWN:
        return rows_
    hidden = invoice_rows[INVOICE_ROWS_SHOWN:]
    hidden_keys = {row.key for row in hidden}
    items = [row.items[0] for row in hidden]
    total = sum((item.amount or Decimal('0')) for item in items)
    worst = min(items, key=lambda i: SEVERITY_ORDER[i.severity])
    first_due = min((i.due_date for i in items if i.due_date), default=None)
    summary_item = AttentionItem(
        kind='invoice', severity=worst.severity,
        title=f'{len(items)} more unpaid invoices',
        detail=f'{gbp(total)} owed · see aged debtors',
        url=reverse('aged_debtors'), due_date=first_due,
        delta=worst.delta, amount=total, key='invoices-more',
    )
    kept = [row for row in rows_ if row.key not in hidden_keys]
    kept.append(Row(
        kind='single', severity=worst.severity, title=summary_item.title,
        subtitle='', items=[summary_item], url=summary_item.url, key='invoices-more',
    ))
    kept.sort(key=lambda row: row.sort_key)
    return kept


def summary(inbox_rows, upcoming_items, today):
    """The headline numbers: rows that need doing, and chip counts.

    Chips filter rows, so they count rows: a horse with two health items is
    one row under Health, not two.
    """
    def rows_with(predicate):
        return sum(1 for row in inbox_rows if any(predicate(item) for item in row.items))

    later = [item for item in upcoming_items if item.due_date and item.due_date > today]
    return {
        'things': len(inbox_rows),
        'overdue': sum(1 for row in inbox_rows if row.severity == 'overdue'),
        'today': rows_with(lambda item: item.due_date == today),
        'upcoming': len(later),
        'money': rows_with(lambda item: item.category == 'money'),
        'health': rows_with(lambda item: item.category == 'health'),
        'yard': rows_with(lambda item: item.category in ('yard', 'documents')),
    }


HEALTH_LIST_KINDS = frozenset({'vaccination', 'vet'})


def health_lists(user, *, today=None, items=None):
    """The Health overview's two lists, from the same collectors.

    Vaccinations and vet follow-ups, 30 days ahead. Farrier work is not
    here: it has its own page (``farrier_list``). Returns
    ``(action_required, coming_up)`` in the dict shape its template expects.

    ``items`` saves the collect for a caller that has the items already
    (30 days ahead or more): only the vaccination and vet items are used.
    """
    today = today or timezone.localdate()
    if items is None:
        items = collect(user, today=today, horizon_days=30, kinds=HEALTH_LIST_KINDS)
    items = [item for item in items if item.kind in HEALTH_LIST_KINDS]
    action_labels = {
        'vaccination': 'Record vaccination',
        'vet': 'Record vet visit',
    }
    type_labels = {'vaccination': 'Vaccination', 'vet': 'Vet Follow-up'}
    action_required, coming_up = [], []
    for item in items:
        detail = item.detail.split(' · ', 1)[1] if ' · ' in item.detail else '-'
        entry = {
            'horse': item.horse,
            'type': type_labels[item.kind],
            'detail': detail,
            'due_date': item.due_date,
            'url': item.actions[0].url if item.actions else item.url,
            'action_label': action_labels[item.kind],
        }
        (action_required if item.severity == 'overdue' else coming_up).append(entry)
    action_required.sort(key=lambda e: e['due_date'])
    coming_up.sort(key=lambda e: e['due_date'])
    return action_required, coming_up


# The bulk form (health.views.bulk_health_form) that records one kind of
# entry for many horses in one step.
BULK_ACTION_FOR_TYPE = {'Vaccination': 'vaccination', 'Vet Follow-up': 'vet_visit', 'Farrier visit': 'farrier'}
BULK_TITLE_FOR_TYPE = {'Vaccination': 'Record Vaccination', 'Vet Follow-up': 'Record Vet Visit',
                       'Farrier visit': 'Record Farrier Visit'}
# A line of the due lists with this many horses or fewer shows a button for
# each. A longer line is closed, and names this many.
DUE_LINE_NAMES = 3


def group_health_entries(entries, *, can_record):
    """``health_lists`` entries in groups of the same job.

    The usual job is one job for many horses: the vet gave twelve flu
    vaccinations today. So the entries with the same type and detail go
    under one heading, and a group of two or more horses gets one "Record
    for all" that opens the bulk form with those horses
    (docs/MOBILE_APP_PLAN.md, item C6). The order of the groups is the
    order of their first entry, so the most overdue job stays first.

    ``can_record``: the role may record health (Health: full).
    """
    groups = {}
    for entry in entries:
        key = (entry['type'], entry['detail'])
        groups.setdefault(key, []).append(entry)
    result = []
    for (kind, detail), items in groups.items():
        horse_ids = _horse_ids(items)
        result.append({
            'type': kind,
            'detail': '' if detail == '-' else detail,
            'items': items,
            'horse_count': len(horse_ids),
            'bulk_url': _bulk_url(kind, horse_ids) if can_record else '',
            'bulk_title': _bulk_title(kind, horse_ids),
        })
    return result


def _horse_ids(entries):
    return list(dict.fromkeys(entry['horse'].pk for entry in entries))


def _bulk_url(kind, horse_ids):
    """The bulk form with these horses, or '' for one horse or no such form."""
    from urllib.parse import urlencode

    from django.urls import reverse

    action = BULK_ACTION_FOR_TYPE.get(kind)
    if not action or len(horse_ids) < 2:
        return ''
    query = urlencode([('action_type', action)] + [('horse_ids', pk) for pk in horse_ids])
    return f"{reverse('bulk_health_form')}?{query}"


def _bulk_title(kind, horse_ids):
    return f"{BULK_TITLE_FOR_TYPE.get(kind, 'Record')} ({len(horse_ids)} horses)"


def due_section(key, title, entries, *, can_record, overdue=False):
    """One card of the due lists on the Health page (health/partials/_due_card.html).

    A list with a row for each horse said the same job, the same date and
    "35 days overdue" again and again. So each job has one line for each
    due date, with the names of its horses. A vet follow-up has its own
    reason for each horse: all follow-ups are one job, and the reason is
    beside the name.
    """
    vet, other = [], []
    for entry in entries:
        (vet if entry['type'] == 'Vet Follow-up' else other).append(entry)
    groups = group_health_entries(other, can_record=can_record)
    if vet:
        # No "Record for all": one form cannot hold a different reason for each.
        groups.append({'type': 'Vet follow-up', 'detail': '', 'items': vet,
                       'horse_count': len(_horse_ids(vet)), 'bulk_url': '', 'bulk_title': ''})
        groups.sort(key=lambda group: group['items'][0]['due_date'])
    for group in groups:
        dates = {}
        for entry in group['items']:
            dates.setdefault(entry['due_date'], []).append(entry)
        group['lines'] = []
        for due_date, items in sorted(dates.items()):
            items.sort(key=lambda entry: entry['horse'].name.lower())
            horse_ids = _horse_ids(items)
            group['lines'].append({
                'due_date': due_date, 'items': items, 'horse_count': len(horse_ids), 'short': len(items) <= DUE_LINE_NAMES,
                'preview': ', '.join(entry['horse'].name for entry in items[:DUE_LINE_NAMES]),
                'more': len(items) - DUE_LINE_NAMES,
                # With one date, the button of the job says the same.
                'bulk_url': _bulk_url(group['type'], horse_ids) if group['bulk_url'] and len(dates) > 1 else '',
                'bulk_title': _bulk_title(group['type'], horse_ids),
            })
    return {'key': key, 'title': title, 'count': len(entries), 'groups': groups,
            'overdue': overdue, 'can_record': can_record}


def farrier_due(user, *, today=None):
    """The horses that the farrier is due for: overdue and the next 14 days.

    The same collector as the dashboard, so the two never disagree. The
    entries have the shape of ``health_lists``. The address is the "Record
    farrier visit" form for someone with Health: full, else the horse's page.
    """
    today = today or timezone.localdate()
    items = collect(user, today=today, horizon_days=14, kinds={'farrier'})
    return [{
        'horse': item.horse, 'type': 'Farrier visit', 'detail': '-', 'due_date': item.due_date,
        'url': item.actions[0].url if item.actions else item.url,
        'action_label': 'Record farrier visit', 'overdue': item.severity == 'overdue',
    } for item in items]
