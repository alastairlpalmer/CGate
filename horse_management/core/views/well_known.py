"""Files at /.well-known/ that other services read.

* security.txt (RFC 9116): where to report a security problem.
* apple-app-site-association: Apple's file for the C-Gate iPhone app.
"""

import json
from datetime import UTC, timedelta

from django.conf import settings
from django.http import Http404, HttpResponse
from django.urls.resolvers import RoutePattern
from django.utils import timezone
from django.views.decorators.http import require_GET


@require_GET
def security_txt(request):
    contact = settings.SECURITY_CONTACT
    if not contact:
        raise Http404  # Nobody named yet; better no file than a dead address.
    if '@' in contact and not contact.startswith(('mailto:', 'https:')):
        contact = f'mailto:{contact}'
    # RFC 9116 requires an expiry date. A rolling year keeps it valid
    # without anyone having to remember to renew it.
    expires = (timezone.now() + timedelta(days=365)).replace(microsecond=0)
    lines = [
        f'Contact: {contact}',
        f"Expires: {expires.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        'Preferred-Languages: en',
    ]
    if settings.SITE_URL:
        lines.append(f"Canonical: {settings.SITE_URL.rstrip('/')}/.well-known/security.txt")
    return HttpResponse('\n'.join(lines) + '\n', content_type='text/plain; charset=utf-8')


# ── Apple: links that open the iPhone app ────────────────────────────────────
#
# docs/TESTFLIGHT_PLAN.md, item N10. A person with the C-Gate app taps a
# link to this site in an email (an invitation, a password reset, a task):
# the app opens at that page, not Safari. Apple reads this file one time
# from each address that the app names (ios-app/ios/App/App/App.entitlements,
# "applinks:"), and the app loads the page (CgateBridgeViewController.swift).
#
# The same file lets iOS offer the passwords saved for this site in the app
# ("webcredentials:").
#
# Every path opens the app, except these: they stay in Safari. A pattern
# is Apple's: "*" is any text, "/" included.
SAFARI_PATHS = (
    ('/o/*', "An owner's page: owners open it in a browser."),
    ('/accounts/google/*', 'The return from Google sign-in.'),
    ('/xero/*', 'The connection to Xero: on a computer.'),
    ('/email/*', 'Unsubscribe from emails, and the email service.'),
    ('/privacy/*', 'A public page.'),
    ('/static/*', 'Files of the site.'),
    ('/.well-known/*', 'Files for other services.'),
    ('/ingest/*', 'Usage events.'),
    ('/_health/*', 'The health check.'),
    ('/sw.js', 'The web app worker.'),
    ('/offline/*', 'The page of the web app worker.'),
    ('/*.txt', 'Files for search engines.'),
)


def public_page_paths():
    """The public pages (marketing/urls.py) as Apple patterns.

    Made from the URL list, so a new public page stays in Safari with no
    change here. Home ("/") is not in the list: for a signed-in person it
    is the dashboard, so it opens the app.
    """
    from marketing import urls as marketing_urls

    paths = []
    for entry in marketing_urls.urlpatterns:
        # A regex address (the search engines' key file) is in SAFARI_PATHS.
        if not isinstance(entry.pattern, RoutePattern):
            continue
        fixed = str(entry.pattern).split('<', 1)[0]
        path = '/' + fixed + ('*' if fixed.endswith('/') else '')
        if path not in paths:
            paths.append(path)
    return paths


def app_id():
    """The iPhone app for Apple: the team, a dot, the bundle ID. '' when
    the team is not set."""
    team = settings.APPLE_TEAM_ID
    bundle = settings.APPLE_BUNDLE_ID
    return f'{team}.{bundle}' if team and bundle else ''


@require_GET
def apple_app_site_association(request):
    from marketing.search import on_main_host

    app = app_id()
    # No team: no app to open. On a host other than SITE_URL's (a Railway
    # or preview address, the public site after go-live): no app either.
    # The links in emails use SITE_URL.
    if not app or not on_main_host(request):
        raise Http404
    components = [{'/': path, 'exclude': True, 'comment': comment} for path, comment in SAFARI_PATHS]
    components += [{'/': path, 'exclude': True, 'comment': 'A public page.'} for path in public_page_paths()]
    components.append({'/': '*', 'comment': 'Every other page: the app.'})
    data = {
        'applinks': {'details': [{'appIDs': [app], 'components': components}]},
        'webcredentials': {'apps': [app]},
    }
    response = HttpResponse(json.dumps(data, indent=2) + '\n', content_type='application/json')
    # Apple keeps its own copy and asks again from time to time.
    response['Cache-Control'] = 'public, max-age=3600'
    return response
