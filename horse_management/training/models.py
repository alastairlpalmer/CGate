"""Training: work types and the training log for each horse.

Phase 1 of docs/TRAINING_MODULE_PLAN.md. ``Activity`` is the only training
record (principle 5.1): the horse page, the Log and the bulk bar all make
activities, and later the lot board will too. Only Done activities count as
work (5.2).
"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from simple_history.models import HistoricalRecords
from organisations.fields import organisation_key, unique_in_yard
from organisations.managers import OrgScopedManager
from organisations.yard_settings import OneRowForEachYard, one_row_for_each_organisation


class WorkTypeQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class WorkType(models.Model):
    """A kind of work the yard defines, for example "Canter" or "Horse walker"."""

    organisation = organisation_key()

    class Kind(models.TextChoices):
        RIDDEN = 'ridden', 'Ridden'
        NOT_RIDDEN = 'not_ridden', 'Not ridden'
        REST = 'rest', 'Rest'

    class Effort(models.IntegerChoices):
        NONE = 0, 'None'
        EASY = 1, 'Easy'
        STEADY = 2, 'Steady'
        FAST = 3, 'Fast'

    name = models.CharField(max_length=60)
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.RIDDEN)
    effort = models.PositiveSmallIntegerField(
        choices=Effort.choices, default=Effort.EASY,
        help_text="How hard the work is. A rest work type has no effort.",
    )
    default_minutes = models.PositiveSmallIntegerField(
        null=True, blank=True,
        help_text="The usual length. A record with no minutes uses this.",
    )
    position = models.PositiveSmallIntegerField(default=0, help_text="Order in the lists. Lower comes first.")
    # Phase 5 (D8): the charge to the owner for one Done session. Empty: no
    # charge. Only a user with Full on Charges sets it (D11).
    price = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text='Charged to the owner for each Done session, unless the horse\'s livery includes exercise. Leave empty for no charge.',
    )
    is_active = models.BooleanField(default=True)

    objects = OrgScopedManager.from_queryset(WorkTypeQuerySet)()

    class Meta:
        ordering = ['position', 'name']
        constraints = [
            models.CheckConstraint(
                condition=(Q(kind='rest') & Q(effort=0)) | (~Q(kind='rest') & Q(effort__gt=0)),
                name='worktype_rest_has_no_effort',
            ),
            unique_in_yard('name', name='worktype_name_unique_in_yard'),
        ]

    def __str__(self):
        return self.name

    @property
    def is_rest(self):
        return self.kind == self.Kind.REST


# The effort a single record can set in place of its work type's effort.
EFFORT_OVERRIDE_CHOICES = [
    (WorkType.Effort.EASY, 'Easy'),
    (WorkType.Effort.STEADY, 'Steady'),
    (WorkType.Effort.FAST, 'Fast'),
]


class ActivityQuerySet(models.QuerySet):
    def done(self):
        return self.filter(status=Activity.Status.DONE)

    def not_confirmed(self, today=None):
        """Planned work whose date has passed (principle 5.2, D4)."""
        today = today or timezone.localdate()
        return self.filter(status=Activity.Status.PLANNED, date__lt=today)

    def for_timeline(self, today=None):
        """Facts only: Done and Did not work, dated today or earlier."""
        today = today or timezone.localdate()
        return self.filter(
            status__in=(Activity.Status.DONE, Activity.Status.NOT_DONE), date__lte=today,
        )


class Activity(models.Model):
    """One piece of work by one horse on one date."""

    organisation = organisation_key()

    class Status(models.TextChoices):
        PLANNED = 'planned', 'Planned'
        DONE = 'done', 'Done'
        NOT_DONE = 'not_done', 'Did not work'

    class Reason(models.TextChoices):
        UNSOUND = 'unsound', 'Lame or sore'
        VET = 'vet', 'Vet or treatment'
        FARRIER = 'farrier', 'Shoe off or farrier'
        RESTING = 'resting', 'Resting or box rest'
        WEATHER = 'weather', 'Weather or ground'
        NO_RIDER = 'no_rider', 'No rider'
        OTHER = 'other', 'Other'

    class Rating(models.IntegerChoices):
        GOOD = 3, 'Good'
        OK = 2, 'OK'
        POOR = 1, 'Poor'

    class Source(models.TextChoices):
        BOARD = 'board', 'Lot board'
        HORSE = 'horse', 'One horse'
        BULK = 'bulk', 'Bulk add'

    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='activities')
    date = models.DateField()
    work_type = models.ForeignKey(WorkType, on_delete=models.PROTECT, related_name='activities')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DONE)
    reason = models.CharField(max_length=10, choices=Reason.choices, blank=True)
    minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    effort = models.PositiveSmallIntegerField(
        choices=EFFORT_OVERRIDE_CHOICES, null=True, blank=True,
        help_text="Leave empty to use the work type's usual effort.",
    )
    notes = models.TextField(blank=True)
    # Board redesign (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 5.6). The
    # instruction is the plan for this horse on this date; ``notes`` is how
    # the work went. The rating goes only with Done.
    instructions = models.CharField(
        max_length=200, blank=True, verbose_name='Instruction',
        help_text='What the horse must do. It shows on the board and the printed sheet.',
    )
    rating = models.PositiveSmallIntegerField(
        choices=Rating.choices, null=True, blank=True, verbose_name='How it went',
    )
    source = models.CharField(max_length=12, choices=Source.choices, default=Source.HORSE)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    updated_at = models.DateTimeField(auto_now=True)
    # Phase 2b: the lot board.
    lot_day = models.ForeignKey(
        'LotDay', null=True, blank=True, on_delete=models.PROTECT, related_name='activities',
    )
    # True until someone changes this horse's work for the day (5.4).
    follows_lot = models.BooleanField(default=False)
    # The lot action that set the status: '' | 'done' | 'cancel'. Reopen
    # changes back only these rows (5.12).
    lot_action = models.CharField(max_length=8, blank=True)
    position = models.PositiveSmallIntegerField(default=0)
    # Planner phase 3 (PL6): the order of a rider's horses that are in no lot.
    rider_position = models.PositiveSmallIntegerField(default=0, db_default=0)
    # Phase 3: where, who and with what.
    venue = models.ForeignKey('Venue', null=True, blank=True, on_delete=models.PROTECT, related_name='activities')
    rider = models.ForeignKey('Rider', null=True, blank=True, on_delete=models.PROTECT, related_name='activities')
    rider_is_owner = models.BooleanField(default=False, help_text="The horse's owner rode or handled it.")
    gear = models.CharField(max_length=120, blank=True)
    # Phase 5 (D8): the price when the work became Done, kept after a price
    # change. The charge follows it, as health records' cost does
    # (billing ExtraCharge.linked_health_record).
    cost = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    extra_charge = models.OneToOneField(
        'billing.ExtraCharge', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='training_activity',
    )
    history = HistoricalRecords()

    objects = OrgScopedManager.from_queryset(ActivityQuerySet)()

    class Meta:
        ordering = ['-date', '-created_at', '-pk']
        verbose_name_plural = 'activities'
        constraints = [
            models.CheckConstraint(
                condition=(Q(status='not_done') & ~Q(reason='')) | (~Q(status='not_done') & Q(reason='')),
                name='activity_reason_only_when_not_done',
            ),
            models.UniqueConstraint(
                fields=['lot_day', 'horse'], condition=Q(lot_day__isnull=False),
                name='activity_one_row_per_horse_per_lot_day',
            ),
            models.CheckConstraint(
                condition=Q(rider__isnull=True) | Q(rider_is_owner=False),
                name='activity_rider_or_owner_not_both',
            ),
        ]
        indexes = [
            models.Index(fields=['horse', '-date'], name='activity_horse_date'),
            models.Index(fields=['organisation', 'date', 'status'], name='activity_yard_date_status'),
        ]

    def __str__(self):
        return f"{self.horse} · {self.work_type} · {self.date:%d %b %Y}"

    @property
    def effective_effort(self):
        return self.effort if self.effort is not None else self.work_type.effort

    @property
    def effort_label(self):
        return WorkType.Effort(self.effective_effort).label if self.effective_effort else ''

    @property
    def is_not_confirmed(self):
        return self.status == self.Status.PLANNED and self.date < timezone.localdate()

    @property
    def status_label(self):
        """The word on the screen (principle 5.13). Past plans say so."""
        if self.is_not_confirmed:
            return 'Not confirmed'
        return self.get_status_display()

    @property
    def rider_label(self):
        """The rider's name, or the owner's name when the owner rode (D1)."""
        if self.rider_is_owner:
            owner = self.horse.current_owner
            return owner.name if owner else 'The owner'
        return self.rider.name if self.rider_id else ''

    @property
    def can_mark_done(self):
        return self.status == self.Status.PLANNED and self.date <= timezone.localdate()

    @property
    def rating_label(self):
        return self.get_rating_display() if self.rating else ''

    @property
    def is_plan(self):
        """Planned work after today: the sheet shows the plan inputs first."""
        return self.status == self.Status.PLANNED and self.date > timezone.localdate()


# ─── Phase 2a: lots, training status, the board setting ─────────────

class LotQuerySet(models.QuerySet):
    def active(self):
        """Standing lots: active, and not made for one day (planner plan, PL5)."""
        return self.filter(is_active=True, one_day=False)


class Lot(models.Model):
    """A standing group of horses that usually work together (D2).

    The default for now: the board for a day starts from these lots. The
    design keeps "new each day" open (principle 5.11): nothing outside
    ``LotMember`` needs a horse to be a standing member.
    """

    organisation = organisation_key()

    name = models.CharField(max_length=60)
    position = models.PositiveSmallIntegerField(default=0, help_text="Order in the day. Lower goes first.")
    usual_time = models.TimeField(null=True, blank=True)
    usual_work_type = models.ForeignKey(
        WorkType, on_delete=models.PROTECT, related_name='lots',
        help_text="The work this lot usually does. Each day can change it.",
    )
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    # Planner phase 3 (PL5): a lot made on the board for one day only. It is
    # not on the Lots tab, the week plan or a new board. "Keep as a lot"
    # makes it standing.
    one_day = models.BooleanField(default=False, db_default=False)

    objects = OrgScopedManager.from_queryset(LotQuerySet)()

    class Meta:
        ordering = ['position', 'name']
        constraints = [unique_in_yard('name', name='lot_name_unique_in_yard')]

    @property
    def title(self):
        """The name to show with no other words near it: "Lot 1" for a lot
        with a number as its name, which means nothing alone."""
        return f'Lot {self.name}' if self.name.strip().isdigit() else self.name

    def __str__(self):
        return self.name


class LotMember(models.Model):
    """The standing lot of a horse. No history: activities hold the history.

    A foreign key with a unique constraint, not a one-to-one field, so a
    later change to D6 (more than one lot for each horse) only drops the
    constraint. Read it through ``training.services.standing_lot``.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    lot = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name='members')
    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='lot_members')
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['position', 'pk']
        constraints = [
            models.UniqueConstraint(fields=['horse'], name='lotmember_one_lot_per_horse'),
        ]

    def __str__(self):
        return f"{self.horse} in {self.lot}"


class HorseTraining(models.Model):
    """A horse's training settings. Made by the first POST that needs it,
    never by a GET. A horse with no row is Not in training."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        IN_WORK = 'in_work', 'In work'
        LIGHT = 'light', 'Light work'
        PRE_TRAINING = 'pre_training', 'Pre-training'
        RESTING = 'resting', 'Resting'
        BOX_REST = 'box_rest', 'Box rest'
        NOT_IN_TRAINING = 'none', 'Not in training'

    # The statuses that go on the board (phase 2b).
    ON_BOARD = (Status.IN_WORK, Status.LIGHT, Status.PRE_TRAINING)
    # The statuses in the Overview's Not in work card (dashboard plan T6).
    ON_REST = (Status.RESTING, Status.BOX_REST)

    horse = models.OneToOneField('core.Horse', on_delete=models.CASCADE, related_name='training')
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.NOT_IN_TRAINING)
    status_since = models.DateField(default=timezone.localdate)
    notes = models.TextField(blank=True)
    # Phase 3: what new board rows take (R5). A change for one day does not change these.
    default_rider = models.ForeignKey('Rider', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    default_rider_is_owner = models.BooleanField(default=False)
    default_gear = models.CharField(max_length=120, blank=True)
    # Phase 4 (D1): the exercise days a week the horse's livery includes.
    days_per_week = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text='Exercise days a week, for example from a ridden livery. Leave empty if none.',
    )
    # Dashboard plan 4.4 (T5): when a horse on rest needs a decision.
    # Cleared when the horse goes back on the board.
    review_on = models.DateField(
        null=True, blank=True, verbose_name='Review on',
        help_text='For a horse on rest: the date to check it again. The Overview shows it when it is due.',
    )
    history = HistoricalRecords()

    class Meta:
        verbose_name = 'horse training settings'
        verbose_name_plural = 'horse training settings'

    def __str__(self):
        return f"{self.horse}: {self.get_status_display()}"


class TrainingSettings(OneRowForEachYard, models.Model):
    """One row for each yard (organisations/yard_settings.py). Edited on
    Training, Set up, with Training full.

    Read it with ``TrainingSettings.load()``: it returns the defaults when no
    row exists and never writes (principle 5.3).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class BoardSource(models.TextChoices):
        LOTS = 'lots', 'From the lots'
        COPY = 'copy', 'Copy the last board'
        EMPTY = 'empty', 'Empty'
        WEEK_PLAN = 'week_plan', 'From the week plan'

    OFFERED_SOURCES = (BoardSource.WEEK_PLAN, BoardSource.LOTS, BoardSource.COPY, BoardSource.EMPTY)

    board_source = models.CharField(
        max_length=10, choices=BoardSource.choices, default=BoardSource.LOTS,
        help_text="How the lot board starts a new day.",
    )
    # Phase 4: "No work for N days" shows from this many days.
    no_work_days = models.PositiveSmallIntegerField(
        default=3, help_text='Show "No work for N days" for a horse in work after this many days.',
    )

    # Planner plan (docs/TRAINING_PLANNER_PLAN.md, PL2): the board view a
    # person sees first. Each person's last choice is kept on their device.
    class PlanView(models.TextChoices):
        LOT = 'lot', 'By lot'
        RIDER = 'rider', 'By rider'
        GRID = 'grid', 'Riders × lots'

    plan_view = models.CharField(
        max_length=6, choices=PlanView.choices, default=PlanView.LOT, db_default=PlanView.LOT,
        verbose_name='Board opens', help_text='The view of the board that opens first.',
    )

    class Meta:
        verbose_name = 'training settings'
        verbose_name_plural = 'training settings'
        constraints = [one_row_for_each_organisation('trainingsettings')]

    def __str__(self):
        return 'Training settings'

    @classmethod
    def load(cls):
        return cls.current_or_defaults()



# ─── Phase 2b: the lot board ─────────────────────────────────────────

class LotDay(models.Model):
    """One lot on one date: its work, time, notes, and whether it is done."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        PLANNED = 'planned', 'Planned'
        DONE = 'done', 'Done'
        CANCELLED = 'cancelled', 'Cancelled'

    lot = models.ForeignKey(Lot, on_delete=models.PROTECT, related_name='days')
    date = models.DateField()
    work_type = models.ForeignKey(WorkType, on_delete=models.PROTECT, related_name='lot_days')
    venue = models.ForeignKey('Venue', null=True, blank=True, on_delete=models.PROTECT, related_name='lot_days')
    start_time = models.TimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNED)
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['date', 'lot__position', 'lot__name']
        constraints = [
            models.UniqueConstraint(fields=['lot', 'date'], name='lotday_one_per_lot_per_date'),
        ]
        indexes = [models.Index(fields=['organisation', 'date'], name='lotday_yard_date')]

    def __str__(self):
        return f"{self.lot} · {self.date:%d %b %Y}"

    @property
    def is_open(self):
        return self.status == self.Status.PLANNED



# ─── Phase 3: venues, riders, the week plan ──────────────────────────

class ActiveQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class Venue(models.Model):
    """Where the work happens, with its surface. For example "Woodchip gallop"."""

    organisation = organisation_key()

    class Surface(models.TextChoices):
        ALL_WEATHER = 'all_weather', 'All-weather'
        WOODCHIP = 'woodchip', 'Woodchip'
        GRASS = 'grass', 'Grass'
        SAND = 'sand', 'Sand'
        ARENA = 'arena', 'Arena'
        ROAD = 'road', 'Road or track'
        INDOOR = 'indoor', 'Indoor'
        WATER = 'water', 'Pool or water'
        OTHER = 'other', 'Other'

    name = models.CharField(max_length=60)
    surface = models.CharField(max_length=12, choices=Surface.choices, default=Surface.OTHER)
    position = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    objects = OrgScopedManager.from_queryset(ActiveQuerySet)()

    class Meta:
        ordering = ['position', 'name']
        constraints = [unique_in_yard('name', name='venue_name_unique_in_yard')]

    def __str__(self):
        return self.name


class Rider(models.Model):
    """A person who rides or handles horses: a name, and a login if they have one (D5)."""

    organisation = organisation_key()

    name = models.CharField(max_length=80)
    # A login is a rider once in each yard (unique_in_yard below).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='riders',
    )
    # A rider can be a member of staff, an owner or another person, so the
    # link is optional (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, 6.5).
    staff = models.OneToOneField(
        'staff.StaffMember', null=True, blank=True, on_delete=models.SET_NULL, related_name='rider',
        verbose_name='Member of staff',
    )
    position = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    objects = OrgScopedManager.from_queryset(ActiveQuerySet)()

    class Meta:
        ordering = ['position', 'name']
        constraints = [unique_in_yard('user', name='rider_one_per_login_in_yard')]

    def __str__(self):
        return self.name


class LotWeekPlan(models.Model):
    """The usual work of a lot on one day of the week, or no lot that day."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

    lot = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name='week_plan')
    weekday = models.PositiveSmallIntegerField()   # 0 = Monday
    work_type = models.ForeignKey(WorkType, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    venue = models.ForeignKey(Venue, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    no_lot = models.BooleanField(default=False)

    class Meta:
        ordering = ['lot__position', 'weekday']
        constraints = [
            models.UniqueConstraint(fields=['lot', 'weekday'], name='lotweekplan_one_per_lot_day'),
            models.CheckConstraint(condition=Q(weekday__gte=0, weekday__lte=6), name='lotweekplan_weekday_0_to_6'),
            models.CheckConstraint(condition=Q(no_lot=True) | Q(work_type__isnull=False) | Q(venue__isnull=False),
                                   name='lotweekplan_says_something'),
        ]

    def __str__(self):
        return f"{self.lot} · {self.WEEKDAYS[self.weekday]}"


# ─── Board redesign: notes (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 5.6) ──

class TrainingNote(models.Model):
    """A note about how a horse is going, not about one piece of work.

    Notes about one piece of work go on the record itself (``Activity.notes``).
    A note is not training work, so ``Activity`` stays the only training
    record (module plan, 5.1). It follows ``health.FarrierNote``.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey('core.Horse', on_delete=models.CASCADE, related_name='training_notes')
    date = models.DateField(default=timezone.localdate)
    text = models.TextField(max_length=2000)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-date', '-created_at', '-pk']
        indexes = [models.Index(fields=['horse', '-date'], name='training_note_horse_date')]

    def __str__(self):
        return f"{self.horse} · note · {self.date:%d %b %Y}"

    @property
    def author(self):
        user = self.created_by
        return (user.first_name or user.username) if user else ''


class DayNote(models.Model):
    """One note for the whole yard on one date: "Farrier here at 10:00".

    It shows at the top of the board, on the printed sheet, the TV view and
    in the shared text. Saving empty text deletes the row
    (``training.services.set_day_note``).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    date = models.DateField()
    text = models.CharField(max_length=300)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        constraints = [unique_in_yard('date', name='daynote_one_a_day_in_yard')]

    def __str__(self):
        return f"Note for {self.date:%d %b %Y}"
