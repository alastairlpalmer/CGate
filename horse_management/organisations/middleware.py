"""Sets the current organisation for each request (organisations.context)."""

from .context import organisation_context
from .models import DEFAULT_ORGANISATION_ID


def organisation_id_for_request(request):
    """The organisation that this request works in.

    Wave 0: one install serves one yard, so this is organisation 1 for
    every request, also one with no signed-in user (a sign-in page, an
    owner's invite link), as the app works today. Wave 2 reads it from the
    signed-in person's membership and the yard they chose, and gives None
    to a request that has no yard.
    """
    return DEFAULT_ORGANISATION_ID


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
    wave 2 reads the signed-in person, and only after their two-step code.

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
        if response.streaming and getattr(response, 'file_to_stream', None) is None:
            wrap = _in_organisation_async if response.is_async else _in_organisation
            # The response still closes the first iterator at its end.
            response.streaming_content = wrap(response.streaming_content, organisation_id)
        return response
