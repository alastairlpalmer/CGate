from datetime import timedelta

from django.db import models
from django.utils import timezone

from core.fields import EncryptedTextField
from organisations.fields import organisation_key, unique_in_yard
from organisations.managers import OrgScopedManager
from organisations.yard_settings import OneRowForEachYard, one_row_for_each_organisation


class XeroConnection(OneRowForEachYard, models.Model):
    """The yard's Xero OAuth2 connection: one row for each yard
    (organisations/yard_settings.py)."""

    organisation = organisation_key()
    objects = OrgScopedManager()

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

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Xero Connection'
        constraints = [one_row_for_each_organisation('xeroconnection')]

    def __str__(self):
        if self.is_active:
            return f'Connected to {self.xero_tenant_name}'
        return 'Not connected'

    @classmethod
    def get_connection(cls):
        """The current yard's row, made empty if it has none."""
        return cls.current()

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
    """Maps a LivMan Owner to a Xero Contact."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    owner = models.OneToOneField(
        'core.Owner',
        on_delete=models.CASCADE,
        related_name='xero_contact',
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
        constraints = [unique_in_yard('xero_contact_id', name='xerocontact_id_unique_in_yard')]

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
