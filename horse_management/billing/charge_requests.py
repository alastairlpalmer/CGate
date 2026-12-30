"""Charge requests: the rules (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase C1).

Three kinds of person, by their access:

* **Full on Charges** types a cost, and the charge goes in (as before).
* **Request charges** (and not Full on Charges) types a cost, or picks a
  service from the price list, and a **request** goes in. A person with
  Full on Charges approves or refuses it (phase C2: ``approve``, ``refuse``).
* **Neither** gets no cost field on a health record (as before).

A request is a separate record, not a status on a charge, so invoicing
never sees it. The health record that a request is for keeps a cost of 0
while the request waits: a later save of the record, by anyone, finds no
cost and so makes no charge.
"""

from __future__ import annotations

from decimal import Decimal

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone

from core.permissions import LEVEL_FULL, has_feature_access

from .models import ChargeRequest, ExtraCharge

ZERO = Decimal('0.00')

# A request that waits longer than this many days is marked on the To
# approve tab, the Dashboard and Notifications (C2).
OLD_DAYS = 7


def can_bill(user):
    """The person puts charges in directly."""
    return has_feature_access(user, 'charges', LEVEL_FULL)


def can_request(user):
    """The person puts in requests: "Request charges", and not Full on Charges."""
    return not can_bill(user) and has_feature_access(user, 'charge_requests', LEVEL_FULL)


def may_request_cost(record):
    """True when a cost on this health record can be requested.

    A new record can. A saved one can only while it has no cost and no
    charge. A charge that someone deleted on purpose (in Recently
    Deleted) still counts, so a request cannot bring a disputed fee back.
    """
    if record is None or record.pk is None:
        return True
    return not record.cost and record.extra_charge_id is None


def waiting_for(record):
    """The request that waits for this record, or None."""
    if record is None or record.pk is None:
        return None
    return ChargeRequest.objects.filter(
        record_type=ContentType.objects.get_for_model(record),
        record_id=record.pk,
        status=ChargeRequest.Status.WAITING,
    ).first()


def request_for_record(record, amount, user, details, service_item=None):
    """Put in, change or withdraw the request for a cost on a health record.

    ``details`` is the charge's charge type, provider, description and date,
    as ``health.views._charge_details`` gives them, so the request reads as
    the charge will. Returns 'requested', 'updated', 'withdrawn', 'no_owner'
    or None (nothing to do).
    """
    amount = amount or ZERO
    with transaction.atomic():
        waiting = ChargeRequest.objects.select_for_update().filter(
            record_type=ContentType.objects.get_for_model(record),
            record_id=record.pk,
            status=ChargeRequest.Status.WAITING,
        ).first()
        if amount <= 0:
            if waiting is None:
                return None
            waiting.delete()
            return 'withdrawn'
        owner = record.horse.current_owner
        if owner is None:
            # Nobody to bill: say so now, as a cost on the record does.
            if waiting is not None:
                waiting.delete()
            return 'no_owner'
        fields = {
            'horse': record.horse,
            'owner': owner,
            'charge_type': details['charge_type'],
            'service_provider': details.get('service_provider'),
            'description': details['description'],
            'date': details['date'],
            'amount': amount,
            'service_item': service_item,
            'list_price': service_item.price if service_item is not None else None,
        }
        if waiting is None:
            ChargeRequest.objects.create(record=record, requested_by=user, **fields)
            return 'requested'
        changed = [name for name, value in fields.items() if getattr(waiting, name) != value]
        if not changed:
            return None
        for name in changed:
            setattr(waiting, name, fields[name])
        waiting.save(update_fields=changed)
        return 'updated'


def mine(user):
    """The person's own requests, newest first."""
    return (
        ChargeRequest.objects.filter(requested_by=user)
        .select_related('horse', 'decided_by', 'charge')
    )


def waiting():
    """Every request that waits for the Office, oldest first."""
    return (
        ChargeRequest.objects.filter(status=ChargeRequest.Status.WAITING)
        .select_related('horse', 'owner', 'requested_by', 'service_item', 'feed_out', 'record_type')
        .order_by('requested_at', 'pk')
    )


def _record_of(req):
    """The health record a request is for: the record, None (no record),
    or False (the record was deleted while the request waited)."""
    if req.record_type_id is None:
        return None
    model = req.record_type.model_class()
    record = model._default_manager.filter(pk=req.record_id).first() if model else None
    return record if record is not None else False


def approve(pk, user, amount=None, owner=None):
    """Approve a waiting request: make its charge.

    ``amount`` and ``owner`` are the approver's changes (None keeps the
    request's). Returns ``(status, request)``. ``status`` is one of:

    * 'approved': the charge is made.
    * 'decided': someone decided the request first; nothing changes.
    * 'no_owner': nobody to bill; the request still waits.
    * 'record_gone': its health record was deleted; the request still waits.
    * 'record_billed': its record has a cost already (someone typed one);
      the request is closed, linked to that record's charge.

    A request for a health record sets the record's cost and bills it with
    ``sync_record_charge``, the one rule that turns a record into a charge.
    """
    try:
        return _approve(pk, user, amount, owner)
    except _NobodyToBill:
        return 'no_owner', ChargeRequest.objects.filter(pk=pk).first()


class _NobodyToBill(Exception):
    """Raised inside the approval to undo all of it."""


def _approve(pk, user, amount, owner):
    from health.views import sync_record_charge

    with transaction.atomic():
        req = ChargeRequest.objects.select_for_update().filter(pk=pk).first()
        if req is None or req.status != ChargeRequest.Status.WAITING:
            return 'decided', req
        amount = amount if amount is not None else req.amount
        usual_owner = req.owner or req.horse.current_owner
        owner = owner or usual_owner
        # Another owner than the request's: that owner pays all of it, as
        # "Bill To" does on the Charges form with the split box cleared.
        split = owner is None or usual_owner is None or owner.pk == usual_owner.pk
        record = _record_of(req)
        if record is False:
            return 'record_gone', req
        if owner is None:
            return 'no_owner', req
        if record is not None:
            type(record)._default_manager.select_for_update().filter(pk=record.pk).first()
            record.refresh_from_db()
            if record.cost or record.extra_charge_id is not None:
                _decide(req, user, ChargeRequest.Status.APPROVED, charge=record.extra_charge)
                return 'record_billed', req
            # Mark it first: the sync below closes any request that still
            # waits for the record (close_for_record).
            _decide(req, user, ChargeRequest.Status.APPROVED)
            record.cost = amount
            record.save(update_fields=['cost'])
            if sync_record_charge(record) != 'created':
                # The horse has no current owner: undo the cost and the decision.
                raise _NobodyToBill
            charge = record.extra_charge
            if charge.owner_id != owner.pk or not split:
                charge.owner = owner
                charge.split_by_ownership = split
                charge.save(update_fields=['owner', 'split_by_ownership'])
        else:
            charge = ExtraCharge.objects.create(
                horse=req.horse,
                owner=owner,
                charge_type=req.charge_type,
                date=req.date,
                description=req.description,
                amount=amount,
                service_provider=req.service_provider,
                receipt_image=req.receipt_image.name or None,
                notes=req.notes,
                feed_out=req.feed_out,
                split_by_ownership=split,
            )
        _decide(req, user, ChargeRequest.Status.APPROVED, charge=charge)
        return 'approved', req


# The yard cost category for a cost the yard pays, by charge type.
YARD_COST_CATEGORY = {
    'vet': 'professional', 'farrier': 'professional', 'vaccination': 'professional',
    'dentist': 'professional', 'physio': 'professional', 'training': 'professional',
    'feed': 'feed', 'medication': 'supplements', 'transport': 'fuel',
    'equipment': 'equipment', 'other': 'other',
}


def absorb(pk, user, amount=None, note='', yard_cost=False):
    """Approve a waiting request, and the yard pays: no charge to the owner.

    With ``yard_cost`` the amount goes into the yard's costs (the yard paid
    someone for it, for example the vet). Never for a feed share: its
    feed-out is a yard cost already. A health record keeps its cost of 0.
    Returns ``(status, request)``: 'absorbed' or 'decided'.
    """
    from .models import YardCost

    with transaction.atomic():
        req = ChargeRequest.objects.select_for_update().filter(pk=pk).first()
        if req is None or req.status != ChargeRequest.Status.WAITING:
            return 'decided', req
        amount = amount if amount is not None else req.amount
        if yard_cost and req.feed_out_id is None:
            req.yard_cost = YardCost.objects.create(
                category=YARD_COST_CATEGORY.get(req.charge_type, 'other'),
                date=req.date,
                supplier=req.service_provider.name if req.service_provider_id else '',
                description=f"{req.description} ({req.horse.name}): the yard pays",
                amount=amount,
            )
        req.reason = note
        _decide(req, user, ChargeRequest.Status.ABSORBED)
        if req.yard_cost_id:
            req.save(update_fields=['yard_cost'])
        return 'absorbed', req


def refuse(pk, user, reason):
    """Refuse a waiting request, with the reason the requester sees.

    Returns ``(status, request)``: 'refused' or 'decided' (someone decided
    it first). A health record keeps its cost of 0.
    """
    with transaction.atomic():
        req = ChargeRequest.objects.select_for_update().filter(pk=pk).first()
        if req is None or req.status != ChargeRequest.Status.WAITING:
            return 'decided', req
        req.reason = reason
        _decide(req, user, ChargeRequest.Status.REFUSED)
        return 'refused', req


def close_for_record(record, charge):
    """A charge was made for a record directly: close its waiting request.

    The Office typed a cost on a record that a request waits for. The
    request is then approved, linked to that charge, so it cannot bill the
    record a second time. Called by ``sync_record_charge``.
    """
    from core.audit import request_user

    if record is None or record.pk is None:
        return 0
    return ChargeRequest.objects.filter(
        record_type=ContentType.objects.get_for_model(record),
        record_id=record.pk,
        status=ChargeRequest.Status.WAITING,
    ).update(
        status=ChargeRequest.Status.APPROVED,
        decided_by=request_user(),
        decided_at=timezone.now(),
        charge=charge,
    )


def follow_horse(record):
    """The record went to another horse: its waiting request goes with it.

    The request keeps who would pay. With the owner of the first horse on
    it, an approval named that owner on a charge for a horse that is not
    theirs. A horse with no current owner names nobody: the request waits.
    Called by ``sync_record_charge``.
    """
    if record is None or record.pk is None:
        return
    with transaction.atomic():
        req = ChargeRequest.objects.select_for_update().filter(
            record_type=ContentType.objects.get_for_model(record),
            record_id=record.pk,
            status=ChargeRequest.Status.WAITING,
        ).exclude(horse_id=record.horse_id).first()
        if req is not None:
            req.horse = record.horse
            req.owner = record.horse.current_owner
            req.save(update_fields=['horse', 'owner'])


def _decide(req, user, status, charge=None):
    req.status = status
    req.decided_by = user
    req.decided_at = timezone.now()
    fields = ['status', 'decided_by', 'decided_at', 'reason']
    if charge is not None:
        req.charge = charge
        fields.append('charge')
    req.save(update_fields=fields)


def waiting_by_month():
    """``[(first day of month, count, total), ...]`` of the waiting
    requests, oldest month first: the invoice run says what still waits."""
    from django.db.models import Count, Sum
    from django.db.models.functions import TruncMonth

    rows = (
        ChargeRequest.objects.filter(status=ChargeRequest.Status.WAITING)
        .annotate(month=TruncMonth('date')).values('month')
        .annotate(n=Count('pk'), total=Sum('amount')).order_by('month')
    )
    return [(row['month'], row['n'], row['total']) for row in rows]


def waiting_in_month(year, month):
    """How many requests dated in this month still wait."""
    return ChargeRequest.objects.filter(
        status=ChargeRequest.Status.WAITING, date__year=year, date__month=month,
    ).count()
