"""The current organisation (yard) of a request or a task.

One value for each request, kept in a ``contextvars.ContextVar``, so two
requests on two threads never see each other's value. Only the id is kept:
reading it costs no query.

Wave 0: ``CurrentOrganisationMiddleware`` sets organisation 1 for every
request, and nothing reads the value yet. Later waves:

- the yard manager filters every query by it, and with no value it raises
  an error (it fails closed: docs/MULTI_TENANCY_PLAN.md, section 2.2);
- each Celery task sets it first, with ``organisation_context``.

A streaming response (``StreamingHttpResponse``, ``FileResponse``) sends
its body after the middleware has ended, so the value is gone by then. Its
iterator must not read yard data, or must set the value itself.
"""

from contextlib import contextmanager
from contextvars import ContextVar

_current_organisation_id = ContextVar('cgate_current_organisation_id', default=None)


def current_organisation_id():
    """The id of the current organisation, or None if none is set."""
    return _current_organisation_id.get()


def _as_id(organisation):
    if organisation is None:
        return None
    pk = getattr(organisation, 'pk', organisation)
    if not isinstance(pk, int) or isinstance(pk, bool):
        raise TypeError(f"An organisation or its id is needed, not {organisation!r}")
    return pk


@contextmanager
def organisation_context(organisation):
    """Make ``organisation`` (an Organisation or its id) current in the block.

    The earlier value comes back at the end of the block, also after an
    error. ``None`` makes no organisation current.
    """
    token = _current_organisation_id.set(_as_id(organisation))
    try:
        yield
    finally:
        _current_organisation_id.reset(token)
