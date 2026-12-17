"""Building and sending the app's emails.

Every email goes out as HTML with a plain-text version next to it. Spam
filters count an HTML-only message against the sender, and some people
read mail as text.

Reminder emails that people can choose not to receive also carry
``List-Unsubscribe`` headers (RFC 2369 and RFC 8058), so Gmail and Apple
Mail show their own one-click unsubscribe button.
"""

from __future__ import annotations

import html
import re

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.signing import BadSignature, Signer
from django.urls import reverse

# Returned by a send function that chose not to send (the owner turned the
# email off, or their address bounces). Truthy, so a task that claimed the
# reminder keeps the claim: the reminder is dealt with, not failed.
SKIPPED = 'skipped'

_BLOCK_END = re.compile(r'</(p|div|h[1-6]|li|tr|table|ul|ol)\s*>', re.I)
_BREAK = re.compile(r'<br\s*/?>', re.I)
_CELL_END = re.compile(r'</t[dh]\s*>', re.I)
_DROP = re.compile(r'<(style|script|head)[^>]*>.*?</\1\s*>', re.I | re.S)
_LINK = re.compile(r'<a\s[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a\s*>', re.I | re.S)
_TAG = re.compile(r'<[^>]+>')


def html_to_text(markup: str) -> str:
    """A readable plain-text version of one of our HTML emails."""
    text = _DROP.sub('', markup)
    text = _LINK.sub(lambda m: f'{m.group(2)} ({m.group(1)})' if m.group(1) not in m.group(2) else m.group(2), text)
    text = _BREAK.sub('\n', text)
    text = _CELL_END.sub('  ', text)
    text = _BLOCK_END.sub('\n\n', text)
    text = html.unescape(_TAG.sub('', text))
    lines = [' '.join(line.split()) for line in text.splitlines()]
    text = '\n'.join(lines)
    return re.sub(r'\n{3,}', '\n\n', text).strip() + '\n'


class EmailNotSetUp(RuntimeError):
    """The server has no real mail backend, so nothing would be delivered."""


class _Message(EmailMultiAlternatives):
    """An app email that refuses to "send" when email is not set up.

    With the console backend on a live server, send() printed the email
    into the worker log and returned, so each reminder task counted it as
    sent and never tried again (pre-launch review). Raising makes every
    send function return False, and the tasks keep the reminder for the
    next run.
    """

    def send(self, fail_silently=False):
        if not email_is_set_up():
            raise EmailNotSetUp(EMAIL_NOT_SET_UP)
        return super().send(fail_silently=fail_silently)


def message(subject, html_body, to, *, unsubscribe_url=None, reply_to=None) -> EmailMultiAlternatives:
    """An email with HTML and plain-text parts, ready for attachments.

    ``reply_to``: the addresses a reply goes to (``yard_reply_to``). Every
    yard sends from the one DEFAULT_FROM_EMAIL, so without it an owner's
    answer to their yard's invoice goes to the platform's address.
    """
    msg = _Message(
        subject=subject,
        body=html_to_text(html_body),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=to,
        reply_to=reply_to or None,
    )
    msg.attach_alternative(html_body, 'text/html')
    if unsubscribe_url:
        msg.extra_headers['List-Unsubscribe'] = f'<{unsubscribe_url}>'
        msg.extra_headers['List-Unsubscribe-Post'] = 'List-Unsubscribe=One-Click'
    return msg


def yard_reply_to(business) -> list[str]:
    """``[the yard's email]`` from its Business Settings, or [] if it has none."""
    address = (getattr(business, 'email', '') or '').strip()
    return [address] if address else []


# Backends that "send" without delivering anything. Fine on a developer's
# machine; on a live server they mean nobody gets the email.
NON_DELIVERING_BACKENDS = frozenset({
    'django.core.mail.backends.console.EmailBackend',
    'django.core.mail.backends.dummy.EmailBackend',
})
EMAIL_NOT_SET_UP = (
    'Email is not set up on this server, so nothing was sent. An administrator '
    'sets EMAIL_BACKEND and EMAIL_HOST (go-live checklist, step 5.2).'
)


def email_is_set_up() -> bool:
    """Whether an email sent now reaches someone (Dev board, "Send button on
    Invoices does not work"). On a live server the console backend printed
    the invoice into the logs and the invoice was marked sent. The backend
    that sends is behind core/outbound.py."""
    from core.outbound import real_backend

    return settings.DEBUG or real_backend() not in NON_DELIVERING_BACKENDS


def can_email(owner, address=None) -> bool:
    """``address`` (the owner's main email when not given) is set and not
    known to bounce. Billing mail passes ``owner.billing_email``; health
    reminders and updates pass ``owner.updates_address``."""
    if owner is None:
        return False
    if address is None:
        address = owner.email
    return bool(address) and not owner.address_bounced(address)


# ── Links ────────────────────────────────────────────────────────────────────

def absolute_url(path: str) -> str | None:
    """``path`` on the public site, or None when the site address is unknown.

    Emails are sent by scheduled tasks with no request to take the host
    from, so it comes from SITE_URL, or else the first real ALLOWED_HOSTS
    entry.
    """
    base = (settings.SITE_URL or '').rstrip('/')
    if not base:
        hosts = [h for h in settings.ALLOWED_HOSTS if h and '*' not in h and not h.startswith('.')
                 and h not in ('localhost', '127.0.0.1', 'healthcheck.railway.app')]
        if not hosts:
            return None
        base = f'https://{hosts[0]}'
    return base + path


_signer = Signer(salt='notifications.unsubscribe')


def unsubscribe_token(owner) -> str:
    return _signer.sign(str(owner.pk))


def owner_from_token(token: str):
    from core.models import Owner

    from organisations.context import all_organisations

    try:
        pk = _signer.unsign(token)
    except BadSignature:
        return None
    # At any yard: the link in an email opens with no one signed in.
    with all_organisations():
        return Owner.objects.filter(pk=pk).first()


def health_unsubscribe_url(owner) -> str | None:
    return absolute_url(reverse('email_unsubscribe', args=[unsubscribe_token(owner)]))
