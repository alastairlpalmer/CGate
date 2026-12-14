"""``{% owner_picture owner 'sm' %}``: the round picture beside an owner's
name (core/owner_pictures.py, docs/OWNER_PICTURES.md)."""

from django import template

from ..owner_pictures import picture_of

register = template.Library()

# The size of the circle: Tailwind classes in static/css/input.css.
SIZES = {'sm': 'owner-picture-sm', 'md': 'owner-picture-md', 'lg': 'owner-picture-lg', 'xl': 'owner-picture-xl'}


@register.inclusion_tag('includes/_owner_picture.html')
def owner_picture(owner, size='md'):
    return {'picture': picture_of(owner), 'size_class': SIZES.get(size, SIZES['md'])}
