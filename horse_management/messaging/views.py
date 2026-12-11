"""The Telegram webhook, and the page where a person links their account."""

import hmac
import json
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import capture, telegram
from .models import LINK_CODE_MINUTES, ChatLink, LinkCode, Platform

logger = logging.getLogger(__name__)

SECRET_HEADER = 'X-Telegram-Bot-Api-Secret-Token'


@csrf_exempt  # Telegram posts here. The secret header is the check.
@require_POST
def telegram_webhook(request):
    if not telegram.enabled():
        raise Http404
    given = request.headers.get(SECRET_HEADER, '')
    # Bytes: compare_digest raises TypeError on non-ASCII text.
    if not hmac.compare_digest(given.encode(), settings.TELEGRAM_WEBHOOK_SECRET.encode()):
        return HttpResponseForbidden()
    try:
        update = json.loads(request.body)
    except ValueError:
        return HttpResponseBadRequest()
    try:
        telegram.handle_update(update)
    except Exception:
        # Always 200 after the secret check: on an error answer Telegram
        # sends the same update again and again, and holds back the next.
        logger.exception('A Telegram update failed.')
    return HttpResponse(status=200)


def _page(request, **extra):
    user = request.user
    context = {
        'link': ChatLink.objects.filter(user=user, platform=Platform.TELEGRAM).first(),
        'can_add_photo': capture.can_add_photo(user),
        'can_add_note': capture.can_add_note(user),
        'bot_username': settings.TELEGRAM_BOT_USERNAME,
        'code_minutes': LINK_CODE_MINUTES,
    }
    context.update(extra)
    return render(request, 'messaging/telegram.html', context)


@login_required
def telegram_account(request):
    """Link or unlink the person's Telegram account."""
    if not telegram.enabled():
        raise Http404
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'code':
            code = LinkCode.issue(request.user, Platform.TELEGRAM)
            # Shown one time, on this answer only. Not in a URL, so not in
            # the history of the browser or in a log.
            return _page(request, open_url=telegram.bot_link(code), start_command=f'/start {code}')
        if action == 'unlink':
            link = ChatLink.objects.filter(user=request.user, platform=Platform.TELEGRAM).first()
            if link is not None:
                capture.unlink(link, by_user=request.user)
                messages.success(request, 'Telegram is no longer linked to your account.')
            return redirect('telegram_account')
    return _page(request)
