"""
Celery tasks for automated invoicing.
"""

import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task
def generate_monthly_draft_invoices():
    """Generate draft invoices for the month that has just ended.

    Scheduled for the 1st of each month via Celery Beat. Uses the same
    duplicate-safe generation as the "Generate Monthly" button, so a manual
    run before or after this task cannot double-bill — owners who already
    have an invoice for the period are skipped. Only drafts are created;
    sending remains a manual, reviewed step.

    Can be switched off in Settings (auto_generate_invoices).
    """
    from core.models import BusinessSettings
    from invoicing.services import InvoiceService

    settings_obj = BusinessSettings.get_settings()
    if not settings_obj.auto_generate_invoices:
        logger.info("Monthly invoice auto-generation is disabled in settings.")
        return "disabled"

    today = timezone.localdate()
    last_month_end = today.replace(day=1) - timedelta(days=1)

    invoices, skipped = InvoiceService.generate_monthly_invoices(
        last_month_end.year, last_month_end.month
    )
    summary = (
        f"Generated {len(invoices)} draft invoice(s) for "
        f"{last_month_end:%B %Y}; skipped {len(skipped)} already invoiced."
    )
    logger.info(summary)
    return summary


@shared_task
def make_bulk_drafts(run_pk):
    """Make the drafts of one press of "Make drafts" (invoicing/bulk.py)."""
    from .bulk import run

    done = run(run_pk)
    return f'{len(done.invoice_ids)} draft(s) made, {len(done.problems)} not made.'


# A queued send that never ran (worker restarted mid-task, lost message)
# would otherwise hold its claim forever and the invoice could never be
# re-sent from the list. After this long the claim is treated as stale.
SEND_CLAIM_TIMEOUT = timedelta(minutes=15)


def claim_invoice_for_sending(invoice_pk, statuses=None):
    """Atomically mark an invoice as queued for sending.

    Returns True when this caller won the claim. Another caller (a
    double-click, a second tab) sees False and must not enqueue again.
    ``statuses``: the invoice statuses that may be claimed; drafts only
    unless given (a re-send of a sent invoice passes SENT).
    """
    from django.db.models import Q

    from invoicing.models import Invoice

    now = timezone.now()
    stale = now - SEND_CLAIM_TIMEOUT
    updated = Invoice.objects.filter(
        pk=invoice_pk,
        status__in=statuses or [Invoice.Status.DRAFT],
    ).filter(
        Q(send_queued_at__isnull=True) | Q(send_queued_at__lt=stale)
    ).update(send_queued_at=now, send_error='')
    return updated == 1


# Waits between tries of a failed invoice send, from the worker: about 1,
# 2 and 4 minutes. The last try ends well inside SEND_CLAIM_TIMEOUT.
SEND_RETRY_BASE_SECONDS = 60


@shared_task(bind=True)
def send_invoice_email_task(self, invoice_pk, already_sent=False):
    """Email one claimed invoice and mark it sent.

    Runs after claim_invoice_for_sending. Outcomes: 'sent', 'failed'
    (claim released, reason stored in send_error, invoice stays draft so
    it remains in the work queue), or 'skipped' (no claim / not a draft
    any more / owner has no email).

    From the worker, a failed send tries again up to max_retries times
    before it gives up: most failures are the mail server refusing a
    connection for a moment. A plain call (no worker) tries once.
    """
    from django.db import transaction

    from core.jobs import RETRYABLE_ERRORS
    from invoicing.models import Invoice
    from notifications.emails import send_invoice_email
    from notifications.mail import EMAIL_NOT_SET_UP, can_email, email_is_set_up

    if already_sent:
        # A retry after the email went out but recording it failed: record
        # it, and do not send again.
        Invoice.objects.get(pk=invoice_pk).mark_as_sent()
        return 'sent'

    with transaction.atomic():
        invoice = (
            Invoice.objects.select_for_update()
            .select_related('owner')
            .filter(pk=invoice_pk)
            .first()
        )
        if invoice is None or invoice.send_queued_at is None:
            return 'skipped'
        if invoice.status != Invoice.Status.DRAFT:
            invoice.send_queued_at = None
            invoice.save(update_fields=['send_queued_at'])
            return 'skipped'
        if not invoice.owner.billing_email:
            invoice.send_queued_at = None
            invoice.send_error = 'Owner has no email address.'
            invoice.save(update_fields=['send_queued_at', 'send_error'])
            return 'skipped'

    if not email_is_set_up():
        # No mail server: the console backend "sent" it into the logs and the
        # invoice was marked sent. Say so and keep it a draft.
        Invoice.objects.filter(pk=invoice.pk).update(send_queued_at=None, send_error=EMAIL_NOT_SET_UP)
        return 'failed'

    if not can_email(invoice.owner, invoice.owner.billing_email):
        # Bounced before: trying again sends nothing (notifications/mail.py).
        Invoice.objects.filter(pk=invoice.pk).update(
            send_queued_at=None,
            send_error=(
                'Emails to this owner are not arriving. Check the address on '
                'the owner page, then send again.'
            ),
        )
        return 'failed'

    # The email and its PDF print the date that mark_as_sent will keep. Not
    # saved here: a send that fails leaves the draft as it was.
    invoice.due_date = invoice.due_date_if_sent_today()

    # The SMTP round-trip happens outside the row lock.
    try:
        sent = send_invoice_email(invoice)
    except Exception:
        logger.exception("Queued send raised for invoice %s", invoice.invoice_number)
        sent = False

    if sent:
        try:
            if not invoice.mark_as_sent():
                # Cancelled or deleted while the email was going out.
                logger.warning(
                    "Invoice %s was emailed but changed meanwhile; not marked sent.",
                    invoice.invoice_number,
                )
                Invoice.objects.filter(pk=invoice.pk).update(send_queued_at=None)
                return 'skipped'
        except RETRYABLE_ERRORS as exc:
            # The email went out but the database did not record it. The
            # automatic retry ran the whole task and emailed the owner
            # again; this retry only records the send.
            logger.warning(
                "Invoice %s was emailed but not marked sent (%s); recording it again.",
                invoice.invoice_number, exc,
            )
            raise self.retry(
                exc=exc, args=(invoice_pk,), kwargs={'already_sent': True},
                countdown=SEND_RETRY_BASE_SECONDS,
            )
        return 'sent'

    if not self.request.called_directly and self.request.retries < self.max_retries:
        # Keep the claim fresh so nothing else sends it in the meantime.
        Invoice.objects.filter(pk=invoice.pk).update(send_queued_at=timezone.now())
        logger.warning("Send failed for invoice %s; trying again.", invoice.invoice_number)
        raise self.retry(countdown=SEND_RETRY_BASE_SECONDS * 2 ** self.request.retries)

    Invoice.objects.filter(pk=invoice.pk).update(
        send_queued_at=None,
        send_error=(
            'Sending failed — the PDF could not be built or the email '
            'server refused the message. Check the server log and try again.'
        ),
    )
    logger.error("Queued send failed for invoice %s", invoice.invoice_number)
    return 'failed'
