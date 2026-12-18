"""Staging: a test copy of EquiTab (docs/STAGING.md).

``STAGING=True`` on a copy of the app makes it safe to test with. The
copy holds made-up data, or for a rehearsal a copy of the live data. In
both cases it must not reach the real people of a yard, so:

* Email goes only to the addresses in ``STAGING_EMAIL_ALLOWED``
  (core/outbound.py). Other addresses are taken off each email. An email
  with no address left is not sent. The subject starts with "[Staging]".
* Notifications to a phone (web push, the iPhone app, Telegram) go only to
  a person whose email is allowed (``may_contact``).
* Each page shows a band: "Staging" (``BandMiddleware``).
* Search engines may not index it, and there are no usage events
  (marketing.search.on_main_host).
* Settings (horse_management/settings.py) turn off the backups, the
  heartbeat ping and Xero, and refuse a file bucket whose name does not
  say "staging".
"""

import re

from django.conf import settings
from django.utils.html import escape

SUBJECT_MARK = '[Staging] '


def on() -> bool:
    return bool(getattr(settings, 'STAGING', False))


def address_of(value) -> str:
    """The address only, in lower case: "Name <a@b>" gives "a@b"."""
    address = (value or '').strip().lower()
    if '<' in address and address.endswith('>'):
        address = address[address.rindex('<') + 1:-1].strip()
    return address


def email_allowed(address) -> bool:
    """True for an address in STAGING_EMAIL_ALLOWED: the whole address, or
    "@" and its domain. Always True when this is not staging."""
    if not on():
        return True
    address = address_of(address)
    if '@' not in address:
        return False
    domain = address[address.rindex('@'):]
    allowed = getattr(settings, 'STAGING_EMAIL_ALLOWED', ())
    return address in allowed or domain in allowed


def may_contact(user) -> bool:
    """May this copy send a notification to ``user``'s phone?"""
    return not on() or email_allowed(getattr(user, 'email', ''))


# Under the desktop side menu (z-50, fixed to the top), so the menu's logo
# shows. On a wide screen with the menu, the text starts to the right of it.
BAND = (
    '<div role="note" data-staging-band style="background:#7a3e12;color:#fff;'
    'font:600 12px/1.5 system-ui,-apple-system,sans-serif;text-align:center;'
    'padding:3px 8px;position:relative;z-index:40">'
    '<style>@media (min-width:64rem){{body:has(.app-sidebar) [data-staging-band]'
    '{{padding-left:calc(16rem + 8px)}}}}</style>'
    '{text}</div>'
)
BAND_TEXT = 'Staging: a test copy of EquiTab. The data is made up. Email goes only to the testers.'
# The whole <body ...> start tag. A quoted value is taken as one part: the
# app's <body> has ">" in its values (x-data, hx-on, "() => {...}").
_BODY = re.compile(rb'<body\b(?:[^>"\']|"[^"]*"|\'[^\']*\')*>', re.IGNORECASE)


class BandMiddleware:
    """On staging, a band at the top of each full page, so nobody takes the
    copy for the live app. A part of a page (htmx) has no <body>, and gets
    no band."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not on() or getattr(response, 'streaming', False):
            return response
        if 'text/html' not in response.get('Content-Type', '') or response.get('Content-Encoding'):
            return response
        content = response.content
        match = _BODY.search(content)
        if match is None:
            return response
        band = BAND.format(text=escape(BAND_TEXT)).encode()
        response.content = content[:match.end()] + band + content[match.end():]
        if response.has_header('Content-Length'):
            response['Content-Length'] = str(len(response.content))
        return response
