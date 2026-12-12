"""Tell Telegram where to send messages for the bot.

    python manage.py telegram_webhook set      # after the variables are set
    python manage.py telegram_webhook info
    python manage.py telegram_webhook delete

docs/MESSAGING_CAPTURE_PLAN.md has the full steps.
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse

from messaging import telegram


class Command(BaseCommand):
    help = 'Set, show or delete the Telegram webhook of the bot.'

    def add_arguments(self, parser):
        parser.add_argument('action', choices=['set', 'info', 'delete'])
        parser.add_argument('--base-url', default='', help='The address of the app, if SITE_URL is not set.')

    def handle(self, *args, action, base_url, **options):
        if not telegram.enabled():
            raise CommandError('Set TELEGRAM_BOT_TOKEN and TELEGRAM_WEBHOOK_SECRET first.')
        if action == 'info':
            info = telegram.call('getWebhookInfo')
            if info is None:
                raise CommandError('Telegram did not answer. Check TELEGRAM_BOT_TOKEN.')
            for key in ('url', 'pending_update_count', 'last_error_date', 'last_error_message'):
                self.stdout.write(f'{key}: {info.get(key, "")}')
            return
        if action == 'delete':
            if telegram.call('deleteWebhook') is None:
                raise CommandError('Telegram did not delete the webhook.')
            self.stdout.write(self.style.SUCCESS('The webhook is deleted. The bot gets no messages now.'))
            return
        base = (base_url or settings.SITE_URL or '').rstrip('/')
        if not base.startswith('https://'):
            raise CommandError('Give the address of the app: --base-url https://your-app-address')
        url = base + reverse('telegram_webhook')
        problem = telegram.set_webhook(url)
        if problem:
            raise CommandError(problem)
        self.stdout.write(self.style.SUCCESS(f'Telegram now sends messages to {url}'))
