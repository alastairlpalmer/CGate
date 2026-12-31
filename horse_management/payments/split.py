"""The split of an invoice: what each item cost in full, this owner's share
of it, and who else pays for the same horse
(docs/payments/PAYMENT_PORTAL_PLAN.md, section 5).

Each co-owner already gets their own invoice for their share
(``InvoiceService``), with the share kept on each line
(``InvoiceLineItem.share_percentage``). So this module only reads: it never
divides money again. The full cost of a line is ``line_total × 100 ÷
share``, which gives back the amount that was split.
"""

import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Q, Sum

from invoicing.models import LIVE_PAYMENTS, Invoice
from invoicing.utils import group_line_items_by_horse

HUNDRED = Decimal('100')
# The note that the invoice run adds to a shared line ("... (40% share)").
# The split shows the share in its own column.
SHARE_NOTE = re.compile(r'\s*\(\d+(?:\.\d+)?% share\)\s*$')
PENNY = Decimal('0.01')


def full_cost(line):
    """What the item cost before it was split."""
    share = line.share_percentage or HUNDRED
    if share >= HUNDRED:
        return line.line_total
    return (line.line_total * HUNDRED / share).quantize(PENNY, rounding=ROUND_HALF_UP)


@dataclass
class SplitLine:
    description: str
    line_type: str
    full_cost: Decimal
    share: Decimal
    amount: Decimal

    @property
    def is_shared(self):
        return self.share < HUNDRED


@dataclass
class CoOwner:
    """Another owner who pays a share of the same horse for the same period."""

    owner_id: int
    name: str
    share: Decimal
    invoice: Invoice | None
    # 'paid', 'part_paid', 'owes', 'not_sent' (a draft) or 'not_billed'.
    state: str
    balance: Decimal = Decimal('0.00')

    @property
    def state_label(self):
        return {
            'paid': 'Paid',
            'part_paid': 'Part paid',
            'owes': 'Not paid yet',
            'not_sent': 'Invoice not sent',
            'not_billed': 'Not invoiced',
            'closed': 'Nothing owed',
        }[self.state]


@dataclass
class HorseSplit:
    horse_name: str
    horse_id: int | None
    lines: list
    subtotal: Decimal
    # This owner's share of the horse (the share on most of its lines).
    share: Decimal
    co_owners: list = field(default_factory=list)

    @property
    def is_shared(self):
        return self.share < HUNDRED or bool(self.co_owners)

    @property
    def full_subtotal(self):
        return sum((line.full_cost for line in self.lines), Decimal('0.00'))

    @property
    def others_share(self):
        """The part of the horse that the other owners pay."""
        return max(HUNDRED - self.share, Decimal('0'))


def _main_share(items):
    """The share on most of the lines; the larger one when two tie."""
    counts = {}
    for item in items:
        counts[item.share_percentage] = counts.get(item.share_percentage, 0) + 1
    if not counts:
        return HUNDRED
    return max(counts, key=lambda share: (counts[share], share))


def _state_of(invoice):
    if invoice.status == Invoice.Status.DRAFT:
        return 'not_sent'
    if invoice.status == Invoice.Status.CLOSED:
        return 'closed'
    if invoice.status == Invoice.Status.PAID or invoice.balance_due <= 0:
        return 'paid'
    if invoice.amount_paid > 0:
        return 'part_paid'
    return 'owes'


def co_owners_of(invoice, horse_id, my_share):
    """The other owners of ``horse_id`` billed for the same period as
    ``invoice``: one ``CoOwner`` for each other live invoice with a shared
    line for that horse."""
    # The ids first: a Sum over the payments, joined to the lines too,
    # would count each payment once for each line.
    ids = (
        Invoice.objects
        .filter(
            line_items__horse_id=horse_id,
            line_items__share_percentage__lt=HUNDRED,
            period_start__lte=invoice.period_end,
            period_end__gte=invoice.period_start,
        )
        .exclude(pk=invoice.pk)
        .exclude(owner_id=invoice.owner_id)
        .exclude(status=Invoice.Status.CANCELLED)
        .values('pk')
    )
    others = (
        Invoice.objects.filter(pk__in=ids)
        .select_related('owner')
        .annotate(paid_total=Sum('payments__amount', filter=LIVE_PAYMENTS))
    )
    result = {}
    for other in others:
        other.paid_total = other.paid_total or Decimal('0.00')
        shares = list(
            other.line_items.filter(horse_id=horse_id).values_list('share_percentage', flat=True)
        )
        share = max(shares) if shares else Decimal('0')
        entry = CoOwner(
            owner_id=other.owner_id, name=other.owner.name, share=share, invoice=other,
            state=_state_of(other), balance=other.balance_due,
        )
        # One row for each owner: their newest invoice for the period.
        kept = result.get(other.owner_id)
        if kept is None or other.created_at > kept.invoice.created_at:
            result[other.owner_id] = entry
    rows = sorted(result.values(), key=lambda row: (-row.share, row.name))
    # Owners of the horse now who have no invoice for this period yet.
    if my_share < HUNDRED:
        from core.models import OwnershipShare

        billed = {invoice.owner_id, *result}
        for share in (
            OwnershipShare.objects.filter(horse_id=horse_id)
            .exclude(owner_id__in=billed).select_related('owner')
        ):
            rows.append(CoOwner(
                owner_id=share.owner_id, name=share.owner.name, share=share.share_percentage,
                invoice=None, state='not_billed',
            ))
    return rows


def invoice_split(invoice):
    """A ``HorseSplit`` for each horse on ``invoice`` (and one for the
    charges with no horse), in the order the invoice prints them."""
    items = invoice.line_items.select_related('horse', 'charge').order_by('line_type', 'description')
    groups = []
    for group in group_line_items_by_horse(items):
        horse = group['horse']
        share = _main_share(group['items'])
        lines = [
            SplitLine(
                description=SHARE_NOTE.sub('', item.description), line_type=item.line_type,
                full_cost=full_cost(item), share=item.share_percentage, amount=item.line_total,
            )
            for item in group['items']
        ]
        co_owners = co_owners_of(invoice, horse.pk, share) if horse is not None and share < HUNDRED else []
        groups.append(HorseSplit(
            horse_name=group['horse_name'], horse_id=horse.pk if horse else None,
            lines=lines, subtotal=group['subtotal'], share=share, co_owners=co_owners,
        ))
    return groups


def shared_horse_count(groups):
    return sum(1 for group in groups if group.is_shared)


def is_split_invoice(invoice):
    """True when any line of ``invoice`` is a share of a cost."""
    return invoice.line_items.filter(~Q(share_percentage=HUNDRED)).exists()
