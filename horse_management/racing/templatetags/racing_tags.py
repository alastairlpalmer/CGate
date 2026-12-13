from django import template
from django.utils.safestring import mark_safe

from ..models import RacingColours
from ..silks import to_svg

register = template.Library()


@register.simple_tag
def owner_colours(owner):
    """The owner's racing colours, or None."""
    if owner is None or not getattr(owner, 'pk', None):
        return None
    return RacingColours.objects.filter(owner=owner).first()


@register.simple_tag
def silks_svg(silks, size=None):
    """The drawing of a ``Silks`` (``colours.silks``) as an SVG element.

    Safe: the colours come from a fixed list and the words are escaped
    (racing/silks.py, ``to_svg``)."""
    if silks is None:
        return ''
    return mark_safe(to_svg(silks, size=size))  # nosec B308 B703
