"""Close a draft with nothing owed.

A yard that starts with EquiTab has drafts for days that it billed somewhere
else, for example straight in Xero. Deleting or cancelling one frees its
charges and its days, and the next invoice bills them again. Recording a
payment shows money that the client did not pay. A closed draft is neither:

* nothing is owed, nothing is sent, and no payment is recorded;
* its charges and livery days count as billed;
* it is in no total: not invoiced, not outstanding, not paid.

``reopen`` makes it a draft again.
"""

from django.db import transaction
from django.utils import timezone

from . import credit as client_credit
from .models import Invoice

CLOSE_NOTE = 'Already billed outside EquiTab'


def why_not(invoice) -> str:
    """Why ``invoice`` cannot be closed, or ''."""
    from xero_integration.models import XeroInvoiceSync

    if invoice.status == Invoice.Status.CLOSED:
        return 'It is closed already.'
    if invoice.status != Invoice.Status.DRAFT:
        return 'It is not a draft.'
    if invoice.is_send_queued:
        return 'It is being emailed now.'
    if XeroInvoiceSync.objects.filter(invoice=invoice, sync_status__in=XeroInvoiceSync.IN_XERO).exists():
        return 'It is in Xero. Delete it in Xero first.'
    return ''


@transaction.atomic
def close(invoice, note='') -> str:
    """Close one draft. Returns why not, or '' when it is closed. Client
    credit on it goes back to the client."""
    # The owner first, then the invoice: the order that credit.py locks in.
    client_credit._lock(invoice.owner_id)
    locked = Invoice.objects.select_for_update().get(pk=invoice.pk)
    problem = why_not(locked)
    if problem:
        return problem
    client_credit.release_from(locked)
    locked.status = Invoice.Status.CLOSED
    locked.closed_at = timezone.now()
    locked.closed_note = (note or '').strip()[:200]
    locked.send_error = ''
    locked.save(update_fields=['status', 'closed_at', 'closed_note', 'send_error'])
    return ''


@transaction.atomic
def reopen(invoice) -> bool:
    """Make a closed invoice a draft again."""
    locked = Invoice.objects.select_for_update().get(pk=invoice.pk)
    if locked.status != Invoice.Status.CLOSED:
        return False
    locked.status = Invoice.Status.DRAFT
    locked.closed_at, locked.closed_note = None, ''
    locked.save(update_fields=['status', 'closed_at', 'closed_note'])
    return True
