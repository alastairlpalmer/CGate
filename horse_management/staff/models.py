"""The people who work at the yard (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1).

A member of staff is not a login. Some staff have no login (a weekend
helper), and some logins are not staff (the vet, the accountant). So a
StaffMember can link to a login, and logins and access stay in Settings.

Personal data: the emergency contact is encrypted in the database, and is
deleted when the person leaves (docs/DATA_RETENTION.md). There is no
health data here: no sickness reasons, no medical notes.
"""

from __future__ import annotations

import calendar
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from simple_history.models import HistoricalRecords

from core.fields import EncryptedTextField
from core.models import validate_file_size
from core.uploads import validate_file_content
from organisations.fields import organisation_key, unique_in_yard
from organisations.files import YardPath
from organisations.managers import OrgScopedManager

# A certificate shows in Notifications this many days before it expires.
DUE_DAYS = 30

EMERGENCY_FIELDS = ('emergency_name', 'emergency_phone', 'emergency_relationship')

IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'webp', 'heic', 'heif']


class StaffQuerySet(models.QuerySet):
    def current(self):
        return self.filter(is_active=True)

    def leavers(self):
        return self.filter(is_active=False)


class StaffMember(models.Model):
    organisation = organisation_key()

    class PayType(models.TextChoices):
        HOURLY = 'hourly', 'Hourly'
        SALARY = 'salary', 'Salary'

    name = models.CharField(max_length=120)
    job_title = models.CharField(
        max_length=100, blank=True, help_text='For example: Groom, Yard manager, Rider.',
    )
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    # The site names the person works at (Location.site). Empty: no site
    # given, or a yard with one site.
    sites = models.JSONField(default=list, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(
        'Left on', null=True, blank=True,
        help_text='Only when the person has left. The emergency contact is then deleted.',
    )
    is_active = models.BooleanField(default=True, editable=False)
    photo = models.ImageField(
        upload_to=YardPath('staff/photos/'), blank=True, null=True,
        validators=[FileExtensionValidator(allowed_extensions=IMAGE_EXTENSIONS), validate_file_size,
                    validate_file_content],
    )
    # A login is a member of staff once in each yard (unique_in_yard below).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='staff_members', verbose_name='Login',
    )
    notes = models.TextField(blank=True)
    # Hourly or salary, for the week sheet and Payroll (owners and staff
    # feedback, December 2026). No rate, no NI number, no tax code, no
    # bank details: those stay in Xero (docs/OWNERS_AND_STAFF_FEEDBACK_PLAN.md).
    pay_type = models.CharField(
        'Pay', max_length=10, choices=PayType.choices, blank=True, default='', db_default='',
        help_text='The rate, NI number, tax code and bank details stay in Xero.',
    )

    # Hours (phase S2; feature staff_hours). The usual week: hours for
    # Monday to Sunday, as text ("8", "7.5", or "" for no work). The week
    # sheet starts from it.
    usual_hours = models.JSONField(default=list, blank=True)
    irregular_hours = models.BooleanField(
        'Irregular hours', default=False,
        help_text='Hours that change from week to week (for example, weekend or casual work). '
                  'Holiday then builds up at 12.07% of the hours worked.',
    )
    holiday_allowance = models.DecimalField(
        'Holiday allowance (days a year)', max_digits=5, decimal_places=1, null=True, blank=True,
        help_text='For regular hours. Include bank holidays if the person gets them as holiday.',
    )
    leave_year_start = models.PositiveSmallIntegerField(
        'Leave year starts in', default=1, choices=[(n, calendar.month_name[n]) for n in range(1, 13)],
    )
    opted_out_48h = models.BooleanField('Opted out of the 48-hour week', default=False)
    opt_out_date = models.DateField('Opt-out signed on', null=True, blank=True)
    opt_out_file = models.FileField(
        'Signed opt-out form', upload_to=YardPath('staff/opt-outs/%Y/'), blank=True, null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['pdf', *IMAGE_EXTENSIONS]),
            validate_file_size,
            validate_file_content,
        ],
    )

    # Encrypted (core.fields): needed on the day of an accident, and
    # nowhere else.
    emergency_name = EncryptedTextField('Emergency contact', blank=True)
    emergency_phone = EncryptedTextField('Emergency phone', blank=True)
    emergency_relationship = EncryptedTextField(
        'Relationship', blank=True, help_text='For example: partner, parent.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrgScopedManager.from_queryset(StaffQuerySet)()
    # Changes to a person's details (core/audit.py). It holds personal
    # data, so a deletion clears it too (staff/gdpr.py).
    history = HistoricalRecords(excluded_fields=['updated_at'])

    class Meta:
        ordering = ['name']
        verbose_name = 'member of staff'
        verbose_name_plural = 'staff'
        constraints = [unique_in_yard('user', name='staffmember_one_per_login_in_yard')]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('staff_detail', args=[self.pk])

    @property
    def has_emergency_contact(self):
        return any(getattr(self, name) for name in EMERGENCY_FIELDS)

    def usual_for(self, weekday):
        """The usual hours on a weekday (0 = Monday), or None."""
        values = self.usual_hours or []
        if weekday >= len(values) or values[weekday] in (None, ''):
            return None
        try:
            hours = Decimal(str(values[weekday]))
        except InvalidOperation:
            return None
        return hours if hours > 0 else None

    @property
    def has_usual_week(self):
        return any(self.usual_for(day) for day in range(7))

    def works_on(self, day):
        """True when the person worked at the yard on ``day``: on or after
        the start date, and not after the day they left."""
        if self.start_date and day < self.start_date:
            return False
        if self.end_date and day > self.end_date:
            return False
        return True

    def clear_emergency_contact(self):
        """Delete the emergency contact, from the row and from its history."""
        blank = {name: '' for name in EMERGENCY_FIELDS}
        for name, value in blank.items():
            setattr(self, name, value)
        if self.pk:
            self.skip_history_when_saving = True
            try:
                self.save(update_fields=list(blank))
            finally:
                del self.skip_history_when_saving
            self.history.update(**blank)


class Certificate(models.Model):
    organisation = organisation_key()
    objects = OrgScopedManager()

    class Kind(models.TextChoices):
        FIRST_AID = 'first_aid', 'First aid'
        TRAILER = 'trailer_licence', 'Trailer licence'
        BHS = 'bhs_stage', 'BHS stage'
        OTHER = 'other', 'Other'

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name='certificates')
    kind = models.CharField('Type', max_length=20, choices=Kind.choices, default=Kind.FIRST_AID)
    title = models.CharField(
        'Name', max_length=120, blank=True,
        help_text='For example: BHS Stage 2. Needed for the type Other.',
    )
    number = models.CharField('Certificate number', max_length=80, blank=True)
    expiry_date = models.DateField('Expires on', null=True, blank=True, help_text='Leave empty if it does not expire.')
    file = models.FileField(
        'Copy of the certificate', upload_to=YardPath('staff/certificates/%Y/%m/'), blank=True, null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['pdf', *IMAGE_EXTENSIONS]),
            validate_file_size,
            validate_file_content,
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['kind', 'title', '-expiry_date']

    def __str__(self):
        return self.label

    @property
    def label(self):
        if self.title:
            return self.title
        return self.get_kind_display()

    @property
    def renewal_key(self):
        """Certificates with the same key are one certificate, renewed."""
        return (self.staff_id, self.kind, self.title.strip().lower())

    def state(self, today=None):
        """'expired', 'due' (within DUE_DAYS), 'valid', or 'no_expiry'."""
        if self.expiry_date is None:
            return 'no_expiry'
        today = today or timezone.localdate()
        if self.expiry_date < today:
            return 'expired'
        if self.expiry_date <= today + timedelta(days=DUE_DAYS):
            return 'due'
        return 'valid'


# ── Hours, day marks and the month lock (phase S2) ──────────────────────────
#
# The Office types the hours: no clock-in. These are working time and
# minimum wage records (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, 3.5): every
# change stays in the record history, with a reason when the month is
# locked. Kept for STAFF_RECORDS_YEARS (staff/gdpr.py).


class WorkDay(models.Model):
    """The hours a person worked on one day. A split day is one total."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name='work_days')
    date = models.DateField()
    hours = models.DecimalField(max_digits=4, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords(excluded_fields=['updated_at'])

    class Meta:
        ordering = ['date']
        constraints = [
            models.UniqueConstraint(fields=['staff', 'date'], name='staff_workday_one_a_day'),
            models.CheckConstraint(
                condition=models.Q(hours__gt=0) & models.Q(hours__lte=24), name='staff_workday_hours_in_a_day',
            ),
        ]

    def __str__(self):
        return f'{self.staff} {self.date}: {self.hours}'


class DayMark(models.Model):
    """Holiday, a day off or an absence, for all or half of a day.

    No reason for an absence: a reason can be health data."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Kind(models.TextChoices):
        HOLIDAY = 'holiday', 'Holiday'
        DAY_OFF = 'day_off', 'Day off'
        ABSENT = 'absent', 'Absent'

    LETTER = {Kind.HOLIDAY: 'H', Kind.DAY_OFF: 'O', Kind.ABSENT: 'A'}

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name='day_marks')
    date = models.DateField()
    kind = models.CharField(max_length=10, choices=Kind.choices)
    half_day = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    history = HistoricalRecords()

    class Meta:
        ordering = ['date']
        constraints = [
            models.UniqueConstraint(fields=['staff', 'date'], name='staff_daymark_one_a_day'),
        ]

    def __str__(self):
        return f'{self.staff} {self.date}: {self.get_kind_display()}'

    @property
    def days(self):
        """How much of a day: 1 or 0.5."""
        return Decimal('0.5') if self.half_day else Decimal('1')


class EnteredWeek(models.Model):
    """The Office saved this person's week (Monday to Sunday). A week that
    nobody saved shows as "not entered", even when the person usually
    works no hours."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name='entered_weeks')
    week_start = models.DateField()
    saved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    saved_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['staff', 'week_start'], name='staff_enteredweek_once'),
        ]


class MonthLock(models.Model):
    """A month sent to payroll. A later change to its hours needs a reason."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    month = models.DateField(help_text='The first day of the month.')
    locked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    locked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-month']
        constraints = [unique_in_yard('month', name='monthlock_once_in_yard')]

    def __str__(self):
        return f'{self.month:%B %Y}'


class MonthNote(models.Model):
    """The extras of one person in one month, for Payroll: overtime, a
    bonus, expenses. Free text, typed by the Office: the app does not
    calculate pay (owners and staff feedback, December 2026)."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name='month_notes')
    month = models.DateField(help_text='The first day of the month.')
    extras = models.CharField(max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords(excluded_fields=['updated_at'])

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['staff', 'month'], name='staff_monthnote_once'),
        ]

    def __str__(self):
        return f'{self.staff} {self.month:%B %Y}'


class Shift(models.Model):
    """One person on the rota on one day (phase S3): all day, the morning
    or the afternoon, at a site when the yard has more than one.

    A plan, not the hours worked (WorkDay). Holiday and days off are day
    marks (DayMark), not shifts."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Part(models.TextChoices):
        ALL_DAY = 'all', 'All day'
        MORNING = 'am', 'Morning'
        AFTERNOON = 'pm', 'Afternoon'

    staff = models.ForeignKey(StaffMember, on_delete=models.CASCADE, related_name='shifts')
    date = models.DateField()
    part = models.CharField(max_length=3, choices=Part.choices, default=Part.ALL_DAY)
    site = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date']
        constraints = [
            models.UniqueConstraint(fields=['staff', 'date'], name='staff_shift_one_a_day'),
        ]
        indexes = [models.Index(fields=['organisation', 'date'], name='staff_shift_yard_date')]

    def __str__(self):
        return f'{self.staff} {self.date}: {self.get_part_display()}'

    @property
    def value(self):
        """The rota cell's value (staff/rota.py)."""
        return f'{self.part}|{self.site}' if self.site else self.part

