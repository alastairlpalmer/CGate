"""The records of messaging capture (docs/MESSAGING_CAPTURE_PLAN.md).

None of them is specific to Telegram: ``platform`` says which messaging
app a link belongs to, so that a second app (WhatsApp) uses the same
tables.
"""

import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from organisations.fields import organisation_key
from organisations.managers import OrgScopedManager

# How long a code from the account page can be used.
LINK_CODE_MINUTES = 10


class Platform(models.TextChoices):
    TELEGRAM = 'telegram', 'Telegram'


class ChatLink(models.Model):
    """One person's account on a messaging app, linked to their EquiTab user.

    A message is accepted only from an account with a link. What the
    message can do is what the user's role can do.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chat_links')
    platform = models.CharField(max_length=20, choices=Platform.choices)
    # The id that the messaging app gives the person's account.
    external_id = models.CharField(max_length=64)
    # The name the person shows on the messaging app, for the account page.
    display_name = models.CharField(max_length=120, blank=True)
    # The person asked for their phone notifications in this chat also
    # (messaging/notify.py). Off until they turn it on.
    notify = models.BooleanField(default=False)
    linked_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            # One account on a messaging app is one EquiTab user.
            models.UniqueConstraint(fields=['platform', 'external_id'], name='messaging_link_one_account'),
            # One EquiTab user has one account on each messaging app.
            models.UniqueConstraint(fields=['platform', 'user'], name='messaging_link_one_user'),
        ]

    def __str__(self):
        return f'{self.get_platform_display()} link of {self.user}'


def hash_code(code):
    return hashlib.sha256(code.encode()).hexdigest()


class LinkCode(models.Model):
    """A code that links a messaging account to a user. Used one time.

    Only the hash is kept, as for a password reset: a copy of the table
    gives nobody a code that works.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    platform = models.CharField(max_length=20, choices=Platform.choices)
    code_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.get_platform_display()} link code of {self.user}'

    @classmethod
    def issue(cls, user, platform):
        """Make a new code for ``user`` and return it. Earlier codes stop."""
        cls.objects.filter(user=user, platform=platform, used_at__isnull=True).delete()
        code = secrets.token_urlsafe(18)
        cls.objects.create(
            user=user, platform=platform, code_hash=hash_code(code),
            expires_at=timezone.now() + timedelta(minutes=LINK_CODE_MINUTES),
        )
        return code


class Capture(models.Model):
    """One photo, note or feed out from a message, from arrival to the
    saved record."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Kind(models.TextChoices):
        PHOTO = 'photo', 'Photo'
        NOTE = 'note', 'Note'
        # "fed 1 large bale whitaker": feed put out in a field (messaging/feed.py).
        FEED = 'feed', 'Feed out'
        # The commands of messaging/commands.py.
        MOVE = 'move', 'Move'
        WEIGHT = 'weight', 'Weight'
        # A file (PDF, Word) for the Documents of a horse.
        DOCUMENT = 'document', 'Document'

    class State(models.TextChoices):
        NEEDS_HORSE = 'needs_horse', 'Needs a horse'
        NEEDS_CATEGORY = 'needs_category', 'Needs a photo type'
        # A feed out that the person has not confirmed.
        NEEDS_DETAILS = 'needs_details', 'Needs details'
        SAVED = 'saved', 'Saved'
        CANCELLED = 'cancelled', 'Cancelled'
        UNDONE = 'undone', 'Undone'

    link = models.ForeignKey(ChatLink, on_delete=models.CASCADE, related_name='captures')
    kind = models.CharField(max_length=10, choices=Kind.choices)
    state = models.CharField(max_length=20, choices=State.choices, default=State.NEEDS_HORSE)
    # A note's text, or a photo's caption.
    text = models.TextField(blank=True)
    # What the messaging app calls the file. The file is fetched when the
    # capture is saved, so a capture that is not completed keeps no file.
    file_ref = models.CharField(max_length=255, blank=True)
    # What the messaging app calls the message: the same message that
    # arrives two times makes one capture.
    message_ref = models.CharField(max_length=64)
    horse = models.ForeignKey('core.Horse', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    category = models.CharField(max_length=20, blank=True)
    photo = models.ForeignKey('core.HorsePhoto', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    # The saved note: the Diary of the horse (core.HorseNote).
    horse_note = models.ForeignKey('core.HorseNote', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    # Before 12 Dec 2026 a note was saved as a training note.
    note = models.ForeignKey('training.TrainingNote', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    # A feed out: where, what and how much. An empty value is one that the
    # person has not selected yet.
    location = models.ForeignKey('core.Location', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    feed_type = models.ForeignKey('billing.FeedType', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    unit = models.CharField(max_length=20, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    feed_out = models.ForeignKey('billing.FeedOut', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    # What else a kind needs: the day of a feed out ('day'), the name of a
    # file ('name'), and the id of the record that a move, a weight or a
    # document made ('placement', 'measurement', 'document').
    data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    saved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        constraints = [
            models.UniqueConstraint(fields=['link', 'message_ref'], name='messaging_capture_one_message'),
        ]
        indexes = [models.Index(fields=['link', 'state', '-created_at'], name='messaging_capture_open')]

    def __str__(self):
        return f'{self.get_kind_display()} from {self.link.user} ({self.get_state_display()})'

    @property
    def is_open(self):
        return self.state in (self.State.NEEDS_HORSE, self.State.NEEDS_CATEGORY, self.State.NEEDS_DETAILS)
