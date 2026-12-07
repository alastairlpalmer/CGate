"""The people who work at the yard (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, S1).

A member of staff is not a login. Some staff have no login (a weekend
helper), and some logins are not staff (the vet, the accountant). So a
StaffMember can link to a login, and logins and access stay in Settings.

Personal data: the emergency contact is encrypted in the database, and is
deleted when the person leaves (docs/DATA_RETENTION.md). There is no
health data here: no sickness reasons, no medical notes.
"""

from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from simple_history.models import HistoricalRecords

from core.fields import EncryptedTextField
from core.models import validate_file_size
from core.uploads import validate_file_content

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
        upload_to='staff/photos/', blank=True, null=True,
        validators=[FileExtensionValidator(allowed_extensions=IMAGE_EXTENSIONS), validate_file_size,
                    validate_file_content],
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='staff_member', verbose_name='Login',
    )
    notes = models.TextField(blank=True)
    # Encrypted (core.fields): needed on the day of an accident, and
    # nowhere else.
    emergency_name = EncryptedTextField('Emergency contact', blank=True)
    emergency_phone = EncryptedTextField('Emergency phone', blank=True)
    emergency_relationship = EncryptedTextField(
        'Relationship', blank=True, help_text='For example: partner, parent.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = StaffQuerySet.as_manager()
    # Changes to a person's details (core/audit.py). It holds personal
    # data, so a deletion clears it too (staff/gdpr.py).
    history = HistoricalRecords(excluded_fields=['updated_at'])

    class Meta:
        ordering = ['name']
        verbose_name = 'member of staff'
        verbose_name_plural = 'staff'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('staff_detail', args=[self.pk])

    @property
    def has_emergency_contact(self):
        return any(getattr(self, name) for name in EMERGENCY_FIELDS)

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
        'Copy of the certificate', upload_to='staff/certificates/%Y/%m/', blank=True, null=True,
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
