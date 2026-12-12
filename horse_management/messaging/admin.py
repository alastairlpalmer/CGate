from django.contrib import admin

from .models import Capture, ChatLink


@admin.register(ChatLink)
class ChatLinkAdmin(admin.ModelAdmin):
    list_display = ('user', 'platform', 'display_name', 'linked_at', 'last_used_at')
    list_filter = ('platform',)
    search_fields = ('user__username', 'user__email', 'display_name')
    raw_id_fields = ('user',)
    readonly_fields = ('platform', 'external_id', 'linked_at', 'last_used_at')


@admin.register(Capture)
class CaptureAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'link', 'kind', 'state', 'horse')
    list_filter = ('kind', 'state')
    raw_id_fields = ('link', 'horse', 'photo', 'horse_note', 'note')
    readonly_fields = ('file_ref', 'message_ref', 'created_at', 'saved_at')
