"""Telegram, for messaging capture (docs/MESSAGING_CAPTURE_PLAN.md).

A thin layer: it reads an update from the Telegram Bot API, calls
messaging/capture.py, and sends the reply. The rules are in capture.py.

The bot token is part of each Bot API URL. So no URL is logged here, and an
error from ``requests`` is logged by its class name only (its text holds
the URL).
"""

import logging
import posixpath

import requests
from django.conf import settings

from core.ratelimit import allow
from organisations.context import organisation_context
from organisations.models import is_open_yard

from . import capture
from .models import Platform

logger = logging.getLogger(__name__)

API = 'https://api.telegram.org'
TIMEOUT = 10
DOWNLOAD_TIMEOUT = 30
# The Bot API gives a bot no file larger than 20 MB. EquiTab makes a large
# photo smaller before it checks the size (core.photos.check_upload).
MAX_FILE_BYTES = 20 * 1024 * 1024
# Messages in one minute from one account. More are ignored.
MESSAGES_A_MINUTE = 40

UNSUPPORTED = 'Send a photo, a text or a document (PDF, Word). EquiTab cannot take a voice note or a video yet.'
GROUP = 'Send me a direct message. I do not work in a group yet.'


def enabled():
    return bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_WEBHOOK_SECRET)


def bot_link(code=''):
    """The link that opens the bot, with a link code if given."""
    url = f'https://t.me/{settings.TELEGRAM_BOT_USERNAME}'
    return f'{url}?start={code}' if code else url


def call(method, payload=None):
    """One Bot API call. Returns its ``result``, or None if it failed."""
    try:
        response = requests.post(
            f'{API}/bot{settings.TELEGRAM_BOT_TOKEN}/{method}', json=payload or {}, timeout=TIMEOUT,
        )
        body = response.json()
    except (requests.RequestException, ValueError) as error:
        logger.warning('Telegram %s failed: %s', method, type(error).__name__)
        return None
    if not isinstance(body, dict) or not body.get('ok'):
        description = body.get('description', '') if isinstance(body, dict) else ''
        logger.warning('Telegram %s was refused: %s', method, str(description)[:200])
        return None
    return body.get('result')


def webhook_state(url):
    """What Telegram has for the bot: ``(connected, problem)``.

    ``connected`` is None when Telegram did not answer. ``problem`` is the
    last error Telegram had when it sent a message to the app, or ''.
    """
    info = call('getWebhookInfo')
    if info is None:
        return None, ''
    return info.get('url') == url, str(info.get('last_error_message') or '')[:200]


def set_webhook(url):
    """Tell Telegram to send the bot's messages to ``url``.

    Returns '' when it is done, or what is wrong, in words for a person.
    """
    if not url.startswith('https://'):
        return 'The address of the app must start with https://.'
    me = call('getMe')
    if me is None:
        return 'Telegram refused the token. Check TELEGRAM_BOT_TOKEN.'
    if str(me.get('username', '')).lower() != settings.TELEGRAM_BOT_USERNAME.lower():
        return f'TELEGRAM_BOT_USERNAME must be {me.get("username")} (the bot of this token).'
    done = call('setWebhook', {
        'url': url,
        'secret_token': settings.TELEGRAM_WEBHOOK_SECRET,
        'allowed_updates': ['message', 'callback_query'],
        # Messages that waited while there was no webhook are old news.
        'drop_pending_updates': True,
    })
    if done is None:
        return 'Telegram did not accept the address. Check TELEGRAM_WEBHOOK_SECRET: letters, digits, - and _ only.'
    call('setMyCommands', {'commands': [
        {'command': 'help', 'description': 'What you can send'},
        {'command': 'cancel', 'description': 'Stop a record that is not saved'},
        {'command': 'stop', 'description': 'Remove the link to EquiTab'},
    ]})
    return ''


def fetch_file(file_id):
    """The bytes and name of a file a person sent. For ``capture.press``."""
    info = call('getFile', {'file_id': file_id})
    if not info or not info.get('file_path'):
        raise capture.FetchError('EquiTab could not get the photo from Telegram.')
    if (info.get('file_size') or 0) > MAX_FILE_BYTES:
        raise capture.FetchError('This file is too large.')
    path = info['file_path']
    try:
        response = requests.get(
            f'{API}/file/bot{settings.TELEGRAM_BOT_TOKEN}/{path}', timeout=DOWNLOAD_TIMEOUT, stream=True,
        )
        response.raise_for_status()
        chunks, size = [], 0
        for chunk in response.iter_content(64 * 1024):
            size += len(chunk)
            if size > MAX_FILE_BYTES:
                raise capture.FetchError('This file is too large.')
            chunks.append(chunk)
    except requests.RequestException as error:
        logger.warning('Telegram file download failed: %s', type(error).__name__)
        raise capture.FetchError('EquiTab could not get the photo from Telegram.') from None
    return b''.join(chunks), posixpath.basename(path) or 'photo.jpg'


def _markup(reply):
    if not reply.buttons:
        return {'inline_keyboard': []}
    return {'inline_keyboard': [
        [_button(label, data) for label, data in row] for row in reply.buttons
    ]}


def _button(label, data):
    # A button with an address opens the address. Any other button comes
    # back to the app (capture.press).
    if data.startswith('https://'):
        return {'text': label[:60], 'url': data}
    return {'text': label[:60], 'callback_data': data}


def send(chat_id, reply):
    if reply is None:
        return None
    return call('sendMessage', {'chat_id': chat_id, 'text': reply.text, 'reply_markup': _markup(reply)})


def _name(sender):
    name = ' '.join(part for part in (sender.get('first_name'), sender.get('last_name')) if part)
    username = sender.get('username')
    if username:
        name = f'{name} (@{username})' if name else f'@{username}'
    return name


def handle_update(update, request=None):
    """Do what one update from Telegram asks for. ``request``: the request
    of the webhook, so that a record says who made it (``_acting``)."""
    if not isinstance(update, dict):
        return
    if isinstance(update.get('callback_query'), dict):
        _on_button(update['callback_query'], request)
    elif isinstance(update.get('message'), dict):
        _on_message(update['message'], request)
    # An edited message, a channel post and the rest: nothing to do.


def _acting(request, link):
    """The linked person is the one who acts in this request. The history
    of a record then has their name, and a notification of the change
    does not go to them (notifications.centre reads the request's user).
    The request has no session, so this signs nobody in."""
    if request is not None:
        request.user = link.user


def _on_message(message, request=None):
    chat = message.get('chat') or {}
    sender = message.get('from') or {}
    chat_id, sender_id = chat.get('id'), sender.get('id')
    if chat_id is None or sender_id is None or sender.get('is_bot'):
        return
    text = (message.get('text') or '').strip()
    if chat.get('type') != 'private':
        # In a group the link is never used: a group shows the reply, with
        # the names of horses, to each member.
        if text.startswith('/'):
            send(chat_id, capture.Reply(GROUP))
        return
    if not allow('messaging-in', f'telegram:{sender_id}', limit=MESSAGES_A_MINUTE, window_seconds=60):
        return

    command, _, argument = text.partition(' ')
    command = command.split('@')[0].lower()
    if command == '/start' and argument.strip():
        send(chat_id, capture.link_account(Platform.TELEGRAM, sender_id, _name(sender), argument.strip()))
        return

    link = capture.find_link(Platform.TELEGRAM, sender_id)
    if link is None:
        send(chat_id, capture.Reply(capture.NOT_LINKED))
        return
    # A paused yard saves nothing; /stop still removes the link.
    if command != '/stop' and not is_open_yard(link.organisation_id):
        send(chat_id, capture.Reply(capture.PAUSED))
        return
    with organisation_context(link.organisation_id):
        _acting(request, link)
        send(chat_id, _linked_message(link, message, command, text))


def _linked_message(link, message, command, text):
    if command in ('/start', '/help'):
        return capture.Reply(capture.HELP)
    if command == '/stop':
        return capture.unlink(link)
    if command == '/cancel':
        count = capture.cancel_open(link)
        return capture.Reply('Cancelled. Nothing is saved.' if count else 'There is nothing to cancel.')
    if text.startswith('/'):
        return capture.Reply(f'{capture.HELP}\n\n/cancel stops a thing that is not saved. /stop removes the link to EquiTab.')
    ref = f"{(message.get('chat') or {}).get('id')}:{message.get('message_id')}"
    photos = message.get('photo')
    if isinstance(photos, list) and photos and isinstance(photos[-1], dict):
        # The sizes of one photo, smallest first.
        return capture.new_photo(link, str(photos[-1].get('file_id', '')), message.get('caption'), ref)
    document = message.get('document')
    if isinstance(document, dict) and str(document.get('mime_type', '')).startswith('image/'):
        # A photo sent "as a file" (an iPhone HEIC, for example).
        return capture.new_photo(link, str(document.get('file_id', '')), message.get('caption'), ref)
    if isinstance(document, dict) and document.get('file_id'):
        # A PDF or a Word file: the Documents of a horse.
        return capture.new_document(
            link, str(document['file_id']), str(document.get('file_name') or ''), message.get('caption'), ref)
    if text:
        return capture.new_text(link, text, ref)
    return capture.Reply(UNSUPPORTED)


def _on_button(query, request=None):
    sender = query.get('from') or {}
    message = query.get('message') or {}
    chat_id = (message.get('chat') or {}).get('id')
    query_id, sender_id = query.get('id'), sender.get('id')
    if sender_id is None or query_id is None:
        return
    link = capture.find_link(Platform.TELEGRAM, sender_id)
    # The private chat only: its id is the id of the person.
    if link is None or chat_id != sender_id or not is_open_yard(link.organisation_id):
        if link is None:
            text = capture.NOT_LINKED
        elif chat_id != sender_id:
            text = capture.GONE
        else:
            text = capture.PAUSED
        call('answerCallbackQuery', {'callback_query_id': query_id, 'text': text[:200]})
        return
    with organisation_context(link.organisation_id):
        _acting(request, link)
        reply = capture.press(link, query.get('data'), fetch_file)
    if reply.notice:
        call('answerCallbackQuery', {'callback_query_id': query_id, 'text': reply.text[:200], 'show_alert': True})
        return
    # Stops the "loading" mark on the button.
    call('answerCallbackQuery', {'callback_query_id': query_id})
    if reply.replace and message.get('message_id') is not None:
        done = call('editMessageText', {
            'chat_id': chat_id, 'message_id': message['message_id'],
            'text': reply.text, 'reply_markup': _markup(reply),
        })
        if done is not None:
            return
    send(chat_id, reply)
