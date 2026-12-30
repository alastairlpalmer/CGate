"""Sentry error monitoring.

Before this, an unhandled 500 in production went to the host's console log
and nowhere else. Nobody watches a console log, so errors were found by
someone reporting that a page did not work — if they reported it at all.

Off unless SENTRY_DSN is set, so local runs and the test suite send
nothing anywhere.

Privacy is the reason this file is longer than the four lines the Sentry
quickstart shows. The app holds owner names, email addresses, postal
addresses and invoice figures, all personal data under UK GDPR. An error
report that carries a request body or a full local-variable dump would
copy that personal data to a third party, and the yard has no record of it
going. So:

* ``DATA_COLLECTION`` turns off each kind of data that sentry-sdk 3
  collects by itself. Its defaults collect more than version 2 did: the
  signed-in user and their IP address, cookies, request bodies, query
  strings, local variables, database query values and task arguments.
  Each one is off here. Headers are an allow-list, because the IP
  address is also in ``X-Forwarded-For`` and ``X-Real-Ip``, which the
  version 3 deny-list does not remove.
* ``max_request_body_size='never'`` stays as a second stop for bodies.
* ``_scrub`` removes this app's own secrets from anything that is sent,
  because a traceback frame can hold settings values as local variables.
* Query strings are stripped. The search box puts owner and horse names
  into ``?q=``, the same reason the PostHog integration strips them.
* The key in the address of a private link (``PRIVATE_LINK``) is masked.
  The key is the only pass to such a page, so it is a secret.
"""

import logging
import re

logger = logging.getLogger(__name__)

# Values that must never leave this app. Matched case-insensitively against
# the *name* of a local variable, a header or an extra-context key. Sentry
# already scrubs a default list (password, secret, token, api_key and
# similar); these are the ones specific to this app or worth being explicit
# about, because a miss here leaks a live credential.
SENSITIVE_KEYS = frozenset({
    'secret_key',
    'field_encryption_keys',
    'database_url',
    'xero_client_secret',
    'xero_client_id',
    'email_host_password',
    'access_token',
    'refresh_token',
    'oauth_state',
    'celery_broker_url',
    'celery_result_backend',
    'posthog_api_key',
    'authorization',
    'cookie',
    'set-cookie',
    'csrfmiddlewaretoken',
})

MASK = '[Filtered]'

# The addresses that have a secret in the path: a payment link, an owner's
# page, a door tag, the farrier QR code, the links and events of emails, a
# password reset and an invitation. core/tests/test_monitoring.py fails when
# a new address with a ``<str:key>`` or ``<token>`` part is not here.
# "<" and "{" are left alone: they start a URL pattern, not a key.
PRIVATE_LINK = re.compile(
    r'(/(?:(?:pay|o|t)/(?=[\w-]{16})'
    r'|farrier/who/|email/unsubscribe/|email/events/postmark/'
    r'|accounts/(?:reset|invite)/[^/\s<{]+/))'
    r'[^/\s?#"\'<{]+'
)

# What sentry-sdk 3 may collect by itself (its ``data_collection`` option).
# A kind that is not named here is collected: the SDK defaults are on.
# Tested in core/tests/test_monitoring.py.
SAFE_HEADERS = [
    'user-agent',
    'accept',
    'accept-language',
    'content-type',
    'content-length',
    'host',
    'hx-request',
    'hx-target',
    'hx-trigger',
]

DATA_COLLECTION = {
    # The signed-in user (id, email, username) and the IP address.
    'user_info': False,
    'cookies': {'mode': 'off'},
    # Only these headers. Every other header is sent as '[Filtered]'.
    'http_headers': {'request': {'mode': 'allowlist', 'terms': SAFE_HEADERS}},
    # Request bodies hold form data: owner details, clinical notes.
    'http_bodies': [],
    # The search box puts owner and horse names into ?q=.
    'url_query_params': {'mode': 'off'},
    # Local variables hold model rows and connection strings.
    'stack_frame_variables': False,
    # The values in a database query, and a task's arguments.
    'database_query_data': False,
    'queues': False,
    # Not used by this app. Off, so a new integration sends nothing.
    'graphql': {'document': False, 'variables': False},
    'gen_ai': {'inputs': False, 'outputs': False},
    'mcp': {'inputs': False, 'outputs': False},
}


def _is_sensitive(key) -> bool:
    if not isinstance(key, str):
        return False
    lowered = key.lower()
    if lowered in SENSITIVE_KEYS:
        return True
    # Catch variants like 'xero_refresh_token' or 'db_password' that the
    # exact list above would miss.
    return any(
        marker in lowered
        for marker in ('password', 'secret', 'token', 'api_key', 'apikey')
    )


def _scrub(value, depth=0):
    """Replace sensitive values anywhere in a nested event structure.

    Depth-limited: a Sentry event is a plain dict tree, but a traceback
    frame's local variables can hold a self-referencing repr and this must
    never be the thing that breaks error reporting.
    """
    if depth > 12:
        return value
    if isinstance(value, dict):
        return {
            key: (MASK if _is_sensitive(key) else _scrub(item, depth + 1))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_scrub(item, depth + 1) for item in value]
    if isinstance(value, tuple):
        return tuple(_scrub(item, depth + 1) for item in value)
    if isinstance(value, str):
        return PRIVATE_LINK.sub(rf'\g<1>{MASK}', value)
    return value


def _strip_query_string(event):
    """Drop ``?...`` from the reported URL.

    The search box puts typed text — often an owner or horse name — into
    the query string.
    """
    request = event.get('request')
    if isinstance(request, dict):
        url = request.get('url')
        if isinstance(url, str) and '?' in url:
            request['url'] = url.split('?', 1)[0]
        request.pop('query_string', None)
    return event


def before_send(event, hint):
    """Last gate before an event leaves this process."""
    try:
        return _scrub(_strip_query_string(event))
    except Exception:
        # A bug in scrubbing must not send an unscrubbed event, and must
        # not crash the thread that raised the original error. Dropping the
        # event loses one report; sending it could leak a credential.
        logger.exception('Sentry before_send failed; dropping the event')
        return None


def before_send_span(span, hint):
    """The same rule for the timing of a request, when
    ``traces_sample_rate`` is on. Sentry cannot drop a span here, and sends
    it unchanged after an error, so an error gives an empty one."""
    try:
        return _scrub(span)
    except Exception:
        logger.exception('Sentry before_send_span failed; emptying the span')
        return {**span, 'name': MASK, 'attributes': {}}


def init(dsn, environment='production', release='', traces_sample_rate=0.0):
    """Start Sentry, or do nothing when no DSN is given.

    Values are passed in rather than read from ``django.conf.settings``.
    This is called from the bottom of settings.py, and reading
    ``django.conf.settings`` at that point would re-enter the settings
    module before it has finished loading.
    """
    if not dsn:
        return False

    import sentry_sdk
    from sentry_sdk.integrations.celery import CeleryIntegration
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        release=release or None,
        integrations=[
            DjangoIntegration(),
            # Without this, a failing reminder or invoice task fails
            # silently in the worker — which is where the automated work
            # happens and where nobody is watching.
            CeleryIntegration(),
            LoggingIntegration(
                # No copy of each log line in Sentry ("Sentry Logs", which
                # sentry-sdk 3 sends from INFO up): a line can hold personal
                # data, and it does not go through before_send.
                level=None,
                breadcrumb_level=logging.INFO,  # breadcrumbs from INFO up
                event_level=logging.ERROR,  # an event from ERROR up
            ),
        ],
        # No user, IP address, cookies, bodies, query strings or local
        # variables. See DATA_COLLECTION and the module docstring: this
        # app's data is personal data.
        data_collection=DATA_COLLECTION,
        max_request_body_size='never',
        traces_sample_rate=traces_sample_rate,
        before_send=before_send,
        # The timing of a request (sentry-sdk 3: a span) has its address too.
        before_send_span=before_send_span,
    )
    return True


def tag_yard(organisation_id, support=False):
    """Mark this request's or task's errors with its yard.

    Sentry tag ``organisation``: the yard's id, or ``none``. With support
    login on, also ``support_login: yes``. An id is not personal data; the
    yard's name is in the Django admin. Does nothing without Sentry.
    """
    try:
        import sentry_sdk
    except ImportError:  # pragma: no cover - sentry-sdk is a requirement
        return
    sentry_sdk.set_tag('organisation', str(organisation_id) if organisation_id else 'none')
    if support:
        sentry_sdk.set_tag('support_login', 'yes')
