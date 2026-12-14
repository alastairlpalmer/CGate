"""The racing switch: with racing off for the yard, every Racing URL is 404
and no racing colours or door tags show.

Racing is on for a yard when both are on (organisations/modules.py): the
server switch RACING_ENABLED, and the yard's own switch
(``Organisation.racing_enabled``), which only platform staff change.
"""

from functools import wraps

from django.http import Http404

from organisations.modules import module_on


def racing_on(organisation_id=None):
    """Is racing on for the yard (the current yard by default)?"""
    return module_on('racing', organisation_id)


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
