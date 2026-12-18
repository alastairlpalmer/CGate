"""Sign in with Apple: the views (docs/APPLE_SIGN_IN.md).

On the website:

* ``apple_start`` makes the secrets for one attempt and sends the browser
  to Apple;
* ``apple_callback`` is where Apple sends it back with a code.

In the iPhone app, Apple's own sheet takes the place of Apple's page:

* ``apple_app_start`` makes the secrets for one attempt and answers with
  the nonce, for the sheet;
* ``apple_app_finish`` takes the code that the sheet gave.

``apple_disconnect`` removes the signed-in user's own link.

As with Google (``core/views/google.py``), Sign in with Apple never creates
a user. The Apple ID must be linked to a user that an Administrator made:

* ``mode=invite``: a new user opens the invitation link from their email
  and selects "Continue with Apple". The link proves the mailbox, as it
  does when the person chooses a password.
* ``mode=connect``: a signed-in user links their own Apple ID from Account
  Security, after "Confirm it is you".

Apple gives no email address (the app asks for none), so, unlike Google,
there is no address to compare. The person who holds the invitation, or
who is signed in and confirmed, chooses the Apple ID, as they would choose
a password.

The protocol steps are in ``core/apple_sign_in.py``.
"""

import logging
import secrets
import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .. import apple_sign_in, audit, ratelimit
from ..apple_sign_in import AppleSignInError
from ..models import AppleIdentity, AuditEvent, GoogleIdentity
from .account import _safe_next, invite_token_generator
from .google import INVITE_EXPIRED, INVITE_SESSION_TOKEN_KEY, INVITE_URL_TOKEN, _invited_user

logger = logging.getLogger(__name__)

SESSION_KEY = '_apple_sign_in'
BACKEND = 'core.auth_backends.AppleBackend'
MODE_LOGIN = 'login'
MODE_CONNECT = 'connect'
MODE_INVITE = 'invite'
MODES = (MODE_LOGIN, MODE_CONNECT, MODE_INVITE)
# How long the person has to finish at Apple before the attempt is void.
FLOW_MAX_AGE = 10 * 60
# The errors that the app's page posts to apple_app_finish.
APP_CANCELLED = 'cancelled'

# One wording for "no user is linked" and "the user is deactivated", so
# the page does not say which Apple IDs belong to a user here.
REFUSED = (
    "No EquiTab account uses that Apple ID. Sign in with your email "
    "and password, or ask your administrator."
)
FAILED = "Sign in with Apple did not finish. Please try again."
CANCELLED = "Sign in with Apple was cancelled."
BUSY = "Too many Sign in with Apple attempts. Wait a few minutes, then try again."
LINKED_ELSEWHERE = "That Apple ID is connected to another EquiTab user."


def _require_web():
    if not apple_sign_in.web_enabled():
        raise Http404


def _require_app():
    if not apple_sign_in.app_enabled():
        raise Http404


def _redirect_uri(request):
    return request.build_absolute_uri(reverse('apple_callback'))


def _exit_url(flow):
    """Where to send the person when this attempt stops."""
    mode = flow.get('mode')
    if mode == MODE_CONNECT:
        return reverse('account_security')
    if mode == MODE_INVITE and flow.get('invite_uidb64'):
        # Back to the invitation page. The token is still in the session,
        # so the page opens again, or says that the link has expired.
        return reverse('invite_confirm', kwargs={
            'uidb64': flow['invite_uidb64'], 'token': INVITE_URL_TOKEN,
        })
    return reverse('login')


class _Stop(Exception):
    """The attempt cannot start. ``url`` is where to go; a message is set."""

    def __init__(self, url):
        super().__init__(url)
        self.url = url


def _begin(request):
    """Check the form and keep a new attempt in the session.

    Returns the attempt, or raises ``_Stop`` with the page to show.
    """
    mode = request.POST.get('mode', MODE_LOGIN)
    if mode not in MODES:
        mode = MODE_LOGIN

    if mode == MODE_CONNECT and not request.user.is_authenticated:
        raise _Stop(reverse('login'))
    if mode == MODE_CONNECT:
        # A linked Apple ID can sign in here, so linking one needs a
        # recent "Confirm it is you" (core.reauth), as for Google.
        from .. import reauth
        if not reauth.recently_confirmed(request):
            messages.info(request, 'Confirm it is you, then select "Continue with Apple" again.')
            raise _Stop(reauth.confirm_url(reverse('account_security')))
    if mode == MODE_LOGIN and request.user.is_authenticated:
        raise _Stop(_safe_next(request))

    extra = {}
    if mode == MODE_INVITE:
        uidb64 = request.POST.get('uidb64', '')
        invited, token = _invited_user(request, uidb64)
        if invited is None:
            messages.error(request, INVITE_EXPIRED)
            raise _Stop(reverse('login'))
        extra = {'invite_user_id': invited.pk, 'invite_token': token, 'invite_uidb64': uidb64}

    ip = audit.client_ip(request) or ''
    if not ratelimit.allow(
        'apple-start-ip', ip, settings.GOOGLE_SIGN_IN_LIMIT_PER_IP, settings.GOOGLE_SIGN_IN_LIMIT_WINDOW,
    ):
        messages.error(request, BUSY)
        raise _Stop(_exit_url({'mode': mode, **extra}))

    flow = apple_sign_in.new_flow()
    flow.update({
        'mode': mode,
        'next': _safe_next(request),
        'started': int(time.time()),
        'user_id': request.user.pk if mode == MODE_CONNECT else None,
        **extra,
    })
    request.session[SESSION_KEY] = flow
    return flow


def _take_flow(request):
    """This session's attempt, taken out so that it is answered once."""
    flow = request.session.pop(SESSION_KEY, None)
    if not isinstance(flow, dict):
        return None
    if int(time.time()) - int(flow.get('started') or 0) > FLOW_MAX_AGE:
        logger.info('Sign in with Apple: the attempt expired')
        return None
    return flow


# ── The website ──────────────────────────────────────────────────────────────

@never_cache
@require_POST
def apple_start(request):
    """Begin a sign-in (or a link) and send the browser to Apple.

    POST only, with the CSRF token: a plain link would let another site
    start a sign-in on this browser.
    """
    _require_web()
    try:
        flow = _begin(request)
    except _Stop as stop:
        return redirect(stop.url)
    return HttpResponseRedirect(apple_sign_in.authorization_url(
        redirect_uri=_redirect_uri(request), state=flow['state'], nonce=flow['nonce'],
    ))


@never_cache
@require_GET
def apple_callback(request):
    """Apple sends the browser back here with a code, or with an error."""
    _require_web()
    flow = _take_flow(request)
    if flow is None:
        messages.error(request, FAILED)
        return redirect('login')

    state = request.GET.get('state', '')
    expected = flow.get('state') or ''
    if not state or not expected or not secrets.compare_digest(state.encode(), expected.encode()):
        logger.warning('Sign in with Apple failed: wrong_state')
        messages.error(request, FAILED)
        return redirect(_exit_url(flow))

    error = request.GET.get('error', '')
    if error:
        if error in apple_sign_in.CANCELLED_ERRORS:
            messages.info(request, CANCELLED)
        else:
            logger.warning('Sign in with Apple failed: apple_error %s', error[:60])
            messages.error(request, FAILED)
        return redirect(_exit_url(flow))

    try:
        person = apple_sign_in.sign_in(
            code=request.GET.get('code', ''), client_id=apple_sign_in.web_client_id(),
            nonce=flow.get('nonce') or '', redirect_uri=_redirect_uri(request),
        )
    except AppleSignInError as exc:
        logger.warning('Sign in with Apple failed: %s', exc.reason)
        messages.error(request, FAILED)
        return redirect(_exit_url(flow))
    return _finish(request, flow, person)


# ── The iPhone app ───────────────────────────────────────────────────────────
#
# The page in the app (static/js/apple_app.js) posts the form here with
# fetch(), gets the nonce, and gives it to Apple's sheet
# (CgateAuth.appleSignIn, ios-app/). Apple puts the nonce in the ID token.
# The sheet gives the page a code, which the page posts to apple_app_finish
# from the same web view, so the same session holds the attempt.

@never_cache
@require_POST
def apple_app_start(request):
    """Step 1, in the app's web view: keep an attempt, answer its nonce.

    The answer is JSON: ``{"nonce": ...}``, or ``{"redirect": ...}`` when
    the attempt cannot start (the page then goes there and shows why).
    """
    _require_app()
    try:
        flow = _begin(request)
    except _Stop as stop:
        return JsonResponse({'redirect': stop.url})
    return JsonResponse({'nonce': flow['nonce']})


@never_cache
@require_POST
def apple_app_finish(request):
    """Step 2, in the app's web view: the code from Apple's sheet.

    A POST with the CSRF token of the page, so the code is not in an
    address or a log.
    """
    _require_app()
    flow = _take_flow(request)
    if flow is None:
        messages.error(request, FAILED)
        return redirect('login')
    error = request.POST.get('error', '')
    if error:
        if error == APP_CANCELLED:
            messages.info(request, CANCELLED)
        else:
            messages.error(request, FAILED)
        return redirect(_exit_url(flow))
    try:
        person = apple_sign_in.sign_in(
            code=request.POST.get('code', ''), client_id=apple_sign_in.app_client_id(),
            nonce=flow.get('nonce') or '',
        )
    except AppleSignInError as exc:
        logger.warning('Sign in with Apple from the app failed: %s', exc.reason)
        messages.error(request, FAILED)
        return redirect(_exit_url(flow))
    return _finish(request, flow, person)


# ── Both ─────────────────────────────────────────────────────────────────────

def _finish(request, flow, person):
    mode = flow.get('mode', MODE_LOGIN)
    if mode == MODE_CONNECT:
        return _finish_connect(request, flow, person)
    if mode == MODE_INVITE:
        return _finish_invite(request, flow, person)
    return _finish_login(request, flow, person)


def _let_go(person):
    """Apple has given us a link for nobody here: tell Apple to end it, so
    that the person's list of apps at Apple does not show this one."""
    if not AppleIdentity.objects.filter(sub=person.sub).exists():
        apple_sign_in.revoke_after_commit(person.client_id, person.refresh_token)


def _sign_in(request, flow, user):
    # login() directly, not authenticate(): Apple has done the check, and
    # django-axes must not count this as a password attempt. The session
    # key is renewed, and user_logged_in starts the session clock, writes
    # the audit event and sets up two-step sign-in (core/signals.py).
    login(request, user, backend=BACKEND)
    return HttpResponseRedirect(flow.get('next') or reverse('dashboard'))


def _finish_login(request, flow, person):
    identity = AppleIdentity.objects.select_related('user').filter(sub=person.sub).first()
    if identity is None or not identity.user.is_active:
        audit.record(
            AuditEvent.Action.APPLE_SIGN_IN_REFUSED, request=request,
            target=identity.user if identity else None,
            detail='User is deactivated' if identity else 'No user is linked to this Apple ID',
        )
        _let_go(person)
        messages.error(request, REFUSED)
        return redirect('login')

    changes = {'last_used_at': timezone.now()}
    if person.refresh_token:
        # Keep Apple's newest token, for the revoke.
        changes.update(refresh_token=person.refresh_token, client_id=person.client_id)
    # update(), not save(): this is bookkeeping on every sign-in.
    AppleIdentity.objects.filter(pk=identity.pk).update(**changes)
    return _sign_in(request, flow, identity.user)


def _link(user, person):
    """Make the link. False when the Apple ID is linked to another user."""
    try:
        with transaction.atomic():
            AppleIdentity.objects.create(
                user=user, sub=person.sub, client_id=person.client_id,
                refresh_token=person.refresh_token, last_used_at=timezone.now(),
            )
    except IntegrityError:
        return False
    return True


def _finish_invite(request, flow, person):
    """Accept an invitation with Apple: link the Apple ID, then sign in."""
    user = get_user_model()._default_manager.filter(pk=flow.get('invite_user_id')).first()
    # The invitation is still good (it stops working once the user signs
    # in or gets a password), and the account is active.
    if (
        user is None
        or not user.is_active
        or not invite_token_generator.check_token(user, flow.get('invite_token') or '')
        or AppleIdentity.objects.filter(user=user).exists()
    ):
        _let_go(person)
        messages.error(request, INVITE_EXPIRED)
        return redirect('login')

    if not _link(user, person):
        audit.record(
            AuditEvent.Action.APPLE_SIGN_IN_REFUSED, request=request, target=user,
            detail='Invitation: the Apple ID is linked to another user',
        )
        messages.error(request, f"{LINKED_ELSEWHERE} Use a different Apple ID, or choose a password below.")
        return redirect(_exit_url(flow))

    # The token is spent: login() sets last_login, which is part of it.
    request.session.pop(INVITE_SESSION_TOKEN_KEY, None)
    response = _sign_in(request, flow, user)
    audit.record(
        AuditEvent.Action.APPLE_LINKED, request=request, actor=user, target=user, detail='Invitation',
    )
    audit.record(
        AuditEvent.Action.INVITE_ACCEPTED, request=request, actor=user, target=user, detail='Apple',
    )
    return response


def _finish_connect(request, flow, person):
    user = request.user
    if not user.is_authenticated or user.pk != flow.get('user_id'):
        # Signed out, or signed in as someone else, while at Apple.
        _let_go(person)
        messages.error(request, FAILED)
        return redirect('login')

    if AppleIdentity.objects.filter(user=user).exists():
        _let_go(person)
        messages.info(request, "An Apple ID is connected already. Disconnect it first to use another.")
        return redirect('account_security')

    if not _link(user, person):
        messages.error(request, LINKED_ELSEWHERE)
        return redirect('account_security')

    audit.record(AuditEvent.Action.APPLE_LINKED, request=request, target=user, detail='Account Security')
    messages.success(request, "Apple ID connected. You can now sign in with Apple.")
    return redirect('account_security')


def other_way_in(user, *, besides):
    """True when ``user`` can still sign in without ``besides``
    ('apple' or 'google'): a password, or the other provider."""
    if user.has_usable_password():
        return True
    if besides == 'apple':
        return GoogleIdentity.objects.filter(user=user).exists()
    return AppleIdentity.objects.filter(user=user).exists()


def unlink(identity):
    """Remove a link and tell Apple to end it, once the removal is saved."""
    with transaction.atomic():
        client_id, token = identity.client_id, identity.refresh_token
        identity.delete()
        apple_sign_in.revoke_after_commit(client_id, token)


@login_required
@require_POST
def apple_disconnect(request):
    """Remove the signed-in user's own Apple link."""
    identity = AppleIdentity.objects.filter(user=request.user).first()
    if identity is None:
        return redirect('account_security')
    if not other_way_in(request.user, besides='apple'):
        messages.error(
            request,
            "Apple is your only way to sign in, so it cannot be disconnected. "
            "Ask an administrator to set a password for you first.",
        )
        return redirect('account_security')
    unlink(identity)
    audit.record(
        AuditEvent.Action.APPLE_UNLINKED, request=request, target=request.user, detail='Account Security',
    )
    messages.success(request, "Apple ID disconnected.")
    return redirect('account_security')
