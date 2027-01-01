"""Which business an invoice is from (core.BillingBusiness).

A yard can invoice through more than one business, each with its own Xero
account. An owner has a usual one (``Owner.business``) and each new invoice
takes it. Staff can move an invoice to another business: on the edit form
of a draft, or with the "Push to Xero" menu.

* A draft becomes the other business's own: its number, VAT, name and bank
  details change.
* An invoice that the owner already has goes to the other business's Xero,
  but what is printed on it, and its number, stay as they were.

``None`` is the yard's main business everywhere (BusinessSettings).
"""

from __future__ import annotations

import re

from django.db import transaction
from django.db.models import F

from core.models import BillingBusiness, BusinessSettings, Owner

from . import credit as client_credit
from .models import Invoice, Payment

MAIN = 'main'


class BusinessChangeRefused(Exception):
    """The invoice cannot move. The message says why, for staff."""


def others() -> list[BillingBusiness]:
    return list(BillingBusiness.objects.all())


def from_choice(value):
    """The business of a form value ("main" or an id). Raises
    BillingBusiness.DoesNotExist."""
    if value == MAIN:
        return None
    if not str(value).isdigit():
        raise BillingBusiness.DoesNotExist
    return BillingBusiness.objects.get(pk=value)


def name_of(business) -> str:
    return (business or BusinessSettings.get_settings()).business_name


def why_not(invoice) -> str:
    """Why ``invoice`` cannot move to another business, or ''."""
    from xero_integration.models import XeroInvoiceSync

    number = invoice.invoice_number
    if invoice.status in Invoice.NOT_OWED:
        return f'{number} is {invoice.get_status_display().lower()}.'
    if invoice.status == Invoice.Status.DRAFT and invoice.is_send_queued:
        return f'{number} is being emailed right now. Try again when it is sent.'
    if XeroInvoiceSync.objects.filter(invoice=invoice, sync_status__in=XeroInvoiceSync.IN_XERO).exists():
        return f'{number} is already in Xero.'
    if invoice.status != Invoice.Status.DRAFT:
        use = invoice.payments.filter(credit__isnull=False).select_related('credit__business').first()
        if use:
            return f'{number} uses client credit from {name_of(use.credit.business)}. Void the credit on the invoice first.'
        if invoice.payments.filter(method=Payment.Method.ONLINE).exists():
            return f'{number} has an online payment to {name_of(invoice.business)}.'
    return ''


@transaction.atomic
def change_business(invoice, business, reload=True) -> None:
    """Move ``invoice`` to ``business`` (None: the main one).

    ``reload=False``: ``invoice`` holds changes that are not saved yet (a
    form). Only what moved is copied to it.
    """
    from xero_integration.models import XeroInvoiceSync

    if invoice.business == business:
        return
    Owner.objects.select_for_update().get(pk=invoice.owner_id)
    locked = Invoice.objects.select_for_update().get(pk=invoice.pk)
    problem = why_not(locked)
    if problem:
        raise BusinessChangeRefused(problem)
    if locked.status == Invoice.Status.DRAFT:
        client_credit.release_from(locked, stays=True)
        locked.business = business
        locked.invoice_number = _number_for(locked, business)
        locked.vat_rate = locked.issuing_business.vat_rate
        locked.checked_at = None
        locked.save(update_fields=['business', 'invoice_number', 'vat_rate', 'checked_at'])
        locked.recalculate_totals()
        client_credit.use_on(locked, automatic=True)
    else:
        # Issued before invoices kept their printed details: keep them now.
        locked.issuer = locked.issuer or locked.issue_snapshot()
        locked.business = business
        locked.save(update_fields=['business', 'issuer'])
    # A new key: a push to the other account must not replay an old answer.
    XeroInvoiceSync.objects.filter(invoice=locked).update(
        sync_status=XeroInvoiceSync.SyncStatus.NOT_PUSHED, error_message='', push_round=F('push_round') + 1,
    )
    if reload:
        invoice.refresh_from_db()
        return
    for name in ('business', 'invoice_number', 'vat_rate', 'subtotal', 'vat_amount', 'total', 'issuer', 'checked_at'):
        setattr(invoice, name, getattr(locked, name))


def _number_for(invoice, business) -> str:
    """The next number of ``business``, or the number this draft had there
    before, so that a change of mind leaves no second gap."""
    issuer = business or BusinessSettings.get_settings()
    series = re.compile(rf'{re.escape(issuer.invoice_prefix)}\d+')
    for number in invoice.history.order_by('-history_date').values_list('invoice_number', flat=True):
        if series.fullmatch(number) and not Invoice.objects.filter(invoice_number=number).exists():
            return number
    return issuer.get_next_invoice_number()
