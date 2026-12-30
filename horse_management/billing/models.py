"""
Billing and extra charges models.
"""

from decimal import Decimal

from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator

from django.conf import settings

from core.models import validate_file_size
from core.uploads import validate_file_content
from core.softdelete import SoftDeleteModel
from django.contrib.contenttypes.fields import GenericForeignKey
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
from simple_history.models import HistoricalRecords

from core.templatetags.ui_extras import gbp
from organisations.fields import organisation_key, unique_in_yard
from organisations.files import YardPath
from organisations.managers import OrgScopedManager


class ServiceProvider(models.Model):
    """Service providers (vets, farriers, etc.)."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class ProviderType(models.TextChoices):
        VET = 'vet', 'Veterinarian'
        FARRIER = 'farrier', 'Farrier'
        DENTIST = 'dentist', 'Equine Dentist'
        PHYSIO = 'physio', 'Physiotherapist'
        SADDLER = 'saddler', 'Saddler'
        OTHER = 'other', 'Other'

    name = models.CharField(max_length=200)
    provider_type = models.CharField(
        max_length=20,
        choices=ProviderType.choices,
        default=ProviderType.OTHER
    )
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    # The login a visiting professional (a farrier) uses for their own
    # page. Empty for providers who never sign in. Every record and charge
    # made from that page gets this provider, and every query on it is
    # scoped to this provider (docs/FARRIER_PAGE_PLAN.md, section 8).
    # A login is a provider once in each yard (unique_in_yard below).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='service_providers',
        help_text="The login this provider uses for their own visit page.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['provider_type', 'name']
        constraints = [unique_in_yard('user', name='serviceprovider_one_per_login_in_yard')]

    def __str__(self):
        return f"{self.name} ({self.get_provider_type_display()})"

    @classmethod
    def for_user(cls, user):
        """The active provider linked to ``user``, or None."""
        if user is None or not getattr(user, 'is_authenticated', False):
            return None
        return cls.objects.filter(user=user, is_active=True).first()


class ExtraCharge(SoftDeleteModel):
    """Extra charges for services beyond standard livery."""

    organisation = organisation_key()

    class ChargeType(models.TextChoices):
        VET = 'vet', 'Veterinary'
        FARRIER = 'farrier', 'Farrier'
        VACCINATION = 'vaccination', 'Vaccination'
        FEED = 'feed', 'Feed/Hay'
        MEDICATION = 'medication', 'Medication'
        TRANSPORT = 'transport', 'Transport'
        EQUIPMENT = 'equipment', 'Equipment'
        DENTIST = 'dentist', 'Dentist'
        PHYSIO = 'physio', 'Physiotherapy'
        TRAINING = 'training', 'Training'
        OTHER = 'other', 'Other'

    horse = models.ForeignKey(
        'core.Horse',
        on_delete=models.CASCADE,
        related_name='extra_charges'
    )
    owner = models.ForeignKey(
        'core.Owner',
        on_delete=models.PROTECT,
        related_name='extra_charges',
        help_text="Who pays for this charge"
    )
    service_provider = models.ForeignKey(
        ServiceProvider,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='charges'
    )
    charge_type = models.CharField(
        max_length=20,
        choices=ChargeType.choices,
        default=ChargeType.OTHER
    )
    date = models.DateField()
    description = models.CharField(max_length=500)
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    # What the yard paid for this, before its own margin. Set by the
    # margin tool (billing.margin) the first time a margin is put on the
    # charge; empty for a charge that never had one. The margin is always
    # worked out from this, so setting it twice does not add it twice.
    cost_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="What the yard paid, before its margin. Set by Add margin.",
    )
    invoiced = models.BooleanField(default=False)
    invoice = models.ForeignKey(
        'invoicing.Invoice',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='extra_charges'
    )
    receipt_image = models.ImageField(
        upload_to=YardPath('receipts/%Y/%m/'),
        blank=True, null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp', 'pdf', 'heic', 'heif']),
            validate_file_size,
            validate_file_content,
        ],
    )
    # A livery adjustment: the livery an issued invoice missed, because a
    # stay was recorded or changed after the invoice was made
    # (invoicing/adjustments.py). Counted as billed for that invoice.
    adjusts_invoice = models.ForeignKey(
        'invoicing.Invoice',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name='livery_adjustments',
    )
    feed_out = models.ForeignKey(
        'FeedOut',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='extra_charges',
    )
    split_by_ownership = models.BooleanField(
        default=True,
        help_text="Split this charge among owners by their ownership %. "
                  "If unchecked, bill 100% to the specified owner."
    )
    notes = models.TextField(blank=True)
    # Who put the charge in (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C0).
    # ``save`` fills it from the signed-in person of the request, so every
    # way a charge is made records it: the Charges form, a cost on a health
    # record or a training session, a feed-out, the farrier's page. Empty
    # for a charge a scheduled task made, and for charges made before the
    # field existed.
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Who changed what, and when (core/audit.py). The "invoiced" mark that
    # an invoice puts on its charges is a QuerySet.update(), so it is not
    # in this history; the invoice's own history shows the invoice.
    history = HistoricalRecords(excluded_fields=['updated_at'])

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(amount__gte=0), name='extracharge_amount_not_negative'),
        ]
        ordering = ['-date']
        indexes = [
            models.Index(fields=['organisation', 'invoiced', 'date'], name='charge_yard_invoiced_date'),
            models.Index(fields=['horse', 'invoiced'], name='charge_horse_invoiced'),
        ]

    def __str__(self):
        return f"{self.horse.name} - {self.get_charge_type_display()}: £{self.amount} ({self.date})"

    def save(self, *args, **kwargs):
        if self._state.adding and self.created_by_id is None:
            from core.audit import request_user
            self.created_by = request_user()
        super().save(*args, **kwargs)

    # The records a charge is made from. Each has ``cost`` and
    # ``extra_charge``; a training activity (phase 5) follows the same rules.
    HEALTH_RECORD_ACCESSORS = (
        'vaccination', 'farrier_visit', 'worming_treatment', 'vet_visit',
        'worm_egg_count', 'training_activity',
    )

    def linked_health_record(self):
        """The vaccination, farrier visit (and so on) this charge bills for."""
        from django.core.exceptions import ObjectDoesNotExist
        for accessor in self.HEALTH_RECORD_ACCESSORS:
            try:
                # Reverse one-to-one raises DoesNotExist (not AttributeError),
                # so getattr's default can't be used here.
                return getattr(self, accessor)
            except ObjectDoesNotExist:
                continue
        return None

    def purge(self):
        """Delete for good (core.tasks.purge_soft_deleted).

        A charge made from a health record is rebuilt from record.cost on
        the record's next save once the charge is gone. Zero the cost first,
        so a purged charge stays gone.

        Its history goes too: "deleted for good" must not leave copies of
        the charge in the audit trail (docs/DATA_RETENTION.md).
        """
        record = self.linked_health_record()
        if record is not None:
            record.cost = Decimal('0.00')
            record.extra_charge = None
            record.save(update_fields=['cost', 'extra_charge'])
        pk = self.pk
        self.delete()
        type(self).history.filter(id=pk).delete()

    def bill_named_owner(self):
        """Clear the split when the "Bill To" owner is not one of the people
        it splits between: that owner pays all of the charge.

        A split charge is billed to the horse's owners (or to the payers it
        kept at a change of owners), so a person outside them was named on
        the charge and never billed. Does not save.
        """
        between = set(self.payers.values_list('owner_id', flat=True)) if self.pk else set()
        between = between or set(self.horse.ownership_shares.values_list('owner_id', flat=True))
        if between and self.owner_id not in between:
            self.split_by_ownership = False

    @property
    def margin_amount(self):
        """What the yard adds on top of its cost, or None when no cost is recorded."""
        if self.cost_amount is None:
            return None
        return self.amount - self.cost_amount

    def mark_as_invoiced(self, invoice):
        """Mark this charge as invoiced."""
        self.invoiced = True
        self.invoice = invoice
        self.save(update_fields=['invoiced', 'invoice'])

    @property
    def on_live_invoice(self):
        """True when this charge is billed on any non-cancelled invoice.

        ``invoiced`` alone is not enough: a split charge on a co-owned horse
        stays ``invoiced=False`` until *every* co-owner has been billed, yet
        one owner's live invoice already carries a line for it. Changing the
        amount in that window bills the co-owners different fractions of
        different totals; deleting the charge orphans the line already
        issued (``InvoiceLineItem.charge`` is SET_NULL), so cancelling that
        invoice can never release it again.

        Every path that edits or removes a charge must ask this, not
        ``invoiced`` — the charge screens (billing.views) and the health
        record → charge sync (health.views.sync_record_charge) alike.
        """
        if self.invoiced:
            return True
        from invoicing.models import Invoice

        return self.invoice_items.exclude(
            invoice__status=Invoice.Status.CANCELLED,
        ).exists()

    @classmethod
    def unbilled_total(cls):
        """Total amount not yet billed to owners.

        A split charge stays ``invoiced=False`` until *every* co-owner has been
        billed, so summing ``amount`` over unbilled charges double-counts the
        portions already on issued invoices. This subtracts the already-invoiced
        line-item totals, returning only the genuinely outstanding remainder
        (QA #6).
        """
        from django.db.models import DecimalField, Q, Sum, Value
        from django.db.models.functions import Coalesce

        charges = cls.objects.filter(invoiced=False).annotate(
            billed=Coalesce(
                Sum(
                    'invoice_items__line_total',
                    # A cancelled invoice doesn't bill anyone — its line
                    # items must not reduce the outstanding remainder.
                    filter=~Q(invoice_items__invoice__status='cancelled'),
                ),
                Value(Decimal('0.00')),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )
        )
        return sum((c.amount - c.billed for c in charges), Decimal('0.00'))


class ChargePayer(models.Model):
    """Who pays for a charge from before the horse's owners changed.

    A charge that is split by ownership is billed by the horse's shares
    as they are when the invoice is made. So a charge that was not yet
    invoiced when the owners changed went to the new owners. When the
    owners change from a date (``PlacementService.change_owners``), each
    such charge dated before it gets its payers here: the owners as they
    were, with their shares. The invoice run bills it to them
    (``InvoiceService.get_unbilled_charges``).

    The same idea as ``core.PlacementPayer`` for livery. A charge with no
    rows here is billed as before.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    charge = models.ForeignKey(
        ExtraCharge,
        on_delete=models.CASCADE,
        related_name='payers',
    )
    owner = models.ForeignKey(
        'core.Owner',
        on_delete=models.PROTECT,
        related_name='charge_payers',
    )
    share_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('0.01')),
            MaxValueValidator(Decimal('100.00')),
        ],
    )
    # Takes the pennies left by rounding, as on OwnershipShare.
    is_primary_contact = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-share_percentage', 'pk']
        constraints = [
            models.UniqueConstraint(fields=['charge', 'owner'], name='chargepayer_one_row_per_owner'),
            models.CheckConstraint(
                condition=Q(share_percentage__gte=Decimal('0.01'), share_percentage__lte=100),
                name='chargepayer_share_in_range',
            ),
        ]

    def __str__(self):
        return f"{self.owner.name} pays {self.share_percentage}% of charge {self.charge_id}"


class YardCost(SoftDeleteModel):
    """Yard-level costs not tied to a specific horse."""

    organisation = organisation_key()

    class CostCategory(models.TextChoices):
        HAY = 'hay', 'Hay'
        STRAW = 'straw', 'Straw/Bedding'
        FEED = 'feed', 'Feed'
        SUPPLEMENTS = 'supplements', 'Supplements'
        STAFF = 'staff', 'Staff/Wages'
        RENT = 'rent', 'Rent/Lease'
        FUEL = 'fuel', 'Fuel'
        UTILITIES = 'utilities', 'Utilities'
        REPAIRS = 'repairs', 'Repairs/Maintenance'
        INSURANCE = 'insurance', 'Insurance'
        EQUIPMENT = 'equipment', 'Equipment'
        PROFESSIONAL = 'professional', 'Professional Services'
        OTHER = 'other', 'Other'

    class RecurrenceInterval(models.TextChoices):
        WEEKLY = 'weekly', 'Weekly'
        MONTHLY = 'monthly', 'Monthly'
        QUARTERLY = 'quarterly', 'Quarterly'
        ANNUAL = 'annual', 'Annual'

    category = models.CharField(max_length=20, choices=CostCategory.choices)
    date = models.DateField()
    supplier = models.CharField(max_length=200, blank=True)
    description = models.CharField(max_length=500)
    amount = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    vat_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    is_recurring = models.BooleanField(default=False)
    recurrence_interval = models.CharField(
        max_length=20, choices=RecurrenceInterval.choices, blank=True
    )
    recurrence_end_date = models.DateField(
        null=True, blank=True,
        help_text="Leave blank if the recurring cost has no end date"
    )
    # A copy made by billing/recurring.py points at the recurring cost it
    # repeats. A deleted copy stays in the bin, so it is not made again.
    recurrence_source = models.ForeignKey(
        'self', null=True, blank=True, editable=False,
        on_delete=models.SET_NULL, related_name='repeats',
    )
    # On a recurring cost: the last day a copy was made for. Copies are
    # only made after it, so a copy deleted for good (the bin is emptied
    # after SOFT_DELETE_RETENTION_DAYS) is not made again.
    recurrence_made_until = models.DateField(null=True, blank=True, editable=False)
    receipt_image = models.ImageField(
        upload_to=YardPath('receipts/yard/%Y/%m/'), blank=True, null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp', 'pdf', 'heic', 'heif']),
            validate_file_size,
            validate_file_content,
        ],
    )
    notes = models.TextField(blank=True)
    # A Staff/Wages cost: the person paid (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md,
    # S2). The app records what was paid; it does not calculate pay. The
    # cost stays when the person is deleted: it is the yard's own record.
    staff = models.ForeignKey(
        'staff.StaffMember', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='payments', verbose_name='Paid to',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(amount__gte=0), name='yardcost_amount_not_negative'),
            models.CheckConstraint(condition=Q(vat_amount__gte=0), name='yardcost_vat_not_negative'),
            # One copy of a recurring cost a day, however often the job runs.
            models.UniqueConstraint(
                fields=['recurrence_source', 'date'],
                condition=Q(recurrence_source__isnull=False),
                name='yardcost_one_repeat_a_day',
            ),
        ]
        ordering = ['-date']
        indexes = [
            models.Index(fields=['organisation', 'date', 'category'], name='yardcost_yard_date_category'),
            models.Index(fields=['organisation', 'is_recurring'], name='yardcost_yard_recurring'),
        ]

    def __str__(self):
        return f"{self.get_category_display()} - {self.description}: £{self.amount} ({self.date})"

    @property
    def total_with_vat(self):
        return self.amount + self.vat_amount


class ChargeRequest(models.Model):
    """A charge that waits for a person with Full on Charges to approve it.

    docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase C1. A person with
    "Request charges" (and not Full on Charges) puts one in from a health
    record's cost, a feed-out, or the horse page. Invoicing never reads
    this table: a request is not a charge. On approval (phase C2) the app
    makes the charge with the code it uses today, so the queries that read
    unbilled charges do not change.

    The record a request is for (a farrier visit, a vet visit…) keeps a
    cost of 0 while the request waits. Its cost is set only on approval,
    so a later save of the record by anyone cannot bill it first.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        WAITING = 'waiting', 'Waiting'
        APPROVED = 'approved', 'Approved'
        # Approved, and the yard pays: no charge to the owner.
        ABSORBED = 'absorbed', 'Approved: the yard pays'
        REFUSED = 'refused', 'Refused'

    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='charge_requests')
    # Who would pay: the horse's current owner when the request was made.
    # The approver can change it.
    owner = models.ForeignKey(
        'core.Owner', on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    charge_type = models.CharField(
        max_length=20, choices=ExtraCharge.ChargeType.choices, default=ExtraCharge.ChargeType.OTHER,
    )
    date = models.DateField()
    description = models.CharField(max_length=500)
    amount = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))],
    )
    service_provider = models.ForeignKey(
        ServiceProvider, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    # The price list entry the person chose, and its price at that time, so
    # the approver sees whether the amount is the list price.
    service_item = models.ForeignKey(
        'ServiceItem', on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    list_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    receipt_image = models.ImageField(
        upload_to=YardPath('receipts/%Y/%m/'),
        blank=True, null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp', 'pdf', 'heic', 'heif']),
            validate_file_size,
            validate_file_content,
        ],
    )
    notes = models.TextField(blank=True)
    # The health record the cost is for (a farrier visit, a vet visit…).
    record_type = models.ForeignKey(
        'contenttypes.ContentType', on_delete=models.CASCADE, null=True, blank=True, related_name='+',
    )
    record_id = models.PositiveBigIntegerField(null=True, blank=True)
    record = GenericForeignKey('record_type', 'record_id')
    # The feed-out a recharge is for.
    feed_out = models.ForeignKey(
        'FeedOut', on_delete=models.SET_NULL, null=True, blank=True, related_name='charge_requests',
    )
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WAITING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    reason = models.TextField(
        blank=True, help_text="Why the request was refused, or a note when the yard pays.",
    )
    # The charge made on approval.
    charge = models.ForeignKey(
        ExtraCharge, on_delete=models.SET_NULL, null=True, blank=True, related_name='requests',
    )
    # The yard cost made when the yard pays and the approver adds it to
    # the yard's costs.
    yard_cost = models.ForeignKey(
        'YardCost', on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )

    class Meta:
        ordering = ['-requested_at', '-pk']
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name='chargerequest_amount_positive'),
            # One waiting request for a record: a second cost on the same
            # record changes the request that waits.
            models.UniqueConstraint(
                fields=['record_type', 'record_id'],
                condition=Q(status='waiting', record_id__isnull=False),
                name='chargerequest_one_waiting_per_record',
            ),
        ]
        indexes = [models.Index(fields=['organisation', 'status', 'requested_at'], name='chargerequest_yard_status')]

    def __str__(self):
        return f"{self.horse.name} - {self.description}: £{self.amount} ({self.get_status_display()})"

    @property
    def is_waiting(self):
        return self.status == self.Status.WAITING

    @property
    def from_price_list(self):
        """True when the amount is the price of the chosen price list entry."""
        return self.list_price is not None and self.amount == self.list_price


# The feed types that each yard starts with: (old key, name, cost category).
# A yard then adds, renames and removes its own (Settings, Feed Types).
# The old key is what a feed record stored before feed types were a table
# (migration 0033); nothing else reads it.
DEFAULT_FEED_TYPES = (
    ('hay', 'Hay', 'hay'),
    ('haylage', 'Haylage', 'hay'),
    ('straw', 'Straw', 'straw'),
    ('hard_feed', 'Hard Feed', 'feed'),
    ('supplements', 'Supplements', 'supplements'),
    ('other', 'Other', 'feed'),
)


class FeedTypeQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class FeedType(models.Model):
    """A kind of feed or bedding that a yard keeps: hay, straw, a mix.

    Each yard has its own list. A type that a record uses is never deleted:
    it is removed from the forms (``is_active`` off) and the records keep it.
    """

    organisation = organisation_key()
    objects = OrgScopedManager.from_queryset(FeedTypeQuerySet)()

    name = models.CharField(max_length=60)
    # Where the cost of a delivery goes in Costs.
    cost_category = models.CharField(
        'costs go to', max_length=20, choices=YardCost.CostCategory.choices,
        default=YardCost.CostCategory.FEED,
    )
    is_active = models.BooleanField('in use', default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                Lower('name'), 'organisation', name='feedtype_one_name_in_yard',
                violation_error_message='Your yard has a feed type with this name.',
            ),
        ]

    def __str__(self):
        return self.name

    @classmethod
    def ensure_defaults(cls):
        """Give the current yard the starting types when it has none.

        A yard gets them when it is made (organisations/new_yard.py). This
        is for a yard or a test database that has lost them.
        """
        if not cls.objects.exists():
            for _key, name, category in DEFAULT_FEED_TYPES:
                cls.objects.create(name=name, cost_category=category)

    @classmethod
    def starting(cls, key):
        """The current yard's type for a starting key, such as 'hay'.

        The yard gets the starting types first if it has none. None when
        the yard renamed or removed that type.
        """
        cls.ensure_defaults()
        names = {k: n for k, n, _c in DEFAULT_FEED_TYPES}
        return cls.named(names[key])

    @classmethod
    def named(cls, name):
        """The type of the current yard with this name (any case), or None."""
        return cls.objects.filter(name__iexact=name).first()

    def in_use(self):
        """True when a feed record uses this type."""
        return self.feed_outs.exists() or self.stock_entries.exists()


class FeedUnit(models.TextChoices):
    """Shared unit choices for feed quantities."""
    SMALL_BALES = 'small_bales', 'Small Bales'
    LARGE_BALES = 'large_bales', 'Large Bales'
    ROUND_BALES = 'round_bales', 'Round Bales'
    LARGE_SQUARE = 'large_square', 'Large Square Bales'
    BAGS = 'bags', 'Bags'
    KG = 'kg', 'Kilograms'
    TONNES = 'tonnes', 'Tonnes'


class FeedOut(models.Model):
    """Record of feed delivered to a field/location."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    location = models.ForeignKey(
        'core.Location',
        on_delete=models.CASCADE,
        related_name='feed_outs',
    )
    date = models.DateField()
    feed_type = models.ForeignKey(FeedType, on_delete=models.PROTECT, related_name='feed_outs')
    quantity = models.CharField(
        max_length=100, blank=True,
        help_text="e.g. 2 bales, 10kg, half a round bale"
    )
    quantity_numeric = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Numeric quantity for stock tracking",
    )
    unit = models.CharField(
        max_length=20, choices=FeedUnit.choices, blank=True,
    )
    total_cost = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    notes = models.TextField(blank=True)
    is_recharged = models.BooleanField(
        default=False,
        help_text="Recharge this cost to horse owners in the field"
    )
    yard_cost = models.ForeignKey(
        YardCost,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='feed_outs',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(total_cost__gte=0), name='feedout_cost_not_negative'),
        ]
        ordering = ['-date']
        indexes = [
            models.Index(fields=['location', 'date'], name='feedout_location_date'),
        ]

    def __str__(self):
        return f"{self.feed_type.name} - {self.location.name} ({self.date})"


class FeedStock(models.Model):
    """Records feed deliveries and adjustments for stock tracking."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class EntryType(models.TextChoices):
        DELIVERY = 'delivery', 'Delivery'
        ADJUSTMENT = 'adjustment', 'Adjustment'
        WASTE = 'waste', 'Waste'

    site = models.CharField(
        max_length=100, blank=True,
        help_text="Which site is this stock stored at (e.g. Colgate, Somerford)"
    )
    feed_type = models.ForeignKey(FeedType, on_delete=models.PROTECT, related_name='stock_entries')
    date = models.DateField()
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, choices=FeedUnit.choices)
    entry_type = models.CharField(
        max_length=20, choices=EntryType.choices, default=EntryType.DELIVERY,
    )
    supplier = models.CharField(max_length=200, blank=True)
    cost = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(cost__gte=0), name='feedstock_cost_not_negative'),
        ]
        ordering = ['-date']
        indexes = [
            models.Index(fields=['feed_type', 'date'], name='feedstock_type_date'),
        ]

    def __str__(self):
        return f"{self.get_entry_type_display()}: {self.quantity} {self.get_unit_display()} {self.feed_type.name} ({self.date})"


class ServiceItemQuerySet(models.QuerySet):
    def yard(self):
        """The yard's own directory: items no provider owns."""
        return self.filter(provider__isnull=True)

    def for_provider(self, provider):
        """One visiting professional's own price list."""
        return self.filter(provider=provider)


class ServiceItem(models.Model):
    """A priced entry in the services directory (Settings → Services & Prices).

    Picking one on an Actions form (vaccination, farrier, worming, egg
    count, vet visit, charge — single horse or bulk) fills in the price and
    the record's defaults, so staff choose the service and nothing else.
    The price can still be overridden per record, and "Other" leaves every
    field free-form. ``category`` decides which forms offer the item and
    which ExtraCharge type its bill gets.
    """

    organisation = organisation_key()

    class Category(models.TextChoices):
        VACCINATION = 'vaccination', 'Vaccination'
        EGG_COUNT = 'egg_count', 'Worm egg count'
        WORMING = 'worming', 'Wormer'
        FARRIER = 'farrier', 'Farrier'
        VET = 'vet', 'Vet'
        TRANSPORT = 'transport', 'Transport'
        OTHER = 'other', 'Other'

    # ExtraCharge.ChargeType for a bill raised from this category.
    CHARGE_TYPE_FOR_CATEGORY = {
        Category.VACCINATION: 'vaccination',
        Category.EGG_COUNT: 'vet',
        Category.WORMING: 'medication',
        Category.FARRIER: 'farrier',
        Category.VET: 'vet',
        Category.TRANSPORT: 'transport',
        Category.OTHER: 'other',
    }

    # Mirrors health.FarrierVisit.WorkType; kept as literals so the billing
    # app does not import health at module load.
    FARRIER_WORK_CHOICES = [
        ('', '— not set —'),
        ('trim', 'Trim Only'),
        ('front_shoes', 'Front Shoes'),
        ('full_set', 'Full Set'),
        ('remedial', 'Remedial Work'),
        ('remove', 'Shoe Removal'),
    ]

    name = models.CharField(max_length=120)
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.OTHER,
        help_text="Decides which record forms offer this service.",
    )
    price = models.DecimalField(
        max_digits=8, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Charged per horse. Can be overridden when recording.",
    )
    farrier_work = models.CharField(
        max_length=20, choices=FARRIER_WORK_CHOICES, blank=True,
        help_text="Farrier items only: the work type the visit is recorded as.",
    )
    vaccination_type = models.ForeignKey(
        'health.VaccinationType', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='service_items',
        help_text="Vaccination items only: the type the record is filed under.",
    )
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    # Empty: the yard's directory, offered on the staff forms. Set: that
    # provider's own price list, offered only on their visit page.
    provider = models.ForeignKey(
        ServiceProvider,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='price_list',
        help_text="Empty for the yard's own list. Set for a visiting professional's own prices.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrgScopedManager.from_queryset(ServiceItemQuerySet)()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(price__gte=0), name='serviceitem_price_not_negative'),
        ]
        ordering = ['category', 'sort_order', 'name']

    def __str__(self):
        return f"{self.name} (£{self.price})"

    @property
    def charge_type(self):
        return self.CHARGE_TYPE_FOR_CATEGORY.get(self.category, 'other')

    @property
    def price_label(self):
        return f"{gbp(self.price)}"

    def fill_value(self, attr):
        """The value a record form field takes from this item, or None.

        ``attr`` names an attribute on the item (``name``, ``farrier_work``,
        ``vaccination_type``, ``charge_type``); blank values are skipped so
        a wormer with no farrier work set never blanks a form field.
        """
        value = getattr(self, attr, None)
        return value if value not in (None, '') else None
