"""Online payments in the Django admin: for support, read only. The yard
changes its own settings on its Online payments page."""

from django.contrib import admin

from .models import CheckoutAttempt, PaymentAccount, PaymentLink, WebhookEvent


class ReadOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PaymentAccount)
class PaymentAccountAdmin(ReadOnly):
    list_display = ('organisation', 'provider', 'account_id', 'state', 'checked_at')
    list_filter = ('provider', 'state')


@admin.register(PaymentLink)
class PaymentLinkAdmin(ReadOnly):
    list_display = ('invoice', 'created_at', 'expires_at', 'revoked_at', 'last_opened_at')
    exclude = ('key',)


@admin.register(CheckoutAttempt)
class CheckoutAttemptAdmin(ReadOnly):
    list_display = ('invoice', 'amount_pence', 'state', 'session_id', 'created_at')
    list_filter = ('state', 'provider')


@admin.register(WebhookEvent)
class WebhookEventAdmin(ReadOnly):
    list_display = ('event_type', 'event_id', 'account_id', 'received_at', 'processed_at', 'error')
    list_filter = ('provider', 'event_type')
    search_fields = ('event_id', 'account_id')
