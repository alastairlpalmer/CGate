"""Invoices made by hand in Xero, and the money paid on them.

A yard can send its own invoice from Xero, and the client pays that one.
EquiTab did not push it, so nothing links the two, and EquiTab went on
asking for money that was already paid. The nightly check now reads the
client's sales invoices in Xero that EquiTab does not know:

* The same invoice as one here (``same_invoice``): the two are linked, as
  if EquiTab had pushed it. Its payments then come in by themselves.
* Its reference names invoices here, and what was paid is exactly what they
  owe: the money goes on them.
* Anything else that has money on it: staff decide on the client's page. It
  can be for an invoice here, credit for the next one, or a sale that has
  nothing to do with EquiTab. Until then no overdue reminder goes to the
  client (notifications.tasks) and nothing is taken off by itself.

With two Xero accounts, a client can pay the wrong business. The first two
rules use only invoices of the business whose account it is. For another
business's invoice, staff always decide.

A paid invoice from before the client's first invoice here is only kept for
the client's payment history (``keep_for_history``): it is set aside, and is
not credit.

This needs only the invoice permission that every connection has.
"""

import re
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Min
from django.urls import reverse
from django.utils import timezone

from core.models import Owner
from invoicing import credit as client_credit
from invoicing.models import ClientCredit, Invoice

from .models import XeroConnection, XeroFoundInvoice, XeroInvoiceSync

ZERO = Decimal('0.00')
# Two invoices for the same amount are the same invoice only when they are
# this close: a client can have the same livery bill every month.
SAME_INVOICE_DAYS = 14
# How far back the payment history goes, or to the first invoice here.
HISTORY_DAYS = 365
LINKED = [XeroInvoiceSync.SyncStatus.PUSHED, XeroInvoiceSync.SyncStatus.PAID_IN_XERO]


def _day(item):
    from .services import _xero_date
    return _xero_date(item.get('Date') or item.get('DateString'))


def paid_on(item) -> Decimal:
    """The money paid on a Xero invoice (not the credit put on it)."""
    from .credits import _money

    payments = item.get('Payments')
    if payments:
        return sum((_money(p.get('Amount')) for p in payments
                    if p.get('Status') not in ('DELETED', 'VOIDED')), ZERO)
    return _money(item.get('AmountPaid'))


def parts_of(item) -> list:
    """Each payment on a Xero invoice, oldest first (ClientCredit.parts)."""
    from .credits import _money

    return sorted([day.isoformat(), str(_money(p.get('Amount')))]
                  for p in item.get('Payments') or [] if (day := _payment_day(p)))


def named_invoices(text, owner, business=None):
    """The client's invoices from ``business`` whose numbers are in ``text``.

    The whole number (INV00072), or its digits with three or more of them,
    as people type it ("re invoice 0072/0001").
    """
    if not text:
        return []
    words = {w.upper() for w in re.findall(r'[A-Za-z0-9-]+', text)}
    digits = {int(d) for d in re.findall(r'(?<!\d)\d{3,}(?!\d)', text)}
    found = []
    for invoice in owner.invoices.filter(business=business).exclude(
            status__in=Invoice.NOT_OWED).order_by('period_start', 'pk'):
        tail = re.search(r'(\d+)$', invoice.invoice_number)
        if invoice.invoice_number.upper() in words or (tail and int(tail.group(1)) in digits):
            found.append(invoice)
    return found


def same_invoice(item, owner, business=None):
    """The one invoice here that this Xero invoice is, or None if not sure."""
    from .credits import _money

    total, day = _money(item.get('Total')), _day(item)
    named = {i.pk for i in named_invoices(item.get('Reference'), owner, business)}
    number = (item.get('InvoiceNumber') or '').upper()
    # The number is the same when the yard imported EquiTab's CSV.
    ours = owner.invoices.filter(business=business)
    exact = {i.pk for i in ours if i.invoice_number.upper() == number}
    rows = ours.exclude(status__in=Invoice.NOT_OWED).filter(total=total).exclude(
        xero_sync__sync_status__in=LINKED)
    sure = [i for i in rows if i.pk in named or i.pk in exact]
    if not sure and not named:
        sure = [i for i in rows if day and abs(timezone.localtime(i.created_at).date() - day)
                <= timedelta(days=SAME_INVOICE_DAYS)]
    return sure[0] if len(sure) == 1 else None


# More new payments to check than this in one read: one notification.
GROUP_OVER = 3


def sync_found_invoices(client, owner=None, contacts=(), conn=None, owners=None, unmatched=None, pushed=None) -> int:
    """Read the sales invoices in Xero that EquiTab did not push. Returns
    how many payments staff must look at.

    ``unmatched``: a set that gets the names with payments and no owner here.
    ``pushed``: a dict that gets the invoices that EquiTab knows, by id.
    """
    from .contacts import Owners

    conn = conn or XeroConnection.get_connection()
    owners = owners or Owners(conn)
    # Only from each client's first invoice here: what they paid before
    # EquiTab was in use is not for its invoices. The first from any
    # business: the money can be in the wrong account.
    starts = dict(Invoice.objects.exclude(status__in=Invoice.NOT_OWED).values_list('owner')
                  .annotate(first=Min('period_start')).values_list('owner', 'first'))
    if owner is not None:
        starts = {pk: day for pk, day in starts.items() if pk == owner.pk}
    known = set(XeroInvoiceSync.objects.exclude(xero_invoice_id='').filter(
        sync_status__in=LINKED).values_list('xero_invoice_id', flat=True))
    whose_is, seen, to_check, new, found = {}, set(), 0, [], []
    since = min([timezone.localdate() - timedelta(days=HISTORY_DAYS), *starts.values()])
    try:
        for item in client.sales_invoices(since, list(contacts)):
            xero_id = item.get('InvoiceID')
            contact = item.get('Contact') or {}
            seen.add(xero_id)
            if pushed is not None and xero_id in known:
                pushed[xero_id] = item
            if xero_id in known or item.get('Type') != 'ACCREC' or item.get('CurrencyCode') not in (None, '', 'GBP'):
                continue
            key = contact.get('ContactID')
            if key not in whose_is:
                whose_is[key] = owner or owners.find(contact)
            whose, day = whose_is[key], _day(item)
            if whose is None:
                if unmatched is not None and paid_on(item) > 0:
                    unmatched.add((contact.get('Name') or '').strip() or 'No name')
                continue
            found.append((item, whose, day))
            if whose.pk not in starts or (day and day < starts[whose.pk]):
                if keep_for_history(item, whose, conn):
                    continue
            to_check += save_found(item, whose, conn, new)
        # Voided in Xero, or not on the list for another reason.
        missing = ClientCredit.objects.filter(
            source=ClientCredit.Source.INVOICE, voided_at__isnull=True, remaining__gt=0,
            business=conn.business).exclude(xero_id__in=seen)
        if owner is not None:
            missing = missing.filter(owner=owner)
        for credit in missing.select_related('owner'):
            save_found(client.get_invoice(credit.xero_id), credit.owner, conn)
        _keep_found(found, conn, owner)
    finally:
        # Also when Xero fails half way: next time they are not new.
        _tell_new(new)
    return to_check


@transaction.atomic
def _keep_found(found, conn, owner=None):
    """Write the list of invoices that only Xero has (XeroFoundInvoice)."""
    from .credits import _money

    # save_found can have linked one just now: then EquiTab knows it.
    linked = set(XeroInvoiceSync.objects.filter(
        sync_status__in=LINKED, xero_invoice_id__in=[item['InvoiceID'] for item, _, _ in found],
    ).values_list('xero_invoice_id', flat=True))
    old = XeroFoundInvoice.objects.filter(business=conn.business)
    (old if owner is None else old.filter(owner=owner)).delete()
    rows = {item['InvoiceID']: (item, whose, day) for item, whose, day in found if day}
    XeroFoundInvoice.objects.filter(xero_id__in=rows).delete()
    XeroFoundInvoice.objects.bulk_create(XeroFoundInvoice(
        owner=whose, business=conn.business, xero_id=xero_id, date=day, total=_money(item.get('Total')),
        number=(item.get('InvoiceNumber') or '')[:100], reference=(item.get('Reference') or '')[:255],
        is_paid=item.get('Status') == 'PAID',
    ) for xero_id, (item, whose, day) in rows.items() if xero_id not in linked)
    if owner is None:
        conn.found_read_at = timezone.now()
        XeroConnection.objects.filter(pk=conn.pk).update(found_read_at=conn.found_read_at)


def _tell_new(credits):
    """Payments that staff must check: one notification for each, or one for
    all of them when a read finds many."""
    from notifications import centre

    if len(credits) > GROUP_OVER:
        centre.notify(
            centre.Category.MONEY, kind='payment_problem',
            title=f'Check {len(credits)} payments from Xero',
            body='Match each payment to an invoice, or keep it as credit.',
            url=reverse('xero_payments'),
            dedupe_key=f'xero-found-many-{max(c.pk for c in credits)}', feature='invoices',
        )
        return
    for credit in credits:
        account = XeroConnection.account_names().get(credit.business_id)
        centre.notify(
            centre.Category.MONEY, kind='payment_problem',
            title=f'Check a payment from {credit.owner.name}',
            body=f'£{credit.amount} was paid in Xero{f" ({account})" if account else ""} on {credit.reference}. Match it to an invoice, or keep it as credit.',
            url=reverse('owner_detail', args=[credit.owner_id]) + '#owner-credit',
            dedupe_key=f'xero-found-{credit.pk}', feature='invoices',
        )


@transaction.atomic
def keep_for_history(item, owner, conn) -> bool:
    """Keep a payment from before EquiTab, set aside. False when staff have
    said that it is for an invoice here."""
    owner = Owner.objects.select_for_update().get(pk=owner.pk)
    credit = ClientCredit.objects.filter(xero_id=item['InvoiceID']).first()
    if credit is not None and credit.voided_at is None:
        return False
    paid, day = paid_on(item), _paid_day(item)
    if paid <= 0:
        if credit is not None:
            credit.delete()
        return True
    if credit is None:
        credit = ClientCredit(
            owner=owner, source=ClientCredit.Source.INVOICE, xero_id=item['InvoiceID'], business=conn.business,
            voided_at=timezone.now(), reference=(item.get('InvoiceNumber') or '')[:100],
            notes=item.get('Reference') or '')
    parts = parts_of(item)
    if (credit.amount, credit.date, credit.parts) != (paid, day, parts):
        credit.amount = credit.remaining = paid
        credit.date, credit.parts = day, parts
        credit.save()
    return True


@transaction.atomic
def save_found(item, owner, conn, found=None) -> int:
    """Link, use or keep one Xero invoice. Returns 1 when staff must look.
    ``found``: a list that gets the credit when it is new to them."""
    from notifications import centre

    from .services import check_xero_invoice_status

    owner = Owner.objects.select_for_update().get(pk=owner.pk)
    credit = ClientCredit.objects.filter(xero_id=item['InvoiceID']).first()
    if credit is not None and credit.voided_by_id:
        # Staff said that it is not for EquiTab. It is still in the history.
        if credit.parts is None:
            credit.parts = parts_of(item)
            credit.save(update_fields=['parts'])
        return 0
    # Kept for the history before the client had an invoice here.
    woken = credit is not None and credit.voided_at is not None
    if woken:
        credit.voided_at, credit.to_check = None, True
    live = item.get('Status') in ('AUTHORISED', 'PAID')

    if live and (credit is None or credit.to_check):
        invoice = same_invoice(item, owner, conn.business)
        if invoice is not None:
            if credit is not None:
                credit.delete()
            sync, _ = XeroInvoiceSync.objects.get_or_create(invoice=invoice)
            sync.xero_invoice_id = item['InvoiceID']
            sync.xero_invoice_number = item.get('InvoiceNumber') or ''
            sync.xero_tenant_id = conn.xero_tenant_id
            sync.sync_status = XeroInvoiceSync.SyncStatus.PUSHED
            sync.error_message = ''
            sync.save()
            check_xero_invoice_status(sync, xero_invoice=item)
            return 0

    paid = paid_on(item) if live else ZERO
    if credit is None:
        if paid <= 0:
            return 0
        credit = ClientCredit(
            owner=owner, source=ClientCredit.Source.INVOICE, xero_id=item['InvoiceID'], to_check=True,
            business=conn.business)
    credit.date = _paid_day(item, credit.date)
    credit.amount = paid or credit.amount
    credit.remaining = paid
    credit.parts = parts_of(item)
    credit.reference = (item.get('InvoiceNumber') or '')[:100]
    credit.notes = item.get('Reference') or ''
    new = woken or credit.pk is None
    if paid <= 0 and not credit.uses.exists():
        credit.delete()
        return 0
    credit.save()

    if credit.to_check:
        named = [i for i in named_invoices(credit.notes, owner, credit.business)
                 if i.status in client_credit.OPEN and i.balance_due > 0]
        if named and sum(i.balance_due for i in named) == paid:
            client_credit.settle(credit, named)
            return 0
        if new and found is not None:
            found.append(credit)
        return 1
    issued = client_credit.fix_overdrawn(credit)
    if issued:
        centre.after_commit(
            centre.xero_problem, f'check the payment from {owner.name}',
            f"{', '.join(issued)} uses money from {credit.reference}, but Xero shows less paid there now.",
        )
    return 0


def _paid_day(item, otherwise=None):
    days = [d for d in map(_payment_day, item.get('Payments') or []) if d]
    return max(days) if days else otherwise or _day(item) or timezone.localdate()


def _payment_day(payment):
    from .services import _xero_date
    if payment.get('Status') in ('DELETED', 'VOIDED'):
        return None
    return _xero_date(payment.get('Date'))
