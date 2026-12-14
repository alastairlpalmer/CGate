"""``{% owner_picture owner 'sm' %}``: the round picture beside an owner's
name (core/owner_pictures.py, docs/OWNER_PICTURES.md)."""

from django import template

from ..owner_pictures import picture_of

register = template.Library()

# The sizes of the circle. includes/_owner_picture.html holds the Tailwind
# classes of each, so that Tailwind finds them there.
SIZES = ('sm', 'md', 'lg', 'xl')


@register.inclusion_tag('includes/_owner_picture.html')
def owner_picture(owner, size='md'):
    return {'picture': picture_of(owner), 'size': size if size in SIZES else 'md'}
