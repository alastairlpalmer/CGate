"""The current organisation (yard) of a request or a task.

One value for each request, kept in a ``contextvars.ContextVar``, so two
requests on two threads never see each other's value. Only the id is kept:
reading it costs no query.

``CurrentOrganisationMiddleware`` sets it for each request (wave 0:
organisation 1 for every request). The yard manager (organisations/
managers.py) reads it each time a query runs, and the save guard
(organisations/guards.py) each time a row is saved. Later waves:

- with no value, the yard manager raises an error (it fails closed:
  docs/MULTI_TENANCY_PLAN.md, section 2.2);
- each Celery task sets it first, with ``organisation_context``.

A query must run while the value is set. A queryset made inside
``organisation_context`` and read after the block has no yard. The
middleware keeps the value set while a streaming response makes its body.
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
