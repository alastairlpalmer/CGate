"""
Email sending functions for notifications.
"""

import logging

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone

from core.models import BusinessSettings

from .mail import SKIPPED, can_email, health_unsubscribe_url, message, yard_reply_to

logger = logging.getLogger(__name__)


def _pay_url(invoice):
    """The "View and pay" link (payments app), or None."""
    from payments.services import email_pay_url

    return email_pay_url(invoice)


def send_invoice_email(invoice):
    """Send invoice email with PDF attachment."""
    from invoicing.pdf import generate_invoice_pdf

    if not can_email(invoice.owner, invoice.owner.billing_email):
        return False

    business = invoice.issuing_business

    subject = f"Invoice {invoice.invoice_number} from {business.business_name}"

    context = {
        'invoice': invoice,
        'business': business,
        'pay_url': _pay_url(invoice),
    }

    html_content = render_to_string('notifications/email/invoice.html', context)

    email = message(subject, html_content, [invoice.owner.billing_email], reply_to=yard_reply_to(business))

    # The PDF *is* the invoice. Sending without it used to report success,
    # mark the invoice SENT and drop it from the draft queue, while the
    # owner got an email with nothing attached and nobody was told.
    try:
        pdf_file = generate_invoice_pdf(invoice)
    except Exception:
        logger.exception("Failed to generate PDF for %s", invoice.invoice_number)
        return False
    email.attach(
        f"{invoice.invoice_number}.pdf",
        pdf_file.read(),
        'application/pdf'
    )

    try:
        email.send()
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def send_vaccination_digest(owner, vaccinations):
    """Send ONE email covering all of an owner's due vaccinations.

    An owner with several horses due used to get one email per record —
    a backfill or a busy spring morning meant a stack of near-identical
    emails. The digest lists them all in a single message.
    """
    if not owner or not owner.updates_address or not vaccinations:
        return False
    if not owner.email_health_reminders or not can_email(owner, owner.updates_address):
        # Turned off by the owner, or the address bounces.
        return SKIPPED
    unsubscribe = health_unsubscribe_url(owner)

    business = BusinessSettings.get_settings()

    if len(vaccinations) == 1:
        v = vaccinations[0]
        subject = f"Vaccination Due: {v.horse.name} - {v.vaccination_type.name}"
    else:
        subject = f"Vaccinations Due: {len(vaccinations)} reminders"

    html_content = render_to_string(
        'notifications/email/vaccination_digest.html',
        {
            'vaccinations': vaccinations,
            'owner': owner,
            'unsubscribe_url': unsubscribe,
            'business': business,
        },
    )

    email = message(
        subject, html_content, [owner.updates_address], unsubscribe_url=unsubscribe,
        reply_to=yard_reply_to(business),
    )

    try:
        email.send()
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def send_farrier_digest(owner, visits):
    """Send ONE email covering all of an owner's due farrier visits."""
    if not owner or not owner.updates_address or not visits:
        return False
    if not owner.email_health_reminders or not can_email(owner, owner.updates_address):
        # Turned off by the owner, or the address bounces.
        return SKIPPED
    unsubscribe = health_unsubscribe_url(owner)

    business = BusinessSettings.get_settings()

    if len(visits) == 1:
        subject = f"Farrier Due: {visits[0].horse.name}"
    else:
        subject = f"Farrier Due: {len(visits)} horses"

    html_content = render_to_string(
        'notifications/email/farrier_digest.html',
        {
            'visits': visits,
            'owner': owner,
            'unsubscribe_url': unsubscribe,
            'business': business,
        },
    )

    email = message(
        subject, html_content, [owner.updates_address], unsubscribe_url=unsubscribe,
        reply_to=yard_reply_to(business),
    )

    try:
        email.send()
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def send_ehv_reminder(breeding_record, month_number):
    """Send EHV vaccination reminder for a pregnant mare."""
    mare = breeding_record.mare
    owner = mare.current_owner

    if not owner or not owner.updates_address:
        return False
    if not owner.email_health_reminders or not can_email(owner, owner.updates_address):
        # Turned off by the owner, or the address bounces.
        return SKIPPED
    unsubscribe = health_unsubscribe_url(owner)

    business = BusinessSettings.get_settings()

    ehv_dates = breeding_record.ehv_vaccination_dates
    due_date = ehv_dates.get(month_number)

    subject = f"EHV Vaccination Due: {mare.name} - Month {month_number}"

    context = {
        'breeding_record': breeding_record,
        'mare': mare,
        'owner': owner,
            'unsubscribe_url': unsubscribe,
        'business': business,
        'month_number': month_number,
        'due_date': due_date,
    }

    html_content = render_to_string('notifications/email/ehv_reminder.html', context)

    email = message(
        subject, html_content, [owner.updates_address], unsubscribe_url=unsubscribe,
        reply_to=yard_reply_to(business),
    )

    try:
        email.send()
        return True
    except Exception as e:
        logger.error(f"Failed to send EHV reminder email: {e}")
        return False


REMINDER_LABELS = {2: 'Second reminder', 3: 'Third reminder', 4: 'Fourth reminder', 5: 'Fifth reminder'}


def send_invoice_overdue_reminder(invoice, stage=1, final=False):
    """Send overdue invoice reminder email.

    ``stage`` is which reminder this is (1 = first); ``final`` words it as
    the last one before the yard follows up in person.
    """
    if not can_email(invoice.owner, invoice.owner.billing_email):
        return False

    business = invoice.issuing_business

    # "Second reminder" was used for every stage after the first: with
    # four or more steps in OVERDUE_REMINDER_DAYS the third said "second".
    reminder_label = REMINDER_LABELS.get(stage, f"Reminder {stage}")
    if final:
        subject = f"Final notice: Invoice {invoice.invoice_number}"
    elif stage > 1:
        subject = f"{reminder_label}: Invoice {invoice.invoice_number}"
    else:
        subject = f"Payment Reminder: Invoice {invoice.invoice_number}"

    context = {
        'invoice': invoice,
        'business': business,
        'stage': stage,
        'reminder_label': reminder_label,
        'final': final,
        # The yard's own words (Settings → Billing), in every reminder.
        'note': BusinessSettings.get_settings().overdue_reminder_message.strip(),
        'pay_url': _pay_url(invoice),
    }

    html_content = render_to_string('notifications/email/invoice_overdue.html', context)

    email = message(subject, html_content, [invoice.owner.billing_email], reply_to=yard_reply_to(business))

    try:
        email.send()
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def send_owner_statement(owner):
    """Send an owner their statement of account with PDF attachment."""
    from invoicing.pdf import generate_owner_statement_pdf
    from invoicing.services import StatementService

    if not can_email(owner, owner.billing_email):
        return False

    statement = StatementService.build_owner_statement(owner)
    # The one business they owe; their usual one when they owe more than one.
    payees = statement['payees']
    business = payees[0]['business'] if len(payees) == 1 else owner.issuing_business

    subject = f"Statement of account from {business.business_name}"
    html_content = render_to_string('notifications/email/statement.html', {
        'owner': owner,
        'statement': statement,
        'business': business,
    })

    email = message(subject, html_content, [owner.billing_email], reply_to=yard_reply_to(business))

    try:
        pdf_file = generate_owner_statement_pdf(owner, statement)
        email.attach(
            f"statement-{timezone.localdate():%Y-%m-%d}.pdf",
            pdf_file.read(),
            'application/pdf',
        )
    except Exception:
        logger.exception("Statement PDF generation failed; sending without attachment.")

    try:
        email.send()
        return True
    except Exception:
        logger.exception("Failed to send statement email to %s", owner.billing_email)
        return False


def send_document_expiry_summary(to_email, documents, today):
    """Send the yard one email listing documents expiring soon (or expired)."""
    business = BusinessSettings.get_settings()

    subject = (
        f"{len(documents)} document{'s' if len(documents) != 1 else ''} "
        "expiring soon"
    )
    html_content = render_to_string('notifications/email/document_expiry.html', {
        'documents': documents,
        'business': business,
        'today': today,
    })

    email = message(subject, html_content, [to_email])
    try:
        email.send()
        return True
    except Exception:
        logger.exception("Failed to send document expiry summary to %s", to_email)
        return False


def send_breeding_digest(owner, entries):
    """One email per owner listing this week's breeding reminders: a scan
    due, or a foal due in 30 or 7 days. ``entries`` is a list of dicts with
    ``record``, ``kind`` ('scan14', 'heartbeat', 'foal30', 'foal7') and
    ``due``."""
    if not owner or not owner.updates_address or not entries:
        return False
    if not owner.email_health_reminders or not can_email(owner, owner.updates_address):
        # Turned off by the owner, or the address bounces.
        return SKIPPED
    unsubscribe = health_unsubscribe_url(owner)

    business = BusinessSettings.get_settings()
    if len(entries) == 1:
        e = entries[0]
        subject = f"Breeding reminder: {e['record'].mare.name} - {e['label']}"
    else:
        subject = f"Breeding reminders: {len(entries)} items"

    html_content = render_to_string(
        'notifications/email/breeding_digest.html',
        {'entries': entries, 'owner': owner,
            'unsubscribe_url': unsubscribe, 'business': business},
    )
    email = message(
        subject, html_content, [owner.updates_address], unsubscribe_url=unsubscribe,
        reply_to=yard_reply_to(business),
    )
    try:
        email.send()
        return True
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


def send_farrier_visit_summary(visit, lines, to_email):
    """The farrier's copy of a finished visit, so they can move on.

    Horse, work, price, note and next due date for each line, and the
    total. No owner names: the farrier never sees them
    (docs/FARRIER_PAGE_PLAN.md, section 5).
    """
    if not to_email or not lines:
        return False
    from django.urls import reverse

    from .mail import absolute_url

    business = BusinessSettings.get_settings()
    total = sum((line.cost for line in lines), start=0)
    count = len(lines)
    subject = f"Visit sent: {count} horse{'s' if count != 1 else ''}, £{total:,.2f}"
    html_content = render_to_string('notifications/email/farrier_visit_summary.html', {
        'business': business,
        'visit': visit,
        'lines': lines,
        'total': total,
        'visits_url': absolute_url(reverse('farrier:visit_list')),
    })
    try:
        message(subject, html_content, [to_email], reply_to=yard_reply_to(business)).send()
        return True
    except Exception:
        logger.exception("Failed to send the visit summary to the farrier (visit %s)", visit.pk)
        return False


def send_yard_visit_summary(visit, lines):
    """The yard's copy of a finished farrier visit, with who each line bills."""
    business = BusinessSettings.get_settings()
    if not business.email or not lines:
        return False
    from django.urls import reverse

    from .mail import absolute_url

    total = sum((line.cost for line in lines), start=0)
    count = len(lines)
    subject = f"Farrier visit: {visit.provider.name}, {count} horse{'s' if count != 1 else ''}, £{total:,.2f}"
    html_content = render_to_string('notifications/email/farrier_visit_yard.html', {
        'business': business,
        'visit': visit,
        'lines': lines,
        'total': total,
        'not_billed': [line for line in lines if not line.billed and line.cost > 0],
        'visit_url': absolute_url(reverse('provider_visit_detail', args=[visit.pk])),
    })
    try:
        message(subject, html_content, [business.email]).send()
        return True
    except Exception:
        logger.exception("Failed to send the farrier visit summary to the yard (visit %s)", visit.pk)
        return False


def send_notification(user, payload):
    """One movement or money notification, to one person who asked for
    that category by email (notifications.centre)."""
    from .mail import absolute_url

    business = BusinessSettings.get_settings()
    html_content = render_to_string('notifications/email/notification.html', {
        'business': business,
        'user': user,
        'title': payload.get('title', ''),
        'body': payload.get('body', ''),
        'link': absolute_url(payload.get('url', '')) if payload.get('url') else None,
    })
    email = message(payload.get('title', 'Notification'), html_content, [user.email])
    try:
        email.send()
        return True
    except Exception:
        logger.exception("Failed to send a notification email to user %s", user.pk)
        return False


def send_action_digest(user, rows):
    """The morning email: what needs doing, for one person."""
    from .mail import absolute_url

    business = BusinessSettings.get_settings()
    for row in rows:
        row['link'] = absolute_url(row['url']) if row.get('url') else None
    count = len(rows)
    subject = f"{count} thing{'s' if count != 1 else ''} need{'' if count != 1 else 's'} doing today"
    html_content = render_to_string('notifications/email/action_digest.html', {
        'business': business,
        'user': user,
        'rows': rows,
        'overdue': sum(1 for r in rows if r.get('severity') == 'overdue'),
    })
    email = message(subject, html_content, [user.email])
    try:
        email.send()
        return True
    except Exception:
        logger.exception("Failed to send the needs-action digest to user %s", user.pk)
        return False
