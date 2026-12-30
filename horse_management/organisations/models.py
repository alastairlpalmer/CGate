"""Organisations (yards) and the people who belong to them.

Multi-tenancy, wave 0 (docs/MULTI_TENANCY_PLAN.md, section 2.2, parts 1
and 2). Today one install serves one yard: organisation 1, made by
migration 0002 from BusinessSettings.
"""

from django.conf import settings
from django.core.management.color import no_style
from django.db import DEFAULT_DB_ALIAS, connections, models, transaction
from django.utils.text import slugify
from simple_history.models import HistoricalRecords

# The yard that the install served before multi-tenancy. Every row that
# exists today belongs to it (wave 0 fills the key with this id).
DEFAULT_ORGANISATION_ID = 1

# The name of organisation 1 when BusinessSettings has no row.
FALLBACK_NAME = 'My yard'


def slug_for(name):
    """A slug made from a yard's name. Not checked for uniqueness."""
    return slugify(name)[:60].strip('-') or 'yard'


def reset_id_sequence(model, using=None):
    """Move the database's id counter for ``model`` past its highest id.

    PostgreSQL does not move it when a row is saved with an explicit id, so
    the next row without one would get an id that is in use. SQLite needs
    nothing (it gives an empty list).
    """
    conn = connections[using or DEFAULT_DB_ALIAS]
    statements = conn.ops.sequence_reset_sql(no_style(), [model])
    if statements:
        with conn.cursor() as cursor:
            for sql in statements:
                cursor.execute(sql)


def make_default_organisation(organisation_model, business_settings_model, using=DEFAULT_DB_ALIAS):
    """Organisation 1, made if it does not exist. Returns (organisation, made).

    Takes the model classes, so that the post_migrate handler can give the
    models of the migration state (organisations.signals).
    """
    manager = organisation_model._default_manager.db_manager(using)
    organisation = manager.filter(pk=DEFAULT_ORGANISATION_ID).first()
    if organisation is not None:
        return organisation, False
    name = FALLBACK_NAME
    if business_settings_model is not None:
        name = (
            business_settings_model._default_manager.db_manager(using)
            .filter(pk=1).values_list('business_name', flat=True).first()
            or FALLBACK_NAME
        )
    defaults = {'name': name, 'slug': slug_for(name), 'status': 'active'}
    # Organisation 1 is the first yard: racing is on for it, as for each yard
    # that existed when the switch came (migration 0005). The model of an
    # older migration state has no such field.
    # Training is on for it too (migration 0006): the first yard is the one
    # that tried Training first. Every other yard starts with it off.
    names = {field.name for field in organisation_model._meta.get_fields()}
    if 'racing_enabled' in names:
        defaults['racing_enabled'] = True
    if 'training_enabled' in names:
        defaults['training_enabled'] = True
    with transaction.atomic(using=using):
        organisation, made = manager.get_or_create(pk=DEFAULT_ORGANISATION_ID, defaults=defaults)
        if made:
            reset_id_sequence(organisation_model, using=using)
    return organisation, made


class OrganisationManager(models.Manager):
    def default(self):
        """Organisation 1, made if it does not exist.

        Production has it from migration 0002. Every other database gets it
        after ``migrate`` and after ``flush`` (organisations.signals), so
        each test starts with it.
        """
        from core.models import BusinessSettings
        return make_default_organisation(self.model, BusinessSettings, using=self.db)[0]


class Organisation(models.Model):
    """A yard (a business) that uses the platform."""

    class Status(models.TextChoices):
        TRIAL = 'trial', 'Trial'
        ACTIVE = 'active', 'Active'
        # No payment after the trial or a failed payment (plan, section 5.1).
        SUSPENDED = 'suspended', 'Suspended'
        # The yard left. Its data is kept until the yard asks for it to be
        # deleted. Nothing deletes it automatically (docs/MULTI_YARD_GO_LIVE.md).
        CLOSED = 'closed', 'Closed'

    name = models.CharField(max_length=200)
    # For support and for links. Not in the yard's address: one address
    # serves every yard (docs/TESTFLIGHT_PLAN.md, section 2.4).
    slug = models.SlugField(max_length=60, unique=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TRIAL)
    # The Stripe plan, when Stripe Billing comes (wave 4). Empty until then.
    plan = models.CharField(max_length=50, blank=True)
    # Where this yard's data is kept, for example "eu-west-2". Empty until
    # the regions of each provider are checked (Launch plan, P1).
    data_region = models.CharField(max_length=50, blank=True)
    # The modules that platform staff switch on or off for this yard
    # (organisations/modules.py). The yard's own people cannot change them.
    # The history keeps who changed one, and when.
    racing_enabled = models.BooleanField(
        'racing', default=False,
        help_text='Racing colours and door tags. Off: the yard sees no racing pages. '
                  'The server switch RACING_ENABLED must also be on.',
    )
    training_enabled = models.BooleanField(
        'training', default=False,
        help_text='Training: the lot board, the planner and the training log. Off: the yard sees no '
                  'Training pages. The server switch TRAINING_ENABLED must also be on.',
    )
    # A yard with made-up data: the Sample Yard, for demos and for Apple's
    # reviewer (docs/MULTI_YARD_GO_LIVE.md, part 8). Its owners, vets and
    # farriers are made up, so its email goes only to its own people with a
    # sign-in (core/outbound.py). ``db_default``: an insert from the code of
    # before this field (during a deploy) still works.
    is_demo = models.BooleanField(
        'demo yard', default=False, db_default=False,
        help_text='Made-up data. Email goes only to the yard\'s own people with a sign-in.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Who changed a yard's name or status, and when (a suspension, a closure).
    history = HistoricalRecords(excluded_fields=['updated_at'])

    objects = OrganisationManager()

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    # A yard that works: its people sign in, its tasks run, its links open.
    # Suspended and closed yards keep their data, but their people see the
    # "paused" page (organisations/middleware.py), and their tasks, links
    # and Telegram messages stop.
    OPEN_STATUSES = (Status.TRIAL, Status.ACTIVE)

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES


def is_open_yard(organisation_id):
    """True when the yard ``organisation_id`` is in its trial or active.

    For the pages and messages with no signed-in person (an owner's link,
    the farrier's QR code, Telegram): a suspended or closed yard's stop.
    """
    if not organisation_id:
        return False
    return Organisation.objects.filter(pk=organisation_id, status__in=Organisation.OPEN_STATUSES).exists()


class Membership(models.Model):
    """A person of a yard: staff, a farrier or vet with a sign-in, an owner
    with a portal sign-in.

    The role gives the access in this yard (core.permissions.access_map).
    A membership with no role gives no access. The yard's lists of people
    show only its members (organisations/people.py). Waves 0 to 2: each
    person belongs to organisation 1 (migration 0003,
    organisations.signals). Step 5 of wave 2 lets a person belong to more
    than one yard, with one role in each.

    ``core.UserRole`` is a copy of the role in organisation 1, so that the
    code of before wave 2, step 4 still works if a deploy goes back. No
    code reads it. Wave 3 removes it (organisations/roles.py).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='memberships',
    )
    # PROTECT: a yard with members is not deleted by accident. A yard that
    # leaves is closed first, and its data deleted by a reviewed command.
    organisation = models.ForeignKey(
        Organisation,
        on_delete=models.PROTECT,
        related_name='memberships',
    )
    # A role of this yard (save() checks it). PROTECT: a role with members
    # is deleted only after its members are moved (core/views/roles.py).
    role = models.ForeignKey(
        'core.Role',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='memberships',
    )
    # An Administrator of this yard excused the person from the two-step
    # sign-in that their role here needs (core.mfa.mfa_required). It is for
    # this yard only: each yard decides for itself. ``db_default``: an insert
    # from the code of before this field (during a deploy) still works.
    two_step_excused = models.BooleanField(
        'excused from two-step sign-in', default=False, db_default=False,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    # Who was given access to which yard, with which role, and when.
    history = HistoricalRecords()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'organisation'],
                name='organisations_membership_unique_user_organisation',
            ),
        ]

    def __str__(self):
        return f"{self.user} at {self.organisation}"

    def save(self, *args, **kwargs):
        # A role of yard B must not give access in yard A.
        # (With RLS on, a role of another yard is not found: also refused.)
        if self.role_id is not None and self.role.organisation_id != self.organisation_id:
            raise ValueError(
                f"Role {self.role_id} is of organisation {self.role.organisation_id}, "
                f"not of organisation {self.organisation_id}."
            )
        super().save(*args, **kwargs)
