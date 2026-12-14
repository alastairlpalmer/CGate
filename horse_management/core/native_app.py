"""The C-Gate iPhone app (ios-app/, docs/TESTFLIGHT_PLAN.md, item N4).

The app is a native shell around this web app. It adds
``CgateApp/<version>`` to the end of its user agent
(ios-app/ios/App/App/CgateBridgeViewController.swift), so a page knows
that it is open in the app.

Use it to show or hide parts of a page only: the parts that do not work
in the app (web push, the install card, the service worker, the Xero
sign-in). It is not a security check: any browser can send the same
text.
"""

import re

# "CgateApp/1.0" at the start of the user agent or after a space.
_MARK = re.compile(r'(?:^|\s)CgateApp/(\d+(?:\.\d+){0,3})(?=\s|$)')


def app_version(request):
    """The app's version ("1.0"), or None for a browser."""
    match = _MARK.search(request.META.get('HTTP_USER_AGENT', '')[:512])
    return match.group(1) if match else None


def is_native_app(request):
    """True when the page is open in the iPhone app."""
    return app_version(request) is not None
