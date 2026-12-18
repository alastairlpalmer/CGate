"""Notifications of the app, sent to a person's Telegram chat.

Telegram is one more place for the "On your phone" notifications
(notifications/push.py): the same topics, the same quiet hours, the same
hour for the day's summary. A person turns it on, on the Telegram page of
their account (``ChatLink.notify``). So there is one set of choices, in
the Notifications tab of the profile, and no second set for Telegram.

A message has a title, a line of text and an "Open in EquiTab" button. It
goes to the private chat of the person only. Telegram can read it (a
phone push is encrypted to the device; a Telegram bot message is not).
"""

import logging

from .models import ChatLink, Platform

logger = logging.getLogger(__name__)


def enabled():
    from . import telegram

    return telegram.enabled()


def _link(user):
    # The base manager: a task has the user, and the link names its yard.
    return ChatLink._base_manager.filter(user=user, platform=Platform.TELEGRAM, notify=True).first()


def wants(user):
    """Did this person ask for their notifications in Telegram?"""
    return enabled() and _link(user) is not None


def user_ids():
    """The ids of the people who asked for notifications in Telegram."""
    if not enabled():
        return []
    return list(
        ChatLink._base_manager.filter(platform=Platform.TELEGRAM, notify=True).values_list('user_id', flat=True))


def send_to_user(user, payload):
    """Send ``{'title', 'body', 'url'}`` to the person's chat. True when
    Telegram took it. Never raises."""
    from core.staging import may_contact
    from notifications.mail import absolute_url

    from . import telegram
    from .capture import Reply

    # A staging copy reaches the testers only (core/staging.py).
    if not enabled() or not may_contact(user):
        return False
    link = _link(user)
    if link is None:
        return False
    try:
        text = str(payload.get('title') or 'EquiTab')[:200]
        body = str(payload.get('body') or '')[:500]
        if body:
            text = f'{text}\n{body}'
        address = absolute_url(str(payload.get('url') or '/')) or ''
        buttons = [[('Open in EquiTab', address)]] if address.startswith('https://') else []
        return telegram.send(link.external_id, Reply(text, buttons)) is not None
    except Exception:
        logger.exception('Could not send a notification to Telegram for user %s', user.pk)
        return False
