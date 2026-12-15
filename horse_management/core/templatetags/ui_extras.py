"""Custom template filters for UI improvements."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django import template
from django.core.cache import cache
from django.utils import timezone

register = template.Library()


@register.filter
def height_hh(inches):
    """66 -> '16.2 hh' (core.identity.format_height)."""
    from core.identity import format_height
    try:
        return format_height(int(inches)) if inches not in (None, '') else ''
    except (TypeError, ValueError):
        return ''


@register.filter
def days_until(value):
    """Return days until a date. Negative = overdue."""
    if not value:
        return None
    if isinstance(value, date):
        return (value - timezone.localdate()).days
    return None


@register.filter
def due_label(value):
    """Return a human-readable label for a due date: 'Today', 'Tomorrow', 'in 5 days', '3 days overdue'."""
    if not value:
        return ''
    today = timezone.localdate()
    delta = (value - today).days
    if delta < -1:
        return f'{abs(delta)} days overdue'
    elif delta == -1:
        return '1 day overdue'
    elif delta == 0:
        return 'Today'
    elif delta == 1:
        return 'Tomorrow'
    elif delta <= 14:
        return f'in {delta} days'
    elif delta <= 60:
        weeks = delta // 7
        return f'in {weeks} week{"s" if weeks != 1 else ""}'
    else:
        months = delta // 30
        return f'in {months} month{"s" if months != 1 else ""}'


@register.filter
def ago_label(value):
    """Return a human-readable label for a past date: 'Today', 'Yesterday', '5 days ago'."""
    if not value:
        return ''
    today = timezone.localdate()
    delta = (today - value).days
    if delta == 0:
        return 'Today'
    elif delta == 1:
        return 'Yesterday'
    elif delta <= 14:
        return f'{delta} days ago'
    elif delta <= 60:
        weeks = delta // 7
        return f'{weeks} week{"s" if weeks != 1 else ""} ago'
    elif delta <= 365:
        months = delta // 30
        return f'{months} month{"s" if months != 1 else ""} ago'
    else:
        years = delta // 365
        return f'{years} year{"s" if years != 1 else ""} ago'


@register.filter
def stay_length(value):
    """How long a stay has run, from its start date: '1 week 4 days'.

    The horse list's preview pane prints this beside the arrival date, so
    "how long has this one been here" is answered without arithmetic.
    """
    if not value:
        return ''
    days = (timezone.localdate() - value).days
    if days < 0:
        return 'Not yet arrived'
    if days == 0:
        return 'Today'
    if days < 7:
        return f'{days} day{"s" if days != 1 else ""}'
    if days < 56:
        weeks, rest = divmod(days, 7)
        label = f'{weeks} week{"s" if weeks != 1 else ""}'
        if rest:
            label += f' {rest} day{"s" if rest != 1 else ""}'
        return label
    if days < 365:
        months, rest = divmod(days, 30)
        label = f'{months} month{"s" if months != 1 else ""}'
        weeks = rest // 7
        if weeks:
            label += f' {weeks} week{"s" if weeks != 1 else ""}'
        return label
    years, rest = divmod(days, 365)
    label = f'{years} year{"s" if years != 1 else ""}'
    months = rest // 30
    if months:
        label += f' {months} month{"s" if months != 1 else ""}'
    return label


# ── Dashboard and identity helpers ─────────────────────────────────────────

# Coat colour → (fill, text). A horse with no photo gets its coat colour, not
# a grey initial; compact lists get a 6px dot. Unknown or "other" falls back
# to sage so the palette never breaks.
COAT = {
    'bay': ('#7A4A2B', '#FFFFFF'),
    'chestnut': ('#A0522D', '#FFFFFF'),
    'grey': ('#B7B7B7', '#2C2C2C'),
    'black': ('#2C2C2C', '#FFFFFF'),
    'brown': ('#5C3B22', '#FFFFFF'),
    'palomino': ('#D9B36A', '#2C2C2C'),
    'skewbald': ('#8B5A3C', '#FFFFFF'),
    'piebald': ('#4A4A4A', '#FFFFFF'),
    'roan': ('#A88F8A', '#2C2C2C'),
    'dun': ('#C2A46B', '#2C2C2C'),
    'cream': ('#E8DCC2', '#2C2C2C'),
}
COAT_DEFAULT = ('#9CB2B8', '#2C2C2C')


@register.filter
def coat_colour(code):
    """``horse.color|coat_colour`` → ``(fill, text)`` hex pair."""
    return COAT.get(code or '', COAT_DEFAULT)


# Attention item kind → symbol id in templates/includes/_icons.html.
KIND_ICONS = {
    'training': 'stopwatch',
    'training_board': 'stopwatch',
    'training_unconfirmed': 'stopwatch',
    'training_no_work': 'stopwatch',
    'training_review': 'stopwatch',
    'vaccination': 'syringe',
    'ehv': 'syringe',
    'farrier': 'horseshoe',
    'vet': 'stethoscope',
    'egg_count': 'egg',
    'foal': 'foal',
    'scan': 'stethoscope',
    'foal_check': 'foal',
    'foal_passport': 'document',
    'document': 'document',
    'departure': 'gate',
    'departure_expected': 'gate',
    'invoice': 'pound',
    'charge_request': 'pound',
    'owner_update': 'share',
    'door_tags': 'document',
    'certificate': 'document',
    'feed': 'hay',
    'capacity': 'fence',
    'calendar': 'calendar',
    'rate': 'pound',
    # activity log kinds
    'arrival': 'gate',
    'move': 'gate',
    'worming': 'wormer',
    'charge': 'pound',
    'payment': 'pound',
}


@register.filter
def kind_icon(kind):
    return KIND_ICONS.get(kind, 'horse')


@register.filter
def dismiss_token(item):
    """What the Dismiss button posts for a Needs action item."""
    from core.dashboard.dismissals import token
    return token(item)


@register.filter
def gbp(value):
    """``value|gbp`` → ``£1,234.50``. None and blanks render as £0.00.

    Rounds half up, the same as ``floatformat:2``, so a total never moves
    by a penny when a template changes from one to the other.
    """
    try:
        amount = Decimal(str(value) if isinstance(value, float) else (value or 0))
        amount = amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError):
        return value
    sign = '-' if amount < 0 else ''
    return f'{sign}£{abs(amount):,.2f}'


BUSINESS_NAME_CACHE_KEY = 'business_name'


def business_name_cache_key(organisation_id):
    """One cache key for each yard: yard B never sees yard A's name."""
    return f'{BUSINESS_NAME_CACHE_KEY}:{organisation_id}'


def international_number(phone):
    """A phone number as digits with the country code and no plus sign, as
    WhatsApp links want it, or '' when there is none. A number that starts
    with one 0 is taken as a UK number ("07700 900123" -> "447700900123");
    "+" and "00" already carry their country code."""
    if not phone:
        return ''
    text = str(phone).strip()
    digits = ''.join(ch for ch in text if ch.isdigit())
    if not digits:
        return ''
    if text.startswith('+'):
        return digits
    if digits.startswith('00'):
        return digits[2:]
    if digits.startswith('0'):
        return '44' + digits[1:]
    return digits


@register.filter
def whatsapp_url(phone):
    """A link that opens a WhatsApp chat with ``phone``, or ''."""
    number = international_number(phone)
    return f'https://wa.me/{number}' if len(number) >= 8 else ''


@register.simple_tag
def business_name():
    """The yard's own name for the sidebar and top bar, falling back to the
    product name. Cached for each yard; core.signals clears it when
    Business Settings save."""
    from organisations.fields import yard_or_default_id

    def _load():
        from core.models import BusinessSettings
        name = (BusinessSettings.get_settings().business_name or '').strip()
        return name or 'Cgate'
    try:
        key = business_name_cache_key(yard_or_default_id())
        return cache.get_or_set(key, _load, 300)
    except Exception:  # noqa: BLE001 — a cache or DB hiccup must not take the shell down
        return 'Cgate'


@register.filter
def undo_url(message):
    """The restore URL on a message made with core.views._undo.undo_tag."""
    from core.views._undo import undo_url_from_tags
    return undo_url_from_tags(getattr(message, 'extra_tags', ''))


def _home_barn(horse, placement):
    """The barn a horse lives in, or None. ``placement`` is its open
    placement when the page has already loaded it — then this costs no
    query, which is what keeps a horse in a field free of charge here."""
    if placement is None:
        from core.models import Placement
        placement = (
            Placement.objects.filter(horse=horse, end_date__isnull=True)
            .select_related('location').first()
        )
    if placement is None or not placement.location.is_barn:
        return None
    return placement.location


@register.inclusion_tag('horses/_stable_line.html', takes_context=True)
def stable_line(context, horse, compact=False, placement=None):
    """``· Stable 7`` after a horse's location, with a way to change it.

    For a page about one horse (its profile, the preview pane, the quick
    view); a list uses ``core.stables.annotate_stable`` instead. Nothing
    is looked up for a horse that does not live in a barn.
    """
    from django.conf import settings

    stay = barn = None
    if settings.BARNS_ENABLED and horse is not None:
        barn = _home_barn(horse, placement)
        if barn is not None:
            from core.stables import open_stay
            stay = open_stay(horse)
    return {
        'horse': horse,
        'stay': stay,
        'barn': barn,
        'has_stables': bool(barn and (stay or barn.stables.filter(is_gap=False, in_use=True).exists())),
        'compact': compact,
        'feature_access': context.get('feature_access'),
        'request': context.get('request'),
    }


@register.inclusion_tag('horses/_turnout_line.html', takes_context=True)
def turnout_line(context, horse, compact=False, placement=None):
    """Where a stabled horse goes out by day, with a way to change it.

    Says nothing, and looks nothing up, for a horse that does not live in
    a barn. For a page about one horse.
    """
    from django.conf import settings

    turnout = barn = None
    if settings.BARNS_ENABLED and horse is not None:
        barn = _home_barn(horse, placement)
        if barn is not None:
            from core.turnout import open_turnout
            turnout = open_turnout(horse)
    return {
        'horse': horse,
        'turnout': turnout,
        'barn': barn,
        'compact': compact,
        'feature_access': context.get('feature_access'),
        'request': context.get('request'),
    }




# Which nav link and which sidebar group an address belongs to. The one
# table is core/nav.py; the sidebar, the phone's tab bar and More sheet,
# and the browser's syncNav all read it (docs/SECTION_DASHBOARDS_PLAN.md 0.1).

@register.filter
def nav_active(path):
    """'/health/worming/' -> 'conditions': the key of the nav link that
    holds a page (the ``data-nav`` value of its link), or ''."""
    from core import nav
    return nav.active_key(path)


@register.filter
def nav_section(path):
    """'/health/farrier/' -> 'yard': the sidebar group that holds a page."""
    from core import nav
    return nav.section_of(path)


@register.filter
def health_area(path):
    """'/health/worming/' -> 'conditions': which Health page a path is on,
    or '' for a page outside Health, Farrier, Vet, Conditions, Feed and
    Breeding."""
    from core import nav
    key = nav.active_key(path)
    return key if key in nav.HEALTH_KEYS else ''


@register.simple_tag(takes_context=True)
def section_url(context, key):
    """The address of a section page (core.sections) that the person can
    open, or ''. The sidebar and the More sheet link a group's name to it
    only when there is one: ``{% section_url 'yard' as yard_url %}``."""
    from django.urls import reverse

    from core import sections
    from core.permissions import LEVEL_VIEW, has_feature_access

    request = context.get('request')
    user = getattr(request, 'user', None)
    section = sections.get(key)
    if section is None or user is None or not user.is_authenticated:
        return ''
    if not has_feature_access(user, 'dashboard', LEVEL_VIEW) or not sections.visible_to(user, section):
        return ''
    return reverse(section.url_name)


@register.simple_tag(takes_context=True)
def section_visible(context, key):
    """True when the role can view an area of the section (core.sections),
    with or without the dashboard: ``{% section_visible 'yard' as has_yard %}``.
    A role with no Yard area has no Yard group, even when Charges gives it
    the farrier visits (docs/SECTION_DASHBOARDS_PLAN.md R6)."""
    from core import sections

    request = context.get('request')
    user = getattr(request, 'user', None)
    section = sections.get(key)
    if section is None or user is None or not user.is_authenticated:
        return False
    return sections.visible_to(user, section)


@register.simple_tag(takes_context=True)
def home_section(context):
    """The one section a role can open (core.sections.home_section), or
    None: ``{% home_section as home %}``. Such a role opens on that page,
    so the sidebar hides Dashboard and the phone's Dashboard tab is the
    section's (docs/SECTION_DASHBOARDS_PLAN.md 8)."""
    from core import sections
    request = context.get('request')
    return sections.home_section(getattr(request, 'user', None))


@register.simple_tag
def nav_table_script():
    """The nav table for the browser's syncNav: a ``json_script`` element
    with the id ``nav-table`` (base.html)."""
    from django.utils.html import json_script

    from core import nav
    return json_script(nav.table(), 'nav-table')


@register.filter
def horse_viewer_details(horse):
    """The rows the photo viewer shows for a horse's profile photo
    (core.photo_details): age, colour, sex."""
    from core import photo_details
    age = horse.calculated_age
    return photo_details.as_attribute(
        ('Age', f"{age} year{'s' if age != 1 else ''}" if age else ''),
        ('Colour', horse.get_color_display() if horse.color else ''),
        ('Sex', horse.get_sex_display() if horse.sex else ''),
    )


@register.simple_tag(takes_context=True)
def photo_viewer_actions(context, photo):
    """``data-lightbox-actions`` for a photo in a strip: "Delete" and "Use
    as profile picture" in the photo viewer (core/photo_details.py). Empty
    for a person who cannot change the photos of the horse."""
    from core import photo_details

    return photo_details.actions_for(context.get('request'), photo)


@register.simple_tag
def departure_reasons():
    """The choices for "Why did it leave?" on a Depart form."""
    from core.models import Placement
    return Placement.DepartureReason.choices
