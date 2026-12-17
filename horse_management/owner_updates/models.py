"""Updates to owners about their horses (docs/OWNER_UPDATES.md).

- ``OwnerUpdate``: one update about one horse, for every owner of the
  horse. The app drafts the weekly ones and the race news; the yard and
  the office add their own words, plans and photos, then send. Two have
  no horse: yard news, for every owner with a horse on the yard, and a
  note to one owner, which goes with their next email.
- ``OwnerLink``: a link that opens the horse's updates for one owner,
  with no password. It runs out, and the yard can stop it.
- ``RaceEntry``: a race the horse is entered for, and what happened.
  Each change of its status starts a draft update.
"""

import secrets
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from organisations.fields import organisation_key
from organisations.files import YardPath
from organisations.managers import OrgScopedManager

VOICE_EXTENSIONS = ('m4a', 'mp4', 'aac', 'mp3', 'ogg', 'oga', 'opus', 'webm', 'wav')
VOICE_MAX_BYTES = 10 * 1024 * 1024


def validate_voice_note(value):
    """A real sound file, at most 10 MB.

    The extension is checked by FileExtensionValidator. This reads the
    first bytes, so a file renamed to .m4a is refused.
    """
    if getattr(value, '_committed', False):
        return
    if value.size > VOICE_MAX_BYTES:
        raise ValidationError('A voice note can be 10 MB at most. Record a shorter one.')
    value.seek(0)
    head = value.read(16)
    value.seek(0)
    sound = (
        head[4:8] == b'ftyp'                                  # m4a, mp4
        or head.startswith(b'\x1a\x45\xdf\xa3')               # webm
        or head.startswith(b'OggS')                           # ogg, opus
        or head.startswith(b'ID3')                            # mp3 with tags
        or head[:2] in (b'\xff\xfb', b'\xff\xf3', b'\xff\xf2', b'\xff\xf1', b'\xff\xf9')  # mp3, aac
        or (head.startswith(b'RIFF') and head[8:12] == b'WAVE')
    )
    if not sound:
        raise ValidationError('This file is not a sound recording. Record the voice note again.')


class RaceEntry(models.Model):
    """A race the horse is entered for. Each change of status (entered,
    declared, non-runner, ran) starts a draft owner update."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        ENTERED = 'entered', 'Entered'
        DECLARED = 'declared', 'Declared'
        NON_RUNNER = 'non_runner', 'Non-runner'
        RAN = 'ran', 'Ran'

    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='race_entries')
    race_date = models.DateField('Race day')
    course = models.CharField(max_length=100)
    race_name = models.CharField('Race', max_length=200, blank=True)
    distance = models.CharField(max_length=50, blank=True, help_text='For example 2m 4f.')
    jockey = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ENTERED)
    position = models.PositiveSmallIntegerField('Finished', null=True, blank=True)
    runners = models.PositiveSmallIntegerField('Runners', null=True, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-race_date', 'horse__name']
        verbose_name_plural = 'race entries'

    def __str__(self):
        return f'{self.horse.name} at {self.course}, {self.race_date.day} {self.race_date:%b %Y}'

    @property
    def place(self):
        """"2nd of 12", or "" with no result."""
        if not self.position:
            return ''
        n = self.position
        suffix = 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
        return f'{n}{suffix}' + (f' of {self.runners}' if self.runners else '')


class OwnerUpdateQuerySet(models.QuerySet):
    def drafts(self):
        return self.filter(status=OwnerUpdate.Status.DRAFT)

    def sent(self):
        return self.filter(status=OwnerUpdate.Status.SENT)


class OwnerUpdate(models.Model):
    """One update about one horse, for every owner of the horse; or yard
    news, for every owner with a horse on the yard; or a note to one
    owner (``owner``), for that owner only."""

    organisation = organisation_key()

    class Kind(models.TextChoices):
        WEEKLY = 'weekly', 'Weekly update'
        QUICK = 'quick', 'Quick update'
        RACE = 'race', 'Race news'
        NEWS = 'news', 'Yard news'
        NOTE = 'note', 'Note to the owner'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        # Sent in quiet hours: it goes at the end of them (tasks.send_queued).
        QUEUED = 'queued', 'Waiting for the morning'
        SENT = 'sent', 'Sent'
        SKIPPED = 'skipped', 'Skipped'

    # Empty for yard news and for a note to one owner.
    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='owner_updates',
                              null=True, blank=True)
    # A note to one owner: only they get it, with their next email.
    owner = models.ForeignKey('core.Owner', on_delete=models.CASCADE, related_name='update_notes',
                              null=True, blank=True)
    # One quick message about several horses makes an update for each
    # horse with the same batch. An owner of more than one of them gets
    # the message once, with the names of their horses.
    batch = models.CharField(max_length=32, blank=True, default='', db_default='')
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.WEEKLY)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    summary = models.TextField(
        'What happened', blank=True,
        help_text='The app writes this from the records. Change it as you like.')
    comment = models.TextField(
        'A word from the yard', blank=True,
        help_text='Your own words: how the horse is, what you see.')
    plans = models.TextField(
        'Plans', blank=True, help_text='For example: aim for Newbury in March.')
    # Why the update needs a personal word before it can go: a vet visit,
    # a new condition, a large cost, a non-runner, or nothing recorded.
    held_for = models.JSONField(default=list, blank=True)
    photos = models.ManyToManyField('core.HorsePhoto', blank=True, related_name='owner_updates')
    voice_note = models.FileField(
        upload_to=YardPath('owner_updates/voice/%Y/%m/'), blank=True,
        validators=[FileExtensionValidator(VOICE_EXTENSIONS), validate_voice_note],
    )
    race_entry = models.ForeignKey(
        RaceEntry, on_delete=models.SET_NULL, null=True, blank=True, related_name='updates')
    send_after = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    # Who it went to: [{"owner": pk, "name": ..., "address": ...}]. The
    # owner's data export lists these; erasing an owner removes theirs.
    sent_to = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    sent_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrgScopedManager.from_queryset(OwnerUpdateQuerySet)()

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['horse', 'period_end'], condition=Q(kind='weekly'),
                name='one_weekly_update_per_horse_and_week'),
            # A note has its owner and no horse; yard news has neither; the
            # rest have a horse and no owner.
            models.CheckConstraint(
                condition=(Q(kind='note', owner__isnull=False, horse__isnull=True)
                           | Q(kind='news', owner__isnull=True, horse__isnull=True)
                           | (Q(owner__isnull=True, horse__isnull=False) & ~Q(kind__in=['note', 'news']))),
                name='owner_update_horse_or_owner_by_kind'),
        ]
        indexes = [models.Index(fields=['organisation', 'status', 'horse'], name='owner_update_yard_status')]

    def __str__(self):
        if self.horse_id:
            return f'{self.get_kind_display()} for {self.horse.name}'
        if self.owner_id:
            return f'Note to {self.owner.name}'
        return 'Yard news'

    @property
    def is_note(self):
        return self.kind == self.Kind.NOTE

    @property
    def is_news(self):
        return self.kind == self.Kind.NEWS

    @property
    def needs_word(self):
        """Held for a personal word, and the yard has not written one yet."""
        return bool(self.held_for) and not self.comment.strip()

    @property
    def has_text(self):
        return bool(self.summary.strip() or self.comment.strip() or self.plans.strip())

    @property
    def can_send(self):
        return self.status == self.Status.DRAFT and self.has_text and not self.needs_word

    @property
    def title(self):
        """The heading of the update in the email and on the owner's page."""
        if self.is_note:
            return 'A note from the yard'
        if self.is_news or not self.horse_id:
            return 'News from the yard'
        if self.kind == self.Kind.WEEKLY and self.period_end:
            return f'{self.horse.name}: the week to {self.period_end.day} {self.period_end:%B}'
        if self.kind == self.Kind.RACE and self.race_entry_id:
            day = self.race_entry.race_date
            return f'{self.horse.name}: {self.race_entry.course}, {day.day} {day:%B}'
        return f'{self.horse.name}: news from the yard'


def _new_key():
    return secrets.token_urlsafe(32)


def link_expiry():
    return timezone.now() + timedelta(days=settings.OWNER_UPDATES_LINK_DAYS)


class OwnerLinkQuerySet(models.QuerySet):
    def live(self):
        return self.filter(revoked_at__isnull=True, expires_at__gt=timezone.now())


class OwnerLink(models.Model):
    """A link that opens a horse's updates for one owner, with no password.

    One for each owner of each horse, so the yard can stop one owner's
    link (a sale, a lost phone) and keep the others. It runs out
    OWNER_UPDATES_LINK_DAYS after the last update that carried it.
    """

    organisation = organisation_key()

    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='owner_links')
    owner = models.ForeignKey('core.Owner', on_delete=models.CASCADE, related_name='horse_links')
    key = models.CharField(max_length=64, unique=True, default=_new_key, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=link_expiry)
    revoked_at = models.DateTimeField(null=True, blank=True)
    last_opened_at = models.DateTimeField(null=True, blank=True)

    objects = OrgScopedManager.from_queryset(OwnerLinkQuerySet)()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['horse', 'owner'], condition=Q(revoked_at__isnull=True),
                name='one_open_owner_link_per_horse'),
        ]

    def __str__(self):
        return f'Link to {self.horse.name} for {self.owner.name}'

    @property
    def is_live(self):
        return self.revoked_at is None and self.expires_at > timezone.now()
