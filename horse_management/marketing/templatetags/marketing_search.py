"""Addresses and structured data for search engines (marketing/search.py)."""

import json

from django import template
from django.conf import settings
from django.templatetags.static import static
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

from .. import search
from ..content import EQUITAB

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
    """The ``Organization`` block: name, address, logo, what EquiTab is and
    where it is sold. Search engines and AI assistants use it to know what
    "EquiTab" is.

    Not SoftwareApplication: Google needs reviews for it.
    """
    request = context['request']
    data = {
        '@context': 'https://schema.org',
        '@type': 'Organization',
        'name': 'EquiTab',
        'legalName': EQUITAB['company']['name'],
        'url': search.absolute_url(request, '/'),
        'logo': search.absolute_url(request, static('icons/icon-512.png')),
        'description': 'Yard management software for UK livery, racing, polo and stud yards, with a link to Xero.',
        'areaServed': 'GB',
    }
    return _json_ld(data)


@register.simple_tag(takes_context=True)
def videos_json_ld(context, films):
    """A ``VideoObject`` for each film on the page that can be played, so
    Google can show it in video results. Nothing while the films are not
    on line (marketing/videos.py)."""
    from .. import content

    request = context['request']
    data = [{
        '@context': 'https://schema.org',
        '@type': 'VideoObject',
        'name': f'{film["title"]} in EquiTab',
        'description': film['line'],
        'thumbnailUrl': search.absolute_url(request, film['poster']),
        'uploadDate': content.VIDEOS_MADE,
        'duration': film['iso_length'],
        'contentUrl': search.absolute_url(request, film['sources'][-1]['src']),
    } for film in films if film['sources']]
    return _json_ld(data) if data else ''


@register.simple_tag
def faq_json_ld(faq):
    """A ``FAQPage`` block for the questions on the page: (question, answer) pairs.

    Google shows FAQ results only for government and health sites, but Bing
    reads the block, and Bing's index feeds Copilot and ChatGPT search
    (docs/AI_SEARCH_PLAN.md). The words are the same as on the page.
    """
    if not faq:
        return ''
    return _json_ld({
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'mainEntity': [{'@type': 'Question', 'name': question,
                        'acceptedAnswer': {'@type': 'Answer', 'text': answer}} for question, answer in faq],
    })


@register.simple_tag(takes_context=True)
def breadcrumb_json_ld(context, *crumbs):
    """A ``BreadcrumbList`` block: the way from Home to this page. ``crumbs``
    are pairs of words and path, for example 'Help centre' '/help-centre/'."""
    request = context['request']
    pairs = [('Home', '/'), *zip(crumbs[::2], crumbs[1::2])]
    return _json_ld({
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [{'@type': 'ListItem', 'position': number, 'name': name,
                             'item': search.absolute_url(request, path)}
                            for number, (name, path) in enumerate(pairs, start=1)],
    })


@register.simple_tag
def site_verification():
    """The meta tags that prove to Google and Bing that the site is yours
    (GOOGLE_SITE_VERIFICATION, BING_SITE_VERIFICATION). Nothing when unset."""
    tags = [('google-site-verification', settings.GOOGLE_SITE_VERIFICATION),
            ('msvalidate.01', settings.BING_SITE_VERIFICATION)]
    return format_html_join('\n    ', '<meta name="{}" content="{}">',
                            ((name, code.strip()) for name, code in tags if code and code.strip()))


def _json_ld(data):
    text = json.dumps(data, indent=2).translate(_JSON_SCRIPT_ESCAPES)
    # json_script cannot give type="application/ld+json", which Google needs.
    # The JSON is escaped as json_script does it (< > & become \u escapes),
    # so no value can end the element; test_search.py checks a hostile SITE_URL.
    return format_html('<script type="application/ld+json">{}</script>', mark_safe(text))  # nosec B308 B703
