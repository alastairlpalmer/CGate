"""
Business logic for Xero integration.

Handles contact matching/creation and invoice push operations.
"""

import logging
from decimal import Decimal

from django.utils import timezone

from invoicing.utils import _parse_address_lines, sales_account_code

from .client import XeroClient, XeroAPIError, XeroTokenExpiredError
from .models import XeroConnection, XeroContactMapping, XeroInvoiceSync

logger = logging.getLogger(__name__)


class XeroNotConnectedError(Exception):
    """Raised when Xero is not connected."""


class XeroContactService:
    """Manages the mapping between LivMan Owners and Xero Contacts."""

    @staticmethod
    def ensure_contact_exists(owner, client=None, conn=None):
        """Get or create a Xero Contact for this Owner.

        ``client``: a shared XeroClient (a bulk push passes one, so a new
        client is not built for every invoice).

        Returns the xero_contact_id (str).
        """
        conn = conn or XeroConnection.get_connection()
        client = client or XeroClient(conn)
        tenant_id = conn.xero_tenant_id

        # 1. Check local mapping first. A mapping from another Xero
        #    organisation is no use here. With one account it is left from
        #    before: drop it. With more, it can be another account's.
        mapping = XeroContactMapping.objects.filter(owner=owner, xero_tenant_id__in=conn.tenant_ids).first()
        if mapping is not None:
            return mapping.xero_contact_id
        if not XeroConnection.objects.exclude(pk=conn.pk).exists():
            XeroContactMapping.objects.filter(owner=owner).delete()

        # 2. Search Xero by name
        existing = client.find_contact_by_name(owner.name)
        if existing:
            # Two local owners with the same name would map to the same Xero
            # contact — the unique constraint on xero_contact_id turns that
            # into an IntegrityError mid-push. Fail with a message that says
            # what to actually do about it.
            clash = XeroContactMapping.objects.filter(
                xero_contact_id=existing['ContactID'],
            ).exclude(owner=owner).select_related('owner').first()
            if clash:
                raise XeroAPIError(
                    f"Xero contact '{existing['Name']}' is already mapped to "
                    f"owner '{clash.owner.name}'. Two owners share this name "
                    "— rename one (e.g. add an initial) in both systems, "
                    "then push again."
                )
            XeroContactMapping.objects.create(
                owner=owner,
                xero_contact_id=existing['ContactID'],
                xero_contact_name=existing['Name'],
                xero_tenant_id=tenant_id,
            )
            return existing['ContactID']

        # 3. Create new contact in Xero
        address_lines = _parse_address_lines(owner.address)
        contact_data = {
            'Name': owner.name,
            'EmailAddress': owner.billing_email or '',
            'Phones': [],
            'Addresses': [{
                'AddressType': 'POBOX',
                'AddressLine1': address_lines[0],
                'AddressLine2': address_lines[1],
                'AddressLine3': address_lines[2],
                'AddressLine4': address_lines[3],
            }],
        }
        if owner.phone:
            contact_data['Phones'].append({
                'PhoneType': 'DEFAULT',
                'PhoneNumber': owner.phone,
            })

        created = client.create_contact(contact_data)
        XeroContactMapping.objects.create(
            owner=owner,
            xero_contact_id=created['ContactID'],
            xero_contact_name=created['Name'],
            xero_tenant_id=tenant_id,
        )
        logger.info('Created Xero contact for %s: %s', owner.name, created['ContactID'])
        return created['ContactID']


def build_xero_invoice_payload(invoice, xero_contact_id):
    """Build Xero API invoice JSON from a LivMan invoice.

    Mirrors the field mapping from invoicing/utils.py:invoice_to_xero_rows
    but in Xero JSON API format instead of CSV.
    """
    # Tax type follows the invoice's snapshotted VAT rate so Xero's computed
    # total (net lines + VAT) always matches the invoice the owner saw.
    # OUTPUT2 is Xero's 20% code — refuse any other non-zero rate rather
    # than push a total that disagrees with what the owner was invoiced.
    if invoice.vat_rate > 0 and invoice.vat_rate != Decimal('20'):
        raise XeroAPIError(
            f'Invoice {invoice.invoice_number} has VAT rate '
            f'{invoice.vat_rate}% — only 0% and 20% map to Xero tax codes.'
        )
    tax_type = 'OUTPUT2' if invoice.vat_rate > 0 else 'NONE'

    # The owner's account_code is a customer reference, not a GL code — it
    # goes in Reference below. Revenue always posts to the sales account,
    # matching the CSV export's *AccountCode.
    account_code = sales_account_code(invoice)

    line_items = []
    for item in invoice.line_items.select_related('horse', 'charge').order_by(
        'line_type', 'description'
    ):
        # Xero derives each line's amount as Quantity x UnitAmount. For livery
        # lines, quantity/unit_price are days/full-daily-rate, whose product is
        # the FULL charge — not this owner's (possibly fractional) share. The
        # correct amount owed is the already-split line_total, so push it as a
        # single unit to guarantee the Xero figure matches the invoice.
        line_total = item.line_total
        if line_total is None:
            line_total = (item.quantity * item.unit_price).quantize(Decimal('0.01'))
        line_items.append({
            'Description': item.description_with_horse,
            'Quantity': '1',
            'UnitAmount': str(line_total),
            'AccountCode': account_code,
            'TaxType': tax_type,
            '_net': line_total,
        })

    # Xero rounds VAT per line; the app computes it once on the subtotal.
    # Three £33.33 lines → £20.01 in Xero vs £20.00 locally, and the totals
    # disagree by a penny. Distribute the invoice's actual VAT across the
    # lines (rounded per line, remainder on the last line) and send explicit
    # TaxAmounts so Xero's total always equals the invoice the owner saw.
    if tax_type != 'NONE' and line_items:
        rate = invoice.vat_rate / Decimal('100')
        allocated = Decimal('0.00')
        for item in line_items[:-1]:
            tax = (item['_net'] * rate).quantize(Decimal('0.01'))
            item['TaxAmount'] = str(tax)
            allocated += tax
        line_items[-1]['TaxAmount'] = str(invoice.vat_amount - allocated)
    for item in line_items:
        del item['_net']

    return {
        'Type': 'ACCREC',
        'Contact': {'ContactID': xero_contact_id},
        'InvoiceNumber': invoice.invoice_number,
        # The customer's PO number when there is one: their accounts team
        # matches on it. Otherwise the owner's account code, as before.
        'Reference': invoice.accounting_reference,
        # London date, not UTC — an invoice created 00:30 BST on the 1st must
        # not land in the previous month's VAT period in Xero.
        'Date': timezone.localtime(invoice.created_at).strftime('%Y-%m-%d'),
        'DueDate': invoice.due_date_if_sent_today().strftime('%Y-%m-%d'),
        'LineItems': line_items,
        'CurrencyCode': 'GBP',
        'Status': 'DRAFT',
        'LineAmountTypes': 'Exclusive',
    }


def push_invoice_to_xero(invoice, client=None):
    """Push a single invoice to Xero.

    The Xero round-trips (contact lookup, possible token refresh, invoice
    POST) run *outside* any database transaction. They used to sit inside
    an atomic block holding the invoice row lock, which had two bad
    effects: the lock was held across up to four HTTP calls, and — worse —
    a token refresh triggered mid-push saved its rotated refresh token
    into a savepoint that the block rolled back when the POST then failed
    (duplicate number, validation error). Xero had already invalidated the
    old refresh token, so the connection was dead until someone
    reconnected.

    Concurrency is instead handled by Xero's Idempotency-Key (a repeat POST
    for the same invoice returns the original result) plus a short locked
    read-modify-write of the sync record at the end, so two racing pushes
    converge on one PUSHED record. The key includes the sync record's
    push_round, which goes up after Xero's final "no" (a 4xx, or the draft
    deleted or voided there): a repeat of the same key would only replay
    that old answer.

    Returns the XeroInvoiceSync record.
    Raises XeroNotConnectedError, XeroTokenExpiredError, or XeroAPIError.
    """
    from django.db import transaction

    from invoicing.models import Invoice

    # One client for a whole bulk push when the caller passes one.
    conn = XeroConnection.for_business(invoice.business)
    client = client or XeroClient(conn)
    if not conn.is_connected:
        whose = f' for {invoice.business}' if invoice.business else ''
        raise XeroNotConnectedError(f'Xero is not connected{whose}. Please connect first.')

    existing_sync = XeroInvoiceSync.objects.filter(invoice=invoice).first()
    if (
        existing_sync
        and existing_sync.sync_status == XeroInvoiceSync.SyncStatus.PUSHED
        and existing_sync.xero_tenant_id in conn.tenant_ids
    ):
        return existing_sync
    push_round = existing_sync.push_round if existing_sync else 0

    # Paid on an invoice that was made by hand in Xero (found.py): a push
    # would put the same sale in Xero twice.
    by_hand = invoice.payments.filter(credit__source='xero_invoice').select_related('credit').first()
    if by_hand:
        raise XeroAPIError(
            f'Not sent: {invoice.invoice_number} is matched to {by_hand.credit.reference}, which is in Xero already.'
        )

    try:
        # 1. Ensure contact exists
        contact_id = XeroContactService.ensure_contact_exists(invoice.owner, client=client, conn=conn)

        # 2. Build payload
        payload = build_xero_invoice_payload(invoice, contact_id)

        # 3. Push to Xero (idempotent per invoice)
        xero_invoice = client.create_invoice(
            payload,
            idempotency_key=XeroInvoiceSync.idempotency_key(invoice.pk, push_round),
        )
    except XeroAPIError as error:
        # XeroAuthError / XeroTokenExpiredError are XeroAPIError subclasses.
        # A 4xx other than 401 (auth) and 429 (rate limit) is Xero's final
        # answer to this request: the next push needs a new key.
        refused = (
            error.status_code is not None
            and 400 <= error.status_code < 500
            and error.status_code not in (401, 429)
        )
        _record_push_error(invoice, str(error), new_round=refused)
        raise

    # 4. Record sync state under a lock so a racing push cannot leave two
    #    records or overwrite a PUSHED one with stale data.
    now = timezone.now()
    with transaction.atomic():
        Invoice.objects.select_for_update().get(pk=invoice.pk)
        sync, _created = XeroInvoiceSync.objects.get_or_create(invoice=invoice)
        sync.xero_invoice_id = xero_invoice['InvoiceID']
        sync.xero_invoice_number = xero_invoice.get('InvoiceNumber', '')
        sync.sync_status = XeroInvoiceSync.SyncStatus.PUSHED
        sync.xero_status = xero_invoice.get('Status') or 'DRAFT'  # pushed as a draft
        sync.last_pushed_at = now
        sync.error_message = ''
        sync.xero_tenant_id = conn.xero_tenant_id
        sync.save()
    return sync


def _record_push_error(invoice, message, new_round=False):
    """Write (or update) the sync record for a failed push.

    ``new_round``: Xero refused this push for good, so the next push must
    use a new Idempotency-Key.
    """
    from django.db.models import F

    sync, created = XeroInvoiceSync.objects.get_or_create(
        invoice=invoice,
        defaults={
            'sync_status': XeroInvoiceSync.SyncStatus.ERROR,
            'error_message': message,
            'push_round': 1 if new_round else 0,
        },
    )
    if not created and sync.sync_status != XeroInvoiceSync.SyncStatus.PUSHED:
        XeroInvoiceSync.objects.filter(pk=sync.pk).update(
            sync_status=XeroInvoiceSync.SyncStatus.ERROR,
            error_message=message,
            push_round=F('push_round') + (1 if new_round else 0),
        )


def _xero_date(value):
    """A Xero date: "/Date(1763596800000+0000)/" or "2026-11-20T00:00:00".
    None when it cannot be read."""
    import re
    from datetime import date, datetime, timezone as dt_timezone

    if not value:
        return None
    match = re.match(r'/Date\((-?\d+)', str(value))
    if match:
        return datetime.fromtimestamp(int(match.group(1)) / 1000, tz=dt_timezone.utc).date()
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def record_xero_payments(invoice, xero_invoice):
    """Bring the invoice's payments in line with the payments Xero lists.

    Call it inside a transaction with the invoice locked. For each live
    Xero payment (by its PaymentID):

    * already linked here: nothing to do;
    * staff recorded the same payment here (same amount, not yet linked,
      not from Xero): link that payment, do not add a second one;
    * otherwise: record it, capped at what is still owed, so a payment
      that staff also recorded with another amount cannot take the
      invoice past its total.

    A payment that was taken from Xero and is no longer listed there (it
    was removed or voided in Xero) is voided here. A staff payment that
    was linked to it is only unlinked. Returns how many were recorded.
    """
    from decimal import Decimal, InvalidOperation

    from invoicing.models import Payment

    listed = xero_invoice.get('Payments')
    live = []
    for item in listed or []:
        payment_id = str(item.get('PaymentID') or '').strip()
        if not payment_id or item.get('Status') in ('DELETED', 'VOIDED'):
            continue
        try:
            amount = Decimal(str(item.get('Amount'))).quantize(Decimal('0.01'))
        except (InvalidOperation, TypeError):
            continue
        if amount > 0:
            live.append((payment_id, amount, item))
    live_ids = {payment_id for payment_id, _, _ in live}

    changed = False
    if listed is not None:
        gone = Payment.all_objects.filter(invoice=invoice, xero_payment_id__isnull=False).exclude(
            xero_payment_id__in=live_ids,
        )
        for payment in gone:
            if payment.method == Payment.Method.XERO and not payment.is_voided:
                payment.voided_at = timezone.now()
                payment.void_reason = 'Removed or voided in Xero'
                payment.xero_payment_id = None
                payment.save(update_fields=['voided_at', 'void_reason', 'xero_payment_id'])
            else:
                payment.xero_payment_id = None
                payment.save(update_fields=['xero_payment_id'])
            changed = True

    made = 0
    for payment_id, amount, item in live:
        if Payment.all_objects.filter(xero_payment_id=payment_id).exists():
            continue
        same = (
            invoice.payments.filter(xero_payment_id__isnull=True, amount=amount)
            .exclude(method__in=[Payment.Method.XERO, Payment.Method.CREDIT_NOTE])
            # Credit that Xero knows as credit is not this payment. Credit
            # that staff added by hand can be.
            .exclude(credit__xero_id__isnull=False)
            .order_by('date', 'pk').first()
        )
        if same is not None:
            same.xero_payment_id = payment_id
            same.save(update_fields=['xero_payment_id'])
            continue
        invoice.refresh_from_db()
        amount = min(amount, invoice.balance_due)
        if amount <= 0:
            logger.warning(
                'Xero payment %s on invoice %s not recorded: the invoice is already paid here.',
                payment_id, invoice.pk,
            )
            continue
        Payment.objects.create(
            invoice=invoice, amount=amount, method=Payment.Method.XERO,
            date=_xero_date(item.get('Date')) or timezone.localdate(),
            reference=(item.get('Reference') or 'Payment in Xero')[:100],
            xero_payment_id=payment_id,
        )
        made += 1
    if made or changed:
        invoice.refresh_payment_status()
    return made


def check_xero_invoice_status(sync, client=None, xero_invoice=None):
    """Check Xero for updated invoice status.

    Records the payments Xero lists (part payments too), and marks the
    local invoice paid when Xero reports PAID. Returns the updated sync
    record.
    """
    from django.db import transaction

    from core.models import Owner
    from invoicing import credit as client_credit
    from invoicing.models import Invoice, Payment
    from notifications import centre

    from .credits import read_invoice_credits

    # The nightly sweep passes one client for every invoice.
    # ``xero_invoice``: read already (found.py).
    if xero_invoice is None:
        client = client or XeroClient(XeroConnection.for_business(sync.invoice.business))
        xero_invoice = client.get_invoice(sync.xero_invoice_id)

    xero_status = xero_invoice.get('Status', '')
    now = timezone.now()
    sync.last_status_check_at = now
    sync.xero_status = xero_status[:20]

    if xero_status == 'PAID':
        sync.sync_status = XeroInvoiceSync.SyncStatus.PAID_IN_XERO
        # Update local invoice if not already paid. Locked and re-read: two
        # checks at once (two staff on the page, or the nightly sweep) each
        # recorded the full balance as a payment. Xero's own payments go
        # in first, each with its date; a balancing payment covers the
        # rest (a credit note or an overpayment in Xero).
        with transaction.atomic():
            # The owner first: client credit is used under the owner's lock.
            Owner.objects.select_for_update().get(pk=sync.invoice.owner_id)
            invoice = Invoice.objects.select_for_update().get(pk=sync.invoice_id)
            if invoice.status in (
                Invoice.Status.SENT, Invoice.Status.OVERDUE, Invoice.Status.DRAFT,
            ):
                read_invoice_credits(invoice, xero_invoice)
                client_credit.drop_unconfirmed(invoice)
                record_xero_payments(invoice, xero_invoice)
                invoice.refresh_from_db()
                if invoice.status != Invoice.Status.PAID:
                    invoice.mark_as_paid(method='xero', reference='Reported paid by Xero')
        sync.invoice = invoice
    elif xero_status == 'AUTHORISED':
        sync.sync_status = XeroInvoiceSync.SyncStatus.PUSHED
        # Part payments made in Xero: the invoice stays open here, with
        # less to pay, and the reminders follow the new balance.
        with transaction.atomic():
            Owner.objects.select_for_update().get(pk=sync.invoice.owner_id)
            invoice = Invoice.objects.select_for_update().get(pk=sync.invoice_id)
            if invoice.status != Invoice.Status.CANCELLED:
                read_invoice_credits(invoice, xero_invoice)
                invoice.refresh_from_db()
            # PAID too: a payment removed in Xero opens the invoice again.
            if invoice.status in (Invoice.Status.SENT, Invoice.Status.OVERDUE, Invoice.Status.PAID):
                record_xero_payments(invoice, xero_invoice)
        sync.invoice = invoice
    elif xero_status == 'VOIDED':
        sync.sync_status = XeroInvoiceSync.SyncStatus.ERROR
        sync.error_message = 'Invoice voided in Xero'
        sync.push_round += 1
        # Mirror the void locally — a SENT/OVERDUE local copy of a voided
        # Xero invoice keeps emailing the owner overdue reminders forever.
        # Locked and re-read, as for PAID above: the nightly sweep loads
        # every invoice first, so one paid here since then came as unpaid.
        with transaction.atomic():
            invoice = Invoice.objects.select_for_update().get(pk=sync.invoice_id)
            if invoice.payments.exclude(method=Payment.Method.CREDIT).exists():
                # The same rule as the edit form: an invoice with money on it
                # is not cancelled. The payment would drop off the statement,
                # and the charges would be billed again.
                sync.error_message = (
                    'Invoice voided in Xero. It has payments or credit notes '
                    'here, so it is not cancelled'
                )
                centre.after_commit(
                    centre.xero_problem, f'{invoice.invoice_number} was voided',
                    f'{invoice.invoice_number} has payments or credit notes in EquiTab, so it is not '
                    'cancelled here. To cancel it, void them first.',
                )
            elif invoice.status in (
                Invoice.Status.DRAFT, Invoice.Status.SENT, Invoice.Status.OVERDUE,
            ):
                invoice.status = Invoice.Status.CANCELLED
                invoice.save(update_fields=['status'])
                released = invoice.release_extra_charges()
                sync.error_message = (
                    'Invoice voided in Xero — local invoice cancelled to match'
                    + (f'; {released} charge(s) released for re-billing'
                       if released else '')
                )
        sync.invoice = invoice
    elif xero_status == 'DELETED':
        # A deleted Xero draft: the push no longer exists on their side.
        # Without this branch the badge said "Pushed to Xero" forever and
        # the nightly sweep polled a ghost.
        sync.sync_status = XeroInvoiceSync.SyncStatus.ERROR
        sync.error_message = (
            'Invoice draft deleted in Xero — push again if it should exist'
        )
        # A new key, or "push again" replays the deleted draft's response.
        sync.push_round += 1

    sync.save()
    return sync
