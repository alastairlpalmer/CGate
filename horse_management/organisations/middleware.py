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


class CurrentOrganisationMiddleware:
    """Makes the request's organisation current while the view runs.

    In settings.MIDDLEWARE after AuthenticationMiddleware and MFAMiddleware:
    wave 2 reads the signed-in person, and only after their two-step code.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        organisation_id = organisation_id_for_request(request)
        request.organisation_id = organisation_id
        with organisation_context(organisation_id):
            return self.get_response(request)
