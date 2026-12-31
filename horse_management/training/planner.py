"""The planner: one day plan, three views (docs/TRAINING_PLANNER_PLAN.md).

The rows of a board do not change between views; only the grouping does.
``rider_columns`` and ``grid`` group the rows the board view already read.
``not_planned`` is the tray. ``place`` is the one way to move a horse or
give it to a rider, for every view (phase 1: the Move or give sheet;
phase 2: drag and tap, then tap).
"""

from dataclasses import dataclass, field

from django.db import transaction

from . import board
from .models import Activity, HorseTraining, LotMember, Rider, TrainingSettings

VIEWS = tuple(TrainingSettings.PlanView.values)
COOKIE = 'training_view'
OWNER_KEY = 'owner'
NONE_KEY = 'none'


def chosen_view(request, settings_row):
    """``?view=`` first, then this device's last choice, then the yard's (PL2)."""
    value = request.GET.get('view', '')
    if value in VIEWS:
        return value, True
    value = request.COOKIES.get(COOKIE, '')
    if value in VIEWS:
        return value, False
    return settings_row.plan_view, False


@dataclass
class Column:
    key: str            # rider pk, 'owner' or 'none'
    name: str
    rows: list = field(default_factory=list)


def _rider_key(row):
    if row.rider_is_owner:
        return OWNER_KEY
    return str(row.rider_id) if row.rider_id else NONE_KEY


def _columns(rows):
    """Every active rider (PL8), the owner when a row has the owner, then
    "No rider yet". A rider who is archived but has a row today shows too."""
    columns = {str(r.pk): Column(str(r.pk), r.name) for r in Rider.objects.active()}
    for row in rows:
        if row.rider_id and str(row.rider_id) not in columns:
            columns[str(row.rider_id)] = Column(str(row.rider_id), row.rider.name)
    if any(row.rider_is_owner for row in rows):
        columns[OWNER_KEY] = Column(OWNER_KEY, 'The owner')
    columns[NONE_KEY] = Column(NONE_KEY, 'No rider yet')
    return columns


class _NoLot:
    """The "No lot" place of a board (PL6): a lot day that is not one."""
    pk = 'none'
    is_open = True

    def __bool__(self):
        return False


NO_LOT = _NoLot()


def rider_columns(lot_days, free=()):
    """By rider: one column for each rider. The horses in lot order, then
    the horses in no lot (``free``) in the rider's order (phase 3)."""
    rows = [row for lot_day in lot_days for row in lot_day.rows]
    for lot_day in lot_days:
        for row in lot_day.rows:
            row.planner_lot = lot_day
    for row in free:
        row.planner_lot = None
    rows += list(free)
    columns = _columns(rows)
    for row in rows:
        columns[_rider_key(row)].rows.append(row)
    for column in columns.values():
        seen = set()
        for row in column.rows:
            # PL7. A horse that does not go out is not the one this rider rides,
            # so the other horse in that lot is not a second horse.
            goes = row.status != Activity.Status.NOT_DONE
            # "No rider yet" is not a person: nobody leads those horses.
            row.leads = (goes and column.key != 'none'
                         and row.lot_day_id is not None and row.lot_day_id in seen)
            if goes:
                seen.add(row.lot_day_id)
    return list(columns.values())


def grid(lot_days, free=(), *, no_lot=False):
    """Riders × lots: ``[(column, [(lot day, cell rows) for each lot])]``.
    ``no_lot``: a last "No lot" column (a board with horses in no lot)."""
    columns = rider_columns(lot_days, free)
    out = []
    for column in columns:
        cells = [(lot_day, [row for row in column.rows if row.lot_day_id == lot_day.pk]) for lot_day in lot_days]
        if no_lot:
            cells.append((NO_LOT, [row for row in column.rows if row.lot_day_id is None]))
        out.append((column, cells))
    return out


def not_planned(day):
    """Horses in work, on the yard, with no row on this date's board (the tray)."""
    taken = board.horses_on_board(day)
    statuses = (
        HorseTraining.objects.filter(status__in=HorseTraining.ON_BOARD, horse__is_active=True)
        .exclude(horse_id__in=taken).select_related('horse').order_by('horse__name')
    )
    lots = dict(LotMember.objects.filter(horse_id__in=[s.horse_id for s in statuses])
                .values_list('horse_id', 'lot_id'))
    return [(s.horse, lots.get(s.horse_id)) for s in statuses]


class PlaceError(Exception):
    pass


def _set_rider(row, who, user):
    from .forms import parse_who
    rider, is_owner = parse_who(who)
    if who and not is_owner and rider is None:
        raise PlaceError("Choose a rider from the list.")
    if (row.rider_id, row.rider_is_owner) == (rider.pk if rider else None, is_owner):
        return False
    row.rider = rider
    row.rider_is_owner = is_owner
    row.updated_by = user
    row.save(update_fields=['rider', 'rider_is_owner', 'updated_by', 'updated_at'])
    return True


def state(row):
    """What Undo needs to put a row back: its lot, its rider, its place."""
    from .forms import who_value
    return {
        'row': row.pk, 'lot_day': row.lot_day_id or NO_LOT.pk,
        'who': who_value(row.rider_id, row.rider_is_owner),
        'position': _index(row) if row.lot_day_id else None,
    }


def _index(row):
    ids = list(
        Activity.objects.filter(lot_day_id=row.lot_day_id).order_by('position', 'pk').values_list('pk', flat=True)
    )
    return ids.index(row.pk) if row.pk in ids else None


def _reorder(row, position):
    """Put the row at ``position`` in its lot day (phase 2: drag in a lot)."""
    rows = list(Activity.objects.filter(lot_day_id=row.lot_day_id).exclude(pk=row.pk).order_by('position', 'pk'))
    position = max(0, min(position, len(rows)))
    rows.insert(position, row)
    for number, each in enumerate(rows):
        if each.position != number:
            Activity.objects.filter(pk=each.pk).update(position=number)
            each.position = number


def _reorder_rider(row, position):
    """A horse in no lot, at ``position`` in its rider's column (phase 3).
    The column shows the rider's horses in lots first; they keep their order."""
    same = (
        board.board_rows(row.date).filter(rider_id=row.rider_id, rider_is_owner=row.rider_is_owner)
    )
    in_lots = same.filter(lot_day__isnull=False).count()
    free = list(same.filter(lot_day__isnull=True).exclude(pk=row.pk).order_by('rider_position', 'pk'))
    position = max(0, min(position - in_lots, len(free)))
    free.insert(position, row)
    for number, each in enumerate(free):
        if each.rider_position != number:
            Activity.objects.filter(pk=each.pk).update(rider_position=number)
            each.rider_position = number


def _first_work(horse):
    """The work of a horse planned in no lot: its lot's usual work, else the
    first work type of the yard that is not a rest."""
    from .models import WorkType
    from . import services
    lot = services.standing_lot(horse)
    if lot is not None and lot.usual_work_type.is_active:
        return lot.usual_work_type
    return WorkType.objects.active().exclude(kind=WorkType.Kind.REST).order_by('position', 'name').first()


def _plan_free(day, horse, user, work_type=None):
    """A board row for ``horse`` on ``day`` in no lot, with its usual rider."""
    if not horse.is_active:
        raise PlaceError(f"{horse.name} has left the yard.")
    work_type = work_type or _first_work(horse)
    if work_type is None:
        raise PlaceError("Add a work type in Set up first.")
    defaults = board.horse_defaults([horse.pk]).get(horse.pk, {})
    last = board.free_rows(day).order_by('-rider_position').values_list('rider_position', flat=True).first()
    return Activity.objects.create(
        horse=horse, date=day, work_type=work_type, status=Activity.Status.PLANNED,
        source=Activity.Source.BOARD, lot_day=None, follows_lot=False,
        rider_id=defaults.get('rider_id'), rider_is_owner=defaults.get('rider_is_owner', False),
        gear=defaults.get('gear', ''), rider_position=(last or 0) + 1,
        created_by=user, updated_by=user,
    )


def _leave_lot(activity, user):
    """Take a row out of its lot, to no lot (phase 3). Only planned work."""
    if activity.status != Activity.Status.PLANNED:
        raise PlaceError(f"{activity.horse.name} is {activity.get_status_display().lower()} in its lot. Only planned work can leave a lot.")
    activity.lot_day = None
    activity.follows_lot = False
    activity.position = 0
    activity.lot_action = ''
    activity.updated_by = user
    activity.save()
    return activity


@transaction.atomic
def remove_planned(row):
    """Undo of a horse planned from the tray: the planned row goes. Only a
    Planned row with no instruction, note or result."""
    if row.status != Activity.Status.PLANNED or row.instructions.strip() or row.notes.strip():
        raise PlaceError(f"{row.horse.name} has a record for this date now. Remove it from its menu.")
    row.delete()


@transaction.atomic
def place(day, *, user, activity=None, horse=None, lot_day=None, who=None, position=None, work_type=None):
    """Put a horse in a lot, give it to a rider, or both.

    ``activity``: a row on this date's board. ``horse``: a horse from the
    tray (or a horse already on the board, which then moves). ``lot_day``:
    the lot for the day, ``NO_LOT`` for no lot (phase 3), or None to keep
    the lot. ``who``: a rider pk, 'owner', '' for no rider, or None to keep
    the rider. ``position``: the place in the lot, or in the rider's column
    for a horse in no lot. The rules are those of ``board.move_horse`` and
    ``board.add_horses``. Returns the row.
    """
    if lot_day and lot_day.date != day:
        raise PlaceError("That lot is on another date.")
    # One move of a horse at a time: two drops of one tray horse at once
    # made two rows (no database rule stops a row in no lot twice).
    from core.models import Horse
    horse_id = horse.pk if horse is not None else (activity.horse_id if activity is not None else None)
    if horse_id is None:
        raise PlaceError("Choose a horse.")
    Horse.objects.select_for_update().filter(pk=horse_id).first()
    if activity is None and horse is not None:
        activity = board.board_rows(day).filter(horse=horse).first()
    if activity is None:
        if horse is None or lot_day is None:
            raise PlaceError("Choose a lot for the horse.")
        if lot_day is NO_LOT:
            activity = _plan_free(day, horse, user, work_type)
        else:
            if not lot_day.is_open:
                raise PlaceError(f"{lot_day.lot.name} is {lot_day.get_status_display().lower()}. Reopen it first.")
            result = board.add_horses(lot_day, [horse], user=user)
            if result.left:
                raise PlaceError(f"{horse.name} has left the yard.")
            activity = Activity.objects.get(horse=horse, lot_day=lot_day)
    else:
        if activity.date != day or not board.board_rows(day).filter(pk=activity.pk).exists():
            raise PlaceError("That horse is not on this board.")
        if lot_day is NO_LOT:
            if activity.lot_day_id is not None:
                activity = _leave_lot(activity, user)
        elif lot_day is not None and lot_day.pk != activity.lot_day_id:
            if activity.lot_day_id is None and activity.status != Activity.Status.PLANNED:
                raise PlaceError(f"{activity.horse.name} is {activity.get_status_display().lower()} in no lot. "
                                 "Only planned work moves into a lot.")
            try:
                activity = board.move_horse(activity, lot_day, user=user)
            except board.BoardError as error:
                raise PlaceError(str(error)) from error
    if who is not None:
        _set_rider(activity, who, user)
    if position is not None:
        if activity.lot_day_id:
            if lot_day is not None or who is None:      # a drop in a lot, not on a rider
                _reorder(activity, position)
        else:
            _reorder_rider(activity, position)
    return activity
