"""
Invoice calculation and generation services.

Supports fractional ownership: charges are split by OwnershipShare percentages.
"""

from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db import models, transaction
from django.utils import timezone

from billing.models import ExtraCharge
from core.models import (
    BusinessSettings,
    Horse,
    Owner,
    OwnershipShare,
    Placement,
)
from invoicing.models import LIVE_PAYMENTS, Invoice, InvoiceLineItem, Payment
from .utils import format_date_short, format_date_short_year, group_preview_charges_by_horse
from core.templatetags.ui_extras import gbp


class DuplicateInvoiceError(Exception):
    """Raised when an invoice would overlap with an existing one."""
    pass


class NothingToInvoiceError(Exception):
    """Raised when a period has no billable livery or charges.

    Lets create_invoice bail before consuming an invoice number, so callers
    don't need a separate full preview pass just to guard zero totals.
    """
    pass


# "The owner's usual business", where None is the yard's main one.
USUAL = object()


class InvoiceService:
    """Service for generating and managing invoices."""

    @staticmethod
    def _live_invoices(owner, period_start, period_end, horse=None):
        """The owner's live invoices that cover part of the period.

        An invoice for one horse (Owner.invoice_per_horse) covers only
        that horse; an invoice for all the owner's horses covers them all.
        So for a horse this is its own invoices plus whole-owner ones, and
        for a per-horse owner as a whole it is whole-owner invoices only:
        the invoice of one horse must not stop another horse being billed,
        for example after that horse's invoice is cancelled and re-issued.
        """
        invoices = Invoice.objects.filter(
            owner=owner,
            period_start__lte=period_end,
            period_end__gte=period_start,
        ).exclude(
            status=Invoice.Status.CANCELLED,
        )
        if horse is not None:
            invoices = invoices.filter(models.Q(horse=horse) | models.Q(horse__isnull=True))
        elif owner.invoice_per_horse:
            invoices = invoices.filter(horse__isnull=True)
        return invoices

    @classmethod
    def check_for_overlapping_invoices(cls, owner, period_start, period_end):
        """Check if an invoice already exists for this owner overlapping the given period.

        Returns the overlapping invoice if found, None otherwise.
        """
        return cls._live_invoices(owner, period_start, period_end).first()

    @staticmethod
    def _billing_key(placement):
        """What makes two placements the same thing to bill.

        Deliberately excludes the location: a horse that moves field keeps the
        same price, so the move must not start a new line. Rate type name is
        part of the key because it is printed on the line — two rate types at
        the same price would otherwise be merged under one name.
        """
        return (
            placement.horse_id,
            placement.owner_id,
            placement.rate_type.name,
            # The rate type, not today's price: prices are per day now
            # (RatePrice), and one rate type's days bill on one line.
            placement.rate_type_id,
        )

    @classmethod
    def _merge_placement_runs(cls, placements, period_start, period_end):
        """Collapse each horse's back-to-back placements into billing runs.

        Every field movement ends one placement and opens another, so a horse
        moved twice in a month has three placements at one price. Billed one
        per placement, the invoice shows three near-identical lines and owners
        read that as a fault. Placements that follow each other with no gap and
        price the same become a single run, so a new line starts only when the
        price (or rate type) changes.

        A real gap — the horse left and came back — still breaks the run, so
        the days billed always match the dates printed.

        Returns a list of runs; each run is a list of placements in date order.
        """
        runs = []
        billable = [
            p for p in placements
            if p.get_days_in_period(period_start, period_end) > 0
        ]
        for placement in sorted(
            billable, key=lambda p: (p.horse_id, p.start_date, p.pk)
        ):
            eff_start, eff_end = placement.get_effective_dates_in_period(
                period_start, period_end
            )
            key = cls._billing_key(placement)
            if runs:
                last = runs[-1]
                contiguous = eff_start <= last['end'] + timedelta(days=1)
                if last['key'] == key and contiguous:
                    last['placements'].append(placement)
                    last['end'] = max(last['end'], eff_end)
                    continue
            runs.append({
                'key': key,
                'placements': [placement],
                'end': eff_end,
            })
        return [run['placements'] for run in runs]

    @staticmethod
    def _run_full_amount(run, period_start, period_end):
        """Total charge for a run of placements, before any ownership split."""
        return sum(
            (p.calculate_charge(period_start, period_end) for p in run),
            Decimal('0.00'),
        )

    @classmethod
    def _build_livery_charge(cls, run, period_start, period_end,
                             *, share_percentage, amount=None):
        """Build a single livery charge dict for a run of placements, or None.

        ``run`` is one or more consecutive placements at the same price (see
        ``_merge_placement_runs``); they bill as one line.
        ``amount`` is this owner's already-reconciled share of the charge; if
        omitted the owner is billed the full charge (single-owner case).
        Returns None when the run has no billable days in the period.
        """
        segments = [
            p for p in run
            if p.get_days_in_period(period_start, period_end) > 0
        ]
        if not segments:
            return None

        days = sum(
            p.get_days_in_period(period_start, period_end) for p in segments
        )
        full_amount = cls._run_full_amount(segments, period_start, period_end)
        owner_amount = full_amount if amount is None else amount

        effective = [
            p.get_effective_dates_in_period(period_start, period_end)
            for p in segments
        ]
        eff_start = min(s for s, _ in effective)
        eff_end = max(e for _, e in effective)

        first = segments[0]
        date_from = format_date_short(eff_start)
        date_to = format_date_short_year(eff_end)

        # Days at each price, in date order: a price change inside the
        # period (RatePrice) bills the days either side at their own price.
        days_at_price = []
        for placement in segments:
            for seg_start, seg_end, price in placement.price_segments(period_start, period_end):
                seg_days = (seg_end - seg_start).days + 1
                if days_at_price and days_at_price[-1][1] == price:
                    days_at_price[-1][0] += seg_days
                else:
                    days_at_price.append([seg_days, price])
        start_price = days_at_price[0][1]

        share_note = ""
        if share_percentage < Decimal('100'):
            share_note = f" ({share_percentage:g}% share)"

        if len({price for _, price in days_at_price}) == 1:
            description = (
                f"{first.rate_type.name} £{start_price:g} per day "
                f"- {days} days ({date_from} to {date_to}){share_note}"
            )
        else:
            parts = ', '.join(f"{n} days at £{price:g}" for n, price in days_at_price)
            description = (
                f"{first.rate_type.name} - {days} days ({date_from} to {date_to}): "
                f"{parts}{share_note}"
            )
        return {
            'horse': first.horse,
            # The line item keeps one placement FK; the first of the run is the
            # one the period started on.
            'placement': first,
            'placements': segments,
            'description': description,
            'days': days,
            'daily_rate': start_price,
            'full_amount': full_amount,
            'amount': owner_amount,
            'share_percentage': share_percentage,
            'line_type': 'livery',
        }

    @staticmethod
    def _co_owned_horse_ids():
        """IDs of horses with genuine fractional co-ownership (2+ shareholders)."""
        return set(
            OwnershipShare.objects
            .values('horse')
            .annotate(n=models.Count('id'))
            .filter(n__gte=2)
            .values_list('horse', flat=True)
        )

    @staticmethod
    def _effective_share_percentage(share, all_shares):
        """Owner's billable percentage for a co-owned horse.

        Normally the share's own percentage. If the horse's shares total less
        than 100% (a data gap — see QA #4), the unallocated remainder is billed
        to the primary contact (largest share if none is flagged) so the full
        charge is always invoiced rather than silently lost.
        """
        pct = share.share_percentage
        total = sum(s.share_percentage for s in all_shares)
        if total < Decimal('100'):
            primary = next(
                (s for s in all_shares if s.is_primary_contact), None
            ) or max(all_shares, key=lambda s: s.share_percentage)
            if share.pk == primary.pk:
                pct += Decimal('100') - total
        return pct

    @staticmethod
    def _charge_line_description(charge):
        """The invoice line text for an extra charge: "<type> - <description>".

        A charge made from a health record already starts with its type
        ("Farrier - Full Set", "Vaccination - Flu"), so the type is not put
        in front a second time ("Farrier - Farrier - Full Set").
        """
        label = charge.get_charge_type_display()
        description = charge.description or ''
        if description.lower().startswith(f"{label.lower()} - "):
            return description
        return f"{label} - {description}"

    @staticmethod
    def _reconciled_amount(full_amount, owner_id, all_shares):
        """This owner's monetary share of ``full_amount`` for a co-owned item.

        Non-primary owners get their share rounded to the penny; the primary
        contact gets the residual (full charge minus everyone else's rounded
        amounts). This absorbs both the penny rounding remainder (QA #5) and any
        sub-100% shortfall (QA #4) so the splits always sum exactly to the full
        charge — nothing is lost or double-counted.
        """
        primary = next(
            (s for s in all_shares if s.is_primary_contact), None
        ) or max(all_shares, key=lambda s: s.share_percentage)

        def rounded(s):
            return (full_amount * (s.share_percentage / Decimal('100'))).quantize(
                Decimal('0.01')
            )

        if owner_id == primary.owner_id:
            others = sum(
                (rounded(s) for s in all_shares if s.owner_id != primary.owner_id),
                Decimal('0.00'),
            )
            return full_amount - others
        share = next(s for s in all_shares if s.owner_id == owner_id)
        return rounded(share)

    @staticmethod
    def _unbilled_share_ranges(horse_id, owner_id, share_percentage,
                               period_start, period_end, placement_ids=None):
        """The date ranges in the period where this owner's share is unbilled.

        Adds up, for each day, the share of the horse's livery that other
        owners' live (not cancelled) invoices already bill, one count for
        each invoice. A day where that
        plus this owner's share is over 100% was billed before this owner's
        share existed (for example 100% to the old sole owner), so it is left
        out. Returns [(start, end), …], the whole period when nothing is
        billed elsewhere.

        A stay from before a change of owners (it has payers) is a group
        of its own. Its lines bill days that the stays after the change
        do not have, but a line counts for the whole period of its
        invoice: the old owner's invoice for 1 to 9 Oct left the new
        owners unbilled for the rest of October. So without
        ``placement_ids`` only the lines of stays with no payers count.
        With ``placement_ids`` (stays that share the same payers) only the
        lines of those stays count.
        """
        billed_lines = (
            InvoiceLineItem.objects.filter(
                horse_id=horse_id,
                line_type=InvoiceLineItem.LineType.LIVERY,
                invoice__period_start__lte=period_end,
                invoice__period_end__gte=period_start,
            )
            .exclude(invoice__status=Invoice.Status.CANCELLED)
            .exclude(invoice__owner_id=owner_id)
        )
        if placement_ids is None:
            billed_lines = billed_lines.exclude(placement__payers__isnull=False)
        else:
            billed_lines = billed_lines.filter(placement_id__in=placement_ids)
        billed_lines = billed_lines.values_list(
            'invoice_id', 'invoice__period_start', 'invoice__period_end', 'share_percentage',
        )
        # One count for each invoice. An invoice can have two livery lines
        # for the horse (a rate change, a gap, a move); counting each line
        # took the day over 100% and left this owner unbilled.
        per_invoice = {}
        for invoice_id, start, end, share in billed_lines:
            share = share if share is not None else Decimal('100')
            known = per_invoice.get(invoice_id)
            if known is None or share > known[2]:
                per_invoice[invoice_id] = (start, end, share)
        billed = {}
        for start, end, share in per_invoice.values():
            day = max(start, period_start)
            while day <= min(end, period_end):
                billed[day] = billed.get(day, Decimal('0')) + share
                day += timedelta(days=1)
        if not billed:
            return [(period_start, period_end)]

        ranges = []
        run_start = None
        day = period_start
        while day <= period_end:
            free = billed.get(day, Decimal('0')) + share_percentage <= Decimal('100.00')
            if free and run_start is None:
                run_start = day
            if not free and run_start is not None:
                ranges.append((run_start, day - timedelta(days=1)))
                run_start = None
            day += timedelta(days=1)
        if run_start is not None:
            ranges.append((run_start, period_end))
        return ranges

    @staticmethod
    def first_day_to_bill(owner):
        """The first day that EquiTab bills this owner for, or None for no
        limit: the yard's start day, or the day after the owner's "Already
        billed until", whichever is later."""
        days = [BusinessSettings.get_settings().livery_billed_from]
        if owner.billed_until:
            days.append(owner.billed_until + timedelta(days=1))
        return max((day for day in days if day), default=None)

    @classmethod
    def calculate_livery_charges(cls, owner, period_start, period_end):
        """Calculate livery charges for an owner.

        Consecutive placements at the same price bill as one line: a field
        movement must not split the charge into several lines (see
        ``_merge_placement_runs``).

        Two ownership models coexist:

        * **Co-owned** horses (2+ OwnershipShare rows) are split by share
          percentage. Any shortfall below 100% is billed to the primary
          contact so nothing is lost (QA #4).
        * **Single-owner** horses (0 or 1 share) are billed 100% to each
          placement's own ``owner``. This bills placements created outside the
          "new arrival" flow that have no share (QA #2) and, crucially, follows
          ownership changes over time — when a horse is moved to a new owner,
          the pre-move placement is billed to the old owner and the post-move
          placement to the new owner (QA #3).

        A stay from before a change of owners is in neither group. It keeps
        the owners who pay for it (``PlacementPayer``, written by
        ``PlacementService.change_owners``) and is billed to them by their
        shares, whoever owns the horse now.
        """
        charges = []
        # Days before the yard bills in Cgate were billed in its old system
        # (BusinessSettings.livery_billed_from, set by Import from Yardman).
        billed_from = cls.first_day_to_bill(owner)
        if billed_from and billed_from > period_start:
            period_start = billed_from
            if period_start > period_end:
                return charges
        co_owned_ids = cls._co_owned_horse_ids()

        def overlapping(qs):
            return qs.filter(
                start_date__lte=period_end,
            ).exclude(
                end_date__lt=period_start
            ).select_related('horse', 'location', 'rate_type').prefetch_related('rate_type__prices')

        # --- Stays from before a change of owners: billed to their payers ---
        kept = list(
            overlapping(Placement.objects.filter(payers__owner=owner))
            .prefetch_related('payers').distinct()
        )
        # Stays next to each other with the same payers bill as one line
        # (a move inside the yard), as for any other stay.
        by_payers = {}
        for placement in kept:
            payers = sorted(placement.payers.all(), key=lambda payer: payer.owner_id)
            key = (placement.horse_id, tuple(
                (payer.owner_id, payer.share_percentage, payer.is_primary_contact) for payer in payers
            ))
            by_payers.setdefault(key, (payers, []))[1].append(placement)
        for payers, placements in by_payers.values():
            mine = next(payer for payer in payers if payer.owner_id == owner.id)
            if len(payers) == 1:
                pct, amount_for = Decimal('100.00'), None
            else:
                pct = cls._effective_share_percentage(mine, payers)
                amount_for = payers
            # Days that another owner's invoice has billed in full are left
            # out, as for co-owners below: before owners had dates, a stay
            # was pointed at its new owner, and its earlier days are on the
            # old owner's invoices.
            for sub_start, sub_end in cls._unbilled_share_ranges(
                placements[0].horse_id, owner.id, pct, period_start, period_end,
                placement_ids=[placement.pk for placement in placements],
            ):
                for run in cls._merge_placement_runs(placements, sub_start, sub_end):
                    full = cls._run_full_amount(run, sub_start, sub_end)
                    charge = cls._build_livery_charge(
                        run, sub_start, sub_end,
                        share_percentage=pct,
                        amount=cls._reconciled_amount(full, owner.id, amount_for) if amount_for else None,
                    )
                    if charge:
                        charges.append(charge)

        # --- Co-owned horses this owner has a share in: split by share % ---
        owner_shares = OwnershipShare.objects.filter(
            owner=owner
        ).select_related('horse')
        for share in owner_shares:
            if share.horse_id not in co_owned_ids:
                continue  # single/partial share handled as single-owner below
            all_shares = list(share.horse.ownership_shares.all())
            pct = cls._effective_share_percentage(share, all_shares)
            runs = cls._merge_placement_runs(
                overlapping(Placement.objects.filter(horse_id=share.horse_id, payers__isnull=True)),
                period_start, period_end,
            )
            # Shares have no dates, so a share added after a period was
            # billed would bill that period again. Bill only the days that
            # other owners' live invoices have not already billed in full.
            for sub_start, sub_end in cls._unbilled_share_ranges(
                share.horse_id, owner.id, pct, period_start, period_end,
            ):
                sub_runs = cls._merge_placement_runs(
                    overlapping(Placement.objects.filter(horse_id=share.horse_id, payers__isnull=True)),
                    sub_start, sub_end,
                ) if (sub_start, sub_end) != (period_start, period_end) else runs
                for run in sub_runs:
                    # Reconcile the split once per run, not per placement —
                    # the penny remainder is settled against the whole line.
                    full = cls._run_full_amount(run, sub_start, sub_end)
                    charge = cls._build_livery_charge(
                        run, sub_start, sub_end,
                        share_percentage=pct,
                        amount=cls._reconciled_amount(full, owner.id, all_shares),
                    )
                    if charge:
                        charges.append(charge)

        # --- Single-owner horses: bill each placement's owner at 100% ---
        single_owner_runs = cls._merge_placement_runs(
            overlapping(
                Placement.objects.filter(owner=owner, payers__isnull=True)
                .exclude(horse_id__in=co_owned_ids)
            ),
            period_start, period_end,
        )
        for run in single_owner_runs:
            charge = cls._build_livery_charge(
                run, period_start, period_end,
                share_percentage=Decimal('100.00'),
            )
            if charge:
                charges.append(charge)

        return charges

    @classmethod
    def get_unbilled_charges(cls, owner, period_end, with_billed_elsewhere=False):
        """Get extra charges for this owner, handling ownership splits.

        Two cases:
        - split_by_ownership=False: charge goes 100% to the specified owner
        - split_by_ownership=True: charge is split among co-owners by share %,
          with the rounding remainder / sub-100% shortfall billed to the
          primary contact so the splits sum exactly to the charge (QA #4/#5)
        - a charge from before a change of owners is split among the
          owners it kept (billing.ChargePayer), in the same way

        Charges up to the owner's "Already billed until" are left out,
        unless ``with_billed_elsewhere``.

        A split charge on a horse with NO OwnershipShare rows has no shares to
        split across, so it falls back to Case 1 and bills 100% to the
        charge's owner — otherwise it would never be billed at all.
        """
        charges = []

        # Case 1: Direct charges (no split) — bill to specified owner.
        # Includes split-flagged charges on horses without any ownership
        # shares, which would otherwise match neither case.
        shareless_split_ids = list(
            ExtraCharge.objects.filter(
                owner=owner,
                invoiced=False,
                date__lte=period_end,
                split_by_ownership=True,
                payers__isnull=True,    # case 3 bills a charge that has payers
            )
            .exclude(horse__ownership_shares__isnull=False)
            .values_list('id', flat=True)
        )
        direct_charges = ExtraCharge.objects.filter(
            models.Q(
                owner=owner,
                invoiced=False,
                date__lte=period_end,
                split_by_ownership=False,
            )
            | models.Q(id__in=shareless_split_ids)
        ).select_related('horse', 'service_provider')

        for charge in direct_charges:
            charges.append({
                'horse': charge.horse,
                'charge': charge,
                'description': cls._charge_line_description(charge),
                'date': charge.date,
                'days': 1,
                'daily_rate': charge.amount,
                'full_amount': charge.amount,
                'amount': charge.amount,
                'share_percentage': Decimal('100.00'),
                'line_type': charge.charge_type,
            })

        # A split charge stays invoiced=False until every co-owner is
        # billed, so exclude charges this owner already has a line item
        # for on a live (non-cancelled) invoice — otherwise the same
        # share would be billed to them again.
        # charge__isnull excludes livery lines: their NULL charge_id would
        # poison the NOT IN subquery and exclude every split charge.
        already_billed_here = InvoiceLineItem.objects.filter(
            invoice__owner=owner,
            charge__isnull=False,
        ).exclude(
            invoice__status=Invoice.Status.CANCELLED,
        ).values('charge_id')

        def split_line(charge, mine, everyone):
            """This owner's line for a charge split between ``everyone``."""
            pct = cls._effective_share_percentage(mine, everyone)
            share_note = f" ({pct:g}% share)" if pct < Decimal('100') else ""
            return {
                'horse': charge.horse,
                'charge': charge,
                'description': f"{cls._charge_line_description(charge)}{share_note}",
                'date': charge.date,
                'days': 1,
                'daily_rate': charge.amount,
                'full_amount': charge.amount,
                'amount': cls._reconciled_amount(charge.amount, owner.id, everyone),
                'share_percentage': pct,
                'line_type': charge.charge_type,
            }

        # Case 2: Split charges — find charges on horses this owner has shares in
        owner_shares = OwnershipShare.objects.filter(owner=owner).select_related('horse')
        horse_share_map = {s.horse_id: s for s in owner_shares}

        if horse_share_map:
            split_charges = ExtraCharge.objects.filter(
                horse_id__in=horse_share_map.keys(),
                invoiced=False,
                date__lte=period_end,
                split_by_ownership=True,
                payers__isnull=True,    # case 3 bills a charge that has payers
            ).exclude(
                id__in=already_billed_here,
            ).select_related('horse', 'service_provider')

            # All shares per involved horse, so the split can reconcile to 100%.
            all_shares_by_horse = {}
            for s in OwnershipShare.objects.filter(horse_id__in=horse_share_map.keys()):
                all_shares_by_horse.setdefault(s.horse_id, []).append(s)

            for charge in split_charges:
                share = horse_share_map[charge.horse_id]
                all_shares = all_shares_by_horse.get(charge.horse_id, [share])
                charges.append(split_line(charge, share, all_shares))

        # Case 3: charges from before a change of owners. They keep the
        # owners who pay for them (billing.ChargePayer, written by
        # PlacementService.change_owners) and are split by those shares,
        # whoever owns the horse now. A charge that is no longer split
        # goes to its own owner (case 1), so its payers do not count.
        kept_charges = ExtraCharge.objects.filter(
            payers__owner=owner,
            invoiced=False,
            split_by_ownership=True,
            date__lte=period_end,
        ).exclude(
            id__in=already_billed_here,
        ).select_related('horse', 'service_provider').prefetch_related('payers').distinct()
        for charge in kept_charges:
            payers = list(charge.payers.all())
            mine = next(payer for payer in payers if payer.owner_id == owner.id)
            charges.append(split_line(charge, mine, payers))

        if owner.billed_until and not with_billed_elsewhere:
            charges = [c for c in charges if c['date'] > owner.billed_until]
        return charges

    @classmethod
    def calculate_invoice_preview(cls, owner, period_start, period_end):
        """Calculate a preview of invoice charges without creating anything."""
        livery_charges = cls.calculate_livery_charges(owner, period_start, period_end)
        extra_charges = cls.get_unbilled_charges(owner, period_end)

        all_charges = livery_charges + extra_charges
        subtotal = sum(c['amount'] for c in all_charges)
        horse_groups = group_preview_charges_by_horse(all_charges)

        from .credit import balance as credit_balance

        vat_rate = owner.issuing_business.vat_rate
        vat_amount = (subtotal * vat_rate / Decimal('100')).quantize(Decimal('0.01'))

        return {
            'livery_charges': livery_charges,
            'extra_charges': extra_charges,
            'all_charges': all_charges,
            'horse_groups': horse_groups,
            'subtotal': subtotal,
            'vat_rate': vat_rate,
            'vat_amount': vat_amount,
            'total': subtotal + vat_amount,
            'credit': min(credit_balance(owner, owner.business), subtotal + vat_amount),
        }

    @classmethod
    @transaction.atomic
    def create_invoice(cls, owner, period_start, period_end, notes=''):
        """Create one invoice for all of an owner's horses."""
        owner, livery_charges, extra_charges = cls._lock_and_price(
            owner, period_start, period_end
        )
        return cls._write_invoice(
            owner, period_start, period_end, notes,
            livery_charges, extra_charges,
        )

    @classmethod
    @transaction.atomic
    def create_invoices(cls, owner, period_start, period_end, notes=''):
        """Create the owner's invoices for a period, as a list.

        One invoice for all their horses, or, when the owner is billed one
        invoice per horse (``Owner.invoice_per_horse``), one invoice for each
        horse with something to bill, in horse-name order. The per-horse
        invoices are made together and share the period, so the overlap and
        coverage checks keep working on the owner as a whole.
        """
        if not owner.invoice_per_horse:
            return [cls.create_invoice(owner, period_start, period_end, notes)]

        owner, livery_charges, extra_charges = cls._lock_and_price(
            owner, period_start, period_end
        )
        horses = {c['horse'] for c in livery_charges + extra_charges}

        invoices = []
        covered = []
        for horse in sorted(horses, key=lambda h: (h.name.lower(), h.pk)):
            # Each horse is billed for the days no live invoice of its own
            # covers, so a cancelled horse invoice can be issued again.
            gaps = cls.uncovered_periods(owner, period_start, period_end, horse=horse)
            if not gaps:
                covered.append(horse)
                continue
            extras = [c for c in extra_charges if c['horse'] == horse]
            for index, (gap_start, gap_end) in enumerate(gaps):
                if (gap_start, gap_end) == (period_start, period_end):
                    livery = livery_charges
                else:
                    livery = cls.calculate_livery_charges(owner, gap_start, gap_end)
                livery = [c for c in livery if c['horse'] == horse]
                # Unbilled extras are not period-bound: they go on the last gap.
                gap_extras = extras if index == len(gaps) - 1 else []
                if sum(c['amount'] for c in livery + gap_extras) <= 0:
                    continue
                invoices.append(cls._write_invoice(
                    owner, gap_start, gap_end, notes, livery, gap_extras,
                    horse=horse,
                ))
        if not invoices and covered:
            raise DuplicateInvoiceError(
                f"{owner.name}'s horses already have invoices covering "
                f"{period_start} to {period_end}."
            )
        if not invoices:
            raise NothingToInvoiceError(
                f"{owner.name} has nothing billable for "
                f"{period_start} to {period_end}."
            )
        return invoices

    @classmethod
    def _lock_and_price(cls, owner, period_start, period_end):
        """Lock the owner, refuse an overlap, and price the period once.

        Returns (owner, livery_charges, extra_charges). Raises
        DuplicateInvoiceError or NothingToInvoiceError. Must run inside the
        caller's transaction.
        """
        # Serialise concurrent invoice creation per owner: the overlap check
        # below is check-then-act, so without this lock two simultaneous
        # "generate" clicks can both pass it and double-bill the period.
        owner = Owner.objects.select_for_update().get(pk=owner.pk)
        existing = cls.check_for_overlapping_invoices(owner, period_start, period_end)
        if existing:
            raise DuplicateInvoiceError(
                f"{owner.name} already has invoice {existing.invoice_number} "
                f"covering {existing.period_start} to {existing.period_end} "
                f"which overlaps with this period."
            )

        # Price the period ONCE, under the owner lock, before consuming an
        # invoice number. The monthly run used to do a full preview pass and
        # then recompute everything here — twice the query fan-out per owner
        # on the one day the whole yard gets billed.
        livery_charges = cls.calculate_livery_charges(owner, period_start, period_end)
        extra_charges = cls.get_unbilled_charges(owner, period_end)
        if sum(c['amount'] for c in livery_charges + extra_charges) <= 0:
            raise NothingToInvoiceError(
                f"{owner.name} has nothing billable for "
                f"{period_start} to {period_end}."
            )
        return owner, livery_charges, extra_charges

    @classmethod
    def _write_invoice(cls, owner, period_start, period_end, notes,
                       livery_charges, extra_charges, horse=None, business=USUAL):
        """Write one invoice from charges already priced and checked.
        ``business``: who bills, when it is not the owner's usual one."""
        settings = BusinessSettings.get_settings()
        issuer = owner.business if business is USUAL else business
        business = issuer or settings

        # Create the invoice (VAT rate snapshotted so later settings changes
        # don't rewrite this invoice's totals)
        invoice = Invoice.objects.create(
            owner=owner,
            business=issuer,
            invoice_number=business.get_next_invoice_number(),
            period_start=period_start,
            period_end=period_end,
            payment_terms_days=settings.default_payment_terms,
            due_date=period_end + timedelta(days=settings.default_payment_terms),
            notes=notes,
            vat_rate=business.vat_rate,
            customer_reference=owner.invoice_reference,
            horse=horse,
        )
        cls._write_lines(invoice, owner, livery_charges, extra_charges)
        return invoice

    @classmethod
    def _write_lines(cls, invoice, owner, livery_charges, extra_charges):
        """Put priced charges on an invoice with no lines, and total it."""
        # Line items are written in one INSERT (bulk_create) and plain
        # charges marked invoiced in one UPDATE: one query each per line
        # made the monthly run about 37 queries per invoice.
        new_lines = []
        plain_charges = []

        # Add livery line items
        for charge in livery_charges:
            new_lines.append(InvoiceLineItem(
                invoice=invoice,
                horse=charge['horse'],
                placement=charge['placement'],
                line_type=InvoiceLineItem.LineType.LIVERY,
                description=charge['description'],
                quantity=Decimal(str(charge['days'])),
                unit_price=charge['daily_rate'],
                line_total=charge['amount'],
                share_percentage=charge['share_percentage'],
            ))

        # Add extra charge line items (priced above, same pass)
        for charge in extra_charges:
            line_type_map = {
                'vet': InvoiceLineItem.LineType.VET,
                'farrier': InvoiceLineItem.LineType.FARRIER,
                'vaccination': InvoiceLineItem.LineType.VACCINATION,
                'feed': InvoiceLineItem.LineType.FEED,
                'medication': InvoiceLineItem.LineType.OTHER,
                'transport': InvoiceLineItem.LineType.OTHER,
                'equipment': InvoiceLineItem.LineType.OTHER,
                'dentist': InvoiceLineItem.LineType.OTHER,
                'physio': InvoiceLineItem.LineType.OTHER,
                'training': InvoiceLineItem.LineType.TRAINING,
            }
            line_type = line_type_map.get(
                charge['line_type'],
                InvoiceLineItem.LineType.OTHER
            )

            new_lines.append(InvoiceLineItem(
                invoice=invoice,
                horse=charge['horse'],
                charge=charge['charge'],
                line_type=line_type,
                description=charge['description'],
                quantity=Decimal('1'),
                unit_price=charge['amount'],
                line_total=charge['amount'],
                share_percentage=charge['share_percentage'],
            ))

        InvoiceLineItem.objects.bulk_create(new_lines)

        for charge in extra_charges:
            # Mark split charges as invoiced only when all co-owners have been billed
            extra_charge = charge['charge']
            if extra_charge.split_by_ownership:
                cls._maybe_mark_split_charge_invoiced(extra_charge, invoice, owner)
            else:
                extra_charge.invoiced = True
                extra_charge.invoice = invoice
                plain_charges.append(extra_charge.pk)
        if plain_charges:
            ExtraCharge.all_objects.filter(pk__in=plain_charges).update(invoiced=True, invoice=invoice)

        # Recalculate totals
        invoice.recalculate_totals()

        # What the client has in credit comes off now, so nobody has to
        # remember it (invoicing/credit.py).
        from .credit import use_on
        use_on(invoice, automatic=True)

    @staticmethod
    def _maybe_mark_split_charge_invoiced(extra_charge, invoice, current_owner):
        """Mark a split charge as invoiced once all co-owners have been billed for it."""
        # The owners the charge kept at a change of owners, else the
        # horse's owners now.
        all_owner_ids = set(extra_charge.payers.values_list('owner_id', flat=True))
        if not all_owner_ids:
            all_shares = OwnershipShare.objects.filter(horse=extra_charge.horse)
            all_owner_ids = set(s.owner_id for s in all_shares)

        # Find which owners already have invoice line items for this charge
        # on live invoices — a cancelled invoice doesn't bill anyone.
        already_invoiced = set(
            InvoiceLineItem.objects.filter(
                charge=extra_charge
            ).exclude(
                invoice__status=Invoice.Status.CANCELLED
            ).values_list('invoice__owner_id', flat=True)
        )
        # Include the current owner (their line item was just created)
        already_invoiced.add(current_owner.id)
        # And those who were billed for it outside EquiTab.
        already_invoiced |= set(Owner.objects.filter(
            pk__in=all_owner_ids, billed_until__gte=extra_charge.date,
        ).values_list('pk', flat=True))

        if all_owner_ids.issubset(already_invoiced):
            extra_charge.mark_as_invoiced(invoice)

    @staticmethod
    def get_owners_for_billing(period_start, period_end):
        """Get all owners who should receive invoices for a period.

        A superset mirroring calculate_livery_charges; generate_monthly_invoices
        filters out anyone whose preview total is zero. Returns owners who have:
        - OwnershipShares on horses with placements overlapping the period
          (co-owners), OR
        - an overlapping placement they own directly (single-owner horses,
          including ownership changes via a move), OR
        - a share of an overlapping stay from before a change of owners
          (PlacementPayer), OR
        - direct (non-split) unbilled extra charges.
        """
        overlapping_placements = Placement.objects.filter(
            start_date__lte=period_end,
        ).exclude(
            end_date__lt=period_start
        )

        horses_with_placements = Horse.objects.filter(
            pk__in=overlapping_placements.values('horse')
        )

        owners_via_shares = Owner.objects.filter(
            ownership_shares__horse__in=horses_with_placements
        ).distinct()

        # Owners named directly on an overlapping placement (covers single-owner
        # horses and both sides of an ownership change).
        owners_via_placements = Owner.objects.filter(
            placements__in=overlapping_placements
        ).distinct()

        # Owners who pay for a stay from before a change of owners
        # (PlacementPayer): they may own no horse on the yard any more.
        owners_via_payers = Owner.objects.filter(
            placement_payers__placement__in=overlapping_placements
        ).distinct()

        # Owners with direct (non-split) unbilled charges, plus split charges
        # on share-less horses (billed 100% to the charge owner — see
        # get_unbilled_charges).
        owners_via_charges = Owner.objects.filter(
            models.Q(extra_charges__split_by_ownership=False)
            | models.Q(extra_charges__horse__ownership_shares__isnull=True),
            extra_charges__invoiced=False,
            extra_charges__date__lte=period_end,
            extra_charges__deleted_at__isnull=True,
        ).distinct()

        # Co-owners of horses with unbilled split charges, regardless of
        # whether the horse has a placement in the period — a vet bill
        # entered after a co-owned horse departed used to fall into a
        # permanent gap and never be invoiced by any run.
        owners_via_split_charges = Owner.objects.filter(
            ownership_shares__horse__extra_charges__invoiced=False,
            ownership_shares__horse__extra_charges__split_by_ownership=True,
            ownership_shares__horse__extra_charges__date__lte=period_end,
            ownership_shares__horse__extra_charges__deleted_at__isnull=True,
        ).distinct()

        # Owners who pay for a charge from before a change of owners
        # (billing.ChargePayer).
        owners_via_charge_payers = Owner.objects.filter(
            charge_payers__charge__invoiced=False,
            charge_payers__charge__split_by_ownership=True,
            charge_payers__charge__date__lte=period_end,
            charge_payers__charge__deleted_at__isnull=True,
        ).distinct()

        owners = (
            owners_via_shares
            | owners_via_placements
            | owners_via_charges
            | owners_via_split_charges
        ).distinct()
        # The two payer groups are added by id, not with "|": each "|"
        # joins one more table to the same query, and the rows multiply.
        kept = set(owners_via_payers.values_list('pk', flat=True))
        kept |= set(owners_via_charge_payers.values_list('pk', flat=True))
        if not kept:
            return owners
        return Owner.objects.filter(
            models.Q(pk__in=owners.values('pk')) | models.Q(pk__in=kept)
        )

    @classmethod
    def uncovered_periods(cls, owner, period_start, period_end, horse=None):
        """Sub-ranges of [period_start, period_end] no live invoice covers.

        Livery has no per-day "billed" marker — coverage is the invoice
        period itself. A partial-period invoice (e.g. settling up a horse
        that left on the 10th) must therefore not suppress the rest of the
        month: the remainder is still billable and is returned here as one
        or more (start, end) gaps. Returns [(period_start, period_end)]
        when nothing overlaps, [] when the period is fully covered.
        With ``horse``, only invoices that cover that horse count
        (see ``_live_invoices``).
        """
        existing = cls._live_invoices(
            owner, period_start, period_end, horse=horse,
        ).order_by('period_start')

        gaps = []
        cursor = period_start
        for inv in existing:
            if inv.period_start > cursor:
                gaps.append((cursor, inv.period_start - timedelta(days=1)))
            cursor = max(cursor, inv.period_end + timedelta(days=1))
            if cursor > period_end:
                break
        if cursor <= period_end:
            gaps.append((cursor, period_end))
        return gaps

    @staticmethod
    def last_invoiced_date(owner):
        """End of the owner's latest live invoice period, or None."""
        return (
            Invoice.objects.filter(owner=owner)
            .exclude(status=Invoice.Status.CANCELLED)
            .order_by('-period_end')
            .values_list('period_end', flat=True)
            .first()
        )

    @classmethod
    def resolve_period(cls, owner, period_start, period_end):
        """Fit a requested period around the owner's live invoices.

        The user picks a wide range ("what does she owe up to today?")
        and must not have to find the day after the last invoice by hand.
        When live invoices cover only the start of the range, the start
        moves forward to the first day no invoice covers. Gaps between
        invoices with no livery to bill (before any horse arrived, say)
        are ignored. Unbilled extra charges are not period-bound, so the
        tail of the range carries them.

        Any other overlap — an invoice that covers the end or the middle
        of the range, or an earlier gap with livery still to bill — is a
        real clash, and stays blocked.

        Returns a dict:
        * ``period_start`` / ``period_end`` — the period to bill, or None
          when blocked.
        * ``invoiced`` — the live invoices skipped over at the start.
        * ``blocker`` — the overlapping invoice when blocked, else None.
        * ``unbilled_gaps`` — when blocked, the gaps with livery to bill.
        """
        covering = list(
            cls._live_invoices(owner, period_start, period_end).order_by('period_start')
        )
        result = {
            'period_start': period_start,
            'period_end': period_end,
            'invoiced': [],
            'blocker': None,
            'unbilled_gaps': [],
        }
        if not covering:
            return result

        gaps = [
            (start, end)
            for start, end in cls.uncovered_periods(owner, period_start, period_end)
            if end == period_end
            or cls.calculate_livery_charges(owner, start, end)
        ]
        tail_open = bool(gaps) and gaps[-1][1] == period_end
        if tail_open and len(gaps) == 1:
            new_start = gaps[0][0]
            result['period_start'] = new_start
            result['invoiced'] = [
                inv for inv in covering if inv.period_end < new_start
            ]
            return result

        result.update(
            period_start=None,
            period_end=None,
            # Name the invoice that covers the end of the range; if the end
            # is open, the clash is an earlier gap — name the first invoice.
            blocker=covering[0] if tail_open else covering[-1],
            unbilled_gaps=gaps,
        )
        return result

    @classmethod
    def preview_unbilled(cls, owner, period_start, period_end):
        """Preview for the create form: only what is not yet invoiced.

        Same as ``calculate_invoice_preview``, on the period
        ``resolve_period`` gives, plus its keys so the panel can say what
        it skipped. When blocked, there are no charges to show.
        """
        resolved = cls.resolve_period(owner, period_start, period_end)
        if resolved['blocker']:
            preview = {'horse_groups': [], 'total': Decimal('0.00')}
        else:
            preview = cls.calculate_invoice_preview(
                owner, resolved['period_start'], resolved['period_end']
            )
        preview.update(resolved)
        preview['requested_start'] = period_start
        preview['start_moved'] = (
            resolved['period_start'] is not None
            and resolved['period_start'] != period_start
        )
        if preview['start_moved']:
            preview['invoiced_until'] = resolved['period_start'] - timedelta(days=1)
        preview['last_invoiced'] = cls.last_invoiced_date(owner)
        # create_invoices makes one invoice for each horse with a positive
        # total when the owner is billed per horse, and skips a horse whose
        # own invoices already cover the period.
        preview['per_horse'] = owner.invoice_per_horse
        if owner.invoice_per_horse and preview['horse_groups']:
            start, end = resolved['period_start'], resolved['period_end']
            billed = [
                group for group in preview['horse_groups']
                if group['horse'] is not None
                and not cls.uncovered_periods(owner, start, end, horse=group['horse'])
            ]
            if billed:
                preview['already_invoiced_horses'] = [g['horse_name'] for g in billed]
                groups = [g for g in preview['horse_groups'] if g not in billed]
                subtotal = sum((g['subtotal'] for g in groups), Decimal('0.00'))
                vat_amount = (subtotal * preview['vat_rate'] / Decimal('100')).quantize(Decimal('0.01'))
                preview.update(
                    horse_groups=groups, subtotal=subtotal,
                    vat_amount=vat_amount, total=subtotal + vat_amount,
                )
        preview['per_horse_count'] = sum(
            1 for group in preview.get('horse_groups', []) if group['subtotal'] > 0
        )
        # After the per-horse total above: no more than the invoice.
        preview['credit'] = min(preview.get('credit', Decimal('0.00')), preview['total'])
        preview['to_pay'] = preview['total'] - preview['credit']
        return preview

    @staticmethod
    def generate_monthly_invoices(year, month):
        """Generate invoices for all owners for a given month.

        Includes both direct placement owners and fractional owners. Owners
        with an invoice already covering part of the month are billed for
        the uncovered remainder; only owners whose whole month is covered
        are skipped.
        """
        from calendar import monthrange

        # Calculate period
        first_day = date(year, month, 1)
        last_day = date(year, month, monthrange(year, month)[1])

        # Get all owners who should be billed (via ownership shares)
        owners = InvoiceService.get_owners_for_billing(first_day, last_day)

        invoices = []
        skipped = []
        for owner in owners:
            gaps = InvoiceService.uncovered_periods(owner, first_day, last_day)
            if not gaps:
                skipped.append(owner)
                continue

            for gap_start, gap_end in gaps:
                try:
                    created = InvoiceService.create_invoices(
                        owner, gap_start, gap_end
                    )
                except NothingToInvoiceError:
                    # Zero total for this gap — no invoice number consumed.
                    continue
                except DuplicateInvoiceError:
                    # A concurrent run (beat task vs manual click) got there
                    # first — treat as already covered rather than aborting
                    # the whole batch.
                    skipped.append(owner)
                    continue
                invoices.extend(created)

        return invoices, skipped


class StatementService:
    """Aged-debtor and owner-statement reporting over the payment ledger."""

    BUCKETS = [
        ('current', 'Current'),
        ('b1_30', '1–30 days'),
        ('b31_60', '31–60 days'),
        ('b61_90', '61–90 days'),
        ('b90_plus', '90+ days'),
    ]

    @staticmethod
    def _bucket_key(due_date, today):
        days = (today - due_date).days if due_date else 0
        if days <= 0:
            return 'current'
        if days <= 30:
            return 'b1_30'
        if days <= 60:
            return 'b31_60'
        if days <= 90:
            return 'b61_90'
        return 'b90_plus'

    @classmethod
    def aged_debtors(cls):
        """Outstanding balance per owner, bucketed by days past due.

        Open = SENT/OVERDUE invoices with a remaining balance after recorded
        payments. Returns (rows, totals): rows sorted largest debt first,
        each {'owner', buckets..., 'total'}; totals is the same shape summed.
        """
        from django.db.models import DecimalField, ExpressionWrapper, F, Sum, Value
        from django.db.models.functions import Coalesce

        today = timezone.localdate()
        open_invoices = Invoice.objects.filter(
            status__in=[Invoice.Status.SENT, Invoice.Status.OVERDUE]
        ).select_related('owner').annotate(
            balance=ExpressionWrapper(
                F('total') - Coalesce(
                    Sum('payments__amount', filter=LIVE_PAYMENTS), Value(Decimal('0.00'))
                ),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        )

        zero_buckets = {key: Decimal('0.00') for key, _ in cls.BUCKETS}
        by_owner = {}
        for invoice in open_invoices:
            if invoice.balance <= 0:
                continue
            row = by_owner.setdefault(invoice.owner, dict(zero_buckets, total=Decimal('0.00')))
            key = cls._bucket_key(invoice.due_date, today)
            row[key] += invoice.balance
            row['total'] += invoice.balance

        rows = [
            {'owner': owner, **buckets}
            for owner, buckets in sorted(
                by_owner.items(), key=lambda kv: kv[1]['total'], reverse=True
            )
        ]
        totals = dict(zero_buckets, total=Decimal('0.00'))
        for row in rows:
            for key in totals:
                totals[key] += row[key]
        return rows, totals

    @staticmethod
    def build_owner_statement(owner):
        """Statement of account for one owner: every issued invoice (sent,
        overdue or paid) with its paid-to-date and balance, plus overall
        totals. Drafts are left out: they have not been sent, so the owner
        does not owe them yet (aged debtors leaves them out too)."""
        invoices = list(
            owner.invoices.filter(status__in=[
                Invoice.Status.SENT, Invoice.Status.OVERDUE, Invoice.Status.PAID,
            ])
            .select_related('business')
            .prefetch_related('payments')
            .order_by('created_at')
        )
        rows = []
        owed = {}
        totals = {
            'invoiced': Decimal('0.00'),
            'paid': Decimal('0.00'),
            'balance': Decimal('0.00'),
        }
        for invoice in invoices:
            paid = sum((p.amount for p in invoice.payments.all()), Decimal('0.00'))
            balance = invoice.total - paid
            rows.append({
                'invoice': invoice,
                'paid': paid,
                'balance': balance,
            })
            totals['invoiced'] += invoice.total
            totals['paid'] += paid
            totals['balance'] += balance
            owed[invoice.business] = owed.get(invoice.business, Decimal('0.00')) + balance
        from .credit import balance as credit_balance

        totals['credit'] = credit_balance(owner)
        # Credit pays only the invoices of the business that has the money.
        to_pay = {
            business: amount - credit_balance(owner, business) for business, amount in owed.items()
        }
        totals['to_pay'] = sum((max(amount, Decimal('0.00')) for amount in to_pay.values()), Decimal('0.00'))
        # Who to pay: one business for most owners. ``amount`` shows when
        # there are more.
        main = BusinessSettings.get_settings()
        payees = [
            {'business': business or main, 'amount': amount} for business, amount in to_pay.items() if amount > 0
        ] or [{'business': owner.issuing_business, 'amount': totals['to_pay']}]
        return {'owner': owner, 'rows': rows, 'totals': totals, 'payees': payees}


class CreditNoteRefused(Exception):
    pass


@transaction.atomic
def issue_credit_note(invoice, amount, reason, date, user=None):
    """Credit part or all of what is still owed on ``invoice``.

    Stored as a payment of method CREDIT_NOTE with its own number from the
    CN series, so balances, statuses and every outstanding figure treat it
    the same way as money received. Money figures that must not count it
    (received in a month, the dashboard's "received") filter it out.
    """
    invoice = Invoice.objects.select_for_update().get(pk=invoice.pk)
    if invoice.status not in (Invoice.Status.SENT, Invoice.Status.OVERDUE, Invoice.Status.PAID):
        raise CreditNoteRefused("Only an invoice that has been sent can be credited. Edit a draft instead.")
    if amount <= 0 or amount > invoice.balance_due:
        raise CreditNoteRefused(f"A credit note must be between £0.01 and the {gbp(invoice.balance_due)} still owed.")
    number = invoice.issuing_business.get_next_credit_note_number()
    credit = Payment.objects.create(
        invoice=invoice, date=date, amount=amount,
        method=Payment.Method.CREDIT_NOTE, reference=number,
        credit_note_number=number, notes=reason,
    )
    invoice.refresh_payment_status()
    return credit
