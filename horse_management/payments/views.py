"""Online payments: the yard's pages and the payer's pages
(docs/payments/PAYMENT_PORTAL_PLAN.md).

The yard (signed in):
- Settings → Online payments: connect Stripe, see the state and the fee.
- On an invoice: make, copy or stop its payment link.

The payer (no sign-in, the key in the address is the pass):
- ``/pay/<key>/``: the items, the split and what they owe, with Pay.
- ``/pay/<key>/start/``: Pay, on to the provider's hosted page.
- ``/pay/<key>/done/``: back from the provider.

The webhook: ``/payments/webhooks/stripe/``.
"""

import logging
from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from core.permissions import LEVEL_FULL, feature_required
from invoicing.models import Invoice

from . import services, split, webhooks
from .models import CheckoutAttempt, PaymentAccount, PaymentLink
from .providers import ProviderError

logger = logging.getLogger('payments')

# The settings page asks the provider again when its answer is older.
STALE_AFTER = timedelta(minutes=5)


def payments_on(view):
    """404 while PAYMENTS_ENABLED is off."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not services.enabled():
            raise Http404
        return view(request, *args, **kwargs)
    return wrapper


# ── The yard: settings ──────────────────────────────────────────────────────

@payments_on
@feature_required('settings')
def payment_settings(request):
    account = services.current_account()
    if request.method == 'POST':
        account.show_co_owner_names = request.POST.get('show_co_owner_names') == 'on'
        account.save(update_fields=['show_co_owner_names', 'updated_at'])
        messages.success(request, 'Saved.')
        return redirect('payments:settings')
    if account.account_id and (account.checked_at is None or timezone.now() - account.checked_at > STALE_AFTER):
        try:
            services.refresh_account(account)
        except ProviderError as error:
            messages.warning(request, error.message)
    return render(request, 'payments/settings.html', {
        'account': account,
        'fee': services.fee_description(),
        'provider_ready': bool(settings.STRIPE_SECRET_KEY) or settings.PAYMENTS_PROVIDER != 'stripe',
    })


def _onboarding_redirect(request, account):
    return_url = request.build_absolute_uri(reverse('payments:onboarding_return'))
    refresh_url = request.build_absolute_uri(reverse('payments:onboarding_refresh'))
    try:
        url = services.start_onboarding(account, user=request.user, return_url=return_url, refresh_url=refresh_url)
    except ProviderError as error:
        messages.error(request, error.message)
        return redirect('payments:settings')
    return redirect(url)


@payments_on
@feature_required('settings')
@require_POST
def connect(request):
    """Make the yard's account if it has none, then on to onboarding."""
    return _onboarding_redirect(request, services.current_account())


@payments_on
@feature_required('settings')
@require_GET
def onboarding_refresh(request):
    """The provider's onboarding link ran out: a new one. Signed in only,
    so a leaked link does not open the yard's onboarding to anybody."""
    return _onboarding_redirect(request, services.current_account())


@payments_on
@feature_required('settings')
@require_GET
def onboarding_return(request):
    account = services.current_account()
    try:
        services.refresh_account(account)
    except ProviderError as error:
        messages.warning(request, error.message)
        return redirect('payments:settings')
    if account.can_take_payments:
        messages.success(request, 'Stripe is connected. Your owners can now pay online.')
    else:
        messages.info(request, 'Stripe needs some more details before you can take payments.')
    return redirect('payments:settings')


@payments_on
@feature_required('settings')
@require_POST
def open_dashboard(request):
    account = services.current_account()
    if not account.account_id:
        return redirect('payments:settings')
    from .providers import get_provider

    url = get_provider(account.provider).dashboard_url(
        account.account_id, refresh_url=request.build_absolute_uri(reverse('payments:settings')))
    return redirect(url)


# ── The yard: an invoice's link ─────────────────────────────────────────────

@payments_on
@feature_required('invoices', LEVEL_FULL)
@require_POST
def invoice_link(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    if invoice.status in (Invoice.Status.CANCELLED, Invoice.Status.DRAFT):
        messages.error(request, 'Send the invoice first. A draft or a cancelled invoice has no payment link.')
        return redirect('invoice_detail', pk=pk)
    services.link_for(invoice)
    messages.success(request, 'The payment link is ready. Copy it below and send it to the owner.')
    return redirect(reverse('invoice_detail', args=[pk]) + '#payment-link')


@payments_on
@feature_required('invoices', LEVEL_FULL)
@require_POST
def invoice_link_stop(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    link = services.open_link(invoice)
    if link is not None:
        services.stop_link(link, request.user)
        messages.success(request, 'The payment link is stopped. A new email to the owner makes a new one.')
    return redirect(reverse('invoice_detail', args=[pk]) + '#payment-link')


# ── The payer (no sign-in) ──────────────────────────────────────────────────

def _private(response):
    # The key is in the address: keep it out of other sites' logs and caches.
    # "same-origin", not "no-referrer": with "no-referrer" the browser sends
    # "Origin: null" with the Pay form, and the CSRF check refuses it.
    response['Referrer-Policy'] = 'same-origin'
    response['Cache-Control'] = 'private, no-store'
    response['X-Robots-Tag'] = 'noindex, nofollow'
    return response


def _live_link(request, key):
    """The live link of ``key``, at any yard, or None. The rest of the
    request then works in the link's yard (as owner_updates.views does)."""
    from organisations.context import all_organisations
    from organisations.middleware import use_yard_of
    from organisations.models import is_open_yard

    if not services.enabled() or not key or len(key) > 64:
        return None
    with all_organisations():
        link = PaymentLink.objects.filter(key=key).select_related('invoice').first()
    if link is None:
        return None
    use_yard_of(request, link)
    if not link.is_live or not is_open_yard(link.organisation_id):
        return None
    if link.invoice.status in (Invoice.Status.DRAFT, Invoice.Status.CANCELLED):
        return None
    return link


def _gone(request):
    return _private(render(request, 'payments/pay_gone.html', status=404))


def _page_context(link):
    from core.models import BusinessSettings

    invoice = Invoice.objects.select_related('owner').get(pk=link.invoice_id)
    account = PaymentAccount.objects.first()
    groups = split.invoice_split(invoice)
    return {
        'link': link,
        'invoice': invoice,
        'owner': invoice.owner,
        'business': BusinessSettings.get_settings(),
        'groups': groups,
        'shared': split.shared_horse_count(groups) > 0,
        'show_names': bool(account and account.show_co_owner_names),
        'amount_paid': invoice.amount_paid,
        'balance_due': invoice.balance_due,
        'reason': services.why_not_payable(invoice, account),
        'processing': services.in_progress(invoice),
    }


def pay(request, key):
    link = _live_link(request, key)
    if link is None:
        return _gone(request)
    now = timezone.now()
    PaymentLink.objects.filter(pk=link.pk).update(last_opened_at=now)
    PaymentLink.objects.filter(pk=link.pk, first_opened_at__isnull=True).update(first_opened_at=now)
    context = _page_context(link)
    context['cancelled'] = request.GET.get('cancelled') == '1'
    context['error'] = request.GET.get('error', '')[:20]
    return _private(render(request, 'payments/pay.html', context))


@require_POST
def pay_start(request, key):
    link = _live_link(request, key)
    if link is None:
        return _gone(request)
    pay_url = reverse('payments:pay', args=[key])
    success_url = request.build_absolute_uri(reverse('payments:pay_done', args=[key])) + '?session_id={CHECKOUT_SESSION_ID}'
    cancel_url = request.build_absolute_uri(pay_url) + '?cancelled=1'
    try:
        url = services.start_checkout(link, success_url=success_url, cancel_url=cancel_url)
    except ValueError as error:
        return _private(redirect(f'{pay_url}?error={error}'))
    except ProviderError:
        return _private(redirect(f'{pay_url}?error=provider'))
    # 303: the browser goes on with a GET.
    response = redirect(url)
    response.status_code = 303
    return _private(response)


def pay_done(request, key):
    """Back from the provider. Shows what is known now. Records nothing:
    only the webhook records a payment."""
    link = _live_link(request, key)
    if link is None:
        return _gone(request)
    context = _page_context(link)
    session_id = request.GET.get('session_id', '')[:255]
    attempt = None
    if session_id:
        attempt = CheckoutAttempt.objects.filter(invoice_id=link.invoice_id, session_id=session_id).first()
    context['attempt'] = attempt
    return _private(render(request, 'payments/pay_done.html', context))


# ── The webhook ─────────────────────────────────────────────────────────────

@csrf_exempt
@require_POST
def stripe_webhook(request):
    if not services.enabled():
        raise Http404
    provider = 'fake' if settings.PAYMENTS_PROVIDER == 'fake' else 'stripe'
    status = webhooks.handle(provider, request.body, request.headers)
    return HttpResponse(status=status)
