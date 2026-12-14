from django import template
from django.utils.safestring import mark_safe

from ..models import DoorTagSettings, RacingColours
from ..door_tag_pdf import qr_matrix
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
    """The QR code for ``url`` as an SVG element, as on the PDF.

    Safe: the SVG holds only numbers. The URL is in the squares, never
    in the text."""
    if not url:
        return ''
    matrix = qr_matrix(url)
    size = len(matrix)
    path = ''.join(f'M{c} {r}h1v1h-1z' for r, row in enumerate(matrix) for c, on in enumerate(row) if on)
    svg = (f'<svg viewBox="0 0 {size} {size}" width="100%" height="100%" shape-rendering="crispEdges" '
           f'role="img" aria-label="QR code"><path fill="#1F2933" d="{path}"/></svg>')
    return mark_safe(svg)  # nosec B308 B703
