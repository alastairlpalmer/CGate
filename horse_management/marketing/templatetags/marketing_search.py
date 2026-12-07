"""Addresses and structured data for search engines (marketing/search.py)."""

import json

from django import template
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .. import search

register = template.Library()

# The same escapes as Django's json_script: text from settings cannot end
# the <script> element or start a new tag.
_JSON_SCRIPT_ESCAPES = {ord('>'): '\\u003E', ord('<'): '\\u003C', ord('&'): '\\u0026'}


@register.simple_tag(takes_context=True)
def main_url(context, path):
    """``path`` on the main address (SITE_URL), for canonical, og:url and og:image."""
    return search.absolute_url(context['request'], path)


@register.simple_tag(takes_context=True)
def organization_json_ld(context):
    """The ``Organization`` block for Google: name, address and logo.

    Not FAQPage (Google shows FAQ results for government and health sites
    only) and not SoftwareApplication (it needs reviews).
    """
    request = context['request']
    data = {
        '@context': 'https://schema.org',
        '@type': 'Organization',
        'name': 'Cgate',
        'url': search.absolute_url(request, '/'),
        'logo': search.absolute_url(request, static('icons/icon-512.png')),
    }
    text = json.dumps(data, indent=2).translate(_JSON_SCRIPT_ESCAPES)
    # json_script cannot give type="application/ld+json", which Google needs.
    # The JSON is escaped as json_script does it (< > & become \u escapes),
    # so no value can end the element; test_search.py checks a hostile SITE_URL.
    return format_html('<script type="application/ld+json">{}</script>', mark_safe(text))  # nosec B308 B703
