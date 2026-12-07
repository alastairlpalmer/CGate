"""Charge requests: the rules (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase C1).

Three kinds of person, by their access:

* **Full on Charges** types a cost, and the charge goes in (as before).
* **Request charges** (and not Full on Charges) types a cost, or picks a
  service from the price list, and a **request** goes in. A person with
  Full on Charges approves or refuses it (phase C2).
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

from core.permissions import LEVEL_FULL, has_feature_access

from .models import ChargeRequest

ZERO = Decimal('0.00')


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
        .select_related('horse', 'decided_by')
    )
