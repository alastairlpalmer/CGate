"""Client credit: money a client has paid that is not for one invoice.

The rules:

* A new invoice, and each draft, takes the client's credit off by itself,
  oldest credit first, up to what is owed.
* A sent invoice is not changed by itself, because the client has it
  already. Staff can select "Use credit" on it.
* When an invoice is cancelled or a draft is deleted, its credit goes back.
* Credit is used only on invoices of the business that has the money
  (``business``, core.BillingBusiness). Only staff can use it on another
  business's invoice, when the client paid into the wrong account.
* Xero decides for credit that is in Xero. When Xero allocates it to an
  invoice, the same use shows here once (``match_allocation``).

Lock order: the owner, then the invoice. The owner's lock keeps two uses of
the same credit apart, as it does for invoice creation (InvoiceService).
"""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import ClientCredit, Invoice, Payment

ZERO = Decimal('0.00')
_MONEY = DecimalField(max_digits=12, decimal_places=2)

# Payments that brought no new money in: for the "received" figures. The
# money of a client credit is counted once, on the day it was paid
# (``money_received``).
NOT_RECEIVED = [Payment.Method.CREDIT_NOTE, Payment.Method.CREDIT]
# Payments that are a credit note: issued here, or in Xero.
IS_CREDIT_NOTE = Q(method=Payment.Method.CREDIT_NOTE) | Q(
    method=Payment.Method.CREDIT, credit__source=ClientCredit.Source.CREDIT_NOTE)

OPEN = [Invoice.Status.DRAFT, Invoice.Status.SENT, Invoice.Status.OVERDUE]


def money_received():
    """The credits that are money, for the "received" figures."""
    return ClientCredit.objects.filter(voided_at__isnull=True, to_check=False).exclude(source=ClientCredit.Source.CREDIT_NOTE)


def with_available(queryset=None):
    """Live credits, each with ``available``: what the client can still use."""
    queryset = ClientCredit.objects.all() if queryset is None else queryset
    zero = Value(ZERO, output_field=_MONEY)
    return queryset.filter(voided_at__isnull=True, to_check=False).annotate(available=ExpressionWrapper(
        F('remaining') - Coalesce(
            Sum(F('uses__amount') - F('uses__credit_confirmed'), filter=Q(uses__voided_at__isnull=True),
                output_field=_MONEY), zero),
        output_field=_MONEY,
    ))


ALL = object()


def open_credits(owner, business=ALL):
    """``business``: only this business's (None: the main one)."""
    credits = owner.client_credits.all()
    if business is not ALL:
        credits = credits.filter(business=business)
    return with_available(credits).filter(available__gt=0).order_by('date', 'pk')


def balance(owner, business=ALL) -> Decimal:
    """What the client has in credit now."""
    return sum((c.available for c in open_credits(owner, business)), ZERO)


def balances() -> dict:
    """``{owner pk: credit}`` for every client in credit."""
    totals = {}
    for owner_id, available in with_available().filter(available__gt=0).values_list('owner_id', 'available'):
        totals[owner_id] = totals.get(owner_id, ZERO) + available
    return totals


def _lock(owner_id):
    from core.models import Owner
    return Owner.objects.select_for_update().get(pk=owner_id)


@transaction.atomic
def use_on(invoice, *, automatic=False, only=None) -> Decimal:
    """Take the client's credit off ``invoice``. Returns how much.

    ``only``: use this one credit, from any business.

    ``automatic``: leave out credit that staff took off this invoice.
    """
    owner = _lock(invoice.owner_id)
    locked = Invoice.objects.select_for_update().get(pk=invoice.pk)
    if locked.status not in OPEN or (locked.status == Invoice.Status.DRAFT and locked.is_send_queued):
        return ZERO
    credits = open_credits(owner, locked.business) if only is None else open_credits(owner).filter(pk=only.pk)
    if automatic:
        credits = credits.exclude(pk__in=Payment.all_objects.filter(
            invoice=locked, voided_at__isnull=False, credit__isnull=False,
        ).values('credit'))
    owed = locked.balance_due
    used = ZERO
    for credit in credits:
        amount = min(credit.available, owed - used)
        if amount <= 0:
            break
        Payment.objects.create(
            invoice=locked, date=credit.date, amount=amount, method=Payment.Method.CREDIT,
            reference=credit.payment_reference, credit=credit,
        )
        used += amount
    if used:
        locked.refresh_payment_status()
        invoice.refresh_from_db()
    return used


def use_on_drafts(owner) -> Decimal:
    """Take new credit off the drafts the client already has, oldest first."""
    drafts = owner.invoices.filter(status=Invoice.Status.DRAFT, send_queued_at__isnull=True)
    return sum((use_on(draft, automatic=True) for draft in drafts.order_by('period_start', 'pk')), ZERO)


def release_from(invoice, *, stays=False) -> None:
    """Give an invoice's credit back: it is cancelled, or a draft that goes.

    A draft's uses are deleted, because the database keeps an invoice that
    has payments. On an issued invoice they are voided, for the record.

    ``stays``: the draft is only made again. Credit that staff took off it
    keeps its voided use, so ``use_on`` does not put it back.
    """
    uses = Payment.all_objects.filter(invoice=invoice, method=Payment.Method.CREDIT)
    if invoice.status == Invoice.Status.DRAFT:
        for use in uses.filter(voided_at__isnull=True) if stays else uses:
            use.delete()
        return
    for use in uses.filter(voided_at__isnull=True):
        _give_back(use, use.amount, 'Invoice cancelled')


def _give_back(use, amount, reason) -> None:
    """Take ``amount`` out of a use of credit; void it when nothing is left."""
    if amount >= use.amount:
        use.voided_at = timezone.now()
        use.void_reason = reason
        use.credit_confirmed = ZERO
        use.save(update_fields=['voided_at', 'void_reason', 'credit_confirmed'])
    else:
        use.amount -= amount
        use.save(update_fields=['amount'])


@transaction.atomic
def settle(credit, invoices=()) -> Decimal:
    """Staff (or the invoice numbers) say what a payment found in Xero is
    for: these invoices, and the rest is credit. Returns what is left."""
    owner = _lock(credit.owner_id)
    credit.to_check = False
    credit.save(update_fields=['to_check'])
    for invoice in invoices:
        use_on(invoice, only=credit)
        invoice.refresh_from_db()
        invoice.close_when_matched()
    use_on_drafts(owner)
    return with_available(ClientCredit.objects.filter(pk=credit.pk)).values_list('available', flat=True).get()


@transaction.atomic
def set_aside(credit, user) -> None:
    """A payment found in Xero that is not for EquiTab. It stays in the
    client's payment history."""
    credit.voided_at, credit.voided_by = timezone.now(), user
    credit.save(update_fields=['voided_at', 'voided_by'])


@transaction.atomic
def bring_back(credit) -> None:
    credit.voided_at = credit.voided_by = None
    credit.to_check = True
    credit.save(update_fields=['voided_at', 'voided_by', 'to_check'])


@transaction.atomic
def add_by_hand(owner, form) -> ClientCredit:
    credit = form.save(commit=False)
    credit.owner, credit.business = owner, owner.business
    credit.remaining = credit.amount
    credit.save()
    use_on_drafts(owner)
    return credit


@transaction.atomic
def remove(credit, user) -> str:
    """Remove a credit that staff added by mistake. Returns why not, or ''."""
    owner = _lock(credit.owner_id)
    credit = ClientCredit.objects.get(pk=credit.pk)
    if credit.voided_at:
        return ''
    if credit.xero_id:
        return 'This credit is in Xero. Change it there.'
    live = credit.uses.filter(voided_at__isnull=True).select_related('invoice')
    issued = [use.invoice.invoice_number for use in live if use.invoice.status != Invoice.Status.DRAFT]
    if issued:
        return f"This credit is used on {', '.join(issued)}. Void it there first."
    for use in live:
        use.delete()
    credit.voided_at = timezone.now()
    credit.voided_by = user if getattr(user, 'is_authenticated', False) else None
    credit.save(update_fields=['voided_at', 'voided_by'])
    use_on_drafts(owner)
    return ''


# ── Xero ─────────────────────────────────────────────────────────────────────
# The caller holds the locks (xero_integration/credits.py).

def match_allocation(credit, invoice, allocated) -> Decimal:
    """Make the uses of ``credit`` on ``invoice`` agree with Xero.

    ``allocated``: how much of the credit Xero has put on this invoice (0
    when it was taken off again). Returns the change since the last check.

    * A use made here is confirmed, not added again.
    * A payment or credit note that staff recorded here for the same amount
      becomes the use.
    * Otherwise a use is added, up to what is still owed here.
    * A use that came from Xero goes when Xero takes it off.
    """
    if invoice.status == Invoice.Status.CANCELLED:
        return ZERO
    uses = list(Payment.objects.filter(credit=credit, invoice=invoice).order_by('credit_from_xero', 'pk'))
    before = sum((u.credit_confirmed for u in uses), ZERO)
    missing = allocated - sum((u.amount for u in uses), ZERO)
    changed = False
    if missing > 0:
        same = _recorded_by_staff(credit, invoice, missing)
        if same is not None:
            same.credit = credit
            if same.method != Payment.Method.CREDIT_NOTE:
                # The money is counted as received with the credit.
                same.method = Payment.Method.CREDIT
            same.save(update_fields=['credit', 'method'])
            uses.append(same)
        else:
            amount = min(missing, invoice.balance_due)
            if amount > 0:
                uses.append(Payment.objects.create(
                    invoice=invoice, date=credit.date, amount=amount, method=Payment.Method.CREDIT,
                    reference=credit.payment_reference, credit=credit, credit_from_xero=True,
                ))
                changed = True
    left = allocated
    for use in uses:
        confirmed = min(use.amount, left)
        left -= confirmed
        if use.credit_confirmed != confirmed:
            use.credit_confirmed = confirmed
            use.save(update_fields=['credit_confirmed'])
        if use.credit_from_xero and confirmed < use.amount:
            _give_back(use, use.amount - confirmed, 'Taken off in Xero')
            changed = True
    if changed:
        invoice.refresh_payment_status()
    return min(allocated, sum((u.credit_confirmed for u in uses), ZERO)) - before


def _recorded_by_staff(credit, invoice, amount):
    """The payment (or, for a credit note, the credit note) that staff
    recorded on this invoice for the same amount."""
    M = Payment.Method
    rows = invoice.payments.filter(credit__isnull=True, xero_payment_id__isnull=True, amount=amount)
    if credit.is_money:
        rows = rows.exclude(method__in=[M.CREDIT_NOTE, M.CREDIT, M.ONLINE, M.XERO])
    else:
        rows = rows.filter(method=M.CREDIT_NOTE)
    return rows.order_by('date', 'pk').first()


def drop_unconfirmed(invoice) -> None:
    """Xero says the invoice is paid: credit from Xero that it did not use
    here is still the client's, for another invoice."""
    uses = Payment.objects.filter(
        invoice=invoice, method=Payment.Method.CREDIT, credit__xero_id__isnull=False,
        credit_confirmed__lt=F('amount'),
    ).exclude(credit__source=ClientCredit.Source.INVOICE)
    for use in uses:
        _give_back(use, use.amount - use.credit_confirmed, 'Paid in Xero without this credit')


def fix_overdrawn(credit) -> list[str]:
    """Xero has less left than we used: it was refunded or put on another
    invoice there. Take it off drafts, newest first. Returns the numbers of
    the issued invoices that still count on it."""
    short = -with_available(ClientCredit.objects.filter(pk=credit.pk)).values_list('available', flat=True).get()
    uses = Payment.objects.filter(
        credit=credit, method=Payment.Method.CREDIT, credit_confirmed__lt=F('amount'),
    ).select_related('invoice').order_by('-pk')
    issued = []
    for use in uses:
        if short <= 0:
            break
        if use.invoice.status != Invoice.Status.DRAFT:
            issued.append(use.invoice.invoice_number)
            continue
        amount = min(short, use.amount - use.credit_confirmed)
        if amount == use.amount:
            use.delete()
        else:
            _give_back(use, amount, '')
        short -= amount
    return issued if short > 0 else []
