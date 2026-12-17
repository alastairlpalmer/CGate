"""The notification centre: one row per person per thing to know.

docs/SIDEBAR_AND_NOTIFICATIONS_PLAN.md, WP3. Three categories:

* ``action``: what needs doing, copied from the dashboard's attention list
  (core.dashboard.attention) by notifications.centre.sync_actions. A row
  closes itself (``resolved_at``) when the job is done or dismissed.
* ``movement``: a horse arrived, moved or left.
* ``money``: an invoice was paid or became overdue, or Xero sync failed.

Each person chooses, topic by topic, where each one goes: in the app, by
email, to their phone (NotificationTopicPreference). The topics are in
notifications/topics.py. A phone gets them by web push (PushSubscription,
notifications/push.py).
"""

from django.conf import settings
from django.db import models
from django.utils import timezone
from organisations.fields import organisation_key, unique_in_yard
from organisations.managers import OrgScopedManager


class Notification(models.Model):
    organisation = organisation_key()
    objects = OrgScopedManager()

    class Category(models.TextChoices):
        ACTION = 'action', 'Needs action'
        MOVEMENT = 'movement', 'Horse movements'
        MONEY = 'money', 'Money'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications',
    )
    category = models.CharField(max_length=20, choices=Category.choices)
    # What happened: an attention kind ('vaccination', 'invoice'…) or an
    # event ('arrived', 'moved', 'departed', 'invoice_paid'…). Picks the icon.
    kind = models.CharField(max_length=40)
    # Needs-action rows only: 'overdue', 'due' or 'info'.
    severity = models.CharField(max_length=10, blank=True)
    # Space-separated filter chips this row answers to (overdue, health,
    # yard, money, movement).
    tags = models.CharField(max_length=100, blank=True)
    title = models.CharField(max_length=200)
    body = models.CharField(max_length=500, blank=True)
    url = models.CharField(max_length=500, blank=True)
    due_date = models.DateField(null=True, blank=True)
    # Needs-action rows: their lines, buttons and dismiss tokens.
    data = models.JSONField(default=dict, blank=True)
    # The same thing never shows twice for one person.
    dedupe_key = models.CharField(max_length=200)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        constraints = [
            unique_in_yard('recipient', 'dedupe_key', name='notification_unique_per_person_in_yard'),
        ]
        indexes = [
            models.Index(fields=['recipient', 'read_at', 'resolved_at'], name='notification_unread_idx'),
        ]

    def __str__(self):
        return f'{self.title} → {self.recipient}'

    @property
    def is_unread(self):
        return self.read_at is None and self.resolved_at is None

    @property
    def is_open_action(self):
        return self.category == self.Category.ACTION and self.resolved_at is None

    @property
    def lines(self):
        """Needs-action lines, with their due dates as dates again."""
        from datetime import date
        result = []
        for line in (self.data or {}).get('lines', []):
            line = dict(line)
            due = line.get('due')
            line['due'] = date.fromisoformat(due) if due else None
            result.append(line)
        return result


class NotificationPreference(models.Model):
    """One person's choice for one category, as it was before there were
    topics. Nothing writes it now. It is read as the default for a topic
    the person has no NotificationTopicPreference for, so a choice made
    then still holds. No row means: in the app on, by email off."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notification_preferences',
    )
    category = models.CharField(max_length=20, choices=Notification.Category.choices)
    in_app = models.BooleanField(default=True)
    email = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'category'], name='notification_pref_unique'),
        ]

    def __str__(self):
        return f'{self.user} · {self.category}'


class NotificationTopicPreference(models.Model):
    """One person's choice for one topic (notifications.topics): in the
    app, by email, to their phone. No row means the default: what they
    chose for the topic's category before (NotificationPreference), and
    for the phone the topic's own default."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notification_topic_preferences',
    )
    topic = models.CharField(max_length=40)
    in_app = models.BooleanField(default=True)
    email = models.BooleanField(default=False)
    push = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'topic'], name='notification_topic_pref_unique'),
        ]

    def __str__(self):
        return f'{self.user} · {self.topic}'


class PushSettings(models.Model):
    """When one person's phone may get notifications."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='push_settings',
    )
    # The hour (0 to 23, the yard's time) of the day's summary of work.
    summary_hour = models.PositiveSmallIntegerField(default=7)
    # The summary goes only on a day that has overdue work.
    only_overdue = models.BooleanField(default=False)
    # No event goes to the phone from this hour to that hour. Both empty:
    # no quiet hours.
    quiet_from = models.PositiveSmallIntegerField(null=True, blank=True)
    quiet_to = models.PositiveSmallIntegerField(null=True, blank=True)
    # Not used since the summary is kept for each yard (PushSummarySent).
    # Kept so that the code of before can still run during a deploy.
    last_summary_on = models.DateField(null=True, blank=True)

    def __str__(self):
        return f'Phone settings of {self.user}'

    def is_quiet(self, hour):
        """Is ``hour`` (0 to 23) in this person's quiet hours?"""
        start, end = self.quiet_from, self.quiet_to
        if start is None or end is None or start == end:
            return False
        if start < end:
            return start <= hour < end
        return hour >= start or hour < end


class PushSummarySent(models.Model):
    """One person had the day's summary of one yard's work on their phone.

    The claim of the summary (notifications.tasks.send_push_summaries).
    The summary is the work of one yard, and the task runs once for each
    yard, so the claim is for each person in each yard: a person who
    works at two yards gets the summary of each yard. The nightly purge
    removes old rows (notifications.centre.purge_old).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    day = models.DateField()

    class Meta:
        constraints = [unique_in_yard('user', 'day', name='push_summary_once_a_day_in_yard')]

    def __str__(self):
        return f'Summary of {self.day} for {self.user}'


class PushSubscription(models.Model):
    """One browser or installed app that said yes to notifications.

    The browser makes the address (``endpoint``) and the two keys. A
    message to the address shows on that device and nowhere else. The
    address works only for a sender that has this yard's private key
    (PushKey), so the address alone lets nobody send.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='push_subscriptions',
    )
    endpoint = models.CharField(max_length=1000, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    # "iPhone", "Android phone": for the list in the profile.
    label = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    last_ok_at = models.DateTimeField(null=True, blank=True)
    # Sends that failed one after the other. A send that works sets 0.
    failures = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['-created_at', '-pk']

    def __str__(self):
        return f'{self.label or "Device"} of {self.user}'


class AppPushDevice(models.Model):
    """One iPhone with the C-Gate app that said yes to notifications
    (notifications/apns.py, docs/TESTFLIGHT_PLAN.md, item N2).

    The phone gets its ``token`` from Apple. A message to the token goes
    through Apple's push service, and only a sender with the app's Apple
    key (settings.APNS_*) can send it, so the token alone lets nobody
    send.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='app_push_devices',
    )
    # Hexadecimal, as the app gives it, in small letters.
    token = models.CharField(max_length=200, unique=True)
    # "iPhone": for the list in the profile.
    label = models.CharField(max_length=80, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    last_ok_at = models.DateTimeField(null=True, blank=True)
    # Sends that Apple refused for this token, one after the other. A
    # send that works sets 0.
    failures = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['-created_at', '-pk']

    def __str__(self):
        return f'{self.label or "iPhone"} of {self.user} (app)'


class PushKey(models.Model):
    """This yard's key pair for web push (VAPID, RFC 8292). One row.

    The app makes it the first time it is needed, so there is nothing to
    set on the server. The public key goes to each browser that turns
    notifications on. The private key signs each message; it is stored
    encrypted (core.encryption).
    """

    public_key = models.CharField(max_length=120)
    private_key = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return 'Web push key'
