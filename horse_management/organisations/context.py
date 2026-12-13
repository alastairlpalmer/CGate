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
# True inside ``all_organisations()``: code that must read every yard.
_all_organisations = ContextVar('cgate_all_organisations', default=False)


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


def reads_all_organisations():
    """True inside ``all_organisations()`` while no yard is current."""
    return _current_organisation_id.get() is None and _all_organisations.get()


@contextmanager
def all_organisations():
    """Read every yard's rows in the block, with no yard current.

    For a lookup that must run before the yard is known: a page with no
    signed-in person that finds its row by a secret key (an owner's link,
    the farrier QR code, an unsubscribe link), and a message that the
    platform gets for every yard (a bounced email address). The yard
    manager neither logs nor refuses these queries (``strict`` mode, wave
    3), and Postgres RLS lets them read every yard. Each use is reviewed:
    find the row here, then work in its yard (``use_organisation``).
    """
    token = _current_organisation_id.set(None)
    all_token = _all_organisations.set(True)
    try:
        yield
    finally:
        _all_organisations.reset(all_token)
        _current_organisation_id.reset(token)


def use_organisation(organisation):
    """Make ``organisation`` current from here to the end of the block that
    the caller runs in (for a view: the request, which the middleware's
    block ends).

    For a page with no signed-in person, once it has found its row: the
    rest of the request works in the row's yard. Use
    ``organisations.middleware.use_yard_of`` in a view, which also keeps
    the yard on the request.
    """
    _current_organisation_id.set(_as_id(organisation))
