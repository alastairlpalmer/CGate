"""Check drafts one at a time, then send the checked ones.

``rebuild`` makes the lines of a draft again, for the same days or for other
days. The draft keeps its number, its business and its notes. ``changes``
says if that would give a different draft: a stay or a price changed, or a
charge was added, after the draft was made.

``checked_at`` is set by staff and emptied by each change.
"""

from collections import Counter
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from core.models import Owner

from .models import Invoice, InvoiceLineItem, Payment
from .services import InvoiceService


class RebuildRefused(Exception):
    """The draft cannot change. The message says why, for staff."""


def drafts():
    return Invoice.objects.filter(status=Invoice.Status.DRAFT).select_related(
        'owner', 'horse', 'business').order_by('owner__name', 'owner_id', 'period_start', 'pk')


def why_not(invoice):
    """Why the lines of this invoice cannot change, or ''."""
    from xero_integration.models import XeroInvoiceSync

    if invoice.status != Invoice.Status.DRAFT:
        return 'It is not a draft.'
    if invoice.is_send_queued:
        return 'It is being emailed now.'
    if XeroInvoiceSync.objects.filter(invoice=invoice, sync_status__in=XeroInvoiceSync.IN_XERO).exists():
        return 'It is in Xero. Delete it in Xero first.'
    if invoice.payments.exclude(method=Payment.Method.CREDIT).exists():
        return 'It has a payment.'
    if invoice.adjusted_on:
        return f'{invoice.adjusted_on} bills livery that this draft missed.'
    return ''


def _for(invoice, charges):
    return [c for c in charges if not invoice.horse_id or c['horse'].pk == invoice.horse_id]


def _livery(invoice, start, end):
    return _for(invoice, InvoiceService.calculate_livery_charges(invoice.owner, start, end))


def changes(invoice):
    """What is different now, as sentences for staff. [] when up to date."""
    if why_not(invoice):
        return []
    said = []
    now = Counter((c['horse'].pk, c['description'], c['amount'])
                  for c in _livery(invoice, invoice.period_start, invoice.period_end))
    lines = invoice.line_items.all()
    then = Counter((i.horse_id, i.description, i.line_total) for i in lines
                   if i.line_type == InvoiceLineItem.LineType.LIVERY and not i.charge_id)
    if now != then:
        said.append('The livery changed after this draft was made.')
    new = len(_for(invoice, InvoiceService.get_unbilled_charges(invoice.owner, invoice.period_end)))
    if new:
        said.append(f"{new} charge{'s' if new != 1 else ''} for these days {'are' if new != 1 else 'is'} not on it.")
    return said


@transaction.atomic
def rebuild(invoice, start=None, end=None):
    """Bill ``start`` to ``end`` (or the same days) again. Raises
    RebuildRefused, and then the draft stays as it was."""
    # The owner first, then the invoice: the order that credit.py locks in.
    owner = Owner.objects.select_for_update().get(pk=invoice.owner_id)
    locked = Invoice.objects.select_for_update(of=('self',)).select_related('horse', 'business').get(pk=invoice.pk)
    start, end = start or locked.period_start, end or locked.period_end
    problem = why_not(locked)
    if problem:
        raise RebuildRefused(problem)
    if start > end:
        raise RebuildRefused('The first day must be before the last day.')
    if (end.year, end.month) > (timezone.localdate().year, timezone.localdate().month):
        raise RebuildRefused('That month has not started yet. Choose a day in this month, or earlier.')
    other = InvoiceService._live_invoices(owner, start, end, horse=locked.horse).exclude(pk=locked.pk).first()
    if other is None and owner.invoice_per_horse and not locked.horse_id:
        # Its horses can have invoices of their own, for the same days.
        other = Invoice.objects.filter(
            owner=owner, period_start__lte=end, period_end__gte=start,
        ).exclude(status=Invoice.Status.CANCELLED).exclude(pk=locked.pk).first()
    if other:
        raise RebuildRefused(f'{other.invoice_number} already covers part of these days.')

    # Its charges and its client credit are free again, then its lines go.
    locked.release_extra_charges(stays=True)
    locked.line_items.all().delete()
    livery = _livery(locked, start, end)
    extras = _for(locked, InvoiceService.get_unbilled_charges(owner, end))
    if sum(c['amount'] for c in livery + extras) <= 0:
        raise RebuildRefused('There is nothing to bill in these days.')
    if locked.due_from_sending:
        # Only a stand-in until it is sent (Invoice.due_from_sending).
        locked.due_date = end + timedelta(days=locked.payment_terms_days)
    locked.period_start, locked.period_end, locked.checked_at = start, end, None
    locked.save(update_fields=['period_start', 'period_end', 'due_date', 'checked_at'])
    InvoiceService._write_lines(locked, owner, livery, extras)
    return locked


def mark(invoice, checked=True):
    """Staff say that this draft is ready (or not). False: not a draft."""
    return bool(Invoice.objects.filter(pk=invoice.pk, status=Invoice.Status.DRAFT).update(
        checked_at=timezone.now() if checked else None))
