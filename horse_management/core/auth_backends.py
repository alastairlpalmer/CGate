"""
Authentication backends: email address, username or mobile number with a
password, and Google sign-in.
"""

from django.contrib.auth import BACKEND_SESSION_KEY, get_user_model
from django.contrib.auth.backends import BaseBackend, ModelBackend

from .sign_in_name import accounts_named


class EmailOrUsernameBackend(ModelBackend):
    """Sign in with an email address, a username (both case-insensitive)
    or a mobile number, and the password (core/sign_in_name.py).

    Accounts created through Settings → Users store the email as the
    username, while older accounts (e.g. from ``createsuperuser``) keep
    working with their original username.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)
        if not username or not password:
            return None

        users = accounts_named(username)
        if len(users) != 1:
            # Hash anyway so response timing doesn't reveal whether the
            # account exists (mirrors ModelBackend).
            UserModel().set_password(password)
            return None

        user = users[0]
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None


class GoogleBackend(BaseBackend):
    """The backend named on a session that signed in with Google.

    It checks nothing by itself: ``authenticate`` always answers ``None``,
    so a password form can never sign in through it. The Google checks are
    in ``core/views/google.py``, which then calls ``login()`` with this
    backend's name. Django needs the class only to load the user again on
    each later request, and a deactivated user is not loaded.

    Permissions are answered by ``EmailOrUsernameBackend``, which Django
    asks for every user whichever backend signed them in.
    """

    def authenticate(self, request, **credentials):
        return None

    def get_user(self, user_id):
        user = get_user_model()._default_manager.filter(pk=user_id).first()
        return user if user is not None and user.is_active else None


class AppleBackend(GoogleBackend):
    """The backend named on a session that signed in with Apple.

    As ``GoogleBackend``: it checks nothing. The Apple checks are in
    ``core/views/apple.py``, which then calls ``login()`` with this
    backend's name.
    """


FARRIER_QR_BACKEND = 'core.auth_backends.FarrierQRBackend'


def signed_in_by_farrier_qr(request) -> bool:
    """True when this session signed in from a yard's farrier QR code, so
    with no password. ``login()`` writes the backend into the session."""
    session = getattr(request, 'session', None)
    return session is not None and session.get(BACKEND_SESSION_KEY) == FARRIER_QR_BACKEND


def is_qr_farrier(user, organisation_id) -> bool:
    """True when ``user`` is in that yard a farrier-only login with a
    linked, active provider: the only login that a QR code signs in."""
    from billing.models import ServiceProvider
    from core.permissions import is_provider_only
    from organisations.context import organisation_context

    with organisation_context(organisation_id):
        return is_provider_only(user) and ServiceProvider.objects.filter(user=user, is_active=True).exists()


class FarrierQRBackend(BaseBackend):
    """The backend named on a session that signed in from the yard's QR
    code by picking a farrier's name (health/farrier_views.who).

    That sign-in asks for no password, by the yard's choice
    (docs/FARRIER_PAGE_PLAN.md, section 15). So, like GoogleBackend, it
    checks nothing in ``authenticate``; the farrier page's view calls
    ``login()`` with this name. On every later request it loads the user
    only while they are still a farrier-only login with a linked, active
    provider: such a session can never reach a staff page, even if the
    user's role is changed afterwards.

    The session works in the yard of the QR code only
    (organisations.middleware.organisation_id_for_request).
    """

    def authenticate(self, request, **credentials):
        return None

    def get_user(self, user_id):
        # Django loads the user before the yard of the request is known. So
        # this asks for a yard where they are such a farrier, and the
        # middleware then checks the yard of the QR code itself.
        from organisations.middleware import yards_of

        user = get_user_model()._default_manager.filter(pk=user_id, is_active=True).first()
        if user is None or not any(is_qr_farrier(user, yard) for yard in yards_of(user)):
            return None
        return user
