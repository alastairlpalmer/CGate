"""Measurement of the public pages: the script and the footer control (marketing/measurement.py)."""

from django import template

from .. import measurement

register = template.Library()


@register.simple_tag(takes_context=True)
def site_measurement(context):
    """``available``: the page gets the script and the "Do not measure me" control.
    ``config``: the script's settings, or None when it must load nothing."""
    request = context.get('request')
    if request is None:
        return {'available': False, 'config': None}
    # The Contact page after a send is /contact/?sent=1 (marketing.views.contact).
    form_sent = context.get('page') == 'contact' and bool(context.get('sent'))
    return {
        'available': measurement.available(request),
        'config': measurement.browser_config(request, form_sent=form_sent),
    }
