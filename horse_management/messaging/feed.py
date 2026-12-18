"""A feed out from a message: "fed 1 large bale top field".

A fixed format, no AI (docs/MESSAGING_CAPTURE_PLAN.md, "Feed"):

    fed <how much> <unit> [of <feed>] [to] <field>

- The message starts with "fed" or "feed".
- How much: a number (2, 0.5, 1.5), or a word (a, one to ten, half).
- Unit: small bale, large bale, round bale, large square bale, bag, kg,
  tonne. "bale" alone: the bot asks which.
- Feed: the name of one of the yard's feed types (Settings, Feed Types),
  for example hay, haylage, straw. With a bale and no feed, it is the
  type named Hay, if the yard has one. Otherwise the bot asks.
- Field: the name of a location of the yard, or part of it. The names come
  from the yard's own locations; none is in this code.
- "fed yesterday 1 large bale top field": the day before. With no day, today.
- "fed today" alone: the list of the feed outs of today.

The person confirms with a button before the record is saved. The saved
record is a ``billing.FeedOut``, the same as the Feed out form makes, with
no recharge to owners. Undo deletes it, for 24 hours.
"""

import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from billing.feed import cost_from_stock
from billing.models import DEFAULT_FEED_TYPES, FeedOut, FeedType, FeedUnit
from core.models import Location
from core.permissions import LEVEL_FULL, has_feature_access

from .models import Capture

LOCATION_BUTTONS = 8
MAX_QUANTITY = Decimal('9999')

FORMAT = (
    'To record feed, send for example:\n'
    'fed 1 large bale top field\n'
    'fed 2 small bales of haylage to top field\n'
    'fed 3 bags of hard feed top field\n\n'
    'Units: small bale, large bale, round bale, large square bale, bag, kg, tonne.'
)

_START = re.compile(r'^\s*(?:fed|feed)\b[\s:,-]*', re.I)
_WORDS = {
    'a': '1', 'an': '1', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5',
    'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'half': '0.5', '½': '0.5',
}
_QUANTITY = re.compile(
    r'^(?:(\d+(?:[.,]\d+)?)|(' + '|'.join(_WORDS) + r')\b(?:\s+an?\b)?)\s*', re.I)
_DAY = re.compile(r'^(yesterday|today)\b[\s:,-]*', re.I)
# The longest names first. '' is "bale" alone: the person selects which.
_UNITS = (
    (r'large\s+square\s+bales?', FeedUnit.LARGE_SQUARE),
    (r'(?:large|big)\s+bales?', FeedUnit.LARGE_BALES),
    (r'small\s+bales?', FeedUnit.SMALL_BALES),
    (r'round\s+bales?', FeedUnit.ROUND_BALES),
    (r'bales?', ''),
    (r'bags?', FeedUnit.BAGS),
    (r'(?:kgs?|kilos?|kilograms?)', FeedUnit.KG),
    (r'(?:tonnes?|tons?)', FeedUnit.TONNES),
)
# The names that parse() knows when it is not given the yard's own.
DEFAULT_NAMES = tuple(name for _key, name, _category in DEFAULT_FEED_TYPES)
# The feed of a bale with no feed named, if the yard has a type of this name.
BALE_FEED = 'Hay'
FEED_BUTTONS = 10
_BALES = (FeedUnit.SMALL_BALES, FeedUnit.LARGE_BALES, FeedUnit.ROUND_BALES, FeedUnit.LARGE_SQUARE)
# One and many, as a person says them.
_UNIT_WORDS = {
    FeedUnit.SMALL_BALES: ('small bale', 'small bales'),
    FeedUnit.LARGE_BALES: ('large bale', 'large bales'),
    FeedUnit.ROUND_BALES: ('round bale', 'round bales'),
    FeedUnit.LARGE_SQUARE: ('large square bale', 'large square bales'),
    FeedUnit.BAGS: ('bag', 'bags'),
    FeedUnit.KG: ('kg', 'kg'),
    FeedUnit.TONNES: ('tonne', 'tonnes'),
}


def can_record_feed(user):
    # The same access as the Feed out form (billing.views.feed_out_create).
    return user.is_active and has_feature_access(user, 'feed', LEVEL_FULL)


def _take(patterns, text):
    """The value of the first pattern at the start of ``text`` and the
    text after it, or (None, text)."""
    for pattern, value in patterns:
        match = re.match(rf'{pattern}\b\s*', text, re.I)
        if match:
            return value, text[match.end():]
    return None, text


def _feed_patterns(names):
    """(pattern, name) for each feed name, the longest first, so that
    "haylage" is not read as "hay". A plural "s" is optional."""
    patterns = []
    for name in sorted({n.strip() for n in names if n and n.strip()}, key=len, reverse=True):
        words = [re.escape(word) for word in name.split()]
        last = words[-1]
        words[-1] = (last[:-1] if last.lower().endswith('s') else last) + 's?'
        patterns.append((r'\s+'.join(words), name))
    return patterns


def parse(text, feed_names=DEFAULT_NAMES):
    """``(quantity, unit, feed, place)`` from a message in the fixed
    format, or None when the message is not a feed out. ``feed`` is one of
    ``feed_names`` as given. ``unit`` and ``feed`` can be '' (the person
    selects them)."""
    start = _START.match(text or '')
    if start is None:
        return None
    rest = _DAY.sub('', text[start.end():], count=1)
    number = _QUANTITY.match(rest)
    if number is None:
        return None
    try:
        quantity = Decimal((number.group(1) or _WORDS[number.group(2).lower()]).replace(',', '.'))
    except InvalidOperation:
        return None
    rest = rest[number.end():]
    feeds = _feed_patterns(feed_names)
    # "2 hay bales" and "2 bales of hay" are the same.
    feed_type, rest = _take(feeds, rest)
    unit, rest = _take(_UNITS, rest)
    if unit is None:
        return None
    if feed_type is None:
        rest = re.sub(r'^of\b\s*', '', rest, flags=re.I)
        feed_type, rest = _take(feeds, rest)
    if feed_type is None:
        bale_feed = next((name for name in feed_names if name.lower() == BALE_FEED.lower()), '')
        feed_type = bale_feed if unit in ('', *_BALES) else ''
    place = re.sub(r'^(?:to|in|into|at|for|@)\b\s*', '', rest, flags=re.I)
    place = re.sub(r'^the\b\s*', '', place, flags=re.I).strip(' .,!')
    return quantity, unit, feed_type, place


def days_back(text):
    """1 for "fed yesterday ...", else 0."""
    start = _START.match(text or '')
    day = _DAY.match(text[start.end():]) if start else None
    return 1 if day and day.group(1).lower() == 'yesterday' else 0


def describe(feed_out):
    """"1 large bale of hay", for a saved feed out."""
    amount = feed_out.quantity or ''
    if not amount and feed_out.quantity_numeric is not None:
        one, many = _UNIT_WORDS.get(feed_out.unit, ('', ''))
        number = feed_out.quantity_numeric.normalize()
        amount = f"{number:f} {one if number == 1 else many}".strip()
    name = feed_out.feed_type.name.lower()
    return f'{amount} of {name}' if amount else name


def _today_list(link):
    if not (link.user.is_active and has_feature_access(link.user, 'feed')):
        return _reply('Your role in EquiTab cannot see feed.')
    today = timezone.localdate()
    rows = list(FeedOut.objects.filter(date=today).select_related('location', 'feed_type').order_by('location__name', 'pk')[:40])
    if not rows:
        return _reply('No feed out is recorded for today.')
    lines = [f'Feed out today: {len(rows)}']
    lines += [f'• {row.location.name}: {describe(row)}' for row in rows]
    return _reply('\n'.join(lines))


def _looks_like_feed(text):
    """Starts with "fed" and a number: a feed out with a mistake in it."""
    start = _START.match(text or '')
    return start is not None and re.match(r'\d', text[start.end():]) is not None


def _locations():
    return Location.objects.active()


def _find(place):
    exact = list(_locations().filter(name__iexact=place)[:LOCATION_BUTTONS + 1])
    if len(exact) == 1:
        return exact
    return list(_locations().filter(name__icontains=place).order_by('name', 'site')[:LOCATION_BUTTONS + 1])


def _place_label(location, with_site):
    return f'{location.name} · {location.site}' if with_site and location.site else location.name


def new(link, text, message_ref):
    """The reply to a text that is a feed out, or None when the text is not
    one (it is then a note or the name of a horse)."""
    if re.fullmatch(r'\s*(?:fed|feed)\s+today\s*\??\s*', text or '', re.I):
        return _today_list(link)
    FeedType.ensure_defaults()
    types = {feed_type.name: feed_type for feed_type in FeedType.objects.active()}
    parsed = parse(text, tuple(types))
    if parsed is None:
        return _reply(FORMAT) if _looks_like_feed(text) else None
    quantity, unit, feed_name, place = parsed
    feed_type = types.get(feed_name)
    if not can_record_feed(link.user):
        return _reply('Your role in EquiTab cannot record feed. Speak to an administrator of your yard.')
    if quantity <= 0 or quantity > MAX_QUANTITY:
        return _reply(f'The quantity must be more than 0 and not more than {MAX_QUANTITY}. Nothing is saved.')
    if not place:
        return _reply(f'Which field? Put the name of the field at the end.\n\n{FORMAT}')
    found = _find(place)
    if not found:
        return _reply(
            f'No field has "{place[:60]}" in its name. Nothing is saved. '
            'Send the message again with the name of the field.')
    from .capture import _new_capture

    capture = _new_capture(
        link, Capture.Kind.FEED, message_ref, text=text[:500], state=Capture.State.NEEDS_DETAILS,
        quantity=quantity, unit=unit, feed_type=feed_type, location=found[0] if len(found) == 1 else None,
        data={'days_back': days_back(text)},
    )
    if capture is None:
        return None
    if capture.location is None:
        note = ''
        if len(found) > LOCATION_BUTTONS:
            found = found[:LOCATION_BUTTONS]
            note = ' There are more. Send the message again with more of the name to see fewer.'
        sites = len({location.site for location in found}) > 1
        rows = [[(_place_label(location, sites), f'c:{capture.pk}:l:{location.pk}')] for location in found]
        rows.append([('Cancel', f'c:{capture.pk}:x')])
        return _reply(f'Which field?{note}', rows)
    return _step(capture)


def _reply(text, buttons=None, **options):
    from .capture import Reply

    return Reply(text, buttons or [], **options)


def _amount(capture):
    """"1 large bale", "2.5 kg"."""
    quantity = capture.quantity.normalize()
    number = f'{quantity:f}'
    one, many = _UNIT_WORDS.get(capture.unit, ('bale', 'bales'))
    return f'{number} {one if quantity == 1 else many}'


def _summary(capture):
    return f'{_amount(capture)} of {capture.feed_type.name.lower()}'


def _day(capture):
    back = int((capture.data or {}).get('days_back') or 0)
    return timezone.localtime(capture.created_at).date() - timedelta(days=back)


def _step(capture, replace=False):
    """Ask for the next thing that is not known, or for the confirmation."""
    cancel = [('Cancel', f'c:{capture.pk}:x')]
    if not capture.unit:
        buttons = [(_UNIT_WORDS[unit][0].capitalize(), f'c:{capture.pk}:n:{unit}') for unit in _BALES]
        return _reply('What size of bale?', [buttons[:2], buttons[2:], cancel], replace=replace)
    if not capture.feed_type:
        buttons = [(feed.name, f'c:{capture.pk}:t:{feed.pk}') for feed in FeedType.objects.active()[:FEED_BUTTONS]]
        rows = [buttons[start:start + 2] for start in range(0, len(buttons), 2)]
        return _reply('What feed?', [*rows, cancel], replace=replace)
    day = _day(capture)
    text = (
        f'Feed out, not saved yet:\n{_summary(capture)}\n'
        f'Field: {_place_label(capture.location, True)}\nDate: {day:%a} {day.day} {day:%b %Y}'
    )
    return _reply(text, [
        [('Save', f'c:{capture.pk}:y')],
        [('Change the feed', f'c:{capture.pk}:e')],
        cancel,
    ], replace=replace)


def press(capture, action, value):
    """A button of a feed out that is not saved. The caller holds the lock
    on the capture and has checked that it is open."""
    gone = _reply('This is no longer available.', notice=True)
    if action == 'l' and capture.location is None and value.isdigit():
        location = _locations().filter(pk=int(value)).first()
        if location is None:
            return _reply('This field is not in use now. Send the message again.', notice=True)
        capture.location = location
        capture.save(update_fields=['location'])
        return _step(capture, replace=True)
    if capture.location is None:
        return gone
    if action == 'n' and not capture.unit and value in _BALES:
        capture.unit = value
        capture.save(update_fields=['unit'])
        return _step(capture, replace=True)
    if action == 't' and not capture.feed_type and value.isdigit():
        feed_type = FeedType.objects.active().filter(pk=int(value)).first()
        if feed_type is None:
            return _reply('This feed type is not in use now. Select another.', notice=True)
        capture.feed_type = feed_type
        capture.save(update_fields=['feed_type'])
        return _step(capture, replace=True)
    if action == 'e' and capture.unit:
        capture.feed_type = None
        capture.save(update_fields=['feed_type'])
        return _step(capture, replace=True)
    if action == 'y' and capture.unit and capture.feed_type:
        return _save(capture)
    return gone


def _save(capture):
    user = capture.link.user
    if not can_record_feed(user):
        return _reply('Your role in EquiTab cannot record feed now. Nothing is saved.', replace=True)
    location = capture.location
    if location.is_archived:
        capture.state = Capture.State.CANCELLED
        capture.save(update_fields=['state'])
        return _reply('This field is not in use now. Nothing is saved.', replace=True)
    # The cost comes from the price of the latest delivery, as in the Feed
    # out form. That cost is in the books already (the delivery), so no
    # yard cost is made. A message never recharges owners.
    cost = cost_from_stock(capture.feed_type, capture.unit, capture.quantity, location.site)
    name = user.get_full_name() or user.get_username()
    feed_out = FeedOut.objects.create(
        location=location, date=_day(capture), feed_type=capture.feed_type,
        quantity=_amount(capture), quantity_numeric=capture.quantity, unit=capture.unit,
        total_cost=cost or Decimal('0.00'),
        notes=f'Sent from {capture.link.get_platform_display()} by {name}.',
        organisation_id=capture.organisation_id,
    )
    capture.feed_out = feed_out
    capture.state = Capture.State.SAVED
    capture.saved_at = timezone.now()
    capture.save()
    return _reply(
        f'Saved: {_summary(capture)} fed to {location.name}.',
        [[('Undo', f'c:{capture.pk}:u')]], replace=True,
    )


def undo(capture):
    """Undo of a saved feed out. The caller has checked the state."""
    from .capture import UNDO_HOURS

    if capture.saved_at < timezone.now() - timedelta(hours=UNDO_HOURS):
        return _reply(f'Undo stops after {UNDO_HOURS} hours. Delete it in EquiTab.', notice=True)
    if not can_record_feed(capture.link.user):
        return _reply('Your role in EquiTab cannot do this now.', notice=True)
    feed_out = capture.feed_out
    if feed_out is not None:
        # Somebody changed it in EquiTab so that it bills owners or has a
        # yard cost: the message does not remove money records.
        if (feed_out.is_recharged or feed_out.yard_cost_id or feed_out.charge_requests.exists()
                or feed_out.extra_charges.exists()):
            return _reply('This feed out now has charges in EquiTab. Change it in EquiTab.', notice=True)
        feed_out.delete()
        capture.feed_out = None
    capture.state = Capture.State.UNDONE
    capture.save(update_fields=['state', 'feed_out'])
    place = capture.location.name if capture.location else 'the field'
    return _reply(f'Undone. The feed out for {place} is removed.', replace=True)
