"""Server-side analytics events.

Sign in and sign out are captured here rather than in the browser, so they are
recorded even when JavaScript is blocked, the tab is closed mid-redirect, or
the user signs in from the Django admin.

Receivers are connected in ``core.apps.CoreConfig.ready``. Every one of them
is a no-op when ``POSTHOG_API_KEY`` is unset.
"""

from __future__ import annotations

from django.contrib.auth import BACKEND_SESSION_KEY
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.dispatch import receiver

from core import analytics


def _source(request) -> str:
    """Where the sign-in came from, for splitting admin from app usage."""
    if request is None:
        return 'unknown'
    path = request.path or ''
    if path.startswith('/admin/'):
        return 'admin'
    return 'app'


@receiver(user_logged_in, dispatch_uid='core.session_started')
def on_user_logged_in_set_up_session(sender, request, user, **kwargs):
    # The absolute session lifetime counts from here
    # (core.middleware.AbsoluteSessionLifetimeMiddleware), and the session
    # learns whether this user has two-step sign-in (core.mfa).
    from core.middleware import mark_session_started
    mark_session_started(request)
    if request is not None and hasattr(request, 'session'):
        from core import mfa
        mfa.remember_enrolment(request, user)
        from core import user_photos
        user_photos.remember(request, user)


@receiver(user_logged_in, dispatch_uid='core.audit.user_logged_in')
def audit_signed_in(sender, request, user, **kwargs):
    from core import audit
    from core.models import AuditEvent
    # login() has put the backend's name in the session by now.
    session = getattr(request, 'session', None)
    backend = session.get(BACKEND_SESSION_KEY, '') if session is not None else ''
    audit.record(
        AuditEvent.Action.SIGNED_IN, request=request, actor=user, target=user,
        detail=(
            'Google' if backend.endswith('.GoogleBackend')
            else 'Apple' if backend.endswith('.AppleBackend')
            else 'QR code, name picked' if backend.endswith('.FarrierQRBackend')
            else ''
        ),
    )


@receiver(user_logged_out, dispatch_uid='core.audit.user_logged_out')
def audit_signed_out(sender, request, user, **kwargs):
    if user is None:
        return
    from core import audit
    from core.models import AuditEvent
    audit.record(AuditEvent.Action.SIGNED_OUT, request=request, actor=user, target=user)


@receiver(user_logged_in, dispatch_uid='core.analytics.user_logged_in')
def on_user_logged_in(sender, request, user, **kwargs):
    analytics.capture(user, 'user_signed_in', {'source': _source(request)})


@receiver(user_logged_out, dispatch_uid='core.analytics.user_logged_out')
def on_user_logged_out(sender, request, user, **kwargs):
    if user is None:
        return
    analytics.capture(user, 'user_signed_out', {'source': _source(request)})


@receiver(user_login_failed, dispatch_uid='core.analytics.user_login_failed')
def on_user_login_failed(sender, credentials=None, request=None, **kwargs):
    # ``credentials`` holds the attempted username and is never sent. Only the
    # count of failures is useful, and only as an anonymous event.
    analytics.capture(None, 'user_sign_in_failed', {'source': _source(request)})


# ── Business name cache ──────────────────────────────────────────────────────
# The sidebar shows the yard's name through the ``business_name`` template
# tag, which caches it. Clear the cache the moment Business Settings save.

from django.core.cache import cache  # noqa: E402
from django.db.models.signals import post_save  # noqa: E402

from core.models import BusinessSettings  # noqa: E402
from core.templatetags.ui_extras import business_name_cache_key  # noqa: E402


@receiver(post_save, sender=BusinessSettings)
def clear_business_name_cache(sender, instance, **kwargs):
    cache.delete(business_name_cache_key(instance.organisation_id))
