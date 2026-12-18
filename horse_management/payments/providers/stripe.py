"""Stripe Connect for a SaaS platform (docs/payments/PAYMENT_PORTAL_PLAN.md).

- Each yard has a connected account, made with the Accounts v2 API, with
  the merchant configuration, ``dashboard: full``, and Stripe as the fee
  and loss collector. The yard is the merchant of record.
- A payment is a **direct charge**: a Checkout Session made on the yard's
  account (the ``Stripe-Account`` header), with ``application_fee_amount``
  for the platform.
- Payment methods are not named here. The yard turns them on in its
  Stripe Dashboard (cards, Apple Pay, Google Pay, Bacs Direct Debit, Pay
  by Bank), and Checkout shows the ones that fit the payer.
- Webhooks come to one Connect endpoint. The signature is checked with
  the endpoint's secret before anything is read.
"""

import json
import logging

from django.conf import settings

from .base import (
    AccountStatus, BadEvent, CheckoutSession, Event, PaymentResult, Provider, ProviderError,
)

logger = logging.getLogger('payments.stripe')

# Checkout events that carry a payment, and what each one means.
CHECKOUT_EVENTS = {
    'checkout.session.completed': None,  # paid now, or a bank payment on its way
    'checkout.session.async_payment_succeeded': 'paid',
    'checkout.session.async_payment_failed': 'failed',
    'checkout.session.expired': 'expired',
}
ACCOUNT_EVENTS = (
    'account.updated',
    'account.application.deauthorized',
)


def _client():
    import stripe

    key = settings.STRIPE_SECRET_KEY
    if not key:
        raise ProviderError('Online payments are not set up on this server yet.')
    kwargs = {'max_network_retries': 2}
    if settings.STRIPE_API_VERSION:
        kwargs['stripe_version'] = settings.STRIPE_API_VERSION
    return stripe.StripeClient(key, **kwargs)


def _call(what, fn, *args, **kwargs):
    """Run one Stripe call. A Stripe error becomes a ``ProviderError``."""
    import stripe

    try:
        return fn(*args, **kwargs)
    except stripe.StripeError as error:
        logger.warning('Stripe refused %s: %s', what, getattr(error, 'user_message', None) or error)
        raise ProviderError() from error


def _get(obj, *path, default=None):
    """``obj.a.b.c``, for a Stripe object or a dict, or ``default``."""
    for name in path:
        if obj is None:
            return default
        if isinstance(obj, dict):
            obj = obj.get(name)
        else:
            obj = getattr(obj, name, None)
    return default if obj is None else obj


class StripeProvider(Provider):
    name = 'stripe'

    # ── Accounts (v2) ────────────────────────────────────────────────

    def create_account(self, *, display_name, email, country='gb', currency='gbp', metadata=None):
        params = {
            'display_name': display_name[:100],
            'dashboard': 'full',
            'identity': {'country': country},
            'configuration': {
                'merchant': {
                    'capabilities': {'card_payments': {'requested': True}},
                },
            },
            'defaults': {
                'currency': currency,
                'locales': ['en-GB'],
                'responsibilities': {'fees_collector': 'stripe', 'losses_collector': 'stripe'},
            },
            'include': ['configuration.merchant', 'requirements'],
            'metadata': {k: str(v) for k, v in (metadata or {}).items()},
        }
        if email:
            params['contact_email'] = email
        account = _call('create account', _client().v2.core.accounts.create, params)
        return account.id

    def onboarding_url(self, account_id, *, return_url, refresh_url):
        link = _call('account link', _client().v2.core.account_links.create, {
            'account': account_id,
            'use_case': {
                'type': 'account_onboarding',
                'account_onboarding': {
                    'return_url': return_url,
                    'refresh_url': refresh_url,
                },
            },
        })
        return link.url

    def dashboard_url(self, account_id, *, refresh_url):
        # A "full" dashboard account signs in to Stripe's own dashboard.
        return 'https://dashboard.stripe.com/'

    def account_status(self, account_id):
        account = _call('read account', _client().v2.core.accounts.retrieve, account_id, {
            'include': ['configuration.merchant', 'requirements'],
        })
        status = _get(account, 'configuration', 'merchant', 'capabilities', 'card_payments', 'status')
        entries = _get(account, 'requirements', 'entries', default=[]) or []
        requirements = []
        for entry in list(entries)[:10]:
            text = _get(entry, 'description') or _get(entry, 'awaiting_action_from')
            if text:
                requirements.append(str(text))
        return AccountStatus(
            can_take_payments=status == 'active',
            requirements=requirements,
            details_submitted=status in ('active', 'restricted'),
        )

    # ── Checkout (v1, on the connected account) ─────────────────────

    def create_checkout(self, account_id, request):
        payment_intent_data = {
            'application_fee_amount': request.platform_fee_pence,
            'description': request.description,
            'metadata': request.metadata,
        }
        if request.statement_suffix:
            payment_intent_data['statement_descriptor_suffix'] = request.statement_suffix[:22]
        params = {
            'mode': 'payment',
            'line_items': [{
                'quantity': 1,
                'price_data': {
                    'currency': request.currency,
                    'unit_amount': request.amount_pence,
                    'product_data': {'name': request.description},
                },
            }],
            'payment_intent_data': payment_intent_data,
            'metadata': request.metadata,
            'client_reference_id': str(request.metadata.get('attempt', '')),
            'success_url': request.success_url,
            'cancel_url': request.cancel_url,
        }
        if request.payer_email:
            params['customer_email'] = request.payer_email
        session = _call('create checkout', _client().v1.checkout.sessions.create, params, {
            'stripe_account': account_id,
            'idempotency_key': request.idempotency_key,
        })
        return CheckoutSession(session_id=session.id, url=session.url)

    def expire_checkout(self, account_id, session_id):
        import stripe

        try:
            _client().v1.checkout.sessions.expire(session_id, options={'stripe_account': account_id})
        except stripe.InvalidRequestError:
            # Paid, or closed already: nothing to do.
            pass
        except stripe.StripeError as error:
            logger.warning('Stripe refused expire checkout: %s', error)
            raise ProviderError() from error

    # ── Webhooks ─────────────────────────────────────────────────────

    def parse_event(self, body, headers):
        import stripe

        secret = settings.STRIPE_WEBHOOK_SECRET
        signature = headers.get('Stripe-Signature') or headers.get('HTTP_STRIPE_SIGNATURE')
        if not secret or not signature:
            raise BadEvent('No signature, or no secret on this server.')
        payload = body.decode('utf-8') if isinstance(body, bytes) else body
        try:
            stripe.WebhookSignature.verify_header(payload, signature, secret, 300)
        except stripe.SignatureVerificationError as error:
            raise BadEvent('The signature does not match.') from error
        try:
            data = json.loads(payload)
        except ValueError as error:
            raise BadEvent('The body is not JSON.') from error
        return self.event_from_dict(data)

    @staticmethod
    def event_from_dict(data):
        """An ``Event`` from a Stripe event that was checked."""
        if not isinstance(data, dict) or not data.get('id') or not data.get('type'):
            raise BadEvent('Not a Stripe event.')
        kind = data['type']
        obj = _get(data, 'data', 'object', default={})
        if not isinstance(obj, dict):
            raise BadEvent('The event has no object.')
        account_id = data.get('account') or ''
        summary = {'object_id': obj.get('id', '')}
        payment = None
        if kind in CHECKOUT_EVENTS:
            outcome = CHECKOUT_EVENTS[kind]
            if outcome is None:
                outcome = 'paid' if obj.get('payment_status') in ('paid', 'no_payment_required') else 'processing'
            payment_intent = obj.get('payment_intent') or ''
            if isinstance(payment_intent, dict):
                payment_intent = payment_intent.get('id', '')
            metadata = obj.get('metadata') or {}
            payment = PaymentResult(
                session_id=obj.get('id', ''),
                payment_id=payment_intent,
                amount_pence=int(obj.get('amount_total') or 0),
                currency=(obj.get('currency') or 'gbp').lower(),
                metadata={str(k): str(v) for k, v in metadata.items()} if isinstance(metadata, dict) else {},
                outcome=outcome,
                failure_reason='The bank did not take the payment.' if outcome == 'failed' else '',
            )
            summary.update({
                'payment_status': obj.get('payment_status', ''),
                'amount_total': obj.get('amount_total'),
                'currency': obj.get('currency', ''),
                'payment_intent': payment_intent,
                'metadata': payment.metadata,
            })
        return Event(
            event_id=data['id'],
            event_type=kind,
            account_id=account_id,
            payment=payment,
            account_changed=kind in ACCOUNT_EVENTS,
            summary=summary,
        )
