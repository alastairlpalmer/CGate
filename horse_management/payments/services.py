"""Online payments: connect a yard, make links, start a payment, record it
(docs/payments/PAYMENT_PORTAL_PLAN.md, section 4).

Each function works in the current yard. The webhook finds the yard from
the event's account first (payments.webhooks), then calls in here.
"""

import logging
from decimal import ROUND_DOWN, Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.templatetags.ui_extras import gbp
from invoicing.models import Invoice, Payment

from .models import CheckoutAttempt, PaymentAccount, PaymentLink
from .providers import CheckoutRequest, ProviderError, get_provider

logger = logging.getLogger('payments')

CURRENCY = 'gbp'
# Stripe takes at least 30p in GBP.
MINIMUM_PENCE = 30
# A Checkout page older than this is not used again for a new press of Pay.
REUSE_MINUTES = 30


def enabled():
    return bool(settings.PAYMENTS_ENABLED)


# ── Money ────────────────────────────────────────────────────────────────

def to_pence(amount):
    return int((Decimal(amount) * 100).quantize(Decimal('1'), rounding=ROUND_DOWN))


def from_pence(pence):
    return (Decimal(pence) / 100).quantize(Decimal('0.01'))


def platform_fee_pence(amount_pence):
    """The platform's fee on a payment of ``amount_pence``, in pence.

    ``PAYMENTS_PLATFORM_FEE_PERCENT``, rounded down, at most
    ``PAYMENTS_PLATFORM_FEE_CAP_PENCE`` when that is set. Never more than
    the payment.
    """
    percent = Decimal(str(settings.PAYMENTS_PLATFORM_FEE_PERCENT or '0'))
    fee = int((Decimal(amount_pence) * percent / 100).quantize(Decimal('1'), rounding=ROUND_DOWN))
    cap = settings.PAYMENTS_PLATFORM_FEE_CAP_PENCE
    if cap:
        fee = min(fee, cap)
    return max(0, min(fee, amount_pence))


def fee_description():
    """The fee in words, for the yard's settings page."""
    percent = Decimal(str(settings.PAYMENTS_PLATFORM_FEE_PERCENT or '0')).normalize()
    if not percent:
        return 'No platform fee.'
    text = f'{percent:f}% of each payment'
    cap = settings.PAYMENTS_PLATFORM_FEE_CAP_PENCE
    if cap:
        text += f', at most £{from_pence(cap)}'
    return text + ". Stripe's own fees are also paid by the yard, as on any Stripe account."


# ── The yard's account ───────────────────────────────────────────────────

def current_account():
    return PaymentAccount.current()


def start_onboarding(account, *, user, return_url, refresh_url):
    """The address of the provider's onboarding for the current yard.
    Makes the yard's account first if it has none."""
    from core.models import BusinessSettings

    provider = get_provider()
    if not account.account_id:
        business = BusinessSettings.get_settings()
        account.account_id = provider.create_account(
            display_name=business.business_name or 'Yard',
            email=business.email or getattr(user, 'email', ''),
            metadata={'organisation': account.organisation_id},
        )
        account.provider = provider.name
        account.state = PaymentAccount.State.ONBOARDING
        account.connected_by = user if getattr(user, 'is_authenticated', False) else None
        account.save()
    return provider.onboarding_url(account.account_id, return_url=return_url, refresh_url=refresh_url)


def refresh_account(account):
    """Ask the provider for the account's state now, and keep it."""
    if not account.account_id:
        return account
    status = get_provider(account.provider).account_status(account.account_id)
    if status.can_take_payments:
        state = PaymentAccount.State.ACTIVE
    elif account.state in (PaymentAccount.State.ACTIVE, PaymentAccount.State.RESTRICTED):
        state = PaymentAccount.State.RESTRICTED
    else:
        state = PaymentAccount.State.ONBOARDING
    account.state = state
    account.requirements = list(status.requirements)
    account.checked_at = timezone.now()
    account.save(update_fields=['state', 'requirements', 'checked_at', 'updated_at'])
    return account


# ── Links ────────────────────────────────────────────────────────────────

PAYABLE_STATUSES = (Invoice.Status.SENT, Invoice.Status.OVERDUE)


def open_link(invoice):
    """The invoice's open link, or None."""
    return PaymentLink.objects.open().filter(invoice=invoice).first()


def link_for(invoice):
    """The invoice's live link, made if it has none (or if its link ran
    out). Sending the invoice again moves the end date on."""
    from .models import link_expiry

    with transaction.atomic():
        Invoice.objects.select_for_update().filter(pk=invoice.pk).first()
        link = open_link(invoice)
        if link is not None and link.is_live:
            new_end = link_expiry()
            if new_end > link.expires_at:
                link.expires_at = new_end
                link.save(update_fields=['expires_at'])
            return link
        if link is not None:
            link.revoked_at = timezone.now()
            link.save(update_fields=['revoked_at'])
        return PaymentLink.objects.create(invoice=invoice)


def stop_link(link, user=None):
    link.revoked_at = timezone.now()
    link.revoked_by = user if getattr(user, 'is_authenticated', False) else None
    link.save(update_fields=['revoked_at', 'revoked_by'])


def link_url(link, request=None):
    """The full address of a link, for an email or to copy. SITE_URL when
    it is set (as in every email), else the request's own host."""
    from notifications.mail import absolute_url

    path = link.get_absolute_url()
    if settings.SITE_URL or request is None:
        return absolute_url(path) or path
    return request.build_absolute_uri(path)


# ── Paying ───────────────────────────────────────────────────────────────

def why_not_payable(invoice, account):
    """'' when ``invoice`` can be paid online now, else why not, in words
    for the payer."""
    if invoice.status == Invoice.Status.PAID or (invoice.total > 0 and invoice.balance_due <= 0):
        return 'paid'
    if invoice.status not in PAYABLE_STATUSES:
        return 'closed'
    if invoice.business_id:
        # The yard has one account with the provider: the main business's.
        return 'other_business'
    if account is None or not account.can_take_payments:
        return 'not_ready'
    if to_pence(invoice.balance_due) < MINIMUM_PENCE:
        return 'too_small'
    return ''


def latest_attempt(invoice):
    return CheckoutAttempt.objects.filter(invoice=invoice).first()


def in_progress(invoice):
    """A bank payment that is on its way for ``invoice``, or None."""
    return CheckoutAttempt.objects.filter(invoice=invoice, state=CheckoutAttempt.State.PROCESSING).first()


def start_checkout(link, *, success_url, cancel_url):
    """The address of the provider's payment page for the link's invoice,
    for its balance now. Raises ``ProviderError``, or ``ValueError`` with a
    reason from ``why_not_payable``."""
    account = PaymentAccount.objects.first()
    provider = get_provider(account.provider if account else None)
    with transaction.atomic():
        invoice = Invoice.objects.select_for_update(of=('self',)).select_related('owner').get(pk=link.invoice_id)
        reason = why_not_payable(invoice, account)
        if reason:
            raise ValueError(reason)
        if in_progress(invoice) is not None:
            raise ValueError('processing')
        amount = to_pence(invoice.balance_due)
        fee = platform_fee_pence(amount)
        recent = timezone.now() - timezone.timedelta(minutes=REUSE_MINUTES)
        open_attempts = list(
            CheckoutAttempt.objects.select_for_update()
            .filter(invoice=invoice, state=CheckoutAttempt.State.OPEN)
        )
        # The same amount, pressed again soon: the same page.
        for attempt in open_attempts:
            if (attempt.amount_pence == amount and attempt.created_at >= recent
                    and attempt.session_url and attempt.account_id == account.account_id):
                return attempt.session_url
        attempt = CheckoutAttempt.objects.create(
            link=link, invoice=invoice, provider=provider.name, account_id=account.account_id,
            amount_pence=amount, platform_fee_pence=fee, currency=CURRENCY,
        )
    # Older pages for this invoice are closed, so it cannot be paid twice.
    for old in open_attempts:
        try:
            if old.session_id:
                provider.expire_checkout(old.account_id, old.session_id)
            CheckoutAttempt.objects.filter(pk=old.pk, state=CheckoutAttempt.State.OPEN).update(
                state=CheckoutAttempt.State.EXPIRED, updated_at=timezone.now())
        except ProviderError:
            logger.warning('Could not close checkout %s; it stays open', old.session_id)
    request = CheckoutRequest(
        amount_pence=amount,
        platform_fee_pence=fee,
        currency=CURRENCY,
        description=f'Invoice {invoice.invoice_number}',
        payer_email=invoice.owner.billing_email or '',
        success_url=success_url,
        cancel_url=cancel_url,
        idempotency_key=attempt.idempotency_key,
        metadata={
            'organisation': str(invoice.organisation_id),
            'invoice': str(invoice.pk),
            'invoice_number': invoice.invoice_number,
            'attempt': str(attempt.pk),
        },
        statement_suffix=invoice.invoice_number[:22],
    )
    try:
        session = provider.create_checkout(account.account_id, request)
    except ProviderError:
        CheckoutAttempt.objects.filter(pk=attempt.pk).update(
            state=CheckoutAttempt.State.FAILED, failure_reason='Could not open the payment page.',
            updated_at=timezone.now())
        raise
    CheckoutAttempt.objects.filter(pk=attempt.pk).update(
        session_id=session.session_id, session_url=session.url, updated_at=timezone.now())
    return session.url


# ── Recording what the provider says ─────────────────────────────────────

def apply_payment_result(result, account):
    """Bring a payment event onto the invoice. Safe to call twice for the
    same event, and for two events of the same payment.

    Returns the ``Payment`` it recorded or found, or None.
    """
    with transaction.atomic():
        attempt = (
            CheckoutAttempt.objects.select_for_update()
            .filter(session_id=result.session_id).first()
        )
        if attempt is None:
            attempt = _attempt_from_metadata(result)
        if attempt is None:
            logger.warning('A payment event for an unknown checkout %s', result.session_id)
            return None
        if attempt.account_id != account.account_id:
            # The event's account must be the one that the page was made on.
            logger.error('Checkout %s was made on another account', result.session_id)
            return None
        if result.outcome == 'paid':
            return _record_payment(attempt, result)
        if attempt.state == CheckoutAttempt.State.PAID:
            return attempt.payment
        if result.outcome == 'processing':
            attempt.state = CheckoutAttempt.State.PROCESSING
        elif result.outcome == 'failed':
            attempt.state = CheckoutAttempt.State.FAILED
            attempt.failure_reason = result.failure_reason[:255]
        elif result.outcome == 'expired':
            if attempt.state == CheckoutAttempt.State.OPEN:
                attempt.state = CheckoutAttempt.State.EXPIRED
        attempt.save(update_fields=['state', 'failure_reason', 'updated_at'])
        if result.outcome == 'failed':
            _tell_yard(attempt.invoice, 'An online payment failed',
                       f'The bank did not take the payment for {attempt.invoice.invoice_number}.',
                       key=f'payment-failed-{attempt.pk}')
    return None


def _attempt_from_metadata(result):
    """The attempt named in the event's metadata, when the session id was
    not kept (the app stopped between Stripe's answer and the save)."""
    attempt_id = (result.metadata or {}).get('attempt', '')
    if not attempt_id.isdigit():
        return None
    attempt = CheckoutAttempt.objects.select_for_update().filter(pk=int(attempt_id)).first()
    if attempt is not None and not attempt.session_id:
        attempt.session_id = result.session_id
        attempt.save(update_fields=['session_id', 'updated_at'])
    return attempt


def _record_payment(attempt, result):
    if attempt.payment_id:
        return attempt.payment
    if result.currency != attempt.currency or result.amount_pence <= 0:
        logger.error('Checkout %s paid %s %s; expected %s', result.session_id,
                     result.amount_pence, result.currency, attempt.currency)
        attempt.failure_reason = 'The payment was in another currency. Check it in Stripe.'
        attempt.save(update_fields=['failure_reason', 'updated_at'])
        _tell_yard(attempt.invoice, 'Check an online payment',
                   f'A payment for {attempt.invoice.invoice_number} did not match. Check it in Stripe.',
                   key=f'payment-mismatch-{attempt.pk}')
        return None
    invoice = Invoice.objects.select_for_update().get(pk=attempt.invoice_id)
    provider_id = result.payment_id or result.session_id
    payment = Payment.all_objects.filter(provider_payment_id=provider_id).first()
    note = ''
    if payment is None:
        if invoice.status == Invoice.Status.CANCELLED:
            note = 'Paid online after the invoice was cancelled. Refund it in Stripe, or keep it as credit.'
        elif invoice.balance_due <= 0:
            note = 'Paid online after the invoice was already paid. Refund it in Stripe, or keep it as credit.'
        elif from_pence(result.amount_pence) > invoice.balance_due:
            # The page was open while the yard recorded a payment or a credit note.
            extra = from_pence(result.amount_pence) - invoice.balance_due
            note = f'This online payment is {gbp(extra)} more than was owed. Refund that in Stripe, or keep it as credit.'
        try:
            with transaction.atomic():
                payment = Payment.objects.create(
                    invoice=invoice,
                    date=timezone.localdate(),
                    amount=from_pence(result.amount_pence),
                    method=Payment.Method.ONLINE,
                    reference=f'Online {provider_id}'[:100],
                    provider_payment_id=provider_id,
                    platform_fee=from_pence(attempt.platform_fee_pence),
                    notes=note,
                )
        except IntegrityError:
            # The other event of the same payment got here first.
            payment = Payment.all_objects.get(provider_payment_id=provider_id)
            note = ''
    attempt.payment = payment
    attempt.state = CheckoutAttempt.State.PAID
    attempt.failure_reason = ''
    attempt.save(update_fields=['payment', 'state', 'failure_reason', 'updated_at'])
    invoice.refresh_payment_status()
    if note:
        _tell_yard(invoice, f'Check the online payment for {invoice.invoice_number}', note,
                   key=f'payment-extra-{payment.pk}')
    return payment


def _tell_yard(invoice, title, body, *, key):
    from django.urls import reverse
    from notifications import centre

    centre.after_commit(
        centre.notify, centre.Category.MONEY, kind='payment_problem', title=title, body=body,
        url=reverse('invoice_detail', args=[invoice.pk]), dedupe_key=key, feature='invoices',
    )


def email_pay_url(invoice):
    """The payment link for an invoice email or reminder, or None.

    None when payments are off, the yard cannot take payments yet, or
    nothing is owed. The invoice can still be a draft here: the email goes
    just before it is marked as sent.
    """
    if not enabled() or invoice.business_id:
        return None
    try:
        account = PaymentAccount.objects.first()
        if account is None or not account.can_take_payments:
            return None
        if invoice.status in (Invoice.Status.CANCELLED, Invoice.Status.PAID):
            return None
        if to_pence(invoice.balance_due) < MINIMUM_PENCE:
            return None
        return link_url(link_for(invoice))
    except Exception:
        # The invoice still goes, with the bank details, if this fails.
        logger.exception('Could not make the payment link for invoice %s', invoice.pk)
        return None
