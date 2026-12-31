"""
Xero API HTTP client.

Handles OAuth token management and authenticated API requests
using the requests library directly.
"""

import base64
import json
import logging
import threading
import time
from contextlib import contextmanager
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


class _RefreshTokenRejected(Exception):
    """Xero said invalid_grant: the connection must be made again."""

XERO_AUTHORIZE_URL = 'https://login.xero.com/identity/connect/authorize'
XERO_TOKEN_URL = 'https://identity.xero.com/connect/token'
XERO_CONNECTIONS_URL = 'https://api.xero.com/connections'
XERO_REVOKE_URL = 'https://identity.xero.com/connect/revocation'
XERO_API_BASE = 'https://api.xero.com/api.xro/2.0'
XERO_PAYROLL_BASE = 'https://api.xero.com/payroll.xro/2.0'

# Longest error detail kept from a Xero response, for logs and messages.
ERROR_SUMMARY_LENGTH = 300


def error_summary(response):
    """A short, safe description of a failed Xero response.

    Only the fields Xero uses to say what went wrong: the OAuth ``error``
    code, the API ``Message`` and ``Detail``, and validation messages
    ("Contact name already exists"). The rest of the body can echo the
    invoice or contact that was sent, with an owner's address and email,
    so it is never logged or shown in full.
    """
    try:
        data = response.json()
    except ValueError:
        return 'no detail'
    if not isinstance(data, dict):
        return 'no detail'
    # Accounting says Message and Detail; Payroll (UK) says title, detail
    # and invalidFields.
    parts = [str(data[k]) for k in ('error', 'Message', 'Detail', 'title', 'detail') if isinstance(data.get(k), str)]
    for problem in data.get('invalidFields') or []:
        if isinstance(problem, dict) and isinstance(problem.get('reason'), str):
            parts.append(problem['reason'])
    for element in data.get('Elements') or []:
        if not isinstance(element, dict):
            continue
        for problem in element.get('ValidationErrors') or []:
            if isinstance(problem, dict) and isinstance(problem.get('Message'), str):
                parts.append(problem['Message'])
    summary = '; '.join(dict.fromkeys(parts)) or 'no detail'
    return summary[:ERROR_SUMMARY_LENGTH]


# Pacing for long runs of calls (bulk push). Xero allows 60 calls a minute
# per organisation; inside paced_calls() each call waits until at least
# `interval` seconds have passed since the previous one.
_pacing = threading.local()


@contextmanager
def paced_calls(interval):
    """Space every Xero API call made inside this block `interval` s apart."""
    _pacing.interval = interval
    _pacing.last_call = None
    try:
        yield
    finally:
        _pacing.interval = None
        _pacing.last_call = None


def _wait_for_pace():
    interval = getattr(_pacing, 'interval', None)
    if not interval:
        return
    last_call = getattr(_pacing, 'last_call', None)
    if last_call is not None:
        wait = interval - (time.monotonic() - last_call)
        if wait > 0:
            time.sleep(wait)
    _pacing.last_call = time.monotonic()


def _token_claims(access_token):
    """The claims of a Xero access token (a JWT), without verifying it.

    The token came straight from Xero's token endpoint over TLS, so it is
    only read here, to find which authorisation it belongs to.
    """
    try:
        payload = access_token.split('.')[1]
        payload += '=' * (-len(payload) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except (IndexError, ValueError, AttributeError):
        return {}
    return claims if isinstance(claims, dict) else {}


def choose_tenant(access_token, tenants, taken=()):
    """The organisation the user just authorised, or None if unclear.

    Xero's connections list holds every organisation this app was ever
    connected to and not removed in Xero, oldest first. The new access
    token names the authorisation event, and the organisation(s) chosen
    in that event carry the same authEventId.

    ``taken``: the ids that the yard's other connections use. One sign-in
    can reach them all, so they are in the list too.
    """
    organisations = [
        t for t in tenants if t.get('tenantType', 'ORGANISATION') == 'ORGANISATION'
    ]
    event_id = _token_claims(access_token).get('authentication_event_id')
    if event_id:
        chosen = [t for t in organisations if t.get('authEventId') == event_id]
        if len(chosen) == 1:
            return chosen[0]
    if len(organisations) == 1:
        return organisations[0]
    free = [t for t in organisations if t.get('tenantId') not in taken]
    if taken and len(free) == 1:
        return free[0]
    return None


def scopes():
    """The permissions Connect asks Xero for: Payroll too when it is on."""
    if getattr(settings, 'XERO_PAYROLL_ENABLED', False):
        return f'{settings.XERO_SCOPES} {settings.XERO_PAYROLL_SCOPES}'
    return settings.XERO_SCOPES


def token_scopes(access_token):
    """The permissions a Xero access token carries, as a set."""
    scope = _token_claims(access_token or '').get('scope') or []
    if isinstance(scope, str):
        scope = scope.split()
    return {str(item) for item in scope}


class XeroAPIError(Exception):
    """Raised when a Xero API call fails.

    ``retry_after`` carries Xero's Retry-After header (seconds) on a 429 so
    callers can wait exactly as long as asked instead of guessing.
    """

    def __init__(self, message, status_code=None, response_body=None,
                 retry_after=None):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body
        self.retry_after = retry_after


class XeroAuthError(XeroAPIError):
    """Raised when Xero authentication fails.

    A subclass of XeroAPIError on purpose: a transient failure of the token
    endpoint (network blip, 429, 5xx during refresh) must reach the same
    record-the-error / skip-and-continue handlers as any other API failure.
    As a sibling class it escaped every ``except XeroAPIError`` — aborting
    the nightly sweep and leaving pushes with no sync record.
    """


class XeroTokenExpiredError(XeroAuthError):
    """Raised when refresh token has expired (re-auth required)."""


class XeroOrganisationAccessError(XeroTokenExpiredError):
    """Raised when Xero refuses access to the connected organisation (403).

    The token itself still works, but the organisation is no longer in
    this app's Xero connections (EquiTab was removed under Settings ->
    Connected apps in Xero, or the organisation was disconnected from
    another device). Only a new connection fixes this, so it is a
    XeroTokenExpiredError: the sweeps stop and the page says "reconnect".
    """


class XeroClient:
    """HTTP client for Xero API with automatic token management."""

    def __init__(self, connection=None):
        """``connection``: which Xero account. None: the main business's."""
        from .models import XeroConnection
        self.connection = connection or XeroConnection.get_connection()

    # ── OAuth helpers ──

    @staticmethod
    def get_authorization_url(state):
        """Build the Xero OAuth2 authorization URL."""
        params = {
            'response_type': 'code',
            'client_id': settings.XERO_CLIENT_ID,
            'redirect_uri': settings.XERO_REDIRECT_URI,
            'scope': scopes(),
            'state': state,
        }
        return f'{XERO_AUTHORIZE_URL}?{urlencode(params)}'

    @staticmethod
    def exchange_code_for_tokens(code):
        """Exchange authorization code for access + refresh tokens.

        Returns dict with access_token, refresh_token, expires_in.
        """
        response = requests.post(
            XERO_TOKEN_URL,
            data={
                'grant_type': 'authorization_code',
                'code': code,
                'redirect_uri': settings.XERO_REDIRECT_URI,
                'client_id': settings.XERO_CLIENT_ID,
                'client_secret': settings.XERO_CLIENT_SECRET,
            },
            headers={'Content-Type': 'application/x-www-form-urlencoded'},
            timeout=15,
        )
        if response.status_code != 200:
            raise XeroAuthError(
                f'Token exchange failed: {response.status_code} ({error_summary(response)})'
            )
        return response.json()

    @staticmethod
    def get_tenant_connections(access_token):
        """Fetch tenant connections from Xero.

        Returns list of dicts with tenantId, tenantName, etc.
        """
        response = requests.get(
            XERO_CONNECTIONS_URL,
            headers={'Authorization': f'Bearer {access_token}'},
            timeout=15,
        )
        if response.status_code != 200:
            raise XeroAuthError(
                f'Failed to fetch connections: {response.status_code} ({error_summary(response)})'
            )
        return response.json()

    @staticmethod
    def revoke_refresh_token(refresh_token):
        """Remove this app's access in Xero (all its organisations).

        Returns True when Xero confirms. Without this, a disconnected
        organisation stayed in Xero's connections list.
        """
        if not refresh_token:
            return False
        try:
            response = requests.post(
                XERO_REVOKE_URL,
                data={'token': refresh_token},
                auth=(settings.XERO_CLIENT_ID, settings.XERO_CLIENT_SECRET),
                headers={'Content-Type': 'application/x-www-form-urlencoded'},
                timeout=15,
            )
        except requests.RequestException as exc:
            logger.warning('Could not reach Xero to revoke access: %s', exc)
            return False
        if response.status_code != 200:
            logger.warning(
                'Xero refused to revoke access: %s (%s)',
                response.status_code, error_summary(response),
            )
            return False
        return True

    def remove_organisation(self):
        """Remove this app's access to this connection's organisation only.

        ``revoke_refresh_token`` removes every organisation that the Xero
        user connected, so with two accounts it would stop both. Returns
        True when Xero confirms.
        """
        try:
            self._ensure_valid_token()
            headers = {'Authorization': f'Bearer {self.connection.access_token}'}
            for tenant in self.get_tenant_connections(self.connection.access_token):
                if tenant.get('tenantId') == self.connection.xero_tenant_id:
                    response = requests.delete(
                        f"{XERO_CONNECTIONS_URL}/{tenant['id']}", headers=headers, timeout=15)
                    return response.status_code in (200, 204)
            return True  # Removed in Xero already.
        except (XeroAPIError, requests.RequestException, KeyError, ValueError) as exc:
            logger.warning('Could not remove one organisation in Xero: %s', exc)
            return False

    # ── Token management ──

    def _refresh_access_token(self):
        """Refresh the access token using the stored refresh token.

        Refresh tokens rotate on every use, and gunicorn workers, the Celery
        worker and beat can all hold this singleton at once — so the refresh
        is serialised on the connection row and re-read under the lock: if
        another process already refreshed, adopt its token instead of
        burning the rotated refresh token again.

        Only a definitive ``invalid_grant`` deactivates the connection. Any
        other failure (Xero 429/5xx, network blip) is transient — treating
        it as "refresh token expired" used to permanently kill the
        integration on the first identity-endpoint hiccup.
        """
        from django.db import transaction

        from .models import XeroConnection

        try:
            self._refresh_locked(transaction, XeroConnection)
        except _RefreshTokenRejected:
            # Saved after the locked block has closed: the error raised in
            # it rolled back a save made inside, so the page kept saying
            # "Connected" for a connection that no longer works.
            XeroConnection.objects.filter(pk=self.connection.pk).update(is_active=False)
            self.connection.is_active = False
            raise XeroTokenExpiredError('Refresh token expired. Please reconnect to Xero.')

    def _refresh_locked(self, transaction, XeroConnection):
        with transaction.atomic():
            conn = XeroConnection.objects.select_for_update().get(
                pk=self.connection.pk
            )
            # Someone else refreshed while we waited for the lock.
            if (
                conn.access_token != self.connection.access_token
                and not conn.is_token_expired
            ):
                self.connection = conn
                return

            if not conn.refresh_token:
                raise XeroTokenExpiredError(
                    'No refresh token available. Please reconnect.'
                )

            try:
                response = requests.post(
                    XERO_TOKEN_URL,
                    data={
                        'grant_type': 'refresh_token',
                        'refresh_token': conn.refresh_token,
                        'client_id': settings.XERO_CLIENT_ID,
                        'client_secret': settings.XERO_CLIENT_SECRET,
                    },
                    headers={'Content-Type': 'application/x-www-form-urlencoded'},
                    timeout=15,
                )
            except requests.RequestException as exc:
                raise XeroAuthError(
                    f'Could not reach Xero to refresh the token: {exc}'
                ) from exc

            if response.status_code != 200:
                body = response.text or ''
                is_invalid_grant = (
                    response.status_code in (400, 401)
                    and 'invalid_grant' in body
                )
                if is_invalid_grant:
                    self.connection = conn
                    raise _RefreshTokenRejected()
                logger.warning(
                    'Transient Xero token refresh failure: %s (%s)',
                    response.status_code, error_summary(response),
                )
                raise XeroAuthError(
                    f'Xero token refresh failed ({response.status_code}); '
                    'connection kept — will retry.'
                )

            data = response.json()
            now = timezone.now()
            conn.access_token = data['access_token']
            conn.refresh_token = data['refresh_token']
            conn.token_expires_at = now + timezone.timedelta(
                seconds=data.get('expires_in', 1800)
            )
            conn.last_refreshed_at = now
            conn.save(update_fields=[
                'access_token', 'refresh_token', 'token_expires_at',
                'last_refreshed_at',
            ])
            self.connection = conn
        logger.info('Xero access token refreshed successfully')

    def _ensure_valid_token(self):
        """Ensure we have a valid access token, refreshing if needed."""
        if not self.connection.is_connected:
            raise XeroTokenExpiredError('Xero is not connected. Please connect first.')
        if self.connection.is_token_expired:
            self._refresh_access_token()

    # ── API requests ──

    def _api_request(self, method, endpoint, json_data=None, params=None,
                     idempotency_key=None, base=XERO_API_BASE):
        """Make an authenticated request to the Xero API.

        Network failures surface as XeroAPIError so every caller's
        record-the-error path handles them — a raw requests exception used
        to escape push_invoice_to_xero without writing a sync record at
        all, leaving the app claiming a push failed that Xero had actually
        accepted. ``idempotency_key`` (Xero's Idempotency-Key header) makes
        retried POSTs safe: a repeat within 24h returns the original result
        instead of creating a duplicate.
        """
        # A staging copy (core/staging.py) can hold a copy of the live
        # connection. It must not change the yard's real Xero.
        if getattr(settings, 'STAGING', False) and not getattr(settings, 'STAGING_XERO', False):
            raise XeroAPIError('Xero is off on staging. STAGING_XERO=True turns it on (the Xero Demo Company only).')
        self._ensure_valid_token()

        url = f'{base}/{endpoint}'
        headers = {
            'Authorization': f'Bearer {self.connection.access_token}',
            'Xero-Tenant-Id': self.connection.xero_tenant_id,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        if idempotency_key:
            headers['Idempotency-Key'] = idempotency_key

        try:
            _wait_for_pace()
            response = requests.request(
                method, url,
                headers=headers,
                json=json_data,
                params=params,
                timeout=20,
            )

            if response.status_code == 401:
                # Token may have expired between check and request — try once more
                self._refresh_access_token()
                headers['Authorization'] = f'Bearer {self.connection.access_token}'
                _wait_for_pace()
                response = requests.request(
                    method, url,
                    headers=headers,
                    json=json_data,
                    params=params,
                    timeout=20,
                )
        except requests.RequestException as exc:
            raise XeroAPIError(
                f'Network error talking to Xero: {exc}',
            ) from exc

        if response.status_code == 403:
            self._raise_for_forbidden(response)

        if response.status_code >= 400:
            retry_after = None
            if response.status_code == 429:
                try:
                    retry_after = int(response.headers.get('Retry-After', ''))
                except (TypeError, ValueError):
                    retry_after = None
            raise XeroAPIError(
                f'Xero API error: {response.status_code} ({error_summary(response)})',
                status_code=response.status_code,
                response_body=error_summary(response),
                retry_after=retry_after,
            )

        if response.status_code == 204 or not response.content:
            return {}
        return response.json()

    def _raise_for_forbidden(self, response):
        """Explain a 403 from Xero, and stop using a dead connection.

        Xero answers 403 "AuthenticationUnsuccessful" when the
        Xero-Tenant-Id is not an organisation the token may use. The token
        refreshes without error, so the connection looked fine, and every
        push failed with a bare "403". Xero's connections list says which
        case it is.
        """
        detail = error_summary(response)
        conn = self.connection
        name = conn.xero_tenant_name or 'the connected organisation'
        try:
            tenants = self.get_tenant_connections(conn.access_token)
        except (XeroAPIError, requests.RequestException, ValueError):
            tenants = None

        if tenants is not None and not any(
            isinstance(t, dict) and t.get('tenantId') == conn.xero_tenant_id
            for t in tenants
        ):
            from .models import XeroConnection

            XeroConnection.objects.filter(pk=conn.pk).update(is_active=False)
            conn.is_active = False
            logger.warning(
                'Xero organisation %s is no longer connected; marked the '
                'connection inactive (%s)', conn.xero_tenant_id, detail,
            )
            raise XeroOrganisationAccessError(
                f'EquiTab no longer has access to the Xero organisation '
                f'"{name}". Connect to Xero again in Settings, then push again.',
                status_code=403,
                response_body=detail,
            )

        raise XeroAPIError(
            f'Xero refused access to "{name}" (403: {detail}). The Xero user '
            'who connected EquiTab may not have the Standard or Adviser role in '
            'this organisation. In Settings, disconnect Xero and connect again '
            'as a user with that role.',
            status_code=403,
            response_body=detail,
        )

    # ── Contacts ──

    def find_contact_by_name(self, name):
        """The contact with this name (contacts.same_name), or None."""
        named = self._contacts_exactly(name) or self.contacts_named(name)
        return named[0] if named else None

    def contacts_named(self, name):
        """Every contact that is ``name``, the exact name first."""
        from core.yardman_import import owner_key

        from .contacts import pick

        found = {c['ContactID']: c for c in self._contacts_exactly(name)}
        for contact in self.search_contacts(owner_key(name)):
            found.setdefault(contact['ContactID'], contact)
        return pick(name, list(found.values()))

    def search_contacts(self, text):
        """The contacts with ``text`` in the name or the email address (the
        first 100)."""
        if not text.strip():
            return []
        return self._api_request(
            'GET', 'Contacts', params={'searchTerm': text.strip(), 'page': 1}).get('Contacts') or []

    def get_contact(self, contact_id):
        rows = self._api_request('GET', f'Contacts/{contact_id}').get('Contacts') or []
        return rows[0] if rows else None

    def _contacts_exactly(self, name):
        # Xero API filtering uses == for exact match
        safe_name = name.replace('"', '\\"')
        data = self._api_request(
            'GET', 'Contacts',
            params={'where': f'Name=="{safe_name}"'},
        )
        return data.get('Contacts') or []

    def create_contact(self, contact_data):
        """Create a new contact in Xero.

        contact_data should include: Name, EmailAddress, and Address fields.
        Returns the created contact dict.
        """
        data = self._api_request('POST', 'Contacts', json_data=contact_data)
        contacts = data.get('Contacts', [])
        if not contacts:
            raise XeroAPIError('No contact returned from Xero after creation')
        return contacts[0]

    # ── Invoices ──

    def create_invoice(self, invoice_data, idempotency_key=None):
        """Create an invoice in Xero.

        invoice_data should be a Xero-compatible invoice dict.
        Returns the created invoice dict.
        """
        data = self._api_request(
            'POST', 'Invoices', json_data=invoice_data,
            idempotency_key=idempotency_key,
        )
        invoices = data.get('Invoices', [])
        if not invoices:
            raise XeroAPIError('No invoice returned from Xero after creation')
        return invoices[0]

    def get_invoice(self, xero_invoice_id):
        """Fetch a single invoice from Xero by ID."""
        data = self._api_request('GET', f'Invoices/{xero_invoice_id}')
        invoices = data.get('Invoices', [])
        if not invoices:
            raise XeroAPIError(f'Invoice {xero_invoice_id} not found in Xero')
        return invoices[0]

    # ── Client credit (xero_integration/credits.py) ──

    def open_credits(self, endpoint, contact_ids=()):
        """Every overpayment, prepayment or credit note with credit left.

        ``endpoint``: Overpayments, Prepayments or CreditNotes. A page
        number makes Xero send each one with its Allocations.
        """
        for contact_id in contact_ids or ['']:
            where = 'Status=="AUTHORISED"'
            if contact_id:
                where += f' AND Contact.ContactID==guid("{contact_id}")'
            yield from self._credit_pages(endpoint, where)

    def _credit_pages(self, endpoint, where):
        page = 1
        while True:
            data = self._api_request('GET', endpoint, params={'where': where, 'page': page})
            batch = data.get(endpoint) or []
            yield from batch
            if len(batch) < 100:
                return
            page += 1

    def sales_invoices(self, since, contact_ids=()):
        """Every approved or paid sales invoice from ``since`` on."""
        params = {
            'where': f'Type=="ACCREC" AND Date>=DateTime({since.year},{since.month},{since.day})',
            'Statuses': 'AUTHORISED,PAID',
        }
        if contact_ids:
            params['ContactIDs'] = ','.join(contact_ids)
        page = 1
        while True:
            batch = self._api_request('GET', 'Invoices', params={**params, 'page': page}).get('Invoices') or []
            yield from batch
            if len(batch) < 100:
                return
            page += 1

    def get_credit(self, endpoint, xero_id):
        rows = self._api_request('GET', f'{endpoint}/{xero_id}').get(endpoint) or []
        return rows[0] if rows else None

    # ── Payroll (UK) ──
    # docs/OWNERS_AND_STAFF_FEEDBACK_PLAN.md, 5. Only what the timesheets
    # need is kept from each answer: an employee's NI number, address and
    # date of birth are in Xero's answer and are dropped at once.

    def _payroll(self, method, endpoint, **kwargs):
        return self._api_request(method, endpoint, base=XERO_PAYROLL_BASE, **kwargs)

    def payroll_employees(self):
        """Every employee in Xero Payroll: [{id, name, calendar}], A to Z."""
        employees, page = [], 1
        while True:
            data = self._payroll('GET', 'Employees', params={'page': page})
            batch = data.get('employees') or []
            for row in batch:
                if not isinstance(row, dict) or not row.get('employeeID'):
                    continue
                if row.get('endDate'):
                    continue  # Left: no more timesheets.
                name = ' '.join(part for part in (row.get('firstName'), row.get('lastName')) if part)
                employees.append({
                    'id': row['employeeID'], 'name': name or 'No name',
                    'calendar': row.get('payrollCalendarID') or '',
                })
            pagination = data.get('pagination') or {}
            if not batch or page >= int(pagination.get('pageCount') or 1):
                break
            page += 1
        return sorted(employees, key=lambda e: e['name'].lower())

    def payroll_earnings_rates(self):
        """The pay items for hours: [{id, name}]."""
        data = self._payroll('GET', 'EarningsRates')
        rates = []
        for row in data.get('earningsRates') or []:
            if isinstance(row, dict) and row.get('earningsRateID'):
                rates.append({'id': row['earningsRateID'], 'name': row.get('name') or 'No name',
                              'type': row.get('rateType') or ''})
        return rates

    def payroll_calendar(self, calendar_id):
        """A pay calendar: {type, start} (the start of its current period)."""
        data = self._payroll('GET', f'PayRunCalendars/{calendar_id}')
        row = data.get('payRunCalendar') or {}
        return {'type': row.get('calendarType') or '', 'start': (row.get('periodStartDate') or '')[:10]}

    def payroll_timesheets(self, employee_id, start, end):
        """The timesheets of an employee that start on ``start``."""
        data = self._payroll('GET', 'Timesheets', params={
            'filter': f'employeeId=={employee_id}', 'startDate': start.isoformat(), 'endDate': end.isoformat(),
        })
        return [row for row in data.get('timesheets') or [] if isinstance(row, dict)
                and (row.get('startDate') or '')[:10] == start.isoformat()]

    def payroll_timesheet_lines(self, timesheet_id):
        """The lines of a timesheet. The list of timesheets does not have them."""
        data = self._payroll('GET', f'Timesheets/{timesheet_id}')
        lines = (data.get('timesheet') or {}).get('timesheetLines') or []
        return [line for line in lines if isinstance(line, dict) and line.get('timesheetLineID')]

    def create_timesheet(self, body, idempotency_key=None):
        data = self._payroll('POST', 'Timesheets', json_data=body, idempotency_key=idempotency_key)
        sheet = data.get('timesheet')
        if not sheet:
            raise XeroAPIError('No timesheet returned from Xero after creation')
        return sheet

    def add_timesheet_line(self, timesheet_id, line, idempotency_key=None):
        data = self._payroll('POST', f'Timesheets/{timesheet_id}/Lines', json_data=line,
                             idempotency_key=idempotency_key)
        return data.get('timesheetLine') or {}

    def delete_timesheet(self, timesheet_id):
        self._payroll('DELETE', f'Timesheets/{timesheet_id}')

    def delete_timesheet_line(self, timesheet_id, line_id):
        self._payroll('DELETE', f'Timesheets/{timesheet_id}/Lines/{line_id}')
