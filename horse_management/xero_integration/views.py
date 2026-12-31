"""
Views for Xero integration: OAuth flow, invoice push, settings.
"""

import logging
import secrets
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.db.models import Q

from core.native_app import is_native_app
from core.permissions import LEVEL_VIEW, feature_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import BillingBusiness, Owner
from invoicing.businesses import BusinessChangeRefused, change_business, from_choice, name_of
from invoicing.models import Invoice

from .client import (
    XeroAPIError,
    XeroClient,
    XeroOrganisationAccessError,
    XeroTokenExpiredError,
    choose_tenant,
)
from .models import XeroConnection, XeroContactMapping, XeroFoundInvoice, XeroInvoiceSync
from .services import (
    XeroNotConnectedError,
    check_xero_invoice_status,
    push_invoice_to_xero,
)

logger = logging.getLogger(__name__)


def _connection_of(data):
    """The connection of the business that a link or a form names."""
    pk = data.get('business')
    if not pk:
        return XeroConnection.get_connection()
    return XeroConnection.for_business(get_object_or_404(BillingBusiness, pk=pk if pk.isdigit() else 0))


@feature_required('xero')
def xero_settings(request):
    """Redirect to unified settings page."""
    return redirect('app_settings')


@feature_required('xero')
def xero_connect(request):
    """Initiate OAuth flow by redirecting to Xero."""
    if is_native_app(request):
        # In the iPhone app, Xero's sign-in opens in Safari, which does not
        # have the app's sign-in, so the callback could not finish
        # (docs/TESTFLIGHT_PLAN.md, N9). The page hides the button; this
        # stops an old page or a bookmark too.
        messages.info(request, 'To connect Xero, open EquiTab on a computer.')
        return redirect('app_settings')
    state = secrets.token_urlsafe(32)
    conn = _connection_of(request.GET)
    conn.oauth_state = state
    conn.save(update_fields=['oauth_state'])

    auth_url = XeroClient.get_authorization_url(state)
    return redirect(auth_url)


@feature_required('xero')
def xero_callback(request):
    """Handle OAuth callback from Xero."""
    error = request.GET.get('error')
    if error:
        messages.error(request, f'Xero authorization failed: {error}')
        return redirect('app_settings')

    code = request.GET.get('code')
    state = request.GET.get('state')

    if not code or not state:
        messages.error(request, 'Invalid callback from Xero (missing code or state).')
        return redirect('app_settings')

    # Validate state parameter. It also says which business is connecting.
    conn = XeroConnection.objects.filter(oauth_state=state).first()
    if conn is None:
        messages.error(request, 'Invalid state parameter. Please try connecting again.')
        return redirect('app_settings')

    # Clear state immediately
    conn.oauth_state = ''
    conn.save(update_fields=['oauth_state'])

    try:
        # Exchange code for tokens
        token_data = XeroClient.exchange_code_for_tokens(code)

        now = timezone.now()
        conn.access_token = token_data['access_token']
        conn.refresh_token = token_data['refresh_token']
        conn.token_expires_at = now + timezone.timedelta(
            seconds=token_data.get('expires_in', 1800)
        )

        # Fetch tenant connections
        tenants = XeroClient.get_tenant_connections(token_data['access_token'])
        if not tenants:
            messages.error(request, 'No Xero organisations found. Please ensure you have access to at least one organisation.')
            return redirect('app_settings')

        # The organisation chosen in this authorisation, not simply the
        # first in the list: the list also holds organisations connected
        # before and never removed in Xero.
        others = XeroConnection.objects.exclude(pk=conn.pk)
        taken = {c.xero_tenant_id: c for c in others.filter(is_active=True).select_related('business')}
        tenant = choose_tenant(token_data['access_token'], tenants, taken)
        if tenant is None:
            messages.error(
                request,
                'More than one Xero organisation is connected to EquiTab, and '
                'Xero did not say which one you chose. In Xero, open Settings '
                '→ Connected apps, remove the app named Cgate (EquiTab) from the organisations you '
                'do not want, then connect again.',
            )
            return redirect('app_settings')
        if tenant['tenantId'] in taken:
            messages.error(
                request,
                f"{tenant.get('tenantName') or 'This Xero organisation'} is already connected for "
                f"{name_of(taken[tenant['tenantId']].business)}. Nothing changed. Connect again, and choose "
                f"the Xero organisation of {name_of(conn.business)}.",
            )
            return redirect('app_settings')
        cleared = _clear_links_to_other_organisations(tenant['tenantId'], conn)
        if conn.xero_tenant_id and conn.xero_tenant_id != tenant['tenantId']:
            # The pay item for hours is one of the old organisation's.
            conn.payroll_earnings_rate_id = conn.payroll_earnings_rate_name = ''
            conn.payments_read_at = conn.unmatched_names = conn.found_read_at = None
            XeroFoundInvoice.objects.filter(business=conn.business).delete()
        conn.xero_tenant_id = tenant['tenantId']
        conn.xero_tenant_name = tenant.get('tenantName', '')
        conn.connected_at = now
        conn.last_refreshed_at = now
        conn.is_active = True

        conn.save()
        messages.success(
            request,
            f'Connected to Xero organisation: {conn.xero_tenant_name}'
        )
        if cleared:
            messages.info(
                request,
                'This is a different Xero organisation from before. Links to '
                f'the old one were cleared: {cleared}. Push invoices again to '
                'send them to this organisation.',
            )

    except Exception:
        logger.exception('Xero OAuth callback failed')
        # The exception can carry Xero's response; the log has it, the
        # page says only what to do.
        messages.error(request, 'Could not connect to Xero. Please try again. If it fails again, check the server log.')

    return redirect('app_settings')


def _clear_links_to_other_organisations(tenant_id, conn):
    """Drop contact links and push records that belong to another organisation.

    A contact ID or invoice ID from organisation A means nothing in B: a
    push with A's contact ID fails, and the nightly sweep polled A's
    invoices for ever. Push records are kept as "not pushed", with a note
    of where the invoice went, so the invoice can be pushed to B.
    Returns a short description of what was cleared, or ''.
    """
    from django.db.models import F

    other = ~Q(xero_tenant_id=tenant_id) & ~Q(xero_tenant_id='')
    contacts = employees = 0
    # With another account in the yard, a link can be that account's. It
    # stays: each link has its organisation, and is used only there.
    if not XeroConnection.objects.exclude(pk=conn.pk).exists():
        contacts = XeroContactMapping.objects.filter(other).delete()[0]
        # Xero Payroll: employee links and what was sent belong to the old
        # organisation too.
        from .models import XeroEmployeeMapping, XeroTimesheetPush
        employees = XeroEmployeeMapping.objects.filter(other).delete()[0]
        XeroTimesheetPush.objects.filter(other).delete()
    invoices = 0
    syncs = XeroInvoiceSync.objects.filter(other, invoice__business=conn.business).exclude(
        sync_status=XeroInvoiceSync.SyncStatus.NOT_PUSHED,
    )
    for sync in syncs:
        note = (
            'Was in another Xero organisation'
            + (f' as {sync.xero_invoice_number}' if sync.xero_invoice_number else '')
            + ' before Xero was connected to a different organisation.'
        )
        XeroInvoiceSync.objects.filter(pk=sync.pk).update(
            sync_status=XeroInvoiceSync.SyncStatus.NOT_PUSHED,
            error_message=note,
            push_round=F('push_round') + 1,
        )
        invoices += 1
    parts = []
    if contacts:
        parts.append(f"{contacts} contact{'s' if contacts != 1 else ''}")
    if invoices:
        parts.append(f"{invoices} invoice{'s' if invoices != 1 else ''}")
    if employees:
        parts.append(f"{employees} staff link{'s' if employees != 1 else ''}")
    return ' and '.join(parts)


@feature_required('xero')
@require_POST
def xero_disconnect(request):
    """Disconnect from Xero, and remove EquiTab's access in Xero too."""
    conn = _connection_of(request.POST)
    # Without the revoke, the organisation stayed in Xero's connections
    # list, and the next connect could pick it again. A revoke removes all
    # the organisations of the Xero user, so not while another is in use.
    if XeroConnection.objects.exclude(pk=conn.pk).filter(is_active=True).exists():
        revoked = XeroClient(conn).remove_organisation()
    else:
        revoked = XeroClient.revoke_refresh_token(conn.refresh_token)
    conn.access_token = ''
    conn.refresh_token = ''
    conn.token_expires_at = None
    conn.xero_tenant_id = ''
    conn.xero_tenant_name = ''
    conn.connected_at = None
    conn.last_refreshed_at = None
    conn.payments_read_at = conn.unmatched_names = conn.reading_since = conn.found_read_at = None
    XeroFoundInvoice.objects.filter(business=conn.business).delete()
    conn.is_active = False
    conn.save()

    messages.success(request, 'Disconnected from Xero.')
    if not revoked:
        messages.warning(
            request,
            'Xero did not confirm that EquiTab\'s access was removed. In Xero, '
            'open Settings → Connected apps and remove the app named Cgate (EquiTab) there.',
        )
    return redirect('app_settings')


@feature_required('xero')
@require_POST
def xero_push_invoice(request, pk):
    """Push an invoice to Xero."""
    invoice = get_object_or_404(Invoice, pk=pk)

    if invoice.status in Invoice.NOT_OWED:
        messages.warning(request, f'Cannot push a {invoice.get_status_display().lower()} invoice to Xero.')
        return redirect('invoice_detail', pk=pk)

    # "Push to Xero" with more than one account: the one that was chosen.
    account = request.POST.get('account')
    if account:
        try:
            business = from_choice(account)
        except BillingBusiness.DoesNotExist:
            messages.error(request, 'That Xero account is not here any more. Choose again.')
            return redirect('invoice_detail', pk=pk)
        if not XeroConnection.for_business(business).is_connected:
            messages.error(request, f'Xero is not connected for {name_of(business)}. Connect it in Settings first.')
            return redirect('invoice_detail', pk=pk)
        try:
            change_business(invoice, business)
        except BusinessChangeRefused as error:
            messages.error(request, f'Not sent. {error}')
            return redirect('invoice_detail', pk=pk)

    try:
        sync = push_invoice_to_xero(invoice)
        if sync.sync_status == XeroInvoiceSync.SyncStatus.PUSHED:
            messages.success(
                request,
                f'Invoice {invoice.invoice_number} pushed to Xero as draft.'
            )
        else:
            messages.info(request, 'Invoice was already in Xero.')

    except XeroNotConnectedError:
        messages.error(request, 'Xero is not connected. Please connect first.')
    except XeroOrganisationAccessError as e:
        messages.error(request, str(e))
    except XeroTokenExpiredError:
        messages.error(request, 'Xero session expired. Please reconnect.')
    except XeroAPIError as e:
        # The message already starts with "Xero API error: ..." for a plain
        # API failure; a second prefix read "Xero API error: Xero API error".
        messages.error(request, f'Could not push to Xero. {e}')
    except Exception:
        logger.exception('Unexpected error pushing invoice %s to Xero', invoice.invoice_number)
        messages.error(request, 'Failed to push the invoice to Xero. Check the server log, then try again.')

    return redirect('invoice_detail', pk=pk)


@feature_required('xero', LEVEL_VIEW)
def xero_invoice_status(request, pk):
    """HTMX endpoint: check and return current Xero status for an invoice.

    Read-only (was login-only before the Role Suite), so view level is
    enough — connect/disconnect/push stay at full.
    """
    sync = get_object_or_404(XeroInvoiceSync, invoice_id=pk)

    # Throttle: only check Xero if last check was > 5 minutes ago
    should_check = (
        sync.sync_status == XeroInvoiceSync.SyncStatus.PUSHED
        and sync.xero_invoice_id
        and (
            not sync.last_status_check_at
            or (timezone.now() - sync.last_status_check_at).total_seconds() > 300
        )
    )

    if should_check:
        try:
            sync = check_xero_invoice_status(sync)
        except Exception:
            # Show the stale status rather than erroring the page, but leave
            # a trace — a dead connection was previously invisible here.
            logger.warning(
                'Xero status check failed for sync %s', sync.pk, exc_info=True,
            )

    return render(request, 'xero_integration/partials/invoice_xero_status.html', {
        'sync': sync,
    })


@feature_required('xero')
@require_POST
def xero_payroll_account(request):
    """Choose the Xero account that timesheets go to."""
    conn = _connection_of(request.POST)
    XeroConnection.objects.exclude(pk=conn.pk).update(used_for_payroll=False)
    XeroConnection.objects.filter(pk=conn.pk).update(used_for_payroll=True)
    messages.success(
        request, f'Timesheets go to {name_of(conn.business)} in Xero. Check the Xero Payroll setup in Staff before you send.')
    return redirect('app_settings')


@feature_required('invoices', LEVEL_VIEW)
def xero_payments(request):
    """Every client's payments from Xero: when they were read, which ones
    staff must check, and the names that match no owner."""
    from invoicing.models import ClientCredit

    connected = XeroConnection.connected()
    names = XeroConnection.account_names()
    to_check = list(ClientCredit.objects.filter(
        to_check=True, voided_at__isnull=True).select_related('owner').order_by('-date', '-pk'))
    for credit in to_check:
        credit.account = names.get(credit.business_id, '')
    return render(request, 'xero_integration/payments.html', {
        'accounts': connected,
        'to_check': to_check,
        'unmatched': sorted({n for conn in connected for n in conn.unmatched_names or ()}, key=str.lower),
        'owners': Owner.objects.order_by('name'),
        'reading': any(conn.is_reading for conn in connected),
    })


@feature_required('invoices')
@require_POST
def xero_read_payments(request):
    """Update all from Xero."""
    from .tasks import read_payments_now

    connected = XeroConnection.connected()
    if not connected:
        messages.error(request, 'Xero is not connected. Connect it in Settings first.')
    elif any(conn.is_reading for conn in connected):
        messages.info(request, 'EquiTab is reading the payments now. Load this page again in a minute.')
    elif getattr(settings, 'INVOICE_SEND_ASYNC', False):
        read_payments_now.delay()
        messages.success(request, 'EquiTab is reading the payments of all owners. Load this page again in a minute or two.')
    else:
        read_payments_now()
        messages.success(request, 'EquiTab read the payments of all owners.')
    return redirect('xero_payments')


@feature_required('invoices')
def xero_match_name(request):
    """A name in Xero and the owner that staff chose for it: go to the page
    that links the contact (credit_xero_contact)."""
    pk = request.GET.get('owner', '')
    owner = get_object_or_404(Owner, pk=pk if pk.isdecimal() else 0)
    query = urlencode({'q': request.GET.get('name', '')[:100]})
    return redirect(f"{reverse('credit_xero_contact', args=[owner.pk])}?{query}")
