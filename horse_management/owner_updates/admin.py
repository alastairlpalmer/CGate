from django.contrib import admin

from .models import OwnerLink, OwnerUpdate, RaceEntry


@admin.register(OwnerUpdate)
class OwnerUpdateAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'kind', 'status', 'period_end', 'sent_at')
    list_filter = ('kind', 'status')
    search_fields = ('horse__name', 'owner__name')
    raw_id_fields = ('horse', 'owner', 'race_entry', 'photos')
    readonly_fields = ('sent_to', 'created_at', 'updated_at')


@admin.register(OwnerLink)
class OwnerLinkAdmin(admin.ModelAdmin):
    list_display = ('owner', 'horse', 'created_at', 'expires_at', 'revoked_at', 'last_opened_at')
    search_fields = ('owner__name', 'horse__name')
    raw_id_fields = ('owner', 'horse')
    # The key is the pass to the page: never on a screen.
    exclude = ('key',)


@admin.register(RaceEntry)
class RaceEntryAdmin(admin.ModelAdmin):
    list_display = ('horse', 'race_date', 'course', 'status', 'position')
    list_filter = ('status',)
    search_fields = ('horse__name', 'course')
    raw_id_fields = ('horse',)
