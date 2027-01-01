"""
Invoice models — moved from core app.

Uses db_table to keep original table names, avoiding database migration changes.
"""

from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone
from django.utils.formats import date_format
from simple_history.models import HistoricalRecords
from organisations.fields import organisation_key, unique_in_yard
from organisations.managers import OrgScopedManager, OrgScopedManagerMixin


class Invoice(models.Model):
    """Invoice for an owner covering a billing period."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        SENT = 'sent', 'Sent to owner'
        PAID = 'paid', 'Paid'
        OVERDUE = 'overdue', 'Overdue'
        CANCELLED = 'cancelled', 'Cancelled'
        # A draft that somebody closed with nothing owed (invoicing/closing.py).
        CLOSED = 'closed', 'Closed'

    # In no total: nobody owes these, and nobody paid them.
    NOT_OWED = (Status.CANCELLED, Status.CLOSED)

    class SentHow(models.TextChoices):
        EMAIL = 'email', 'By email'
        HAND = 'hand', 'Marked by hand'
        PAYMENT = 'payment', 'Not sent: a payment opened it'

    owner = models.ForeignKey(
        'core.Owner',
        on_delete=models.PROTECT,
        related_name='invoices'
    )
    # Who the invoice is from, and whose Xero account it goes to. Empty: the
    # yard's main business. Change it with invoicing.businesses.change_business.
    business = models.ForeignKey(
        'core.BillingBusiness', null=True, blank=True, on_delete=models.PROTECT, related_name='invoices', editable=False,
    )
    invoice_number = models.CharField(max_length=50)
    # Set when the owner is billed one invoice per horse
    # (Owner.invoice_per_horse); empty on an invoice for all their horses.
    horse = models.ForeignKey(
        'core.Horse',
        on_delete=models.PROTECT,
        related_name='invoices',
        null=True,
        blank=True,
    )
    period_start = models.DateField()
    period_end = models.DateField()
    subtotal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    # VAT rate is snapshotted from BusinessSettings at creation so changing
    # the setting never silently rewrites historical invoices.
    vat_rate = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    vat_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00')
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    customer_reference = models.CharField(
        'Purchase order or reference',
        max_length=50,
        blank=True,
        help_text="The customer's PO number or reference. Printed on the invoice and sent to Xero.",
    )
    payment_terms_days = models.PositiveIntegerField(default=30)
    due_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    # How a draft became SENT. A payment recorded on a draft does it too, and
    # then the owner has not had the invoice: the screens say "Open", not
    # "Sent to owner" (ALP, 30 December 2026). Empty: not known.
    sent_how = models.CharField(
        max_length=10, choices=SentHow.choices, blank=True, default='', db_default='', editable=False,
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True, editable=False)
    closed_note = models.CharField(max_length=200, blank=True, default='', db_default='', editable=False)
    # Staff looked at this draft and it is ready to send (invoicing/checking.py).
    # A change to the draft empties it.
    checked_at = models.DateTimeField(null=True, blank=True, editable=False)
    last_overdue_reminder_at = models.DateTimeField(null=True, blank=True)
    # How many overdue reminders have gone out; picks the wording and stops
    # after the final notice (notifications.tasks.send_overdue_invoice_reminders).
    overdue_reminder_count = models.PositiveSmallIntegerField(default=0)
    # Bulk sending is queued through Celery. send_queued_at is the claim
    # (set when queued, cleared when the task finishes either way) so a
    # double-submit cannot email the owner twice; send_error holds the
    # last failure reason so a queued send that fails is not invisible.
    send_queued_at = models.DateTimeField(null=True, blank=True)
    send_error = models.TextField(blank=True)
    # The yard's details as they were when the invoice was issued (sent):
    # name, address, VAT number, bank details. The PDF prints these, so a
    # later change in Settings does not rewrite an invoice already issued.
    # Empty on a draft, which shows the current details.
    issuer = models.JSONField(null=True, blank=True)

    # Who changed what, and when (core/audit.py shows it). send_queued_at
    # is a claim flag set and cleared by every bulk send: tracking it
    # would bury the real changes.
    history = HistoricalRecords(excluded_fields=['send_queued_at', 'sent_how', 'checked_at'])

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(period_end__gte=F('period_start')),
                name='invoice_period_ends_after_start',
            ),
            unique_in_yard('invoice_number', name='invoice_number_unique_in_yard'),
        ]
        db_table = 'core_invoice'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['owner', 'status'], name='invoice_owner_status'),
            # The list's default order, the overdue/aged-debtor/reminder
            # filters, and the finances months (a full scan at 2,600 rows).
            models.Index(fields=['organisation', 'created_at'], name='invoice_yard_created'),
            models.Index(fields=['organisation', 'status', 'due_date'], name='invoice_yard_status_due'),
            models.Index(fields=['organisation', 'period_end'], name='invoice_yard_period_end'),
        ]

    def __str__(self):
        return f"{self.invoice_number} - {self.owner.name}"

    ISSUER_FIELDS = (
        'business_name', 'address', 'phone', 'email', 'website',
        'vat_registration', 'bank_details', 'card_payment_url',
    )
    ISSUED_STATUSES = ('sent', 'overdue', 'paid')

    @property
    def issuing_business(self):
        """The business this invoice is from: BusinessSettings, or a BillingBusiness."""
        from core.models import BusinessSettings

        return self.business or BusinessSettings.get_settings()

    def current_issuer(self):
        """The business's details from Settings now, as stored on an invoice."""
        business = self.issuing_business
        return {field: getattr(business, field, '') or '' for field in self.ISSUER_FIELDS}

    # The owner as billed, kept in the same snapshot at issue. An issued
    # invoice printed the owner's name and address as they are now, so a
    # PDF made again after a move or a sale showed a different addressee.
    BILL_TO_FIELDS = ('name', 'address', 'account_code')

    def issue_snapshot(self):
        """What is kept at issue: the yard's details and the owner's."""
        snapshot = self.current_issuer()
        owner = self.owner
        snapshot['bill_to'] = {field: getattr(owner, field, '') or '' for field in self.BILL_TO_FIELDS}
        return snapshot

    def bill_to_details(self):
        """The owner to print: as issued, or as now on a draft (or an
        invoice issued before this snapshot existed)."""
        owner = self.owner
        details = {field: getattr(owner, field, '') or '' for field in self.BILL_TO_FIELDS}
        kept = (self.issuer or {}).get('bill_to')
        if isinstance(kept, dict):
            details.update({k: v for k, v in kept.items() if k in self.BILL_TO_FIELDS})
        return SimpleNamespace(**details)

    def issuer_details(self):
        """The details to print: as issued, or the current ones on a draft."""
        details = self.current_issuer()
        if self.issuer:
            details.update({k: v for k, v in self.issuer.items() if k in self.ISSUER_FIELDS})
        return SimpleNamespace(**details)

    def save(self, *args, **kwargs):
        # Auto-calculate due date if not set. A draft gets a stand-in date;
        # sending it sets the real one (due_date_if_sent_today).
        if not self.due_date:
            start = timezone.localdate(self.sent_at) if self.sent_at else self.period_end
            self.due_date = start + timedelta(days=self.payment_terms_days)
        if not self.issuer and self.status in self.ISSUED_STATUSES:
            self.issuer = self.issue_snapshot()
            if kwargs.get('update_fields') is not None:
                kwargs['update_fields'] = list(kwargs['update_fields']) + ['issuer']
        super().save(*args, **kwargs)

    @property
    def due_from_sending(self):
        """True for a draft whose days to pay start when it is sent (ALP,
        30 December 2026). They started at the end of the period, so an
        invoice sent late was overdue at once.

        The stored date is then only the stand-in that save() made. A draft
        with any other date has one that a person chose, and keeps it.
        """
        return self.status == self.Status.DRAFT and (
            self.due_date is None
            or self.due_date == self.period_end + timedelta(days=self.payment_terms_days)
        )

    def due_date_if_sent_today(self):
        """The due date to print and to keep when the invoice goes out now."""
        if self.due_from_sending:
            return timezone.localdate() + timedelta(days=self.payment_terms_days)
        return self.due_date

    @property
    def due_label(self):
        """The due date as the screens show it: a date, or for a draft the
        days that start when it is sent."""
        if self.status == self.Status.CLOSED:
            return ''
        if self.due_from_sending:
            days = self.payment_terms_days
            if not days:
                return 'on the day you send it'
            return f"{days} day{'s' if days != 1 else ''} after sending"
        return date_format(self.due_date, 'j M Y') if self.due_date else ''

    @property
    def accounting_reference(self):
        """Reference for Xero: theirs (or the owner's account code), then
        the horse when the invoice is for one horse."""
        parts = [self.customer_reference or getattr(self.owner, 'account_code', '') or '']
        if self.horse_id:
            parts.append(self.horse.name)
        return ' / '.join(part for part in parts if part)

    def recalculate_totals(self):
        """Recalculate invoice totals from line items.

        Line totals are net; VAT is added at the invoice's snapshotted rate.
        """
        self.subtotal = sum(item.line_total for item in self.line_items.all())
        self.vat_amount = (
            self.subtotal * self.vat_rate / Decimal('100')
        ).quantize(Decimal('0.01'))
        self.total = self.subtotal + self.vat_amount
        self.save(update_fields=['subtotal', 'vat_amount', 'total'])

    def mark_as_sent(self, how=SentHow.EMAIL):
        """Mark invoice as sent. Returns False when it was not.

        A conditional update: the email goes out outside any lock, and an
        invoice cancelled (or deleted) in the meantime used to come back as
        SENT here, with its released charges billed again on the next one.

        ``how``: by email, or opened by a payment (the owner has not had it).
        """
        now = timezone.now()
        changes = {
            'status': self.Status.SENT, 'sent_at': now, 'sent_how': how,
            'send_queued_at': None, 'send_error': '',
        }
        if self.status == self.Status.DRAFT:
            # The days to pay start now. A second send keeps the first date.
            changes['due_date'] = self.due_date_if_sent_today()
        updated = Invoice.objects.filter(
            pk=self.pk,
            status__in=[self.Status.DRAFT, self.Status.SENT, self.Status.OVERDUE],
        ).update(**changes)
        if updated:
            self.due_date = changes.get('due_date', self.due_date)
            if not self.issuer:
                self.issuer = self.issue_snapshot()
                Invoice.objects.filter(pk=self.pk, issuer__isnull=True).update(issuer=self.issuer)
            self.status = self.Status.SENT
            self.sent_at = now
            self.sent_how = how
            self.send_queued_at = None
            self.send_error = ''
            # Client credit can cover the whole invoice while it is a draft:
            # once it is sent, there is nothing left to pay.
            if self.total > 0 and self.balance_due <= 0:
                self.refresh_payment_status()
        return bool(updated)

    @property
    def is_send_queued(self):
        """True while a queued send is still in flight."""
        return self.send_queued_at is not None

    @property
    def amount_paid(self):
        """Sum of recorded payments against this invoice.

        A query annotating ``paid_total`` (the live payments' sum) saves the
        SUM query per invoice, for loops over many invoices.
        """
        annotated = getattr(self, 'paid_total', None)
        if annotated is not None:
            return annotated
        return (
            self.payments.aggregate(total=models.Sum('amount'))['total']
            or Decimal('0.00')
        )

    @property
    def payments_breakdown(self):
        """Each payment and credit note, oldest first, as the owner sees them.

        One total hid which instalment paid for what, for example when an
        owner pays monthly by Direct Debit. The invoice page, the PDF, the
        email and the payment page all list these.
        """
        lines = sorted(self.payments.all(), key=lambda p: (p.date, p.created_at))
        payments = [p for p in lines if not p.is_credit_note]
        return {
            'payments': payments,
            'credits': [p for p in lines if p.is_credit_note],
            'received': sum((p.amount for p in payments), Decimal('0.00')),
        }

    @property
    def balance_due(self):
        """What's still owed after recorded payments and credit notes."""
        if self.status == self.Status.CLOSED:
            return Decimal('0.00')
        return self.total - self.amount_paid

    def mark_as_paid(self, method='other', reference=''):
        """Mark invoice as paid, recording a balancing payment.

        The balancing payment keeps the ledger complete when staff use the
        one-click "Mark as Paid" instead of recording each payment — without
        it, amount_paid would disagree with the PAID status.
        """
        balance = self.balance_due
        if balance > 0:
            Payment.objects.create(
                invoice=self,
                date=timezone.localdate(),
                amount=balance,
                method=method,
                reference=reference,
            )
        was_paid = self.status == self.Status.PAID
        self._opened_by_payment()
        self.status = self.Status.PAID
        self.paid_at = timezone.now()
        self.save(update_fields=['status', 'paid_at', 'sent_how'])
        if not was_paid:
            self._tell_paid()

    def _opened_by_payment(self):
        """A draft paid in full: nobody sent it, also after a void opens it."""
        if self.status == self.Status.DRAFT:
            self.sent_how = self.SentHow.PAYMENT

    def _tell_paid(self):
        """Notify the yard once the payment commits (notifications/centre.py)."""
        from notifications import centre
        centre.after_commit(centre.invoice_paid, self)

    def refresh_payment_status(self):
        """Sync status with the payment ledger after a payment is added,
        edited, or deleted.

        - Fully paid → PAID.
        - A payment against a DRAFT promotes it to SENT: it now has money on
          it, so it is no longer a draft. sent_how keeps that nobody sent it.
        - A PAID invoice whose payments no longer cover the total (payment
          deleted) reverts to SENT/OVERDUE by due date.
        - Client credit on a DRAFT leaves it a draft: the app takes the credit
          off by itself, so it does not say that the invoice was issued.
        """
        if self.status in self.NOT_OWED:
            return
        if self.status == self.Status.DRAFT and not self.payments.exclude(
            method=Payment.Method.CREDIT,
        ).exists():
            return
        if self.total > 0 and self.balance_due <= 0:
            if self.status != self.Status.PAID:
                self._opened_by_payment()
                self.status = self.Status.PAID
                self.paid_at = self.paid_at or timezone.now()
                self.save(update_fields=['status', 'paid_at', 'sent_how'])
                self._tell_paid()
        elif self.status == self.Status.PAID:
            self.status = (
                self.Status.OVERDUE
                if self.due_date and timezone.localdate() > self.due_date
                else self.Status.SENT
            )
            self.paid_at = None
            self.save(update_fields=['status', 'paid_at'])
        elif self.status == self.Status.DRAFT and self.amount_paid > 0:
            self.mark_as_sent(how=self.SentHow.PAYMENT)

    def close_when_matched(self):
        """Staff matched a payment to this draft and it covers all of it: it
        is paid, and there is nothing to send. Credit that the app takes off
        by itself leaves a draft (refresh_payment_status)."""
        if self.status == self.Status.DRAFT and not self.is_send_queued and self.total > 0 and self.balance_due <= 0:
            self.mark_as_paid()

    def release_extra_charges(self, *, stays=False):
        """Un-invoice extra charges tied to this invoice so a replacement
        invoice can bill them again.

        Must be called when the invoice is cancelled — otherwise the charges
        stay ``invoiced=True`` pointing at a dead invoice and silently drop
        out of any replacement. Covers both charges whose ``invoice`` FK is
        this invoice and split charges with a line item here but an FK set by
        a co-owner's invoice. Re-billing co-owners already billed on live
        invoices is prevented in ``InvoiceService.get_unbilled_charges``.

        A livery adjustment for this invoice that is not yet billed goes to
        Recently Deleted: the replacement bills those days itself, so the
        adjustment would bill them a second time.

        Returns the number of charges released.

        Client credit on the invoice goes back to the client in the same
        step (invoicing/credit.py). ``stays``: this draft is only made again.
        """
        from .credit import release_from
        release_from(self, stays=stays)

        from billing.models import ExtraCharge
        from core.audit import request_user

        for adjustment in ExtraCharge.objects.filter(adjusts_invoice=self):
            if not adjustment.on_live_invoice:
                adjustment.soft_delete(request_user())

        charge_ids = set(
            self.line_items.exclude(charge=None).values_list('charge_id', flat=True)
        )
        charge_ids |= set(self.extra_charges.values_list('id', flat=True))
        released = ExtraCharge.objects.filter(
            id__in=charge_ids, invoiced=True
        ).update(invoiced=False, invoice=None)
        return released

    @property
    def adjusted_on(self):
        """The number of the live invoice that bills livery this one missed
        (invoicing/adjustments.py), or ''. To bill these days again would
        bill that livery two times."""
        return (
            InvoiceLineItem.objects.filter(charge__adjusts_invoice=self)
            .exclude(invoice__status=self.Status.CANCELLED)
            .values_list('invoice__invoice_number', flat=True).first()
        ) or ''

    @property
    def deletion_blocker(self):
        """Why this invoice cannot be deleted, or '' if it can.

        Only a never-issued draft may be deleted outright. Anything that has
        reached the owner (sent/paid/overdue), has money recorded against
        it, or has a copy in Xero must be cancelled instead so the record
        and its number survive for the audit trail.
        """
        if self.status == self.Status.CLOSED:
            return f"{self.invoice_number} is closed. Reopen it first."
        if self.status != self.Status.DRAFT:
            return (
                f"{self.invoice_number} is {self.status_label.lower()}, "
                "not a draft. Edit it and set the status to Cancelled instead."
            )
        if self.is_send_queued:
            return (
                f"{self.invoice_number} is being emailed right now. Wait for the "
                "send to finish, then cancel it instead."
            )
        # Voided payments too: they are kept for the record, and the
        # database refuses to delete their invoice (on_delete=PROTECT).
        # Client credit is not money for this invoice: a deleted draft gives
        # it back (release_extra_charges).
        if Payment.all_objects.filter(invoice=self).exclude(method=Payment.Method.CREDIT).exists():
            return (
                f"{self.invoice_number} has payments recorded against it. "
                "Remove them first, or cancel the invoice instead."
            )
        adjusted_on = self.adjusted_on
        if adjusted_on:
            return (
                f"{adjusted_on} bills livery that {self.invoice_number} missed. "
                f"Delete or cancel {adjusted_on} first."
            )
        try:
            sync = self.xero_sync
        except ObjectDoesNotExist:
            sync = None
        if sync is not None and sync.xero_invoice_id:
            return (
                f"{self.invoice_number} has been pushed to Xero "
                f"({sync.xero_invoice_number or sync.xero_invoice_id}). "
                "Cancel it here and void it in Xero instead of deleting it."
            )
        return ''

    @property
    def can_be_deleted(self):
        """True for a draft that was never issued, paid against or pushed."""
        return not self.deletion_blocker

    @property
    def is_overdue(self):
        """Check if invoice is overdue."""
        if self.status in (self.Status.PAID, *self.NOT_OWED):
            return False
        if not self.due_date or self.due_from_sending:
            return False
        return timezone.localdate() > self.due_date

    @property
    def status_label(self):
        """The status word the lists show.

        A draft past its due date was never sent, so it stays "Draft", not
        "Overdue": nobody owes it yet, and it can still be deleted. The
        lists show ``draft_due_passed`` as a separate warning line.
        """
        if self.status == self.Status.DRAFT:
            return 'Draft'
        if self.is_overdue:
            return 'Overdue'
        if self.status == self.Status.SENT and self.not_sent_to_owner:
            return 'Open'
        return self.get_status_display()

    @property
    def not_sent_to_owner(self):
        """True for an open invoice that nobody sent: a payment recorded on
        the draft opened it. The lists show it as "Not sent to owner"."""
        return (
            self.status in (self.Status.SENT, self.Status.OVERDUE)
            and self.sent_how == self.SentHow.PAYMENT
        )

    @property
    def draft_due_passed(self):
        """True for a draft that is still here after the days to pay, counted
        from the end of its period (or after the date that a person chose).
        The lists show it as "Not sent · late"."""
        return (
            self.status == self.Status.DRAFT
            and self.due_date is not None
            and timezone.localdate() > self.due_date
        )

    @property
    def status_badge_class(self):
        """The badge class that goes with ``status_label``."""
        if self.status == self.Status.PAID:
            return 'badge-success'
        if self.status in self.NOT_OWED:
            return 'badge-neutral'
        if self.status == self.Status.DRAFT:
            return 'badge-info'
        if self.status == self.Status.OVERDUE or self.is_overdue:
            return 'badge-danger'
        return 'badge-warning'


class InvoiceLineItem(models.Model):
    """Individual line item on an invoice."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class LineType(models.TextChoices):
        LIVERY = 'livery', 'Livery'
        VET = 'vet', 'Veterinary'
        FARRIER = 'farrier', 'Farrier'
        VACCINATION = 'vaccination', 'Vaccination'
        FEED = 'feed', 'Feed'
        TRAINING = 'training', 'Training'
        OTHER = 'other', 'Other'

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='line_items'
    )
    horse = models.ForeignKey(
        'core.Horse',
        on_delete=models.PROTECT,
        related_name='invoice_items',
        null=True,
        blank=True
    )
    placement = models.ForeignKey(
        'core.Placement',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='invoice_items'
    )
    charge = models.ForeignKey(
        'billing.ExtraCharge',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='invoice_items'
    )
    line_type = models.CharField(
        max_length=20,
        choices=LineType.choices,
        default=LineType.LIVERY
    )
    description = models.CharField(max_length=500)
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    line_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    share_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('100.00'),
        help_text="Ownership share % at time of invoicing"
    )

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gte=0), name='lineitem_quantity_not_negative'),
            models.CheckConstraint(condition=Q(unit_price__gte=0), name='lineitem_unit_price_not_negative'),
        ]
        db_table = 'core_invoicelineitem'
        ordering = ['line_type', 'description']

    def __str__(self):
        return f"{self.description}: £{self.line_total}"

    @property
    def description_with_horse(self):
        """The line's text with the horse's name in front: "Avicii: Farrier -
        Full Set". The invoice PDF and page put the lines under each horse's
        name, so their text leaves it out. Xero shows a flat list, where five
        "Grass livery … 31 days" lines could not be told apart (Dev board,
        "Horse name on Xero invoice")."""
        horse = self.horse if self.horse_id else None
        if horse is None or self.description.startswith(horse.name):
            return self.description
        return f'{horse.name}: {self.description}'

    def save(self, *args, **kwargs):
        # Auto-calculate line total unless explicitly provided
        if self.line_total is None:
            self.line_total = (self.quantity * self.unit_price).quantize(Decimal('0.01'))
        super().save(*args, **kwargs)


# Condition for a join from Invoice to its payments that leaves voided
# ones out, for example Sum('payments__amount', filter=LIVE_PAYMENTS).
LIVE_PAYMENTS = models.Q(payments__voided_at__isnull=True)


class LivePaymentManager(OrgScopedManagerMixin, models.Manager):
    """Hides voided payments, so balances and totals ignore them.
    Only the current yard's payments (organisations/managers.py)."""

    def get_queryset(self):
        return super().get_queryset().filter(voided_at__isnull=True)


class Payment(models.Model):
    """A payment (possibly partial) recorded against an invoice.

    A payment entered by mistake is voided, not deleted: it stays on the
    invoice, struck through, with who voided it and why. ``objects`` hides
    voided payments; joins from Invoice (``Sum('payments__amount')``) must
    filter them out themselves, with ``LIVE_PAYMENTS``.
    """

    organisation = organisation_key()

    class Method(models.TextChoices):
        BANK_TRANSFER = 'bank_transfer', 'Bank Transfer'
        CASH = 'cash', 'Cash'
        CARD = 'card', 'Card'
        CHEQUE = 'cheque', 'Cheque'
        XERO = 'xero', 'Paid in Xero'
        OTHER = 'other', 'Other'
        # A credit note reduces what is owed without money changing hands
        # (invoicing.services.issue_credit_note). It has its own number.
        CREDIT_NOTE = 'credit_note', 'Credit note'
        # Paid by the owner from the payment link, through the yard's
        # connected account (payments app, docs/payments/PAYMENT_PORTAL_PLAN.md).
        ONLINE = 'online', 'Paid online'
        # Money the client paid before, taken off this invoice
        # (ClientCredit, invoicing/credit.py). Not money received again.
        CREDIT = 'credit', 'Client credit'

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,  # an invoice with payments is never deleted
        related_name='payments'
    )
    date = models.DateField()
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    method = models.CharField(
        max_length=20,
        choices=Method.choices,
        default=Method.BANK_TRANSFER,
    )
    reference = models.CharField(
        max_length=100,
        blank=True,
        help_text="e.g. bank reference or cheque number"
    )
    credit_note_number = models.CharField(max_length=20, null=True, blank=True, editable=False)
    # A payment brought in from Xero (xero_integration.services): its
    # PaymentID, so the nightly check records each one once.
    xero_payment_id = models.CharField(max_length=50, null=True, blank=True, editable=False)
    # A payment taken online (payments app): the provider's id of the
    # payment (Stripe: the PaymentIntent), so each one is recorded once,
    # and the fees that came off it, for the yard's bookkeeper.
    provider_payment_id = models.CharField(max_length=255, null=True, blank=True, editable=False)
    provider_fee = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, editable=False)
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, editable=False)
    # The one-time token of the form that recorded this payment. The same
    # form sent twice (a lost reply, then Save again) records one payment.
    form_token = models.CharField(max_length=36, null=True, blank=True, unique=True, editable=False)
    # The client credit this payment uses, how much of it Xero has allocated
    # to the invoice too, and whether the payment came from that allocation.
    credit = models.ForeignKey(
        'invoicing.ClientCredit', null=True, blank=True, editable=False,
        on_delete=models.PROTECT, related_name='uses',
    )
    credit_confirmed = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'), db_default=Decimal('0.00'), editable=False,
    )
    credit_from_xero = models.BooleanField(default=False, db_default=False, editable=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    voided_at = models.DateTimeField(null=True, blank=True, editable=False)
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, editable=False,
        on_delete=models.SET_NULL, related_name='+',
    )
    void_reason = models.CharField(max_length=255, blank=True, editable=False)

    objects = LivePaymentManager()
    all_objects = OrgScopedManager()

    # Every change, voids included, with the user who made it.
    history = HistoricalRecords()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name='payment_amount_positive'),
            unique_in_yard('credit_note_number', name='payment_credit_note_unique_in_yard'),
            unique_in_yard('xero_payment_id', name='payment_xero_id_unique_in_yard'),
            unique_in_yard('provider_payment_id', name='payment_provider_id_unique_in_yard'),
        ]
        ordering = ['-date', '-created_at']
        # Reconciliation, finances and the money widget filter by date.
        indexes = [models.Index(fields=['organisation', 'date'], name='payment_yard_date')]

    def __str__(self):
        return f"£{self.amount} against {self.invoice.invoice_number} on {self.date}"

    @property
    def is_credit_note(self):
        return self.method == self.Method.CREDIT_NOTE

    @property
    def owner_label(self):
        """What the owner reads next to the date: the reference, or how it
        was paid when there is no reference. An online payment's reference
        is the provider's long id, which means nothing to an owner."""
        if self.method == self.Method.ONLINE:
            return self.get_method_display()
        reference = self.reference.strip()
        if reference:
            return reference
        return '' if self.method == self.Method.OTHER else self.get_method_display()

    @property
    def is_voided(self):
        return self.voided_at is not None

    def void(self, user, reason):
        """Take this payment out of the balance, keeping the record."""
        self.voided_at = timezone.now()
        self.voided_by = user if getattr(user, 'is_authenticated', False) else None
        self.void_reason = reason[:255]
        self.save(update_fields=['voided_at', 'voided_by', 'void_reason'])
        self.invoice.refresh_payment_status()

    def unvoid(self):
        self.voided_at = None
        self.voided_by = None
        self.void_reason = ''
        self.save(update_fields=['voided_at', 'voided_by', 'void_reason'])
        self.invoice.refresh_payment_status()


class ClientCredit(models.Model):
    """Money a client has paid (or been credited) that is not for one invoice.

    It comes from Xero (an overpayment, a prepayment or a credit note with
    something left on it: xero_integration/credits.py), or staff add it on
    the client's page. The next invoices take it off (invoicing/credit.py):
    each use is a Payment of method CREDIT that points here.

    ``remaining`` is what is left before the uses that Xero does not know
    about. For a credit from Xero it is Xero's RemainingCredit; for one that
    staff added it is the whole amount. So what a client can still use is
    ``remaining`` less each live use's ``amount - credit_confirmed``.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Source(models.TextChoices):
        MANUAL = 'manual', 'Added by hand'
        OVERPAYMENT = 'xero_overpayment', 'Overpayment in Xero'
        PREPAYMENT = 'xero_prepayment', 'Prepayment in Xero'
        CREDIT_NOTE = 'xero_credit_note', 'Credit note in Xero'
        # Paid on an invoice made by hand in Xero (xero_integration/found.py).
        INVOICE = 'xero_invoice', 'Paid in Xero'

    owner = models.ForeignKey('core.Owner', on_delete=models.PROTECT, related_name='client_credits')
    # The business that has the money. Empty: the main one. Credit is used by
    # itself only on invoices of the same business.
    business = models.ForeignKey(
        'core.BillingBusiness', null=True, blank=True, on_delete=models.PROTECT, related_name='client_credits', editable=False,
    )
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.MANUAL, editable=False)
    date = models.DateField()
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))],
    )
    remaining = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), editable=False)
    reference = models.CharField(max_length=100, blank=True, help_text='For example the bank reference.')
    notes = models.TextField(blank=True)
    # Staff must say what this money is for. Until then it is not credit.
    to_check = models.BooleanField(default=False, db_default=False, editable=False)
    # The payments that make up a source INVOICE amount: [["2026-03-05", "120.00"], ...].
    parts = models.JSONField(null=True, blank=True, editable=False)
    # Xero's OverpaymentID, PrepaymentID, CreditNoteID or InvoiceID.
    xero_id = models.CharField(max_length=50, null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    voided_at = models.DateTimeField(null=True, blank=True, editable=False)
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, editable=False,
        on_delete=models.SET_NULL, related_name='+',
    )

    history = HistoricalRecords()

    class Meta:
        ordering = ['date', 'pk']
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name='clientcredit_amount_positive'),
            unique_in_yard('xero_id', name='clientcredit_xero_id_unique_in_yard'),
        ]

    def __str__(self):
        return f'£{self.amount} credit for {self.owner} on {self.date}'

    @property
    def payments_made(self):
        """Each payment as (date, amount), oldest first, when the client paid
        this amount in more than one. Otherwise empty."""
        made = [(date.fromisoformat(day), Decimal(amount)) for day, amount in self.parts or []]
        return made if len(made) > 1 and sum(amount for _, amount in made) == self.amount else []

    @property
    def is_money(self):
        """False for a credit note: nothing was paid."""
        return self.source != self.Source.CREDIT_NOTE

    @property
    def payment_reference(self):
        """What the client reads on the invoice that uses this credit."""
        if not self.is_money:
            return f'Credit note {self.reference}'.strip()[:100]
        if self.source == self.Source.INVOICE:
            return f'Invoice {self.reference}'[:100]
        return f'Credit: {self.reference}'[:100] if self.reference else 'Credit from an earlier payment'


class BulkInvoiceRun(models.Model):
    """One press of "Make drafts" on the Bulk invoices page (invoicing/bulk.py).

    ``rows`` is what staff ticked. ``results`` gets one entry for each row,
    in the same order and in the same transaction as its draft, so a run
    that stops half way goes on where it stopped.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    until = models.DateField()
    rows = models.JSONField(default=list)
    results = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )

    class Meta:
        ordering = ['-pk']

    def __str__(self):
        return f'Bulk invoices up to {self.until}'

    @property
    def is_done(self):
        return len(self.results) >= len(self.rows)

    @property
    def invoice_ids(self):
        return [r['invoice'] for r in self.results if r.get('invoice')]

    @property
    def problems(self):
        return [r for r in self.results if r.get('error')]
