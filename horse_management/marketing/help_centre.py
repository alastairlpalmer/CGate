"""The public help centre: some in-app guides, for visitors (content.HELP_CENTRE).

The words are the app's own guides (core/help.py, templates/help/articles/),
so the public pages and the app never say different things. A guide
renders with ``public_help=True``: the few lines about Training and
Breeding (not live on the site) are in ``{% if not public_help %}``.

A guide's links to other guides use the app's address (/help/<slug>/),
which needs a sign-in. Here each one goes to the public page of that
guide, or becomes plain words when that guide is not public.
"""

import re
from html import unescape

from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.safestring import mark_safe

from core import help as guides

from . import content

PUBLIC = content.HELP_CENTRE['guides']

# A link to another guide, as the article templates write it:
# <a href="{% url 'help_article' 'slug' %}#anchor">words</a>
_APP_LINK = re.compile(r'<a href="/help/([a-z0-9-]+)/(#[a-z0-9-]+)?">(.*?)</a>', re.S)
_FAQ = re.compile(r'<dt>(.*?)</dt>\s*<dd>(.*?)</dd>', re.S)
_TAGS = re.compile(r'<[^>]+>')


def public_guides():
    """The public guides, in the app's order (core/help.py GUIDES)."""
    return [guide for guide in guides.GUIDES if guide.slug in PUBLIC]


def guide(slug):
    """One public guide, or None."""
    return guides.GUIDES_BY_SLUG.get(slug) if slug in PUBLIC else None


def grouped():
    """The public guides in the app's groups: Start here, The yard, ..."""
    shown = public_guides()
    return [{'name': name, 'guides': [g for g in shown if g.group == name]}
            for name in guides.GROUPS if any(g.group == name for g in shown)]


def _public_link(match):
    slug, anchor, words = match.groups()
    if slug not in PUBLIC:
        return words
    return f'<a href="{reverse("marketing:help_guide", args=[slug])}{anchor or ""}">{words}</a>'


def article(guide):
    """The guide's words for the public page, with its links made public."""
    html = render_to_string(guide.template, {'public_help': True})
    # The text is our own template: only the link addresses change.
    return mark_safe(_APP_LINK.sub(_public_link, html))  # nosec B308 B703


def faq(html):
    """The guide's questions and answers (its <dl class="help-faq">), as
    plain text, for the FAQPage block (marketing_search.faq_json_ld)."""
    def text(part):
        # Only inline tags (strong, em, a) are inside: they go with no space.
        return ' '.join(unescape(_TAGS.sub('', part)).split())

    block = html.split('class="help-faq"', 1)
    if len(block) < 2:
        return []
    return [(text(question), text(answer)) for question, answer in _FAQ.findall(block[1])]
