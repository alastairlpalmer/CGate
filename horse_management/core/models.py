"""
Core models for horse management system.
"""

import logging
import os
import uuid
from datetime import date, timedelta
from decimal import Decimal
from functools import cached_property
from pathlib import Path

from django.core.exceptions import ValidationError as DjangoValidationError
from django.conf import settings
from django.core.validators import FileExtensionValidator, MinValueValidator, MaxValueValidator
from django.db import models, transaction
from django.db.models import Count, F, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils import timezone
from simple_history.models import HistoricalRecords

from .added_by import AddedBy
from .fields import EncryptedTextField
from .softdelete import SoftDeleteModel
from .uploads import validate_file_content
from organisations.fields import organisation_key, unique_in_yard
from organisations.files import YardPath
from organisations.managers import OrgScopedManager
from organisations.yard_settings import OneRowForEachYard, one_row_for_each_organisation

logger = logging.getLogger(__name__)


def validate_file_size(value):
    """Reject uploads larger than 5MB."""
    try:
        size = value.size
    except (FileNotFoundError, OSError):
        # Existing DB path whose file is gone from storage (e.g. uploads
        # from the serverless era) — nothing new to validate, and raising
        # here would make every save of the record a 500.
        return
    if size > 5 * 1024 * 1024:
        raise DjangoValidationError("File size must be under 5MB.")


class OwnerQuerySet(models.QuerySet):
    """Owners are archived, never lost: ``active()`` is what lists and
    pickers show, ``archived()`` what the Owners page folds away."""

    def active(self):
        return self.filter(is_archived=False)

    def archived(self):
        return self.filter(is_archived=True)


class Owner(models.Model):
    """Horse owner with contact information.

    An owner with history (stays, invoices, ownership shares) is archived
    rather than deleted, so every invoice still names who it went to.
    Only an owner nothing points at can be deleted outright.
    """

    organisation = organisation_key()

    class Channel(models.TextChoices):
        EMAIL = 'email', 'Email'
        PHONE = 'phone', 'Phone call'
        TEXT = 'text', 'Text message'
        WHATSAPP = 'whatsapp', 'WhatsApp'

    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    preferred_channel = models.CharField(
        'How they like to hear from you',
        max_length=10, choices=Channel.choices, default=Channel.EMAIL, db_default=Channel.EMAIL,
    )
    # Two more addresses, each empty by default: then the main email is
    # used (``billing_email``, ``updates_address``).
    invoice_email = models.EmailField(
        'Send invoices to', blank=True, default='', db_default='',
        help_text="Invoices, statements and payment reminders, for example their accounts team. "
                  "Leave empty to use the main email.",
    )
    updates_email = models.EmailField(
        'Send updates to', blank=True, default='', db_default='',
        help_text="Horse updates and health reminders, for example their racing manager. "
                  "Leave empty to use the main email.",
    )
    address = models.TextField(blank=True)
    account_code = models.CharField(
        max_length=20,
        blank=True,
        help_text="Account code for accounting systems (e.g. Xero)"
    )
    invoice_reference = models.CharField(
        'Purchase order or reference',
        max_length=50,
        blank=True,
        help_text="Printed on every new invoice for this owner, e.g. a PO number their "
                  "accounts team needs before they will pay.",
    )
    invoice_per_horse = models.BooleanField(
        'One invoice per horse',
        default=False,
        help_text="Bill each horse on its own invoice instead of all horses on one, "
                  "for example when an owner keeps each horse's costs apart.",
    )
    pause_reminders = models.BooleanField(
        'Pause overdue reminders',
        default=False,
        help_text="Stop overdue-payment emails, for example while a payment plan is agreed.",
    )
    email_health_reminders = models.BooleanField(
        'Email health reminders',
        default=True,
        help_text="Vaccination, farrier, EHV and breeding reminders. Invoices and statements "
                  "always go. The owner can also turn these off from the link in the email.",
    )
    # Set by the email provider's webhook (notifications/webhooks.py) when
    # mail to this address hard-bounces or is marked as spam. Nothing more
    # is sent until the address is changed or marked as working.
    email_bounced_at = models.DateTimeField(null=True, blank=True, editable=False)
    email_bounce_reason = models.CharField(max_length=255, blank=True, editable=False)
    # Which of the owner's addresses bounced (main, invoices or updates).
    # Only mail to that address stops. Empty on a bounce recorded before
    # there were three addresses: that was the main email.
    email_bounced_address = models.EmailField(blank=True, default='', db_default='', editable=False)
    # The owner's own sign-in, for the owner portal (roadmap phase 2).
    # A link alone gives no access to anything: the yard office checks
    # staff roles, and an owner user has none.
    # A login is an owner once in each yard (unique_in_yard below).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='owner_records',
        help_text="This owner's sign-in, for the owner portal. Gives no access to the yard office.",
    )
    # Who invoices this owner. Empty: the yard's main business (BusinessSettings).
    business = models.ForeignKey(
        'core.BillingBusiness', null=True, blank=True, on_delete=models.PROTECT, related_name='owners',
        verbose_name='Invoice from',
        help_text='The business, and its Xero account, for new invoices. You can change it on each draft.',
    )
    # Days and charges billed somewhere else, for example straight in Xero.
    billed_until = models.DateField(
        'Already billed until', null=True, blank=True,
        help_text='The last day that you billed outside EquiTab, for example in Xero. '
                  'EquiTab does not bill livery or charges up to and including this day.',
    )
    notes = models.TextField(blank=True)
    # A logo for a business, or a photo (docs/OWNER_PICTURES.md). Kept only
    # as a small square JPEG that the app makes (core.images
    # .make_owner_picture); the upload itself is not kept. Changed on its
    # own page (core.views.owner_picture), not in the owner form.
    picture = models.ImageField(
        'picture or logo', upload_to=YardPath('owners/pictures/'), blank=True, null=True, editable=False,
    )
    # With a picture and racing colours: which of the two shows beside the
    # name (core.owner_pictures.picture_of). Chosen in the picture's menu.
    colours_as_picture = models.BooleanField(default=False, db_default=False, editable=False)
    # Only what the yard sees: the drafts and the emails do not change.
    show_updates = models.BooleanField(
        'Show owner updates', default=True, db_default=True,
        help_text="The Updates box on this owner's page and panel. When it is off, you can still "
                  "write and send their updates from Updates.",
    )
    is_archived = models.BooleanField(
        default=False,
        help_text="Hidden from lists and pickers; every record is kept.",
    )
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrgScopedManager.from_queryset(OwnerQuerySet)()
    # Owner contact details change history (core/audit.py). It holds
    # personal data, so a GDPR erasure must clear it too. Not the picture:
    # an erasure deletes its file, and no copy of its name stays behind.
    history = HistoricalRecords(excluded_fields=['updated_at', 'picture', 'colours_as_picture'])

    class Meta:
        ordering = ['name']
        constraints = [unique_in_yard('user', name='owner_one_per_login_in_yard')]

    def __str__(self):
        return self.name

    # ── Where mail goes ─────────────────────────────────────────────
    @property
    def billing_email(self):
        """Where invoices, statements and payment reminders go."""
        return self.invoice_email or self.email

    @property
    def updates_address(self):
        """Where horse updates and health reminders go."""
        return self.updates_email or self.email

    @property
    def bounced_address(self):
        """The address that bounced, or '' when none did."""
        if not self.email_bounced_at:
            return ''
        return self.email_bounced_address or self.email

    def address_bounced(self, address):
        """Whether mail to ``address`` is known not to arrive."""
        bounced = self.bounced_address
        return bool(bounced and address and address.strip().lower() == bounced.strip().lower())

    def save(self, *args, **kwargs):
        # Keep archived_at in step with is_archived, whichever path archives
        # (Django admin set only the flag, and the retention job, which
        # counts from archived_at, never anonymised that owner).
        if self.is_archived and self.archived_at is None:
            self.archived_at = timezone.now()
        elif not self.is_archived and self.archived_at is not None:
            self.archived_at = None
        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'is_archived' in update_fields:
            kwargs['update_fields'] = list(set(update_fields) | {'archived_at'})
        super().save(*args, **kwargs)

    # ── Archive / delete ────────────────────────────────────────────
    def history_counts(self):
        """What points at this owner, as ``{label: count}`` (zeros left out).

        Anything here means the owner can be archived but not deleted:
        deleting would take the stays and invoices with it, or be refused
        by the database.

        Rows in the legacy ``HorseOwnership`` table are not here: nothing
        reads them, and an owner whose only record is such a row can be
        deleted, the rows with them (``legacy_ownership_count``; the
        delete asks first). See docs/OWNERSHIP_WITH_DATES_PLAN.md.
        """
        from billing.models import ExtraCharge

        counts = {
            'stays': self.placements.count(),
            'ownership shares': self.ownership_shares.count(),
            # A share of a stay from before the horse's owners changed
            # (PlacementPayer): the owner is PROTECT there too.
            'earlier stays they pay a share of': self.placement_payers.exclude(placement__owner=self).count(),
            'earlier charges they pay a share of': self.charge_payers.exclude(charge__owner=self).count(),
            'invoices': self.invoices.count(),
            # all_objects: a charge or document in Recently Deleted still
            # points at the owner (a charge's owner is PROTECT), so a delete
            # would fail with a 500.
            'extra charges': ExtraCharge.all_objects.filter(owner=self).count(),
            'documents': Document.all_objects.filter(owner=self).count(),
        }
        if self.xero_contacts.exists():
            counts['Xero contact link'] = 1
        return {label: n for label, n in counts.items() if n}

    @property
    def issuing_business(self):
        """The business that invoices this owner: its name, bank details, VAT and numbers."""
        return self.business or BusinessSettings.get_settings()

    @property
    def legacy_ownership_count(self):
        """Rows about this owner in the legacy dated table (HorseOwnership)."""
        return self.horse_ownerships.count()

    @property
    def has_history(self):
        """True at the first record that points at this owner: one cheap
        query per relation until a hit, not the full counts."""
        from billing.models import ExtraCharge

        related = (
            self.placements, self.ownership_shares, self.placement_payers, self.charge_payers, self.invoices,
            self.client_credits,
            ExtraCharge.all_objects.filter(owner=self),
            Document.all_objects.filter(owner=self),
        )
        if any(qs.exists() for qs in related):
            return True
        return self.xero_contacts.exists()

    def archive_blockers(self):
        """Reasons this owner cannot be archived right now: horses on the
        yard under their name would keep being billed to someone hidden."""
        blockers = []
        horses = self.active_horses.count()
        if horses:
            blockers.append(
                f"{horses} horse{'s are' if horses != 1 else ' is'} on the yard "
                f"under this owner. Move or depart {'them' if horses != 1 else 'it'} first."
            )
        shared = self.active_horses_via_shares.exclude(
            pk__in=self.active_horses.values('pk')
        ).count()
        if shared:
            blockers.append(
                f"This owner holds a share in {shared} active horse{'s' if shared != 1 else ''}. "
                "Change the ownership first."
            )
        return blockers

    def delete_blockers(self):
        """Reasons this owner cannot be deleted: any history at all."""
        counts = self.history_counts()
        if not counts:
            return []
        parts = ', '.join(f"{n} {label}" for label, n in counts.items())
        return [f"This owner has {parts}."]

    @cached_property
    def active_horses(self):
        """Get horses currently placed with this owner."""
        return Horse.objects.filter(
            placements__owner=self,
            placements__end_date__isnull=True
        ).distinct()

    @cached_property
    def active_horses_via_shares(self):
        """Get horses this owner has ownership shares in (active horses only)."""
        return Horse.objects.filter(
            ownership_shares__owner=self,
            is_active=True
        ).distinct()


class LocationQuerySet(models.QuerySet):
    """Queryset helpers so callers can say what they mean about archiving."""

    def active(self):
        """Locations still in use — everything pickers and lists should show."""
        return self.filter(is_archived=False)

    def archived(self):
        """Locations taken out of use but kept for history and reports."""
        return self.filter(is_archived=True)

    def fields(self):
        """Ground: every location that is not a barn."""
        return self.filter(location_type='field')

    def barns(self):
        """Buildings with stables in them."""
        return self.filter(location_type='barn')

    def with_occupancy(self):
        """Annotate ``horse_count`` and ``turnout_count``.

        ``horse_count`` is the horses that live here (open placements of
        active horses) — the number every page already showed.
        ``turnout_count`` is the stabled horses that go out here by day.
        A field's ring shows the two together; a site's total counts
        residents only, because a turnout horse is already counted in its
        barn.

        Each number is its own count of the open rows. One join to both
        tables read every stay that a location ever had, each one times
        every turnout it ever had.
        """
        here = {'location': OuterRef('pk'), 'end_date__isnull': True}
        residents = (
            Placement.objects.filter(**here, horse__is_active=True)
            .order_by().values('location').annotate(n=Count('horse', distinct=True))
        )
        out_by_day = (
            Turnout.objects.filter(**here)
            .order_by().values('location').annotate(n=Count('pk'))
        )
        return self.annotate(
            horse_count=Coalesce(Subquery(residents.values('n')), 0),
            turnout_count=Coalesce(Subquery(out_by_day.values('n')), 0),
        )


class BoundarySource(models.TextChoices):
    LANDAPP = 'landapp', 'Land App import'
    MANUAL = 'manual', 'Drawn by hand'
    IMPORT = 'import', 'Other import'


def validate_coordinate_pair(latitude, longitude):
    """The rules every coordinate pair must meet, for forms and scripts.

    Mirrors ``coordinate_constraints`` so a script that skips ``clean()``
    is still stopped at the database.
    """
    errors = {}
    if (latitude is None) != (longitude is None):
        missing = 'longitude' if longitude is None else 'latitude'
        errors[missing] = 'Enter both a latitude and a longitude, or neither.'
    if latitude is not None and not (-90 <= latitude <= 90):
        errors['latitude'] = 'Latitude must be between −90 and 90.'
    if longitude is not None and not (-180 <= longitude <= 180):
        errors['longitude'] = 'Longitude must be between −180 and 180.'
    if latitude is not None and longitude is not None and latitude == 0 and longitude == 0:
        errors['latitude'] = '0, 0 is not a real position — it usually means a link did not parse.'
    if errors:
        raise DjangoValidationError(errors)


def coordinate_constraints(prefix):
    """Database checks for a ``latitude``/``longitude`` pair on a model."""
    return [
        models.CheckConstraint(
            condition=Q(latitude__isnull=True) | Q(latitude__gte=-90, latitude__lte=90),
            name=f'{prefix}_latitude_range',
        ),
        models.CheckConstraint(
            condition=Q(longitude__isnull=True) | Q(longitude__gte=-180, longitude__lte=180),
            name=f'{prefix}_longitude_range',
        ),
        models.CheckConstraint(
            condition=(
                Q(latitude__isnull=True, longitude__isnull=True)
                | Q(latitude__isnull=False, longitude__isnull=False)
            ),
            name=f'{prefix}_coords_both_or_neither',
        ),
        models.CheckConstraint(
            condition=~Q(latitude=0, longitude=0),
            name=f'{prefix}_coords_not_null_island',
        ),
    ]


class Location(models.Model):
    """Physical location where horses are kept."""

    organisation = organisation_key()

    class Usage(models.TextChoices):
        HORSES = 'horses', 'Horses'
        MIXED = 'mixed', 'Mixed Grazing'
        RESTED = 'rested', 'Rested'
        HAY = 'hay', 'Hay'
        ARABLE = 'arable', 'Arable'
        # Ground that only stabled horses go out on by day: nobody lives
        # on it. Kept apart from "Horses" so the finance chart does not
        # count its capacity on top of the barn the same horses live in.
        TURNOUT = 'turnout', 'Turnout'
        OTHER = 'other', 'Other'

    class LocationType(models.TextChoices):
        FIELD = 'field', 'Field'
        BARN = 'barn', 'Barn'

    class Layout(models.TextChoices):
        COURTYARD = 'courtyard', 'Courtyard'
        AISLE = 'aisle', 'Centre aisle'
        ROW = 'row', 'Row'

    # The usages under which a location carries horses that live on it.
    # Read by the board, the location preview and the finance capacity
    # chart, which used to spell the pair out each.
    RESIDENT_USAGES = (Usage.HORSES, Usage.MIXED)
    # ...and those under which it carries horses at all, residents or
    # day turnout. The board and the preview show a ring for these.
    HORSE_USAGES = (Usage.HORSES, Usage.MIXED, Usage.TURNOUT)

    name = models.CharField(max_length=200)
    site = models.CharField(
        max_length=100,
        help_text="Main site name (e.g., Colgate, Somerford, California Farm)"
    )
    usage = models.CharField(
        max_length=20, choices=Usage.choices, default=Usage.HORSES,
    )
    # A barn is a location like any other — placements, moves, pickers and
    # invoices never ask which — but the land rules (rest, hay, feed out)
    # do not apply to it, and it can carry a plan of its stables.
    # Not "kind": the map payload and the horse list groups use that word.
    location_type = models.CharField(
        max_length=10, choices=LocationType.choices,
        default=LocationType.FIELD, db_index=True,
    )
    # How a barn's stables are drawn (core.stables.plan_cells). Blank on
    # everything that is not a barn.
    layout = models.CharField(
        max_length=10, choices=Layout.choices, blank=True, default='',
    )
    description = models.TextField(blank=True)
    # For a barn with stables this is the number of stables in use,
    # written by core.stables.sync_barn_capacity and never typed.
    capacity = models.PositiveIntegerField(null=True, blank=True)
    is_archived = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Archived locations keep their history but are hidden from "
                  "lists and pickers.",
    )
    archived_at = models.DateTimeField(null=True, blank=True)
    # Where the location is. A point is enough for the nearest-location
    # chip and the map; a boundary polygon (phase 4) is optional and most
    # locations will never have one. Both null, or both set — see clean().
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
        help_text="WGS84 latitude, −90 to 90.",
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True,
        help_text="WGS84 longitude, −180 to 180.",
    )
    # A GeoJSON *geometry* (Polygon or MultiPolygon), never a Feature.
    boundary = models.JSONField(null=True, blank=True)
    boundary_source = models.CharField(
        max_length=10, choices=BoundarySource.choices, blank=True, default='',
    )
    boundary_updated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrgScopedManager.from_queryset(LocationQuerySet)()

    class Meta:
        ordering = ['site', 'name']
        constraints = coordinate_constraints('location') + [
            models.CheckConstraint(
                condition=Q(location_type='barn') | Q(layout=''),
                name='location_layout_only_on_barn',
            ),
        ]

    def __str__(self):
        return f"{self.site} — {self.name}"

    @property
    def is_barn(self):
        return self.location_type == self.LocationType.BARN

    def save(self, *args, **kwargs):
        # A barn with stables holds as many horses as it has stables in
        # use. The barn's own forms do not offer the number, but the admin
        # and a script can type one: the stables' count wins, so the ring
        # ("0/7") and the stables ("0 of 7 stables") never disagree.
        update_fields = kwargs.get('update_fields')
        if self.pk and self.is_barn and (update_fields is None or 'capacity' in update_fields):
            from .stables import stables_in_use
            in_use = stables_in_use(self)
            if in_use is not None:
                self.capacity = in_use
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        validate_coordinate_pair(self.latitude, self.longitude)
        if self.boundary is not None and not isinstance(self.boundary, dict):
            raise DjangoValidationError({'boundary': 'Boundary must be a GeoJSON geometry object.'})
        if self.layout and not self.is_barn:
            raise DjangoValidationError({'layout': 'Only a barn has a layout.'})

    @property
    def has_coordinates(self):
        return self.latitude is not None and self.longitude is not None

    @property
    def maps_url(self):
        """A Google Maps link built from the stored point (the pasted link in
        ``description`` is plain text, this one is clickable)."""
        if not self.has_coordinates:
            return ''
        from .geo import format_coords
        return "https://www.google.com/maps?q=" + format_coords(self.latitude, self.longitude).replace(' ', '')

    def archive_blockers(self):
        """Reasons this location cannot be archived right now.

        A location with horses on it must be emptied first; archiving it
        would hide somewhere the yard is still using.
        """
        blockers = []
        horses = self.current_horse_count
        if horses:
            blockers.append(
                f"{horses} horse{'s are' if horses != 1 else ' is'} still on "
                f"this location. Move {'them' if horses != 1 else 'it'} first."
            )
        out_here = self.turnouts.filter(end_date__isnull=True).count()
        if out_here:
            blockers.append(
                f"{out_here} stabled horse{'s go' if out_here != 1 else ' goes'} out "
                f"here by day. Change or stop {'their' if out_here != 1 else 'its'} turnout first."
            )
        return blockers

    def delete_blockers(self):
        """Reasons this location cannot be deleted.

        Deletion is only for locations with no records attached. Anything
        with placement or feed history must be archived, or the history
        goes too.
        """
        blockers = []
        placements = self.placements.count()
        if placements:
            blockers.append(
                f"{placements} placement record"
                f"{'s point' if placements != 1 else ' points'} at this location."
            )
        turnouts = self.turnouts.count()
        if turnouts:
            blockers.append(
                f"{turnouts} turnout record"
                f"{'s point' if turnouts != 1 else ' points'} at this location."
            )
        stays = StableStay.objects.filter(stable__location=self).count()
        if stays:
            blockers.append(
                f"{stays} stable record"
                f"{'s point' if stays != 1 else ' points'} at this barn."
            )
        feed_outs = self.feed_outs.count()
        if feed_outs:
            blockers.append(
                f"{feed_outs} feed record"
                f"{'s point' if feed_outs != 1 else ' points'} at this field."
            )
        grazings = self.livestock_grazings.count()
        if grazings:
            blockers.append(
                f"{grazings} cattle or sheep record"
                f"{'s point' if grazings != 1 else ' points'} at this field."
            )
        sowings = self.sowings.count()
        if sowings:
            blockers.append(
                f"{sowings} sowing record"
                f"{'s point' if sowings != 1 else ' points'} at this field."
            )
        return blockers

    @cached_property
    def current_horses(self):
        """Get horses currently at this location."""
        return Horse.objects.filter(
            placements__location=self,
            placements__end_date__isnull=True
        ).distinct()

    @cached_property
    def current_horse_count(self):
        return self.current_horses.count()

    @cached_property
    def availability(self):
        """Return available spaces if capacity is set.

        Stabled horses turned out here by day take up the ground as the
        ones that live on it do.
        """
        if self.capacity is not None:
            out_here = self.turnouts.filter(end_date__isnull=True).count()
            return self.capacity - self.current_horse_count - out_here
        return None


class Stable(models.Model):
    """One cell in a barn: a stable, or a gap such as a tack room.

    The plan is drawn, not stored: a cell knows only its order in the barn
    (``position``), and core.stables.plan_cells turns the barn's layout and
    that order into rows and columns. A gap takes a place in the order
    without being a stable, so the drawing can match a real building — a
    tack room in the corner pushes the stables after it one cell on.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name='stables',
    )
    label = models.CharField(max_length=20)
    # No unique rule on position: adding or removing a cell renumbers the
    # ones after it, and PostgreSQL checks a plain unique constraint row
    # by row, so the renumber would fail part way. Order is (position, pk).
    position = models.PositiveSmallIntegerField()
    is_gap = models.BooleanField(
        default=False,
        help_text="Not a stable: a tack room, feed room or doorway.",
    )
    in_use = models.BooleanField(
        default=True,
        help_text="Untick to take this stable out of use.",
    )
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['location', 'position', 'pk']
        constraints = [
            models.UniqueConstraint(
                fields=['location', 'label'], name='stable_label_unique_in_barn',
            ),
        ]

    def __str__(self):
        return f"{self.location.name} · {self.label}"

    def clean(self):
        super().clean()
        if self.location_id and not self.location.is_barn:
            raise DjangoValidationError('Only a barn has stables.')
        if self.is_gap and not self.in_use:
            raise DjangoValidationError(
                {'in_use': 'A gap is not a stable, so it cannot be out of use.'}
            )

    # The barn's capacity is its number of stables in use
    # (core.stables.sync_barn_capacity). It follows every save and delete of
    # a stable, whatever made it: the barn's page, the admin or a script.
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        from .stables import sync_barn_capacity
        sync_barn_capacity(self.location)

    def delete(self, *args, **kwargs):
        barn = self.location
        result = super().delete(*args, **kwargs)
        from .stables import sync_barn_capacity
        sync_barn_capacity(barn)
        return result


class SiteSettings(models.Model):
    """Per-site values keyed on the site name string used by ``Location.site``.

    There is no Site table: a site is the distinct ``Location.site`` string.
    Known limit — if a site is renamed by editing each of its locations,
    this row keeps the old name and goes stale until it is edited too.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    site = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    # How far from the centre still counts as "on this site".
    radius_m = models.PositiveIntegerField(default=1500)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['site']
        verbose_name_plural = 'site settings'
        constraints = [
            *coordinate_constraints('sitesettings'),
            unique_in_yard('site', name='sitesettings_site_unique_in_yard'),
        ]

    def __str__(self):
        return self.site

    def clean(self):
        super().clean()
        validate_coordinate_pair(self.latitude, self.longitude)

    @property
    def has_coordinates(self):
        return self.latitude is not None and self.longitude is not None

    @classmethod
    def for_site(cls, site):
        """The row for a site name, or None. Never creates one."""
        if not site:
            return None
        return cls.objects.filter(site=site).first()


class LocationBoundaryHistory(models.Model):
    """A boundary that an import replaced, kept so an overwrite can be undone.

    Written by ``core.boundary_import.apply_boundary`` whenever a location
    that already had a boundary receives a new one.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name='boundary_history',
    )
    boundary = models.JSONField()
    source = models.CharField(max_length=10, blank=True, default='')
    replaced_at = models.DateTimeField(auto_now_add=True)
    replaced_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+',
    )

    class Meta:
        ordering = ['-replaced_at']
        verbose_name_plural = 'location boundary history'

    def __str__(self):
        return f"{self.location} boundary replaced {self.replaced_at:%Y-%m-%d}"


class LocationUsagePeriod(models.Model):
    """A contiguous span of time during which a Location had a single usage.

    Mirrors Placement: at most one open period (end_date null) per location.
    Records the field-usage history so we can analyse how many days a field
    was rested, held horses, was set for hay, etc. across a year.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Source(models.TextChoices):
        AUTO = 'auto', 'Automatic'
        MANUAL = 'manual', 'Manual'

    location = models.ForeignKey(
        Location,
        on_delete=models.CASCADE,
        related_name='usage_periods'
    )
    usage = models.CharField(max_length=20, choices=Location.Usage.choices)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    source = models.CharField(
        max_length=10, choices=Source.choices, default=Source.MANUAL,
        help_text="Whether this period was logged manually or set automatically "
                  "by a horse arrival/departure."
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['location', 'end_date'], name='usageperiod_loc_enddate'),
            models.Index(fields=['location', 'start_date'], name='usageperiod_loc_startdate'),
        ]
        constraints = [
            # Only one open-ended usage period per location at a time
            models.UniqueConstraint(
                fields=['location'],
                condition=models.Q(end_date__isnull=True),
                name='unique_open_usage_period_per_location',
            ),
        ]

    def __str__(self):
        status = "current" if self.is_current else f"ended {self.end_date}"
        return f"{self.location.name}: {self.get_usage_display()} ({status})"

    def clean(self):
        super().clean()
        if self.end_date and self.start_date and self.end_date < self.start_date:
            raise DjangoValidationError(
                "Usage period end date cannot be before start date."
            )

    @property
    def is_current(self):
        return self.end_date is None

    def get_effective_dates_in_period(self, period_start, period_end):
        """Return (effective_start, effective_end) clipped to the given period."""
        effective_start = max(self.start_date, period_start)
        effective_end = min(self.end_date or period_end, period_end)
        return (effective_start, effective_end)

    def get_days_in_period(self, period_start, period_end):
        """Inclusive count of days this period overlaps the given period."""
        effective_start, effective_end = self.get_effective_dates_in_period(
            period_start, period_end
        )
        if effective_start > effective_end:
            return 0
        return (effective_end - effective_start).days + 1

class GrassMix(models.Model):
    """A grass seed mix the yard sows its fields with.

    ``reseed_after_years`` is how long the yard expects a sward of this mix
    to last. A field's re-seed date is the day it was sown plus that many
    years (``FieldSowing.reseed_due``).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    name = models.CharField(max_length=100)
    reseed_after_years = models.PositiveSmallIntegerField(
        default=7,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
        help_text="How many years a field sown with this mix lasts before it needs re-seeding.",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        constraints = [unique_in_yard('name', name='grassmix_name_unique_in_yard')]

    def __str__(self):
        return self.name


class FieldSowing(models.Model):
    """A field sown, or re-seeded, with a grass mix on a date.

    The latest sowing of a field is its sward now. The earlier ones stay,
    so the grazing a field gave is put against the mix that was in it on
    each day (core.grazing).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name='sowings',
    )
    grass_mix = models.ForeignKey(
        GrassMix, on_delete=models.PROTECT, related_name='sowings',
    )
    sown_on = models.DateField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sown_on', '-id']
        indexes = [
            models.Index(fields=['location', 'sown_on'], name='fieldsowing_loc_sown'),
        ]

    def __str__(self):
        return f"{self.location.name}: {self.grass_mix.name} sown {self.sown_on:%d %b %Y}"

    @property
    def reseed_due(self):
        """The day the field is due a re-seed."""
        years = self.grass_mix.reseed_after_years
        try:
            return self.sown_on.replace(year=self.sown_on.year + years)
        except ValueError:  # 29 February into a year that has none
            return self.sown_on.replace(year=self.sown_on.year + years, day=28)

    def age_years(self, today=None):
        """The sward's age in whole and part years, to one decimal place."""
        today = today or timezone.localdate()
        return round(max((today - self.sown_on).days, 0) / 365.25, 1)

    # A re-seed this close is "due soon" (a season to plan the work in).
    DUE_SOON_DAYS = 183

    def reseed_status(self, today=None):
        """'overdue', 'soon' or 'ok'."""
        today = today or timezone.localdate()
        due = self.reseed_due
        if due <= today:
            return 'overdue'
        if (due - today).days <= self.DUE_SOON_DAYS:
            return 'soon'
        return 'ok'


class LivestockGrazing(models.Model):
    """A group of cattle or sheep that grazed a field for a span of days.

    Horses are not recorded here: their stays (Placement) and day turnouts
    (Turnout) already say which field they were on. Cattle and sheep are not
    animals the yard keeps a record of one by one, so a group is a head
    count, a kind and the dates. An open group (no end date) is on the
    field now.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Kind(models.TextChoices):
        CATTLE = 'cattle', 'Cattle'
        SHEEP = 'sheep', 'Sheep'

    location = models.ForeignKey(
        Location, on_delete=models.CASCADE, related_name='livestock_grazings',
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    head_count = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    start_date = models.DateField()
    end_date = models.DateField(
        null=True, blank=True,
        help_text="The last day they were on the field. Leave empty while they are still on it.",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date', '-id']
        indexes = [
            models.Index(fields=['location', 'start_date'], name='livestock_loc_start'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gte=F('start_date')),
                name='livestock_end_not_before_start',
            ),
        ]

    def __str__(self):
        return f"{self.location.name}: {self.head_count} {self.get_kind_display().lower()}"

    def clean(self):
        super().clean()
        if self.end_date and self.start_date and self.end_date < self.start_date:
            raise DjangoValidationError({'end_date': "The last day can't be before the first day."})



def _open_stay():
    """True for a horse with a stay that has no end date."""
    return models.Exists(Placement.objects.filter(horse=models.OuterRef('pk'), end_date__isnull=True))


def _any_stay():
    """True for a horse with a stay of any date."""
    return models.Exists(Placement.objects.filter(horse=models.OuterRef('pk')))


class HorseQuerySet(models.QuerySet):
    """The one rule for "current horse" and "past horse".

    A past horse has left: it is not active, or it had stays and none is
    open now. All other horses are current: on the yard (active, with an
    open stay), or active and not placed yet (a new record with no
    arrival). The two sets have no horse in common and together hold
    every horse. The horse list's tabs and counts, the owner page and the
    horse page's previous and next all use this rule.
    """

    # The rule as Q objects, for a filter or for an aggregate's filter.
    @staticmethod
    def current_q():
        return models.Q(is_active=True) & (models.Q(_open_stay()) | ~models.Q(_any_stay()))

    @staticmethod
    def past_q():
        return models.Q(is_active=False) | (models.Q(_any_stay()) & ~models.Q(_open_stay()))

    def current(self):
        return self.filter(self.current_q())

    def past(self):
        return self.filter(self.past_q())

    def counts(self):
        """``{'current': n, 'past': n}`` in one query."""
        return self.aggregate(
            current=Count('pk', filter=self.current_q()),
            past=Count('pk', filter=self.past_q()),
        )


def is_past_horse(horse):
    """``HorseQuerySet.past`` for one horse. Uses the ``active_placements``
    and ``last_placements`` prefetches when the caller made them."""
    if not horse.is_active:
        return True
    open_stays = getattr(horse, 'active_placements', None)
    if open_stays is None:
        open_stays = horse.placements.filter(end_date__isnull=True).exists()
    if open_stays:
        return False
    stays = getattr(horse, 'last_placements', None)
    return bool(stays) if stays is not None else horse.placements.exists()


class Horse(models.Model):
    """Individual horse record."""

    organisation = organisation_key()
    objects = OrgScopedManager.from_queryset(HorseQuerySet)()

    class Sex(models.TextChoices):
        MARE = 'mare', 'Mare'
        GELDING = 'gelding', 'Gelding'
        STALLION = 'stallion', 'Stallion'
        COLT = 'colt', 'Colt'
        FILLY = 'filly', 'Filly'

    class Color(models.TextChoices):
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

    class DobPrecision(models.TextChoices):
        EXACT = 'exact', 'Exact date'
        YEAR = 'year', 'Year only'
        ESTIMATED = 'estimated', 'Estimated year'

    # A fixed internal ID that never changes (roadmap: "Standard horse
    # identifiers"). The microchip is not the key: chips fail and get
    # replaced, and old records can hold a wrong number.
    uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=200)
    registered_name = models.CharField(
        max_length=200, blank=True,
        help_text="The name in the passport or stud book, if it is not the yard name",
    )
    country_of_birth = models.CharField(
        max_length=3, blank=True,
        help_text="Stud-book suffix, for example GB, IRE or FR",
    )
    date_of_birth = models.DateField(null=True, blank=True, help_text="Date of birth")
    # A year-only or estimated date is stored as 1 January of that year.
    dob_precision = models.CharField(
        max_length=10, choices=DobPrecision.choices, default=DobPrecision.EXACT,
    )
    # Kept only so old rows and imports still load: save() turns a typed
    # age into an estimated foaling date, so the age goes up each year.
    age = models.PositiveIntegerField(null=True, blank=True, help_text="Age in years (used if DOB unknown)")
    color = models.CharField(max_length=20, choices=Color.choices, blank=True)
    sex = models.CharField(max_length=20, choices=Sex.choices, blank=True)
    breeding = models.TextField(blank=True, help_text="Sire/dam information (free text)")
    dam = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='offspring_as_dam', help_text="Dam (mother) if she is in the system"
    )
    dam_name = models.CharField(max_length=200, blank=True, help_text="Dam (mother) name")
    sire_name = models.CharField(max_length=200, blank=True, help_text="Stallion name")
    photo = models.ImageField(
        upload_to=YardPath('horses/'), blank=True, null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp', 'heic', 'heif']),
            validate_file_size,
        ],
    )
    # Square rendition generated from photo on save — avatars render this
    # (~10-20 KB) instead of the full-resolution original (often several MB),
    # which matters on a 30-row horse list over yard 4G.
    photo_thumb = models.ImageField(
        upload_to=YardPath('horses/thumbs/'), blank=True, null=True, editable=False,
    )
    # The whole photo, not cropped, at a size for the horse page. Its size
    # is stored so that a page need not open the file to keep its place.
    photo_display = models.ImageField(
        upload_to=YardPath('horses/display/'), blank=True, null=True, editable=False,
    )
    photo_display_width = models.PositiveIntegerField(null=True, blank=True, editable=False)
    photo_display_height = models.PositiveIntegerField(null=True, blank=True, editable=False)
    # The part of the photo in the small picture (core.images.frame_box):
    # the centre of the square as a percentage of the photo, and the zoom.
    photo_frame_x = models.FloatField(default=50, db_default=50, editable=False)
    photo_frame_y = models.FloatField(default=50, db_default=50, editable=False)
    photo_frame_zoom = models.PositiveSmallIntegerField(default=100, db_default=100, editable=False)
    notes = models.TextField(blank=True, help_text="Special notes (e.g., first winter, lame, needs rug)")
    passport_number = models.CharField(max_length=100, blank=True)
    has_passport = models.BooleanField(default=True)
    passport_issuer = models.CharField(
        max_length=100, blank=True,
        help_text="Who issued the passport, for example Weatherbys",
    )
    microchip = models.CharField(
        max_length=50, blank=True, db_index=True,
        help_text="Microchip number, if the horse is chipped",
    )
    ueln = models.CharField(
        'UELN', max_length=15, blank=True, db_index=True,
        help_text="Unique Equine Life Number, from the passport",
    )
    breed = models.CharField(max_length=100, blank=True)
    height_inches = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Height in inches (16.2 hh is 66)",
    )
    markings = models.TextField(blank=True, help_text="As in the passport, for example: star, near hind sock")
    breeder = models.CharField(max_length=200, blank=True)
    # A person scanned the chip and it matched the record. A change to
    # the microchip, UELN or passport number clears it (save()).
    identity_checked_at = models.DateTimeField(null=True, blank=True)
    identity_checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+',
    )
    is_active = models.BooleanField(default=True, db_index=True, help_text="False if horse has left permanently")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Who changed a chip number, and when (core/audit.py).
    history = HistoricalRecords(excluded_fields=[
        'photo_thumb', 'photo_display', 'photo_display_width', 'photo_display_height',
        'photo_frame_x', 'photo_frame_y', 'photo_frame_zoom', 'updated_at',
    ])

    # What save() makes from the photo.
    PHOTO_COPY_FIELDS = (
        'photo_thumb', 'photo_display', 'photo_display_width', 'photo_display_height',
        'photo_frame_x', 'photo_frame_y', 'photo_frame_zoom',
    )

    # The numbers whose change makes the identity check out of date.
    IDENTITY_NUMBER_FIELDS = ('microchip', 'ueln', 'passport_number')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        # Deactivating a horse that still has an open placement strands the
        # record: Departed in lists/search but still occupying a field.
        # Runs for every form built on this model — including the Django
        # admin, which bypasses the app's own forms. Departures must go
        # through the Depart flow, which closes the placement too.
        if self.pk and not self.is_active:
            was_active = Horse.objects.filter(
                pk=self.pk, is_active=True
            ).exists()
            has_open_placement = self.placements.filter(
                end_date__isnull=True
            ).exists()
            if was_active and has_open_placement:
                raise DjangoValidationError({
                    'is_active': (
                        "This horse still has an open placement. Use the "
                        "Depart button on the horse's page to log the "
                        "departure instead of unticking Active."
                    ),
                })

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        changed = []
        if update_fields is None or 'photo' in update_fields:
            if self._sync_photo_copies():
                changed.extend(self.PHOTO_COPY_FIELDS)
        changed += self._age_to_foaling_date()
        changed += self._number_means_a_passport(update_fields)
        changed += self._clear_stale_identity_check(update_fields)
        if update_fields is not None and changed:
            kwargs['update_fields'] = list(dict.fromkeys(list(update_fields) + changed))
        super().save(*args, **kwargs)
        self._identity_just_checked = False

    def _age_to_foaling_date(self):
        """Turn a typed age into an estimated foaling date (plan §6.1).

        A stored age never goes up. A foaling date does: "15" typed in
        2026 becomes "foaled c. 2011", which is 16 in 2027. Every way in
        (forms, imports, scripts) passes through here.
        """
        if self.age is None:
            return []
        if self.date_of_birth is None:
            from .identity import estimated_dob_from_age, is_southern
            self.date_of_birth = estimated_dob_from_age(
                self.age, timezone.localdate(), southern=is_southern(self.country_of_birth))
            self.dob_precision = self.DobPrecision.ESTIMATED
        self.age = None
        return ['age', 'date_of_birth', 'dob_precision']

    def _number_means_a_passport(self, update_fields):
        """A passport number typed in means the horse has a passport.

        Only when the number is new: a person who later unticks "Has
        passport" beside a number already on file keeps that choice
        (docs/HORSE_PAGE_UX_REVIEW.md A4).
        """
        if self.has_passport or not self.passport_number:
            return []
        if update_fields is not None and 'passport_number' not in update_fields:
            return []
        if self.pk and Horse.objects.filter(pk=self.pk).exclude(passport_number='').exists():
            return []
        self.has_passport = True
        return ['has_passport']

    def _clear_stale_identity_check(self, update_fields):
        """A new microchip, UELN or passport number has not been checked.

        The scan-to-check view sets ``_identity_just_checked`` when it
        saves a new number and the stamp together.
        """
        if not self.pk or not self.identity_checked_at:
            return []
        if getattr(self, '_identity_just_checked', False):
            return []
        fields = self.IDENTITY_NUMBER_FIELDS
        if update_fields is not None and not set(fields) & set(update_fields):
            return []
        stored = Horse.objects.filter(pk=self.pk).values(*fields).first()
        if stored is None or all(stored[f] == getattr(self, f) for f in fields):
            return []
        self.identity_checked_at = None
        self.identity_checked_by = None
        return ['identity_checked_at', 'identity_checked_by']

    def mark_identity_checked(self, user):
        """Stamp the record: a person scanned the chip and it matched."""
        self.identity_checked_at = timezone.now()
        self.identity_checked_by = user if getattr(user, 'is_authenticated', False) else None
        self._identity_just_checked = True

    def _delete_unused_photo(self, name):
        """Delete a replaced profile photo's file, unless still in use.

        The gallery (HorsePhoto) may hold the same file: only delete when no
        other row points at it. Before, every replaced photo stayed in
        storage for good. A deleted gallery photo still counts: Undo and
        Recently Deleted can bring it back until the purge.
        """
        in_use = (
            Horse.objects.filter(photo=name).exclude(pk=self.pk).exists()
            or HorsePhoto.all_objects.filter(image=name).exists()
        )
        if not in_use:
            try:
                self.photo.storage.delete(name)
            except Exception:
                logger.warning('Could not delete replaced photo %s', name, exc_info=True)

    def _sync_photo_copies(self):
        """Keep photo_thumb and photo_display in step with photo.

        Makes them when the photo is new/changed (or one is missing) and
        clears them when the photo is removed. A new photo starts with the
        middle of the photo in the small picture. Generation failures
        degrade to "no copy": the templates fall back to the original
        photo, so a bad image never blocks saving the horse. Returns True
        when a field was modified.
        """
        old_photo_name = None
        if self.pk:
            old_photo_name = (
                Horse.objects.filter(pk=self.pk)
                .values_list('photo', flat=True)
                .first()
            )

        if not self.photo:
            if old_photo_name:
                self._delete_unused_photo(old_photo_name)
            had_copies = bool(self.photo_thumb or self.photo_display)
            self._clear_photo_copies()
            return had_copies

        changed_photo = self.photo.name != old_photo_name
        if not changed_photo and self.photo_thumb and self.photo_display:
            return False  # unchanged photo, copies present
        if changed_photo:
            if old_photo_name:
                self._delete_unused_photo(old_photo_name)
            self._clear_photo_copies()
        made_thumb = not self.photo_thumb and self._make_photo_thumb()
        made_display = not self.photo_display and self._make_photo_display()
        return changed_photo or made_thumb or made_display

    def _clear_photo_copies(self):
        for name in ('photo_thumb', 'photo_display'):
            if getattr(self, name):
                getattr(self, name).delete(save=False)
                setattr(self, name, None)
        self.photo_display_width = self.photo_display_height = None
        self.photo_frame_x = self.photo_frame_y = 50
        self.photo_frame_zoom = 100

    def _photo_copy_name(self, kind):
        # A new name each time: a browser keeps a picture by its address,
        # and would show the old crop after a change of the frame.
        base = Path(self.photo.name).stem if self.photo.name else 'horse'
        return f'{base[:40]}-{kind}-{uuid.uuid4().hex[:8]}.jpg'

    def _make_photo_thumb(self):
        from .images import make_avatar_thumbnail

        thumb = make_avatar_thumbnail(
            self.photo, frame=(self.photo_frame_x, self.photo_frame_y, self.photo_frame_zoom))
        if thumb is None:
            return False
        self.photo_thumb.save(self._photo_copy_name('thumb'), thumb, save=False)
        return True

    def _make_photo_display(self):
        from .images import make_whole_photo

        made = make_whole_photo(self.photo)
        if made is None:
            return False
        content, self.photo_display_width, self.photo_display_height = made
        self.photo_display.save(self._photo_copy_name('whole'), content, save=False)
        return True

    def set_photo_frame(self, x, y, zoom):
        """Choose the part of the photo that the small picture shows.
        Returns False, and changes nothing, when the photo cannot be read."""
        old_frame = (self.photo_frame_x, self.photo_frame_y, self.photo_frame_zoom)
        old_thumb = self.photo_thumb.name if self.photo_thumb else ''
        self.photo_frame_x, self.photo_frame_y, self.photo_frame_zoom = x, y, zoom
        if not self._make_photo_thumb():
            self.photo_frame_x, self.photo_frame_y, self.photo_frame_zoom = old_frame
            return False
        self.save(update_fields=[
            'photo_thumb', 'photo_frame_x', 'photo_frame_y', 'photo_frame_zoom', 'updated_at'])
        if old_thumb:
            # Only when the new row is saved: a rollback keeps the old file.
            storage = self.photo_thumb.storage
            transaction.on_commit(lambda: storage.delete(old_thumb))
        return True

    @property
    def dob_is_exact(self):
        return self.dob_precision == self.DobPrecision.EXACT

    @property
    def is_southern_hemisphere(self):
        from .identity import is_southern
        return is_southern(self.country_of_birth)

    @property
    def calculated_age(self):
        """Age in whole years, by one rule for all horses (plan decision 4).

        A year older on 1 January, or on 1 August for a horse foaled in
        the southern hemisphere. Falls back to a stored age only for a
        row that has not been saved since save() started converting it.
        """
        if self.date_of_birth:
            from .identity import age_on
            return age_on(
                timezone.localdate(), self.date_of_birth,
                exact=self.dob_is_exact, southern=self.is_southern_hemisphere,
            )
        return self.age

    @property
    def days_old(self):
        """Whole days since birth, or None without an exact date of birth."""
        if not self.date_of_birth or not self.dob_is_exact:
            return None
        return (timezone.localdate() - self.date_of_birth).days

    @property
    def age_label(self):
        """'3 days old', '6 weeks old', '4 months old' for youngsters;
        '5yo' once a horse is a year old; '' with no age on record.

        A youngster foaled last year is a yearling from 1 January, even
        at 8 months old, so its label says both.
        """
        days = self.days_old
        if days is None:
            age = self.calculated_age
            if age is None:
                return ''
            return 'foal' if age == 0 else f'{age}yo'
        if days < 0:
            return ''
        if days < 365:
            if days < 14:
                label = f'{days} day{"s" if days != 1 else ""} old'
            elif days < 90:
                weeks = days // 7
                label = f'{weeks} week{"s" if weeks != 1 else ""} old'
            else:
                months = days // 30
                label = f'{months} month{"s" if months != 1 else ""} old'
            if (self.calculated_age or 0) >= 1:
                label += ', yearling'
            return label
        return f'{self.calculated_age}yo'

    @property
    def is_youngster(self):
        """Under a year old: the header shows days/weeks/months, not '0yo'."""
        days = self.days_old
        if days is None:
            return self.date_of_birth is not None and self.calculated_age == 0
        return 0 <= days < 365

    @property
    def foaled_display(self):
        """'born 3 May 2011', 'foaled 2011', 'foaled c. 2011' or ''."""
        dob = self.date_of_birth
        if not dob:
            return ''
        if self.dob_precision == self.DobPrecision.YEAR:
            return f'foaled {dob.year}'
        if self.dob_precision == self.DobPrecision.ESTIMATED:
            return f'foaled c. {dob.year}'
        verb = 'foaled' if self.is_youngster else 'born'
        return f'{verb} {dob.day} {dob:%b %Y}'

    @property
    def registered_label(self):
        """'Karma Avicii (GB)': the registered name with its suffix."""
        name = self.registered_name or ''
        if name and self.country_of_birth:
            return f'{name} ({self.country_of_birth})'
        return name

    @property
    def show_registered_name(self):
        """True when the registered name says something the yard name does not."""
        return bool(self.registered_name) and self.registered_name.strip().lower() != self.name.strip().lower()

    @property
    def microchip_display(self):
        from .identity import group_digits, is_standard_microchip
        if is_standard_microchip(self.microchip):
            return group_digits(self.microchip)
        return self.microchip

    @property
    def microchip_hint(self):
        from .identity import microchip_hint
        return microchip_hint(self.microchip)

    @property
    def chip_checker_url(self):
        from .identity import chip_checker_url
        return chip_checker_url(self.microchip)

    @property
    def ueln_display(self):
        from .identity import format_ueln
        return format_ueln(self.ueln)

    @property
    def height_display(self):
        from .identity import format_height
        return format_height(self.height_inches)

    @property
    def is_identity_checked(self):
        return self.identity_checked_at is not None

    def identity_duplicates(self):
        """Other horses with the same microchip or UELN.

        A list of (label, value, other horse). It warns and never blocks:
        old records can hold mistakes, and a returning horse can have two
        records until they are joined.
        """
        found = []
        for field, label in (('microchip', 'Microchip'), ('ueln', 'UELN')):
            value = getattr(self, field)
            if not value:
                continue
            others = Horse.objects.filter(**{field: value})
            if self.pk:
                others = others.exclude(pk=self.pk)
            found += [(label, value, other) for other in others.order_by('-is_active', 'name')[:5]]
        return found

    def identity_warnings(self):
        """Plain-text warnings to show after a save. Never blocks the save."""
        from .identity import microchip_warning, ueln_warning
        warnings = [w for w in (microchip_warning(self.microchip), ueln_warning(self.ueln)) if w]
        for label, value, other in self.identity_duplicates():
            state = '' if other.is_active else ' (departed)'
            warnings.append(f'{label} {value} is also on {other.name}{state}. Is this the same horse?')
        return warnings

    @property
    def missing_identity(self):
        """The key identity fields that are empty, in the words of the card."""
        missing = []
        if not self.microchip:
            missing.append('microchip')
        if not self.ueln:
            missing.append('UELN')
        if not self.passport_number:
            missing.append('passport number')
        if not self.date_of_birth:
            missing.append('foaling date')
        return missing

    @property
    def is_mare(self):
        return self.sex == self.Sex.MARE

    @cached_property
    def foals(self):
        """Return offspring where this horse is the dam."""
        return Horse.objects.filter(dam=self)

    @cached_property
    def current_placement(self):
        """Get the current active placement."""
        return self.placements.filter(end_date__isnull=True).first()

    @cached_property
    def current_location(self):
        """Get the current location."""
        placement = self.current_placement
        return placement.location if placement else None

    @cached_property
    def current_owner(self):
        """The owner of record (``owner_from``): the primary share's owner,
        else the owner of the open stay."""
        primary = self.primary_owner
        if primary:
            return primary
        placement = self.current_placement
        return placement.owner if placement else None

    @cached_property
    def current_owners(self):
        """Get all current fractional owners with their share percentages.

        Returns a list of (owner, share_percentage) tuples.
        Falls back to placement owner at 100% if no ownership records exist.
        """
        shares = list(
            self.ownership_shares.select_related('owner').all()
        )
        if shares:
            return [(s.owner, s.share_percentage) for s in shares]
        # Fallback to placement owner
        if self.current_owner:
            return [(self.current_owner, Decimal('100.00'))]
        return []

    @cached_property
    def primary_owner(self):
        """The owner of the primary share (``primary_share``), or None.

        Reads the prefetched shares when the caller loaded them, else one
        query for all of them (a horse has one to a few).
        """
        prefetched = getattr(self, '_prefetched_objects_cache', {}).get('ownership_shares')
        shares = prefetched if prefetched is not None else self.ownership_shares.select_related('owner')
        share = primary_share(shares)
        return share.owner if share else None

    @cached_property
    def owners(self):
        """Get all current owners via OwnershipShare."""
        return Owner.objects.filter(
            ownership_shares__horse=self
        ).distinct()



# ── Who owns a horse: the one rule ──────────────────────────────────────
#
# A horse's owner of record is the owner of its primary share: the share
# ticked as primary contact, else the largest share, and on a tie the
# share made first. A horse with no shares falls back to the owner of its
# open stay (and, for a departed horse on a list, its last stay).
#
# The invoice run bills the open stay, and the stay follows this owner
# (PlacementService.sync_placement_owner), so every page, reminder and
# bill must read it the same way. It was written out in seven places, and
# they broke a 50/50 tie differently.

PRIMARY_SHARE_ORDER = ('-is_primary_contact', '-share_percentage', 'pk')


def _primary_share_key(share):
    return (not share.is_primary_contact, -share.share_percentage, share.pk or 0)


def primary_share(shares):
    """The share that names a horse's owner, from shares already in hand
    (a list, a prefetch or a queryset), or None when there are none."""
    return min(shares, key=_primary_share_key, default=None)


def owner_from(shares, open_placement=None, last_placement=None):
    """The owner of record from what a caller has loaded: the primary
    share's owner, else the open stay's owner, else the last stay's."""
    share = primary_share(shares)
    if share is not None:
        return share.owner
    for placement in (open_placement, last_placement):
        if placement is not None and placement.owner_id:
            return placement.owner
    return None


def prime_current_owners(horses):
    """Fill ``horse.current_owner`` for many horses in two queries.

    ``current_owner`` costs up to three queries a horse; the reminder jobs
    read it for every record due, which is hundreds of queries on a big
    yard. Same rule as the property (``owner_from``).
    """
    horses = [h for h in horses if 'current_owner' not in h.__dict__]
    if not horses:
        return
    ids = {h.pk for h in horses}
    share_owner = {}
    for share in (
        OwnershipShare.objects.filter(horse_id__in=ids).select_related('owner')
        .order_by('horse_id', *PRIMARY_SHARE_ORDER)
    ):
        share_owner.setdefault(share.horse_id, share.owner)
    placement_owner = {}
    missing = ids - share_owner.keys()
    if missing:
        for placement in (
            Placement.objects.filter(horse_id__in=missing, end_date__isnull=True)
            .select_related('owner').order_by('horse_id', '-start_date')
        ):
            placement_owner.setdefault(placement.horse_id, placement.owner)
    for horse in horses:
        horse.__dict__['current_owner'] = share_owner.get(horse.pk) or placement_owner.get(horse.pk)

class StableStay(AddedBy):
    """A horse in a stable for a span of days. Mirrors Placement.

    Beside the placement, never instead of it: the placement says which
    barn the horse lives in and what its owner pays; this says which
    stable. So a horse that moves from one stable to another keeps its
    placement, and nothing in billing ever reads this table.

    Dates follow the placement convention. A stay that gives way to
    another ends the day before the new one starts.

    There is deliberately no "one open stay per stable" rule: a mare and
    her foal share a stable. Putting a second horse in one is a choice the
    operator confirms (core.stables.StableService.assign).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey(
        'Horse', on_delete=models.CASCADE, related_name='stable_stays',
    )
    stable = models.ForeignKey(
        Stable, on_delete=models.PROTECT, related_name='stays',
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    # True when the stay ended because the placement did, not because
    # somebody took the horse out of the stable. A rate change is saved as
    # a move to the same barn — the old placement closes, a new one opens
    # the next day — and the horse must keep its stable through it. Only a
    # stay closed this way is picked back up when the placement resumes.
    closed_with_placement = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date', '-pk']
        indexes = [
            models.Index(fields=['stable', 'end_date'], name='stablestay_stable_enddate'),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['horse'],
                condition=models.Q(end_date__isnull=True),
                name='stablestay_one_open_per_horse',
            ),
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gte=F('start_date')),
                name='stablestay_ends_after_start',
            ),
        ]

    def __str__(self):
        status = "current" if self.end_date is None else f"ended {self.end_date}"
        return f"{self.horse.name} in {self.stable} ({status})"

    def clean(self):
        super().clean()
        if self.stable_id and self.stable.is_gap:
            raise DjangoValidationError('A gap is not a stable: no horse can be put in it.')

    @property
    def is_current(self):
        return self.end_date is None


class Turnout(models.Model):
    """A standing arrangement: this stabled horse goes out in this location.

    Set once and left until it changes — "Marram goes out in Back
    Paddock". It is not a log of each day: there is no out, no in and no
    time of day, and there must not be. The horse still lives in its barn
    (the placement), which is what its owner pays for; this only says
    where it grazes, so the field can show who uses it and is not marked
    rested while they do.

    Only a horse that lives in a barn has one. Dates as for Placement.
    ``closed_with_placement`` as for StableStay: a rate change or a move
    from one barn to another closes and re-opens the placement, and the
    horse goes on using the same paddock.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey(
        'Horse', on_delete=models.CASCADE, related_name='turnouts',
    )
    location = models.ForeignKey(
        Location, on_delete=models.PROTECT, related_name='turnouts',
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    closed_with_placement = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date', '-pk']
        indexes = [
            models.Index(fields=['location', 'end_date'], name='turnout_loc_enddate'),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['horse'],
                condition=models.Q(end_date__isnull=True),
                name='turnout_one_open_per_horse',
            ),
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gte=F('start_date')),
                name='turnout_ends_after_start',
            ),
        ]

    def __str__(self):
        status = "current" if self.end_date is None else f"ended {self.end_date}"
        return f"{self.horse.name} out in {self.location.name} ({status})"

    def clean(self):
        super().clean()
        if self.location_id and self.location.is_barn:
            raise DjangoValidationError('A horse is turned out on ground, not in a barn.')


class RateType(models.Model):
    """Rate configuration for different livery types."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    class AppliesTo(models.TextChoices):
        ANY = 'any', 'Fields and barns'
        FIELD = 'field', 'Fields'
        BARN = 'barn', 'Barns'

    name = models.CharField(max_length=100)
    # Where this rate belongs, so a move between a field and a barn can
    # suggest the right one and a horse left on the wrong one shows up
    # (core/rates.py). "Fields and barns" — the default — never causes a
    # suggestion or a warning: a yard that sets nothing sees nothing new.
    applies_to = models.CharField(
        max_length=10, choices=AppliesTo.choices, default=AppliesTo.ANY,
        verbose_name='Used for',
        help_text='"Fields" or "Barns" lets a move suggest this rate, and '
                  'flags a horse left on it in the wrong place.',
    )
    daily_rate = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    description = models.TextField(blank=True)
    # Training phase 5 (D8): a livery that includes exercise is never
    # charged for training sessions (training/charges.py).
    includes_exercise = models.BooleanField(
        default=False, verbose_name='Includes exercise',
        help_text='Tick for a ridden or schooling livery. Training sessions are then never charged on top.',
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(daily_rate__gte=0), name='ratetype_daily_rate_not_negative'),
        ]
        ordering = ['daily_rate']

    def __str__(self):
        return f"{self.name} (£{self.daily_rate}/day)"

    # The first date of the price every rate type starts with. Prices
    # added later start on the date chosen for them (past or future).
    FIRST_PRICE_DATE = date(2000, 1, 1)

    def save(self, *args, **kwargs):
        creating = self.pk is None
        super().save(*args, **kwargs)
        if creating:
            RatePrice.objects.create(
                rate_type=self, daily_rate=self.daily_rate,
                effective_from=self.FIRST_PRICE_DATE,
            )

    def apply_current_price(self, today=None):
        """Set ``daily_rate`` (the price shown on screens) to today's price.

        Billing reads the price for each day from RatePrice; this keeps the
        displayed price right when a dated change comes into effect (the
        nightly core.tasks.apply_rate_prices) or is added for a past date.
        """
        current = self.price_on(today or timezone.localdate())
        if current != self.daily_rate:
            RateType.objects.filter(pk=self.pk).update(daily_rate=current)
            self.daily_rate = current
            return True
        return False

    def _price_rows(self):
        """[(effective_from, daily_rate)] oldest first. Uses a prefetch of
        ``prices`` when there is one."""
        rows = sorted(
            (p.effective_from, p.daily_rate) for p in self.prices.all()
        )
        return rows or [(self.FIRST_PRICE_DATE, self.daily_rate)]

    def price_on(self, day):
        """The daily price that applies on ``day``."""
        price = None
        for start, daily_rate in self._price_rows():
            if start > day:
                break
            price = daily_rate
        return price if price is not None else self._price_rows()[0][1]

    def price_segments(self, start, end):
        """[(from, to, daily_rate)] covering ``start``..``end``, split where
        the price changes."""
        segments = []
        changes = [day for day, _ in self._price_rows() if start < day <= end]
        bounds = [start] + changes + [end + timedelta(days=1)]
        for seg_start, next_start in zip(bounds, bounds[1:]):
            segments.append((seg_start, next_start - timedelta(days=1), self.price_on(seg_start)))
        return segments


class RatePrice(models.Model):
    """A rate type's daily price from a date on.

    A price change applies from the date chosen, in the past or the future:
    days before it keep the old price. Before this, editing the price
    repriced every day not yet invoiced, including days before the change,
    and co-owners billed either side of an edit paid different rates.
    Invoices already issued never change.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    rate_type = models.ForeignKey(RateType, on_delete=models.CASCADE, related_name='prices')
    daily_rate = models.DecimalField(
        max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))],
    )
    effective_from = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['rate_type', 'effective_from']
        constraints = [
            models.UniqueConstraint(fields=['rate_type', 'effective_from'], name='rateprice_one_per_day'),
            models.CheckConstraint(condition=Q(daily_rate__gte=0), name='rateprice_daily_rate_not_negative'),
        ]

    def __str__(self):
        return f"{self.rate_type.name}: £{self.daily_rate}/day from {self.effective_from:%d %b %Y}"


class Placement(AddedBy):
    """Tracks where a horse is located and who owns it."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey(
        Horse,
        on_delete=models.CASCADE,
        related_name='placements'
    )
    owner = models.ForeignKey(
        Owner,
        on_delete=models.PROTECT,
        related_name='placements'
    )
    location = models.ForeignKey(
        Location,
        on_delete=models.PROTECT,
        related_name='placements'
    )
    rate_type = models.ForeignKey(
        RateType,
        on_delete=models.PROTECT,
        related_name='placements'
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    expected_departure = models.DateField(
        null=True, blank=True,
        help_text="Anticipated departure date (for forecasting)"
    )

    class DepartureReason(models.TextChoices):
        SOLD = 'sold', 'Sold'
        RETIRED = 'retired', 'Retired'
        DIED = 'died', 'Died or put down'
        OTHER_YARD = 'other_yard', 'Moved to another yard'
        HOME = 'home', 'Went home with owner'
        OTHER = 'other', 'Other'

    # Why the horse left at the end of this stay, and where it went. Both
    # optional. On the stay, not on the horse: a horse can leave and come
    # back more than one time. A departure dated in the future keeps them
    # here until the day.
    departure_reason = models.CharField(
        max_length=20, choices=DepartureReason.choices, blank=True, default='', db_default='',
    )
    departed_to = models.CharField(
        max_length=200, blank=True, default='', db_default='',
        help_text="Where the horse went, for example a yard, a buyer or a town",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['horse', 'end_date'], name='placement_horse_enddate'),
            models.Index(fields=['horse', 'location', 'end_date'], name='placement_horse_loc_end'),
            models.Index(fields=['horse', 'owner', 'end_date'], name='placement_horse_owner_end'),
            models.Index(fields=['organisation', 'end_date'], name='placement_yard_enddate'),
            # Location detail / capacity / emptiness checks all filter
            # location + open placement; the horse-led indexes can't serve them.
            models.Index(fields=['location', 'end_date'], name='placement_loc_enddate'),
        ]
        constraints = [
            # Prevent a horse from having more than one open-ended placement
            models.UniqueConstraint(
                fields=['horse'],
                condition=models.Q(end_date__isnull=True),
                name='unique_active_placement_per_horse',
            ),
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gte=F('start_date')),
                name='placement_ends_after_start',
            ),
        ]

    def __str__(self):
        status = "current" if self.is_current else f"ended {self.end_date}"
        return f"{self.horse.name} at {self.location.name} ({status})"

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        if not self.horse_id or not self.start_date:
            return

        if self.end_date and self.end_date < self.start_date:
            raise ValidationError(
                "Placement end date cannot be before start date."
            )

        # Find overlapping placements for the same horse
        overlapping = Placement.objects.filter(horse=self.horse)
        if self.pk:
            overlapping = overlapping.exclude(pk=self.pk)

        # A placement overlaps if it starts before this one ends
        # and ends after this one starts (or is still open)
        if self.end_date:
            # This placement has a defined range
            overlapping = overlapping.filter(
                start_date__lte=self.end_date
            ).exclude(
                end_date__isnull=False, end_date__lt=self.start_date
            )
        else:
            # This placement is open-ended — overlaps with anything
            # that hasn't ended before this one starts
            overlapping = overlapping.exclude(
                end_date__isnull=False, end_date__lt=self.start_date
            )

        if overlapping.exists():
            conflict = overlapping.first()
            end = conflict.end_date or "present"
            raise ValidationError(
                f"{self.horse.name} already has a placement from "
                f"{conflict.start_date} to {end} that overlaps with these dates."
            )

    def save(self, *args, **kwargs):
        # Always validate overlaps, even when clean() isn't called
        self.full_clean()

        # Lifecycle choke point. Horse.is_active and the field-usage history
        # must stay in step with placements no matter which path writes them
        # (services, placement forms, Django admin, future code) — patching
        # each caller individually is how horses ended up stranded as
        # "departed but placed" in production. Detect the transition here.
        was_open = None
        old_location_id = None
        old_end = None
        creating = self.pk is None
        if not creating:
            old_end, old_location_id = Placement.objects.filter(
                pk=self.pk
            ).values_list('end_date', 'location_id').first() or (None, None)
            was_open = old_end is None

        from .services import LocationUsageService
        # An open stay corrected to another field: the old field never had
        # this horse, the new one did. Without this both fields kept the
        # wrong usage (the old one "horses" and empty, the new one "rested").
        moved_open = (
            not creating and was_open and self.end_date is None
            and old_location_id and old_location_id != self.location_id
        )
        moved_was_empty = (
            LocationUsageService._is_empty(self.location, exclude_horse_ids=[self.horse_id])
            if moved_open else False
        )
        newly_open = self.end_date is None and (creating or not was_open)
        opening_was_empty = (
            LocationUsageService._is_empty(
                self.location, exclude_horse_ids=[self.horse_id]
            )
            if newly_open else False
        )

        super().save(*args, **kwargs)

        if moved_open:
            LocationUsageService.undo_arrival(
                Location.objects.get(pk=old_location_id), self.start_date,
            )
            LocationUsageService.clear_auto_rest_from(self.location, self.start_date)
            LocationUsageService.horses_arrived(
                self.location, self.start_date, was_empty=moved_was_empty,
            )

        if self.end_date is None:
            # An open placement means the horse is on site — never let it
            # sit flagged departed while occupying a field.
            if not self.horse.is_active:
                self.horse.is_active = True
                self.horse.save(update_fields=['is_active'])
            if not creating and was_open is False:
                # Re-opened (departure undone): remove the automatic rest
                # the departure created, if any.
                LocationUsageService.undo_auto_rest(self.location)
            elif newly_open:
                # An auto-rest starting on/after this occupancy is bogus —
                # e.g. the close half of a same-field move created it a
                # moment ago.
                LocationUsageService.clear_auto_rest_from(
                    self.location, self.start_date
                )
                LocationUsageService.horses_arrived(
                    self.location, self.start_date, was_empty=opening_was_empty
                )
        elif was_open and self.end_date is not None:
            # Closed: rest the field if this was its last occupant.
            LocationUsageService.rest_if_empty(self.location, self.end_date)
        elif old_end is not None and self.end_date < old_end:
            # The horse left earlier than recorded.
            LocationUsageService.emptied_earlier(self.location)

        # The same choke point for the horse's stable: it must follow the
        # placement whichever path wrote it (core.stables.StableService).
        from .stables import StableService
        from .turnout import TurnoutService
        StableService.placement_saved(
            self, creating=creating, was_open=was_open, old_end=old_end,
            old_location_id=old_location_id,
        )
        TurnoutService.placement_saved(
            self, creating=creating, was_open=was_open, old_end=old_end,
        )

    def delete(self, *args, **kwargs):
        # Same choke point for deletion: removing a field's last open
        # placement must still rest the field. (Queryset bulk deletes bypass
        # this, as they bypass any model delete.)
        was_open = self.end_date is None
        location = self.location
        start_date = self.start_date
        horse_id = self.horse_id
        super().delete(*args, **kwargs)
        if was_open:
            from .services import LocationUsageService
            from .stables import StableService
            from .turnout import TurnoutService
            LocationUsageService.undo_arrival(location, start_date)
            StableService.placement_deleted(horse_id, location.pk, start_date)
            TurnoutService.placement_deleted(horse_id, start_date)

    @property
    def is_current(self):
        return self.end_date is None

    @property
    def daily_rate(self):
        return self.rate_type.daily_rate

    def get_effective_dates_in_period(self, period_start, period_end):
        """Return (effective_start, effective_end) tuple for a billing period."""
        effective_start = max(self.start_date, period_start)
        effective_end = min(self.end_date or period_end, period_end)
        return (effective_start, effective_end)

    def get_days_in_period(self, period_start, period_end):
        """Calculate billable days within a billing period."""
        effective_start, effective_end = self.get_effective_dates_in_period(period_start, period_end)

        if effective_start > effective_end:
            return 0

        return (effective_end - effective_start).days + 1

    def calculate_charge(self, period_start, period_end):
        """Calculate the charge for this placement in a billing period.

        Each day at the rate type's price on that day (RatePrice).
        """
        return sum(
            (((seg_end - seg_start).days + 1) * price
             for seg_start, seg_end, price in self.price_segments(period_start, period_end)),
            Decimal('0'),
        )

    def price_segments(self, period_start, period_end):
        """[(from, to, daily_rate)] for the billable days in the period."""
        start, end = self.get_effective_dates_in_period(period_start, period_end)
        if start > end:
            return []
        return self.rate_type.price_segments(start, end)


class HorseOwnership(models.Model):
    """LEGACY: dated ownership from before ``OwnershipShare``. Read only.

    Nothing bills, reminds or shows from this table, and nothing writes to
    it. Its rows were never copied into the shares (migration 0007 built
    the shares from open stays), so they can hold the only record of who
    owned a horse between which dates. They are kept, readable in the
    admin (read only), in an owner's data export and by
    ``manage.py check_legacy_ownership``.

    docs/OWNERSHIP_WITH_DATES_PLAN.md says what replaces it: ownership
    shares with dates, which take these rows in as closed periods.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey(
        Horse,
        on_delete=models.CASCADE,
        related_name='ownerships'
    )
    owner = models.ForeignKey(
        Owner,
        on_delete=models.PROTECT,
        related_name='horse_ownerships'
    )
    share_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('0.01')),
            MaxValueValidator(Decimal('100.00'))
        ],
        help_text="Ownership percentage (0.01 to 100.00)"
    )
    effective_from = models.DateField()
    effective_to = models.DateField(
        null=True,
        blank=True,
        help_text="Leave blank if ownership is ongoing"
    )
    is_billing_contact = models.BooleanField(
        default=False,
        help_text="Primary contact for billing communications about this horse"
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(share_percentage__gte=Decimal('0.01'), share_percentage__lte=100),
                name='horseownership_share_in_range',
            ),
            models.CheckConstraint(
                condition=Q(effective_to__isnull=True) | Q(effective_to__gte=F('effective_from')),
                name='horseownership_ends_after_start',
            ),
        ]
        ordering = ['-effective_from', 'owner__name']
        unique_together = [('horse', 'owner', 'effective_from')]
        verbose_name = "Horse Ownership"
        verbose_name_plural = "Horse Ownerships"

    def __str__(self):
        return f"{self.horse.name} - {self.owner.name} ({self.share_percentage}%)"

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()

        if self.effective_to and self.effective_from and self.effective_to < self.effective_from:
            raise ValidationError("Effective end date cannot be before start date.")

    @property
    def is_current(self):
        """Check if this ownership is currently active."""
        today = timezone.localdate()
        if self.effective_from > today:
            return False
        if self.effective_to and self.effective_to < today:
            return False
        return True


class OwnershipShareQuerySet(models.QuerySet):
    def primary_first(self):
        """The primary share first (``PRIMARY_SHARE_ORDER``): ``.first()``
        of this is the share that names the horse's owner."""
        return self.order_by(*PRIMARY_SHARE_ORDER)


class OwnershipShare(models.Model):
    """Fractional ownership of a horse. Shares for a horse must total <= 100%."""

    organisation = organisation_key()

    horse = models.ForeignKey(
        Horse,
        on_delete=models.CASCADE,
        related_name='ownership_shares'
    )
    owner = models.ForeignKey(
        Owner,
        on_delete=models.PROTECT,
        related_name='ownership_shares'
    )
    share_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('0.01')),
            MaxValueValidator(Decimal('100.00')),
        ],
        help_text="Ownership percentage (e.g. 50.00 for 50%)"
    )
    is_primary_contact = models.BooleanField(
        default=False,
        help_text="Primary contact for this horse"
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrgScopedManager.from_queryset(OwnershipShareQuerySet)()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(share_percentage__gte=Decimal('0.01'), share_percentage__lte=100),
                name='ownershipshare_share_in_range',
            ),
        ]
        ordering = ['-share_percentage']
        unique_together = [('horse', 'owner')]
        indexes = [
            models.Index(fields=['horse', 'owner'], name='ownership_horse_owner'),
        ]

    def __str__(self):
        return f"{self.owner.name} owns {self.share_percentage}% of {self.horse.name}"

    @property
    def share_fraction(self):
        """Return share as a decimal fraction (e.g. 0.50 for 50%)."""
        return self.share_percentage / Decimal('100')

    def clean(self):
        from django.core.exceptions import ValidationError
        super().clean()
        if not self.horse_id or getattr(self, '_total_checked_by_formset', False):
            return
        existing = OwnershipShare.objects.filter(horse=self.horse)
        if self.pk:
            existing = existing.exclude(pk=self.pk)
        total = sum(s.share_percentage for s in existing) + (self.share_percentage or Decimal('0'))
        if total > Decimal('100.00'):
            raise ValidationError(
                f"Total ownership for {self.horse.name} would be {total}%, "
                f"which exceeds 100%."
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class PlacementPayer(models.Model):
    """Who pays for a stay that ended before the horse's owners changed.

    Ownership shares have no dates: they say who owns the horse now, and
    livery that is not yet invoiced was billed by them, also for days
    before they owned the horse. So when the owners change from a date
    (``PlacementService.change_owners``), each stay before that date gets
    its payers here: the owners as they were, with their shares. The
    invoice run bills such a stay to these owners and never to the new
    ones (``InvoiceService.calculate_livery_charges``).

    A stay with no rows here is billed as before: by the horse's shares
    when it has co-owners, else to the stay's own owner.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    placement = models.ForeignKey(
        Placement,
        on_delete=models.CASCADE,
        related_name='payers',
    )
    owner = models.ForeignKey(
        Owner,
        on_delete=models.PROTECT,
        related_name='placement_payers',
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
            models.UniqueConstraint(fields=['placement', 'owner'], name='placementpayer_one_row_per_owner'),
            models.CheckConstraint(
                condition=Q(share_percentage__gte=Decimal('0.01'), share_percentage__lte=100),
                name='placementpayer_share_in_range',
            ),
        ]

    def __str__(self):
        return f"{self.owner.name} pays {self.share_percentage}% of stay {self.placement_id}"


def default_muted_reminders():
    """Reminder kinds a new yard starts with switched off (core/reminders.py)."""
    from .reminders import default_muted
    return default_muted()


class NumberSeries:
    """The invoice and credit note numbers of a business: ``invoice_prefix``,
    ``next_invoice_number`` and ``next_credit_note_number`` on the model."""

    def get_next_invoice_number(self):
        """Get and atomically increment the next invoice number.

        Uses select_for_update inside a transaction so that two concurrent
        invoice creations cannot read the same value and emit duplicate
        invoice numbers.
        """
        with transaction.atomic():
            locked = type(self).objects.select_for_update().get(pk=self.pk)
            number = locked.next_invoice_number
            locked.next_invoice_number = number + 1
            # Only the counter moved, which history leaves out.
            locked.skip_history_when_saving = True
            locked.save(update_fields=['next_invoice_number'])
        self.next_invoice_number = number + 1
        return f"{self.invoice_prefix}{number:05d}"

    def get_next_credit_note_number(self):
        """Get and atomically increment the credit note number (CN00001)."""
        with transaction.atomic():
            locked = type(self).objects.select_for_update().get(pk=self.pk)
            number = locked.next_credit_note_number
            locked.next_credit_note_number = number + 1
            locked.skip_history_when_saving = True
            locked.save(update_fields=['next_credit_note_number'])
        self.next_credit_note_number = number + 1
        return f"{self.credit_note_prefix}{number:05d}"


class BusinessSettings(NumberSeries, OneRowForEachYard, models.Model):
    """The yard's business details: one row for each yard (organisations/yard_settings.py)."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    business_name = models.CharField(max_length=200, default="Horse Livery")
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    # The setup checklist on the dashboard (core/setup_checklist.py): hidden
    # by an Administrator before each step is done.
    setup_checklist_hidden = models.BooleanField(default=False, db_default=False)
    # Livery days before this date are not invoiced in Cgate: the yard's old
    # system (for example Yardman) billed them. Empty: every day of a stay.
    livery_billed_from = models.DateField(
        null=True, blank=True, verbose_name='Bill livery in Cgate from',
        help_text='Days before this date are left off invoices: your old system billed them. '
                  'Empty: invoices bill every day of a stay.',
    )
    # "Import from Yardman" in the app (core/switching.py): '' by the rules,
    # 'shown', or 'done' (the yard has moved: hidden but in Settings).
    yardman_switch = models.CharField(max_length=10, blank=True, default='', db_default='')
    website = models.URLField(blank=True)
    vat_registration = models.CharField(
        max_length=50,
        blank=True,
        default="N/A",
        help_text="VAT registration number, or N/A if not registered"
    )
    vat_rate = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text=(
            "VAT percentage added to invoices: 0 if not VAT-registered, "
            "20 for the UK standard rate. Applies to newly created invoices."
        ),
    )
    logo = models.ImageField(
        upload_to=YardPath('business/'), blank=True, null=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'webp', 'heic', 'heif']),
            validate_file_size,
        ],
    )
    bank_details = models.TextField(blank=True, help_text="Bank details for payment")
    card_payment_url = models.URLField(
        blank=True,
        help_text="URL for online card payment (e.g. SumUp link)"
    )
    default_payment_terms = models.PositiveIntegerField(
        default=30,
        help_text="Default payment terms in days"
    )
    invoice_prefix = models.CharField(max_length=10, default="INV")
    next_invoice_number = models.PositiveIntegerField(default=1)
    credit_note_prefix = models.CharField(max_length=10, default="CN")
    next_credit_note_number = models.PositiveIntegerField(default=1)
    auto_generate_invoices = models.BooleanField(
        default=True,
        help_text=(
            "Automatically create draft invoices for the previous month "
            "on the 1st (drafts still need reviewing and sending)"
        ),
    )
    # Kinds of reminder the yard has switched off on its dashboard
    # (core/reminders.py). A list of keys; the farrier is off to start.
    muted_reminders = models.JSONField(default=default_muted_reminders, blank=True)
    # Overdue invoice reminders (invoicing/reminders.py). Blank: the
    # server's OVERDUE_REMINDER_DAYS (1, 14, 30).
    overdue_reminder_days = models.CharField(
        'Reminder days', max_length=40, blank=True,
        help_text='Days after the due date, for example 1, 14, 30. The last one is the final notice.',
    )
    overdue_reminder_message = models.TextField(
        'Reminder message', blank=True, max_length=1000,
        help_text='Added to every overdue reminder email, for example who to call.',
    )
    # The passport scan on Add horse (core/passport_scan.py). Off until an
    # Administrator switches it on: the photo goes to another company.
    read_passports = models.BooleanField(
        'Read passports from a photo', default=False, db_default=False,
        help_text='On Add horse, take a photo of the passport and the form fills itself. '
                  'The photo goes to another company, which reads it with AI.',
    )
    # The secret part of the address in the farrier QR code
    # (health.farrier.qr_token). Blank until the QR page is first opened.
    # "Regenerate" on that page makes a new one, so an old printed or
    # shared code stops working.
    farrier_qr_token = models.CharField(max_length=64, blank=True, default='', db_default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Bank details and VAT settings print on every invoice, so a change to
    # them must be traceable. next_invoice_number moves on every invoice
    # and is left out (get_next_invoice_number skips history).
    history = HistoricalRecords(excluded_fields=[
        'next_invoice_number', 'next_credit_note_number', 'farrier_qr_token', 'updated_at',
    ])

    class Meta:
        verbose_name = "Business Settings"
        verbose_name_plural = "Business Settings"
        constraints = [one_row_for_each_organisation('businesssettings')]

    def __str__(self):
        return self.business_name

    @classmethod
    def get_settings(cls):
        """The current yard's row, made with the defaults if it has none."""
        return cls.current()


class BillingBusiness(NumberSeries, models.Model):
    """Another business that the yard invoices through, with its own Xero
    account, name, bank details, VAT and invoice numbers.

    The yard's main business is ``BusinessSettings``, and has no row here:
    an owner, an invoice, a credit or a Xero connection with ``business``
    empty is the main business's. So a yard with one business has no rows,
    and nothing changes for it. How invoices use it: invoicing/businesses.py.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    business_name = models.CharField('Business name', max_length=200)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    vat_registration = models.CharField(
        'VAT registration', max_length=50, blank=True, default='N/A',
        help_text='VAT registration number, or N/A if not registered.',
    )
    vat_rate = models.DecimalField(
        'VAT rate (%)', max_digits=4, decimal_places=2, default=Decimal('0.00'),
        help_text='0 if not registered for VAT, 20 for the UK standard rate.',
    )
    bank_details = models.TextField(blank=True, help_text='Printed on the invoices of this business.')
    card_payment_url = models.URLField(
        'Card payment link', blank=True, help_text='For example a SumUp link. Leave empty if you have none.',
    )
    invoice_prefix = models.CharField(
        'Invoice number starts with', max_length=10,
        help_text='Letters that no other business here uses, for example TRN for TRN00001.',
    )
    next_invoice_number = models.PositiveIntegerField('Next invoice number', default=1, validators=[MinValueValidator(1)])
    next_credit_note_number = models.PositiveIntegerField(default=1, editable=False)
    sales_account_code = models.CharField(
        'Xero sales account code', max_length=10, default='200',
        help_text="The account that sales go to in this business's Xero. Xero's usual code is 200.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords(excluded_fields=['next_invoice_number', 'next_credit_note_number', 'updated_at'])

    class Meta:
        ordering = ['pk']
        constraints = [
            unique_in_yard('business_name', name='billingbusiness_name_unique_in_yard'),
            unique_in_yard('invoice_prefix', name='billingbusiness_prefix_unique_in_yard'),
        ]

    def __str__(self):
        return self.business_name

    @property
    def credit_note_prefix(self):
        return f'{self.invoice_prefix}CN'

    @property
    def in_use(self):
        """True when an owner, an invoice or a credit is this business's."""
        return any(rows.exists() for rows in (self.owners, self.invoices, self.client_credits))


class CalendarEntry(models.Model):
    """A general item on the dashboard calendar: a hay delivery, a yard
    meeting, a show. Anything the yard wants on a day that no other record
    puts there.

    It shows on the calendar on its date, in that day's list, and in the
    notification centre on the day itself
    (core.dashboard.attention._calendar_entries). A location or a horse is
    optional; a location puts it on that site for the site switch.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    title = models.CharField(max_length=120)
    date = models.DateField(db_index=True)
    time = models.TimeField(null=True, blank=True, help_text="Optional.")
    location = models.ForeignKey(
        'Location', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='calendar_entries',
    )
    horse = models.ForeignKey(
        'Horse', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='calendar_entries',
    )
    notes = models.TextField(blank=True)

    class Repeat(models.TextChoices):
        NONE = '', 'Does not repeat'
        DAILY = 'daily', 'Every day'
        WEEKLY = 'weekly', 'Every week'
        FORTNIGHTLY = 'fortnightly', 'Every 2 weeks'
        MONTHLY = 'monthly', 'Every month'
        YEARLY = 'yearly', 'Every year'

    # A repeating item is one row: ``date`` is the first day, ``repeat``
    # the rule, ``repeat_until`` the last day it may fall on (blank: no
    # end). ``skip_dates`` holds the days taken off one at a time
    # ("Delete this day only"), as ISO strings.
    repeat = models.CharField(max_length=12, choices=Repeat.choices, blank=True, default='')
    # Not used since the section pages went (docs/SECTION_DASHBOARDS_PLAN.md
    # 11, C6): the Dashboard shows every item. The column stays for one
    # release, because the old code reads it while a deploy runs. A later
    # change can remove the field and drop the column.
    section = models.CharField(max_length=12, blank=True, default='', db_default='')
    repeat_until = models.DateField(null=True, blank=True)
    skip_dates = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'time', 'pk']
        verbose_name_plural = 'calendar entries'

    def __str__(self):
        return f'{self.title} ({self.date:%d %b %Y})'

    # A guard, not a limit anyone meets: a daily item over the calendar's
    # widest window (two years) is about 800 days.
    MAX_OCCURRENCES = 1000

    def occurrences(self, start, end):
        """The days in ``start``..``end`` (both included) the item falls on.

        A monthly item on the 31st falls on the last day of a shorter
        month; a yearly one on 29 February falls on the 28th in other
        years. Skipped days are left out.
        """
        import calendar as stdlib_calendar

        last = end if self.repeat_until is None else min(end, self.repeat_until)
        skipped = set(self.skip_dates or [])
        if not self.repeat:
            days = [self.date] if start <= self.date <= last else []
            return [d for d in days if d.isoformat() not in skipped]

        def nth(n):
            if self.repeat == self.Repeat.DAILY:
                return self.date + timedelta(days=n)
            if self.repeat == self.Repeat.WEEKLY:
                return self.date + timedelta(weeks=n)
            if self.repeat == self.Repeat.FORTNIGHTLY:
                return self.date + timedelta(weeks=2 * n)
            months = n if self.repeat == self.Repeat.MONTHLY else 12 * n
            index = self.date.month - 1 + months
            year, month = self.date.year + index // 12, index % 12 + 1
            day = min(self.date.day, stdlib_calendar.monthrange(year, month)[1])
            return date(year, month, day)

        # Jump close to ``start`` instead of walking from the first day.
        n = 0
        if start > self.date:
            gap = (start - self.date).days
            n = {
                self.Repeat.DAILY: gap, self.Repeat.WEEKLY: gap // 7,
                self.Repeat.FORTNIGHTLY: gap // 14, self.Repeat.MONTHLY: max(0, gap // 31 - 1),
                self.Repeat.YEARLY: max(0, gap // 366 - 1),
            }[self.repeat]
        days = []
        for _ in range(self.MAX_OCCURRENCES):
            day = nth(n)
            if day > last:
                break
            if day >= start and day.isoformat() not in skipped:
                days.append(day)
            n += 1
        return days


class DashboardPreference(models.Model):
    """Per-user home dashboard layout (widget visibility + order)."""

    organisation = organisation_key()
    objects = OrgScopedManager()

    # One row for each person in each yard: a person in 2 yards has a
    # layout in each. (A one-to-one link to the user, before, let a person
    # have a row in one yard only: the dashboard and Settings of their
    # second yard failed.)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='dashboard_preferences',
    )
    # {"attention": {"visible": True, "order": 0}, ...}
    layout = models.JSONField(default=dict, blank=True)
    # The person's one site choice, shared by the dashboard and Locations
    # (core.site_choice): a site name, '_all', '_none', or blank for none yet.
    site = models.CharField(max_length=100, blank=True, default='')
    # The location the Near you card highlights when GPS has no answer.
    pinned_location = models.ForeignKey(
        Location, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='pinned_by',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [unique_in_yard('user', name='dashboardpreference_one_per_user_in_yard')]

    def __str__(self):
        return f"DashboardPreference for {self.user}"

    @classmethod
    def get_for(cls, user):
        """Get-or-create the user's preference row (mirrors BusinessSettings.get_settings)."""
        obj, _ = cls.objects.get_or_create(user=user)
        return obj

    def resolved_layout(self):
        """Merge stored layout over DEFAULT_LAYOUT.

        New widgets added to the registry appear visible at the end of their
        group's order. Stored keys no longer in the registry are ignored.
        """
        from .dashboard_widgets import DEFAULT_LAYOUT, WIDGETS_BY_KEY
        resolved = {}
        for key, default in DEFAULT_LAYOUT.items():
            stored = self.layout.get(key) if isinstance(self.layout, dict) else None
            if isinstance(stored, dict):
                resolved[key] = {
                    "visible": bool(stored.get("visible", default["visible"])),
                    "order": int(stored.get("order", default["order"])),
                }
            else:
                resolved[key] = dict(default)
        # Drop any stale keys (defensive — DEFAULT_LAYOUT is already the filter).
        return {k: v for k, v in resolved.items() if k in WIDGETS_BY_KEY}

    def visible_keys(self):
        """The set of widget keys this user sees (visible, and allowed)."""
        return {key for keys in self.visible_ordered_keys_by_group().values() for key in keys}

    def visible_ordered_keys_by_group(self):
        """Return {group: [key, ...]} filtered to visible keys, sorted by order.

        Widgets tied to a feature area the user's role can't view are
        dropped regardless of stored preference.
        """
        from .dashboard_widgets import GROUPS, WIDGETS_BY_KEY, widget_available
        from .permissions import access_map
        levels = access_map(self.user)
        layout = self.resolved_layout()
        grouped = {g: [] for g in GROUPS}
        ordered = sorted(layout.items(), key=lambda kv: kv[1]["order"])
        for key, meta in ordered:
            if not meta["visible"]:
                continue
            widget = WIDGETS_BY_KEY[key]
            if levels[widget["feature"]] == "hidden":
                continue
            if not widget_available(widget):
                continue
            grouped[widget["group"]].append(key)
        return grouped


class Document(SoftDeleteModel):
    """A file attached to a horse or an owner: passport scan, insurance
    certificate, registration papers, loan agreement, etc.

    Documents with an expiry date are chased by the daily reminder task
    (notifications.tasks.send_document_expiry_reminders) so an insurance
    certificate can't lapse silently.
    """

    organisation = organisation_key()

    class DocType(models.TextChoices):
        PASSPORT = 'passport', 'Passport'
        INSURANCE = 'insurance', 'Insurance Certificate'
        REGISTRATION = 'registration', 'Registration Papers'
        LOAN_AGREEMENT = 'loan_agreement', 'Loan Agreement'
        VET_REPORT = 'vet_report', 'Vet Report'
        OTHER = 'other', 'Other'

    horse = models.ForeignKey(
        Horse,
        on_delete=models.CASCADE,
        related_name='documents',
        null=True,
        blank=True,
    )
    owner = models.ForeignKey(
        Owner,
        on_delete=models.CASCADE,
        related_name='documents',
        null=True,
        blank=True,
    )
    doc_type = models.CharField(
        max_length=20,
        choices=DocType.choices,
        default=DocType.OTHER,
    )
    title = models.CharField(
        max_length=200,
        blank=True,
        help_text="Leave blank to use the document type.",
    )
    file = models.FileField(
        upload_to=YardPath('documents/%Y/%m/'),
        validators=[
            FileExtensionValidator(allowed_extensions=[
                'pdf', 'jpg', 'jpeg', 'png', 'webp', 'heic', 'heif',
                'doc', 'docx',
            ]),
            validate_file_size,
            validate_file_content,
        ],
    )
    expiry_date = models.DateField(
        null=True,
        blank=True,
        help_text="Leave blank if the document doesn't expire",
    )
    expiry_reminder_sent = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_documents',
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']
        # Expiry reminders and the dashboard filter on it.
        indexes = [models.Index(fields=['organisation', 'expiry_date'], name='document_yard_expiry')]

    def __str__(self):
        attached_to = self.horse or self.owner
        return f"{self.get_doc_type_display()}: {self.title} ({attached_to})"

    def clean(self):
        if not self.horse and not self.owner:
            raise DjangoValidationError(
                "A document must be attached to a horse or an owner."
            )

    def default_title(self):
        """The title used when none is typed: the document type, or for
        "Other" the file's own name without its extension."""
        if self.doc_type != self.DocType.OTHER:
            return self.get_doc_type_display()
        name = os.path.basename(self.file.name or '') if self.file else ''
        stem = os.path.splitext(name)[0].strip()
        return stem or 'Document'

    def save(self, *args, **kwargs):
        if not (self.title or '').strip():
            self.title = self.default_title()
        # A changed expiry date re-arms the reminder.
        if self.pk:
            old = Document.objects.filter(pk=self.pk).values_list(
                'expiry_date', flat=True
            ).first()
            if old != self.expiry_date:
                self.expiry_reminder_sent = False
        super().save(*args, **kwargs)
        # A passport on file means the horse has one (UX review A4). The
        # upload views read this to say so in their message.
        self.horse_passport_marked = False
        if (self.doc_type == self.DocType.PASSPORT and self.horse_id and self.deleted_at is None
                and not self.horse.has_passport):
            self.horse.has_passport = True
            self.horse.save(update_fields=['has_passport', 'updated_at'])
            self.horse_passport_marked = True

    @property
    def is_expired(self):
        from django.utils import timezone
        return bool(self.expiry_date) and self.expiry_date < timezone.localdate()



def documents_needing_renewal(queryset, today=None):
    """Documents whose expiry still matters: the shared rule for the
    dashboard inbox and the yard's expiry email.

    Leaves out documents of departed horses and archived owners, and an
    expired document that was renewed: one of the same type, for the same
    horse or owner, is still valid (a renewed insurance certificate left
    the old one "expired" in the inbox for good). A document that has not
    expired yet always stays: a yard can hold two policies of one type.
    """
    from django.db.models import Exists, OuterRef

    today = today or timezone.localdate()
    renewed = Document.objects.filter(
        doc_type=OuterRef('doc_type'),
        expiry_date__gte=today,
    ).filter(
        Q(horse_id=OuterRef('horse_id'))
        | Q(horse__isnull=True, owner_id=OuterRef('owner_id'))
    )
    return queryset.filter(
        Q(horse__is_active=True) | Q(horse__isnull=True, owner__is_archived=False)
    ).exclude(Q(expiry_date__lt=today) & Exists(renewed))


class HorseIdentifier(models.Model):
    """A number or link that some horses have and others do not.

    Stud-book and breed-society numbers, a Racing Post profile, an old
    microchip or passport (docs/HORSE_IDENTITY_AND_PEDIGREE_PLAN.md §6.2).
    The microchip, UELN and passport number themselves stay on Horse.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Kind(models.TextChoices):
        STUD_BOOK = 'stud_book', 'Stud book'
        RACING = 'racing', 'Racing'
        BREED_SOCIETY = 'breed_society', 'Breed society'
        COMPETITION = 'competition', 'Competition'
        OLD_MICROCHIP = 'old_microchip', 'Old microchip'
        OLD_PASSPORT = 'old_passport', 'Old passport'
        OTHER = 'other', 'Other'

    # Suggestions for the issuer box. Any text is accepted.
    ISSUER_SUGGESTIONS = (
        'Weatherbys GSB', 'Racing Post', 'Stud Book Argentino', 'Tattersalls',
        'Goffs', 'Hurlingham Polo Association', 'FEI', 'British Eventing',
        'British Showjumping',
    )

    horse = models.ForeignKey(Horse, on_delete=models.CASCADE, related_name='identifiers')
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.OTHER)
    value = models.CharField(max_length=100, blank=True, help_text="The number, if there is one")
    issuer = models.CharField(max_length=100, blank=True, help_text="For example Weatherbys GSB or Racing Post")
    url = models.URLField(
        'Link', max_length=500, blank=True,
        help_text="A link to the horse's page, for example on Weatherbys or Racing Post",
    )
    checked = models.BooleanField(default=False, help_text="Compared with the passport or the issuer's record")
    checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+',
    )
    checked_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    history = HistoricalRecords()

    class Meta:
        ordering = ['kind', 'created_at']

    def __str__(self):
        return f'{self.label}: {self.value or self.url}'

    @property
    def label(self):
        return self.issuer or self.get_kind_display()

    @property
    def link_host(self):
        """'racingpost.com' for the "Open on …" text."""
        from urllib.parse import urlsplit
        host = urlsplit(self.url).hostname or ''
        return host[4:] if host.startswith('www.') else host

    def clean(self):
        super().clean()
        if not (self.value or self.url):
            raise DjangoValidationError('Type a number, a link, or both.')
        if self.url and not self.url.lower().startswith(('https://', 'http://')):
            raise DjangoValidationError({'url': 'Use a web link that starts with https://'})


class HorseNote(models.Model):
    """One dated note about a horse, with the name of the person: the
    Diary card on the horse page.

    For what the yard sees day to day ("did not eat up", "new rug on").
    ``Horse.notes`` stays the standing note that a person must read before
    they handle the horse. A note from a messaging app is saved here
    (docs/MESSAGING_CAPTURE_PLAN.md).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.ForeignKey(Horse, on_delete=models.CASCADE, related_name='diary_notes')
    text = models.TextField(max_length=2000)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [models.Index(fields=['horse', '-created_at'], name='horse_note_horse_created')]

    def __str__(self):
        return f"{self.horse} · note · {self.created_at:%d %b %Y}"

    @property
    def author(self):
        user = self.created_by
        return (user.get_full_name() or user.username) if user else ''


def new_tag_key():
    """12 random bytes: 16 characters, short enough for a small QR code."""
    import secrets

    return secrets.token_urlsafe(12)


class HorseTagLink(models.Model):
    """The secret of a horse's QR code: the address ``/t/<key>/``.

    The door tag's QR code holds this address, not the horse's id
    (docs/DOOR_TAG_QR_PLAN.md). A scan by a person of the yard opens the
    horse page; anybody else gets the guest page. A new key (a lost tag)
    stops the old code. One for each horse, made at the first print.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    horse = models.OneToOneField(Horse, on_delete=models.CASCADE, related_name='tag_link')
    key = models.CharField(max_length=32, unique=True, default=new_tag_key, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.horse} · QR code"


class HorsePhoto(SoftDeleteModel):
    """A quick-add photo on a horse's record: condition shots, markings,
    injuries, arrival/check-in snaps.

    Passport photos are deliberately not a category here — the quick-add
    flow routes those to Document (doc_type=passport) so the documents card
    and expiry reminders keep working.

    Delete is a soft delete with Undo (UX review B4): the files stay until
    the nightly purge (core.tasks.purge_soft_deleted), which calls purge().
    """

    organisation = organisation_key()

    class Category(models.TextChoices):
        CONDITION = 'condition', 'Condition'
        MARKINGS = 'markings', 'Markings'
        INJURY = 'injury', 'Injury'
        # A photo that was added on a vet visit (health.visit_photos). The
        # quick-add form does not offer it: the vet visit form makes it.
        VET = 'vet', 'Vet visit'
        ARRIVAL = 'arrival', 'Arrival / check-in'
        FOALING = 'foaling', 'Foaling'
        OTHER = 'other', 'Other'

    horse = models.ForeignKey(
        Horse,
        on_delete=models.CASCADE,
        related_name='photos',
    )
    image = models.ImageField(
        upload_to=YardPath('horse_photos/%Y/%m/'),
        validators=[
            FileExtensionValidator(allowed_extensions=[
                'jpg', 'jpeg', 'png', 'webp', 'heic', 'heif',
            ]),
            validate_file_size,
        ],
    )
    # A small copy of the whole photo, made on save: the lists show this.
    # Its name ends in WHOLE_THUMB. A thumb without that ending is an old
    # square one (refresh_photo_copies in core/tasks.py makes it again).
    thumb = models.ImageField(
        upload_to=YardPath('horse_photos/thumbs/%Y/%m/'),
        null=True,
        blank=True,
        editable=False,
    )
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.CONDITION,
    )
    caption = models.CharField(max_length=200, blank=True)
    taken_at = models.DateTimeField(null=True, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_horse_photos',
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.get_category_display()} photo of {self.horse}"

    WHOLE_THUMB = '-whole'

    @property
    def taken_on(self):
        """The date of the photo: when it was taken, if that is recorded,
        else when it arrived."""
        return timezone.localtime(self.taken_at or self.uploaded_at).date()

    def save(self, *args, **kwargs):
        # Photos are immutable once uploaded, so unlike Horse.photo_thumb
        # there is no change-diffing: generate the thumb once, on first save.
        # Generation failures degrade to "no thumbnail" — the grid falls
        # back to the original image.
        if self.image and not self.thumb:
            self.make_thumb()
        super().save(*args, **kwargs)

    def make_thumb(self):
        """Make the small copy of the whole photo. False when the photo
        cannot be read. Does not save the row."""
        from .images import GRID_THUMB_MAX_SIDE, make_whole_photo

        made = make_whole_photo(self.image, max_side=GRID_THUMB_MAX_SIDE)
        if made is None:
            return False
        base = Path(self.image.name).stem if self.image.name else 'photo'
        self.thumb.save(f'{base[:40]}{self.WHOLE_THUMB}.jpg', made[0], save=False)
        return True

    def purge(self):
        """Delete for good, with the files (the purge job calls this)."""
        self.image.delete(save=False)
        if self.thumb:
            self.thumb.delete(save=False)
        self.delete()


class Role(models.Model):
    """A named staff role with a per-feature access map (the Role Suite).

    ``access`` stores ``{"horses": "full", "invoices": "view", ...}`` keyed
    by ``core.features`` registry keys. Resolution merges it over registry
    defaults so features added later appear automatically (hidden) without a
    data migration — the same pattern as ``DashboardPreference.resolved_layout``.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, blank=True)
    # The seeded Administrator role: cannot be deleted and always resolves
    # to full access everywhere, so a yard can never lock itself out.
    is_system = models.BooleanField(default=False)
    access = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # What each role could reach, and when that changed.
    history = HistoricalRecords(excluded_fields=['updated_at'])

    class Meta:
        ordering = ['name']
        constraints = [unique_in_yard('name', name='role_name_unique_in_yard')]

    def __str__(self):
        return self.name

    def resolved_access(self):
        """Feature→level map covering every registry feature."""
        from .features import ALL_FULL, DEFAULT_LEVELS, clamp_level
        if self.is_system:
            return dict(ALL_FULL)
        resolved = dict(DEFAULT_LEVELS)
        stored = self.access if isinstance(self.access, dict) else {}
        for key in resolved:
            if key in stored:
                resolved[key] = clamp_level(key, stored[key])
        return resolved


class UserRole(models.Model):
    """Assignment of a user to a role. Users without one see nothing."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='role_assignment',
    )
    # PROTECT: deleting a role with members requires reassigning them first.
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name='assignments')
    assigned_at = models.DateTimeField(auto_now_add=True)

    # Who was given which role, and by whom.
    history = HistoricalRecords()

    def __str__(self):
        return f"{self.user} → {self.role}"


class MFAExemption(models.Model):
    """Replaced by ``organisations.Membership.two_step_excused``, which is for
    one yard. This row was for the person, in every yard. No code reads it:
    organisations 0008 copied the rows. The table stays, so the code of
    before still works if a deploy goes back.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mfa_exemption',
    )
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+',
    )
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.user} (exempt from two-step sign-in)"


class AttentionDismissal(models.Model):
    """A Needs action item an Administrator dismissed from the dashboard.

    For the whole yard, not one user: the item is dealt with or not worth
    chasing. ``key`` is the item's own key (``vaccination-12``); ``due`` is
    its due date when it was dismissed, so the same record with a new date
    is a new reminder and shows again. Items with no date stay dismissed
    until an Administrator restores them. The page behind the item (Health,
    Invoices) is not changed (core/dashboard/dismissals.py).
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    key = models.CharField(max_length=120)
    due = models.CharField(max_length=10, blank=True, default='')
    dismissed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+',
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            unique_in_yard('key', 'due', name='attention_dismissal_once_in_yard'),
        ]

    def __str__(self):
        return f"{self.key} ({self.due or 'no date'})"


class GoogleIdentity(models.Model):
    """The Google account a user signs in with. One for each user.

    Made when a signed-in user connects Google on their Account Security
    page (``core/views/google.py``). Sign-in looks the row up by ``sub``,
    Google's permanent ID for the account, never by email: Google says an
    account's email address can change and the ``sub`` cannot.

    No Google token is stored. Linking and unlinking go in the audit trail
    as ``AuditEvent`` rows.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='google_identity',
    )
    sub = models.CharField(max_length=255, unique=True)
    # Copies from the ID token at the time of linking, for display only.
    email = models.EmailField()
    hosted_domain = models.CharField(max_length=255, blank=True)
    linked_at = models.DateTimeField(default=timezone.now)
    last_used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user} → Google {self.email}"


class AppleIdentity(models.Model):
    """The Apple ID a user signs in with. One for each user.

    Made when a person links Sign in with Apple: from the invitation page,
    or from Account Security (``core/views/apple.py``). Sign-in looks the
    row up by ``sub``, Apple's permanent ID for the person in this app,
    never by email. Apple gives no email address and no name here: the
    app asks for neither (docs/APPLE_SIGN_IN.md).

    ``refresh_token`` is kept for one use only: to tell Apple to end the
    link (``core.apple_sign_in.revoke``) when the person disconnects
    Apple or deletes their account. Apple asks apps to do that. It is
    encrypted (core/encryption.py), and nothing signs in with it.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='apple_identity',
    )
    sub = models.CharField(max_length=255, unique=True)
    # Which of our two Apple client IDs got the refresh token: the
    # website's Services ID or the app's bundle ID. Apple revokes a token
    # only for the client ID that got it.
    client_id = models.CharField(max_length=255, blank=True)
    refresh_token = EncryptedTextField(blank=True, default='')
    linked_at = models.DateTimeField(default=timezone.now)
    last_used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user} → Apple ID"


class BackupRun(models.Model):
    """One attempt at an off-site backup, successful or not.

    The point of this table is staleness. A backup job that quietly stopped
    running three weeks ago looks exactly like one that is working, right
    up until you need it. With a row per attempt you can ask "when did a
    backup last succeed?" and get an answer.

    Rows are small and one is written per night, so they are never pruned.
    """

    STATUS_RUNNING = 'running'
    STATUS_SUCCESS = 'success'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [
        (STATUS_RUNNING, 'Running'),
        (STATUS_SUCCESS, 'Success'),
        (STATUS_FAILED, 'Failed'),
    ]

    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default=STATUS_RUNNING,
    )
    database_bytes = models.BigIntegerField(default=0)
    media_bytes = models.BigIntegerField(default=0)
    objects_pruned = models.PositiveIntegerField(default=0)
    # What was written, so a restore does not need a bucket listing to
    # find the right file.
    keys = models.TextField(blank=True, help_text='One object key per line.')
    # Truncated on write: a traceback can be long, and this is a summary
    # table rather than a log.
    error = models.TextField(blank=True)

    class Meta:
        ordering = ['-started_at']
        verbose_name = 'Backup run'

    def __str__(self):
        return f'{self.get_status_display()} backup at {self.started_at:%Y-%m-%d %H:%M}'

    @property
    def duration(self):
        if not self.finished_at:
            return None
        return self.finished_at - self.started_at

    @classmethod
    def last_success(cls):
        return cls.objects.filter(status=cls.STATUS_SUCCESS).first()


class ScheduledRun(models.Model):
    """One day's run of one scheduled task for one yard (core/jobs.py).

    The unique (yard, task, day) set is the claim that stops a task running
    twice: a second beat process or a redelivered message finds the row
    taken. The rows also answer "when did this task last run?". Rows older
    than SCHEDULED_RUN_RETENTION_DAYS are removed by the nightly purge.

    An install-wide task (organisations/background.py) has no yard.
    """

    class Status(models.TextChoices):
        RUNNING = 'running', 'Running'
        SUCCESS = 'success', 'Finished'
        FAILED = 'failed', 'Failed'

    organisation = organisation_key(null=True)

    task_name = models.CharField(max_length=200)
    run_key = models.CharField(max_length=20, help_text='The local date of the run.')
    task_id = models.CharField(max_length=255)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RUNNING)
    started_at = models.DateTimeField(default=timezone.now)
    finished_at = models.DateTimeField(null=True, blank=True)
    result = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ['-started_at']
        constraints = [
            unique_in_yard('task_name', 'run_key', name='one_scheduled_run_per_day_in_yard'),
            # NULL is never equal to NULL, so the rule above does not stop
            # two runs of an install-wide task.
            models.UniqueConstraint(
                fields=['task_name', 'run_key'], condition=models.Q(organisation__isnull=True),
                name='one_install_wide_run_per_day',
            ),
        ]

    def __str__(self):
        return f'{self.task_name} on {self.run_key}: {self.get_status_display()}'


class FailedTask(models.Model):
    """A background task that failed every retry (core/jobs.py).

    Settings → Background Tasks lists the open ones, with Run again and
    Dismiss. Dismissed rows older than FAILED_TASK_RETENTION_DAYS are
    removed by the nightly purge.
    """

    organisation = organisation_key(null=True)

    task_name = models.CharField(max_length=200)
    task_id = models.CharField(max_length=255, blank=True)
    # Task arguments are primary keys and flags, never personal data.
    args = models.JSONField(default=list, blank=True)
    kwargs = models.JSONField(default=dict, blank=True)
    error = models.CharField(max_length=1000)
    traceback = models.TextField(blank=True)
    retries = models.PositiveSmallIntegerField(default=0)
    failed_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    resolution = models.CharField(max_length=20, blank=True, help_text='"run again" or "dismissed".')

    class Meta:
        ordering = ['-failed_at']
        indexes = [models.Index(fields=['resolved_at', 'failed_at'])]

    def __str__(self):
        return f'{self.task_name} failed at {self.failed_at:%Y-%m-%d %H:%M}'

    @property
    def short_name(self):
        return self.task_name.rsplit('.', 1)[-1].replace('_', ' ').capitalize()


class AuditEvent(models.Model):
    """A security or account action: who did it, to whom, and when.

    Record changes (an invoice edited, a payment deleted) are kept by
    django-simple-history on the models themselves. This table holds the
    things that are not a row changing: signing in, two-step sign-in
    being turned off, a lockout cleared, a user signed out everywhere.

    The labels are copied at the time, so the trail still reads correctly
    after a user is renamed or deleted. Written through ``core.audit``.
    """

    organisation = organisation_key(null=True)

    class Action(models.TextChoices):
        SIGNED_IN = 'signed_in', 'Signed in'
        SIGNED_OUT = 'signed_out', 'Signed out'
        USER_CREATED = 'user_created', 'User created'
        USER_INVITED = 'user_invited', 'User invited'
        USER_UPDATED = 'user_updated', 'User details changed'
        USER_ACTIVATED = 'user_activated', 'User reactivated'
        USER_DEACTIVATED = 'user_deactivated', 'User deactivated'
        PASSWORD_SET_BY_ADMIN = 'password_set_by_admin', 'Password set by an administrator'
        PASSWORD_CHANGED = 'password_changed', 'Password changed'
        PASSWORD_RESET = 'password_reset', 'Password reset by email'
        INVITE_ACCEPTED = 'invite_accepted', 'Invitation accepted'
        LOCKOUT_CLEARED = 'lockout_cleared', 'Sign-in lockout cleared'
        SIGNED_OUT_EVERYWHERE = 'signed_out_everywhere', 'Signed out everywhere'
        MFA_ENABLED = 'mfa_enabled', 'Two-step sign-in turned on'
        MFA_DISABLED = 'mfa_disabled', 'Two-step sign-in turned off'
        MFA_RESET = 'mfa_reset', 'Two-step sign-in turned off for someone else'
        MFA_RECOVERY_CODE_USED = 'mfa_recovery_code_used', 'Recovery code used'
        MFA_RECOVERY_CODES_RENEWED = 'mfa_recovery_codes_renewed', 'New recovery codes made'
        MFA_DEVICE_REMEMBERED = 'mfa_device_remembered', 'Device remembered for two-step sign-in'
        MFA_CODE_SKIPPED = 'mfa_code_skipped', 'Signed in without a code on a remembered device'
        MFA_EXEMPTED = 'mfa_exempted', 'Excused from two-step sign-in'
        MFA_EXEMPTION_REMOVED = 'mfa_exemption_removed', 'No longer excused from two-step sign-in'
        GOOGLE_LINKED = 'google_linked', 'Google account connected'
        GOOGLE_UNLINKED = 'google_unlinked', 'Google account disconnected'
        GOOGLE_SIGN_IN_REFUSED = 'google_sign_in_refused', 'Google sign-in refused'
        APPLE_LINKED = 'apple_linked', 'Apple ID connected'
        APPLE_UNLINKED = 'apple_unlinked', 'Apple ID disconnected'
        APPLE_SIGN_IN_REFUSED = 'apple_sign_in_refused', 'Sign in with Apple refused'
        OWNER_EXPORTED = 'owner_exported', "Owner's personal data exported"
        OWNER_ERASED = 'owner_erased', "Owner's contact details erased"
        OWNER_ANONYMISED = 'owner_anonymised', 'Owner anonymised'
        RECORDS_IMPORTED = 'records_imported', 'Horse records imported'
        OWNERS_IMPORTED = 'owners_imported', 'Owners imported'
        OWNER_IMPORT_UNDONE = 'owner_import_undone', 'Owner import undone'
        YARDMAN_IMPORTED = 'yardman_imported', 'Yardman files imported'
        YARDMAN_IMPORT_UNDONE = 'yardman_import_undone', 'Yardman import undone'
        SUPPORT_STARTED = 'support_started', 'EquiTab support opened this yard'
        SUPPORT_ENDED = 'support_ended', 'EquiTab support closed this yard'
        ACCOUNT_DELETED = 'account_deleted', 'Account deleted by its owner'

    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    action = models.CharField(max_length=40, choices=Action.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+',
    )
    actor_label = models.CharField(max_length=254, blank=True)
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+',
    )
    target_label = models.CharField(max_length=254, blank=True)
    detail = models.CharField(max_length=500, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        indexes = [
            models.Index(fields=['target_user', 'created_at'], name='auditevent_target_created'),
        ]

    def __str__(self):
        return f'{self.get_action_display()} — {self.target_label or self.actor_label} at {self.created_at:%Y-%m-%d %H:%M}'


class UserProfile(models.Model):
    """The signed-in person's own details beyond Django's user: a phone
    number and a profile photo. Edited in the profile pop-up
    (core.views.profile). The photo is stored only as a small square
    JPEG; the upload itself is not kept."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile',
    )
    phone = models.CharField(max_length=50, blank=True)
    # The mobile number that signs this person in, with their password, as
    # +447700900123 (core/sign_in_name.py). Null: they do not use one. Apart
    # from ``phone``, which two people can share (a yard's phone).
    sign_in_phone = models.CharField(max_length=20, null=True, blank=True, unique=True)
    photo = models.ImageField(upload_to='people/', blank=True, null=True)

    class DisplaySize(models.TextChoices):
        # The size of everything on a computer (lg and up). Phones are not
        # changed. Compact is a browser zoom of 75% (9px small text), Medium
        # 87.5%, Large 100%. Medium is the default (pre-launch review:
        # Compact's small text and 18px row buttons were too small).
        COMPACT = 'compact', 'Compact'
        MEDIUM = 'medium', 'Medium'
        LARGE = 'large', 'Large'

    display_size = models.CharField(
        max_length=10, choices=DisplaySize.choices, default=DisplaySize.MEDIUM,
        db_default=DisplaySize.MEDIUM,
    )

    class PhoneTextSize(models.TextChoices):
        # The size of everything on a phone or a tablet (below lg). Large
        # is for a phone read outdoors or at arm's length
        # (docs/MOBILE_APP_PLAN.md, C7).
        STANDARD = 'standard', 'Standard'
        LARGE = 'large', 'Large'

    phone_text_size = models.CharField(
        max_length=10, choices=PhoneTextSize.choices, default=PhoneTextSize.STANDARD,
    )
    # "Remember this device" for two-step sign-in (core.mfa). A device that
    # was remembered before this time is not remembered any more. Set by
    # "sign out everywhere", so a lost phone asks for a code again.
    two_step_remembered_from = models.DateTimeField(null=True, blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile for {self.user}"

    @classmethod
    def get_for(cls, user):
        obj, _ = cls.objects.get_or_create(user=user)
        return obj


# Invoice and InvoiceLineItem have been moved to invoicing.models.
# Re-exported here for backward compatibility with existing imports.
from invoicing.models import Invoice, InvoiceLineItem  # noqa: F401


class OwnerImport(models.Model):
    """One file of owners brought in with the import tool (core/owner_import.py).

    It keeps the ids of the owners it made, so that the batch can be undone
    in its first 14 days. The file itself is not kept.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    file_name = models.CharField(max_length=255, blank=True)
    owner_ids = models.JSONField(default=list)
    undone_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.file_name or "Owners"} ({len(self.owner_ids)})'


class YardmanImport(models.Model):
    """One upload of Yardman files (core/yardman_import.py).

    While it is "checked", ``data`` holds what was read from the files and
    ``corrections`` what the person changed on the check page. At Import
    both are emptied: the files are personal data. ``made`` then keeps
    only the ids of the records the import made, so that the batch can be
    undone in its first 14 days.
    """

    organisation = organisation_key()
    objects = OrgScopedManager()

    class Status(models.TextChoices):
        CHECKED = 'checked', 'Checked'
        IMPORTING = 'importing', 'Importing'   # in the background (core.tasks.run_yardman_import)
        IMPORTED = 'imported', 'Imported'
        UNDONE = 'undone', 'Undone'
        FAILED = 'failed', 'Stopped'           # the background import stopped: nothing was saved

    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.CHECKED)
    files = models.JSONField(default=list)
    data = models.JSONField(default=dict, blank=True)
    corrections = models.JSONField(default=dict, blank=True)
    made = models.JSONField(default=dict, blank=True)
    counts = models.JSONField(default=dict, blank=True)
    imported_at = models.DateTimeField(null=True, blank=True)
    undone_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Yardman import {self.created_at:%d %b %Y} ({self.status})'

    @property
    def file_names(self):
        return ', '.join(f.get('name', '') for f in self.files)
