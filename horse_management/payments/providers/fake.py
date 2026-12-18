"""A provider with no network: for the tests, and to show the pages on a
demo yard (``PAYMENTS_PROVIDER=fake``).

Its hosted page is the app's own return page, so a demo runs end to end
with no Stripe account. Its webhooks are plain JSON signed with
``STRIPE_WEBHOOK_SECRET`` (or "fake"), in the same shape as Stripe's.
"""

import hashlib
import hmac
import json
import secrets

from django.conf import settings

from .base import AccountStatus, BadEvent, CheckoutSession, Provider
from .stripe import StripeProvider


def _secret():
    return (settings.STRIPE_WEBHOOK_SECRET or 'fake').encode()


def sign(body):
    """The signature header that ``FakeProvider.parse_event`` takes."""
    if isinstance(body, str):
        body = body.encode()
    return hmac.new(_secret(), body, hashlib.sha256).hexdigest()


class FakeProvider(Provider):
    name = 'fake'

    # What the tests can read and change.
    accounts = {}
    checkouts = []
    expired = []
    fail_next = False

    @classmethod
    def reset(cls):
        cls.accounts = {}
        cls.checkouts = []
        cls.expired = []
        cls.fail_next = False

    def _maybe_fail(self):
        from .base import ProviderError

        if FakeProvider.fail_next:
            FakeProvider.fail_next = False
            raise ProviderError()

    def create_account(self, *, display_name, email, country='gb', currency='gbp', metadata=None):
        self._maybe_fail()
        account_id = f'acct_fake_{secrets.token_hex(6)}'
        FakeProvider.accounts[account_id] = {'active': False, 'name': display_name}
        return account_id

    def onboarding_url(self, account_id, *, return_url, refresh_url):
        self._maybe_fail()
        # Onboarding at the fake provider: done when the yard comes back.
        FakeProvider.accounts.setdefault(account_id, {})['active'] = True
        return return_url

    def dashboard_url(self, account_id, *, refresh_url):
        return refresh_url

    def account_status(self, account_id):
        self._maybe_fail()
        # An account this process did not make (a demo yard, after a
        # restart) is active: the fake provider keeps nothing on disk.
        active = FakeProvider.accounts.get(account_id, {}).get('active', True)
        return AccountStatus(
            can_take_payments=active, requirements=[] if active else ['Business details'],
            details_submitted=active,
        )

    def create_checkout(self, account_id, request):
        self._maybe_fail()
        # The same key gives the same page, as at Stripe.
        for checkout in FakeProvider.checkouts:
            if checkout['idempotency_key'] == request.idempotency_key:
                return CheckoutSession(session_id=checkout['session_id'], url=checkout['url'])
        session_id = f'cs_fake_{secrets.token_hex(8)}'
        url = request.success_url.replace('{CHECKOUT_SESSION_ID}', session_id)
        FakeProvider.checkouts.append({
            'session_id': session_id, 'url': url, 'account_id': account_id,
            'idempotency_key': request.idempotency_key, 'request': request,
        })
        return CheckoutSession(session_id=session_id, url=url)

    def expire_checkout(self, account_id, session_id):
        FakeProvider.expired.append(session_id)

    def parse_event(self, body, headers):
        signature = headers.get('Stripe-Signature') or headers.get('HTTP_STRIPE_SIGNATURE') or ''
        raw = body if isinstance(body, bytes) else body.encode()
        if not hmac.compare_digest(signature, sign(raw)):
            raise BadEvent('The signature does not match.')
        try:
            data = json.loads(raw)
        except ValueError as error:
            raise BadEvent('The body is not JSON.') from error
        return StripeProvider.event_from_dict(data)
