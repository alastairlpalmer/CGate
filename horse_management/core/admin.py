"""
Django admin configuration for core models.
"""

from django.contrib import admin
from django.db.models import Count, Prefetch, Q
from django.utils.html import format_html

from invoicing.models import Invoice, InvoiceLineItem

from .models import (
    BackupRun,
    BusinessSettings,
    FailedTask,
    Horse,
    HorseOwnership,
    HorseIdentifier,
    Location,
    Owner,
    OwnershipShare,
    Placement,
    Stable,
    StableStay,
    Turnout,
    RateType,
    ScheduledRun,
)


@admin.register(ScheduledRun)
class ScheduledRunAdmin(admin.ModelAdmin):
    """Read-only: one row per scheduled task per yard per day (core/jobs.py).
    A row with no yard is a task for the whole platform."""

    list_display = ('task_name', 'organisation', 'run_key', 'status', 'started_at', 'finished_at')
    list_filter = ('status', 'task_name', 'organisation')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(FailedTask)
class FailedTaskAdmin(admin.ModelAdmin):
    """Read-only. Run again and Dismiss are on Settings → Background Tasks."""

    list_display = ('task_name', 'organisation', 'failed_at', 'retries', 'resolution', 'resolved_at')
    list_filter = ('resolution', 'task_name', 'organisation')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(BackupRun)
class BackupRunAdmin(admin.ModelAdmin):
    """Read-only history of the nightly off-site backup.

    The column that matters is the date of the newest successful row. A
    backup job that quietly stopped three weeks ago looks exactly like one
    that is working, until the day you need it.
    """

    list_display = ('started_at', 'status', 'took', 'database_size', 'media_size', 'objects_pruned')
    list_filter = ('status',)
    readonly_fields = (
        'started_at', 'finished_at', 'status', 'database_bytes',
        'media_bytes', 'objects_pruned', 'keys', 'error',
    )

    def has_add_permission(self, request):
        # Rows are written by the backup job, never by hand.
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @staticmethod
    def _size(count):
        if not count:
            return '—'
        for unit in ('B', 'KB', 'MB', 'GB'):
            if count < 1024 or unit == 'GB':
                return f'{count:.0f} {unit}' if unit == 'B' else f'{count:.1f} {unit}'
            count /= 1024
        return f'{count:.1f} GB'

    @admin.display(description='Database')
    def database_size(self, obj):
        return self._size(obj.database_bytes)

    @admin.display(description='Media')
    def media_size(self, obj):
        return self._size(obj.media_bytes)

    @admin.display(description='Took')
    def took(self, obj):
        return obj.duration or '—'


@admin.register(Owner)
class OwnerAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'phone', 'account_code', 'active_horse_count_display', 'created_at']
    search_fields = ['name', 'email', 'invoice_email', 'updates_email', 'phone', 'account_code']
    list_filter = ['created_at', 'preferred_channel']
    readonly_fields = ['created_at', 'updated_at']
    # The owner's sign-in for the owner portal (roadmap phase 2): picked by
    # id, so the page does not load every user.
    raw_id_fields = ['user']

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            _active_horse_count=Count(
                'placements__horse',
                filter=Q(placements__end_date__isnull=True),
                distinct=True,
            )
        )

    def active_horse_count_display(self, obj):
        return obj._active_horse_count
    active_horse_count_display.short_description = 'Active Horses'


class StableInline(admin.TabularInline):
    model = Stable
    extra = 0
    fields = ['position', 'label', 'is_gap', 'in_use', 'note']
    ordering = ['position', 'pk']


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ['name', 'site', 'location_type', 'capacity', 'current_horse_count_display', 'availability_display']
    list_filter = ['site', 'location_type']
    search_fields = ['name', 'site']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [StableInline]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            _current_horse_count=Count(
                'placements__horse',
                filter=Q(placements__end_date__isnull=True),
                distinct=True,
            )
        )

    def current_horse_count_display(self, obj):
        return obj._current_horse_count
    current_horse_count_display.short_description = 'Current Horses'

    def availability_display(self, obj):
        if obj.capacity is not None:
            return obj.capacity - obj._current_horse_count
        return None
    availability_display.short_description = 'Available'


class PlacementInline(admin.TabularInline):
    model = Placement
    extra = 0
    readonly_fields = ['created_at']


class OwnershipShareInline(admin.TabularInline):
    model = OwnershipShare
    extra = 1
    readonly_fields = ['created_at', 'updated_at']


class HorseIdentifierInline(admin.TabularInline):
    model = HorseIdentifier
    extra = 0
    fields = ['kind', 'issuer', 'value', 'url', 'checked']


@admin.register(Horse)
class HorseAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'date_of_birth', 'dob_precision', 'sex', 'color', 'current_owner_display',
        'current_location_display', 'is_active'
    ]
    list_filter = ['sex', 'color', 'is_active', 'has_passport', 'dob_precision']
    search_fields = ['name', 'registered_name', 'passport_number', 'microchip', 'ueln', 'notes', 'sire_name']
    readonly_fields = ['uid', 'created_at', 'updated_at', 'identity_checked_at', 'identity_checked_by']
    raw_id_fields = ['dam']
    inlines = [OwnershipShareInline, HorseIdentifierInline]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.prefetch_related(
            Prefetch(
                'placements',
                queryset=Placement.objects.filter(
                    end_date__isnull=True
                ).select_related('owner', 'location'),
                to_attr='_active_placements',
            )
        )

    def current_owner_display(self, obj):
        owners = obj.current_owners
        if not owners:
            return '-'
        if len(owners) == 1:
            return owners[0][0].name
        # Multiple owners - show names with percentages
        return ', '.join([f"{o.name} ({pct}%)" for o, pct in owners])
    current_owner_display.short_description = 'Owner(s)'

    def current_location_display(self, obj):
        placements = obj._active_placements
        return placements[0].location.name if placements else '-'
    current_location_display.short_description = 'Location'


@admin.register(RateType)
class RateTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'daily_rate', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name']

    def get_readonly_fields(self, request, obj=None):
        # A price change has a date: Settings -> Rates -> Change price.
        return ('daily_rate',) if obj else ()


@admin.register(OwnershipShare)
class OwnershipShareAdmin(admin.ModelAdmin):
    list_display = ['horse', 'owner', 'share_percentage', 'is_primary_contact', 'created_at']
    list_filter = ['is_primary_contact']
    search_fields = ['horse__name', 'owner__name']
    raw_id_fields = ['horse', 'owner']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = [
        'horse', 'owner', 'location', 'rate_type',
        'start_date', 'end_date', 'is_current'
    ]
    list_filter = ['location', 'owner', 'rate_type', 'start_date']
    search_fields = ['horse__name', 'owner__name', 'location__name']
    date_hierarchy = 'start_date'
    raw_id_fields = ['horse', 'owner']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(BusinessSettings)
class BusinessSettingsAdmin(admin.ModelAdmin):
    list_display = ['business_name', 'email', 'phone', 'website', 'vat_registration', 'default_payment_terms']

    def has_add_permission(self, request):
        # Only allow one instance
        return not BusinessSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


class InvoiceLineItemInline(admin.TabularInline):
    model = InvoiceLineItem
    extra = 0
    readonly_fields = ['line_total']


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = [
        'invoice_number', 'owner', 'period_start', 'period_end',
        'total', 'status', 'due_date', 'is_overdue_display'
    ]
    list_filter = ['status', 'created_at', 'due_date']
    search_fields = ['invoice_number', 'owner__name']
    date_hierarchy = 'created_at'
    raw_id_fields = ['owner']
    readonly_fields = ['created_at', 'sent_at', 'paid_at']
    inlines = [InvoiceLineItemInline]

    def has_delete_permission(self, request, obj=None):
        # The same rule as the app (Invoice.deletion_blocker): only a draft
        # that was never issued can go. An issued invoice is cancelled or
        # credited, never deleted; deleting it took its payments with it.
        # No bulk delete, which would skip the per-invoice check.
        if obj is None:
            return False
        return super().has_delete_permission(request, obj) and not obj.deletion_blocker

    def is_overdue_display(self, obj):
        if obj.is_overdue:
            return format_html('<span style="color: red;">Overdue</span>')
        return '-'
    is_overdue_display.short_description = 'Overdue'


@admin.register(InvoiceLineItem)
class InvoiceLineItemAdmin(admin.ModelAdmin):
    list_display = [
        'invoice', 'horse', 'line_type', 'description',
        'quantity', 'unit_price', 'line_total'
    ]
    list_filter = ['line_type']
    search_fields = ['description', 'horse__name', 'invoice__invoice_number']
    raw_id_fields = ['invoice', 'horse', 'placement', 'charge']

    def has_delete_permission(self, request, obj=None):
        if obj is None:
            return False
        return super().has_delete_permission(request, obj) and not obj.invoice.deletion_blocker


@admin.register(HorseOwnership)
class LegacyHorseOwnershipAdmin(admin.ModelAdmin):
    """The legacy dated ownership table, to read only.

    Billing, reminders and every view use OwnershipShare. The table was
    once editable here, and data entered did nothing, which is a trap: so
    no add, change or delete. Its rows can be the only record of who owned
    a horse between which dates (docs/OWNERSHIP_WITH_DATES_PLAN.md).
    """

    list_display = ['horse', 'owner', 'share_percentage', 'effective_from', 'effective_to',
                    'is_billing_contact']
    list_filter = ['is_billing_contact']
    search_fields = ['horse__name', 'owner__name']
    date_hierarchy = 'effective_from'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StableStay)
class StableStayAdmin(admin.ModelAdmin):
    """For looking, and for the rare repair. Day-to-day changes go through
    core.stables.StableService, which keeps a stay in its horse's barn."""
    list_display = ['horse', 'stable', 'start_date', 'end_date', 'closed_with_placement']
    list_filter = ['stable__location']
    search_fields = ['horse__name', 'stable__label']
    autocomplete_fields = ['horse']
    readonly_fields = ['created_at']


@admin.register(Turnout)
class TurnoutAdmin(admin.ModelAdmin):
    """For looking, and for the rare repair. Day-to-day changes go through
    core.turnout.TurnoutService, which also keeps the land-use history."""
    list_display = ['horse', 'location', 'start_date', 'end_date', 'closed_with_placement']
    list_filter = ['location']
    search_fields = ['horse__name', 'location__name']
    autocomplete_fields = ['horse']
    readonly_fields = ['created_at']

