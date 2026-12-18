"""The Stripe provider with no network: the requests it makes, and the
events it reads (payments/providers/stripe.py)."""

import hashlib
import hmac
import json
import time
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase, override_settings

from payments.providers import BadEvent, CheckoutRequest
from payments.providers.stripe import StripeProvider

SECRET = 'whsec_unit'


def stripe_header(payload, secret=SECRET, timestamp=None):
    """A Stripe-Signature header, made as Stripe makes it."""
    timestamp = int(timestamp or time.time())
    signed = f'{timestamp}.{payload}'.encode()
    return f't={timestamp},v1={hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()}'


@override_settings(STRIPE_SECRET_KEY='sk_test_unit', STRIPE_WEBHOOK_SECRET=SECRET, STRIPE_API_VERSION='')
class StripeProviderTests(SimpleTestCase):
    def stripe_client(self):
        client = mock.MagicMock()
        patcher = mock.patch('payments.providers.stripe._client', return_value=client)
        patcher.start()
        self.addCleanup(patcher.stop)
        return client

    def test_account_is_a_saas_merchant_with_stripe_fees_and_losses(self):
        client = self.stripe_client()
        client.v2.core.accounts.create.return_value = SimpleNamespace(id='acct_1')
        self.assertEqual(StripeProvider().create_account(display_name='Hill Farm', email='a@b.c'), 'acct_1')
        params = client.v2.core.accounts.create.call_args.args[0]
        self.assertEqual(params['dashboard'], 'full')
        self.assertEqual(params['defaults']['responsibilities'],
                         {'fees_collector': 'stripe', 'losses_collector': 'stripe'})
        self.assertTrue(params['configuration']['merchant']['capabilities']['card_payments']['requested'])
        self.assertNotIn('type', params)

    def test_capability_status_from_the_v2_path(self):
        client = self.stripe_client()
        client.v2.core.accounts.retrieve.return_value = {
            'configuration': {'merchant': {'capabilities': {'card_payments': {'status': 'active'}}}},
            'requirements': {'entries': []},
        }
        status = StripeProvider().account_status('acct_1')
        self.assertTrue(status.can_take_payments)
        client.v2.core.accounts.retrieve.return_value = {
            'configuration': {'merchant': {'capabilities': {'card_payments': {'status': 'pending'}}}},
            'requirements': {'entries': [{'description': 'Bank account'}]},
        }
        status = StripeProvider().account_status('acct_1')
        self.assertFalse(status.can_take_payments)
        self.assertEqual(status.requirements, ['Bank account'])

    def test_checkout_is_a_direct_charge_with_the_fee(self):
        client = self.stripe_client()
        client.v1.checkout.sessions.create.return_value = SimpleNamespace(id='cs_1', url='https://checkout.stripe.com/x')
        session = StripeProvider().create_checkout('acct_1', CheckoutRequest(
            amount_pence=12600, platform_fee_pence=63, currency='gbp', description='Invoice INV00001',
            payer_email='a@b.c', success_url='https://x/done', cancel_url='https://x/', idempotency_key='k1',
            metadata={'attempt': '7'}, statement_suffix='INV00001',
        ))
        self.assertEqual(session.session_id, 'cs_1')
        params, options = client.v1.checkout.sessions.create.call_args.args
        self.assertEqual(options, {'stripe_account': 'acct_1', 'idempotency_key': 'k1'})
        self.assertEqual(params['payment_intent_data']['application_fee_amount'], 63)
        self.assertEqual(params['line_items'][0]['price_data']['unit_amount'], 12600)
        self.assertEqual(params['mode'], 'payment')
        self.assertNotIn('payment_method_types', params)

    def test_signed_event_is_read(self):
        payload = json.dumps({
            'id': 'evt_1', 'type': 'checkout.session.completed', 'account': 'acct_1',
            'data': {'object': {'id': 'cs_1', 'payment_status': 'unpaid', 'payment_intent': 'pi_1',
                                'amount_total': 500, 'currency': 'gbp', 'metadata': {'attempt': '3'}}},
        })
        event = StripeProvider().parse_event(payload.encode(), {'Stripe-Signature': stripe_header(payload)})
        self.assertEqual(event.account_id, 'acct_1')
        self.assertEqual(event.payment.outcome, 'processing')
        self.assertEqual(event.payment.metadata, {'attempt': '3'})

    def test_bad_old_or_missing_signature_is_refused(self):
        payload = json.dumps({'id': 'evt_1', 'type': 'account.updated', 'data': {'object': {}}})
        for header in ('', stripe_header(payload, secret='whsec_other'),
                       stripe_header(payload, timestamp=time.time() - 3600)):
            with self.assertRaises(BadEvent):
                StripeProvider().parse_event(payload.encode(), {'Stripe-Signature': header})

    @override_settings(STRIPE_WEBHOOK_SECRET='')
    def test_no_secret_refuses_everything(self):
        payload = '{}'
        with self.assertRaises(BadEvent):
            StripeProvider().parse_event(payload.encode(), {'Stripe-Signature': stripe_header(payload)})
