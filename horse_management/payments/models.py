"""Online payments (docs/payments/PAYMENT_PORTAL_PLAN.md, section 3).

- ``PaymentAccount``: the yard's connected account with the provider
  (Stripe). One for each yard.
- ``PaymentLink``: the link that the yard sends for one invoice. It opens
  the payer page (``/pay/<key>/``) with no sign-in.
- ``CheckoutAttempt``: each press of Pay, and the provider's hosted page
  for it.
- ``WebhookEvent``: each event from the provider, kept once, so that a
  replay does nothing.

The money never comes to the platform: the payer pays the yard's own
connected account (a direct charge), and the platform's fee comes off it.
"""

import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone
from organisations.fields import organisation_key
from organisations.managers import OrgScopedManager
from organisations.yard_settings import OneRowForEachYard, one_row_for_each_organisation


class PaymentAccount(OneRowForEachYard, models.Model):
    """The yard's account with the payment provider: one for each yard."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class State(models.TextChoices):
        # No account yet: the yard has not pressed "Connect Stripe".
        NOT_STARTED = 'not_started', 'Not connected'
        # The account exists. The provider still needs details from the yard.
        ONBOARDING = 'onboarding', 'Setting up'
        # It can take payments.
        ACTIVE = 'active', 'Taking payments'
        # It could take payments before. Now the provider has stopped it
        # until the yard gives more details.
        RESTRICTED = 'restricted', 'Needs attention'

    provider = models.CharField(max_length=20, default='stripe')
    # The provider's id of the yard's account (Stripe: acct_...). Unique on
    # the whole platform: a webhook finds the yard from it.
    account_id = models.CharField(max_length=255, blank=True, default='')
    state = models.CharField(max_length=20, choices=State.choices, default=State.NOT_STARTED)
    # What the provider still needs, in its own words, for the settings page.
    requirements = models.JSONField(default=list, blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    # The payer page shows the names of the other owners of a shared horse
    # only when the yard says so (plan, section 2).
    show_co_owner_names = models.BooleanField(
        'Show co-owners by name on the payment page', default=False,
        help_text='Off: a part owner sees the shares of the other owners, but not their names.',
    )
    connected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            one_row_for_each_organisation('paymentaccount'),
            models.UniqueConstraint(
                fields=['provider', 'account_id'], condition=~Q(account_id=''),
                name='paymentaccount_account_unique',
            ),
        ]

    def __str__(self):
        return f'{self.get_provider_display()} account of yard {self.organisation_id}'

    def get_provider_display(self):
        return {'stripe': 'Stripe', 'fake': 'Test provider'}.get(self.provider, self.provider)

    @property
    def can_take_payments(self):
        return bool(self.account_id) and self.state == self.State.ACTIVE


def _new_key():
    # 32 random bytes: the link is the only pass to the page.
    return secrets.token_urlsafe(32)


def link_expiry():
    return timezone.now() + timedelta(days=settings.PAYMENTS_LINK_DAYS)


class PaymentLinkQuerySet(models.QuerySet):
    def open(self):
        return self.filter(revoked_at__isnull=True)

    def live(self):
        return self.open().filter(expires_at__gt=timezone.now())


class PaymentLink(models.Model):
    """The link for one invoice. It shows what the owner pays for, their
    share and what they owe, with a Pay button.

    The amount is never kept here: the page reads the invoice's balance
    each time, so a credit note or a cash payment after the email is
    correct on the page.
    """

    organisation = organisation_key()

    invoice = models.ForeignKey(
        'invoicing.Invoice', on_delete=models.CASCADE, related_name='payment_links',
    )
    key = models.CharField(max_length=64, unique=True, default=_new_key, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=link_expiry)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    first_opened_at = models.DateTimeField(null=True, blank=True)
    last_opened_at = models.DateTimeField(null=True, blank=True)

    objects = OrgScopedManager.from_queryset(PaymentLinkQuerySet)()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['invoice'], condition=Q(revoked_at__isnull=True),
                name='one_open_payment_link_per_invoice',
            ),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'Payment link for invoice {self.invoice_id}'

    @property
    def is_live(self):
        return self.revoked_at is None and self.expires_at > timezone.now()

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('payments:pay', args=[self.key])


class CheckoutAttempt(models.Model):
    """One press of Pay: the provider's hosted page, and what came of it."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class State(models.TextChoices):
        OPEN = 'open', 'Open'
        # A bank payment (Bacs) was started. The money comes in some days.
        PROCESSING = 'processing', 'Processing'
        PAID = 'paid', 'Paid'
        FAILED = 'failed', 'Failed'
        # Closed with no payment: it ran out, or a newer one replaced it.
        EXPIRED = 'expired', 'Expired'

    link = models.ForeignKey(PaymentLink, on_delete=models.PROTECT, related_name='attempts')
    invoice = models.ForeignKey('invoicing.Invoice', on_delete=models.PROTECT, related_name='checkout_attempts')
    provider = models.CharField(max_length=20)
    account_id = models.CharField(max_length=255)
    session_id = models.CharField(max_length=255, blank=True, default='')
    session_url = models.URLField(max_length=2000, blank=True, default='')
    # What the page asked for, in pence. The payment records what the
    # provider says it took.
    amount_pence = models.PositiveIntegerField()
    platform_fee_pence = models.PositiveIntegerField(default=0)
    currency = models.CharField(max_length=3, default='gbp')
    state = models.CharField(max_length=20, choices=State.choices, default=State.OPEN)
    failure_reason = models.CharField(max_length=255, blank=True, default='')
    payment = models.OneToOneField(
        'invoicing.Payment', null=True, blank=True, on_delete=models.SET_NULL, related_name='checkout_attempt',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['organisation', 'session_id'], condition=~Q(session_id=''),
                name='checkoutattempt_session_unique_in_yard',
            ),
        ]
        indexes = [models.Index(fields=['invoice', 'state'], name='checkout_invoice_state')]

    def __str__(self):
        return f'Checkout {self.session_id or self.pk} for invoice {self.invoice_id}'

    @property
    def amount(self):
        from decimal import Decimal
        return Decimal(self.amount_pence) / 100

    @property
    def idempotency_key(self):
        """The same press sent twice makes one hosted page."""
        return f'cgate-checkout-{self.organisation_id}-{self.pk}'


class WebhookEvent(models.Model):
    """An event from the provider, kept once (``event_id`` is unique)."""

    organisation = organisation_key(null=True)

    provider = models.CharField(max_length=20)
    event_id = models.CharField(max_length=255)
    event_type = models.CharField(max_length=100)
    account_id = models.CharField(max_length=255, blank=True, default='')
    # The event's object, for support. Ids and amounts only: Stripe sends
    # no card number, and the app keeps no name or address from it.
    payload = models.JSONField(default=dict, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    error = models.CharField(max_length=1000, blank=True, default='')

    class Meta:
        ordering = ['-received_at']
        constraints = [
            models.UniqueConstraint(fields=['provider', 'event_id'], name='webhookevent_once'),
        ]

    def __str__(self):
        return f'{self.provider} {self.event_type} {self.event_id}'
