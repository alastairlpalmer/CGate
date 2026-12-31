"""
URL configuration for horse_management project.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from core.views import account as account_views
from core.views import profile as profile_views
from core.views import help as help_views
from notifications import centre_views
from notifications import push_views
from core.views import audit_log as audit_log_views
from core.views import apple as apple_views
from core.views import google as google_views
from core.views import database_check as database_check_views
from core.views import background_tasks as background_tasks_views
from core.views import well_known as well_known_views
from core.templatetags.cache_bust import static_v
from core.views import legal as legal_views
from core.views import app_shell as app_shell_views
from core.views import recently_deleted as recently_deleted_views
from notifications import views as notification_views
from invoicing.business_views import business_add, business_edit, business_remove
from core.views import (
    app_settings,
    posthog_proxy,
    dashboard_toggle,
    reminder_toggle,
    health_check,
    web_health_check,
    rate_type_create,
    rate_type_update,
    service_item_create,
    service_item_update,
    role_create,
    role_delete,
    role_update,
    user_create,
    user_update,
)

# A visitor who is not signed in gets the "not found" page in the
# public site's style (marketing.views.not_found).
handler404 = 'marketing.views.not_found'

urlpatterns = [
    path('_health/', health_check, name='health_check'),
    path('_health/web/', web_health_check, name='web_health_check'),
    # A browser asks for /favicon.ico when a page names no icon (a PDF, an
    # old bookmark). Send it to the EquiTab icon, with the deploy's version
    # so a copy cached for a year is not used.
    path('favicon.ico', RedirectView.as_view(url=static_v('icons/favicon-32.png'), permanent=False)),
    path('.well-known/security.txt', well_known_views.security_txt, name='security_txt'),
    path('.well-known/apple-app-site-association', well_known_views.apple_app_site_association,
         name='apple_app_site_association'),
    path('privacy/', legal_views.privacy_policy, name='privacy_policy'),
    # The installed app: its service worker and its page for no signal.
    path('sw.js', app_shell_views.service_worker, name='service_worker'),
    path('offline/', app_shell_views.offline, name='offline'),
    # Same-origin PostHog proxy, so ad blockers cannot see the tracker.
    # Path must match POSTHOG_PROXY_PATH in settings.
    path('ingest/', posthog_proxy, name='posthog_proxy_root'),
    path('ingest/<path:upstream_path>', posthog_proxy, name='posthog_proxy'),
    path('settings/', app_settings, name='app_settings'),
    path('settings/businesses/add/', business_add, name='business_add'),
    path('settings/businesses/<int:pk>/edit/', business_edit, name='business_edit'),
    path('settings/businesses/<int:pk>/remove/', business_remove, name='business_remove'),
    path('settings/rates/add/', rate_type_create, name='rate_type_create'),
    path('settings/rates/<int:pk>/edit/', rate_type_update, name='rate_type_update'),
    path('settings/services/add/', service_item_create, name='service_item_create'),
    path('settings/services/<int:pk>/edit/', service_item_update, name='service_item_update'),
    path('settings/users/add/', user_create, name='user_create'),
    path('settings/users/<int:pk>/edit/', user_update, name='user_update'),
    path('settings/roles/add/', role_create, name='role_create'),
    path('settings/roles/<int:pk>/edit/', role_update, name='role_update'),
    path('settings/roles/<int:pk>/delete/', role_delete, name='role_delete'),
    path('settings/dashboard/toggle/', dashboard_toggle, name='dashboard_toggle'),
    path('settings/reminders/toggle/', reminder_toggle, name='reminder_toggle'),
    path('settings/audit/', audit_log_views.audit_log, name='audit_log'),
    path('settings/database-check/', database_check_views.database_check, name='database_check'),
    path('settings/tasks/', background_tasks_views.background_tasks, name='background_tasks'),
    path('settings/tasks/<int:pk>/resolve/', background_tasks_views.failed_task_resolve, name='failed_task_resolve'),
    path('settings/deleted/', recently_deleted_views.recently_deleted, name='recently_deleted'),
    # Public: the unsubscribe link in reminder emails, and the email
    # provider's bounce and complaint webhooks (notifications/views.py).
    # The help centre (core/views/help.py, core/help.py).
    path('help/', help_views.help_index, name='help_index'),
    path('help/<slug:slug>/', help_views.help_article, name='help_article'),
    # The notification centre (notifications/centre_views.py).
    path('notifications/panel/', centre_views.panel, name='notification_panel'),
    path('notifications/badge/', centre_views.badge, name='notification_badge'),
    path('notifications/read/', centre_views.read, name='notification_read'),
    path('notifications/<int:pk>/open/', centre_views.open_notification, name='notification_open'),
    path('notifications/dismiss/', centre_views.dismiss, name='notification_dismiss'),
    path('notifications/restore/', centre_views.restore, name='notification_restore'),
    # Notifications to a phone (notifications/push_views.py).
    path('notifications/push/subscribe/', push_views.subscribe, name='push_subscribe'),
    path('notifications/push/state/', push_views.state, name='push_state'),
    path('notifications/push/unsubscribe/', push_views.unsubscribe, name='push_unsubscribe'),
    path('notifications/push/test/', push_views.test, name='push_test'),
    path('notifications/push/app/subscribe/', push_views.app_subscribe, name='push_app_subscribe'),
    path('notifications/push/app/state/', push_views.app_state, name='push_app_state'),
    path('notifications/push/app/test/', push_views.app_test, name='push_app_test'),
    path('email/unsubscribe/<str:token>/', notification_views.unsubscribe, name='email_unsubscribe'),
    path('email/events/postmark/<str:token>/', notification_views.postmark_events, name='email_events_postmark'),
    path('email/events/resend/', notification_views.resend_events, name='email_events_resend'),
    path(settings.ADMIN_URL, admin.site.urls),
    # Ahead of django.contrib.auth.urls, so these replace the stock views of
    # the same names (core/views/account.py says why).
    path('accounts/password_change/', account_views.AuditedPasswordChangeView.as_view(), name='password_change'),
    path('accounts/password_reset/', account_views.RateLimitedPasswordResetView.as_view(), name='password_reset'),
    path('accounts/reset/<uidb64>/<token>/', account_views.UnlockingPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('accounts/invite/<uidb64>/<token>/', account_views.InviteConfirmView.as_view(), name='invite_confirm'),
    path('accounts/security/', account_views.account_security, name='account_security'),
    path('accounts/profile/', profile_views.profile, name='profile'),
    path('accounts/security/sign-out-others/', account_views.sign_out_other_devices, name='sign_out_other_devices'),
    path('accounts/delete/', account_views.account_delete, name='account_delete'),
    path('accounts/deleted/', account_views.account_deleted, name='account_deleted'),
    path('accounts/two-step/', account_views.mfa_verify, name='mfa_verify'),
    path('accounts/two-step/setup/', account_views.mfa_setup, name='mfa_setup'),
    path('accounts/confirm/', account_views.reauth, name='reauth'),
    path('accounts/two-step/recovery-codes/', account_views.mfa_new_recovery_codes, name='mfa_new_recovery_codes'),
    path('accounts/two-step/off/', account_views.mfa_disable, name='mfa_disable'),
    # Sign in with Google. 404 unless GOOGLE_OAUTH_CLIENT_ID is set.
    path('accounts/google/start/', google_views.google_start, name='google_start'),
    path('accounts/google/callback/', google_views.google_callback, name='google_callback'),
    path('accounts/google/disconnect/', google_views.google_disconnect, name='google_disconnect'),
    path('accounts/google/app/start/', google_views.google_app_start, name='google_app_start'),
    path('accounts/google/app/finish/', google_views.google_app_finish, name='google_app_finish'),
    path('accounts/apple/start/', apple_views.apple_start, name='apple_start'),
    path('accounts/apple/callback/', apple_views.apple_callback, name='apple_callback'),
    path('accounts/apple/disconnect/', apple_views.apple_disconnect, name='apple_disconnect'),
    path('accounts/apple/app/start/', apple_views.apple_app_start, name='apple_app_start'),
    path('accounts/apple/app/finish/', apple_views.apple_app_finish, name='apple_app_finish'),
    # Photos and notes from Telegram (docs/MESSAGING_CAPTURE_PLAN.md).
    path('', include('messaging.urls')),
    path('', include('organisations.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', include('core.urls')),
    path('', include('marketing.urls')),
    path('invoicing/', include('invoicing.urls')),
    path('health/', include('health.urls')),
    # The farrier's own page (docs/FARRIER_PAGE_PLAN.md). The prefix must
    # match ProviderPortalMiddleware.PORTAL_PREFIX.
    path('farrier/', include('health.farrier_urls')),
    path('billing/', include('billing.urls')),
    # C-vet (docs/C_VET_PLAN.md). The prefix is the service worker's scope.
    path('c-vet/', include('cvet.urls')),
    path('training/', include('training.urls')),
    # Racing (docs/DOOR_TAGS_PLAN.md). Every URL is 404 while racing is off for the yard.
    path('racing/', include('racing.urls')),
    path('staff/', include('staff.urls')),
    path('pedigree/', include('pedigree.urls')),
    path('xero/', include('xero_integration.urls')),
    # Owner updates (docs/OWNER_UPDATES.md): /updates/ for the yard, /o/<key>/
    # for an owner from a link. Every URL is 404 while OWNER_UPDATES_ENABLED is off.
    path('', include('owner_updates.urls')),
    # Online payments (docs/payments/PAYMENT_PORTAL_PLAN.md): /payments/ for
    # the yard and the webhook, /pay/<key>/ for a payer from a link. Every
    # URL is 404 while PAYMENTS_ENABLED is off.
    path('', include('payments.urls')),
]

# Serve uploaded media through Django in production when SERVE_MEDIA=True
# (e.g. Railway volume). WhiteNoise only covers static files, and the
# static() helper below is a no-op unless DEBUG, so wire the view directly.
if getattr(settings, 'SERVE_MEDIA', False) and not settings.DEBUG:
    from django.contrib.auth.decorators import login_required
    from django.core.exceptions import PermissionDenied
    from django.urls import re_path
    from django.views.static import serve as media_serve

    from core.permissions import LEVEL_VIEW, has_feature_access, is_provider_only

    # Login alone isn't authorization: passports, insurance documents and
    # supplier receipts live at guessable /media/ paths, and a role built
    # to hide Finance/Horses must not be able to fetch them directly.
    MEDIA_FEATURE_BY_PREFIX = (
        ('documents/', 'horses'),
        ('horses/', 'horses'),
        ('horse_photos/', 'horses'),
        ('receipts/yard/', 'costs'),
        ('receipts/', 'charges'),
        ('business/', None),  # logo — any signed-in user (renders app-wide)
        # Staff profile photos show beside names across the app. Without
        # this they fell to "unknown prefix", superusers only, and every
        # other login saw a broken image (pre-launch review).
        ('people/', None),
        # An owner's picture or logo (docs/OWNER_PICTURES.md): it shows
        # beside the owner's name, also in the invoice list's pane.
        ('owners/', 'owners'),
    )

    PRACTICE_MEDIA_PREFIX = 'cvet/'

    def _document_feature(path):
        """Owner documents follow Owners access; horse documents, Horses."""
        from core.models import Document

        document = Document.all_objects.filter(file=path).only('horse_id', 'owner_id').first()
        if document is not None and document.horse_id is None and document.owner_id:
            return 'owners'
        return 'horses'

    @login_required
    def _gated_media_serve(request, path, document_root=None):
        import posixpath

        from django.http import Http404

        # Check the path that will be served, not the raw one: serve()
        # normalises it, so "business/../documents/x" passed the check for
        # business/ (any signed-in user) and then served a passport.
        normalised = posixpath.normpath(path)
        if (
            normalised != path
            or '\\' in path
            or normalised.startswith(('/', '..'))
            or '/../' in f'/{normalised}/'
        ):
            raise Http404
        # A practice's clinical photos and recordings (C-vet). No yard
        # login reads them here, a superuser included: only the practice
        # does, through C-vet's own file address (docs/C_VET_PLAN.md).
        if normalised.startswith(PRACTICE_MEDIA_PREFIX):
            raise Http404
        # A yard's file (org/<id>/..., organisations/files.py): only its own
        # yard reads it, a superuser included. The rest of the path then
        # follows the rules below. A file from before the yard folders has
        # no org/ part.
        from organisations.context import current_organisation_id
        from organisations.files import split_yard_path

        if normalised.startswith('org/'):
            yard, rest = split_yard_path(normalised)
            if yard is None or yard != current_organisation_id():
                raise Http404
        else:
            rest = normalised
        for prefix, feature in MEDIA_FEATURE_BY_PREFIX:
            if rest.startswith(prefix):
                if prefix == 'documents/':
                    feature = _document_feature(path)
                # A farrier's login may load horse profile photos (the
                # farrier page shows them) and nothing else here.
                if prefix == 'horses/' and is_provider_only(request.user):
                    break
                if prefix == 'owners/' and has_feature_access(request.user, 'invoices', LEVEL_VIEW):
                    break
                if feature and not has_feature_access(
                    request.user, feature, LEVEL_VIEW
                ):
                    raise PermissionDenied
                break
        else:
            # Unknown prefix: superusers only, fail closed.
            if not request.user.is_superuser:
                raise PermissionDenied
        response = media_serve(request, path, document_root=document_root)
        # Open PDFs and photos in the browser; download everything else,
        # so an uploaded file is never rendered as a page of this site.
        from core.uploads import content_disposition
        response['Content-Disposition'] = content_disposition(path)
        response['X-Content-Type-Options'] = 'nosniff'
        return response

    urlpatterns += [
        re_path(
            r'^media/(?P<path>.*)$',
            _gated_media_serve,
            {'document_root': settings.MEDIA_ROOT},
        ),
    ]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

    # Debug toolbar (skipped when it isn't installed, e.g. QA runs)
    if 'debug_toolbar' in settings.INSTALLED_APPS:
        import debug_toolbar
        urlpatterns = [
            path('__debug__/', include(debug_toolbar.urls)),
        ] + urlpatterns
