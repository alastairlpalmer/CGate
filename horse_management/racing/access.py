"""The RACING_ENABLED switch: with it off, every Racing URL is 404 and no
racing colours show on the owner page."""

from functools import wraps

from django.conf import settings
from django.http import Http404


def racing_on():
    return bool(getattr(settings, 'RACING_ENABLED', False))


def racing_enabled(view_func):
    """FBV guard. Put it above ``feature_required``, so it runs first."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not racing_on():
            raise Http404("Racing is switched off.")
        return view_func(request, *args, **kwargs)
    return _wrapped


def context(request):
    """``racing_enabled``: whether to show racing colours (context processor)."""
    return {'racing_enabled': racing_on()}
