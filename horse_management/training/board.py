"""The lot board (docs/TRAINING_MODULE_PLAN.md, phase 2b).

Every board rule is here, in functions that tests can call without a
request. The rules:

- A page that shows the board never writes it (5.3). ``start_board`` is a
  POST, and a second start of the same date makes nothing.
- A change to a lot's work changes only the rows that still follow the lot
  (5.4).
- A lot action changes only rows still in the status it changes from, and
  marks them with ``lot_action`` so that Reopen changes back only those
  (5.12). Rows are saved with history.
- The board checks ``Horse.is_active`` itself; nothing hooks into the
  departure code (5.5).
"""

from dataclasses import dataclass, field

from django.db import IntegrityError, transaction
from django.db.models import Max, Prefetch, Q
from django.utils import timezone
from simple_history.utils import bulk_create_with_history, bulk_update_with_history

from . import charges
from .models import Activity, HorseTraining, Lot, LotDay, LotMember, LotWeekPlan, TrainingSettings

ROW_FIELDS = ['status', 'reason', 'lot_action', 'work_type', 'venue', 'updated_by', 'updated_at']
SOURCES = ('week_plan', 'lots', 'copy', 'empty')


class BoardError(Exception):
    """A refusal to show to the person, in plain words."""


# ─── Reading ─────────────────────────────────────────────────────────

def board_days(day):
    return list(
        LotDay.objects.filter(date=day)
        .select_related('lot', 'work_type', 'venue', 'confirmed_by')
        .order_by('lot__position', 'lot__name')
    )


def last_board_before(day):
    return LotDay.objects.filter(date__lt=day).aggregate(last=Max('date'))['last']


def last_not_confirmed_before(today=None):
    """The latest past date with Planned rows on its board (D4)."""
    today = today or timezone.localdate()
    return (
        Activity.objects.filter(
            lot_day__isnull=False, status=Activity.Status.PLANNED, date__lt=today, horse__is_active=True,
        )
        .aggregate(last=Max('date'))['last']
    )


def on_board_horse_ids():
    """Horses that go on a board: active, with a status in ON_BOARD."""
    return set(
        HorseTraining.objects.filter(status__in=HorseTraining.ON_BOARD, horse__is_active=True)
        .values_list('horse_id', flat=True)
    )


def board_rows(day=None):
    """The rows on a board: in a lot, or put on the board with no lot
    (planner phase 3, PL6). A record made on a horse's page is not."""
    rows = Activity.objects.filter(Q(lot_day__isnull=False) | Q(source=Activity.Source.BOARD))
    return rows.filter(date=day) if day is not None else rows


def free_rows(day):
    """The board rows of ``day`` that are in no lot."""
    return (
        Activity.objects.filter(date=day, lot_day__isnull=True, source=Activity.Source.BOARD)
        .select_related('horse', 'horse__training', 'work_type', 'rider', 'venue')
        .order_by('rider_position', 'pk')
    )


def horses_on_board(day):
    return set(board_rows(day).values_list('horse_id', flat=True))


def members_by_lot(lot_ids):
    """``{lot_id: [LotMember, ...]}`` in order, in one query (the board)."""
    out = {lot_id: [] for lot_id in lot_ids}
    for member in LotMember.objects.filter(lot_id__in=lot_ids).select_related('horse').order_by('position', 'pk'):
        out.setdefault(member.lot_id, []).append(member)
    return out


def missing_members(lot_day, *, today=None, on_board=None, taken=None, members=None):
    """Standing members that could go on this lot day but are on no lot day
    of its date (the hint in 8.2). Past boards never change, so none.
    ``members``: the lot's members, when the caller read them already."""
    today = today or timezone.localdate()
    if lot_day.date < today or not lot_day.is_open:
        return []
    on_board = on_board_horse_ids() if on_board is None else on_board
    taken = horses_on_board(lot_day.date) if taken is None else taken
    if members is None:
        members = LotMember.objects.filter(lot_id=lot_day.lot_id).select_related('horse').order_by('position', 'pk')
    return [m.horse for m in members if m.horse_id in on_board and m.horse_id not in taken]


def horse_choices():
    """Every horse on the yard, to choose from for a lot, with the training
    status that keeps it off a board by itself ("" for a horse in work)."""
    from core.models import Horse

    choices = []
    for horse in Horse.objects.filter(is_active=True).select_related('training').order_by('name'):
        row = getattr(horse, 'training', None)
        in_work = row is not None and row.status in HorseTraining.ON_BOARD
        label = row.get_status_display() if row else HorseTraining.Status.NOT_IN_TRAINING.label
        choices.append({'id': horse.pk, 'name': horse.name, 'status': '' if in_work else label})
    return choices


def not_on_board_summary(day):
    """Standing members on the yard that are not on this date's board,
    counted by training status: "2 resting, 1 box rest"."""
    taken = horses_on_board(day)
    counts = {}
    members = (
        LotMember.objects.filter(lot__is_active=True, horse__is_active=True)
        .exclude(horse_id__in=taken).select_related('horse__training')
    )
    for member in members:
        row = getattr(member.horse, 'training', None)   # None: no row, Not in training
        label = row.get_status_display() if row else HorseTraining.Status.NOT_IN_TRAINING.label
        counts[label] = counts.get(label, 0) + 1
    return sorted(counts.items())


# ─── Starting a board ────────────────────────────────────────────────

@dataclass
class StartResult:
    lot_days: list
    source: str
    created: bool
    note: str = ''
    left: list = field(default_factory=list)    # horses chosen for a lot that have left the yard


def horse_defaults(horse_ids):
    """Each horse's default rider and gear (R5): {horse_id: {...}}.
    An archived rider is not given: new work has no rider yet."""
    rows = HorseTraining.objects.filter(horse_id__in=horse_ids).values(
        'horse_id', 'default_rider_id', 'default_rider__is_active', 'default_rider_is_owner', 'default_gear',
    )
    return {
        r['horse_id']: {
            'rider_id': r['default_rider_id'] if r['default_rider__is_active'] else None,
            'rider_is_owner': r['default_rider_is_owner'] and not r['default_rider_id'],
            'gear': r['default_gear'],
        }
        for r in rows
    }


def _row(lot_day, horse_id, position, user, defaults=None, **values):
    """A new board row. Rider and gear come from ``values`` (a copy) or the
    horse's defaults; the venue from the lot day."""
    if 'rider_id' not in values and defaults is not None:
        values.update(defaults.get(horse_id, {}))
    return Activity(
        horse_id=horse_id, date=lot_day.date, lot_day=lot_day, position=position,
        work_type=values.pop('work_type', None) or lot_day.work_type,
        venue_id=values.pop('venue_id', lot_day.venue_id),
        status=values.pop('status', Activity.Status.PLANNED),
        follows_lot=values.pop('follows_lot', True),
        source=Activity.Source.BOARD, created_by=user, updated_by=user, **values,
    )


def _rows_from_members(lot_days, on_board, taken, user):
    """A row for each standing member of the lots who can go on the board and
    is not in ``taken``, which gets them. Two queries for all the lots."""
    horses = {lot_day.lot_id: [] for lot_day in lot_days}
    for lot_id, horse_id in (
        LotMember.objects.filter(lot_id__in=horses).order_by('position', 'pk').values_list('lot_id', 'horse_id')
    ):
        horses[lot_id].append(horse_id)
    defaults = horse_defaults([horse_id for ids in horses.values() for horse_id in ids])
    rows = []
    for lot_day in lot_days:
        position = 0
        for horse_id in horses[lot_day.lot_id]:
            if horse_id in on_board and horse_id not in taken:
                rows.append(_row(lot_day, horse_id, position, user, defaults))
                taken.add(horse_id)
                position += 1
    return rows


def _rows_from_copy(lot_days, copy_from, on_board, user, *, save=True):
    """Copy the last board: lot days' work, time and notes, each horse's own
    change and the lot it was in. Every copied row is Planned: the status of
    the old day is not copied, so a day cancelled for weather copies whole.
    ``save=False`` is the preview: the lot days are not saved (5.3)."""
    by_lot = {ld.lot_id: ld for ld in lot_days}
    rows, taken, copied_lots, skipped = [], set(), set(), set()
    sources = (
        LotDay.objects.filter(date=copy_from).select_related('work_type', 'venue')
        .prefetch_related(Prefetch('activities', queryset=Activity.objects.select_related('work_type', 'rider')))
    )
    for source in sources:
        target = by_lot.get(source.lot_id)
        if target is None:          # the lot is archived now, or was for one day
            skipped |= {a.horse_id for a in source.activities.all()}
            continue
        copied_lots.add(source.lot_id)
        # An archived work type is not copied: the lot keeps the work it
        # started with (its usual work), so no new row uses it or its price.
        if source.work_type.is_active:
            target.work_type = source.work_type
        target.venue = source.venue
        target.start_time = source.start_time
        target.notes = source.notes
        if save:
            target.save(update_fields=['work_type', 'venue', 'start_time', 'notes', 'updated_at'])
        position = 0
        for old in sorted(source.activities.all(), key=lambda a: (a.position, a.pk)):
            # Keyed by the lot, not the lot day: a date has one lot day for
            # each lot, and a preview's lot days have no key yet.
            if old.horse_id not in on_board or (target.lot_id, old.horse_id) in taken:
                continue
            own = not old.follows_lot and old.work_type.is_active
            rows.append(_row(
                target, old.horse_id, position, user,
                work_type=old.work_type if own else target.work_type,
                venue_id=old.venue_id if own else target.venue_id,
                follows_lot=not own,
                minutes=old.minutes if own else None,
                effort=old.effort if own else None,
                # The day's rider and gear: copy means "the same as last time".
                # A rider archived since is not copied.
                rider_id=old.rider_id if old.rider_id and old.rider.is_active else None, rider_is_owner=old.rider_is_owner, gear=old.gear,
            ))
            taken.add((target.lot_id, old.horse_id))
            position += 1
    # A lot made since the last board starts from its standing members.
    placed = {horse_id for _, horse_id in taken}
    new_lots = [lot_day for lot_day in lot_days if lot_day.lot_id not in copied_lots]
    if new_lots:
        rows += _rows_from_members(new_lots, on_board, placed, user)
    # A horse that was in a lot that is not copied (a one-day lot, or one
    # archived since) goes into its standing lot.
    if skipped - placed:
        copied = [lot_day for lot_day in lot_days if lot_day.lot_id in copied_lots]
        rows += _rows_from_members(copied, set(on_board) & (skipped - placed), placed, user)
    return rows


@dataclass
class StartPlan:
    """What a new board for a date starts from. Reads only."""
    source: str
    lots: list
    plans: dict = field(default_factory=dict)   # {lot pk: LotWeekPlan}, for the week plan
    copy_from: object = None                    # the date that Copy copies
    note: str = ''
    nothing: bool = False                       # the week plan gives this date no lot
    any_lots: bool = False                      # the yard has an active lot


def _start_plan(day, source=None):
    """The source, the lots and their week plan for a new board. ``start_board``
    and ``preview_board`` both use it, so the preview is what Start makes."""
    source = source if source in SOURCES else TrainingSettings.load().board_source
    if source not in SOURCES:
        source = 'lots'
    note = ''
    copy_from = None
    if source == 'copy':
        copy_from = last_board_before(day)
        if copy_from is None:
            source = 'lots'
            note = 'There is no earlier board to copy, so the board started from the lots.'
    lots = list(Lot.objects.active().select_related('usual_work_type'))
    plan = StartPlan(source, lots, copy_from=copy_from, note=note, any_lots=bool(lots))
    if source == 'week_plan':
        plan.plans = {
            p.lot_id: p for p in
            LotWeekPlan.objects.filter(lot__in=lots, weekday=day.weekday()).select_related('work_type', 'venue')
        }
        skipped = [lot for lot in lots if plan.plans.get(lot.pk) and plan.plans[lot.pk].no_lot]
        plan.lots = [lot for lot in lots if lot not in skipped]
        if skipped and not plan.lots:
            plan.nothing = True
            plan.note = f"The week plan has no lots on {LotWeekPlan.WEEKDAYS[day.weekday()]}. No board was started."
        elif skipped:
            plan.note = (f"No lot on {LotWeekPlan.WEEKDAYS[day.weekday()]} in the week plan: "
                         f"{', '.join(lot.name for lot in skipped)}.")
    return plan


def _lot_day_fields(lot, week_plan):
    """The work, venue and time a new lot day starts with."""
    return {
        'work_type': week_plan.work_type if week_plan and week_plan.work_type_id else lot.usual_work_type,
        'venue': week_plan.venue if week_plan else None,
        'start_time': lot.usual_time,
    }


def _start_rows(lot_days, plan, user, *, on_board=None, save=True):
    """The Planned rows the source gives. They are not saved here."""
    on_board = on_board_horse_ids() if on_board is None else on_board
    if lot_days:
        # A horse planned in no lot (planner phase 3) is on the board already:
        # a date with only such rows has no lot day, and can still be started.
        on_board = set(on_board) - horses_on_board(lot_days[0].date)
    if plan.source in ('lots', 'week_plan'):
        return _rows_from_members(lot_days, on_board, set(), user)
    if plan.source == 'copy':
        return _rows_from_copy(lot_days, plan.copy_from, on_board, user, save=save)
    return []


@transaction.atomic
def start_board(day, *, user, source=None, add=None, remove=None, riders=None):
    """Start the board for ``day``: a lot day for every active lot, and the
    Planned rows the source gives. A date that has a board keeps it.

    ``add`` and ``remove`` are the horses the person put in, or took out of,
    each lot before the start: ``{lot pk: [horse pk, ...]}``. They change this
    date only, not the lots. They are changes to what the source gives now,
    so a horse that went on box rest since the page opened stays off.
    ``riders`` is the rider the person chose for a horse in a lot:
    ``{(lot pk, horse pk): who}``, with ``who`` as in ``forms.parse_who``.
    A horse with no choice keeps the rider that the source gives.
    """
    existing = board_days(day)
    if existing:
        return StartResult(existing, source or '', created=False)
    plan = _start_plan(day, source)
    if plan.nothing:
        return StartResult([], plan.source, created=False, note=plan.note)
    try:
        with transaction.atomic():
            lot_days = [
                LotDay.objects.create(
                    lot=lot, date=day, created_by=user, **_lot_day_fields(lot, plan.plans.get(lot.pk)),
                )
                for lot in plan.lots
            ]
    except IntegrityError:
        # Someone started the same date a moment before: show theirs.
        return StartResult(board_days(day), plan.source, created=False)
    out = {(lot_pk, horse_pk) for lot_pk, horses in (remove or {}).items() for horse_pk in horses}
    rows = [row for row in _start_rows(lot_days, plan, user) if (row.lot_day.lot_id, row.horse_id) not in out]
    if rows:
        bulk_create_with_history(rows, Activity, default_user=user)
    left = _add_chosen(lot_days, add or {}, user)
    _give_riders(lot_days, riders or {}, user)
    return StartResult(board_days(day), plan.source, created=True, note=plan.note, left=left)


def _give_riders(lot_days, riders, user):
    """Give the chosen riders to the new rows. A rider who was archived since
    the page opened is not given: the row keeps the rider it has."""
    from .forms import parse_who, rider_choices

    if not riders:
        return
    changed = []
    now = timezone.now()
    offered = {value for value, _ in rider_choices()}
    parsed = {who: parse_who(who) for who in offered & set(riders.values())}
    for row in Activity.objects.filter(lot_day__in=lot_days).select_related('lot_day'):
        who = riders.get((row.lot_day.lot_id, row.horse_id))
        if who not in parsed:
            continue
        rider, is_owner = parsed[who]
        if (row.rider_id, row.rider_is_owner) != (rider.pk if rider else None, is_owner):
            row.rider, row.rider_is_owner = rider, is_owner
            row.updated_by, row.updated_at = user, now
            changed.append(row)
    if changed:
        bulk_update_with_history(
            changed, Activity, ['rider', 'rider_is_owner', 'updated_by', 'updated_at'], default_user=user)


def _add_chosen(lot_days, add, user):
    """Put the horses chosen before the start at the end of their lots, in
    the order they were chosen. Returns the names that have left the yard."""
    from core.models import Horse

    horses = Horse.objects.in_bulk({pk for pks in add.values() for pk in pks})
    left = []
    for lot_day in lot_days:
        chosen = [horses[pk] for pk in dict.fromkeys(add.get(lot_day.lot_id, [])) if pk in horses]
        if chosen:
            left += add_horses(lot_day, chosen, user=user).left
    return left


# ─── The board before it starts ──────────────────────────────────────

@dataclass
class BoardPreview:
    """What Start would make for a date, with nothing saved."""
    source: str
    lot_days: list = field(default_factory=list)    # unsaved, each with ``rows``
    horse_count: int = 0
    note: str = ''
    nothing: bool = False
    any_lots: bool = False
    copy_from: object = None
    off: list = field(default_factory=list)         # [(horse name, status)] in a lot, not in work


def preview_board(day, source=None):
    """The board that ``start_board`` would make for ``day``, read only (5.3).

    It runs the same plan and the same row builders on lot days that are
    never saved. Each lot day has ``rows``; each row has its ``horse`` and a
    ``who`` label. ``off`` lists the horses of these lots that do not go on
    the board, with the status that keeps them off.
    """
    from core.models import Horse
    from .models import Rider

    plan = _start_plan(day, source)
    preview = BoardPreview(plan.source, note=plan.note, nothing=plan.nothing,
                           any_lots=plan.any_lots, copy_from=plan.copy_from)
    if plan.nothing or not plan.lots:
        return preview
    on_board = on_board_horse_ids()
    lot_days = [LotDay(lot=lot, date=day, **_lot_day_fields(lot, plan.plans.get(lot.pk))) for lot in plan.lots]
    rows = _start_rows(lot_days, plan, None, on_board=on_board, save=False)
    horses = Horse.objects.only('pk', 'name').in_bulk({row.horse_id for row in rows})
    riders = Rider.objects.in_bulk({row.rider_id for row in rows if row.rider_id})
    for lot_day in lot_days:
        lot_day.rows = []
    for row in rows:
        row.horse = horses[row.horse_id]
        row.who = 'The owner' if row.rider_is_owner else (riders[row.rider_id].name if row.rider_id else '')
        row.lot_day.rows.append(row)
    preview.lot_days = lot_days
    preview.horse_count = len(rows)
    if plan.source != 'empty':
        members = (
            LotMember.objects.filter(lot__in=plan.lots, horse__is_active=True).exclude(horse_id__in=on_board)
            .select_related('horse', 'horse__training').order_by('horse__name')
        )
        for member in members:
            row = getattr(member.horse, 'training', None)
            label = row.get_status_display() if row else HorseTraining.Status.NOT_IN_TRAINING.label
            preview.off.append((member.horse.name, label))
    return preview


def start_choices(preview):
    """The data for "Choose horses" on the start page: every horse with its
    usual rider, and the horses and riders that each lot of the preview
    starts with. ``who`` is a rider as in ``forms.who_value``."""
    from .forms import who_value

    horses = horse_choices()
    defaults = horse_defaults([horse['id'] for horse in horses])
    for horse in horses:
        usual = defaults.get(horse['id'], {})
        horse['who'] = who_value(usual.get('rider_id'), usual.get('rider_is_owner')) or ''
    for lot_day in preview.lot_days:
        for row in lot_day.rows:
            row.who_value = who_value(row.rider_id, row.rider_is_owner) or ''
    return {
        'horses': horses,
        'lots': [
            {'id': lot_day.lot_id, 'name': lot_day.lot.name, 'base': [row.horse_id for row in lot_day.rows],
             'who': {row.horse_id: row.who_value for row in lot_day.rows}, 'off': [], 'added': [], 'chosen': {}}
            for lot_day in preview.lot_days
        ],
    }


@transaction.atomic
def add_lot_to_board(lot, day, *, user):
    """A lot with no lot day on a started board (made after it started)."""
    plan = LotWeekPlan.objects.filter(lot=lot, weekday=day.weekday(), no_lot=False).first()
    lot_day, created = LotDay.objects.get_or_create(
        lot=lot, date=day,
        defaults={
            'work_type': plan.work_type if plan and plan.work_type_id else lot.usual_work_type,
            'venue': plan.venue if plan else None,
            'start_time': lot.usual_time, 'created_by': user,
        },
    )
    if created:
        rows = _rows_from_members([lot_day], on_board_horse_ids(), horses_on_board(day), user)
        if rows:
            bulk_create_with_history(rows, Activity, default_user=user)
    return lot_day


# ─── Changing a lot day ──────────────────────────────────────────────

def _lock(lot_day):
    return LotDay.objects.select_for_update().get(pk=lot_day.pk)


def _save_rows(rows, user):
    if not rows:
        return
    now = timezone.now()
    for row in rows:
        row.updated_by = user
        row.updated_at = now
    bulk_update_with_history(rows, Activity, ROW_FIELDS, default_user=user)


@transaction.atomic
def set_lot_work(lot_day, *, work_type, start_time, notes, user, venue=None):
    """Change the lot's work, venue, time and notes for the day. The work and
    venue go to the Planned rows that still follow the lot; a horse's own
    change stays."""
    lot_day = _lock(lot_day)
    if not lot_day.is_open:
        raise BoardError(f"{lot_day.lot.name} is {lot_day.get_status_display().lower()}. Reopen it first.")
    lot_day.work_type = work_type
    lot_day.venue = venue
    lot_day.start_time = start_time
    lot_day.notes = notes
    lot_day.save()
    rows = list(lot_day.activities.select_for_update().filter(
        follows_lot=True, status=Activity.Status.PLANNED,
    ))
    for row in rows:
        row.work_type = work_type
        row.venue = venue
    _save_rows(rows, user)
    return len(rows)


@dataclass
class MarkLotResult:
    changed: int = 0
    left_yard: list = field(default_factory=list)   # horse names, rows left Planned
    charges: dict = field(default_factory=dict)     # phase 5: training.charges.sync counts


@transaction.atomic
def mark_lot_done(lot_day, *, user, today=None):
    """Planned → Done for every horse still on the yard. Did not work stays."""
    today = today or timezone.localdate()
    lot_day = _lock(lot_day)
    if lot_day.date > today:
        raise BoardError("Work cannot be Done on a date after today.")
    if lot_day.status == LotDay.Status.CANCELLED:
        raise BoardError(f"{lot_day.lot.name} is cancelled. Reopen it first.")
    result = MarkLotResult()
    rows = list(
        lot_day.activities.select_for_update(of=('self',)).select_related('horse')
        .filter(status=Activity.Status.PLANNED)
    )
    to_change = []
    for row in rows:
        if not row.horse.is_active:
            result.left_yard.append(row.horse.name)
            continue
        row.status = Activity.Status.DONE
        row.reason = ''
        row.lot_action = 'done'
        to_change.append(row)
    _save_rows(to_change, user)
    result.changed = len(to_change)
    result.charges = charges.sync(to_change)     # phase 5, in the same transaction
    lot_day.status = LotDay.Status.DONE
    lot_day.confirmed_by = user
    lot_day.confirmed_at = timezone.now()
    lot_day.save()
    return result


@transaction.atomic
def cancel_lot(lot_day, reason, *, user):
    """Planned → Did not work with one reason. Done stays Done. Any date."""
    if reason not in Activity.Reason.values:
        raise BoardError("Choose why the lot did not go out.")
    lot_day = _lock(lot_day)
    if lot_day.status == LotDay.Status.DONE:
        raise BoardError(f"{lot_day.lot.name} is done. Reopen it first.")
    rows = list(lot_day.activities.select_for_update().filter(status=Activity.Status.PLANNED))
    for row in rows:
        row.status = Activity.Status.NOT_DONE
        row.reason = reason
        row.lot_action = 'cancel'
    _save_rows(rows, user)
    lot_day.status = LotDay.Status.CANCELLED
    lot_day.confirmed_by = user
    lot_day.confirmed_at = timezone.now()
    lot_day.save()
    return len(rows)


@transaction.atomic
def reopen_lot(lot_day, *, user):
    """Change back only the rows a lot action set. No time limit (5.12)."""
    lot_day = _lock(lot_day)
    # of=('self',): the charge is an outer join, and PostgreSQL refuses
    # FOR UPDATE on the nullable side of one (core/tests/test_lock_lint.py).
    rows = list(
        lot_day.activities.select_for_update(of=('self',)).select_related('horse', 'extra_charge')
        .exclude(lot_action='')
    )
    billed = charges.refuse_if_billed(rows)
    if billed:
        raise BoardError(charges.billed_message(billed, 'record'))
    for row in rows:
        row.status = Activity.Status.PLANNED
        row.reason = ''
        row.lot_action = ''
    _save_rows(rows, user)
    charges.sync(rows)      # phase 5: the unbilled charges go
    lot_day.status = LotDay.Status.PLANNED
    lot_day.confirmed_by = None
    lot_day.confirmed_at = None
    lot_day.save()
    return len(rows)


# ─── One horse on the board ──────────────────────────────────────────

@dataclass
class AddResult:
    added: list = field(default_factory=list)     # horse names
    already: list = field(default_factory=list)   # horse names on this lot day
    left: list = field(default_factory=list)      # horse names not on the yard
    no_owner: int = 0       # Done with a price, and no current owner to charge


def _next_position(lot_day):
    top = lot_day.activities.aggregate(top=Max('position'))['top']
    return 0 if top is None else top + 1


@transaction.atomic
def add_horses(lot_day, horses, *, user, today=None):
    """Add horses to this lot day only. The standing lot does not change.
    A horse added to a lot that is done is Done with it."""
    today = today or timezone.localdate()
    lot_day = _lock(lot_day)
    if lot_day.status == LotDay.Status.CANCELLED:
        raise BoardError(f"{lot_day.lot.name} is cancelled. Reopen it first.")
    done = lot_day.status == LotDay.Status.DONE and lot_day.date <= today
    result = AddResult()
    present = set(lot_day.activities.values_list('horse_id', flat=True))
    free = {row.horse_id: row for row in free_rows(lot_day.date)}
    defaults = horse_defaults([h.pk for h in horses])
    for horse in horses:
        if not horse.is_active:
            result.left.append(horse.name)
            continue
        if horse.pk in present:
            result.already.append(horse.name)
            continue
        if horse.pk in free and not done:
            # On the board in no lot (planner phase 3): it moves into this lot.
            move_horse(free[horse.pk], lot_day, user=user)
            present.add(horse.pk)
            result.added.append(horse.name)
            continue
        row = _row(
            lot_day, horse.pk, _next_position(lot_day), user, defaults,
            status=Activity.Status.DONE if done else Activity.Status.PLANNED,
            lot_action='done' if done else '',
        )
        try:
            with transaction.atomic():
                row.save()
        except IntegrityError:
            result.already.append(horse.name)
            continue
        present.add(horse.pk)
        result.added.append(horse.name)
        if done:
            result.no_owner += charges.sync([row])['no_owner']     # phase 5: Done with a done lot
    return result


@transaction.atomic
def move_horse(activity, to_lot_day, *, user):
    """Move one row to another lot day of the same date."""
    activity = (
        Activity.objects.select_for_update(of=('self',)).select_related('horse', 'lot_day__lot').get(pk=activity.pk)
    )
    if to_lot_day.date != activity.date:
        raise BoardError("A horse can move only to a lot on the same date.")
    if activity.lot_day_id == to_lot_day.pk:
        return activity
    if not to_lot_day.is_open:
        raise BoardError(f"{to_lot_day.lot.name} is {to_lot_day.get_status_display().lower()}. Reopen it first.")
    if to_lot_day.activities.filter(horse_id=activity.horse_id).exists():
        raise BoardError(f"{activity.horse.name} is already in {to_lot_day.lot.name} on this date.")
    activity.lot_day = to_lot_day
    activity.position = _next_position(to_lot_day)
    if activity.status == Activity.Status.PLANNED:
        activity.follows_lot = True
        activity.work_type = to_lot_day.work_type
        activity.venue = to_lot_day.venue
    activity.lot_action = ''
    activity.updated_by = user
    activity.save()
    return activity


def apply_row_edit(activity, changed):
    """The rules for a board row changed in the record form (5.12):
    a new date takes it off the lot day, new work stops it following the
    lot, and a new status is the person's own, not the lot's."""
    if activity.lot_day_id and 'date' in changed:
        activity.lot_day = None
        activity.follows_lot = False
        activity.position = 0
    if activity.lot_day_id and ('work_type' in changed or 'venue' in changed):
        activity.follows_lot = False
    if 'status' in changed:
        activity.lot_action = ''
    return activity


# ─── Effects of the standing data on started boards ──────────────────

@dataclass
class StatusBoardResult:
    not_done: int = 0
    removed: int = 0
    added_to: object = None   # the lot day it was added to


@transaction.atomic
def apply_status_to_boards(horse, status, day, *, user, today=None):
    """Make the started boards follow a training status change (7.4).

    Off the board (Resting, Box rest, Not in training): Planned rows from
    ``day`` to today (or on ``day``, when it is later) become Did not work,
    "Resting or box rest" (the true record); Planned rows after that are
    deleted (they are plans). Rows before ``day`` do not change.
    Back on the board: the horse goes on today's board in its standing lot,
    if that board has started, the horse is not on it, and ``day`` is not
    after today (a horse back in work next week is not in today's lot).
    """
    today = today or timezone.localdate()
    result = StatusBoardResult()
    planned = board_rows().select_for_update().filter(horse=horse, status=Activity.Status.PLANNED)
    if status not in HorseTraining.ON_BOARD:
        last_past = max(day, today)
        rows = list(planned.filter(date__gte=day, date__lte=last_past))
        for row in rows:
            row.status = Activity.Status.NOT_DONE
            row.reason = Activity.Reason.RESTING
            row.lot_action = ''
        _save_rows(rows, user)
        result.not_done = len(rows)
        later = planned.filter(date__gt=last_past)
        result.removed = later.count()
        for row in later:
            row.delete()
        return result
    member = LotMember.objects.filter(horse=horse).first()
    if member is None or not horse.is_active or day > today:
        return result
    lot_day = LotDay.objects.filter(lot_id=member.lot_id, date=today, status=LotDay.Status.PLANNED).first()
    if lot_day and horse.pk not in horses_on_board(today):
        add_horses(lot_day, [horse], user=user, today=today)
        result.added_to = lot_day
    return result


def boards_started_from(day):
    """True when a board for ``day`` or a later date has started."""
    return LotDay.objects.filter(date__gte=day).exists()


@transaction.atomic
def remove_from_started_boards(horse, lot, *, today=None):
    """Planned rows of this horse in this lot, today and later, are deleted."""
    today = today or timezone.localdate()
    rows = Activity.objects.filter(
        horse=horse, lot_day__lot=lot, lot_day__date__gte=today, status=Activity.Status.PLANNED,
    )
    count = rows.count()
    for row in rows:
        row.delete()
    return count
