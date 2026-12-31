"""
Celery tasks for the Xero integration.
"""

import logging
import time

from celery import shared_task

logger = logging.getLogger(__name__)

# Xero allows 60 calls/min per tenant. Pace the sweep just under it and
# honour Retry-After on 429 (capped at MAX_RATE_LIMIT_WAIT_SECONDS) instead
# of burning the rest of the minute's budget on failures.
SWEEP_CALL_INTERVAL_SECONDS = 1.1
# Sweep-wide, not per-invoice: three 60s waits per invoice let eight
# rate-limited invoices eat the whole 25-minute soft time limit, after
# which the task was killed mid-sweep with no summary.
MAX_RATE_LIMIT_RETRIES = 3
MAX_RATE_LIMIT_WAIT_SECONDS = 60


def _tell_problem(what, detail=''):
    """Put a Xero problem in the notification centre (never raises)."""
    from notifications.centre import xero_problem
    xero_problem(what, detail)


@shared_task
def sync_xero_invoice_statuses():
    """Poll Xero for payment status on every pushed, still-open invoice.

    Runs nightly via Celery Beat. Invoices Xero reports as PAID are marked
    paid locally with a 'Paid in Xero' payment recorded against them (see
    check_xero_invoice_status), which also stops overdue reminder emails
    chasing owners who have already paid.

    A per-invoice failure (rate limit, transient API error) is logged and
    skipped so one bad invoice doesn't block the rest of the sweep.

    A yard with more than one Xero account: each is checked by itself, so
    a problem with one does not stop the others.
    """
    from .models import XeroConnection

    connections = XeroConnection.connected()
    if not connections:
        logger.info("Xero not connected — skipping invoice status sync.")
        return "not_connected"
    if len(connections) == 1:
        return _sweep(connections[0])[0]
    summaries = []
    for conn in connections:
        summary, out_of_time = _sweep(conn, several=True)
        summaries.append(f'{conn.xero_tenant_name}: {summary}')
        if out_of_time:
            break
    return ' '.join(summaries)


def _open_syncs(conn):
    """The pushed invoices of this account that are not paid here yet."""
    from invoicing.models import Invoice

    from .models import XeroInvoiceSync

    return XeroInvoiceSync.objects.filter(
        sync_status=XeroInvoiceSync.SyncStatus.PUSHED,
        # Only this business's invoices, in the organisation connected now.
        invoice__business=conn.business,
        xero_tenant_id__in=conn.tenant_ids,
        invoice__status__in=[
            Invoice.Status.DRAFT,
            Invoice.Status.SENT,
            Invoice.Status.OVERDUE,
        ],
    ).select_related('invoice')


@shared_task
def read_payments_each_hour():
    """Read every client's payments from each Xero account, in the day.

    Xero lists 100 invoices in one call, with their payments, so this takes
    a few calls for each account. The nightly sweep asks for each open
    invoice by itself, and also finds a payment that was removed in Xero.
    """
    return _read_payments(quiet=True)


@shared_task
def read_payments_now():
    """The same, for "Update all from Xero". Not on the schedule: a
    scheduled task runs once an hour (core/jobs.py)."""
    return _read_payments()


def _read_payments(quiet=False):
    from .models import XeroConnection

    connections = XeroConnection.connected()
    if not connections:
        return 'not_connected'
    return ' '.join(
        f'{conn.xero_tenant_name}: {_read_account(conn, len(connections) > 1, quiet)}' for conn in connections)


def _read_account(conn, several, quiet):
    """Read one account. ``quiet``: the next hour tries again, so only a
    connection that has expired is worth a notification."""
    from . import services
    from .client import XeroAPIError, XeroTokenExpiredError, paced_calls
    from .credits import _money, sync_client_credits

    if not conn.claim_read():
        return 'reading already.'
    whose = f'{conn.xero_tenant_name}: ' if several else ''
    client, pushed, updated = services.XeroClient(conn), {}, 0
    try:
        with paced_calls(SWEEP_CALL_INTERVAL_SECONDS):
            result = sync_client_credits(client, conn=conn, pushed=pushed)
        for sync in _open_syncs(conn).filter(xero_invoice_id__in=pushed):
            item = pushed[sync.xero_invoice_id]
            in_xero = _money(item.get('AmountPaid')) + _money(item.get('AmountCredited'))
            if item.get('Status') == 'PAID' or in_xero > sync.invoice.amount_paid:
                services.check_xero_invoice_status(sync, client=client, xero_invoice=item)
                updated += 1
    except XeroTokenExpiredError:
        _tell_problem(f'{whose}the connection has expired',
                      'Reconnect Xero in Settings, so payments made in Xero show here.')
        return 'token_expired.'
    except XeroAPIError as exc:
        logger.warning('Xero payments could not be read for connection %s: %s', conn.pk, exc)
        if not quiet:
            _tell_problem(f'{whose}payments could not be read', 'EquiTab tries again in the next hour.')
        return 'failed.'
    finally:
        conn.end_read()
    return f"{result['to_check']} to check, {updated} pushed invoice(s) updated."


def _sweep(conn, several=False):
    """Check one Xero account. Returns (summary, True when out of time)."""
    from celery.exceptions import SoftTimeLimitExceeded

    from .client import XeroAPIError, XeroTokenExpiredError, paced_calls
    from .credits import sync_client_credits
    from .models import XeroInvoiceSync
    from .services import check_xero_invoice_status

    # Which account, in a notification.
    whose = f'{conn.xero_tenant_name}: ' if several else ''

    syncs = _open_syncs(conn)

    from . import services

    # One client for the whole sweep: a token refresh carries over.
    client = services.XeroClient(conn)
    checked = paid = errors = 0
    rate_limit_retries = 0
    try:
        # Client credit first, so an invoice paid with credit shows it.
        try:
            with paced_calls(SWEEP_CALL_INTERVAL_SECONDS):
                sync_client_credits(client, conn=conn)
        except XeroTokenExpiredError:
            logger.warning('Xero token expired during the client credit check; reconnect required.')
            _tell_problem(f'{whose}the connection has expired',
                          'Reconnect Xero in Settings, so payments made in Xero show here.')
            return 'token_expired after 0 checked', False
        except XeroAPIError as exc:
            logger.warning('Xero client credit check failed: %s', exc)
            _tell_problem(f'{whose}client credit could not be checked',
                          'The next check, tomorrow, tries again. Invoices were checked as usual.')
        for sync in syncs:
            while True:
                try:
                    updated = check_xero_invoice_status(sync, client=client)
                except XeroTokenExpiredError:
                    # The connection needs re-authorising — no point continuing.
                    logger.warning(
                        "Xero token expired during status sync; reconnect required."
                    )
                    _tell_problem(f'{whose}the connection has expired',
                                  'Reconnect Xero in Settings, so payments made in Xero show here.')
                    return f"token_expired after {checked} checked", False
                except XeroAPIError as exc:
                    if (
                        exc.status_code == 429
                        and rate_limit_retries < MAX_RATE_LIMIT_RETRIES
                    ):
                        # Rate limited: wait it out rather than erroring
                        # through the rest of the sweep — unchecked invoices
                        # mean owners who paid in Xero still get overdue
                        # reminders today.
                        rate_limit_retries += 1
                        wait = min(
                            exc.retry_after or MAX_RATE_LIMIT_WAIT_SECONDS,
                            MAX_RATE_LIMIT_WAIT_SECONDS,
                        )
                        logger.info(
                            "Xero rate limit hit; sleeping %ss "
                            "(retry %s/%s, at %s)",
                            wait, rate_limit_retries, MAX_RATE_LIMIT_RETRIES,
                            sync.invoice.invoice_number,
                        )
                        time.sleep(wait)
                        continue
                    errors += 1
                    logger.warning(
                        "Xero status check failed for %s: %s",
                        sync.invoice.invoice_number, exc,
                    )
                    break
                checked += 1
                if updated.sync_status == XeroInvoiceSync.SyncStatus.PAID_IN_XERO:
                    paid += 1
                break
            # Stay under Xero's 60 calls/min while sweeping large yards.
            time.sleep(SWEEP_CALL_INTERVAL_SECONDS)
    except SoftTimeLimitExceeded:
        # Report what was done rather than dying with no summary; the
        # remaining invoices are picked up by tomorrow's sweep.
        logger.warning(
            "Xero status sync hit the task time limit after %s checked.",
            checked,
        )
        return (
            f"time_limit: checked {checked} invoice(s): {paid} newly paid, "
            f"{errors} error(s); remainder deferred to next run."
        ), True

    summary = f"Checked {checked} invoice(s): {paid} newly paid, {errors} error(s)."
    logger.info(summary)
    if errors:
        _tell_problem(
            f'{whose}some payment checks failed',
            f"{errors} invoice{'s' if errors != 1 else ''} could not be checked last night. The next sweep tries again.",
        )
    return summary, False


@shared_task
def push_invoices_to_xero(invoice_ids):
    """Push many invoices to Xero, within Xero's rate limit.

    The bulk "Push to Xero" used to do this inside the web request: with no
    pause between calls, Xero's limit (60 calls a minute) failed every
    invoice after about the 20th, and a large selection ran past the web
    server's 60 s timeout. Here every call waits SWEEP_CALL_INTERVAL_SECONDS
    after the one before, and a 429 waits as long as Xero asks, then tries
    the same invoice again.

    Each invoice's own Xero status shows its result. Returns a summary.
    """
    from celery.exceptions import SoftTimeLimitExceeded
    from invoicing.models import Invoice

    from .client import XeroAPIError, XeroTokenExpiredError, paced_calls
    from . import services
    from .models import XeroConnection
    from .services import XeroNotConnectedError, push_invoice_to_xero

    # One client for each account: the connection is read once and a token
    # refresh carries over to the next invoice.
    clients = {}
    stopped = {}  # {business id: why}: the other accounts go on
    pushed = failed = 0
    rate_limit_retries = 0
    invoices = Invoice.objects.filter(pk__in=invoice_ids).select_related('owner', 'business')
    try:
        with paced_calls(SWEEP_CALL_INTERVAL_SECONDS):
            for invoice in invoices.order_by('pk'):
                if invoice.status in Invoice.NOT_OWED:
                    continue
                key = invoice.business_id
                if key in stopped:
                    continue
                if key not in clients:
                    clients[key] = services.XeroClient(XeroConnection.for_business(invoice.business))
                while True:
                    try:
                        push_invoice_to_xero(invoice, client=clients[key])
                    except (XeroNotConnectedError, XeroTokenExpiredError) as exc:
                        # Every remaining push to this account would fail
                        # the same way.
                        logger.warning("Xero bulk push stopped: %s", exc)
                        _tell_problem('sending invoices stopped', str(exc))
                        stopped[key] = str(exc)
                        break
                    except XeroAPIError as exc:
                        if (
                            exc.status_code == 429
                            and rate_limit_retries < MAX_RATE_LIMIT_RETRIES
                        ):
                            rate_limit_retries += 1
                            time.sleep(min(
                                exc.retry_after or MAX_RATE_LIMIT_WAIT_SECONDS,
                                MAX_RATE_LIMIT_WAIT_SECONDS,
                            ))
                            continue
                        failed += 1
                        logger.warning(
                            "Xero push failed for %s: %s",
                            invoice.invoice_number, exc,
                        )
                        break
                    pushed += 1
                    break
    except SoftTimeLimitExceeded:
        logger.warning("Xero bulk push hit the task time limit after %s.", pushed)
        return (
            f"time_limit: pushed {pushed}, {failed} failed; push the rest again."
        )

    if stopped:
        return (
            f"stopped: {'; '.join(dict.fromkeys(stopped.values()))}. Pushed {pushed}, "
            f"{failed} failed before that."
        )
    summary = f"Pushed {pushed} invoice(s) to Xero, {failed} failed."
    logger.info(summary)
    if failed:
        _tell_problem(
            'some invoices were not sent',
            f"{failed} invoice{'s' if failed != 1 else ''} failed. Each invoice shows its Xero status.",
        )
    return summary


@shared_task
def send_payroll_month_to_xero(month, user_id=None):
    """Send a Payroll month to Xero Payroll as timesheets
    (staff/xero_payroll.py), within Xero's rate limit: about 3 calls a
    person, 1.1 s apart. Each person's line on Payroll shows the result."""
    from datetime import date

    from django.contrib.auth import get_user_model

    from staff import xero_payroll

    user = get_user_model().objects.filter(pk=user_id).first() if user_id else None
    result = xero_payroll.send_month(date.fromisoformat(month), user)
    if result.failed:
        _tell_problem(
            'some timesheets were not sent',
            f"{len(result.failed)} {'person' if len(result.failed) == 1 else 'people'} not sent. "
            "Payroll shows why on each line.",
        )
    return f'Sent {len(result.sent)} timesheet(s) to Xero Payroll, {len(result.failed)} failed.'
