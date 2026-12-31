"""Payment history and client credit on the client's page, and credit on an
invoice (invoicing/credit.py)."""

import logging
import re

from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import Owner
from core.permissions import LEVEL_FULL, feature_required
from core.templatetags.ui_extras import gbp
from core.views._popup import is_popup_request, popup_saved_response

from . import credit as client_credit
from .businesses import name_of
from .forms import ClientCreditForm
from .models import ClientCredit, Invoice, Payment

logger = logging.getLogger(__name__)


def card(owner) -> dict:
    """What the Payment history card on the client's page shows."""
    from xero_integration.credits import can_read_payments
    from xero_integration.models import XeroConnection

    from xero_integration.found import named_invoices

    connected = XeroConnection.connected()
    credits = list(client_credit.with_available(owner.client_credits.all()).order_by('-date', '-pk'))
    uses = {}
    for use in Payment.objects.filter(credit__in=credits).select_related('invoice').order_by('date', 'pk'):
        uses.setdefault(use.credit_id, []).append(use)
    for credit in credits:
        credit.used_on = uses.get(credit.pk, [])
        credit.left = max(credit.available, client_credit.ZERO)
    accounts = XeroConnection.account_names()
    to_check = list(owner.client_credits.filter(to_check=True, voided_at__isnull=True))
    if to_check:
        unpaid = [i for i in owner.invoices.filter(
            status__in=client_credit.OPEN).select_related('business').order_by('period_start', 'pk') if i.balance_due > 0]
        for credit in to_check:
            credit.account = accounts.get(credit.business_id, '')
            # Its own business's invoices first. Another business's can be
            # the one, when the client paid into the wrong account.
            own = [i for i in unpaid if i.business_id == credit.business_id]
            other = [i for i in unpaid if i.business_id != credit.business_id]
            credit.suggested = {i.pk for i in named_invoices(credit.notes, owner, credit.business)}
            if not credit.suggested:
                for business in {i.business for i in other}:
                    credit.suggested |= {i.pk for i in named_invoices(credit.notes, owner, business)}
            if not credit.suggested:
                equal = [i.pk for i in unpaid if i.balance_due == credit.remaining]
                credit.suggested = set(equal) if len(equal) == 1 else set()
            credit.unpaid = [(i, '') for i in own] + [(i, name_of(i.business)) for i in other]
    history = _history(owner, credits, accounts)
    return {
        'total': sum((c.left for c in credits), client_credit.ZERO),
        'to_check': to_check,
        'several': bool(accounts),
        'contacts': list(owner.xero_contacts.order_by('xero_tenant_id')) if connected else [],
        'history': history,
        'xero': bool(connected),
        'reconnect': next((c for c in connected if not can_read_payments(c)), None),
    }


def _history(owner, credits, accounts) -> list[dict]:
    """Every payment from the client, newest first: on an invoice, kept as
    credit, or only in Xero. A payment that staff must check is above the
    list. A credit note is here only as credit, because nothing was paid."""
    rows = [{
        'date': p.date, 'amount': p.amount, 'how': p.get_method_display(),
        'detail': '' if p.method == Payment.Method.ONLINE else p.reference,
        'uses': [p], 'account': '', 'order': p.pk,
    } for p in Payment.objects.filter(invoice__owner=owner).exclude(
        method__in=client_credit.NOT_RECEIVED).select_related('invoice')]
    aside = owner.client_credits.filter(source=ClientCredit.Source.INVOICE, voided_at__isnull=False)
    for credit in [*credits, *aside]:
        rows.append({
            'date': credit.date, 'amount': credit.amount, 'how': credit.get_source_display(),
            'detail': ' · '.join(filter(None, [credit.reference, credit.notes])),
            'uses': getattr(credit, 'used_on', []), 'account': accounts.get(credit.business_id, ''),
            'credit': credit, 'aside': credit.voided_at is not None, 'order': credit.pk,
        })
    return sorted(rows, key=lambda r: (r['date'], r['order']), reverse=True)


def _back(owner_id):
    return redirect(reverse('owner_detail', args=[owner_id]) + '#owner-credit')


@feature_required('invoices', LEVEL_FULL)
def credit_add(request, owner_pk):
    owner = get_object_or_404(Owner, pk=owner_pk)
    in_popup = is_popup_request(request)
    form = ClientCreditForm(request.POST or None, initial={'date': timezone.localdate()})
    if request.method == 'POST' and form.is_valid():
        credit = client_credit.add_by_hand(owner, form)
        messages.success(
            request, f'{gbp(credit.amount)} credit added for {owner.name}. It comes off their drafts and next invoice.')
        return popup_saved_response() if in_popup else _back(owner.pk)
    template = 'includes/popup_form.html' if in_popup else 'invoicing/credit_form.html'
    return render(request, template, {
        'form': form, 'owner': owner, 'popup_submit_label': 'Add credit',
        'popup_intro': 'Use this for money that is not in Xero. Credit in Xero comes in by itself.',
    })


@feature_required('invoices', LEVEL_FULL)
@require_POST
def credit_remove(request, pk):
    credit = get_object_or_404(ClientCredit, pk=pk)
    problem = client_credit.remove(credit, request.user)
    if problem:
        messages.error(request, problem)
    else:
        messages.success(request, f'{gbp(credit.amount)} credit removed.')
    return _back(credit.owner_id)


@feature_required('invoices', LEVEL_FULL)
@require_POST
def credit_settle(request, pk):
    """Say what a payment found in Xero is for."""
    credit = get_object_or_404(
        ClientCredit.objects.select_related('owner'), pk=pk, to_check=True, voided_at__isnull=True)
    action = request.POST.get('action')
    amount, name = gbp(credit.remaining), credit.owner.name
    if action == 'aside':
        client_credit.set_aside(credit, request.user)
        messages.success(request, f'{amount} set aside. EquiTab does not count it for {name}.')
    elif action == 'credit':
        client_credit.settle(credit)
        messages.success(request, f'{amount} kept as credit for {name}. It comes off their drafts and next invoice.')
    elif action == 'match':
        ids = [i for i in request.POST.getlist('invoices') if i.isdigit()]
        invoices = list(credit.owner.invoices.filter(pk__in=ids).order_by('period_start', 'pk'))
        if not invoices:
            messages.error(request, 'Select the invoice that this payment is for.')
            return _back(credit.owner_id)
        left = client_credit.settle(credit, invoices)
        numbers = ', '.join(i.invoice_number for i in invoices)
        messages.success(
            request, f'{amount} matched to {numbers}.'
            + (f' The other {gbp(left)} is credit for {name}.' if left > 0 else ''))
    return _back(credit.owner_id)


@feature_required('invoices', LEVEL_FULL)
@require_POST
def credit_bring_back(request, pk):
    credit = get_object_or_404(
        ClientCredit, pk=pk, source=ClientCredit.Source.INVOICE, voided_at__isnull=False)
    client_credit.bring_back(credit)
    return _back(credit.owner_id)


@feature_required('invoices', LEVEL_FULL)
@require_POST
def credit_refresh(request, owner_pk):
    """Read this client's credit and payments from Xero now."""
    from xero_integration.models import XeroConnection

    owner = get_object_or_404(Owner, pk=owner_pk)
    if not XeroConnection.connected():
        messages.error(request, 'Xero is not connected. Connect it in Settings first.')
        return _back(owner.pk)
    return _read_from_xero(request, owner)


def _read_from_xero(request, owner):
    """Read the client from each account, and say what each one gave."""
    from xero_integration.client import XeroTokenExpiredError
    from xero_integration.credits import sync_owner_credits

    results = sync_owner_credits(owner)
    for row in results:
        if row['error']:
            messages.error(request, f"Could not read {row['account']} in Xero. " + (
                'Connect it again in Settings.' if isinstance(row['error'], XeroTokenExpiredError)
                else 'Try again in a minute.'))
    read = [row for row in results if not row['error']]
    found = [row for row in read if row['contacts']]
    if read and not found:
        messages.error(request, f'Xero has no contact with the name {owner.name}. Choose the contact here.')
        return redirect('credit_xero_contact', owner_pk=owner.pk)
    if found:
        where = ' and '.join(f"{', '.join(row['contacts'])} ({row['account']})" for row in found)
        if any(row['to_check'] for row in found):
            messages.info(request, f'Read from Xero: {where}. There is a payment to check.')
        else:
            messages.success(request, f'Up to date with Xero: {where}.')
    return _back(owner.pk)


@feature_required('invoices', LEVEL_FULL)
def credit_xero_contact(request, owner_pk):
    """Choose the client's contact in Xero, when the names are different."""
    from core.yardman_import import owner_key
    from xero_integration.client import XeroAPIError, XeroClient
    from xero_integration.contacts import link
    from xero_integration.models import XeroConnection

    owner = get_object_or_404(Owner, pk=owner_pk)
    connected = XeroConnection.connected()
    if request.method == 'POST':
        conn = next((c for c in connected if str(c.pk) == request.POST.get('account')), None)
        contact_id = request.POST.get('contact', '')
        if conn is None or not re.fullmatch(r'[0-9A-Za-z-]{1,100}', contact_id):
            raise Http404
        try:
            contact = XeroClient(conn).get_contact(contact_id)
        except XeroAPIError as exc:
            logger.warning('Xero contact %s could not be read: %s', contact_id, exc)
            contact = None
        problem = link(owner, contact, conn) if contact else 'Could not read the contact from Xero. Try again in a minute.'
        if problem:
            messages.error(request, problem)
            return redirect('credit_xero_contact', owner_pk=owner.pk)
        return _read_from_xero(request, owner)
    text = request.GET.get('q', (owner_key(owner.name).split() or [''])[-1])[:100]
    linked = set(owner.xero_contacts.values_list('xero_contact_id', flat=True))
    accounts = []
    for conn in connected:
        try:
            contacts, error = XeroClient(conn).search_contacts(text), False
        except XeroAPIError as exc:
            logger.warning('Xero contact search failed: %s', exc)
            contacts, error = [], True
        accounts.append({'conn': conn, 'error': error, 'contacts': [
            {'id': c['ContactID'], 'name': c.get('Name') or 'No name', 'email': c.get('EmailAddress') or '',
             'linked': c['ContactID'] in linked} for c in contacts[:30]]})
    return render(request, 'invoicing/xero_contact.html', {'owner': owner, 'accounts': accounts, 'q': text})


@feature_required('invoices', LEVEL_FULL)
@require_POST
def invoice_use_credit(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    only = None
    if 'credit' in request.POST:
        # One credit, from another business: the client paid the wrong one.
        chosen = request.POST['credit']
        only = get_object_or_404(ClientCredit, pk=chosen if chosen.isdigit() else 0, owner=invoice.owner)
    used = client_credit.use_on(invoice, only=only)
    if used:
        messages.success(request, f'{gbp(used)} credit used. {gbp(invoice.balance_due)} left to pay.')
    else:
        messages.info(request, 'There is no credit to use on this invoice.')
    return redirect('invoice_detail', pk=pk)
