from django.contrib import admin

from .models import Membership, Organisation


@admin.register(Organisation)
class OrganisationAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'status', 'plan', 'created_at')
    list_filter = ('status',)
    search_fields = ('name', 'slug')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    """Read only: a role is given in Settings, Users (organisations/roles.py)."""

    list_display = ('user', 'organisation', 'role', 'created_at')
    list_filter = ('organisation',)
    list_select_related = ('user', 'organisation', 'role')
    search_fields = ('user__username', 'user__email', 'organisation__name')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
