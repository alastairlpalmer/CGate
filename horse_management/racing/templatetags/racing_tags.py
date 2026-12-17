from django import template
from django.utils.safestring import mark_safe

from ..models import DoorTagSettings, RacingColours
from ..silks import to_svg

register = template.Library()


@register.simple_tag
def owner_colours(owner):
    """The owner's racing colours, or None.

    Through the owner's own link, so a page that selected the colours with
    the owner (or showed the owner's picture) asks no second query."""
    if owner is None or not getattr(owner, 'pk', None):
        return None
    try:
        return owner.racing_colours
    except RacingColours.DoesNotExist:
        return None


@register.simple_tag
def door_tag_defaults():
    """The yard's door tag settings (the defaults when it has none)."""
    return DoorTagSettings.load()


@register.simple_tag
def silks_svg(silks, size=None):
    """The drawing of a ``Silks`` (``colours.silks``) as an SVG element.

    Safe: the colours come from a fixed list and the words are escaped
    (racing/silks.py, ``to_svg``)."""
    if silks is None:
        return ''
    return mark_safe(to_svg(silks, size=size))  # nosec B308 B703


@register.simple_tag
def qr_svg(url):
    """The EquiTab QR code for ``url`` as an SVG element, as on the PDF
    (racing/qr_brand.py).

    Safe: the SVG holds only numbers and the mark. The URL is in the
    squares, never in the text."""
    if not url:
        return ''
    from ..qr_brand import svg

    return mark_safe(svg(url))  # nosec B308 B703


@register.simple_tag
def qr_mark_svg():
    """The EquiTab mark, for "Scan me" under the code."""
    from ..qr_brand import mark_svg

    return mark_safe(mark_svg())  # nosec B308 B703
