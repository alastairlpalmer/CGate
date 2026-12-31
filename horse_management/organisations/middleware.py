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
from .models import DEFAULT_ORGANISATION_ID, Membership

# The session key of the yard that the person chose.
SESSION_KEY = 'cgate_organisation_id'


def _memberships(user):
    """The memberships of ``user``, with their role and yard: the open
    yards first (trial or active), and in each group the yards where they
    have a role first, then in the order they joined."""
    rows = (
        Membership.objects.filter(user_id=user.pk)
        .select_related('role', 'organisation')
        .order_by('pk')
    )
    # sorted() keeps the order of joining inside each group.
    return sorted(rows, key=lambda row: (not row.organisation.is_open, row.role_id is None))


def yards_of(user):
    """The ids of the yards that ``user`` is a member of, the yards where
    they have a role first, then in the order they joined."""
    if not getattr(user, 'is_authenticated', False):
        return []
    return [row.organisation_id for row in _memberships(user)]


def _yard_of_the_qr_code(request, rows):
    """For a session from a farrier QR code (health.farrier_views.who): the
    membership of that code's yard in ``rows``, while the login is a
    farrier-only one there. Else an empty list, and the session ends.

    The yard gave that sign-in, so it is for that yard only, also for a
    farrier who works in other yards. A session with no yard in it is from
    before yards could be chosen: organisation 1.
    """
    from core.permissions import is_provider_only, remember_role

    yard = request.session.get(SESSION_KEY, DEFAULT_ORGANISATION_ID)
    row = next((row for row in rows if row.organisation_id == yard), None)
    if row is None:
        return []
    remember_role(request.user, row.role, yard)
    with organisation_context(yard):
        return [row] if is_provider_only(request.user) else []


def organisation_id_for_request(request):
    """The organisation that this request works in, or None.

    One query: it also keeps the person's role in that yard (for
    core.permissions.access_map) and their yards (for the yard switcher).
    The session is written only when the person chooses a yard
    (``choose_yard``): a background poll does not change the session.
    """
    from django.contrib.auth import logout

    from core.auth_backends import signed_in_by_farrier_qr

    user = getattr(request, 'user', None)
    if not getattr(user, 'is_authenticated', False):
        return None
    rows = _memberships(user)
    if signed_in_by_farrier_qr(request):
        rows = _yard_of_the_qr_code(request, rows)
        if not rows:
            logout(request)
            return None
    request._cgate_yards = [
        (row.organisation_id, row.organisation.name if row.organisation.is_open else f'{row.organisation.name} (paused)')
        for row in rows
    ]
    request._cgate_open_yards = [(row.organisation_id, row.organisation.name) for row in rows if row.organisation.is_open]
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


# The pages that a person of a suspended or closed yard can still open.
PAUSED_ALLOWED_NAMES = (
    'logout', 'switch_yard', 'support_page', 'support_start', 'support_end',
    'password_change', 'password_change_done', 'mfa_verify', 'health_check',
)


def _allowed_while_paused(request):
    from django.conf import settings
    from django.urls import NoReverseMatch, reverse

    path = request.path
    if path.startswith(settings.STATIC_URL):
        return True
    # Platform staff manage the yard in the Django admin.
    if request.user.is_superuser and path.startswith(f'/{settings.ADMIN_URL}'):
        return True
    for name in PAUSED_ALLOWED_NAMES:
        try:
            if path == reverse(name):
                return True
        except NoReverseMatch:
            continue
    return False


def paused_response(request):
    """The "paused" page when the request's yard is suspended or closed,
    else None. Support login (organisations/support.py) opens any yard.

    The page reads no yard data. An htmx request (a tap on a link, a
    background poll) gets a redirect, so the whole page changes.
    """
    organisation = getattr(request, 'organisation', None)
    if organisation is None or organisation.is_open or getattr(request, '_cgate_support', None) is not None:
        return None
    if _allowed_while_paused(request):
        return None
    from django.conf import settings
    from django.http import HttpResponse
    from django.middleware.csrf import get_token
    from django.template import loader
    from django.urls import reverse

    from . import support
    from .models import Organisation

    if request.headers.get('HX-Request'):
        return HttpResponse(status=200, headers={'HX-Redirect': reverse('dashboard')})
    closed = organisation.status == Organisation.Status.CLOSED
    # No request in the context: the context processors read yard data.
    html = loader.get_template('organisations/yard_paused.html').render({
        'csrf_token': get_token(request),
        'yard': organisation,
        'closed': closed,
        'word': 'closed' if closed else 'paused',
        'open_yards': getattr(request, '_cgate_open_yards', []),
        'support_email': getattr(settings, 'PLATFORM_SUPPORT_EMAIL', ''),
        'can_give_support': support.can_give_support(request.user),
    })
    return HttpResponse(html, status=403)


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
        from core.monitoring import tag_yard

        tag_yard(organisation_id, support=getattr(request, '_cgate_support', None) is not None)
        paused = paused_response(request)
        if paused is not None:
            return paused
        from .modules import request_yard

        # The yard row loaded above: the module switches read it with no
        # query (organisations/modules.py).
        with organisation_context(organisation_id), request_yard(getattr(request, 'organisation', None)):
            response = self.get_response(request)
        # A view may have chosen the yard of its row (use_yard_of).
        organisation_id = request.organisation_id
        if response.streaming and getattr(response, 'file_to_stream', None) is None:
            wrap = _in_organisation_async if response.is_async else _in_organisation
            # The response still closes the first iterator at its end.
            response.streaming_content = wrap(response.streaming_content, organisation_id)
        return response
