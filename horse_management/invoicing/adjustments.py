"""Livery that an issued invoice missed.

An invoice bills the stays that exist when it is made. A stay recorded
later (a horse that arrived in June, entered in July), or a back-dated
move or rate change, changes the livery for days that are already on an
invoice. The monthly run skips those days, because the invoice period
covers them, and a manual invoice for them is refused as an overlap. So
the money was lost (pre-launch review, blocker 4).

This module finds each live invoice whose livery for a horse is now less
than the stays say, and makes the difference into a charge
("livery adjustment") that goes on the owner's next invoice.

Only stays of the invoice's owner changed after the invoice was made
are checked (``Placement.updated_at``), so the check is cheap enough to
run on a page. Livery billed too high (a stay shortened after the invoice) is not
offered here: the yard makes a credit note for that. A corrected arrival date
says so at once (``arrival_change_notes``).
"""

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from django.core.cache import cache
from django.db import models, transaction
from django.utils import timezone

from core.models import Placement

from .models import Invoice, InvoiceLineItem

# How far back the check looks. Older invoices are settled business.
LOOKBACK_DAYS = 400

# An invoice found with nothing missing is not worked out again until
# something that can change the answer changes (see ``_signature``), or
# for this long at most.
CHECKED_FOR_SECONDS = 24 * 60 * 60


@dataclass
class LiveryShortfall:
    invoice: Invoice
    horse: object
    billed: Decimal     # livery on the invoice, plus adjustments made
    due: Decimal        # livery the stays give now

    @property
    def amount(self):
        return self.due - self.billed

    @property
    def key(self):
        return f'{self.invoice.pk}-{self.horse.pk}'


def _candidate_invoices(horse=None, owner=None, since=None):
    """Live invoices that overlap a stay changed after the invoice."""
    since = since or timezone.localdate() - timedelta(days=LOOKBACK_DAYS)
    invoices = (
        Invoice.objects.exclude(status__in=Invoice.NOT_OWED)
        .filter(period_end__gte=since)
        .select_related('owner', 'horse')
    )
    if owner is not None:
        invoices = invoices.filter(owner=owner)
    changed = Placement.objects.filter(
        updated_at__gt=models.OuterRef('created_at'),
        start_date__lte=models.OuterRef('period_end'),
    ).filter(
        models.Q(end_date__isnull=True) | models.Q(end_date__gte=models.OuterRef('period_start')),
    ).filter(
        # Only a stay the invoice's owner can be billed for: their own stay,
        # a stay of a horse they own a share of, or a stay they pay for
        # from before a change of owners. Without this, one edited stay made
        # every invoice of every owner for those days a candidate, and the
        # livery was worked out again for each of them on every load of the
        # invoice list.
        models.Q(owner_id=models.OuterRef('owner_id'))
        | models.Q(horse__ownership_shares__owner_id=models.OuterRef('owner_id'))
        | models.Q(payers__owner_id=models.OuterRef('owner_id')),
    )
    if horse is not None:
        changed = changed.filter(horse=horse)
    return invoices.filter(models.Exists(changed)).annotate(
        # What the answer depends on, besides the rates: the newest change
        # to a stay, the livery on the invoice and the adjustments made.
        last_stay_change=models.Subquery(
            changed.order_by('-updated_at').values('updated_at')[:1]),
        livery_billed=models.Subquery(
            InvoiceLineItem.objects.filter(
                invoice=models.OuterRef('pk'), line_type=InvoiceLineItem.LineType.LIVERY,
            ).values('invoice').annotate(total=models.Sum('line_total')).values('total')),
        livery_adjusted=models.Subquery(
            _adjustments().filter(adjusts_invoice=models.OuterRef('pk'))
            .values('adjusts_invoice').annotate(total=models.Sum('amount')).values('total')),
    ).order_by('period_start', 'pk')


def _adjustments():
    from billing.models import ExtraCharge

    return ExtraCharge.objects.all()


def _yard_stamp():
    """What the check of every invoice depends on: the rates and their
    prices, and who owns and pays for each horse. A change to any of them
    checks every invoice again."""
    from core.models import OwnershipShare, PlacementPayer, RatePrice, RateType

    Count, Max, Sum = models.Count, models.Max, models.Sum
    return (
        tuple(RateType.objects.aggregate(n=Count('pk'), last=Max('updated_at')).values()),
        tuple(RatePrice.objects.aggregate(
            n=Count('pk'), last=Max('created_at'), rates=Sum('daily_rate'), start=Max('effective_from'),
        ).values()),
        tuple(OwnershipShare.objects.aggregate(
            n=Count('pk'), last=Max('updated_at'), shares=Sum('share_percentage'),
        ).values()),
        tuple(PlacementPayer.objects.aggregate(
            n=Count('pk'), last=Max('pk'), shares=Sum('share_percentage'),
        ).values()),
    )


def _signature(invoice, yard):
    """What the check of one invoice depends on. A stay moved today ends
    its old stay, and that is a change to a stay that overlaps every
    invoice before it, so the invoice stays a candidate for good. Its
    livery is the same, so the answer is kept: a list of 200 such invoices
    took 2,000 queries on every load of the invoice list."""
    return (
        invoice.created_at, invoice.last_stay_change,
        invoice.livery_billed, invoice.livery_adjusted, yard,
    )


def _cache_key(invoice):
    return f'livery-check-ok:{invoice.pk}'


def shortfalls(horse=None, owner=None, since=None):
    """Each (invoice, horse) whose livery is now less than its stays give.

    ``horse`` / ``owner`` narrow the check. Returns a list of
    ``LiveryShortfall``, oldest invoice first.
    """
    found = []
    # The answer for every horse of an invoice is kept, so a check of one
    # horse (``find``) always works it out again.
    keep = horse is None
    candidates = list(_candidate_invoices(horse=horse, owner=owner, since=since))
    known, yard = {}, None
    if keep and candidates:
        known = cache.get_many([_cache_key(invoice) for invoice in candidates])
        yard = _yard_stamp()
    for invoice in candidates:
        if keep and known.get(_cache_key(invoice)) == _signature(invoice, yard):
            continue
        before = len(found)
        _check(invoice, horse, found)
        if keep and len(found) == before:
            cache.set(_cache_key(invoice), _signature(invoice, yard), CHECKED_FOR_SECONDS)
    return found


def _check(invoice, horse, found):
    """Add to ``found`` each horse of ``invoice`` with livery missing."""
    from billing.models import ExtraCharge

    from .services import InvoiceService

    due = {}
    for charge in InvoiceService.calculate_livery_charges(
        invoice.owner, invoice.period_start, invoice.period_end,
    ):
        charge_horse = charge['horse']
        if invoice.horse_id and charge_horse.pk != invoice.horse_id:
            continue
        if horse is not None and charge_horse.pk != horse.pk:
            continue
        entry = due.setdefault(charge_horse.pk, [charge_horse, Decimal('0.00')])
        entry[1] += charge['amount']
    if not due:
        return
    billed = dict(
        InvoiceLineItem.objects.filter(
            invoice=invoice, line_type=InvoiceLineItem.LineType.LIVERY,
            horse_id__in=list(due),
        ).values('horse_id').annotate(total=models.Sum('line_total'))
        .values_list('horse_id', 'total')
    )
    adjusted = dict(
        ExtraCharge.objects.filter(adjusts_invoice=invoice, horse_id__in=list(due))
        .values('horse_id').annotate(total=models.Sum('amount'))
        .values_list('horse_id', 'total')
    )
    for horse_pk, (charge_horse, amount) in due.items():
        already = (billed.get(horse_pk) or Decimal('0.00')) + (adjusted.get(horse_pk) or Decimal('0.00'))
        if amount - already >= Decimal('0.01'):
            found.append(LiveryShortfall(invoice, charge_horse, already, amount))


def find(invoice_pk, horse_pk):
    """The shortfall for one invoice and horse, or None (already settled)."""
    invoice = Invoice.objects.filter(pk=invoice_pk).select_related('owner').first()
    if invoice is None:
        return None
    from core.models import Horse

    horse = Horse.objects.filter(pk=horse_pk).first()
    if horse is None:
        return None
    for item in shortfalls(horse=horse, owner=invoice.owner):
        if item.invoice.pk == invoice.pk:
            return item
    return None


def add_charge(invoice_pk, horse_pk):
    """Make the shortfall into a charge for the owner's next invoice.

    Locks the invoice, so two clicks make one charge. Returns the charge,
    or None when there is nothing left to add.
    """
    from billing.models import ExtraCharge
    from core.templatetags.ui_extras import gbp

    with transaction.atomic():
        Invoice.objects.select_for_update().filter(pk=invoice_pk).first()
        item = find(invoice_pk, horse_pk)
        if item is None:
            return None
        invoice = item.invoice
        return ExtraCharge.objects.create(
            horse=item.horse,
            owner=invoice.owner,
            charge_type=ExtraCharge.ChargeType.OTHER,
            date=timezone.localdate(),
            description=(
                f'Livery adjustment: {invoice.period_start.day} {invoice.period_start:%b} to '
                f'{invoice.period_end.day} {invoice.period_end:%b %Y}, not on invoice {invoice.invoice_number}'
            )[:500],
            amount=item.amount,
            split_by_ownership=False,
            adjusts_invoice=invoice,
            notes=(
                f'Livery for these days is now {gbp(item.due)}. '
                f'Invoice {invoice.invoice_number} billed {gbp(item.billed)}.'
            ),
        )


def arrival_change_notes(stay, old_day):
    """What a corrected arrival date does to invoices already made, as
    sentences for the person who changed it. ``stay`` starts on the new
    day; ``old_day`` is the day it started before.

    Earlier: an invoice can miss the new first days (Livery check), or no
    invoice covers them, and the monthly run does not go back for them.
    Later: an invoice can have days that the horse was not here.
    """
    if stay.start_date < old_day:
        return _earlier_arrival_notes(stay, stay.start_date, old_day - timedelta(days=1))
    return _later_arrival_notes(stay, old_day, stay.start_date - timedelta(days=1))


def _days(start, end):
    first, last = f'{start.day} {start:%b %Y}', f'{end.day} {end:%b %Y}'
    return first if start == end else f'{first} to {last}'


def _payers_of(stay):
    """The owners who pay for the stay (InvoiceService.calculate_livery_charges)."""
    payers = [row.owner for row in stay.payers.select_related('owner')]
    shares = [row.owner for row in stay.horse.ownership_shares.select_related('owner')]
    return payers or (shares if len(shares) > 1 else [stay.owner])


def _earlier_arrival_notes(stay, start, end):
    from core.templatetags.ui_extras import gbp

    from .services import InvoiceService

    notes = []
    for item in shortfalls(horse=stay.horse):
        if item.invoice.period_start <= end and item.invoice.period_end >= start:
            notes.append(
                f'Invoice {item.invoice.invoice_number} does not have {gbp(item.amount)} of livery for the '
                'earlier days. To bill it, go to Invoices and open Livery check.'
            )
    for owner in _payers_of(stay):
        last = InvoiceService.last_invoiced_date(owner)
        for gap_start, gap_end in InvoiceService.uncovered_periods(owner, start, end, horse=stay.horse):
            if last and gap_end < last:
                notes.append(
                    f'No invoice to {owner.name} covers {_days(gap_start, gap_end)}. '
                    'To bill those days, make an invoice for them.'
                )
    return notes


def _later_arrival_notes(stay, start, end):
    from billing.models import ExtraCharge
    from core.templatetags.ui_extras import gbp

    from .services import InvoiceService

    notes = []
    livery = models.Q(line_type=InvoiceLineItem.LineType.LIVERY, horse=stay.horse)
    invoices = (
        Invoice.objects.exclude(status__in=Invoice.NOT_OWED)
        .filter(
            period_start__lte=end, period_end__gte=start,
            pk__in=InvoiceLineItem.objects.filter(livery).values('invoice'),
        )
        .select_related('owner').order_by('period_start', 'pk')
    )
    zero = Decimal('0.00')
    for invoice in invoices:
        billed = invoice.line_items.filter(livery).aggregate(total=models.Sum('line_total'))['total'] or zero
        billed += ExtraCharge.objects.filter(adjusts_invoice=invoice, horse=stay.horse).aggregate(
            total=models.Sum('amount'))['total'] or zero
        due = sum((
            charge['amount'] for charge in InvoiceService.calculate_livery_charges(
                invoice.owner, invoice.period_start, invoice.period_end,
            ) if charge['horse'].pk == stay.horse_id
        ), zero)
        if billed - due < Decimal('0.01'):
            continue
        what = (
            'It is a draft: delete it and make it again.' if invoice.status == Invoice.Status.DRAFT
            else 'To correct it, make a credit note.'
        )
        notes.append(
            f'Invoice {invoice.invoice_number} has {gbp(billed - due)} of livery for days before the horse '
            f'arrived. {what}'
        )
    return notes
