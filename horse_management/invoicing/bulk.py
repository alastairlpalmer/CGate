"""Bulk invoices: draft everything that is not invoiced yet, client by client.

Staff choose the last day to bill. ``find_rows`` works out what each client
owes up to that day and makes nothing. Staff correct the list, and
``run`` makes one draft for each row they ticked.

A row is one draft: a client (and a horse, for a client with one invoice for
each horse) and days that no live invoice covers.

* The last row of a client starts the day after their last invoice and takes
  the charges. The days before that invoice, if nobody billed them, are a row
  of their own.
* A row that can be wrong starts with no tick: the first invoice of a client,
  days before their last invoice, a horse that was expected to leave, and an
  invoice made straight in Xero.

The largest risk is to bill days twice that were billed straight in Xero.
``Owner.billed_until`` says up to which day that is so.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import Min
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from billing.models import ChargeRequest
from core.models import BillingBusiness, BusinessSettings, Horse, Owner, Placement
from core.templatetags.ui_extras import gbp

from . import businesses
from . import credit as client_credit
from .models import BulkInvoiceRun, Invoice
from .services import DuplicateInvoiceError, InvoiceService, NothingToInvoiceError

ZERO = Decimal('0.00')
# How many invoices from Xero a warning names.
XERO_SHOWN = 3


def day(value):
    return date_format(value, 'j M Y')


class RowRefused(Exception):
    """The row cannot be billed. The message says why, for staff."""


@dataclass
class Warning:
    text: str
    # Staff must decide: the row starts with no tick.
    serious: bool = False
    url: str = ''
    link: str = ''


@dataclass
class Row:
    owner: Owner
    horse: Horse | None
    start: date
    end: date
    with_charges: bool
    business: BillingBusiness | None
    livery: list
    extras: list
    warnings: list = field(default_factory=list)
    # Staff changed it, so they looked at it.
    changed: bool = False

    @property
    def key(self):
        """All that is needed to make this draft: the value of its box."""
        return ':'.join([
            str(self.owner.pk), str(self.horse.pk) if self.horse else '', self.start.isoformat(),
            self.end.isoformat(), '1' if self.with_charges else '0', self.business_choice,
        ])

    @property
    def business_choice(self):
        return str(self.business.pk) if self.business else businesses.MAIN

    @property
    def business_name(self):
        return businesses.name_of(self.business)

    @property
    def lines(self):
        return self.livery + self.extras

    @property
    def subtotal(self):
        return sum((c['amount'] for c in self.lines), ZERO)

    @property
    def total(self):
        rate = (self.business or BusinessSettings.get_settings()).vat_rate
        return self.subtotal + (self.subtotal * rate / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def ticked(self):
        return self.changed or not any(w.serious for w in self.warnings)

    @property
    def shared_horses(self):
        """The horses with more than one owner, for the page's check that
        each owner is billed."""
        return sorted({c['horse'].pk for c in self.livery if c['share_percentage'] < 100})


@dataclass
class Client:
    """One client on the list, with their rows."""

    owner: Owner
    rows: list
    # Why there is nothing to bill, and if somebody must look at it.
    reason: str = ''
    look: bool = False
    xero_invoices: list = field(default_factory=list)


def default_until():
    """The last day of the month that just ended."""
    return timezone.localdate().replace(day=1) - timedelta(days=1)


def why_not_until(until):
    today = timezone.localdate()
    if (until.year, until.month) > (today.year, today.month):
        return 'That month has not started yet. Choose a day in this month, or earlier.'
    return ''


def first_stay():
    """No livery is before this day."""
    return Placement.objects.aggregate(first=Min('start_date'))['first'] or timezone.localdate()


def find_clients(until):
    """Every client with a stay or a charge up to ``until``, by name."""
    first = min(first_stay(), until)
    return [client_for(owner, until, first) for owner in
            InvoiceService.get_owners_for_billing(first, until).select_related('business').order_by('name', 'pk')]


def client_for(owner, until, first=None):
    """One client's rows, or why there are none."""
    first = first or min(first_stay(), until)
    livery = InvoiceService.calculate_livery_charges(owner, first, until)
    extras = InvoiceService.get_unbilled_charges(owner, until)
    limit = InvoiceService.first_day_to_bill(owner)
    if owner.invoice_per_horse:
        targets = sorted({c['horse'] for c in livery + extras}, key=lambda h: (h.name.lower(), h.pk))
    else:
        targets = [None]
    rows, waiting = [], ZERO
    for horse in targets:
        found, left = _rows(owner, horse, _of(livery, horse), _of(extras, horse), until, limit)
        rows += found
        waiting += left
    client = Client(owner, rows, xero_invoices=list(owner.xero_found_invoices.select_related('business')[:12]))
    for row in rows:
        add_warnings(row, client)
    if not rows:
        _explain(client, until, livery, waiting)
    return client


def _of(charges, horse):
    return charges if horse is None else [c for c in charges if c['horse'].pk == horse.pk]


def _last_invoiced(owner, horse):
    """The end of the last live invoice that covers this horse (or them all)."""
    return (InvoiceService._live_invoices(owner, date.min, date.max, horse=horse)
            .order_by('-period_end').values_list('period_end', flat=True).first())


def _rows(owner, horse, livery, extras, until, limit):
    """(the rows, the charges that no row can take)."""
    starts = [max(p.start_date, limit or p.start_date) for c in livery for p in c['placements']]
    last = _last_invoiced(owner, horse)
    if not starts:
        # Only charges, or nothing.
        if last is None:
            starts = [c['date'] for c in extras]
        elif last < until:
            starts = [last + timedelta(days=1)]
    if not starts or not (livery or extras):
        return [], sum((c['amount'] for c in extras), ZERO)
    rows, took_charges = [], False
    for start, end in InvoiceService.uncovered_periods(owner, min(starts), until, horse=horse):
        is_last = end == until
        row = Row(
            owner, horse, start, end, is_last, owner.business,
            _of(InvoiceService.calculate_livery_charges(owner, start, end), horse), extras if is_last else [],
        )
        if row.subtotal > 0:
            rows.append(row)
            took_charges = took_charges or is_last
    return rows, ZERO if took_charges else sum((c['amount'] for c in extras), ZERO)


def _explain(client, until, livery, waiting):
    owner = client.owner
    last = InvoiceService.last_invoiced_date(owner)
    if waiting > 0:
        client.reason = f'{gbp(waiting)} of charges wait, but these days are on an invoice already. They go on the next one.'
        client.look = True
    elif any(c['amount'] == 0 for c in livery) and (last is None or last < until):
        rates = sorted({p.rate_type.name for c in livery if c['amount'] == 0 for p in c['placements']})
        client.reason = f"The price of {', '.join(rates)} is £0."
        client.look = True
    elif owner.billed_until and owner.billed_until >= until:
        client.reason = f'Already billed until {day(owner.billed_until)}, outside EquiTab.'
    elif last:
        client.reason = f'Invoiced up to {day(last)}.'
    else:
        client.reason = 'No livery or charges to bill.'


# ── One row, with other dates or another business ─────────────────────

def price(owner, horse, start, end, with_charges, business):
    """The row for these days. Raises RowRefused."""
    if start > end:
        raise RowRefused('The first day must be before the last day.')
    problem = why_not_until(end)
    if problem:
        raise RowRefused(problem)
    if bool(horse) != owner.invoice_per_horse:
        raise RowRefused(f'"One invoice per horse" changed for {owner.name}. Open Bulk invoices again.')
    covering = InvoiceService._live_invoices(owner, start, end, horse=horse).order_by('period_start').first()
    if covering:
        raise RowRefused(
            f'{covering.invoice_number} already covers {day(covering.period_start)} to {day(covering.period_end)}.')
    extras = _of(InvoiceService.get_unbilled_charges(owner, end), horse) if with_charges else []
    row = Row(owner, horse, start, end, with_charges, business,
              _of(InvoiceService.calculate_livery_charges(owner, start, end), horse), extras)
    if row.subtotal <= 0:
        raise RowRefused('There is nothing to bill in these days.')
    return row


def read_key(key):
    """A box's value as the arguments of ``price``. Raises RowRefused."""
    try:
        owner, horse, start, end, with_charges, business = str(key).split(':')
        return (
            Owner.objects.select_related('business').get(pk=int(owner)),
            Horse.objects.get(pk=int(horse)) if horse else None,
            date.fromisoformat(start), date.fromisoformat(end), with_charges == '1',
            businesses.from_choice(business),
        )
    except (ValueError, Owner.DoesNotExist, Horse.DoesNotExist, BillingBusiness.DoesNotExist):
        raise RowRefused('This client or horse is not in EquiTab any more. Open Bulk invoices again.')


# ── What staff must know before the draft exists ──────────────────────

def add_warnings(row, client):
    owner = row.owner
    warn = lambda *args, **kwargs: row.warnings.append(Warning(*args, **kwargs))  # noqa: E731
    last = _last_invoiced(owner, row.horse)
    if last is None and InvoiceService.first_day_to_bill(owner) is None:
        warn(f'First invoice in EquiTab. Check the first day, {day(row.start)}.', serious=True)
    elif last and row.end < last:
        warn(f'These days are before the last invoice, which ends on {day(last)}. Check that you did not bill them.', serious=True)

    in_xero = [i for i in client.xero_invoices if i.date >= row.start]
    if in_xero:
        named = '; '.join(
            f"{i.number or 'no number'}, {gbp(i.total)}, {day(i.date)}, {'paid' if i.is_paid else 'not paid'}"
            for i in in_xero[:XERO_SHOWN])
        more = f' and {len(in_xero) - XERO_SHOWN} more' if len(in_xero) > XERO_SHOWN else ''
        warn(f'Xero has invoices that EquiTab did not make: {named}{more}. Check that they are not for these days.', serious=True)

    expected = min(row.end, timezone.localdate())
    late = {p.horse.name: p.expected_departure for c in row.livery for p in c['placements']
            if p.end_date is None and p.expected_departure and p.expected_departure < expected}
    for name, left in sorted(late.items()):
        warn(f'{name} was expected to leave on {day(left)}, and the stay is still open.', serious=True)

    free = sorted({c['horse'].name for c in row.livery if c['amount'] == 0})
    if free:
        warn(f"The livery of {', '.join(free)} is £0.")
    requests = ChargeRequest.objects.filter(
        status=ChargeRequest.Status.WAITING, date__lte=row.end, horse__in={c['horse'].pk for c in row.lines}).count()
    if requests and row.with_charges:
        warn(f"{requests} charge request{'s' if requests != 1 else ''} for these horses still wait{'s' if requests == 1 else ''} for approval.",
             url=reverse('charge_approvals'), link='Approve')
    if row.with_charges and owner.billed_until:
        left_out = sum((c['amount'] for c in _of(InvoiceService.get_unbilled_charges(owner, row.end, with_billed_elsewhere=True), row.horse)
                        if c['date'] <= owner.billed_until), ZERO)
        if left_out:
            warn(f'{gbp(left_out)} of charges are left out: they are dated up to {day(owner.billed_until)}, which you billed outside EquiTab.')
    for draft in owner.invoices.filter(status=Invoice.Status.DRAFT).order_by('period_start')[:3]:
        warn(f'{draft.invoice_number} is still a draft, {day(draft.period_start)} to {day(draft.period_end)}.',
             url=reverse('invoice_detail', args=[draft.pk]), link='Open')
    if not owner.billing_email:
        warn('No email address, so you cannot send the invoice by email.')
    elif owner.address_bounced(owner.billing_email):
        warn('Emails to this client do not arrive.')
    if owner.is_archived:
        warn('This client is archived.')
    credit = client_credit.balance(owner, row.business)
    if credit > 0:
        warn(f'{gbp(min(credit, row.total))} client credit comes off.')


# ── Make the drafts ───────────────────────────────────────────────────

@transaction.atomic
def create(key):
    """Make the draft of one row. Raises RowRefused."""
    owner, *rest = read_key(key)
    # Two runs at the same time: the second sees the first one's invoice.
    owner = Owner.objects.select_for_update().get(pk=owner.pk)
    row = price(owner, *rest)
    return InvoiceService._write_invoice(
        owner, row.start, row.end, '', row.livery, row.extras, horse=row.horse, business=row.business)


def run(run_pk):
    """Make the drafts of a run, from where it stopped. Returns the run."""
    while True:
        with transaction.atomic():
            # Locked, so that a second worker does not make the same row.
            current = BulkInvoiceRun.objects.select_for_update().get(pk=run_pk)
            if current.is_done:
                return current
            key = current.rows[len(current.results)]
            try:
                with transaction.atomic():
                    result = {'invoice': create(key).pk}
            except (RowRefused, DuplicateInvoiceError, NothingToInvoiceError) as refused:
                result = {'error': str(refused), 'client': _name_of(key)}
            current.results = [*current.results, result]
            current.save(update_fields=['results'])


def _name_of(key):
    pk = str(key).split(':')[0]
    owner = Owner.objects.filter(pk=pk).first() if pk.isdigit() else None
    return owner.name if owner else 'A client'
