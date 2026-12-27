"""
Health and care tracking models.
"""

import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Exists, OuterRef, Q, Sum
from django.utils import timezone
from core.added_by import AddedBy
from organisations.fields import organisation_key
from organisations.managers import OrgScopedManager


def exclude_superseded(queryset, *, date_field, group_fields):
    """Keep only each group's most recent record.

    Due/overdue logic must consider only the latest record per horse (and
    per vaccination type) — an annual booster's year-old predecessor has a
    next_due_date in the past *forever*, so without this every historical
    record shows as permanently overdue the day after a horse is re-treated.
    Ties on the date fall back to highest pk (the later entry).
    """
    return annotate_superseded(
        queryset, date_field=date_field, group_fields=group_fields,
    ).filter(is_superseded=False)


def annotate_superseded(queryset, *, date_field, group_fields):
    """Add ``is_superseded``: True when a newer record of the group exists.

    For lists that show every record: a replaced record's past due date is
    not "Overdue" (the newer record carries the due date).
    """
    model = queryset.model
    newer = model.objects.filter(
        **{field: OuterRef(field) for field in group_fields}
    ).filter(
        Q(**{f'{date_field}__gt': OuterRef(date_field)})
        | Q(**{date_field: OuterRef(date_field), 'pk__gt': OuterRef('pk')})
    )
    return queryset.annotate(is_superseded=Exists(newer))


VACCINATION_GROUP = {'date_field': 'date_given', 'group_fields': ('horse', 'vaccination_type')}
FARRIER_GROUP = {'date_field': 'date', 'group_fields': ('horse',)}


def current_vaccinations(queryset):
    """Latest vaccination per (horse, type) — the only records whose
    next_due_date is meaningful for due/overdue purposes."""
    return exclude_superseded(
        queryset, date_field='date_given',
        group_fields=('horse', 'vaccination_type'),
    )


def current_farrier_visits(queryset):
    """Latest farrier visit per horse."""
    return exclude_superseded(
        queryset, date_field='date', group_fields=('horse',),
    )


def current_worming_treatments(queryset):
    """Latest worming treatment per horse."""
    return exclude_superseded(
        queryset, date_field='date', group_fields=('horse',),
    )


class VaccinationType(models.Model):
    """Types of vaccinations with their schedules."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    name = models.CharField(max_length=100)
    interval_months = models.PositiveIntegerField(
        default=12,
        help_text="Months between vaccinations"
    )
    reminder_days_before = models.PositiveIntegerField(
        default=30,
        help_text="Days before due date to send reminder"
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} (every {self.interval_months} months)"

    @classmethod
    def default_flu(cls):
        """The type a vaccination gets when none is picked: flu, yearly.

        Uses an active type named "Flu" (any case) when there is one, and
        makes it otherwise, so a record never needs a type set up first.
        """
        found = cls.objects.filter(is_active=True, name__iexact='flu').order_by('pk').first()
        if found is None:
            found = cls.objects.create(name='Flu', interval_months=12)
        return found


class Vaccination(AddedBy):
    """Individual vaccination record for a horse."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class CourseStage(models.TextChoices):
        """Where this dose sits in the flu/tetanus course.

        Each stage sets the window for the NEXT dose (the rules racing and
        competition bodies use): V1 → V2 in 21–60 days, V2 → V3 in
        120–180 days, and after V3 (the first booster) each booster within
        the type's interval, with the window opening a month before.
        """
        PRIMARY_1 = 'primary_1', 'Primary course: 1st (V1)'
        PRIMARY_2 = 'primary_2', 'Primary course: 2nd (V2)'
        FIRST_BOOSTER = 'first_booster', '1st booster (V3)'
        BOOSTER = 'booster', 'Booster'
        # A booster every 6 months (some competitions ask for it), not
        # every interval of the type.
        BOOSTER_6M = 'booster_6m', '6 month booster'

    # What the next dose is called, after a dose at each stage.
    NEXT_DOSE_LABELS = {
        CourseStage.PRIMARY_1.value: 'V2',
        CourseStage.PRIMARY_2.value: 'V3',
        CourseStage.FIRST_BOOSTER.value: 'Booster',
        CourseStage.BOOSTER.value: 'Booster',
        CourseStage.BOOSTER_6M.value: 'Booster',
    }

    # Months to the next dose after a booster of this stage, in place of
    # the interval of the type.
    BOOSTER_MONTHS = {
        CourseStage.BOOSTER_6M.value: 6,
    }

    # Days after this dose that the next one is due: (earliest, latest).
    PRIMARY_WINDOWS = {
        CourseStage.PRIMARY_1.value: (21, 60),
        CourseStage.PRIMARY_2.value: (120, 180),
    }

    horse = models.ForeignKey(
        'core.Horse',
        on_delete=models.CASCADE,
        related_name='vaccinations'
    )
    vaccination_type = models.ForeignKey(
        VaccinationType,
        on_delete=models.PROTECT,
        related_name='vaccinations'
    )
    date_given = models.DateField()
    course_stage = models.CharField(
        max_length=20,
        choices=CourseStage.choices,
        blank=True,
        help_text="Sets the reminder window for the next dose. Leave blank to use the type's interval.",
    )
    due_from = models.DateField(
        null=True, blank=True,
        help_text="Earliest date for the next dose (set from the course stage)",
    )
    next_due_date = models.DateField(null=True, blank=True)
    vet = models.ForeignKey(
        'billing.ServiceProvider',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vaccinations',
        limit_choices_to={'provider_type': 'vet'},
    )
    batch_number = models.CharField(max_length=100, blank=True)
    # The vet visit at which the vaccination was given
    # (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.11). Empty for a vaccination
    # that is recorded by itself: most are. A visit can have more than one
    # vaccination. The visit is of the same horse (health.visit_vaccinations).
    vet_visit = models.ForeignKey(
        'health.VetVisit', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='vaccinations',
    )
    cost = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Leave 0 if not billable; a cost creates a charge for the owner",
    )
    notes = models.TextField(blank=True)
    extra_charge = models.OneToOneField(
        'billing.ExtraCharge',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vaccination'
    )
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_given']
        indexes = [
            models.Index(fields=['horse', 'next_due_date'], name='vax_horse_nextdue'),
            models.Index(fields=['organisation', 'next_due_date'], name='vax_yard_nextdue'),
        ]

    def __str__(self):
        return f"{self.horse.name} - {self.vaccination_type.name} ({self.date_given})"

    @staticmethod
    def _add_months(start_date, months):
        """Add calendar months to a date, clamping to last day of target month."""
        month = start_date.month - 1 + months
        year = start_date.year + month // 12
        month = month % 12 + 1
        day = min(start_date.day, calendar.monthrange(year, month)[1])
        return date(year, month, day)

    @property
    def next_dose_label(self):
        """'V2', 'V3' or 'Booster' for a course dose; '' with no stage."""
        return self.NEXT_DOSE_LABELS.get(str(self.course_stage or ''), '')

    def due_window(self):
        """(earliest, latest) date for the next dose, from the course stage.

        Returns (None, None) when no stage is set.
        """
        stage = self.course_stage
        if not stage:
            return None, None
        window = self.PRIMARY_WINDOWS.get(str(stage))
        if window:
            low, high = window
            return (
                self.date_given + timedelta(days=low),
                self.date_given + timedelta(days=high),
            )
        months = self.BOOSTER_MONTHS.get(str(stage)) or self.vaccination_type.interval_months
        return (
            self._add_months(self.date_given, max(months - 1, 0)),
            self._add_months(self.date_given, months),
        )

    def save(self, *args, **kwargs):
        earliest, latest = self.due_window()
        # Auto-calculate next due date if not set
        if not self.next_due_date:
            if latest:
                self.next_due_date = latest
            else:
                months = self.vaccination_type.interval_months
                self.next_due_date = self._add_months(self.date_given, months)
        # The window opens on the stage's earliest date; a due date typed
        # in before that has no window.
        self.due_from = earliest if earliest and earliest <= self.next_due_date else None
        # Re-arm the reminder when the due date moves (same rule as
        # Document expiry) — a pushed-out due date used to keep
        # reminder_sent=True and pass silently with no email, ever.
        if self.pk and self.reminder_sent:
            old_due = type(self).objects.filter(pk=self.pk).values_list(
                'next_due_date', flat=True
            ).first()
            if old_due != self.next_due_date:
                self.reminder_sent = False
        super().save(*args, **kwargs)

    @property
    def is_due_soon(self):
        """Check if vaccination is due within reminder period."""
        from django.utils import timezone
        if not self.next_due_date:
            return False
        today = timezone.localdate()
        if self.due_from:
            # A course dose is due once its window opens.
            return self.due_from <= today <= self.next_due_date
        days_until = (self.next_due_date - today).days
        return 0 <= days_until <= self.vaccination_type.reminder_days_before

    @property
    def reminder_date(self):
        """The day the owner reminder goes out: when a course window opens,
        else the type's reminder days before the due date."""
        if not self.next_due_date:
            return None
        if self.due_from:
            return self.due_from
        return self.next_due_date - timedelta(days=self.vaccination_type.reminder_days_before)

    @property
    def is_overdue(self):
        """Check if vaccination is overdue."""
        if not self.next_due_date:
            return False
        from django.utils import timezone
        return timezone.localdate() > self.next_due_date


class ProviderVisit(models.Model):
    """One day's work by a visiting professional, recorded on their own page.

    Groups the farrier records made in one visit, so the yard can check
    them together and the farrier can see a total. It also holds the times
    the test measures (docs/FARRIER_PAGE_PLAN.md, section 11) and whether
    the yard has paid the farrier for it.

    A provider has at most one open visit at a time: the page adds lines
    to it until the farrier taps Finish visit.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        FINISHED = 'finished', 'Finished'

    provider = models.ForeignKey(
        'billing.ServiceProvider',
        on_delete=models.PROTECT,
        related_name='visits',
    )
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    # The yard's check after the visit.
    checked_at = models.DateTimeField(null=True, blank=True)
    checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+',
    )
    # The yard's payment to the provider. One monthly payment (a YardCost)
    # covers many visits.
    paid_on = models.DateField(null=True, blank=True)
    yard_cost = models.ForeignKey(
        'billing.YardCost',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='provider_visits',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-started_at']
        indexes = [
            models.Index(fields=['provider', 'date'], name='provvisit_provider_date'),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['provider'],
                condition=Q(status='open'),
                name='provvisit_one_open_per_provider',
            ),
            models.CheckConstraint(
                condition=Q(status='open') | Q(finished_at__isnull=False),
                name='provvisit_finished_has_time',
            ),
        ]

    def __str__(self):
        return f"{self.provider.name} - {self.date} ({self.get_status_display()})"

    @property
    def is_open(self):
        return self.status == self.Status.OPEN

    @property
    def is_paid(self):
        return self.paid_on is not None

    @property
    def total(self):
        """Sum of the costs on this visit's farrier records."""
        return self.farrier_visits.aggregate(
            total=Sum('cost'),
        )['total'] or Decimal('0.00')

    @property
    def duration(self):
        """Time from start to Finish visit, or None while open."""
        if self.finished_at is None:
            return None
        return self.finished_at - self.started_at


class FarrierVisit(AddedBy):
    """Farrier visit record."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class WorkType(models.TextChoices):
        TRIM = 'trim', 'Trim Only'
        FRONT_SHOES = 'front_shoes', 'Front Shoes'
        FULL_SET = 'full_set', 'Full Set'
        REMEDIAL = 'remedial', 'Remedial Work'
        REMOVE = 'remove', 'Shoe Removal'

    horse = models.ForeignKey(
        'core.Horse',
        on_delete=models.CASCADE,
        related_name='farrier_visits'
    )
    date = models.DateField()
    service_provider = models.ForeignKey(
        'billing.ServiceProvider',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='farrier_visits'
    )
    work_done = models.CharField(
        max_length=20,
        choices=WorkType.choices,
        default=WorkType.TRIM
    )
    next_due_date = models.DateField(null=True, blank=True)
    cost = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00')
    )
    notes = models.TextField(blank=True)
    extra_charge = models.OneToOneField(
        'billing.ExtraCharge',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='farrier_visit'
    )
    reminder_sent = models.BooleanField(default=False)
    # Set when the farrier recorded this on their own visit page. Empty
    # for records staff make on the normal forms.
    provider_visit = models.ForeignKey(
        ProviderVisit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='farrier_visits',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['horse', 'next_due_date'], name='farrier_horse_nextdue'),
            models.Index(fields=['organisation', 'next_due_date'], name='farrier_yard_nextdue'),
        ]

    def __str__(self):
        return f"{self.horse.name} - {self.get_work_done_display()} ({self.date})"

    def save(self, *args, **kwargs):
        # Auto-calculate next due date (typically 6-8 weeks)
        if not self.next_due_date:
            self.next_due_date = self.date + timedelta(weeks=6)
        # Re-arm the reminder when the due date moves — see Vaccination.save.
        if self.pk and self.reminder_sent:
            old_due = type(self).objects.filter(pk=self.pk).values_list(
                'next_due_date', flat=True
            ).first()
            if old_due != self.next_due_date:
                self.reminder_sent = False
        super().save(*args, **kwargs)

    @property
    def is_due_soon(self):
        """Check if farrier visit is due within 2 weeks."""
        from django.utils import timezone
        if not self.next_due_date:
            return False
        days_until = (self.next_due_date - timezone.localdate()).days
        return 0 <= days_until <= 14

    @property
    def is_overdue(self):
        """Check if farrier visit is overdue."""
        from django.utils import timezone
        if not self.next_due_date:
            return False
        return timezone.localdate() > self.next_due_date


class FarrierJob(models.Model):
    """One item on the yard's list for a farrier visit: a horse, the work
    the yard wants, and a note (docs/FARRIER_PAGE_PLAN.md, section 14).

    The yard makes the list for a date. On that date the farrier sees each
    horse at the top of Today's visit. An item is done when the farrier
    records a line for that horse on that date; nothing is stored for it,
    so a line removed again makes the item not done again.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    provider = models.ForeignKey(
        'billing.ServiceProvider', on_delete=models.CASCADE, related_name='farrier_jobs',
    )
    date = models.DateField()
    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='farrier_jobs')
    work_needed = models.CharField(
        max_length=20, choices=FarrierVisit.WorkType.choices, blank=True,
        help_text='Leave empty to let the farrier decide.',
    )
    note = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'horse__name']
        constraints = [
            models.UniqueConstraint(fields=['provider', 'date', 'horse'], name='farrier_job_one_per_horse_day'),
        ]
        indexes = [models.Index(fields=['provider', 'date'], name='farrier_job_provider_date')]

    def __str__(self):
        return f"{self.horse.name} - {self.get_work_needed_display() or 'farrier to decide'} ({self.date})"


class FarrierNote(models.Model):
    """A note the farrier leaves on a horse without recording any work:
    an issue they saw, a suggested treatment, advice for the yard.

    Notes about work done go on the farrier record itself
    (FarrierVisit.notes). A note never makes a charge and never changes
    the horse's farrier due date.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='farrier_notes')
    provider = models.ForeignKey(
        'billing.ServiceProvider', on_delete=models.CASCADE, related_name='farrier_notes',
    )
    provider_visit = models.ForeignKey(
        ProviderVisit, on_delete=models.SET_NULL, null=True, blank=True, related_name='notes',
    )
    date = models.DateField()
    text = models.TextField(max_length=1000)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [models.Index(fields=['horse', 'date'], name='farrier_note_horse_date')]

    def __str__(self):
        return f"{self.horse.name} - note ({self.date})"


class WormingTreatment(AddedBy):
    """Worming treatment record for a horse."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey(
        'core.Horse', on_delete=models.CASCADE, related_name='worming_treatments'
    )
    date = models.DateField()
    next_due_date = models.DateField(
        null=True, blank=True,
        help_text="Left blank, this is set to 13 weeks after the dose",
    )
    product_name = models.CharField(max_length=200, help_text="Brand name of wormer")
    # The egg count that the dose was for
    # (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.12). Empty for a routine
    # dose. The count is of the same horse, and not after the dose
    # (health.egg_worming).
    egg_count = models.ForeignKey(
        'health.WormEggCount', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='treatments', verbose_name='For an egg count',
    )
    active_ingredient = models.CharField(max_length=200, blank=True)
    dose = models.CharField(max_length=100, blank=True)
    administered_by = models.CharField(max_length=200, blank=True)
    cost = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Leave 0 if not billable; a cost creates a charge for the owner",
    )
    notes = models.TextField(blank=True)
    extra_charge = models.OneToOneField(
        'billing.ExtraCharge',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='worming_treatment'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['horse', 'next_due_date'], name='worming_horse_nextdue'),
            models.Index(fields=['organisation', 'next_due_date'], name='worming_yard_nextdue'),
        ]

    def __str__(self):
        return f"{self.horse.name} - {self.product_name} ({self.date})"

    def save(self, *args, **kwargs):
        # A 13-week interval is the common yard routine, and it is only a
        # starting point: the field is editable, so a vet's own programme
        # (or an egg count) overrides it.
        if not self.next_due_date:
            self.next_due_date = self.date + timedelta(weeks=13)
        super().save(*args, **kwargs)

    @property
    def is_due_soon(self):
        """Due within a fortnight."""
        if not self.next_due_date:
            return False
        days_until = (self.next_due_date - timezone.localdate()).days
        return 0 <= days_until <= 14

    @property
    def is_overdue(self):
        if not self.next_due_date:
            return False
        return timezone.localdate() > self.next_due_date


class HorseMeasurement(AddedBy):
    """Weight, height, body condition and girth on a day (Dev board,
    "Advanced record keeping: track weight and height across time").

    One row holds what was measured that day; at least one value. The
    horse page shows the latest values, the change since the one before,
    and a weight chart. A height measured on the latest day also updates
    the horse's own height (Horse.height_inches, on the Identity card).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    BODY_CONDITION_CHOICES = [(Decimal(f'{n / 2:.1f}'), f'{n / 2:g}') for n in range(0, 11)]

    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='measurements')
    date = models.DateField()
    weight_kg = models.DecimalField(
        'Weight (kg)', max_digits=5, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(Decimal('20')), MaxValueValidator(Decimal('1500'))],
    )
    height_inches = models.PositiveSmallIntegerField(null=True, blank=True)
    body_condition = models.DecimalField(
        'Body condition score', max_digits=2, decimal_places=1, null=True, blank=True,
        choices=BODY_CONDITION_CHOICES, help_text='0 (very poor) to 5 (obese). 2.5 to 3 is good for most horses.',
    )
    girth_cm = models.DecimalField(
        'Girth (cm)', max_digits=4, decimal_places=1, null=True, blank=True,
        validators=[MinValueValidator(Decimal('40')), MaxValueValidator(Decimal('300'))],
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        indexes = [models.Index(fields=['horse', '-date'], name='measurement_horse_date')]

    def __str__(self):
        return f'{self.horse} measured {self.date}'

    @property
    def height_display(self):
        from core.identity import format_height
        return format_height(self.height_inches)


class WormEggCount(AddedBy):
    """Worm egg count (faecal/saliva test) result."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class SampleType(models.TextChoices):
        FEC = 'fec', 'Faecal Egg Count (FEC)'
        SALIVA = 'saliva', 'Saliva Test'
        OTHER = 'other', 'Other'

    horse = models.ForeignKey(
        'core.Horse', on_delete=models.CASCADE, related_name='worm_egg_counts'
    )
    date = models.DateField()
    count = models.PositiveIntegerField(help_text="Eggs per gram (EPG)")
    lab_name = models.CharField(max_length=200, blank=True)
    sample_type = models.CharField(
        max_length=20, choices=SampleType.choices, default=SampleType.FEC
    )
    cost = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Leave 0 if not billable; a cost creates a charge for the owner",
    )
    notes = models.TextField(blank=True)
    extra_charge = models.OneToOneField(
        'billing.ExtraCharge',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='worm_egg_count'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # The egg-count key, in eggs per gram (EPG): the upper bound (exclusive)
    # of each band, its code, its label and the badge class the lists use.
    # low < 200, mild < 500, moderate < 1000, high from 1000 up.
    LEVELS = (
        (200, 'low', 'Low', 'badge-success'),
        (500, 'mild', 'Mild', 'badge-warning'),
        (1000, 'moderate', 'Moderate', 'badge-warning'),
        (None, 'high', 'High', 'badge-danger'),
    )
    LEVEL_KEY = "Key (EPG): low < 200 · mild 200–499 · moderate 500–999 · high 1000+"
    # From this count up, the horse needs worming (the end of 'low'). One
    # number for the lists, the dashboard and the health overview: they
    # used > 200 and >= 200, so exactly 200 was "high" but never flagged.
    TREATMENT_THRESHOLD = 200

    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['horse', 'date'], name='egg_horse_date'),
        ]

    def __str__(self):
        return f"{self.horse.name} - {self.count} EPG ({self.date})"

    def _level_row(self):
        for upper, code, label, badge in self.LEVELS:
            if upper is None or self.count < upper:
                return code, label, badge
        return self.LEVELS[-1][1:]

    @property
    def level(self):
        """'low' | 'mild' | 'moderate' | 'high' per the egg-count key."""
        return self._level_row()[0]

    @property
    def level_label(self):
        return self._level_row()[1]

    @property
    def level_badge_class(self):
        return self._level_row()[2]

    @property
    def is_high(self):
        """Above the treatment threshold (200 EPG) — anything but 'low'."""
        return self.count >= self.TREATMENT_THRESHOLD


class MedicalCondition(AddedBy):
    """Ongoing medical condition for a horse."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        RESOLVED = 'resolved', 'Resolved'
        MONITORING = 'monitoring', 'Monitoring'

    # An injury is a condition with a kind (training board redesign plan,
    # 9.6). A condition from before the kind existed is Other.
    class Kind(models.TextChoices):
        INJURY = 'injury', 'Injury'
        ILLNESS = 'illness', 'Illness'
        OTHER = 'other', 'Other'

    # Near is the horse's left side and off is its right side.
    class BodyPart(models.TextChoices):
        NEAR_FORE = 'near_fore', 'Near fore'
        OFF_FORE = 'off_fore', 'Off fore'
        NEAR_HIND = 'near_hind', 'Near hind'
        OFF_HIND = 'off_hind', 'Off hind'
        BACK = 'back', 'Back'
        NECK = 'neck', 'Neck'
        HEAD = 'head', 'Head'
        BODY = 'body', 'Body'
        OTHER = 'other', 'Other'

    horse = models.ForeignKey(
        'core.Horse', on_delete=models.CASCADE, related_name='medical_conditions'
    )
    name = models.CharField(max_length=200, help_text="e.g. Laminitis, Sweet Itch")
    # db_default: the old code can still add a condition while a deploy
    # runs (core/tests/test_deploy_safety.py).
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.OTHER, db_default=Kind.OTHER)
    body_part = models.CharField(
        max_length=10, choices=BodyPart.choices, blank=True, default='', db_default='',
        verbose_name='Part of the body',
        help_text='Near is the left side of the horse. Off is the right side.',
    )
    diagnosed_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.horse.name} - {self.name} ({self.get_status_display()})"

    @property
    def kind_label(self):
        """The word for this record on a timeline: Injury, Illness or Condition."""
        return 'Condition' if self.kind == self.Kind.OTHER else self.get_kind_display()

    @property
    def is_injury(self):
        return self.kind == self.Kind.INJURY

    @property
    def start_date(self):
        """Day 0 for the photos: the date of the injury, else the date the
        record was made."""
        return self.diagnosed_date or timezone.localtime(self.created_at).date()


class ConditionPhoto(models.Model):
    """A photo of a horse that belongs to one condition: an injury, most
    often (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.7).

    The photo itself is a ``core.HorsePhoto``, so it is also in the horse's
    Photos card, and the horse's photo rules apply to it (a smaller size,
    no location data, delete with Undo). This row only says which
    condition it shows. The link is here, not on the photo, so that
    ``core`` does not depend on ``health``.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    condition = models.ForeignKey(
        MedicalCondition, on_delete=models.CASCADE, related_name='photo_links'
    )
    photo = models.OneToOneField(
        'core.HorsePhoto', on_delete=models.CASCADE, related_name='condition_link'
    )

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return f"Photo {self.photo_id} of condition {self.condition_id}"


class VetVisit(AddedBy):
    """Vet visit record for a horse."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey(
        'core.Horse', on_delete=models.CASCADE, related_name='vet_visits'
    )
    date = models.DateField()
    vet = models.ForeignKey(
        'billing.ServiceProvider', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='vet_visits'
    )
    reason = models.CharField(max_length=500)
    # The injury or condition that the visit was for
    # (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.9). Empty for a visit that
    # is for no condition: a check, a vaccination day. An injury can have
    # many visits: the first one, and each recheck. The condition is of
    # the same horse (health.forms.VetVisitForm, health.injury_visits).
    condition = models.ForeignKey(
        MedicalCondition, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='vet_visits', verbose_name='For an injury or condition',
    )
    # db_default on the new columns: the old code can still add a visit
    # while a deploy runs.
    # What the vet did at the visit, ticked on the form (the keys of
    # ``CHECKS``). A visit can have more than one: a Coggins and an EVA
    # blood on the same day.
    checks = models.JSONField(default=list, blank=True, db_default=[])
    # Why the Coggins (EIA) test was done: for export, a sale, a show.
    coggins_reason = models.TextField(blank=True, default='', db_default='')
    dental_notes = models.TextField(blank=True, default='', db_default='')
    diagnosis = models.TextField(blank=True)
    treatment = models.TextField(blank=True)
    # The bandaging and dressings used: ``{key of SUPPLIES: quantity}``.
    # No cost yet: the yard's price list comes later.
    supplies = models.JSONField(default=dict, blank=True, db_default={})
    follow_up_date = models.DateField(null=True, blank=True)
    # The person cleared the follow-up from the Due list: it is not due
    # any more. A new follow-up date on the visit makes it due again.
    follow_up_cleared = models.BooleanField(default=False, db_default=False)
    cost = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('0.00'))
    extra_charge = models.OneToOneField(
        'billing.ExtraCharge', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='vet_visit'
    )
    notes = models.TextField(blank=True)

    # The tick list "What did the vet do?" on the form, in its order.
    CHECKS = (
        ('coggins', 'Coggins (EIA)'),
        ('eva', 'EVA'),
        ('strangles_swab', 'Strangles swab'),
        ('strangles_blood', 'Strangles blood'),
        ('routine_blood', 'Routine blood sample'),
        ('dental', 'Dental examination'),
        ('hemo_15', 'Hemo-15'),
    )
    # The bandaging and dressings list on the form, in its order.
    SUPPLIES = (
        ('cohesive_bandage', 'Cohesive bandage (Vetwrap)'),
        ('padding_bandage', 'Padding bandage (Soffban)'),
        ('gamgee', 'Gamgee'),
        ('crepe_bandage', 'Crepe bandage'),
        ('adhesive_bandage', 'Adhesive bandage (Elastoplast)'),
        ('non_stick_dressing', 'Non-stick dressing (Melolin)'),
        ('poultice', 'Poultice dressing (Animalintex)'),
        ('foam_dressing', 'Foam dressing (Allevyn)'),
        ('hydrogel', 'Hydrogel (Intrasite)'),
        ('wound_wash', 'Antiseptic wound wash'),
        ('hoof_poultice', 'Hoof poultice boot'),
        ('robert_jones', 'Robert Jones bandage'),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['horse', 'follow_up_date'], name='vet_horse_followup'),
        ]

    def __str__(self):
        return f"{self.horse.name} - {self.reason} ({self.date})"

    @property
    def check_labels(self):
        """The names of the ticked checks, in the order of the list."""
        ticked = set(self.checks or [])
        return [label for key, label in self.CHECKS if key in ticked]

    @property
    def supply_lines(self):
        """``[(name, quantity)]`` of the bandaging and dressings used."""
        used = self.supplies or {}
        return [(label, used[key]) for key, label in self.SUPPLIES if used.get(key)]


class VisitPhoto(models.Model):
    """A photo of a horse that belongs to one vet visit: the injury on
    that day, an X-ray, the vet's notes (docs/TRAINING_BOARD_REDESIGN_PLAN.md,
    9.13).

    The same shape as ``ConditionPhoto``: the photo itself is a
    ``core.HorsePhoto`` (with the Vet visit category), so it is also in the
    horse's Photos card, and the horse's photo rules apply to it. This row
    only says which visit it is of. A visit that is for an injury shows
    its photos in that injury also (``health.injury_photos``).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    visit = models.ForeignKey(
        VetVisit, on_delete=models.CASCADE, related_name='photo_links'
    )
    photo = models.OneToOneField(
        'core.HorsePhoto', on_delete=models.CASCADE, related_name='visit_link'
    )

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return f"Photo {self.photo_id} of vet visit {self.visit_id}"


class Treatment(models.Model):
    """Care that the yard gives a horse itself, not the vet: walking in
    hand, stretches, a new bandage, cold hosing (docs/INJURY_CARE_PLAN.md,
    2.2). Most often it is for an injury, and the injury shows it.

    A treatment has no cost and makes no charge: the vet's work and its
    cost are a ``VetVisit``.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey(
        'core.Horse', on_delete=models.CASCADE, related_name='treatments'
    )
    # The injury or condition that the treatment is for, of the same horse
    # (health.treatments.TreatmentForm). Empty for care that is for no
    # condition. A condition that is deleted leaves its treatments.
    condition = models.ForeignKey(
        MedicalCondition, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='treatments', verbose_name='For an injury or condition',
    )
    date = models.DateField()
    what = models.CharField('What did you do?', max_length=200)
    minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-pk']
        indexes = [
            models.Index(fields=['horse', 'date'], name='treatment_horse_date'),
        ]

    def __str__(self):
        return f"{self.horse.name} - {self.what} ({self.date})"


class TreatmentPhoto(models.Model):
    """A photo of a horse that belongs to one treatment: the bandage that
    was put on, the leg after cold hosing.

    The same shape as ``VisitPhoto``: the photo itself is a
    ``core.HorsePhoto`` (with the Injury category), so it is also in the
    horse's Photos card. A treatment that is for an injury shows its
    photos in that injury also (``health.injury_photos.condition_photos``).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    treatment = models.ForeignKey(
        Treatment, on_delete=models.CASCADE, related_name='photo_links'
    )
    photo = models.OneToOneField(
        'core.HorsePhoto', on_delete=models.CASCADE, related_name='treatment_link'
    )

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return f"Photo {self.photo_id} of treatment {self.treatment_id}"


class BreedingRecord(AddedBy):
    """Breeding and foaling record for a mare."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        COVERED = 'covered', 'Covered'
        CONFIRMED = 'confirmed', 'Confirmed In-Foal'
        BORN = 'born', 'Born'
        LOST = 'lost', 'Lost'
        BARREN = 'barren', 'Barren'

    class FoalSex(models.TextChoices):
        COLT = 'colt', 'Colt'
        FILLY = 'filly', 'Filly'

    class FoalColour(models.TextChoices):
        BAY = 'bay', 'Bay'
        CHESTNUT = 'chestnut', 'Chestnut'
        GREY = 'grey', 'Grey'
        BLACK = 'black', 'Black'
        BROWN = 'brown', 'Brown'
        PALOMINO = 'palomino', 'Palomino'
        SKEWBALD = 'skewbald', 'Skewbald'
        PIEBALD = 'piebald', 'Piebald'
        ROAN = 'roan', 'Roan'
        DUN = 'dun', 'Dun'
        CREAM = 'cream', 'Cream'
        OTHER = 'other', 'Other'

    mare = models.ForeignKey(
        'core.Horse', on_delete=models.CASCADE, related_name='breeding_records',
        limit_choices_to={'sex': 'mare'}
    )
    stallion_name = models.CharField(max_length=200)
    date_covered = models.DateField()
    date_scanned_14_days = models.DateField(null=True, blank=True, help_text="In-foal scan")
    date_scanned_heartbeat = models.DateField(null=True, blank=True)
    date_foal_due = models.DateField(null=True, blank=True)
    foal = models.ForeignKey(
        'core.Horse', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='birth_record'
    )
    foal_dob = models.DateField(null=True, blank=True)
    foal_sex = models.CharField(max_length=20, choices=FoalSex.choices, blank=True)
    foal_colour = models.CharField(max_length=20, choices=FoalColour.choices, blank=True)
    foal_microchip = models.CharField(max_length=100, blank=True)
    foaling_notes = models.TextField(blank=True)
    weaned_date = models.DateField(
        null=True, blank=True, help_text="When the foal was weaned (split from the mare)",
    )
    weaning_notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.COVERED
    )
    ehv_reminders_sent = models.CharField(
        max_length=20, blank=True,
        help_text="Comma-separated list of EHV reminder months already sent (e.g. 5,7)"
    )
    due_date_is_manual = models.BooleanField(
        default=False,
        help_text="True when the foal due date was typed in rather than worked "
                  "out as 340 days from the last covering.",
    )
    breeding_reminders_sent = models.CharField(
        max_length=200, blank=True,
        help_text="Comma-separated keys of owner reminders already sent "
                  "(scan14, heartbeat, foal30, foal7)",
    )
    foaling_watch = models.JSONField(
        default=dict, blank=True,
        help_text='Foaling-watch checklist: {"items": {key: true}, "notes": ""}',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date_covered']

    def __str__(self):
        return f"{self.mare.name} x {self.stallion_name} ({self.date_covered})"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._loaded_date_covered = self.date_covered

    def _rearm_ehv_if_covering_moved(self):
        """A corrected covering date moves the EHV doses: send them again.

        Returns True when the sent months were cleared. Without this the
        month-5 reminder went out for the old date and never for the new.
        """
        if (
            self.pk and self._loaded_date_covered and self.ehv_reminders_sent
            and self.date_covered != self._loaded_date_covered
        ):
            self.ehv_reminders_sent = ''
            return True
        return False

    def save(self, *args, **kwargs):
        if self._rearm_ehv_if_covering_moved() and kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = list(kwargs['update_fields']) + ['ehv_reminders_sent']
        if self.date_covered and not self.due_date_is_manual:
            self.date_foal_due = self.date_covered + timedelta(days=self.GESTATION_DAYS)
        elif not self.date_foal_due and self.date_covered:
            self.date_foal_due = self.date_covered + timedelta(days=self.GESTATION_DAYS)
        super().save(*args, **kwargs)
        self._sync_coverings_from_date()
        self._loaded_date_covered = self.date_covered

    def _sync_coverings_from_date(self):
        """Keep the covering history and ``date_covered`` in step.

        A record created straight from the form (one date) gets its first
        Covering row; editing that date on a record with a single covering
        moves the row. Records with several coverings are driven the other
        way round: their ``date_covered`` follows the latest Covering.
        """
        if getattr(self, '_syncing_coverings', False) or not self.date_covered:
            return
        coverings = list(self.coverings.all())
        if not coverings:
            Covering(record=self, date=self.date_covered).save(_skip_sync=True)
        elif (len(coverings) == 1
              and self._loaded_date_covered != self.date_covered
              and coverings[0].date != self.date_covered):
            coverings[0].date = self.date_covered
            coverings[0].save(update_fields=['date'], _skip_sync=True)

    def sync_from_coverings(self):
        """Recompute ``date_covered`` (and the due date unless typed in)
        from the covering rows. Called by Covering.save/delete."""
        latest = self.coverings.order_by('-date').values_list('date', flat=True).first()
        if latest is None:
            return
        changed = []
        if self.date_covered != latest:
            self.date_covered = latest
            changed.append('date_covered')
            if self._rearm_ehv_if_covering_moved():
                changed.append('ehv_reminders_sent')
        if not self.due_date_is_manual:
            due = latest + timedelta(days=self.GESTATION_DAYS)
            if self.date_foal_due != due:
                self.date_foal_due = due
                changed.append('date_foal_due')
        if changed:
            self._syncing_coverings = True
            try:
                super().save(update_fields=changed + ['updated_at'])
            finally:
                self._syncing_coverings = False
            self._loaded_date_covered = self.date_covered

    @property
    def ehv_vaccination_dates(self):
        """Calculate EHV 1,4 vaccination dates at months 5, 7, 9 from covering."""
        if not self.date_covered:
            return {}
        return {
            5: Vaccination._add_months(self.date_covered, 5),
            7: Vaccination._add_months(self.date_covered, 7),
            9: Vaccination._add_months(self.date_covered, 9),
        }

    # How early an EHV jab still counts for its month: the reminder goes out
    # 14 days before, so a jab given then (or a little sooner) is that dose.
    EHV_EARLY_DAYS = 21
    EHV_LATE_DAYS = 7

    @classmethod
    def ehv_dates_given(cls, records):
        """``{mare_id: [date, ...]}``: the EHV doses recorded on the mares of
        ``records`` that can count for their months. One query."""
        windows = [dates for dates in (record.ehv_vaccination_dates for record in records) if dates]
        if not windows:
            return {}
        given = {}
        for mare_id, day in Vaccination.objects.filter(
            horse_id__in={record.mare_id for record in records},
            vaccination_type__name__icontains='EHV',
            date_given__gte=min(min(dates.values()) for dates in windows) - timedelta(days=cls.EHV_EARLY_DAYS),
            date_given__lte=max(max(dates.values()) for dates in windows) + timedelta(days=cls.EHV_LATE_DAYS),
        ).order_by().values_list('horse_id', 'date_given'):
            given.setdefault(mare_id, []).append(day)
        return given

    def ehv_months_done(self, given=None):
        """Months (5, 7, 9) whose EHV dose is already recorded on the mare.

        A Vaccination whose type name contains "EHV", given in that month's
        window. Without this, the dashboard row (and the owner email) for a
        dose stayed until 7 days after its due date, even once recorded.

        ``given``: this mare's dates from ``ehv_dates_given``, for a caller
        with many mares. Without it, one query.
        """
        dates = self.ehv_vaccination_dates
        if not dates:
            return set()
        if given is None:
            given = self.ehv_dates_given([self]).get(self.mare_id, ())
        return {
            month for month, due in dates.items()
            if any(
                due - timedelta(days=self.EHV_EARLY_DAYS) <= day <= due + timedelta(days=self.EHV_LATE_DAYS)
                for day in given
            )
        }

    @property
    def sent_ehv_months(self):
        if not self.ehv_reminders_sent:
            return set()
        return {int(m) for m in self.ehv_reminders_sent.split(',') if m.strip()}

    # ── Operational helpers (used by the breeding list and the mare page) ──

    GESTATION_DAYS = 340
    ACTIVE_STATUSES = ('covered', 'confirmed')
    HEARTBEAT_SCAN_BY_DAY = 60

    @property
    def season(self):
        """The breeding season (year of the first covering)."""
        first = self.first_covering_date
        return first.year if first else (self.date_covered.year if self.date_covered else None)

    @property
    def first_covering_date(self):
        dates = [c.date for c in self.coverings.all()]
        return min(dates) if dates else self.date_covered

    @property
    def covering_count(self):
        return self.coverings.count()

    @property
    def sent_reminder_keys(self):
        if not self.breeding_reminders_sent:
            return set()
        return {k.strip() for k in self.breeding_reminders_sent.split(',') if k.strip()}

    @property
    def can_add_covering(self):
        """A covering can be added while the mare is not confirmed in foal
        and has not foaled: first covers, repeat covers in the same cycle,
        and re-covers after a negative scan."""
        return self.status in ('covered', 'barren')

    # ── Foal helpers (the foal's own page and the mare's Foals table) ──

    @property
    def foal_days_old(self):
        if not self.foal_dob:
            return None
        return (timezone.localdate() - self.foal_dob).days

    @property
    def foal_age_label(self):
        days = self.foal_days_old
        if days is None or days < 0:
            return ''
        if days < 14:
            return f'{days} day{"s" if days != 1 else ""} old'
        if days < 90:
            weeks = days // 7
            return f'{weeks} week{"s" if weeks != 1 else ""} old'
        months = days // 30
        if days < 365:
            return f'{months} month{"s" if months != 1 else ""} old'
        years = days // 365
        return f'{years} year{"s" if years != 1 else ""} old'

    @property
    def is_weaned(self):
        return self.weaned_date is not None

    @property
    def can_wean(self):
        return self.status == self.Status.BORN and self.foal_dob is not None and not self.is_weaned

    @property
    def weaning_due(self):
        """A guide date: six months from birth."""
        if not self.foal_dob:
            return None
        return Vaccination._add_months(self.foal_dob, 6)

    # Foaling-watch checklist, in the order the yard works through it.
    FOALING_WATCH_ITEMS = (
        ('foaling_box', 'Moved to foaling box / paddock'),
        ('udder', 'Udder filling or waxing seen'),
        ('milk', 'Milk calcium test started'),
        ('vet', 'Vet on call confirmed'),
        ('kit', 'Foaling kit and camera ready'),
        ('owner', 'Owner informed of the plan'),
    )
    FOALING_WATCH_DAYS = 21

    @property
    def watch_items(self):
        """[(key, label, done)] for the foaling-watch checklist."""
        done = (self.foaling_watch or {}).get('items', {})
        return [(key, label, bool(done.get(key))) for key, label in self.FOALING_WATCH_ITEMS]

    @property
    def watch_done_count(self):
        return sum(1 for _, _, done in self.watch_items if done)

    @property
    def watch_notes(self):
        return (self.foaling_watch or {}).get('notes', '')

    @property
    def on_foaling_watch(self):
        """Within three weeks of the due date, or past it, and still carrying."""
        days = self.days_to_foal_due
        return days is not None and days <= self.FOALING_WATCH_DAYS

    @property
    def scan_14_result(self):
        return self._latest_scan_result(PregnancyScan.ScanType.DAY_14)

    @property
    def scan_heartbeat_result(self):
        return self._latest_scan_result(PregnancyScan.ScanType.HEARTBEAT)

    def _latest_scan_result(self, scan_type):
        scans = [s for s in self.scans.all() if s.scan_type == scan_type]
        if not scans:
            return ''
        return max(scans, key=lambda s: (s.date, s.pk)).result

    @property
    def is_active_pregnancy(self):
        """Covered or confirmed: the mare is (or may be) carrying."""
        return self.status in self.ACTIVE_STATUSES

    @property
    def can_record_foaling(self):
        """Foaling can be recorded while the pregnancy is still open."""
        return self.is_active_pregnancy and self.foal_id is None

    @property
    def next_scan(self):
        """Which scan is still to come on an open pregnancy: '14-day',
        'heartbeat', or None when both are in (or the record is closed)."""
        if not self.is_active_pregnancy:
            return None
        if self.status == self.Status.COVERED and not self.date_scanned_14_days:
            return '14-day'
        # A confirmed record without a heartbeat scan wants one early on; a
        # reconciled older record well past that point is left alone.
        day = self.day_of_gestation
        if not self.date_scanned_heartbeat and day is not None and day <= self.HEARTBEAT_SCAN_BY_DAY:
            return 'heartbeat'
        return None

    @property
    def day_of_gestation(self):
        """Days since covering (today), or None when not applicable."""
        if not self.date_covered or not self.is_active_pregnancy:
            return None
        return (timezone.localdate() - self.date_covered).days

    @property
    def gestation_progress(self):
        """0-100 percent of a 340-day gestation, clamped."""
        day = self.day_of_gestation
        if day is None:
            return 0
        return max(0, min(100, round(day * 100 / self.GESTATION_DAYS)))

    @property
    def days_to_foal_due(self):
        """Signed days until the due date (negative = past)."""
        if not self.date_foal_due or not self.is_active_pregnancy:
            return None
        return (self.date_foal_due - timezone.localdate()).days

    @property
    def is_due_soon(self):
        days = self.days_to_foal_due
        return days is not None and 0 <= days <= 14

    @property
    def is_past_due(self):
        days = self.days_to_foal_due
        return days is not None and days < 0

    @property
    def next_ehv(self):
        """The next EHV-1,4 dose still to come: {'month', 'date', 'sent'}.

        Only for open pregnancies. ``sent`` says whether the owner reminder
        for that month has already gone out.
        """
        if not self.is_active_pregnancy:
            return None
        today = timezone.localdate()
        sent = self.sent_ehv_months
        for month, ehv_date in sorted(self.ehv_vaccination_dates.items()):
            if ehv_date >= today:
                return {'month': month, 'date': ehv_date, 'sent': month in sent}
        return None

class Covering(models.Model):
    """One covering (or insemination) of a mare within a breeding record.

    A mare is usually covered two or three times in a cycle, and covered
    again after a negative scan. The record's ``date_covered`` follows the
    latest covering, and the foal due date follows it unless typed in.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Method(models.TextChoices):
        NATURAL = 'natural', 'Natural cover'
        AI_FRESH = 'ai_fresh', 'AI — fresh'
        AI_CHILLED = 'ai_chilled', 'AI — chilled'
        AI_FROZEN = 'ai_frozen', 'AI — frozen'
        UNKNOWN = '', 'Not recorded'

    record = models.ForeignKey(
        BreedingRecord, on_delete=models.CASCADE, related_name='coverings',
    )
    date = models.DateField()
    method = models.CharField(max_length=20, choices=Method.choices, blank=True)
    stallion_name = models.CharField(
        max_length=200, blank=True,
        help_text="Leave blank when it is the record's stallion",
    )
    vet = models.ForeignKey(
        'billing.ServiceProvider', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='coverings',
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'pk']

    def __str__(self):
        return f"{self.record.mare.name} covered {self.date}"

    @property
    def stallion(self):
        return self.stallion_name or self.record.stallion_name

    def save(self, *args, _skip_sync=False, **kwargs):
        super().save(*args, **kwargs)
        if not _skip_sync:
            self.record.sync_from_coverings()

    def delete(self, *args, **kwargs):
        record = self.record
        super().delete(*args, **kwargs)
        record.sync_from_coverings()


class FoalNote(models.Model):
    """A dated note on a foal: how it is doing, what was done, what to
    watch. Kept on the breeding record so the foal's story stays with its
    birth even before it has a horse record of its own."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    record = models.ForeignKey(
        BreedingRecord, on_delete=models.CASCADE, related_name='foal_notes',
    )
    date = models.DateField()
    note = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-pk']

    def __str__(self):
        return f"{self.record.mare.name}'s foal, {self.date}: {self.note[:40]}"


class PregnancyScan(models.Model):
    """One pregnancy scan on a breeding record, with its result.

    The record keeps ``date_scanned_14_days`` / ``date_scanned_heartbeat``
    as the latest positive dates (the EHV schedule and older screens use
    them); this is the full history, negatives included, so a season with
    a re-cover reads as one story.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class ScanType(models.TextChoices):
        DAY_14 = '14_day', '14-day scan'
        HEARTBEAT = 'heartbeat', 'Heartbeat scan'
        SEX = 'sex', 'Sexing scan'
        OTHER = 'other', 'Other scan'

    class Result(models.TextChoices):
        IN_FOAL = 'in_foal', 'In foal'
        NOT_IN_FOAL = 'not_in_foal', 'Not in foal'
        TWINS = 'twins', 'Twins'
        INCONCLUSIVE = 'inconclusive', 'Inconclusive'

    record = models.ForeignKey(
        BreedingRecord, on_delete=models.CASCADE, related_name='scans',
    )
    date = models.DateField()
    scan_type = models.CharField(max_length=20, choices=ScanType.choices)
    result = models.CharField(max_length=20, choices=Result.choices)
    vet = models.ForeignKey(
        'billing.ServiceProvider', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='pregnancy_scans',
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'pk']

    def __str__(self):
        return f"{self.record.mare.name} {self.get_scan_type_display()} {self.date}: {self.get_result_display()}"

    @property
    def positive(self):
        return self.result in (self.Result.IN_FOAL, self.Result.TWINS)

