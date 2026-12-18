"""Sign in with Google: the views.

Three addresses (docs/GOOGLE_SIGN_IN_PLAN.md, section 5):

* ``google_start`` makes the secrets for one attempt and sends the browser
  to Google;
* ``google_callback`` is where Google sends it back. It checks the reply,
  then signs the person in or links the Google account;
* ``google_disconnect`` removes the signed-in user's own link.

Two more are for the iPhone app (``google_app_start`` and
``google_app_finish``): see "The iPhone app" below.

Google sign-in never creates a user. The Google account must already be
linked to a user that an Administrator made. There are two ways to link:

* ``mode=invite``: a new user opens the invitation link from their email
  and selects "Continue with Google" (flow A). The link proves the
  mailbox; Google proves the account. Both must name the same address.
* ``mode=connect``: a signed-in user links their own account from Account
  Security (flow C).

The protocol steps are in ``core/google_oidc.py``.
"""

import base64
import hashlib
import logging
import re
import secrets
import time
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .. import audit, google_oidc, ratelimit
from ..google_oidc import GoogleSignInError
from ..models import AuditEvent, GoogleIdentity
from .account import _safe_next, invite_token_generator

logger = logging.getLogger(__name__)

SESSION_KEY = '_google_oauth'
BACKEND = 'core.auth_backends.GoogleBackend'
MODE_LOGIN = 'login'
MODE_CONNECT = 'connect'
MODE_INVITE = 'invite'
MODES = (MODE_LOGIN, MODE_CONNECT, MODE_INVITE)
# Where PasswordResetConfirmView keeps the invitation token after it takes
# it out of the address (django.contrib.auth.views).
INVITE_SESSION_TOKEN_KEY = '_password_reset_token'
# The placeholder token in the address once the real one is in the session.
INVITE_URL_TOKEN = 'set-password'
# How long the person has to finish at Google before the attempt is void.
FLOW_MAX_AGE = 10 * 60

# One wording for "no user is linked" and "the user is deactivated", so
# the page does not say which Google accounts belong to a user here.
REFUSED = (
    "No EquiTab account uses that Google account. Sign in with your email "
    "and password, or ask your administrator."
)
FAILED = "Google sign-in did not finish. Please try again."
INVITE_EXPIRED = (
    "This invitation has expired or was already used. Ask the person who "
    "invited you to send a new one."
)


def _require_enabled():
    if not google_oidc.enabled():
        raise Http404


def _redirect_uri(request):
    return request.build_absolute_uri(reverse('google_callback'))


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


def _invited_user(request, uidb64):
    """The user whose invitation this session opened, or None.

    The invitation page has already checked the link and kept the token in
    the session. It is checked again here, because the page may have been
    open for a long time.
    """
    from django.contrib.auth import get_user_model

    token = request.session.get(INVITE_SESSION_TOKEN_KEY)
    if not uidb64 or not token:
        return None, None
    try:
        user = get_user_model()._default_manager.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (TypeError, ValueError, OverflowError, get_user_model().DoesNotExist):
        return None, None
    if not invite_token_generator.check_token(user, token):
        return None, None
    return user, token


@never_cache
@require_POST
def google_start(request):
    """Begin a sign-in (or a link) and send the browser to Google.

    POST only, with the CSRF token: a plain link would let another site
    start a sign-in on this browser.
    """
    _require_enabled()
    mode = request.POST.get('mode', MODE_LOGIN)
    if mode not in MODES:
        mode = MODE_LOGIN

    if mode == MODE_CONNECT and not request.user.is_authenticated:
        return redirect('login')
    if mode == MODE_CONNECT:
        # Linking a Google account lets that account sign in here, so it
        # needs a recent "Confirm it is you" (core.reauth).
        from .. import reauth
        if not reauth.recently_confirmed(request):
            messages.info(request, 'Confirm it is you, then select "Connect Google" again.')
            return redirect(reauth.confirm_url(reverse('profile') + '?tab=security'))
    if mode == MODE_LOGIN and request.user.is_authenticated:
        return redirect(_safe_next(request))

    flow_extra = {}
    login_hint = request.user.email if mode == MODE_CONNECT else ''
    if mode == MODE_INVITE:
        uidb64 = request.POST.get('uidb64', '')
        invited, token = _invited_user(request, uidb64)
        if invited is None:
            messages.error(request, INVITE_EXPIRED)
            return redirect('login')
        flow_extra = {
            'invite_user_id': invited.pk,
            'invite_token': token,
            'invite_uidb64': uidb64,
        }
        # Selects the right Google account for a person who has more than one.
        login_hint = invited.email

    ip = audit.client_ip(request) or ''
    if not ratelimit.allow(
        'google-start-ip', ip, settings.GOOGLE_SIGN_IN_LIMIT_PER_IP,
        settings.GOOGLE_SIGN_IN_LIMIT_WINDOW,
    ):
        messages.error(request, "Too many Google sign-in attempts. Wait a few minutes, then try again.")
        return redirect(_exit_url({'mode': mode, **flow_extra}))

    flow = google_oidc.new_flow()
    flow.update({
        'mode': mode,
        'next': _safe_next(request),
        'started': int(time.time()),
        'user_id': request.user.pk if mode == MODE_CONNECT else None,
        **flow_extra,
    })
    request.session[SESSION_KEY] = flow

    url = google_oidc.authorization_url(
        redirect_uri=_redirect_uri(request),
        state=flow['state'],
        nonce=flow['nonce'],
        code_verifier=flow['code_verifier'],
        login_hint=login_hint,
    )
    return HttpResponseRedirect(url)


@never_cache
@require_GET
def google_callback(request):
    """Google sends the browser back here with a code, or with an error."""
    _require_enabled()

    # Taken out of the session first, so one attempt can be answered once
    # whatever happens below.
    flow = request.session.pop(SESSION_KEY, None)
    if not isinstance(flow, dict):
        messages.error(request, FAILED)
        return redirect('login')
    mode = flow.get('mode', MODE_LOGIN)

    try:
        profile = _profile_from_callback(request, flow)
    except GoogleSignInError as exc:
        if flow.get('app_challenge'):
            # The system sign-in sheet of the app: close it, and let the
            # app show the message.
            if exc.reason != 'cancelled':
                logger.warning('Google sign-in from the app failed: %s', exc.reason)
            return _to_app(error=APP_CANCELLED if exc.reason == 'cancelled' else APP_FAILED)
        if exc.reason == 'cancelled':
            messages.info(request, "Google sign-in was cancelled.")
        else:
            logger.warning('Google sign-in failed: %s', exc.reason)
            messages.error(request, FAILED)
        return redirect(_exit_url(flow))

    if mode == MODE_CONNECT:
        return _finish_connect(request, flow, profile)
    if mode == MODE_INVITE:
        return _finish_invite(request, flow, profile)
    return _finish_login(request, flow, profile)


def _profile_from_callback(request, flow):
    """Run the protocol checks. Returns the person, or raises."""
    if int(time.time()) - int(flow.get('started') or 0) > FLOW_MAX_AGE:
        raise GoogleSignInError('flow_expired')

    state = request.GET.get('state', '')
    expected = flow.get('state') or ''
    if not state or not expected or not secrets.compare_digest(
        state.encode('utf-8'), expected.encode('utf-8'),
    ):
        raise GoogleSignInError('wrong_state')

    error = request.GET.get('error')
    if error:
        # access_denied is the person pressing Cancel at Google.
        raise GoogleSignInError('cancelled' if error == 'access_denied' else 'google_error')

    code = request.GET.get('code')
    if not code:
        raise GoogleSignInError('no_code')

    id_token = google_oidc.exchange_code(
        code=code,
        redirect_uri=_redirect_uri(request),
        code_verifier=flow.get('code_verifier') or '',
    )
    claims = google_oidc.decode_id_token(id_token)
    return google_oidc.check_claims(claims, nonce=flow.get('nonce') or '')


def _finish_login(request, flow, profile):
    identity = (
        GoogleIdentity.objects.select_related('user').filter(sub=profile.sub).first()
    )
    if identity is None or not identity.user.is_active:
        audit.record(
            AuditEvent.Action.GOOGLE_SIGN_IN_REFUSED, request=request,
            target=identity.user if identity else None,
            detail='User is deactivated' if identity else f'No user is linked to {profile.email}',
        )
        if flow.get('app_challenge'):
            return _to_app(error=APP_REFUSED)
        messages.error(request, REFUSED)
        return redirect('login')

    if flow.get('app_challenge'):
        # The sheet is not signed in. The app signs its own web view in
        # with the code (google_app_finish).
        return _to_app(code=_app_code(identity.user, flow['app_challenge']))

    # update(), not save(): this is bookkeeping on every sign-in.
    GoogleIdentity.objects.filter(pk=identity.pk).update(last_used_at=timezone.now())
    # login() directly, not authenticate(): Google has done the check, and
    # django-axes must not count this as a password attempt. The session
    # key is renewed, and user_logged_in starts the session clock, writes
    # the audit event and sets up two-step sign-in (core/signals.py).
    login(request, identity.user, backend=BACKEND)
    return HttpResponseRedirect(flow.get('next') or reverse('dashboard'))


def _finish_invite(request, flow, profile):
    """Accept an invitation with Google: link the account, then sign in.

    Checks 7 to 10 of docs/GOOGLE_SIGN_IN_PLAN.md, section 5.5.
    """
    from django.contrib.auth import get_user_model

    user = get_user_model()._default_manager.filter(pk=flow.get('invite_user_id')).first()
    # 7 and 8. The invitation is still good (it stops working once the user
    # signs in or gets a password), and the account is active.
    if (
        user is None
        or not user.is_active
        or not invite_token_generator.check_token(user, flow.get('invite_token') or '')
    ):
        messages.error(request, INVITE_EXPIRED)
        return redirect('login')

    # 9. The Google account is for the invited address. The invitation
    # link proves the mailbox; this proves the Google account is the same.
    if not user.email or profile.email.lower() != user.email.strip().lower():
        audit.record(
            AuditEvent.Action.GOOGLE_SIGN_IN_REFUSED, request=request, target=user,
            detail=f'Invitation: Google account {profile.email} is not {user.email}',
        )
        messages.error(
            request,
            f"That Google account is {profile.email}. Use the Google account "
            f"for {user.email}, or choose a password below.",
        )
        return redirect(_exit_url(flow))

    if GoogleIdentity.objects.filter(user=user).exists():
        messages.error(request, INVITE_EXPIRED)
        return redirect('login')

    # 10. No other user has this Google account. The sub is unique, so
    # the database is the final check.
    try:
        with transaction.atomic():
            identity = GoogleIdentity.objects.create(
                user=user, sub=profile.sub, email=profile.email,
                hosted_domain=profile.hosted_domain, last_used_at=timezone.now(),
            )
    except IntegrityError:
        audit.record(
            AuditEvent.Action.GOOGLE_SIGN_IN_REFUSED, request=request, target=user,
            detail=f'Invitation: Google account {profile.email} is linked to another user',
        )
        messages.error(
            request,
            "That Google account is connected to another EquiTab user. "
            "Use a different Google account, or choose a password below.",
        )
        return redirect(_exit_url(flow))

    # The name from Google fills in only what the Administrator left blank.
    changed = []
    if not user.first_name and profile.first_name:
        user.first_name = profile.first_name[:150]
        changed.append('first_name')
    if not user.last_name and profile.last_name:
        user.last_name = profile.last_name[:150]
        changed.append('last_name')
    if changed:
        user.save(update_fields=changed)

    # The token is spent: login() sets last_login, which is part of it.
    request.session.pop(INVITE_SESSION_TOKEN_KEY, None)
    login(request, user, backend=BACKEND)
    audit.record(
        AuditEvent.Action.GOOGLE_LINKED, request=request, actor=user, target=user,
        detail=f'{identity.email} (invitation)',
    )
    audit.record(
        AuditEvent.Action.INVITE_ACCEPTED, request=request, actor=user, target=user,
        detail='Google',
    )
    return HttpResponseRedirect(flow.get('next') or reverse('dashboard'))


def _finish_connect(request, flow, profile):
    user = request.user
    if not user.is_authenticated or user.pk != flow.get('user_id'):
        # Signed out, or signed in as someone else, while at Google.
        messages.error(request, FAILED)
        return redirect('login')

    if not user.email or profile.email.lower() != user.email.strip().lower():
        messages.error(
            request,
            f"That Google account is {profile.email}. Use the Google account "
            f"for {user.email or 'your email address'}.",
        )
        return redirect('account_security')

    if GoogleIdentity.objects.filter(user=user).exists():
        messages.info(request, "A Google account is connected already. Disconnect it first to use another.")
        return redirect('account_security')

    try:
        with transaction.atomic():
            GoogleIdentity.objects.create(
                user=user, sub=profile.sub, email=profile.email,
                hosted_domain=profile.hosted_domain,
            )
    except IntegrityError:
        # The sub is unique: another user has this Google account.
        messages.error(request, "That Google account is connected to another EquiTab user.")
        return redirect('account_security')

    audit.record(
        AuditEvent.Action.GOOGLE_LINKED, request=request, target=user,
        detail=profile.email,
    )
    messages.success(request, f"Google account {profile.email} connected. You can now sign in with Google.")
    return redirect('account_security')


@login_required
@require_POST
def google_disconnect(request):
    """Remove the signed-in user's own Google link."""
    identity = GoogleIdentity.objects.filter(user=request.user).first()
    if identity is None:
        return redirect('account_security')
    from .apple import other_way_in

    if not other_way_in(request.user, besides='google'):
        # Without a password or an Apple ID, the Google account is the
        # only way in.
        messages.error(
            request,
            "You have no password, so Google is your only way to sign in. "
            "Ask an administrator to set a password for you first.",
        )
        return redirect('account_security')
    email = identity.email
    identity.delete()
    audit.record(
        AuditEvent.Action.GOOGLE_UNLINKED, request=request, target=request.user,
        detail=email,
    )
    messages.success(request, "Google account disconnected. Sign in with your email and password.")
    return redirect('account_security')


# ── The iPhone app (docs/TESTFLIGHT_PLAN.md, section 4.2, N1) ──────────────
#
# Google refuses its sign-in page inside an app's web view (error 403
# disallowed_useragent). So the app opens Google in the system sign-in
# sheet (ASWebAuthenticationSession). The sheet is Safari: it has Safari's
# cookies, not the app's. The steps:
#
# 1. The app makes a secret, the verifier, and opens the sheet at
#    ``google_app_start`` with its SHA-256 hash, the challenge.
# 2. The sheet goes to Google and comes back to ``google_callback``, as on
#    the web. The callback does not sign the sheet in. It sends the sheet
#    to the app's own address with a one-time code
#    (``app.cgate.yard://google-sign-in?code=...``). iOS closes the sheet
#    and gives that address to the app that opened the sheet, and to no
#    other app.
# 3. The app posts the code and the verifier to ``google_app_finish`` from
#    its own web view. That signs the web view in.
#
# The code is good for APP_CODE_MAX_AGE seconds, for one sign-in, and
# only with the verifier: a copied code is of no use. It is signed with
# SECRET_KEY, so it needs no table. It holds the person's last sign-in
# time, and the sign-in changes it, so it works once (as the invitation
# link does). The Google redirect address does not change.

APP_CODE_MAX_AGE = 120
APP_CODE_SALT = 'core.views.google.app-sign-in'
APP_CALLBACK_HOST = 'google-sign-in'
# The errors in the app's address. The app posts them to google_app_finish,
# which shows the message: the words stay on the server.
APP_CANCELLED = 'cancelled'
APP_REFUSED = 'refused'
APP_BUSY = 'busy'
APP_FAILED = 'failed'
APP_MESSAGES = {
    APP_REFUSED: REFUSED,
    APP_BUSY: "Too many Google sign-in attempts. Wait a few minutes, then try again.",
}
# RFC 7636: a challenge is 43 base64url characters; a verifier is 43 to 128
# unreserved characters.
_CHALLENGE = re.compile(r'^[A-Za-z0-9_-]{43}$')
_VERIFIER = re.compile(r'^[A-Za-z0-9._~-]{43,128}$')


class _AppRedirect(HttpResponseRedirect):
    """A redirect to the app's own address scheme, which Django refuses by
    default."""

    def __init__(self, redirect_to):
        self.allowed_schemes = [settings.NATIVE_APP_URL_SCHEME]
        super().__init__(redirect_to)


def _to_app(**query):
    return _AppRedirect(f'{settings.NATIVE_APP_URL_SCHEME}://{APP_CALLBACK_HOST}?{urlencode(query)}')


def challenge_of(verifier):
    """The S256 challenge of a verifier (RFC 7636, section 4.2)."""
    digest = hashlib.sha256(verifier.encode('ascii')).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b'=').decode('ascii')


def _login_stamp(user):
    return user.last_login.isoformat() if user.last_login else ''


def _app_code(user, challenge):
    return signing.dumps(
        {'u': user.pk, 'c': challenge, 'l': _login_stamp(user)}, salt=APP_CODE_SALT, compress=True,
    )


def _user_of_app_code(code, verifier):
    """The person of a good code and verifier, or None."""
    from django.contrib.auth import get_user_model

    if not code or not _VERIFIER.match(verifier or ''):
        return None
    try:
        data = signing.loads(code, salt=APP_CODE_SALT, max_age=APP_CODE_MAX_AGE)
    except signing.BadSignature:  # also an expired code
        return None
    if not isinstance(data, dict) or not isinstance(data.get('c'), str):
        return None
    if not secrets.compare_digest(challenge_of(verifier).encode(), data['c'].encode()):
        return None
    user = get_user_model()._default_manager.filter(pk=data.get('u')).first()
    if user is None or _login_stamp(user) != data.get('l'):
        return None  # signed in since: the code is used
    return user


@never_cache
@require_GET
def google_app_start(request):
    """Step 1, in the app's system sign-in sheet: send it to Google.

    A GET, because the sheet opens an address. Another site can open this
    address too, but the code goes to the app's address on the same phone,
    and it is of no use without the app's verifier.
    """
    _require_enabled()
    challenge = request.GET.get('challenge', '')
    if not _CHALLENGE.match(challenge):
        return _to_app(error=APP_FAILED)
    ip = audit.client_ip(request) or ''
    if not ratelimit.allow(
        'google-start-ip', ip, settings.GOOGLE_SIGN_IN_LIMIT_PER_IP,
        settings.GOOGLE_SIGN_IN_LIMIT_WINDOW,
    ):
        return _to_app(error=APP_BUSY)

    flow = google_oidc.new_flow()
    flow.update({
        'mode': MODE_LOGIN,
        'next': '',
        'started': int(time.time()),
        'user_id': None,
        'app_challenge': challenge,
    })
    request.session[SESSION_KEY] = flow
    return HttpResponseRedirect(google_oidc.authorization_url(
        redirect_uri=_redirect_uri(request),
        state=flow['state'],
        nonce=flow['nonce'],
        code_verifier=flow['code_verifier'],
        login_hint='',
    ))


@never_cache
@require_POST
def google_app_finish(request):
    """Step 3, in the app's own web view: sign it in with the code.

    A POST with the CSRF token of the sign-in page, so the code and the
    verifier are not in an address or a log.
    """
    _require_enabled()
    error = request.POST.get('error', '')
    if error:
        if error == APP_CANCELLED:
            messages.info(request, "Google sign-in was cancelled.")
        else:
            messages.error(request, APP_MESSAGES.get(error, FAILED))
        return redirect('login')

    user = _user_of_app_code(request.POST.get('code', ''), request.POST.get('verifier', ''))
    if user is None:
        logger.warning('Google sign-in from the app: the code was refused')
        messages.error(request, FAILED)
        return redirect('login')
    identity = GoogleIdentity.objects.filter(user=user).first()
    if identity is None or not user.is_active:
        # Unlinked or deactivated after the sheet closed.
        messages.error(request, REFUSED)
        return redirect('login')

    GoogleIdentity.objects.filter(pk=identity.pk).update(last_used_at=timezone.now())
    # As _finish_login: the same backend, so the same session set-up, audit
    # event and two-step rules.
    login(request, user, backend=BACKEND)
    return HttpResponseRedirect(_safe_next(request))
