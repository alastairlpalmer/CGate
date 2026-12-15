"""Template context: feature switches that every template can read."""

from django.conf import settings
from django.urls import reverse

from .native_app import is_native_app


def location_maps(request):
    """``location_maps_enabled`` + the chip's radius, for every template.

    The flag gates everything user-visible about maps (the chip, the Map
    tab, the Near you card). The coordinate picker on the edit form is not
    gated, so data can be entered before the feature is switched on.
    """
    return {
        'location_maps_enabled': settings.LOCATION_MAPS_ENABLED,
        'location_near_radius_m': settings.LOCATION_NEAR_RADIUS_M,
    }


def barns(request):
    """``barns_enabled``: whether to offer barns and stables."""
    return {'barns_enabled': settings.BARNS_ENABLED}


def training(request):
    """``training_enabled``: whether to show Training in the menus."""
    from training.access import training_on

    return {'training_enabled': training_on()}


def page_frame(request):
    """``slim_page``: make the page without its frame.

    True for a tap on a link or a form that htmx sends itself (hx-boost):
    htmx then uses only the title, the messages and ``#main-content`` of
    the answer, and the browser already has the rest (base.html). A page
    load, a Back that htmx fetches again, and a part of a page all get the
    whole page, as before.
    """
    return {
        'slim_page': (
            request.headers.get('HX-Boosted') == 'true'
            # The pop-up sheet reads the content of the page only
            # (core.middleware.PopupPageMiddleware).
            or request.headers.get('HX-Target') == 'popup-body'
        ),
        # The address of the service worker, or '' when it is switched off
        # (settings.APP_WORKER_ENABLED). js/app_install.js registers it.
        # Not in the iPhone app: it has its own "No signal" page, and its
        # web view gives a worker to no site (docs/TESTFLIGHT_PLAN.md, N3).
        'app_worker_url': (
            reverse('service_worker')
            if settings.APP_WORKER_ENABLED and not is_native_app(request) else ''
        ),
    }


def native_app(request):
    """``native_app``: the page is open in the iPhone app (core/native_app.py).
    A page hides the parts that do not work there. It is not a security
    check."""
    return {'native_app': is_native_app(request)}


def owner_updates(request):
    """``owner_updates_enabled``: whether to show Owner updates in the
    menus (docs/OWNER_UPDATES.md)."""
    return {'owner_updates_enabled': settings.OWNER_UPDATES_ENABLED}


def google_sign_in(request):
    """``google_sign_in_enabled``: whether to show the Google buttons."""
    return {'google_sign_in_enabled': settings.GOOGLE_SIGN_IN_ENABLED}


def apple_sign_in(request):
    """``apple_sign_in_enabled``: whether to show the Apple buttons.

    On the website when the Services ID is set; in the iPhone app when
    the app's key is set (the button there opens Apple's own sheet).
    ``apple_sign_in_web``: the forms can go to Apple in a browser.
    """
    web = settings.APPLE_SIGN_IN_WEB
    in_app = settings.APPLE_SIGN_IN_APP and is_native_app(request)
    return {'apple_sign_in_enabled': web or in_app, 'apple_sign_in_web': web}
