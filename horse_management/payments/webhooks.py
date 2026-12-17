"""Events from the payment provider (docs/payments/PAYMENT_PORTAL_PLAN.md,
section 4, "Safety rules").

1. The provider checks the signature. A bad one is refused (400).
2. The event is kept once. An event that was applied is not applied again.
3. The yard comes from the event's connected account, never from the
   event's metadata. An account that no yard has is kept and left.
4. The event is applied in that yard only.

An error while it is applied gives 500, so the provider sends it again
later. Each step is safe to repeat.
"""

import logging

from django.db import IntegrityError, transaction
from django.utils import timezone

from organisations.context import all_organisations, organisation_context

from .models import PaymentAccount, WebhookEvent
from .providers import BadEvent, ProviderError, get_provider

logger = logging.getLogger('payments.webhooks')


def handle(provider_name, body, headers):
    """Check and apply one webhook. Returns the HTTP status for the provider."""
    provider = get_provider(provider_name)
    try:
        event = provider.parse_event(body, headers)
    except BadEvent as error:
        logger.warning('Refused a %s webhook: %s', provider_name, error)
        return 400

    with all_organisations():
        row, made = _keep(provider.name, event)
        if not made and row.processed_at is not None:
            return 200
        account = None
        if event.account_id:
            account = PaymentAccount.objects.filter(
                provider=provider.name, account_id=event.account_id).first()
    if account is None:
        _finish(row, error='No yard has this account.' if event.account_id else '')
        return 200

    WebhookEvent.objects.filter(pk=row.pk).update(organisation_id=account.organisation_id)
    try:
        with organisation_context(account.organisation_id):
            _apply(event, account)
    except ProviderError as error:
        _finish(row, error=error.message, done=False)
        return 500
    except Exception as error:  # noqa: BLE001 - kept, then the provider sends it again
        logger.exception('Could not apply %s %s', event.event_type, event.event_id)
        _finish(row, error=f'{type(error).__name__}: {error}'[:1000], done=False)
        return 500
    _finish(row)
    return 200


def _keep(provider_name, event):
    """The event's row, made if it is new. Returns (row, made)."""
    try:
        with transaction.atomic():
            row = WebhookEvent.objects.create(
                provider=provider_name, event_id=event.event_id, event_type=event.event_type,
                account_id=event.account_id, payload=event.summary,
            )
            return row, True
    except IntegrityError:
        return WebhookEvent.objects.get(provider=provider_name, event_id=event.event_id), False


def _finish(row, *, error='', done=True):
    with all_organisations():
        WebhookEvent.objects.filter(pk=row.pk).update(
            processed_at=timezone.now() if done else None, error=error,
        )


def _apply(event, account):
    from . import services

    if event.payment is not None:
        services.apply_payment_result(event.payment, account)
    if event.account_changed:
        services.refresh_account(account)
