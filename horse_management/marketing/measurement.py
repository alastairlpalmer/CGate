"""Measurement of the public pages (docs/MARKETING_SITE_PLAN.md, C1).

Statistics only: one page view for each page, clicks on the main
buttons, and a sent Contact form. PostHog runs in memory
(static/js/site_measure.js): it keeps nothing in the browser (no cookie,
no local storage), records no sessions and reads no text from the page.

It is for a visitor who is not signed in, on the main address, when
POSTHOG_API_KEY is set. A signed-in user keeps the app's own PostHog
(templates/includes/posthog.html, core/analytics.py), which this does
not change. A visitor who selected "Do not measure me" (OPT_OUT_COOKIE),
or whose browser sends Global Privacy Control, gets no settings for the
script, so it loads nothing. The script checks both again in the
browser, for a page that a cache kept.
"""

from django.conf import settings

from core import analytics

from . import search

# The refusal is kept so that it can be honoured: storage that is
# strictly necessary. static/js/site_measure.js sets and clears it.
OPT_OUT_COOKIE = 'cgate_no_measure'


def available(request):
    """True when this visitor can be measured, before their own choice."""
    user = getattr(request, 'user', None)
    return bool(
        analytics.is_enabled()
        and user is not None
        and not user.is_authenticated
        and search.on_main_host(request)
    )


def refused(request):
    """True when the visitor said no: the opt-out cookie, or Global Privacy Control.

    A cache that keeps a page made for a visitor who said no can only give
    less measurement to the next visitor, never more.
    """
    return request.COOKIES.get(OPT_OUT_COOKIE) == '1' or request.headers.get('Sec-GPC') == '1'


def browser_config(request, form_sent=False):
    """Settings for static/js/site_measure.js, or None when nothing may load."""
    if not available(request) or refused(request):
        return None
    # The same first-party proxy as the app (core/views/analytics_proxy.py):
    # it needs no sign-in, and it sends no cookie to PostHog.
    if settings.POSTHOG_PROXY:
        api_host = asset_host = settings.POSTHOG_PROXY_PATH
    else:
        api_host = settings.POSTHOG_HOST
        asset_host = settings.POSTHOG_ASSET_HOST
    return {
        'api_key': settings.POSTHOG_API_KEY,
        'api_host': api_host,
        'asset_host': asset_host,
        'debug': settings.POSTHOG_DEBUG,
        'form_sent': bool(form_sent),
    }
