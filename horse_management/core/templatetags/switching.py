"""``{% yardman_switch as switch %}``: the Yardman stage for this person
(core/switching.py), or None. The dashboard, Horses and Owners use it."""

from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def yardman_switch(context):
    request = context.get('request')
    if request is None:
        return None
    from core import switching

    return switching.state(request)
