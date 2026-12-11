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
    with transaction.atomic(using=using):
        organisation, made = manager.get_or_create(
            pk=DEFAULT_ORGANISATION_ID,
            defaults={'name': name, 'slug': slug_for(name), 'status': 'active'},
        )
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
        # The yard left. Its data is kept for 30 days, then deleted (5.5).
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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Who changed a yard's name or status, and when (a suspension, a closure).
    history = HistoricalRecords(excluded_fields=['updated_at'])

    objects = OrganisationManager()

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Membership(models.Model):
    """A person of a yard: staff, a farrier or vet with a sign-in, an owner
    with a portal sign-in.

    It gives no access by itself: the role does (core.UserRole until wave
    2). The yard's lists of people show only its members
    (organisations/people.py). Waves 0 to 2: each person belongs to
    organisation 1 (migration 0003, organisations.signals). Wave 2 moves
    the role onto this row and removes UserRole (plan, section 2.2, part
    2). A person can then belong to more than one yard.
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
    created_at = models.DateTimeField(auto_now_add=True)

    # Who was given access to which yard, and when.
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
