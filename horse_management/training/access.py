"""The Training switch: with Training off for the yard, every Training URL
is 404 and no Training part shows on another page.

Training is on for a yard when both are on (organisations/modules.py): the
server switch TRAINING_ENABLED, and the yard's own switch
(``Organisation.training_enabled``), which only platform staff change.
"""

from functools import wraps

from django.http import Http404

from organisations.modules import module_on


def training_on(organisation_id=None):
    """Is Training on for the yard (the current yard by default)?"""
    return module_on('training', organisation_id)


class TrainingEnabledMixin:
    """Put it first in the bases, so the switch is checked before access."""

    def dispatch(self, request, *args, **kwargs):
        if not training_on():
            raise Http404("Training is switched off.")
        return super().dispatch(request, *args, **kwargs)


def training_enabled(view_func):
    """FBV guard. Put it above ``feature_required``, so it runs first."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not training_on():
            raise Http404("Training is switched off.")
        return view_func(request, *args, **kwargs)
    return _wrapped
