"""The last check before an email goes out (settings: EMAIL_BACKEND).

Every email of the app goes through ``EmailBackend`` below. It takes off
the addresses that must not get the email, then sends with the real
backend: OUTBOUND_EMAIL_BACKEND, which is the EMAIL_BACKEND variable.

An address is taken off:

1. On staging (core/staging.py), when it is not in STAGING_EMAIL_ALLOWED.
2. When its domain is kept for tests and examples (example.com, *.test,
   *.invalid and the others in ``TEST_DOMAINS``), unless
   EMAIL_TO_TEST_DOMAINS is True. No email to such a domain arrives. It
   only makes bounces, and bounces count against the sender.
3. In a demo yard (``Organisation.is_demo``: the Sample Yard), when it is
   not the sign-in of one of the yard's own people, or
   PLATFORM_SUPPORT_EMAIL. Apple's reviewer uses a demo yard on the live
   platform (docs/MULTI_YARD_GO_LIVE.md, part 8). The made-up owners,
   vets and farriers must never get email, also when the reviewer types
   a real address.

The yard is the current one (organisations.context): the yard of the
request, or of the background task. An email with no address left is not
sent. The log says how many addresses were taken off, and why. It does
not give the addresses.
"""

import logging
from collections import Counter

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import get_connection
from django.core.mail.backends.base import BaseEmailBackend

from . import staging

logger = logging.getLogger(__name__)

THIS_BACKEND = f'{__name__}.EmailBackend'

# Domains kept for tests, examples and local names (RFC 2606, RFC 6761,
# RFC 6762), and every domain under them.
TEST_DOMAINS = (
    'example.com', 'example.net', 'example.org',
    'example', 'test', 'invalid', 'localhost', 'local',
)

REASON_STAGING = 'not in STAGING_EMAIL_ALLOWED'
REASON_TEST_DOMAIN = 'a test domain'
REASON_DEMO_YARD = 'not a person of the demo yard'


def real_backend():
    """The backend that sends: OUTBOUND_EMAIL_BACKEND, or EMAIL_BACKEND
    when the app does not go through this file (some tests)."""
    if settings.EMAIL_BACKEND == THIS_BACKEND:
        return getattr(settings, 'OUTBOUND_EMAIL_BACKEND', '')
    return settings.EMAIL_BACKEND


def is_test_address(value) -> bool:
    """True for an address at a domain kept for tests (``TEST_DOMAINS``)."""
    domain = staging.address_of(value).rpartition('@')[2].rstrip('.')
    return any(domain == test or domain.endswith('.' + test) for test in TEST_DOMAINS)


def demo_yard_addresses(organisation_id):
    """The addresses that the email of a demo yard may go to: the sign-ins
    of its people, and PLATFORM_SUPPORT_EMAIL. None when ``organisation_id``
    is not a demo yard, or is None."""
    if organisation_id is None:
        return None
    from organisations.models import Membership, Organisation

    if not Organisation.objects.filter(pk=organisation_id, is_demo=True).exists():
        return None
    emails = (
        Membership._base_manager.filter(organisation_id=organisation_id, user__is_active=True)
        .values_list('user__email', flat=True)
    )
    allowed = {staging.address_of(email) for email in emails if email}
    support = staging.address_of(getattr(settings, 'PLATFORM_SUPPORT_EMAIL', ''))
    if support:
        allowed.add(support)
    return allowed


def refusals():
    """The checks for now, in order: (reason, function that is True for an
    address to take off)."""
    from organisations.context import current_organisation_id

    checks = []
    if staging.on():
        checks.append((REASON_STAGING, lambda value: not staging.email_allowed(value)))
    if not getattr(settings, 'EMAIL_TO_TEST_DOMAINS', False):
        checks.append((REASON_TEST_DOMAIN, is_test_address))
    allowed = demo_yard_addresses(current_organisation_id())
    if allowed is not None:
        checks.append((REASON_DEMO_YARD, lambda value: staging.address_of(value) not in allowed))
    return checks


class EmailBackend(BaseEmailBackend):
    """Takes off the addresses that must not get an email (see above), then
    sends with the real backend."""

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently)
        backend = getattr(settings, 'OUTBOUND_EMAIL_BACKEND', '')
        if not backend or backend == THIS_BACKEND:
            raise ImproperlyConfigured(
                f'OUTBOUND_EMAIL_BACKEND must be the backend that sends, not "{backend}". '
                'Set the EMAIL_BACKEND variable to it, for example '
                'django.core.mail.backends.smtp.EmailBackend.'
            )
        self.real = get_connection(backend, fail_silently=fail_silently, **kwargs)

    def open(self):
        return self.real.open()

    def close(self):
        return self.real.close()

    def send_messages(self, email_messages):
        checks = refusals()
        keep = []
        for message in email_messages:
            taken_off = Counter()
            for field in ('to', 'cc', 'bcc'):
                kept = []
                for value in list(getattr(message, field) or []):
                    reason = next((reason for reason, refuse in checks if refuse(value)), None)
                    if reason is None:
                        kept.append(value)
                    else:
                        taken_off[reason] += 1
                setattr(message, field, kept)
            if taken_off:
                logger.info(
                    'Email "%s": %s address(es) taken off (%s).', message.subject,
                    sum(taken_off.values()),
                    ', '.join(f'{count} {reason}' for reason, count in taken_off.items()),
                )
            if not message.recipients():
                continue
            if staging.on() and not message.subject.startswith(staging.SUBJECT_MARK):
                message.subject = staging.SUBJECT_MARK + message.subject
            keep.append(message)
        if not keep:
            return 0
        return self.real.send_messages(keep)
