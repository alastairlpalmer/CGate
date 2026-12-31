"""
Celery tasks for automated notifications.
"""

import logging
from datetime import timedelta
from decimal import Decimal

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.db.models import Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from invoicing.models import LIVE_PAYMENTS, ClientCredit, Invoice
from organisations.people import members
from health.models import (
    BreedingRecord,
    FarrierVisit,
    Vaccination,
    current_vaccinations,
)

from .emails import (
    send_breeding_digest,
    send_ehv_reminder,
    send_farrier_digest,
    send_invoice_overdue_reminder,
    send_vaccination_digest,
)

logger = logging.getLogger(__name__)


@shared_task
def send_vaccination_reminders():
    """
    Send reminders for vaccinations due soon.
    Run daily via Celery Beat.
    """
    today = timezone.localdate()
    reminders_sent = 0

    # Get vaccinations due within their reminder period that haven't been
    # notified. Only each horse's latest record per vaccination type counts
    # (same rule as the farrier task): a superseded record's reminder window
    # opening after the horse was re-vaccinated must not email the owner,
    # and backfilled history must not flood one reminder per old record.
    vaccinations = current_vaccinations(Vaccination.objects.filter(
        reminder_sent=False,
        next_due_date__isnull=False,
        horse__is_active=True,
    )).filter(
        # An inactive type is no longer given at the yard: no reminders.
        vaccination_type__is_active=True,
    ).select_related('horse', 'vaccination_type')

    # A primary-course dose is reminded when its window opens; any other
    # record the type's reminder days before the due date.
    due = [v for v in vaccinations if today >= v.reminder_date]
    # Owners for every horse in two queries, not three per record.
    from core.models import prime_current_owners
    prime_current_owners({v.horse_id: v.horse for v in due}.values())

    # One digest email per owner instead of one email per record — an owner
    # with several horses due used to get a separate 07:00 email for each.
    by_owner = {}
    for vaccination in due:
        owner = vaccination.horse.current_owner
        if not owner or not owner.updates_address:
            # Left unclaimed: retried daily and picked up once an email
            # address exists (same semantics as the old per-record path).
            continue
        by_owner.setdefault(owner.pk, (owner, []))[1].append(vaccination)

    for owner, records in by_owner.values():
        pks = [r.pk for r in records]
        try:
            # Atomic claim: only one worker wins the race to send.
            claimed = Vaccination.objects.filter(
                pk__in=pks, reminder_sent=False
            ).update(reminder_sent=True)
            if not claimed:
                continue
            try:
                sent = send_vaccination_digest(owner, records)
            except Exception:
                # The claim must not leak: an exception in the send path
                # would consume the reminders silently with no email.
                Vaccination.objects.filter(pk__in=pks).update(
                    reminder_sent=False
                )
                raise
            if sent:
                reminders_sent += len(records)
            else:
                Vaccination.objects.filter(pk__in=pks).update(
                    reminder_sent=False
                )
        except Exception:
            logger.exception(
                "Error processing vaccination digest for owner=%s", owner.pk
            )

    return f"Sent {reminders_sent} vaccination reminders"


@shared_task
def send_farrier_reminders():
    """
    Send reminders for farrier visits due within 2 weeks.
    Run daily via Celery Beat.
    """
    today = timezone.localdate()
    two_weeks = today + timedelta(days=14)
    reminders_sent = 0

    # Consider each active horse's most recent farrier visit and remind when it
    # is due within two weeks OR already overdue. We take the latest visit over
    # ALL of a horse's visits (not just those in the due window) so a stale,
    # superseded older visit can't trigger a reminder; and we deliberately
    # include overdue visits (next_due_date < today) so a horse that has slipped
    # past its farrier date still gets nudged — matching how vaccination
    # reminders behave.
    from django.db.models import OuterRef, Subquery

    from core.models import prime_current_owners

    # Each horse's current visit in one query: the latest date, newest
    # first on a tie. The sent check comes after, so an older visit on the
    # same day as a sent one is never picked (the owner got "Farrier Due"
    # twice). Before, this was one query a horse.
    latest = FarrierVisit.objects.filter(
        horse=OuterRef('horse'), next_due_date__isnull=False,
    ).order_by('-date', '-pk').values('pk')[:1]
    visits = [
        visit for visit in FarrierVisit.objects.filter(
            horse__is_active=True, next_due_date__isnull=False,
            pk=Subquery(latest),
        ).select_related('horse')
        if not visit.reminder_sent and visit.next_due_date <= two_weeks
    ]
    prime_current_owners(v.horse for v in visits)

    # One digest email per owner instead of one per horse.
    by_owner = {}
    for visit in visits:
        owner = visit.horse.current_owner
        if not owner or not owner.updates_address:
            continue  # unclaimed; retried once an email address exists
        by_owner.setdefault(owner.pk, (owner, []))[1].append(visit)

    for owner, visits in by_owner.values():
        pks = [v.pk for v in visits]
        try:
            claimed = FarrierVisit.objects.filter(
                pk__in=pks, reminder_sent=False
            ).update(reminder_sent=True)
            if not claimed:
                continue
            try:
                sent = send_farrier_digest(owner, visits)
            except Exception:
                # Roll the claim back on any exception — see the
                # vaccination task.
                FarrierVisit.objects.filter(pk__in=pks).update(
                    reminder_sent=False
                )
                raise
            if sent:
                reminders_sent += len(visits)
            else:
                FarrierVisit.objects.filter(pk__in=pks).update(
                    reminder_sent=False
                )
        except Exception:
            logger.exception(
                "Error processing farrier digest for owner=%s", owner.pk
            )

    return f"Sent {reminders_sent} farrier reminders"


# Never two overdue reminders for one invoice closer together than this,
# even when an invoice is already far past several steps (for example on
# the first run after this schedule was introduced).
REMINDER_MIN_GAP_DAYS = 7


@shared_task
def send_overdue_invoice_reminders():
    """
    Send stepped reminders for overdue invoices, then stop.

    invoicing.reminders.reminder_days() lists the days past the due date at
    which each reminder goes out: Settings → Billing, or the server's
    OVERDUE_REMINDER_DAYS (default 1, 14, 30). The last one is worded as a
    final notice. After it, nothing more is sent: the yard follows up in
    person. An owner with pause_reminders set gets none.

    Status promotion to OVERDUE is left to check_invoice_status; this task
    is purely about emails. Run daily via Celery Beat.
    """
    now = timezone.now()
    # Local (Europe/London) date, not the UTC date: between 00:00 and 01:00
    # BST now.date() is still yesterday and an invoice due yesterday would
    # not yet count as overdue.
    today = timezone.localdate()
    from invoicing.reminders import reminder_days
    schedule = reminder_days()
    gap_cutoff = now - timedelta(days=REMINDER_MIN_GAP_DAYS)
    reminders_sent = 0

    rested = Q(last_overdue_reminder_at__isnull=True) | Q(last_overdue_reminder_at__lt=gap_cutoff)
    overdue_invoices = Invoice.objects.filter(
        status__in=[Invoice.Status.SENT, Invoice.Status.OVERDUE],
        due_date__lt=today,
        overdue_reminder_count__lt=len(schedule),
        owner__pause_reminders=False,
    ).exclude(
        # A payment opened it and nobody sent it (Invoice.not_sent_to_owner):
        # do not chase an invoice that the owner has not had.
        sent_how=Invoice.SentHow.PAYMENT,
    ).exclude(
        # A payment in Xero that nobody has matched yet can be for this
        # invoice (xero_integration/found.py): do not chase until it is.
        owner__in=ClientCredit.objects.filter(to_check=True, voided_at__isnull=True).values('owner'),
    ).filter(rested).select_related('owner').annotate(
        # One SUM for every invoice, not two per invoice (the balance check
        # and the email): 1,593 queries for 398 overdue invoices before.
        paid_total=Coalesce(Sum('payments__amount', filter=LIVE_PAYMENTS), Value(Decimal('0.00'))),
    )

    for invoice in overdue_invoices:
        step = invoice.overdue_reminder_count
        if (today - invoice.due_date).days < schedule[step]:
            continue
        # Nothing owed (a £0 invoice, or paid in full but not yet marked):
        # no "Payment reminder" for £0.00.
        if invoice.balance_due <= 0:
            continue
        try:
            previous = invoice.last_overdue_reminder_at
            # Atomic claim on the step: update returns 0 if another worker
            # already sent this step.
            claimed = Invoice.objects.filter(
                pk=invoice.pk, overdue_reminder_count=step,
            ).filter(rested).update(last_overdue_reminder_at=now, overdue_reminder_count=step + 1)
            if not claimed:
                continue
            if send_invoice_overdue_reminder(invoice, stage=step + 1, final=step + 1 == len(schedule)):
                reminders_sent += 1
            else:
                # Roll back so next run can retry.
                Invoice.objects.filter(pk=invoice.pk).update(
                    last_overdue_reminder_at=previous, overdue_reminder_count=step,
                )
        except Exception:
            logger.exception("Error processing overdue invoice reminder for pk=%s", invoice.pk)

    return f"Sent {reminders_sent} overdue invoice reminders"


@shared_task
def send_ehv_reminders():
    """
    Send EHV vaccination reminders for pregnant mares.
    Checks months 5, 7, 9 from covering date.
    Sends reminder 14 days before each due date.
    Run daily via Celery Beat.
    """
    today = timezone.localdate()
    reminders_sent = 0

    # Get active breeding records that are confirmed in-foal
    active_records = BreedingRecord.objects.filter(
        status='confirmed',
        mare__is_active=True,
    ).select_related('mare')

    for record in active_records:
        try:
            ehv_dates = record.ehv_vaccination_dates
            done = None

            for month, due_date in ehv_dates.items():
                # Send reminder 14 days before due date
                reminder_date = due_date - timedelta(days=14)
                if not (reminder_date <= today <= due_date + timedelta(days=7)):
                    continue
                # Already given (early): no reminder.
                if done is None:
                    done = record.ehv_months_done()
                if month in done:
                    continue

                # Atomic claim: lock the row, re-read sent months, only
                # append if not already there. Prevents concurrent runs
                # from duplicating the month or corrupting the CSV.
                with transaction.atomic():
                    locked = BreedingRecord.objects.select_for_update().get(pk=record.pk)
                    sent = locked.sent_ehv_months
                    if month in sent:
                        continue
                    sent.add(month)
                    locked.ehv_reminders_sent = ','.join(str(m) for m in sorted(sent))
                    locked.save(update_fields=['ehv_reminders_sent'])

                if send_ehv_reminder(record, month):
                    reminders_sent += 1
                else:
                    # Roll back the claim so it can be retried later.
                    with transaction.atomic():
                        locked = BreedingRecord.objects.select_for_update().get(pk=record.pk)
                        sent = locked.sent_ehv_months
                        sent.discard(month)
                        locked.ehv_reminders_sent = ','.join(str(m) for m in sorted(sent))
                        locked.save(update_fields=['ehv_reminders_sent'])
        except Exception:
            logger.exception("Error processing EHV reminder for record pk=%s", record.pk)

    return f"Sent {reminders_sent} EHV reminders"


# Owner reminders on open breeding records, keyed so each goes once.
SCAN_14_DAYS = 14
SCAN_HEARTBEAT_DAYS = 28


def breeding_reminder_entries(record, today):
    """The reminders due today for one open record that have not been sent."""
    sent = record.sent_reminder_keys
    entries = []
    if record.date_covered and record.status == 'covered' and not record.date_scanned_14_days:
        due = record.date_covered + timedelta(days=SCAN_14_DAYS)
        if 'scan14' not in sent and due - timedelta(days=2) <= today <= due + timedelta(days=14):
            entries.append({'key': 'scan14', 'label': '14-day pregnancy scan due', 'due': due, 'record': record})
    if record.date_covered and record.next_scan == 'heartbeat':
        due = record.date_covered + timedelta(days=SCAN_HEARTBEAT_DAYS)
        if 'heartbeat' not in sent and due - timedelta(days=2) <= today <= due + timedelta(days=14):
            entries.append({'key': 'heartbeat', 'label': 'Heartbeat scan due', 'due': due, 'record': record})
    if record.date_foal_due and record.status == 'confirmed':
        # The 30-day reminder's window closes when the 7-day one opens: a
        # record first seen inside the last week got both in one email.
        # The label says the real number of days left.
        due = record.date_foal_due
        days_left = (due - today).days
        for key, opens, closes in (('foal30', 30, 7), ('foal7', 7, -1)):
            if key in sent or not (due - timedelta(days=opens) <= today < due - timedelta(days=closes)):
                continue
            if days_left <= 0:
                label = 'Foal due today'
            else:
                label = f"Foal due in {days_left} day{'s' if days_left != 1 else ''}"
            entries.append({'key': key, 'label': label, 'due': due, 'record': record})
    return entries


@shared_task
def send_breeding_reminders():
    """
    Owner reminders for open pregnancies: scan due, foal due in 30 and 7 days.
    One digest per owner. Run daily via Celery Beat.
    """
    today = timezone.localdate()
    records = BreedingRecord.objects.filter(
        status__in=('covered', 'confirmed'), mare__is_active=True,
    ).select_related('mare')

    by_owner = {}
    for record in records:
        entries = breeding_reminder_entries(record, today)
        if not entries:
            continue
        owner = record.mare.current_owner
        if not owner or not owner.updates_address:
            continue
        by_owner.setdefault(owner.pk, (owner, []))[1].extend(entries)

    reminders_sent = 0
    for owner, entries in by_owner.values():
        # Claim the keys first so a concurrent run cannot send twice; roll
        # back on a failed send so it is retried tomorrow.
        claimed = []
        with transaction.atomic():
            for entry in entries:
                locked = BreedingRecord.objects.select_for_update().get(pk=entry['record'].pk)
                keys = locked.sent_reminder_keys
                if entry['key'] in keys:
                    continue
                keys.add(entry['key'])
                locked.breeding_reminders_sent = ','.join(sorted(keys))
                locked.save(update_fields=['breeding_reminders_sent'])
                claimed.append(entry)
        if not claimed:
            continue
        if send_breeding_digest(owner, claimed):
            reminders_sent += len(claimed)
        else:
            with transaction.atomic():
                for entry in claimed:
                    locked = BreedingRecord.objects.select_for_update().get(pk=entry['record'].pk)
                    keys = locked.sent_reminder_keys
                    keys.discard(entry['key'])
                    locked.breeding_reminders_sent = ','.join(sorted(keys))
                    locked.save(update_fields=['breeding_reminders_sent'])

    return f"Sent {reminders_sent} breeding reminders"


@shared_task
def check_invoice_status():
    """
    Check and update invoice statuses.
    Run daily via Celery Beat.
    """
    today = timezone.localdate()

    # Mark sent invoices as overdue if past due date
    becoming = Invoice.objects.filter(
        status=Invoice.Status.SENT,
        due_date__lt=today,
    )
    newly_overdue = list(becoming.select_related('owner'))
    overdue = becoming.update(status=Invoice.Status.OVERDUE)
    if newly_overdue:
        from .centre import invoices_overdue
        invoices_overdue(newly_overdue)

    return f"Updated {overdue} invoices to overdue status"


@shared_task
def send_document_expiry_reminders():
    """Email the yard a summary of documents expiring within 30 days.

    One reminder per document (the flag re-arms if its expiry date is
    changed — see Document.save). Sent to the business email from Settings;
    if none is configured the sweep is skipped and nothing is consumed.
    Run daily via Celery Beat.
    """
    from core.models import BusinessSettings, Document, documents_needing_renewal

    from .emails import send_document_expiry_summary

    business = BusinessSettings.get_settings()
    if not business.email:
        logger.info(
            "No business email configured — skipping document expiry reminders."
        )
        return "no_business_email"

    today = timezone.localdate()
    cutoff = today + timedelta(days=30)

    # Claim first, roll back on failure — matches the other reminder tasks,
    # so a transient send error doesn't consume the reminder. Lock and claim
    # in one transaction, and email only the rows this run claimed: two
    # runs at once used to both email every document.
    with transaction.atomic():
        ids = list(
            documents_needing_renewal(
                # of=('self',): the renewal rule joins the horse and owner
                # with outer joins, and PostgreSQL refuses FOR UPDATE on
                # the nullable side of an outer join.
                Document.objects.select_for_update(skip_locked=True, of=('self',)).filter(
                    expiry_date__isnull=False,
                    expiry_date__lte=cutoff,
                    expiry_reminder_sent=False,
                ),
                today=today,
            ).values_list('pk', flat=True)
        )
        Document.objects.filter(pk__in=ids, expiry_reminder_sent=False).update(
            expiry_reminder_sent=True,
        )
    if not ids:
        return "Sent 0 document expiry reminders"
    documents = list(
        Document.objects.filter(pk__in=ids)
        .select_related('horse', 'owner').order_by('expiry_date')
    )
    try:
        sent = send_document_expiry_summary(business.email, documents, today)
    except Exception:
        # The claim must not leak: an exception in the send path (template
        # error, DB hiccup) would consume every reminder in the batch with
        # no email and no retry — the other reminder tasks guard this too.
        Document.objects.filter(pk__in=ids).update(expiry_reminder_sent=False)
        raise
    if not sent:
        Document.objects.filter(pk__in=ids).update(expiry_reminder_sent=False)
        return "Document expiry reminder send failed; rolled back"

    return f"Sent expiry summary covering {len(documents)} document(s)"


# ── Notification centre (notifications/centre.py) ────────────────────────────

@shared_task
def sync_action_notifications():
    """Hourly: copy the Needs action list into everyone's notifications."""
    from .centre import sync_everyone
    return f"Synced needs-action notifications for {sync_everyone()} people"


@shared_task
def send_notification_email(user_ids, payload):
    """Email one movement or money notification to the people who asked
    for that category by email."""
    from django.contrib.auth import get_user_model

    from .emails import send_notification
    sent = 0
    for user in get_user_model().objects.filter(pk__in=user_ids, is_active=True).exclude(email=''):
        sent += int(send_notification(user, payload))
    return f"Sent {sent} notification email(s)"


@shared_task
def send_action_digests():
    """Each morning: one email per person who asked for work to do by
    email, listing what is open for them now in the topics they chose."""
    from django.contrib.auth import get_user_model

    from .centre import job_rows, sync_actions
    from .emails import send_action_digest

    sent = 0
    for user in members(get_user_model().objects.filter(is_active=True)).exclude(email=''):
        rows = job_rows(user, 'email')
        if not rows:
            continue
        sync_actions(user, force=True)
        sent += int(send_action_digest(user, rows))
    return f"Sent {sent} needs-action digest(s)"


# ── To a phone (notifications/push.py) ───────────────────────────────────────

@shared_task
def send_push(recipients, payload):
    """Send one movement or money notification to the phones of the
    people who asked for its topic on their phone.

    ``recipients``: ``[[user id, the id of their notification in the app
    or None]]``. A tap on the phone opens that notification, which marks
    it as read. In a person's quiet hours nothing is sent: the
    notification waits in the app, if they have that topic in the app.
    """
    from django.contrib.auth import get_user_model
    from django.urls import reverse

    from messaging import notify as telegram

    from . import apns, push
    from .centre import push_settings, unread_count

    # Telegram is one more place for a phone notification (messaging/notify.py).
    if not push.enabled() and not telegram.enabled():
        return 'disabled'
    rows = {int(user_id): row_id for user_id, row_id in recipients}
    hour = timezone.localtime().hour
    sent = 0
    keys = None
    for user in get_user_model().objects.filter(pk__in=rows, is_active=True):
        device = push.enabled() and push.has_device(user)
        # The iPhone app gets it from Apple (notifications/apns.py).
        app = apns.enabled() and apns.has_device(user)
        chat = telegram.wants(user)
        if not (device or app or chat) or push_settings(user).is_quiet(hour):
            continue
        message = dict(payload, badge=unread_count(user))
        if rows[user.pk]:
            message['url'] = reverse('notification_open', args=[rows[user.pk]])
        if device:
            keys = keys or push.key_pair()
            sent += push.send_to_user(user, message, keys=keys)
        if app:
            sent += apns.send_to_user(user, message)
        if chat:
            sent += int(telegram.send_to_user(user, message))
    return f"Sent {sent} push notification(s)"


# The summary goes in the hour the person chose. If the worker was down
# in that hour, it still goes in the two hours after it.
SUMMARY_LATE_HOURS = 2


@shared_task
def send_push_summaries(now=None):
    """Each hour: the day's summary of work to the phone of each person
    whose hour it is. One a day, and none on a day with nothing to do.
    ``now``: the yard's time, for a test.

    The task runs once for each yard (organisations/background.py), so
    each copy looks only at the people of its yard, and claims the day
    for each person in its yard (PushSummarySent). Before, each copy
    looked at every person with a phone, in every yard, and claimed the
    day on the person: the first yard to run took the day of people who
    were not its members, found no work for them, and their own yard
    then sent nothing."""
    from django.contrib.auth import get_user_model
    from django.db import IntegrityError

    from messaging import notify as telegram
    from organisations.people import members

    from . import apns, push
    from .centre import push_summary, unread_count
    from .models import PushSettings, PushSubscription, PushSummarySent

    # Telegram is one more place for the summary (messaging/notify.py).
    chats = set(telegram.user_ids())
    if not push.enabled() and not chats:
        return 'disabled'
    now = now or timezone.localtime()
    today = now.date()
    sent = 0
    with_device = set(
        PushSubscription.objects.values_list('user_id', flat=True).distinct()) if push.enabled() else set()
    # The iPhone app gets it from Apple (notifications/apns.py).
    with_app = apns.user_ids() if apns.enabled() else set()
    if not with_device and not with_app and not chats:
        return "Sent 0 push summary(ies)"
    # Before a day is claimed: if this worker cannot read the key, the
    # task fails (Settings shows it) and each summary can still go later.
    keys = push.key_pair() if with_device else None
    people = members(get_user_model().objects.filter(pk__in=with_device | with_app | chats, is_active=True))
    for user in people:
        settings_row, _ = PushSettings.objects.get_or_create(user=user)
        if not settings_row.summary_hour <= now.hour <= settings_row.summary_hour + SUMMARY_LATE_HOURS:
            continue
        # Claim the day in this yard first, so two workers send one summary.
        try:
            with transaction.atomic():
                PushSummarySent.objects.create(user=user, day=today)
        except IntegrityError:
            continue
        try:
            summary = push_summary(user, today)
        except Exception:
            logger.exception('Could not make the push summary for user %s', user.pk)
            continue
        if summary is None:
            continue
        summary['badge'] = unread_count(user)
        took = False
        if user.pk in with_device:
            took = bool(push.send_to_user(
                user, summary, ttl=push.TTL_SUMMARY, topic='summary', keys=keys,
            ))
        if user.pk in with_app:
            took = bool(apns.send_to_user(
                user, summary, ttl=push.TTL_SUMMARY, topic='summary',
            )) or took
        if user.pk in chats:
            took = telegram.send_to_user(user, summary) or took
        sent += int(took)
    return f"Sent {sent} push summary(ies)"
