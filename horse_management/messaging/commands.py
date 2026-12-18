"""Short commands in a message, in a fixed format with no AI
(docs/MESSAGING_CAPTURE_PLAN.md, section 6b).

Questions (nothing is saved):

    where <horse>       where the horse is, its owner, its last note
    due                 the work that needs action today
    field <field>       the horses in a field and its last feed

Records (the person confirms with Save; Undo for 24 hours):

    weight <horse> <kg>         a weight of the horse
    move <horse> to <field>     a move of the horse, today

A feed out ("fed ...") is in messaging/feed.py.

A command must name one horse and one field. When more than one matches,
the reply gives the names and the person sends the message again. No name
of a horse or a field is in this code: they come from the yard's records.

A message that starts with one of these words but is not in the format is
a note, as before, if it is long. If it is short, the reply is the format.
"""

import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.models import Horse, Location
from core.permissions import LEVEL_FULL, LEVEL_VIEW, has_feature_access

from . import feed
from .models import Capture

# A message of more words than this, that is not in a format, is a note.
SHORT = 6
NAMES = 6
HORSES_IN_FIELD = 25
DUE_ROWS = 10
MIN_KG, MAX_KG = Decimal('20'), Decimal('1500')

FORMATS = (
    'where <horse>\n'
    'due\n'
    'field <field>\n'
    'weight <horse> <kg>\n'
    'move <horse> to <field>\n'
    'fed 1 large bale <field>\n'
    'fed today'
)


def _reply(text, buttons=None, **options):
    from .capture import Reply

    return Reply(text, buttons or [], **options)


def _may(user, feature, level=LEVEL_VIEW):
    return user.is_active and has_feature_access(user, feature, level)


def _horses():
    return Horse.objects.filter(is_active=True)


def _find_horses(name):
    """The horses on the yard with this name; else those with it in their name."""
    exact = list(_horses().filter(name__iexact=name)[:NAMES + 1])
    if len(exact) == 1:
        return exact
    return list(_horses().filter(name__icontains=name).order_by('name')[:NAMES + 1])


def _one(found, what, name):
    """``(record, None)`` when one matches, else ``(None, the reply)``."""
    if len(found) == 1:
        return found[0], None
    if not found:
        return None, _reply(f'No {what} has "{name[:60]}" in its name. Nothing is saved.')
    names = ', '.join(str(row.name) for row in found[:NAMES])
    more = ' and more' if len(found) > NAMES else ''
    return None, _reply(
        f'More than one {what} has "{name[:60]}" in its name: {names}{more}. '
        'Send the message again with more of the name.')


def _day_text(day):
    return f'{day:%a} {day.day} {day:%b %Y}'


def new(link, text, message_ref):
    """The reply to a text that is a command, or None when it is not one."""
    words = (text or '').split()
    if not words:
        return None
    word, rest = words[0].lower().rstrip(':'), ' '.join(words[1:]).strip()
    handler = {'where': _where, 'due': _due, 'field': _field, 'weight': _weight, 'move': _move}.get(word)
    if handler is None:
        return feed.new(link, text, message_ref)
    reply = handler(link, rest, message_ref)
    if reply is None and len(words) <= SHORT:
        return _reply(f'EquiTab did not understand this. The formats are:\n{FORMATS}')
    return reply


# ── Questions ────────────────────────────────────────────────────────────

def _where(link, name, message_ref):
    if not name:
        return None
    name = name.rstrip('?').strip()
    if re.fullmatch(r'is\s+.+', name, re.I):
        name = name[2:].strip()
    if not _may(link.user, 'horses'):
        return _reply('Your role in EquiTab cannot see horses.')
    found = _find_horses(name)
    if not found:
        if len(name.split()) >= SHORT:
            return None     # a note that starts with "Where"
        return _reply(f'No horse on the yard has "{name[:60]}" in its name.')
    if len(found) > 3:
        return _one(found, 'horse', name)[1]
    return _reply('\n\n'.join(_horse_lines(horse) for horse in found))


def _horse_lines(horse):
    placement = horse.current_placement
    lines = [horse.name]
    if placement is not None:
        place = placement.location
        lines.append(f'Field: {feed._place_label(place, True)}, from {_day_text(placement.start_date)}')
    else:
        lines.append('Field: none now')
    owner = horse.current_owner
    if owner is not None:
        lines.append(f'Owner: {owner.name}')
    note = horse.diary_notes.select_related('created_by').first()
    if note is not None:
        day = timezone.localtime(note.created_at).date()
        text = note.text if len(note.text) <= 200 else f'{note.text[:200]}…'
        lines.append(f'Last note ({_day_text(day)}): {text}')
    return '\n'.join(lines)


def _due(link, rest, message_ref):
    if rest.lower() not in ('', 'today', 'now'):
        return None
    from django.urls import reverse

    from notifications.centre import _live_rows, _row_fields
    from notifications.mail import absolute_url

    rows = [_row_fields(row) for row in _live_rows(link.user, timezone.localdate())]
    if not rows:
        return _reply('Nothing needs action now.')
    lines = [f'Needs action: {len(rows)}']
    for row in rows[:DUE_ROWS]:
        mark = 'Overdue: ' if row['severity'] == 'overdue' else ''
        body = f" ({row['body'][:120]})" if row['body'] else ''
        lines.append(f"• {mark}{row['title']}{body}")
    if len(rows) > DUE_ROWS:
        lines.append(f'and {len(rows) - DUE_ROWS} more')
    address = absolute_url(reverse('dashboard') + '?notifications=action') or ''
    buttons = [[('Open in EquiTab', address)]] if address.startswith('https://') else []
    return _reply('\n'.join(lines), buttons)


def _field(link, name, message_ref):
    if not name:
        return None
    user = link.user
    if not _may(user, 'locations'):
        return _reply('Your role in EquiTab cannot see locations.')
    found = feed._find(name)
    if not found and len(name.split()) >= SHORT:
        return None     # a note that starts with "Field"
    place, problem = _one(found, 'field', name)
    if place is None:
        return problem
    lines = [feed._place_label(place, True)]
    if _may(user, 'horses'):
        names = list(
            _horses().filter(placements__location=place, placements__end_date__isnull=True)
            .order_by('name').values_list('name', flat=True).distinct()[:HORSES_IN_FIELD + 1])
        if names:
            more = ' and more' if len(names) > HORSES_IN_FIELD else ''
            shown = names[:HORSES_IN_FIELD]
            lines.append(f"Horses ({len(shown)}{'+' if more else ''}): {', '.join(shown)}{more}")
        else:
            lines.append('Horses: none')
    if _may(user, 'feed'):
        last = place.feed_outs.order_by('-date', '-pk').first()
        if last is not None:
            lines.append(f'Last feed: {_day_text(last.date)}, {feed.describe(last)}')
        else:
            lines.append('Last feed: none recorded')
    return _reply('\n'.join(lines))


# ── Records ──────────────────────────────────────────────────────────────

def _capture(link, kind, message_ref, text, **values):
    from .capture import _new_capture

    return _new_capture(link, kind, message_ref, text=text[:500], state=Capture.State.NEEDS_DETAILS, **values)


def _confirm(capture, text):
    return _reply(text, [[('Save', f'c:{capture.pk}:y')], [('Cancel', f'c:{capture.pk}:x')]])


_WEIGHT = re.compile(r'^(.+?)\s+(\d+(?:[.,]\d+)?)\s*(?:kgs?|kilos?)?$', re.I)


def can_record_weight(user):
    # The same access as the Weight and condition form (health).
    return _may(user, 'health', LEVEL_FULL)


def _weight(link, rest, message_ref):
    match = _WEIGHT.match(rest)
    if match is None:
        return None
    name = match.group(1).strip()
    try:
        kg = Decimal(match.group(2).replace(',', '.')).quantize(Decimal('0.1'))
    except InvalidOperation:
        return None
    if not can_record_weight(link.user):
        return _reply('Your role in EquiTab cannot record a weight. Speak to an administrator of your yard.')
    if not MIN_KG <= kg <= MAX_KG:
        return _reply(f'The weight must be from {MIN_KG} kg to {MAX_KG} kg. Nothing is saved.')
    horse, problem = _one(_find_horses(name), 'horse', name)
    if horse is None:
        return problem
    capture = _capture(link, Capture.Kind.WEIGHT, message_ref, f'weight {rest}', horse=horse, quantity=kg)
    if capture is None:
        return None
    return _confirm(capture, f'Weight, not saved yet:\n{horse.name}: {_kg(kg)} kg\nDate: {_day_text(_day(capture))}')


def _kg(value):
    return f'{Decimal(value).normalize():f}'


def _day(capture):
    return timezone.localtime(capture.created_at).date()


def can_move(user):
    # The same access as the Move form of a horse.
    return _may(user, 'horses', LEVEL_FULL)


def _split(rest):
    """``(horse, field)`` from "bella to top field" or "bella top field".
    With no "to", each place to cut the words is tried: the one where a
    horse and a field are found is used."""
    words = rest.split()
    if 'to' in [word.lower() for word in words[1:-1]]:
        at = len(words) - 1 - [word.lower() for word in reversed(words)].index('to')
        cuts = [(words[:at], words[at + 1:])]
    else:
        cuts = [(words[:at], words[at:]) for at in range(len(words) - 1, 0, -1)]
    best = None
    for horse_words, place_words in cuts:
        horse_name, place_name = ' '.join(horse_words), ' '.join(place_words)
        horses, places = _find_horses(horse_name), feed._find(place_name)
        if horses and places:
            if len(horses) == 1 and len(places) == 1:
                return horse_name, place_name
            best = best or (horse_name, place_name)
    return best or (' '.join(cuts[0][0]), ' '.join(cuts[0][1]))


def _move(link, rest, message_ref):
    if len(rest.split()) < 2:
        return None
    if not can_move(link.user):
        return _reply('Your role in EquiTab cannot move a horse. Speak to an administrator of your yard.')
    horse_name, place_name = _split(rest)
    if not _find_horses(horse_name) and len(rest.split()) > SHORT - 1:
        return None
    horse, problem = _one(_find_horses(horse_name), 'horse', horse_name)
    if horse is None:
        return problem
    place, problem = _one(feed._find(place_name), 'field', place_name)
    if place is None:
        return problem
    current = horse.current_placement
    if current is None:
        return _reply(f'{horse.name} has no stay on the yard now. Log the arrival in EquiTab. Nothing is saved.')
    if current.location_id == place.pk:
        return _reply(f'{horse.name} is in {place.name} already. Nothing is saved.')
    capture = _capture(link, Capture.Kind.MOVE, message_ref, f'move {rest}', horse=horse, location=place)
    if capture is None:
        return None
    return _confirm(
        capture,
        f'Move, not saved yet:\n{horse.name}: {current.location.name} to {feed._place_label(place, True)}\n'
        f'Date: {_day_text(_day(capture))}\nThe owner and the rate stay the same.')


# ── Buttons ──────────────────────────────────────────────────────────────

def press(capture, action, value):
    """Save of a weight or a move. The caller holds the lock on the
    capture and has checked that it is open."""
    if action != 'y':
        return _reply('This is no longer available.', notice=True)
    if capture.horse is None or not capture.horse.is_active:
        return _cancel(capture, 'This horse is not on the yard now. Nothing is saved.')
    if capture.kind == Capture.Kind.WEIGHT:
        return _save_weight(capture)
    return _save_move(capture)


def _cancel(capture, text):
    capture.state = Capture.State.CANCELLED
    capture.save(update_fields=['state'])
    return _reply(text, replace=True)


def _saved(capture, text, **data):
    capture.data = {**(capture.data or {}), **data}
    capture.state = Capture.State.SAVED
    capture.saved_at = timezone.now()
    capture.save()
    return _reply(text, [[('Undo', f'c:{capture.pk}:u')]], replace=True)


def _sender(capture):
    user = capture.link.user
    return f'Sent from {capture.link.get_platform_display()} by {user.get_full_name() or user.get_username()}.'


def _save_weight(capture):
    from health.models import HorseMeasurement

    if not can_record_weight(capture.link.user):
        return _reply('Your role in EquiTab cannot record a weight now. Nothing is saved.', replace=True)
    row = HorseMeasurement.objects.create(
        horse=capture.horse, date=_day(capture), weight_kg=capture.quantity, notes=_sender(capture),
        organisation_id=capture.organisation_id,
    )
    return _saved(capture, f'Saved: {capture.horse.name} {_kg(capture.quantity)} kg.', measurement=row.pk)


def _save_move(capture):
    from core.services import PlacementService

    if not can_move(capture.link.user):
        return _reply('Your role in EquiTab cannot move a horse now. Nothing is saved.', replace=True)
    horse, place = capture.horse, capture.location
    if place is None or place.is_archived:
        return _cancel(capture, 'This field is not in use now. Nothing is saved.')
    day = timezone.localdate()
    try:
        with transaction.atomic():
            placement = PlacementService.move_horse(
                horse, new_location=place, move_date=day, notes=_sender(capture))
    except ValidationError as error:
        return _cancel(capture, f"EquiTab cannot make this move: {' '.join(error.messages)} Nothing is saved.")
    except IntegrityError:
        return _cancel(capture, 'This move clashed with a different change to the horse. Nothing is saved.')
    return _saved(
        capture, f'Saved: {horse.name} moved to {place.name}.',
        placement=placement.pk, destination=place.pk, day=day.isoformat())


def undo(capture):
    """Undo of a saved weight or move. The caller has checked the state."""
    from datetime import date

    from .capture import UNDO_HOURS

    if capture.saved_at < timezone.now() - timedelta(hours=UNDO_HOURS):
        return _reply(f'Undo stops after {UNDO_HOURS} hours. Change it in EquiTab.', notice=True)
    data = capture.data or {}
    name = capture.horse.name if capture.horse else 'the horse'
    if capture.kind == Capture.Kind.WEIGHT:
        from health.models import HorseMeasurement

        if not can_record_weight(capture.link.user):
            return _reply('Your role in EquiTab cannot do this now.', notice=True)
        HorseMeasurement.objects.filter(pk=data.get('measurement'), horse=capture.horse).delete()
        text = f'Undone. The weight of {name} is removed.'
    else:
        from core.services import PlacementService

        if not can_move(capture.link.user):
            return _reply('Your role in EquiTab cannot do this now.', notice=True)
        restored, failed, _gone = PlacementService.undo_move_group(
            [data.get('placement')], destination_id=data.get('destination'),
            move_date=date.fromisoformat(data['day']),
        )
        if failed:
            return _reply(f'Not put back: {failed[0][1]} Change it in EquiTab.'[:200], notice=True)
        where = f' in {restored[0].location.name}' if restored else ''
        text = f'Undone. {name} is back{where}.'
    capture.state = Capture.State.UNDONE
    capture.save(update_fields=['state'])
    return _reply(text, replace=True)
