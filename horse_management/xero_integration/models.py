from datetime import timedelta

from django.db import models
from django.utils import timezone

from core.fields import EncryptedTextField
from organisations.fields import organisation_key, unique_in_yard, yard_or_default_id
from organisations.managers import OrgScopedManager
from organisations.yard_settings import OneRowForEachYard


class XeroConnection(OneRowForEachYard, models.Model):
    """A Xero OAuth2 connection. One row for the yard's main business
    (organisations/yard_settings.py), and one for each other business it
    invoices through (core.BillingBusiness).

    The code that works on an invoice takes ``for_business(invoice.business)``.
    ``get_connection()`` is the main business's.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    # Empty: the yard's main business.
    business = models.OneToOneField(
        'core.BillingBusiness', null=True, blank=True, on_delete=models.CASCADE, related_name='xero_connection',
        editable=False,
    )

    # Encrypted at rest. The refresh token in particular is a long-lived
    # bearer credential for the yard's Xero accounting data, so it must not
    # sit in plain text in a database backup. See core/encryption.py.
    access_token = EncryptedTextField(blank=True)
    refresh_token = EncryptedTextField(blank=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    xero_tenant_id = models.CharField(max_length=100, blank=True)
    xero_tenant_name = models.CharField(max_length=200, blank=True)
    connected_at = models.DateTimeField(null=True, blank=True)
    last_refreshed_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=False)

    # OAuth state parameter for CSRF protection during flow
    oauth_state = models.CharField(max_length=128, blank=True)

    # Payroll (UK): the pay item the hours go to in Xero ("Ordinary hours").
    payroll_earnings_rate_id = models.CharField(max_length=100, blank=True, default='', db_default='')
    payroll_earnings_rate_name = models.CharField(max_length=200, blank=True, default='', db_default='')

    # The read of every client's payments (credits.sync_client_credits):
    # when it last finished, the names with payments that match no owner,
    # and since when one is running (one at a time).
    payments_read_at = models.DateTimeField(null=True, blank=True, editable=False)
    unmatched_names = models.JSONField(null=True, blank=True, editable=False)
    # When the list of invoices that EquiTab does not know was last complete
    # (XeroFoundInvoice).
    found_read_at = models.DateTimeField(null=True, blank=True, editable=False)
    reading_since = models.DateTimeField(null=True, blank=True, editable=False)

    # Timesheets go to this account. None marked: the main business's.
    used_for_payroll = models.BooleanField(default=False, db_default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Xero Connection'
        constraints = [
            models.UniqueConstraint(
                fields=['organisation'], condition=models.Q(business__isnull=True),
                name='xeroconnection_one_main_for_each_yard',
            ),
        ]

    def __str__(self):
        if self.is_active:
            return f'Connected to {self.xero_tenant_name}'
        return 'Not connected'

    @classmethod
    def get_connection(cls):
        """The row of the yard's main business, made empty if it has none."""
        return cls.current()

    @classmethod
    def current(cls):
        row, _ = cls._default_manager.get_or_create(organisation_id=yard_or_default_id(), business=None)
        return row

    def save(self, *args, **kwargs):
        if self.business_id is None:
            return super().save(*args, **kwargs)
        # Not the yard's one row: OneRowForEachYard must not replace it.
        return models.Model.save(self, *args, **kwargs)

    @classmethod
    def for_business(cls, business):
        """The row of ``business`` (None: the main one), made empty if it has none."""
        if business is None:
            return cls.get_connection()
        row, _ = cls._default_manager.get_or_create(organisation_id=business.organisation_id, business=business)
        return row

    @classmethod
    def connected(cls):
        """The yard's working connections, the main business's first."""
        rows = cls._default_manager.filter(organisation_id=yard_or_default_id(), is_active=True)
        return sorted(
            (c for c in rows.select_related('business') if c.is_connected), key=lambda c: c.business_id or 0,
        )

    @classmethod
    def account_names(cls):
        """``{business id: Xero account name}`` (None: the main one). Empty
        for a yard with one account: its screens do not name it."""
        rows = list(cls._default_manager.filter(
            organisation_id=yard_or_default_id()).select_related('business'))
        if len(rows) < 2:
            return {}
        from invoicing.businesses import name_of
        return {c.business_id: c.xero_tenant_name or name_of(c.business) for c in rows}

    @classmethod
    def for_payroll(cls):
        """The account that timesheets go to."""
        chosen = cls._default_manager.filter(
            organisation_id=yard_or_default_id(), used_for_payroll=True).first()
        return chosen or cls.get_connection()

    @property
    def tenant_ids(self):
        """The Xero organisation ids of this connection's links. A link from
        before links kept their organisation has '': it is the main one's."""
        return [self.xero_tenant_id] if self.business_id else ['', self.xero_tenant_id]

    # A read takes a minute or two. A worker that died does not block the
    # next read for longer than this.
    READ_TIMEOUT = timedelta(minutes=30)

    @property
    def is_reading(self):
        return bool(self.reading_since) and timezone.now() - self.reading_since < self.READ_TIMEOUT

    def claim_read(self) -> bool:
        """Start a read of every payment. False when one is running."""
        now = timezone.now()
        self.reading_since = now
        return bool(type(self)._default_manager.filter(pk=self.pk).filter(
            models.Q(reading_since=None) | models.Q(reading_since__lte=now - self.READ_TIMEOUT)
        ).update(reading_since=now))

    def end_read(self):
        self.reading_since = None
        type(self)._default_manager.filter(pk=self.pk).update(reading_since=None)

    def record_read(self, unmatched):
        self.payments_read_at, self.unmatched_names = timezone.now(), unmatched
        type(self)._default_manager.filter(pk=self.pk).update(
            payments_read_at=self.payments_read_at, unmatched_names=unmatched)

    def name_matched(self, name):
        """Staff linked this name to an owner: take it off the list."""
        if name in (self.unmatched_names or ()):
            self.unmatched_names = [n for n in self.unmatched_names if n != name]
            type(self)._default_manager.filter(pk=self.pk).update(unmatched_names=self.unmatched_names)

    @property
    def is_token_expired(self):
        if not self.token_expires_at:
            return True
        return timezone.now() >= self.token_expires_at

    @property
    def is_refresh_expired(self):
        """Refresh tokens expire after 60 days."""
        if not self.connected_at and not self.last_refreshed_at:
            return True
        last_activity = self.last_refreshed_at or self.connected_at
        return timezone.now() > last_activity + timedelta(days=60)

    @property
    def is_connected(self):
        return self.is_active and bool(self.refresh_token) and not self.is_refresh_expired

    @property
    def has_payroll(self):
        """True when the connection may send timesheets to Xero Payroll."""
        from .client import token_scopes
        return self.is_connected and 'payroll.timesheets' in token_scopes(self.access_token)


class XeroContactMapping(models.Model):
    """Maps a LivMan Owner to a Xero Contact: one in each Xero organisation."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    owner = models.ForeignKey(
        'core.Owner',
        on_delete=models.CASCADE,
        related_name='xero_contacts',
    )
    xero_contact_id = models.CharField(max_length=100)
    xero_contact_name = models.CharField(max_length=200)
    # The Xero organisation the contact is in. A contact ID from another
    # organisation is no use for a push, so connecting to a different
    # organisation clears these mappings (views.xero_callback).
    xero_tenant_id = models.CharField(max_length=100, blank=True, default='', db_default='')
    last_synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Xero Contact Mapping'
        constraints = [
            unique_in_yard('xero_contact_id', name='xerocontact_id_unique_in_yard'),
            unique_in_yard('owner', 'xero_tenant_id', name='xerocontact_one_for_each_account'),
        ]

    def __str__(self):
        return f'{self.owner} → {self.xero_contact_name}'


class XeroInvoiceSync(models.Model):
    """Tracks the sync state of an invoice with Xero."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class SyncStatus(models.TextChoices):
        NOT_PUSHED = 'not_pushed', 'Not Pushed'
        PUSHED = 'pushed', 'Pushed to Xero'
        PAID_IN_XERO = 'paid_in_xero', 'Paid in Xero'
        ERROR = 'error', 'Error'

    IN_XERO = (SyncStatus.PUSHED, SyncStatus.PAID_IN_XERO)

    invoice = models.OneToOneField(
        'invoicing.Invoice',
        on_delete=models.CASCADE,
        related_name='xero_sync',
    )
    xero_invoice_id = models.CharField(max_length=100, blank=True)
    xero_invoice_number = models.CharField(max_length=100, blank=True)
    sync_status = models.CharField(
        max_length=20,
        choices=SyncStatus.choices,
        default=SyncStatus.NOT_PUSHED,
    )
    # Xero's own word for the invoice's state (DRAFT, SUBMITTED, AUTHORISED,
    # PAID), from the push and from each check. Empty: not checked since this
    # field was added.
    xero_status = models.CharField(max_length=20, blank=True, default='', db_default='', editable=False)
    last_pushed_at = models.DateTimeField(null=True, blank=True)
    last_status_check_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    # The Xero organisation the invoice was pushed to.
    xero_tenant_id = models.CharField(max_length=100, blank=True, default='', db_default='')
    # Part of the Idempotency-Key. It goes up when Xero has given a final
    # answer that a new push must not replay: the draft was deleted or
    # voided in Xero, or Xero refused the push (4xx). See idempotency_key.
    push_round = models.PositiveIntegerField(default=0, db_default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Xero Invoice Sync'

    # The words that Xero's own screens use.
    XERO_LABELS = {
        'DRAFT': 'Draft in Xero',
        'SUBMITTED': 'Awaiting approval in Xero',
        'AUTHORISED': 'Awaiting payment in Xero',
        'PAID': 'Paid in Xero',
    }

    @property
    def xero_label(self):
        """Where the invoice is in Xero, or '' when it is not there."""
        if self.sync_status == self.SyncStatus.PAID_IN_XERO:
            return self.XERO_LABELS['PAID']
        if self.sync_status == self.SyncStatus.PUSHED:
            return self.XERO_LABELS.get(self.xero_status, 'In Xero')
        return ''

    @staticmethod
    def idempotency_key(invoice_pk, push_round):
        """Xero's Idempotency-Key for one push of an invoice.

        Round 0 keeps the key used before rounds existed, so a retry of a
        push made by older code still matches it.
        """
        key = f'yardway-invoice-{invoice_pk}'
        return key if not push_round else f'{key}-{push_round}'

    def __str__(self):
        return f'{self.invoice.invoice_number} — {self.get_sync_status_display()}'


class XeroFoundInvoice(models.Model):
    """A client's invoice in Xero that EquiTab did not make, paid or not.

    A copy for the Bulk invoices page, so that staff do not bill the same
    days twice. Each read of an account writes it again (found.py). Xero has
    no livery dates on an invoice, so this is a hint and not a rule.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    owner = models.ForeignKey('core.Owner', on_delete=models.CASCADE, related_name='xero_found_invoices')
    # Whose Xero account it is in. Empty: the yard's main business.
    business = models.ForeignKey('core.BillingBusiness', null=True, blank=True, on_delete=models.CASCADE, related_name='+')
    xero_id = models.CharField(max_length=100)
    number = models.CharField(max_length=100, blank=True)
    reference = models.CharField(max_length=255, blank=True)
    date = models.DateField()
    total = models.DecimalField(max_digits=10, decimal_places=2)
    is_paid = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date', '-pk']
        constraints = [unique_in_yard('xero_id', name='xerofoundinvoice_id_unique_in_yard')]

    def __str__(self):
        return f'{self.number} in Xero'


class XeroEmployeeMapping(models.Model):
    """A member of staff and their employee in Xero Payroll (UK). Only
    the id, the name and the pay calendar: the NI number and the rest
    stay in Xero."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    staff = models.OneToOneField(
        'staff.StaffMember', on_delete=models.CASCADE, related_name='xero_employee',
    )
    xero_employee_id = models.CharField(max_length=100)
    xero_employee_name = models.CharField(max_length=200, blank=True)
    payroll_calendar_id = models.CharField(max_length=100, blank=True)
    xero_tenant_id = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.staff} -> {self.xero_employee_name}'


class XeroTimesheetPush(models.Model):
    """One person's month sent to Xero Payroll: what EquiTab made there, so
    a second send can take it away first (staff/xero_payroll.py)."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        SENT = 'sent', 'Sent'
        FAILED = 'failed', 'Failed'

    staff = models.ForeignKey('staff.StaffMember', on_delete=models.CASCADE, related_name='xero_pushes')
    month = models.DateField(help_text='The first day of the month.')
    status = models.CharField(max_length=10, choices=Status.choices)
    error_message = models.CharField(max_length=500, blank=True)
    # [{"timesheet": id, "created": true|false, "lines": [line ids]}]
    made = models.JSONField(default=list, blank=True)
    hours = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    push_round = models.PositiveIntegerField(default=0)
    xero_tenant_id = models.CharField(max_length=100, blank=True)
    pushed_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['staff', 'month'], name='xero_timesheetpush_once'),
        ]

    def __str__(self):
        return f'{self.staff} {self.month:%B %Y}: {self.status}'
