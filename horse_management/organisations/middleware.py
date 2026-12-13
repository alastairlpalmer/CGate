"""Sets the current organisation for each request (organisations.context).

Wave 2, step 5: the yard of a signed-in person is the yard they chose
(the yard switcher keeps it in the session), if they are still a member
of it. Else their first yard where they have a role, else their first
yard. A person with no membership has no yard.

A request with no signed-in person has no yard: a sign-in page, the
marketing site, an owner's link. A page that opens a yard's row by a
secret key finds the row in ``all_organisations()`` and then works in
its yard (``use_yard_of``).
"""

from .context import organisation_context, use_organisation
from .models import Membership

# The session key of the yard that the person chose.
SESSION_KEY = 'cgate_organisation_id'


def _memberships(user):
    """The memberships of ``user``, with their role and yard name: the
    yards where they have a role first, then in the order they joined."""
    rows = (
        Membership.objects.filter(user_id=user.pk)
        .select_related('role', 'organisation')
        .order_by('pk')
    )
    # sorted() keeps the order of joining inside each group.
    return sorted(rows, key=lambda row: row.role_id is None)


def yards_of(user):
    """The ids of the yards that ``user`` is a member of, the yards where
    they have a role first, then in the order they joined."""
    if not getattr(user, 'is_authenticated', False):
        return []
    return [row.organisation_id for row in _memberships(user)]


def organisation_id_for_request(request):
    """The organisation that this request works in, or None.

    One query: it also keeps the person's role in that yard (for
    core.permissions.access_map) and their yards (for the yard switcher).
    The session is written only when the person chooses a yard
    (``choose_yard``): a background poll does not change the session.
    """
    user = getattr(request, 'user', None)
    if not getattr(user, 'is_authenticated', False):
        return None
    rows = _memberships(user)
    request._cgate_yards = [(row.organisation_id, row.organisation.name) for row in rows]
    from . import support

    session = getattr(request, 'session', None)
    if session is not None and support.SESSION_KEY in session:
        data = support.active(request)  # None, and removed, if it is not valid now
        if data is not None:
            # Support login (organisations/support.py): that yard, with
            # support's access, while it lasts.
            organisation_id = support.use_support(request, data)
            if organisation_id is not None:
                return organisation_id
    if not rows:
        return None
    chosen = session.get(SESSION_KEY) if session is not None else None
    row = next((row for row in rows if row.organisation_id == chosen), rows[0])
    request.organisation = row.organisation
    from core.permissions import remember_role

    remember_role(user, row.role, row.organisation_id)
    return row.organisation_id


def choose_yard(request, organisation_id):
    """Keep ``organisation_id`` as the person's yard for their next requests.

    The caller checks that they are a member (the yard switcher, a sign-in
    by a yard's QR code).
    """
    request.session[SESSION_KEY] = organisation_id


def use_yard_of(request, row):
    """The rest of this request works in the yard of ``row`` (a yard row,
    an Organisation or its id). For a page with no signed-in person, once
    it has found its row in ``all_organisations()``."""
    organisation_id = getattr(row, 'organisation_id', row)
    use_organisation(organisation_id)
    request.organisation_id = organisation_id


def _in_organisation(iterator, organisation_id):
    """Each part of ``iterator``, made while ``organisation_id`` is current."""
    iterator = iter(iterator)
    while True:
        with organisation_context(organisation_id):
            try:
                part = next(iterator)
            except StopIteration:
                return
        yield part


async def _in_organisation_async(iterator, organisation_id):
    iterator = aiter(iterator)
    while True:
        with organisation_context(organisation_id):
            try:
                part = await anext(iterator)
            except StopAsyncIteration:
                return
        yield part


class CurrentOrganisationMiddleware:
    """Makes the request's organisation current while the view runs.

    In settings.MIDDLEWARE after AuthenticationMiddleware and MFAMiddleware:
    it reads the signed-in person, and only after their two-step code.

    A streaming response sends its body after this middleware has
    returned. The yard manager reads the yard when a query runs
    (organisations/managers.py), so the body is made with the request's
    yard current too. A file (``FileResponse``) is sent as it is: it reads
    no yard data.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        organisation_id = organisation_id_for_request(request)
        request.organisation_id = organisation_id
        with organisation_context(organisation_id):
            response = self.get_response(request)
        # A view may have chosen the yard of its row (use_yard_of).
        organisation_id = request.organisation_id
        if response.streaming and getattr(response, 'file_to_stream', None) is None:
            wrap = _in_organisation_async if response.is_async else _in_organisation
            # The response still closes the first iterator at its end.
            response.streaming_content = wrap(response.streaming_content, organisation_id)
        return response
