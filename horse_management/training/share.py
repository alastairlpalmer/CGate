"""The day's lots as plain text, to send to the team
(docs/TRAINING_BOARD_REDESIGN_PLAN.md, 5.5).

Plain functions: the caller gives lot days whose ``rows`` are already read.
The text has no markup, so it reads the same in WhatsApp, Messages and Mail.
"""

from .models import Activity, LotDay


def _lot_head(lot_day):
    head = lot_day.lot.name
    if lot_day.start_time:
        head += f", {lot_day.start_time:%H:%M}"
    work = lot_day.work_type.name
    if lot_day.venue_id:
        work += f", {lot_day.venue.name}"
    line = f"{head}. {work}"
    if lot_day.status == LotDay.Status.CANCELLED:
        line += " (cancelled)"
    return line


def _row_line(number, row, lot_day):
    line = f"{number}. {row.horse.name}"
    if row.rider_label:
        line += f" - {row.rider_label}"
    if row.gear:
        line += f" ({row.gear})"
    extra = []
    if not row.follows_lot and row.work_type_id != lot_day.work_type_id:
        extra.append(row.work_type.name)        # the horse's own work
    if row.instructions.strip():
        extra.append(row.instructions.strip())
    if extra:
        line += '. ' + '. '.join(extra)
    return line


def lot_text(lot_day):
    """One lot: its time, work and venue, its note, then each horse that goes
    out with its rider, gear, own work and instruction. Horses that do not
    go out are on one line at the end, with the reason."""
    lines = [_lot_head(lot_day)]
    if lot_day.notes.strip():
        lines.append(lot_day.notes.strip())
    out, number = [], 0
    for row in lot_day.rows:
        if row.status == Activity.Status.NOT_DONE:
            out.append(f"{row.horse.name} ({row.get_reason_display().lower()})")
            continue
        number += 1
        lines.append(_row_line(number, row, lot_day))
    if not lot_day.rows:
        lines.append("No horses.")
    if out:
        lines.append("Not going out: " + ', '.join(out))
    return '\n'.join(lines)


def day_title(day):
    return f"Lots, {day:%a} {day.day} {day:%b}"


def free_text(rows):
    """The horses on the board in no lot (planner phase 3), with their rider."""
    lines = ['Not in a lot']
    for number, row in enumerate([r for r in rows if r.status != Activity.Status.NOT_DONE], start=1):
        line = f"{number}. {row.horse.name}"
        if row.rider_label:
            line += f" - {row.rider_label}"
        line += f". {row.work_type.name}"
        if row.instructions.strip():
            line += f". {row.instructions.strip()}"
        lines.append(line)
    return '\n'.join(lines)


def board_text(day, lot_days, note='', free=()):
    """The whole board for ``day``: the title, the note for the day, each lot,
    then the horses in no lot."""
    head = day_title(day)
    if note and note.strip():
        head += '\n' + note.strip()
    parts = [head] + [lot_text(lot_day) for lot_day in lot_days]
    if free:
        parts.append(free_text(free))
    return '\n\n'.join(parts)


def rider_text(day, columns, note=''):
    """The day by rider (planner plan, 4.6): one line for each rider with
    horses, each horse with its lot and instruction. A second horse in one
    lot is "leads"."""
    head = f"Riders, {day:%a} {day.day} {day:%b}"
    if note and note.strip():
        head += '\n' + note.strip()
    lines = [head, '']
    for column in columns:
        rows = [r for r in column.rows if r.status != Activity.Status.NOT_DONE]
        if not rows:
            continue
        parts = []
        for row in rows:
            lot = getattr(row, 'planner_lot', None) or row.lot_day
            text = f"{'leads ' if getattr(row, 'leads', False) else ''}{row.horse.name}"
            if lot is None:
                text += f" ({row.work_type.name})"      # no lot: the work is the horse's own
            if row.instructions.strip():
                text += f" ({row.instructions.strip()})"
            if getattr(row, 'leads', False) or lot is None:
                parts.append(text)
            else:
                parts.append(f"{lot.lot.name} {text}")
        merged = []
        for part, row in zip(parts, rows):
            if getattr(row, 'leads', False) and merged:
                merged[-1] += ', ' + part
            else:
                merged.append(part)
        lines.append(f"{column.name}: " + ' · '.join(merged))
    if len(lines) == 2:
        lines.append('No horses.')
    return '\n'.join(lines)
