"""Client credit from Xero (invoicing/credit.py has the rules).

Three things in Xero give a client credit: an overpayment, a prepayment
and a credit note. Each has a RemainingCredit, and a list of the invoices
it was put on (Allocations). The nightly check reads the open ones, and
staff can read one client's from the client's page.

Xero cannot tell us about money that is only on a bank line there: it
becomes credit when the bookkeeper records it as an overpayment or a
prepayment for the client.

Credit notes come with the invoice permission. Overpayments and
prepayments need ``accounting.payments.read``, which Connect asks for since
December 2026: a yard that connected before then must connect again once.
"""

import logging
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from core.models import Owner
from invoicing import credit as client_credit
from invoicing.models import ClientCredit, Invoice, Payment

from .client import XeroClient, token_scopes
from .found import sync_found_invoices
from .models import XeroConnection, XeroContactMapping, XeroInvoiceSync

logger = logging.getLogger(__name__)

ZERO = Decimal('0.00')
Source = ClientCredit.Source

# Endpoint, the id's name, and the types that are the client's money (the
# others are the yard's, with its suppliers).
KINDS = {
    Source.CREDIT_NOTE: ('CreditNotes', 'CreditNoteID', {'ACCRECCREDIT'}),
    Source.OVERPAYMENT: ('Overpayments', 'OverpaymentID', {'RECEIVE-OVERPAYMENT', 'AROVERPAYMENT'}),
    Source.PREPAYMENT: ('Prepayments', 'PrepaymentID', {'RECEIVE-PREPAYMENT', 'ARPREPAYMENT'}),
}
PAYMENT_SCOPES = {'accounting.payments', 'accounting.payments.read',
                  'accounting.transactions', 'accounting.transactions.read'}


def can_read_payments(conn) -> bool:
    """False for a yard that must connect again to share overpayments."""
    return conn.is_connected and bool(PAYMENT_SCOPES & token_scopes(conn.access_token))


def _money(value) -> Decimal:
    try:
        return Decimal(str(value)).quantize(Decimal('0.01'))
    except (InvalidOperation, TypeError):
        return ZERO


def sync_owner_credits(owner) -> dict:
    """Read one client's credit from each connected Xero account.

    ``unmatched`` names the client only when no account has them.
    """
    results = [sync_client_credits(owner=owner, conn=conn) for conn in XeroConnection.connected()]
    return {
        'credits': sum(r['credits'] for r in results),
        'to_check': sum(r['to_check'] for r in results),
        'unmatched': [owner.name] if all(r['unmatched'] for r in results) else [],
    }


def sync_client_credits(client=None, owner=None, conn=None) -> dict:
    """Read the open client credit in one Xero account (``conn``; None: the
    main business's), for the yard or for one client.

    It also reads the invoices made by hand in Xero (found.py). Returns
    ``{'credits': n, 'to_check': n, 'unmatched': [contact names]}``. Raises
    XeroAPIError, as the other calls do.
    """
    conn = conn or XeroConnection.get_connection()
    client = client or XeroClient(conn)
    kinds = [Source.CREDIT_NOTE]
    if can_read_payments(conn):
        kinds += [Source.OVERPAYMENT, Source.PREPAYMENT]
    contact_id = ''
    if owner is not None:
        contact_id = _contact_id(owner, client, conn)
        if not contact_id:
            return {'credits': 0, 'to_check': 0, 'unmatched': [owner.name]}

    count, unmatched = 0, set()
    for kind in kinds:
        endpoint, id_name, types = KINDS[kind]
        seen = set()
        for item in client.open_credits(endpoint, contact_id):
            if item.get('Type') not in types or item.get('CurrencyCode') not in (None, '', 'GBP'):
                continue
            seen.add(item.get(id_name))
            whose = owner or _owner_for(item.get('Contact') or {}, conn)
            if whose is None:
                unmatched.add((item.get('Contact') or {}).get('Name') or 'No name')
                continue
            save_credit(kind, item, whose, conn.business)
            count += 1
        # Open here but not open in Xero: used up, refunded or voided there.
        closed = ClientCredit.objects.filter(
            source=kind, xero_id__isnull=False, remaining__gt=0, voided_at__isnull=True, business=conn.business,
        ).exclude(xero_id__in=seen)
        if owner is not None:
            closed = closed.filter(owner=owner)
        for credit in closed.select_related('owner'):
            item = client.get_credit(endpoint, credit.xero_id)
            if item:
                save_credit(kind, item, credit.owner, conn.business)
    to_check = sync_found_invoices(client, owner, contact_id, conn)
    if unmatched:
        logger.info('Xero client credit with no owner here: %s contact(s).', len(unmatched))
    return {'credits': count, 'to_check': to_check, 'unmatched': sorted(unmatched)}


def _contact_id(owner, client, conn) -> str:
    mapping = XeroContactMapping.objects.filter(
        owner=owner, xero_tenant_id__in=conn.tenant_ids).first()
    if mapping is not None:
        return mapping.xero_contact_id
    contact = client.find_contact_by_name(owner.name)
    if not contact or _owner_for(contact, conn) != owner:
        return ''
    return contact['ContactID']


def _owner_for(contact, conn):
    """The owner of a Xero contact: linked before, or the only owner with
    the same name who has no link. The same rule as a push."""
    contact_id = contact.get('ContactID')
    if not contact_id:
        return None
    mapping = XeroContactMapping.objects.filter(
        xero_contact_id=contact_id, xero_tenant_id__in=conn.tenant_ids,
    ).select_related('owner').first()
    if mapping is not None:
        return mapping.owner
    name = (contact.get('Name') or '').strip()
    owners = list(Owner.objects.filter(name__iexact=name)[:2]) if name else []
    if len(owners) != 1 or XeroContactMapping.objects.filter(
            owner=owners[0], xero_tenant_id__in=conn.tenant_ids).exists():
        return None
    XeroContactMapping.objects.create(
        owner=owners[0], xero_contact_id=contact_id, xero_contact_name=name,
        xero_tenant_id=conn.xero_tenant_id,
    )
    return owners[0]


def _find_or_make(kind, item, owner, remaining, business):
    from .services import _xero_date

    xero_id = item[KINDS[kind][1]]
    amount = _money(item.get('Total')) or _money(item.get('AppliedAmount')) or remaining
    reference = str(item.get('CreditNoteNumber') or item.get('Reference') or '')[:100]
    day = _xero_date(item.get('Date')) or timezone.localdate()
    credit = ClientCredit.objects.filter(xero_id=xero_id).first()
    if credit is None and amount > 0 and kind != Source.CREDIT_NOTE:
        # Staff added the same money here before it was in Xero.
        credit = owner.client_credits.filter(
            source=Source.MANUAL, xero_id__isnull=True, voided_at__isnull=True, amount=amount, business=business,
        ).first()
        if credit is not None:
            credit.xero_id, credit.source = xero_id, kind
    if credit is None:
        if amount <= 0:
            return None
        credit = ClientCredit(owner=owner, xero_id=xero_id, source=kind, business=business)
    credit.date, credit.amount = day, amount or credit.amount
    credit.reference = reference or credit.reference
    return credit


@transaction.atomic
def save_credit(kind, item, owner, business=None):
    """Store one credit as Xero has it, with the invoices it was put on."""
    from notifications import centre

    owner = Owner.objects.select_for_update().get(pk=owner.pk)
    gone = item.get('Status') in ('VOIDED', 'DELETED')
    remaining = ZERO if gone else _money(item.get('RemainingCredit'))
    credit = _find_or_make(kind, item, owner, remaining, business)
    if credit is None:
        return None
    credit.remaining = remaining
    credit.save()
    if kind == Source.CREDIT_NOTE:
        _link_our_credit_note(credit, owner)

    if gone or item.get('Allocations') is not None:
        allocated = {}
        for row in [] if gone else item['Allocations']:
            xero_invoice = (row.get('Invoice') or {}).get('InvoiceID')
            if xero_invoice and not row.get('IsDeleted'):
                allocated[xero_invoice] = allocated.get(xero_invoice, ZERO) + _money(row.get('Amount'))
        amounts = {
            s.invoice_id: allocated[s.xero_invoice_id]
            for s in XeroInvoiceSync.objects.filter(xero_invoice_id__in=allocated)
        }
        # Confirmed before, and not on Xero's list now: taken off there.
        for invoice_id in credit.uses.filter(
            voided_at__isnull=True, credit_confirmed__gt=0).values_list('invoice_id', flat=True):
            amounts.setdefault(invoice_id, ZERO)
        for invoice in Invoice.objects.select_for_update().filter(pk__in=amounts).order_by('pk'):
            client_credit.match_allocation(credit, invoice, amounts[invoice.pk])

    issued = client_credit.fix_overdrawn(credit)
    if issued:
        centre.after_commit(
            centre.xero_problem, f'check the credit for {owner.name}',
            f"{', '.join(issued)} uses client credit that is not in Xero now. Void it on the invoice, "
            'or put the credit on that invoice in Xero.',
        )
    if gone:
        credit.voided_at = credit.voided_at or timezone.now()
        credit.save(update_fields=['voided_at'])
    elif remaining > 0:
        client_credit.use_on_drafts(owner)
    return credit


def _link_our_credit_note(credit, owner):
    """A credit note issued here is typed into Xero too. It already lowers
    its invoice here, so Xero's copy is not more credit."""
    if credit.uses.exists():
        return
    ours = Payment.objects.filter(
        invoice__owner=owner, invoice__business=credit.business, method=Payment.Method.CREDIT_NOTE,
        credit__isnull=True, amount=credit.amount,
    )
    use = ours.filter(credit_note_number=credit.reference).first() or ours.order_by('date', 'pk').first()
    if use is not None:
        use.credit = credit
        use.save(update_fields=['credit'])


def read_invoice_credits(invoice, xero_invoice):
    """Bring in the credit that Xero shows on one invoice.

    Call it with the owner and the invoice locked. This needs no extra
    permission: the invoice itself lists the credit that was put on it.
    """
    for kind, (key, id_name, _types) in KINDS.items():
        rows = xero_invoice.get(key)
        if rows is None:
            continue
        listed = {}
        for row in rows:
            amount = _money(row.get('AppliedAmount'))
            if row.get(id_name) and amount > 0:
                listed[row[id_name]] = (row, amount)
        credits = {c.xero_id: c for c in ClientCredit.objects.filter(xero_id__in=listed)}
        for xero_id, (row, amount) in listed.items():
            credit = credits.get(xero_id)
            if credit is None:
                # What is left on it comes from the credit's own record.
                credit = _find_or_make(kind, row, invoice.owner, amount, invoice.business)
                if credit is None:
                    continue
                credit.remaining = ZERO
                credit.save()
            _put_on(credit, invoice, amount)
        dropped = ClientCredit.objects.filter(
            source=kind, uses__invoice=invoice, uses__voided_at__isnull=True, uses__credit_confirmed__gt=0,
        ).exclude(xero_id__in=listed).distinct()
        for credit in dropped:
            _put_on(credit, invoice, ZERO)


def _put_on(credit, invoice, amount):
    change = client_credit.match_allocation(credit, invoice, amount)
    if change:
        # Until the credit itself is read again.
        credit.remaining = max(ZERO, credit.remaining - change)
        credit.save(update_fields=['remaining'])
