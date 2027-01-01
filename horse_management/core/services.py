"""
Placement lifecycle services.

Encapsulates the business logic for horse arrivals, departures, and moves,
keeping views thin and logic testable.
"""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Max
from django.utils import timezone

from .models import Horse, Location, LocationUsagePeriod, OwnershipShare, Placement


def _refuse_future_date(day, what):
    """Moves and arrivals are recorded on the day, not ahead.

    A move dated next week closed the current stay and showed the horse in
    the new field at once, and until that date it could not be moved or
    departed ("must be after the current placement start date").
    Departures already schedule a future date properly.
    """
    if day and day > timezone.localdate():
        raise ValidationError(
            f"{what} can't be dated in the future. Record it on the day it happens."
        )


def _long_date(day):
    from django.utils.formats import date_format

    return date_format(day, 'j M Y')


class OwnerArrangement:
    """The owners of a horse at one moment (PlacementService.owner_arrangement)."""

    def __init__(self, shares, payers):
        self.shares = shares    # the saved shares: [(owner id, share %, primary)]
        self.payers = payers    # who pays the livery, in the same form


class OwnerChange:
    """What ``PlacementService.change_owners`` did."""

    def __init__(self, from_date):
        self.from_date = from_date
        self.split = False       # a stay became two stays at from_date
        self.billed_to = None    # the open stay's new owner, if it changed
        self.kept = 0            # stays before from_date that keep their payers
        self.charges_kept = 0    # charges before from_date that keep their payers


# A superseding return may shorten the previous stay by at most this many
# already-elapsed days. Small trims are the yard-reality case (departed
# dated today/future, return backdated a few days); anything larger is
# almost certainly a typo'd date, and silently rewriting weeks of recorded
# — often already invoiced — history is worse than asking the user to edit
# the placement deliberately.
MAX_SUPERSEDE_TRIM_DAYS = 30


class Visit:
    """One time on the yard: the stays from an arrival to a departure.

    A move, a rate change and a change of owners each end a stay and start
    the next one the day after. So the arrival date is the start of the
    first stay in the row, and not always of the current stay.
    """

    def __init__(self, stays):
        self.stays = stays      # oldest first, at least one
        self.first = stays[0]
        self.last = stays[-1]

    @property
    def arrived(self):
        return self.first.start_date

    @property
    def left(self):
        """The day the horse left, or None while it is here."""
        return self.last.end_date


def _tell(event, horses, location, day):
    """Notify the yard of a horse movement once this transaction commits
    (notifications/centre.py). Never raises."""
    from notifications import centre
    centre.after_commit(centre.horses_moved, event, list(horses), location=location, day=day)


class PlacementService:
    """Service for managing horse placement lifecycle."""

    @staticmethod
    @transaction.atomic
    def create_new_arrival(*, name, sex='', color='', date_of_birth=None,
                           sire_name='', passport_number='', has_passport=False,
                           microchip='',
                           owner, location, rate_type, arrival_date,
                           expected_departure=None, notes='', shares=None):
        """Create a new horse and place it at a location in one atomic step.

        ``shares`` is a list of (owner, percentage, is_primary) when the
        horse has more than one owner (core.forms.BaseCoOwnerFormSet);
        without it ``owner`` gets 100%. The stay is billed to ``owner``.

        Returns the created (horse, placement) tuple.
        """
        from .identity import normalise_microchip
        horse = Horse.objects.create(
            name=name,
            sex=sex,
            color=color,
            date_of_birth=date_of_birth,
            sire_name=sire_name,
            passport_number=passport_number,
            has_passport=has_passport,
            microchip=normalise_microchip(microchip),
            is_active=True,
        )
        for share_owner, percentage, is_primary in shares or [(owner, 100, True)]:
            share = OwnershipShare(
                horse=horse, owner=share_owner,
                share_percentage=percentage, is_primary_contact=is_primary,
            )
            # The form checked the total of all the rows; the model's own
            # check would add each row to the rows saved before it.
            share._total_checked_by_formset = True
            share.save()
        _refuse_future_date(arrival_date, 'An arrival')
        placement = Placement(
            horse=horse,
            owner=owner,
            location=location,
            rate_type=rate_type,
            start_date=arrival_date,
            expected_departure=expected_departure,
            notes=notes,
        )
        placement.full_clean()
        placement.save()
        _tell('arrived', [horse], location, arrival_date)
        return horse, placement

    @staticmethod
    def latest_visit(horse):
        """The ``Visit`` the horse is on now, or its last one after it
        left. None for a horse that was never placed."""
        stays = list(
            Placement.objects.filter(horse=horse).select_related('location').order_by('-start_date', '-pk')
        )
        if not stays:
            return None
        visit = stays[:1]
        for earlier in stays[1:]:
            # The same rule as core.horse_record.departures.
            if earlier.end_date is None or earlier.end_date < visit[-1].start_date - timedelta(days=1):
                break
            visit.append(earlier)
        return Visit(visit[::-1])

    @staticmethod
    def check_arrival_date(horse, day):
        """Raise ValidationError when the latest visit cannot start on
        ``day``. Returns the visit."""
        visit = PlacementService.latest_visit(horse)
        if visit is None:
            raise ValidationError(f"{horse.name} has no arrival to change. Log an arrival first.")
        if day == visit.arrived:
            return visit
        _refuse_future_date(day, 'An arrival')
        first = visit.first
        if first.end_date and day > first.end_date:
            if first is visit.last:
                raise ValidationError(
                    f"{horse.name} left on {_long_date(first.end_date)}. The arrival can't be after that."
                )
            raise ValidationError(
                f"{horse.name} has a move or a change of rate or owner on "
                f"{_long_date(first.end_date + timedelta(days=1))}. The arrival must be before that day."
            )
        before = (
            Placement.objects.filter(horse=horse, start_date__lt=first.start_date)
            .order_by('-start_date', '-pk').first()
        )
        if before is not None and day <= before.end_date:
            raise ValidationError(
                f"{horse.name} was here before, until {_long_date(before.end_date)}. "
                "The arrival must be after that day."
            )
        return visit

    @staticmethod
    @transaction.atomic
    def change_arrival_date(horse, day):
        """Correct the day the horse arrived on its latest visit.

        Only the start of the first stay moves, so moves, rates and owners
        after it stay as they are. Returns ``(stay, old_day)``, or None
        when ``day`` is the date it already has.
        """
        from .models import StableStay, Turnout

        # Locked before the read, as for a change of owners.
        Horse.objects.select_for_update().filter(pk=horse.pk).first()
        visit = PlacementService.check_arrival_date(horse, day)
        stay, old_day = visit.first, visit.arrived
        if day == old_day:
            return None
        stay.start_date = day
        stay.save()
        # A horse was in no stable, and in no paddock by day, before it came.
        # Placement.save() looks after the stable of an open stay only.
        for model in (StableStay, Turnout):
            for row in model.objects.filter(horse=horse, start_date__gte=old_day, start_date__lt=day):
                if row.end_date and row.end_date < day:
                    row.delete()
                else:
                    row.start_date = day
                    row.save(update_fields=['start_date'])
        # The horse in hand can hold the stay as it was (cached_property).
        horse.__dict__.pop('current_placement', None)
        return stay, old_day

    @staticmethod
    @transaction.atomic
    def move_horse(horse, *, new_location, move_date, new_owner=None,
                   new_rate_type=None, expected_departure=None, notes=''):
        """Move a horse to a new location.

        Ends the current placement and creates a new one.
        Returns the new placement.
        Raises ValidationError if the move is invalid.
        """
        _refuse_future_date(move_date, 'A move')
        current_placement = horse.current_placement

        # Resolve owner and rate type
        if not new_owner:
            new_owner = horse.primary_owner
        if not new_owner and current_placement:
            new_owner = current_placement.owner
        if not new_rate_type and current_placement:
            new_rate_type = current_placement.rate_type

        if not new_owner or not new_rate_type:
            raise ValidationError(
                "Owner and rate type are required when the horse has no current placement."
            )

        if current_placement and move_date <= current_placement.start_date:
            raise ValidationError(
                f"Move date must be after the current placement start date "
                f"({current_placement.start_date})."
            )

        new_placement = Placement(
            horse=horse,
            owner=new_owner,
            location=new_location,
            rate_type=new_rate_type,
            start_date=move_date,
            expected_departure=expected_departure,
            notes=notes,
        )

        # End current placement FIRST so overlap validation passes. All
        # is_active and field-usage bookkeeping (resting the emptied field,
        # recording the arrival, reactivating a departed horse) happens in
        # Placement.save's lifecycle hooks — no per-caller patching here.
        trimmed = None
        if current_placement:
            current_placement.end_date = move_date - timedelta(days=1)
            current_placement.save()
        else:
            # A departed horse being moved back on/before its recorded
            # departure date: the return supersedes that departure.
            trimmed = PlacementService._supersede_recorded_departure(
                horse, move_date, destination=new_location
            )
        new_placement.full_clean()
        new_placement.save()

        # Keep ownership in sync with the new placement owner so current_owner,
        # reminders and extra-charge defaults follow the horse. Only singly
        # owned horses are auto-adjusted; genuine fractional co-ownership must
        # be edited explicitly on the ownership screen.
        share_owner_was = PlacementService._sync_single_owner_share(horse, new_owner)
        PlacementService._charges_stay_with(horse, share_owner_was, move_date)

        # Views surface this so a trimmed departure is never silent.
        new_placement.superseded_trim = trimmed
        # For the Undo of a move (undo_move_group). The stay this move
        # closed, or None for a horse that had none: only a move from a
        # stay can be undone. And the owner the horse's one share had, if
        # the move gave the horse to another owner.
        new_placement.previous_placement = current_placement
        new_placement.share_owner_was = share_owner_was
        _tell('arrived' if current_placement is None else 'moved', [horse], new_location, move_date)
        return new_placement

    @staticmethod
    @transaction.atomic
    def move_group(horses, *, new_location, move_date, new_rate_type=None,
                   notes='', from_location=None):
        """Move several horses to one location, each as ``move_horse`` does.

        Every horse keeps its own owner, and its own rate unless
        ``new_rate_type`` is given. A horse that cannot move is named with
        the reason, and the others still go: each move is in its own
        savepoint.

        ``from_location``: the move is "the horses of this location". A
        horse that is not there any more (someone moved it a moment ago)
        is left where it is.

        Returns ``(moved, failed)``: the new placements, and
        ``[(horse, reason)]`` for the horses that stayed.
        """
        moved, failed = [], []
        for horse in horses:
            current = horse.current_placement
            if from_location is not None and (
                current is None or current.location_id != from_location.pk
            ):
                failed.append((horse, f'it is not in {from_location.name} any more.'))
                continue
            if current is not None and current.location_id == new_location.pk:
                failed.append((horse, f'it is in {new_location.name} already.'))
                continue
            try:
                # move_horse is atomic, so inside this transaction it is a
                # savepoint: a refused move leaves nothing half done.
                moved.append(PlacementService.move_horse(
                    horse, new_location=new_location, move_date=move_date,
                    new_rate_type=new_rate_type, notes=notes,
                    # The group form has no box for this date. A move
                    # inside the yard does not change the day the horse
                    # leaves it: before, the date was lost with the move.
                    expected_departure=PlacementService.kept_departure(current, move_date),
                ))
            except ValidationError as e:
                failed.append((horse, '; '.join(e.messages)))
            except IntegrityError:
                # Another request moved the same horse a moment ago.
                failed.append((horse, 'another change to this horse was saved at the same time.'))
        return moved, failed

    @staticmethod
    def kept_departure(placement, move_date):
        """The expected departure date that a move takes to the new stay.

        The date of the stay the horse is in, when it is on or after the
        move. A date that passed is out of date (the horse is still here),
        and a stay cannot be closed on a day before it began, so that date
        is not taken.
        """
        expected = getattr(placement, 'expected_departure', None)
        return expected if expected and expected >= move_date else None

    @staticmethod
    @transaction.atomic
    def undo_move_group(placement_ids, *, destination_id, move_date, share_owner_id=None):
        """Put the horses of a move back where they came from: a group
        move, or the move of one horse.

        ``placement_ids``: the stays the move made, each one for a horse
        that came from another stay. For each horse the new stay is
        deleted and the stay before it is opened again, so the history
        reads as if the move did not happen. Placement's own delete and
        save hooks put the usage of both locations, the horse's stable
        and its turnout back.

        A horse is put back only if nothing changed after the move: the
        new stay is still open, still in ``destination_id`` from
        ``move_date``, not on an invoice, and the stay before it still
        ends the day before. Any other horse is named with the reason
        and left as it is. Each horse is in its own savepoint.

        ``share_owner_id``: the move of one horse gave it to another
        owner, and this owner had its one share before. The share goes
        back also, if it is still as the move left it.

        Returns ``(restored, failed, gone)``: the stays that are open
        again, ``[(horse, reason)]``, and how many of the new stays are
        not there any more (the move was undone already).
        """
        restored, failed = [], []
        # Locked, so a second tap on Undo waits and then finds nothing.
        # Only the stays: the horse and the location are read, not held.
        found = {
            placement.pk: placement
            for placement in Placement.objects.select_for_update(of=('self',)).filter(
                pk__in=placement_ids
            ).select_related('horse', 'location')
        }
        gone = len(set(placement_ids)) - len(found)
        for pk in placement_ids:
            new = found.pop(pk, None)
            if new is None:
                continue
            horse, where = new.horse, new.location.name
            if new.end_date is not None:
                failed.append((horse, f'it left {where} after the move.'))
                continue
            if new.location_id != destination_id or new.start_date != move_date:
                failed.append((horse, 'its stay was changed after the move.'))
                continue
            if new.invoice_items.exists():
                failed.append((horse, f'its stay in {where} is on an invoice.'))
                continue
            previous = (
                Placement.objects.filter(
                    horse=horse, end_date=new.start_date - timedelta(days=1),
                ).select_related('location').first()
            )
            if previous is None:
                failed.append((horse, 'the stay before the move was changed.'))
                continue
            moved_owner_id = new.owner_id
            try:
                with transaction.atomic():
                    # The new stay goes first: two open stays for one
                    # horse overlap, and the save below would refuse.
                    new.delete()
                    previous.end_date = None
                    previous.save()
                    if share_owner_id:
                        PlacementService._give_share_back(horse, moved_owner_id, share_owner_id)
            except ValidationError as e:
                failed.append((horse, '; '.join(e.messages)))
            except IntegrityError:
                failed.append((horse, 'another change to this horse was saved at the same time.'))
            else:
                restored.append(previous)
        if restored:
            from notifications import centre
            centre.after_commit(
                centre.move_undone, [p.horse for p in restored],
                moved_to_id=destination_id, day=move_date,
                back_in=PlacementService.one_location(restored),
            )
        return restored, failed, gone

    @staticmethod
    def _give_share_back(horse, from_owner_id, to_owner_id):
        """Undo what ``_sync_single_owner_share`` did in a move: the
        horse's one share goes back to the owner it had. Only if the share
        is still as the move left it, and that owner is still on file."""
        from .models import Owner

        shares = list(horse.ownership_shares.all())
        if (
            len(shares) == 1 and shares[0].owner_id == from_owner_id
            and Owner.objects.filter(pk=to_owner_id).exists()
        ):
            shares[0].owner_id = to_owner_id
            shares[0].save()

    @staticmethod
    def one_location(placements):
        """The location of these stays if it is the same for all, else None."""
        locations = {placement.location_id: placement.location for placement in placements}
        return next(iter(locations.values())) if len(locations) == 1 else None

    @staticmethod
    def _supersede_recorded_departure(horse, arrival_date, destination=None):
        """Let a departed horse arrive back on or before its recorded departure.

        Yard reality: a horse is departed (often dated today, or even a future
        date) and later logged as arriving back, backdated to when it really
        returned. The recorded departure is superseded by the return — trim
        the most recent ended placement to the day before the new arrival so
        the overlap check passes and no day is billed twice.

        Also repairs the old field's usage history: the departure may have
        auto-rested it from the wrong date (or the horse never really left,
        when the return is to the same field).

        Returns the trimmed placement (with ``superseded_from`` set to the
        old end date) or None if nothing needed trimming. Raises
        ValidationError when the return predates the previous stay's start,
        or when the trim would erase more than MAX_SUPERSEDE_TRIM_DAYS of
        already-elapsed history.
        """
        last = horse.placements.filter(
            end_date__isnull=False
        ).order_by('-end_date').select_related('location').first()
        if not last or last.end_date < arrival_date:
            return None
        if arrival_date <= last.start_date:
            raise ValidationError(
                f"{horse.name}'s previous stay at {last.location.name} only "
                f"started on {last.start_date}, so an arrival on {arrival_date} "
                f"would predate it. Edit that placement's dates instead."
            )

        # Only days that have already elapsed count as history being erased —
        # trimming a future-dated (planned) departure is always fine.
        today = timezone.localdate()
        erased_until = min(last.end_date, today)
        erased_days = (erased_until - arrival_date).days + 1
        if erased_days > MAX_SUPERSEDE_TRIM_DAYS:
            raise ValidationError(
                f"This arrival would rewrite {erased_days} days of "
                f"{horse.name}'s recorded stay at {last.location.name} "
                f"({last.start_date} – {last.end_date}), which may already be "
                f"invoiced. If the dates really are wrong, edit that "
                f"placement directly instead."
            )

        old_end = last.end_date
        last.end_date = arrival_date - timedelta(days=1)
        last.save()
        last.superseded_from = old_end

        # Usage-history repair for the old field: returning to the same field
        # means it never actually emptied, so the departure's auto-rest is
        # bogus; returning elsewhere means it emptied earlier than recorded.
        if destination is not None and last.location_id == destination.pk:
            LocationUsageService.undo_auto_rest(last.location)
        else:
            LocationUsageService.align_auto_rest_start(
                last.location, last.end_date + timedelta(days=1)
            )
        return last

    @staticmethod
    def reactivate(horse):
        """Bring a departed horse back onto the Current lists.

        Horse.is_active drives the Current/Departed split (lists, search
        dropdown) while the open placement drives the record-page buttons.
        Any operation that puts a horse back on site must set both, or the
        horse stays labelled Departed despite having a live placement.
        """
        if not horse.is_active:
            horse.is_active = True
            horse.save(update_fields=['is_active'])

    @staticmethod
    def sync_placement_owner(horse):
        """Point the open stay at the horse's primary owner.

        The Ownership card is the one place ownership is shown, so the
        stay that livery is billed against follows it: whenever the shares
        change, the open placement's owner becomes the primary contact (or
        the largest share). Returns the new owner when something changed,
        else None. Past stays are never touched: they were billed to
        whoever owned the horse at the time.
        """
        share = horse.ownership_shares.primary_first().first()
        if share is None:
            return None
        placement = horse.placements.filter(end_date__isnull=True).first()
        if placement is None or placement.owner_id == share.owner_id:
            return None
        placement.owner = share.owner
        placement.save(update_fields=['owner', 'updated_at'])
        return share.owner

    # ── A change of owners, from a date ─────────────────────────────

    @staticmethod
    def owner_arrangement(horse, *, saved_shares=False):
        """Who owns the horse and who pays for it: an ``OwnerArrangement``,
        to compare the owners before a save with the owners after it.

        ``shares`` is the ownership shares as they are saved. ``payers``
        is who pays the livery. Co-owners (two or more shares) pay by
        their shares. With one share or none, one owner pays everything:
        the owner of the open stay, because that is who the invoice run
        bills. ``saved_shares=True`` is for the arrangement after a save:
        the one share names the owner the stay is about to follow.
        """
        from decimal import Decimal

        shares = sorted(
            (share.owner_id, share.share_percentage, share.is_primary_contact)
            for share in OwnershipShare.objects.filter(horse=horse)
        )
        if len(shares) >= 2:
            return OwnerArrangement(shares, shares)
        stay_owner = (
            horse.placements.filter(end_date__isnull=True).values_list('owner_id', flat=True).first()
        )
        share_owner = shares[0][0] if shares else None
        payer = (share_owner or stay_owner) if saved_shares else (stay_owner or share_owner)
        return OwnerArrangement(shares, [(payer, Decimal('100.00'), True)] if payer else [])

    @staticmethod
    def last_invoiced_livery(horse):
        """``(last day, invoice number)`` of the horse's livery on a live
        invoice, or ``(None, '')``. The last day is the end of the invoice's
        period: livery has no "billed" mark for each day."""
        return PlacementService.last_invoiced_livery_of([horse.pk]).get(horse.pk, (None, ''))

    @staticmethod
    def last_invoiced_livery_of(horse_ids):
        """``last_invoiced_livery`` of many horses in one query:
        ``{horse id: (last day, invoice number)}``. A horse with no livery
        on a live invoice is not in it."""
        from invoicing.models import Invoice, InvoiceLineItem

        lines = (
            InvoiceLineItem.objects.filter(horse__in=horse_ids, line_type=InvoiceLineItem.LineType.LIVERY)
            .exclude(invoice__status=Invoice.Status.CANCELLED)
            .order_by('invoice__period_end', 'invoice__pk')
            .values_list('horse_id', 'invoice__period_end', 'invoice__invoice_number')
        )
        # The latest invoice is last, so it is the one that stays.
        return {horse_id: (day, number) for horse_id, day, number in lines}

    @staticmethod
    @transaction.atomic
    def change_owners(horse, before, from_date=None):
        """The horse's owners changed. Bill the days before ``from_date``
        to the owners as they were, and the days from it to the new owners.

        Call it in the transaction that saved the ownership shares.
        ``before`` is ``owner_arrangement(horse)`` from before that save.
        A save that leaves the same people paying the same shares changes
        no stay.

        Ownership shares have no dates. Before this, a change of owner
        pointed the whole open stay at the new owner, so the new owner was
        billed for every day not yet invoiced, also the days before they
        owned the horse; and new co-owners were billed for the old owner's
        stays (pre-launch review, money and records). Now:

        * a stay that has days on both sides of ``from_date`` becomes two
          stays, in the same place at the same rate;
        * each stay before ``from_date`` keeps the owners who pay for it
          (``PlacementPayer``): the shares as they were, or the stay's own
          owner for a horse that had one owner;
        * each charge dated before ``from_date`` keeps its payers too
          (``_keep_charge_payers``);
        * each stay from ``from_date`` is billed by the new shares, and
          belongs to the new primary owner.

        ``from_date`` cannot be in the future. It must be after the last
        day of the horse's livery that is on an invoice: who paid for
        invoiced days does not change here.

        Returns None when the shares say the same as before (the open stay
        still follows the primary owner, as ``sync_placement_owner``).
        Otherwise an ``OwnerChange``.
        """
        from .models import PlacementPayer

        after = PlacementService.owner_arrangement(horse, saved_shares=True)
        if after.payers == before.payers:
            PlacementService.sync_placement_owner(horse)
            return None
        today = timezone.localdate()
        from_date = from_date or today
        if from_date > today:
            raise ValidationError(
                "The owners can't change from a date in the future. Record the change on the day it happens."
            )
        placements = list(horse.placements.order_by('start_date', 'pk'))
        last_day, number = PlacementService.last_invoiced_livery(horse)
        if last_day is not None and from_date <= last_day:
            earliest = last_day + timedelta(days=1)
            raise ValidationError(
                f"Livery for {horse.name} is on an invoice up to {_long_date(last_day)} ({number}). "
                f"The owners can change from {_long_date(earliest)}. "
                "For an earlier date, cancel that invoice first."
            )

        share = horse.ownership_shares.primary_first().select_related('owner').first()
        new_owner = share.owner if share is not None else None

        change = OwnerChange(from_date=from_date)
        earlier = []
        for placement in placements:
            if placement.end_date is not None and placement.end_date < from_date:
                earlier.append(placement)
                continue
            owner = new_owner or placement.owner
            if placement.start_date < from_date:
                # Days on both sides of the date: two stays. The same
                # place and rate, so the field's history, the stable and
                # the turnout carry on (Placement.save).
                later = Placement(
                    horse=horse, owner=owner, location=placement.location, rate_type=placement.rate_type,
                    start_date=from_date, end_date=placement.end_date,
                    expected_departure=PlacementService.kept_departure(placement, from_date),
                    notes=placement.notes,
                )
                placement.end_date = from_date - timedelta(days=1)
                placement.save()
                later.full_clean()
                later.save()
                earlier.append(placement)
                change.split = True
                if later.end_date is None:
                    change.billed_to = owner
            elif placement.owner_id != owner.pk:
                placement.owner = owner
                placement.save(update_fields=['owner', 'updated_at'])
                if placement.end_date is None:
                    change.billed_to = owner

        # The stays before the date keep who pays for them.
        have = set(
            PlacementPayer.objects.filter(placement__in=earlier).values_list('placement_id', flat=True)
        )
        rows = []
        for placement in earlier:
            if placement.pk in have:
                continue    # frozen by an earlier change of owners
            if len(before.shares) >= 2:
                rows += [
                    PlacementPayer(
                        placement=placement, owner_id=owner_id,
                        share_percentage=percentage, is_primary_contact=primary,
                    )
                    for owner_id, percentage, primary in before.shares
                ]
            else:
                rows.append(PlacementPayer(
                    placement=placement, owner_id=placement.owner_id,
                    share_percentage=100, is_primary_contact=True,
                ))
        PlacementPayer.objects.bulk_create(rows)
        change.kept = len(earlier)
        change.charges_kept = PlacementService._keep_charge_payers(horse, before, from_date)
        return change

    @staticmethod
    @transaction.atomic
    def give_to_owner(horse, owner, from_date=None):
        """Make ``owner`` the only owner of the horse, with 100%, from a date.

        The bulk "Change Owner" (core/bulk_owners.py) calls this for each
        horse. The billing rules are those of ``change_owners``. Returns
        False when the horse was the owner's already and nothing changed.
        """
        # Locked before the read, as in the Owners pop-up.
        Horse.objects.select_for_update().filter(pk=horse.pk).first()
        before = PlacementService.owner_arrangement(horse)
        only_owner = [(row[0], row[1]) for row in before.shares] == [(owner.pk, 100)]
        if not only_owner:
            horse.ownership_shares.exclude(owner=owner).delete()
            share = horse.ownership_shares.filter(owner=owner).first() or OwnershipShare(horse=horse, owner=owner)
            share.share_percentage = 100
            share.is_primary_contact = True
            share.save()
        change = PlacementService.change_owners(horse, before, from_date)
        return change is not None or not only_owner

    @staticmethod
    def _charges_stay_with(horse, owner_was, from_date):
        """A horse with one owner changed owner with a move or an arrival
        (``_sync_single_owner_share`` gave ``owner_was``, or None when the
        owner is the same). The stays have their own owners already. The
        charges dated before ``from_date`` that are not yet invoiced stay
        with the owner as it was, as in ``change_owners``."""
        from decimal import Decimal

        if owner_was is None:
            return 0
        was = [(owner_was.pk, Decimal('100.00'), True)]
        return PlacementService._keep_charge_payers(horse, OwnerArrangement(was, was), from_date)

    @staticmethod
    def _keep_charge_payers(horse, before, from_date):
        """Charges dated before a change of owners keep who pays for them.

        A charge that is split by ownership (most are) is billed by the
        horse's shares on the day the invoice is made. Without this, a
        farrier visit from before the sale went on the new owner's
        invoice. Each such charge gets its payers (``billing.ChargePayer``):
        the shares as they were; or, for a horse that had one owner, that
        owner; or the charge's own owner when the horse had no shares. Those
        are who the invoice run billed before the change. Returns how many
        charges were kept.

        A charge that is on an invoice gets them too: a draft that is
        updated or deleted, or an invoice that is cancelled, frees it again.
        """
        from billing.models import ChargePayer, ExtraCharge

        # all_objects: a charge in Recently Deleted can be restored.
        charges = ExtraCharge.all_objects.filter(
            horse=horse, split_by_ownership=True,
            date__lt=from_date, payers__isnull=True,
        )
        rows = []
        count = 0
        for charge in charges:
            count += 1
            if len(before.shares) >= 2:
                rows += [
                    ChargePayer(
                        charge=charge, owner_id=owner_id,
                        share_percentage=percentage, is_primary_contact=primary,
                    )
                    for owner_id, percentage, primary in before.shares
                ]
            else:
                owner_id = before.shares[0][0] if before.shares else charge.owner_id
                rows.append(ChargePayer(
                    charge=charge, owner_id=owner_id, share_percentage=100, is_primary_contact=True,
                ))
        ChargePayer.objects.bulk_create(rows)
        return count

    @staticmethod
    def _sync_single_owner_share(horse, owner):
        """Point a singly-owned horse's ownership share at ``owner``.

        No-op for horses with fractional co-ownership (2+ shares), horses with
        no shares at all (billing falls back to the placement owner), or when
        the single share already matches.

        Returns the owner the share had before, or None if nothing changed.
        """
        shares = list(horse.ownership_shares.select_related('owner'))
        if len(shares) == 1 and shares[0].owner_id != owner.id:
            share = shares[0]
            before = share.owner
            share.owner = owner
            share.save()
            return before
        return None

    @staticmethod
    def _place(horse, *, owner, location, rate_type, arrival_date,
               expected_departure=None, notes=''):
        """Create the open placement for one arriving horse.

        Shared by single and bulk arrivals so a fix to one can't miss the
        other. Supersedes a conflicting recorded departure first; reactivation
        and field-usage bookkeeping happen in Placement.save's lifecycle
        hooks. Returns the placement with ``superseded_trim`` attached so
        views can surface any trim.
        """
        _refuse_future_date(arrival_date, 'An arrival')
        trimmed = PlacementService._supersede_recorded_departure(
            horse, arrival_date, destination=location
        )
        placement = Placement(
            horse=horse,
            owner=owner,
            location=location,
            rate_type=rate_type,
            start_date=arrival_date,
            expected_departure=expected_departure,
            notes=notes,
        )
        placement.full_clean()
        placement.save()
        # Same rule as move_horse: a singly-owned horse arriving under a
        # different owner (e.g. sold and returning) must have its ownership
        # share follow, or Horse.current_owner keeps pointing at the old
        # owner and every subsequent health/billing cost is invoiced to the
        # previous owner. Fractional co-ownership is never touched.
        owner_was = PlacementService._sync_single_owner_share(horse, owner)
        PlacementService._charges_stay_with(horse, owner_was, arrival_date)
        placement.superseded_trim = trimmed
        return placement

    @staticmethod
    @transaction.atomic
    def arrive_horse(horse, *, owner, location, rate_type, arrival_date,
                     expected_departure=None, notes=''):
        """Log a single horse arriving at a location.

        Returns the new placement.
        Raises ValidationError if the placement is invalid.
        """
        placement = PlacementService._place(
            horse, owner=owner, location=location, rate_type=rate_type,
            arrival_date=arrival_date, expected_departure=expected_departure,
            notes=notes,
        )
        _tell('arrived', [horse], location, arrival_date)
        return placement

    @staticmethod
    @transaction.atomic
    def depart_horse(horse, departure_date, reason='', departed_to=''):
        """Log a single horse departing.

        ``reason`` (a ``Placement.DepartureReason``) and ``departed_to`` are
        optional and kept on the stay. A blank value keeps what the stay
        has, so logging a scheduled departure on the day does not clear
        the reason given when it was scheduled.

        A departure dated today or earlier closes the placement and
        deactivates the horse. A future date is a *scheduled* departure:
        closing the placement early would make the horse vanish from every
        current view (its field, the active list, capacity counts) while it
        is still standing on the yard — so the date is recorded as
        expected_departure instead and the placement stays open. The horse
        shows in Upcoming Departures, and the departure is logged for real
        on the day.

        Returns the placement; callers can tell a scheduled departure by
        end_date still being None. Raises ValidationError if invalid.
        """
        current_placement = horse.current_placement
        if not current_placement:
            raise ValidationError(f"{horse.name} has no active placement.")

        if departure_date < current_placement.start_date:
            raise ValidationError(
                f"Departure date cannot be before arrival ({current_placement.start_date})."
            )

        if reason:
            current_placement.departure_reason = reason
        if departed_to:
            current_placement.departed_to = departed_to[:200]

        if departure_date > timezone.localdate():
            current_placement.expected_departure = departure_date
            current_placement.save()
            return current_placement

        # Closing the placement rests the field if it empties — that lives
        # in Placement.save's lifecycle hook.
        current_placement.end_date = departure_date
        current_placement.save()

        horse.is_active = False
        horse.save(update_fields=['is_active'])

        _tell('departed', [horse], current_placement.location, departure_date)
        return current_placement

    @staticmethod
    @transaction.atomic
    def confirm_departure(horse):
        """Mark a horse as departed (deactivate). Used for pending departures.

        A horse with an open placement is still on the yard — it is not a
        pending departure, and silently closing its live placement here would
        depart a horse that never left (a stale dashboard or a race with Log
        Arrival can submit one). Refuse instead: the caller should use
        depart_horse with a real date. Returns True if the horse was
        deactivated, False if it was skipped.
        """
        if horse.placements.filter(end_date__isnull=True).exists():
            return False
        horse.is_active = False
        horse.save(update_fields=['is_active'])
        return True

    @staticmethod
    @transaction.atomic
    def cancel_departure(horse):
        """Undo a departure.

        A stranded horse (flagged departed while its placement is still open)
        just needs the flag cleared — never re-open an older placement on top
        of the current one. Otherwise the most recent ended placement is
        re-opened. Returns the open placement, or None if the horse has no
        placement history.
        """
        open_placement = horse.placements.filter(end_date__isnull=True).first()
        if open_placement:
            PlacementService.reactivate(horse)
            return open_placement
        placement = horse.placements.filter(
            end_date__isnull=False
        ).order_by('-end_date').first()
        if placement:
            # Re-opening reactivates the horse and undoes the departure's
            # auto-rest via Placement.save's lifecycle hook.
            placement.end_date = None
            if not placement.expected_departure:
                # The horse did not leave, so it has no reason for leaving.
                # Without this the next departure, with no reason given,
                # took the old one. A departure that is still planned
                # keeps the reason given with the plan.
                placement.departure_reason = placement.departed_to = ''
            placement.save()
            return placement
        return None

    @staticmethod
    @transaction.atomic
    def confirm_departures_bulk(horse_ids):
        """Confirm multiple horses as departed in one action.

        Horses that still have an open placement are skipped (see
        confirm_departure). Returns the count of horses actually deactivated.
        """
        horses = list(Horse.objects.filter(pk__in=horse_ids, is_active=True))
        confirmed = 0
        for horse in horses:
            if PlacementService.confirm_departure(horse):
                confirmed += 1
        return confirmed

    @staticmethod
    @transaction.atomic
    def bulk_arrive(horses, *, owner, location, rate_type, arrival_date,
                    expected_departure=None, notes=''):
        """Log multiple horses arriving at a location.

        Returns (created_count, errors) tuple.
        """
        created = 0
        errors = []
        arrived = []
        for horse in horses:
            try:
                # Per-horse savepoint so a rejected arrival doesn't leave the
                # superseded-departure trim behind for that horse. _place is
                # the same path as single arrivals.
                with transaction.atomic():
                    PlacementService._place(
                        horse, owner=owner, location=location,
                        rate_type=rate_type, arrival_date=arrival_date,
                        expected_departure=expected_departure, notes=notes,
                    )
                created += 1
                arrived.append(horse)
            except ValidationError as e:
                # e.messages, not str(e): that printed "['...']".
                errors.append(f"{horse.name}: {' '.join(e.messages)}")
            except IntegrityError:
                # Another request placed the same horse a moment ago: the
                # overlap check took no lock, and the one-open-stay rule
                # stopped the second insert (a 500 on Log Arrival).
                errors.append(f"{horse.name}: already arrived somewhere else just now.")
        if arrived:
            _tell('arrived', arrived, location, arrival_date)
        return created, errors

    @staticmethod
    @transaction.atomic
    def bulk_depart(horse_ids, location, departure_date, notes=''):
        """Log departure of selected horses from a location.

        Same rules as depart_horse: a date today or earlier closes the
        placement and deactivates the horse; a *future* date is recorded as
        expected_departure and the placement stays open. Closing it early
        used to make the horses vanish from the field, capacity counts and
        the Current tab (and auto-rest the field) while they were still
        standing in it.

        Returns (departed, errors, scheduled).
        """
        departed = 0
        scheduled = 0
        depart_errors = []
        gone = []
        today = timezone.localdate()
        placements = Placement.objects.filter(
            horse_id__in=horse_ids,
            location=location,
            end_date__isnull=True,
        ).select_related('horse')

        for placement in placements:
            if departure_date < placement.start_date:
                depart_errors.append(
                    f"{placement.horse.name}: departure date cannot be before "
                    f"arrival ({placement.start_date})."
                )
                continue
            if departure_date > today:
                placement.expected_departure = departure_date
                placement.save()
                scheduled += 1
                continue
            placement.end_date = departure_date
            if notes:
                placement.notes = (
                    (placement.notes or '') + f"\nDeparted: {notes}"
                    if placement.notes else notes
                )
            placement.save()  # save hook rests the field once it empties
            placement.horse.is_active = False
            placement.horse.save(update_fields=['is_active'])
            departed += 1
            gone.append(placement.horse)

        if gone:
            _tell('departed', gone, location, departure_date)
        return departed, depart_errors, scheduled


class LocationUsageService:
    """Service for recording field (Location) usage history over time.

    Maintains a chain of LocationUsagePeriod rows — one open period per
    location — and keeps Location.usage in sync. Usage changes are driven both
    manually (staff log a change, optionally backdated) and automatically
    (horses arriving onto an empty field, or a field emptying out).
    """

    @staticmethod
    @transaction.atomic
    def set_usage(location, *, usage, change_date,
                  source=LocationUsagePeriod.Source.MANUAL, notes=''):
        """Change a location's usage as of change_date.

        Closes the current open period (end_date = change_date - 1 day),
        opens a new one, and keeps Location.usage in sync. The single writer
        of usage history.

        Returns the new LocationUsagePeriod, or None if usage is unchanged.
        Raises ValidationError if change_date is not after the current start.
        """
        if source == LocationUsagePeriod.Source.MANUAL and change_date > timezone.localdate():
            # Location.usage changes at once, so a future date showed the
            # field as hay while horses were still on it, and blocked the
            # automatic rest when they left.
            raise ValidationError("A usage change can't be dated in the future.")
        if location.is_barn:
            # A barn is not ground: it is never rested, cut for hay or
            # ploughed, so there is nothing to record a change of.
            raise ValidationError("A barn has no usage to change.")
        current = location.usage_periods.filter(end_date__isnull=True).first()

        # No-op: already in this usage state.
        if current and current.usage == usage:
            return None

        if current and change_date <= current.start_date:
            raise ValidationError(
                f"Change date must be after the current usage period start "
                f"({current.start_date})."
            )

        if current:
            current.end_date = change_date - timedelta(days=1)
            current.save()

        new_period = LocationUsagePeriod(
            location=location,
            usage=usage,
            start_date=change_date,
            source=source,
            notes=notes,
        )
        new_period.full_clean()
        new_period.save()

        # Write through a queryset: the caller's instance may hold a stale
        # usage value (placement FKs cache their own Location objects), and
        # comparing against it can wrongly skip the DB update.
        Location.objects.filter(pk=location.pk).update(usage=usage)
        location.usage = usage

        return new_period

    @staticmethod
    def _has_residents(location, exclude_horse_ids=None):
        """True if a horse lives here: an open placement."""
        qs = Placement.objects.filter(location=location, end_date__isnull=True)
        if exclude_horse_ids:
            qs = qs.exclude(horse_id__in=exclude_horse_ids)
        return qs.exists()

    @staticmethod
    def _has_turnouts(location, exclude_horse_ids=None):
        """True if a stabled horse goes out here by day: an open turnout."""
        from .models import Turnout
        qs = Turnout.objects.filter(location=location, end_date__isnull=True)
        if exclude_horse_ids:
            qs = qs.exclude(horse_id__in=exclude_horse_ids)
        return qs.exists()

    @staticmethod
    def _is_empty(location, exclude_horse_ids=None):
        """True if no horse uses the location: nobody lives on it and
        nobody is turned out on it. Ground that stabled horses graze by
        day is not resting."""
        return not (
            LocationUsageService._has_residents(location, exclude_horse_ids)
            or LocationUsageService._has_turnouts(location, exclude_horse_ids)
        )

    @staticmethod
    def _open_auto(location, usage):
        """True if the location's open usage period is an automatic ``usage``."""
        current = location.usage_periods.filter(end_date__isnull=True).first()
        return bool(
            current and current.usage == usage
            and current.source == LocationUsagePeriod.Source.AUTO
        )

    @staticmethod
    def _set_usage_auto(location, usage, change_date):
        """Best-effort automatic usage transition.

        Never breaks the calling placement operation — if the change can't be
        recorded cleanly (e.g. backdated before the current period start), the
        history is simply skipped.

        A barn is skipped outright. Every automatic transition (horses
        arriving, the last one leaving) comes through here, so this is
        what keeps an empty barn from being marked "rested".
        """
        if location.is_barn:
            return
        try:
            LocationUsageService.set_usage(
                location,
                usage=usage,
                change_date=change_date,
                source=LocationUsagePeriod.Source.AUTO,
            )
        except ValidationError:
            pass

    @staticmethod
    def horses_arrived(location, arrival_date, *, was_empty):
        """Auto-mark a field as holding horses when horses arrive onto it.

        Only fires when the field was previously empty, so manual states such
        as 'mixed' or 'hay' on an occupied field are preserved — or when it
        was carrying only day turnout: once a horse lives on it, it is
        "horses" again. (Only an automatic "turnout" gives way; one set by
        hand stays.)
        """
        if was_empty or LocationUsageService._open_auto(location, Location.Usage.TURNOUT):
            LocationUsageService._set_usage_auto(
                location, Location.Usage.HORSES, arrival_date
            )

    @staticmethod
    def clear_auto_rest_from(location, occupied_from):
        """Remove an automatic rest period contradicted by an occupancy.

        A field occupied from ``occupied_from`` cannot have an automatic rest
        period starting on or after that date — such a period is left over
        from a departure that a new arrival has just superseded (or from the
        close half of a same-field move). Manual usage states are never
        touched.
        """
        if location.is_barn:
            return
        current = location.usage_periods.filter(end_date__isnull=True).first()
        if (
            current
            and current.usage == Location.Usage.RESTED
            and current.source == LocationUsagePeriod.Source.AUTO
            and current.start_date >= occupied_from
        ):
            LocationUsageService.undo_auto_rest(location)

    @staticmethod
    @transaction.atomic
    def align_auto_rest_start(location, empty_from):
        """Move an automatic rest period's start back to ``empty_from``.

        Used when a superseded departure reveals the field actually emptied
        earlier than recorded. Only touches an open AUTO rest period, and
        only to backdate it; the preceding period's end moves with it.
        """
        if location.is_barn:
            return
        current = location.usage_periods.filter(end_date__isnull=True).first()
        if (
            not current
            or current.usage != Location.Usage.RESTED
            or current.source != LocationUsagePeriod.Source.AUTO
            or current.start_date <= empty_from
        ):
            return
        previous = location.usage_periods.filter(
            end_date=current.start_date - timedelta(days=1)
        ).order_by('-start_date').first()
        if previous:
            if empty_from <= previous.start_date:
                # Backdating this far would invert the previous period —
                # leave the history alone rather than corrupt it.
                return
            previous.end_date = empty_from - timedelta(days=1)
            previous.save()
        current.start_date = empty_from
        current.save()

    @staticmethod
    def emptied_earlier(location):
        """The end of a past stay or turnout here was corrected to an
        earlier day: an automatic rest starts the day after the last horse
        left, whichever horse that was."""
        from .models import Turnout

        if not LocationUsageService._is_empty(location):
            return
        ends = [
            rows.filter(location=location).aggregate(last=Max('end_date'))['last']
            for rows in (Placement.objects, Turnout.objects)
        ]
        last = max((day for day in ends if day), default=None)
        if last is not None:
            LocationUsageService.align_auto_rest_start(location, last + timedelta(days=1))

    @staticmethod
    @transaction.atomic
    def undo_auto_rest(location):
        """Remove an automatic 'rested' period created by a departure that is
        being undone, re-opening the usage period it had closed.

        No-op unless the current open period is an AUTO rest — manual usage
        changes are never touched.
        """
        if location.is_barn:
            return
        current = location.usage_periods.filter(end_date__isnull=True).first()
        if (
            not current
            or current.usage != Location.Usage.RESTED
            or current.source != LocationUsagePeriod.Source.AUTO
        ):
            return
        previous = location.usage_periods.filter(
            end_date=current.start_date - timedelta(days=1)
        ).order_by('-start_date').first()
        current.delete()
        if previous:
            previous.end_date = None
            previous.save()
            restored_usage = previous.usage
        else:
            # The rest period had no predecessor to re-open (history that
            # predates usage tracking). Open a replacement rather than
            # leave the location with no open period — the usage tab
            # otherwise shows a gap from here on.
            restored_usage = Location.Usage.HORSES
            LocationUsagePeriod.objects.create(
                location=location,
                usage=restored_usage,
                start_date=current.start_date,
                source=LocationUsagePeriod.Source.AUTO,
            )
        # Queryset write — see set_usage: instance state can be stale.
        Location.objects.filter(pk=location.pk).update(usage=restored_usage)
        location.usage = restored_usage

    @staticmethod
    @transaction.atomic
    def undo_arrival(location, start_date):
        """A stay that started on ``start_date`` was removed or moved away.

        If it put horses on an empty field (an AUTO "horses" period from
        that date) and the field is empty again, take that period out and
        reopen the one it closed, as if the arrival never happened. Before,
        the field got a new rest period from tomorrow: false "horses"
        history and a rest count back to 0. Otherwise rest the field from
        today as before.
        """
        if location.is_barn or not LocationUsageService._is_empty(location):
            return
        current = location.usage_periods.filter(end_date__isnull=True).first()
        if not (
            current
            and current.usage == Location.Usage.HORSES
            and current.source == LocationUsagePeriod.Source.AUTO
            and current.start_date >= start_date
        ):
            LocationUsageService.rest_if_empty(location, timezone.localdate())
            return
        previous = location.usage_periods.filter(
            end_date=current.start_date - timedelta(days=1)
        ).order_by('-start_date').first()
        current.delete()
        if previous:
            previous.end_date = None
            previous.save()
            restored = previous.usage
        else:
            restored = Location.Usage.RESTED
            LocationUsagePeriod.objects.create(
                location=location, usage=restored,
                start_date=current.start_date, source=LocationUsagePeriod.Source.AUTO,
            )
        Location.objects.filter(pk=location.pk).update(usage=restored)
        location.usage = restored

    @staticmethod
    def rest_if_empty(location, last_occupied_date):
        """Auto-mark a field as rested once the last horse has left.

        The field is empty from the day after the final occupied day, so the
        rest period starts then.

        If the last *resident* has left but stabled horses still go out on
        it by day, it is not resting: an automatic "horses" becomes
        "turnout" instead. A usage set by hand is left alone.
        """
        if LocationUsageService._is_empty(location):
            LocationUsageService._set_usage_auto(
                location, Location.Usage.RESTED,
                last_occupied_date + timedelta(days=1),
            )
        elif (
            not LocationUsageService._has_residents(location)
            and LocationUsageService._open_auto(location, Location.Usage.HORSES)
        ):
            LocationUsageService._set_usage_auto(
                location, Location.Usage.TURNOUT,
                last_occupied_date + timedelta(days=1),
            )
