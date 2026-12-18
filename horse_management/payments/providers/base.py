"""What every payment provider gives (docs/payments/PAYMENT_PORTAL_PLAN.md,
section 3). The rest of the app knows only these names, so a second
provider is one new file in this folder.

Amounts are whole pence (``int``), as the providers take them. No float
ever holds money.
"""

from dataclasses import dataclass, field


class ProviderError(Exception):
    """The provider refused a request, or could not be reached.

    ``message`` is safe to show to the yard. The provider's own words go to
    the log, never to the page.
    """

    def __init__(self, message='The payment provider did not answer. Try again in a minute.'):
        super().__init__(message)
        self.message = message


class BadEvent(Exception):
    """A webhook that is not from the provider, or that the app cannot read."""


@dataclass(frozen=True)
class AccountStatus:
    """What the provider says of a yard's account now."""

    can_take_payments: bool
    # Details the provider still needs, in its own words.
    requirements: list = field(default_factory=list)
    # True once the yard has been through onboarding at least once.
    details_submitted: bool = False


@dataclass(frozen=True)
class CheckoutRequest:
    """One hosted payment page, for one invoice."""

    amount_pence: int
    platform_fee_pence: int
    currency: str
    # One line on the provider's page, for example "Invoice INV00042".
    description: str
    # The payer's address, so the provider sends them the receipt.
    payer_email: str
    success_url: str
    cancel_url: str
    # The same request sent twice gives one page.
    idempotency_key: str
    # Our own ids. The webhook brings them back.
    metadata: dict
    # On the payer's bank or card statement (at most 22 characters with the
    # account's prefix).
    statement_suffix: str = ''


@dataclass(frozen=True)
class CheckoutSession:
    session_id: str
    url: str


@dataclass(frozen=True)
class PaymentResult:
    """A payment that a webhook says has happened, or failed."""

    session_id: str
    # The provider's id of the payment itself (Stripe: pi_...). Empty if
    # the provider has none yet.
    payment_id: str
    amount_pence: int
    currency: str
    metadata: dict
    # 'paid', 'processing' (a bank payment that is on its way), 'failed' or 'expired'.
    outcome: str
    platform_fee_pence: int = 0
    failure_reason: str = ''


@dataclass(frozen=True)
class Event:
    """A webhook event, checked and read."""

    event_id: str
    event_type: str
    # The connected account that the event is for. Empty for the platform's own.
    account_id: str
    # A ``PaymentResult`` for a payment event, else None.
    payment: PaymentResult | None = None
    # True for an event that says the account changed.
    account_changed: bool = False
    # Ids and amounts, kept for support (WebhookEvent.payload).
    summary: dict = field(default_factory=dict)


class Provider:
    """The interface. Each method can raise ``ProviderError``."""

    name = ''

    def create_account(self, *, display_name, email, country='gb', currency='gbp', metadata=None):
        """Make the yard's connected account. Returns its id."""
        raise NotImplementedError

    def onboarding_url(self, account_id, *, return_url, refresh_url):
        """A link for the yard to give its details to the provider. Use once."""
        raise NotImplementedError

    def dashboard_url(self, account_id, *, refresh_url):
        """A link to the yard's own dashboard with the provider."""
        raise NotImplementedError

    def account_status(self, account_id):
        """An ``AccountStatus``."""
        raise NotImplementedError

    def create_checkout(self, account_id, request):
        """A ``CheckoutSession`` for a ``CheckoutRequest``."""
        raise NotImplementedError

    def expire_checkout(self, account_id, session_id):
        """Close a hosted page, so that it cannot be paid. Quiet if it is closed."""
        raise NotImplementedError

    def parse_event(self, body, headers):
        """An ``Event`` from a webhook. Raises ``BadEvent`` for a bad one."""
        raise NotImplementedError
