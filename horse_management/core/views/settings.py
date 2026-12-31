"""
Settings, rate types, and health check views.
"""

import logging
from itertools import groupby

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import connection, models
from django.db.models.functions import Coalesce
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from organisations.people import members
from organisations.roles import with_role_name
from django.views.decorators.http import require_POST
from django.utils import timezone

from ..dashboard_widgets import WIDGETS, WIDGETS_BY_KEY, widget_available
from ..permissions import feature_required, has_feature_access
from ..models import DashboardPreference, Location
from core.templatetags.ui_extras import gbp

logger = logging.getLogger(__name__)


def _feed_types():
    """The yard's feed types, in use first, with ``used``: a record has it."""
    from billing.models import FeedOut, FeedStock, FeedType

    FeedType.ensure_defaults()
    return FeedType.objects.annotate(
        used=models.Exists(FeedOut.objects.filter(feed_type=models.OuterRef('pk')))
        | models.Exists(FeedStock.objects.filter(feed_type=models.OuterRef('pk'))),
    ).order_by('-is_active', 'name')


def _location_groups(queryset):
    """Group locations by site with the archive/delete state each row needs.

    Working the counts out here keeps them out of the template and turns
    what would be several queries per row into one.
    """
    from billing.models import FeedOut

    from ..models import Placement

    # Exists, not COUNT(DISTINCT) over two joins: joining stays and feed-outs
    # in one query multiplied the rows (stays x feed-outs per field).
    locations = list(
        queryset.annotate(
            placement_count=Coalesce(models.Subquery(
                Placement.objects.filter(location=models.OuterRef('pk'))
                .values('location').annotate(n=models.Count('pk')).values('n')[:1]
            ), 0),
            has_feed_outs=models.Exists(FeedOut.objects.filter(location=models.OuterRef('pk'))),
            live_horse_count=models.Subquery(
                Placement.objects.filter(location=models.OuterRef('pk'), end_date__isnull=True)
                .values('location').annotate(n=models.Count('horse', distinct=True)).values('n')[:1]
            ),
        )
    )
    for loc in locations:
        loc.can_be_deleted = not (loc.placement_count or loc.has_feed_outs)
        loc.can_be_archived = not loc.is_archived and not loc.live_horse_count

    groups = []
    for site, rows in groupby(locations, key=lambda l: l.site):
        rows = list(rows)
        groups.append({
            'site': site,
            'locations': rows,
            # A site is only deletable when every one of its fields is.
            'can_be_deleted': all(r.can_be_deleted for r in rows),
            'can_be_archived': any(r.can_be_archived for r in rows),
        })
    return groups


def health_check(request):
    """What an uptime monitor calls. No sign-in. 503 when a part is down.

    Checks the database, Redis (the task queue), that a scheduled task
    has finished in the last SCHEDULED_TASK_STALE_HOURS (a beat or worker
    that has stopped), that no scheduled task failed on its latest run,
    and, with BACKUP_ENABLED on, that a backup succeeded in the last
    BACKUP_STALE_HOURS and that this host's pg_dump is not older than the
    database. The response names each part and its state, and nothing
    more: it is public.
    """
    checks = {
        'database': _check_database(),
        'redis': _check_redis(),
        'scheduled_tasks': _check_scheduled_tasks(),
        'backup': _check_backup(),
    }
    healthy = all(state in ('ok', 'skipped', 'none yet', 'disabled') for state in checks.values())
    return JsonResponse(
        {'status': 'ok' if healthy else 'error', 'checks': checks},
        status=200 if healthy else 503,
    )


def web_health_check(request):
    """What Railway calls before a new web deploy goes live: the database only.

    /_health/ also fails when Redis, the worker or beat is down. As the
    deploy health check that blocked every web deploy (with migrate
    already run against the shared database) until those were fixed,
    and left the old web code serving the new schema. Those parts are
    for the uptime monitor to report, not a reason to refuse new code.
    """
    healthy = _check_database() == 'ok'
    return JsonResponse(
        {'status': 'ok' if healthy else 'error'},
        status=200 if healthy else 503,
    )


def _check_database():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        logger.exception('Health check: database')
        return 'error'
    return 'ok'


def _check_redis():
    url = settings.CELERY_BROKER_URL
    if getattr(settings, 'CELERY_TASK_ALWAYS_EAGER', False) or not url.startswith(('redis://', 'rediss://')):
        return 'skipped'
    import redis

    try:
        redis.Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2).ping()
    except redis.RedisError:
        logger.exception('Health check: redis')
        return 'error'
    return 'ok'


def _check_scheduled_tasks():
    from datetime import timedelta

    from django.utils import timezone

    from ..models import ScheduledRun

    if 'django_celery_beat' not in settings.INSTALLED_APPS:
        return 'skipped'  # No worker on this host (Vercel).
    try:
        latest = (ScheduledRun.objects.filter(status=ScheduledRun.Status.SUCCESS)
                  .order_by('-finished_at').values_list('finished_at', flat=True).first())
    except Exception:
        logger.exception('Health check: scheduled tasks')
        return 'error'
    if latest is None:
        return 'none yet'  # A new deploy that has not reached its first run.
    limit = timedelta(hours=settings.SCHEDULED_TASK_STALE_HOURS)
    if timezone.now() - latest > limit:
        return 'stale'
    # One task that fails every day, for one yard, must not hide behind
    # the others that succeed. "Run again" on Background tasks clears it.
    from ..jobs import failed_latest_runs

    if failed_latest_runs().exists():
        return 'failed'
    return 'ok'


def _check_backup():
    """'disabled', 'ok', 'none yet', 'failed' (latest run), 'stale', or
    'pg_dump too old' (it cannot dump this database: the next backup will
    fail, see core.backup.runner.version_problem)."""
    from datetime import timedelta

    from django.utils import timezone

    from ..backup import runner
    from ..models import BackupRun

    if not settings.BACKUP_ENABLED:
        return 'disabled'
    try:
        if runner.version_problem():
            return 'pg_dump too old'
    except Exception:
        logger.exception('Health check: pg_dump version')
    try:
        latest = BackupRun.objects.exclude(status=BackupRun.STATUS_RUNNING).order_by('-started_at').first()
        good = (BackupRun.objects.filter(status=BackupRun.STATUS_SUCCESS)
                .order_by('-finished_at').values_list('finished_at', flat=True).first())
    except Exception:
        logger.exception('Health check: backup')
        return 'error'
    if latest is None:
        return 'none yet'
    if latest.status == BackupRun.STATUS_FAILED:
        return 'failed'
    limit = timedelta(hours=settings.BACKUP_STALE_HOURS)
    return 'ok' if good is not None and timezone.now() - good <= limit else 'stale'


@login_required
def app_settings(request):
    """Unified settings page.

    Every user gets the dashboard-preferences and account cards. The admin
    cards are assembled per feature: business config/rates/locations/
    providers/integrations need Business settings access; the Users & Roles
    card needs Users & Roles access. Templates hide the cards, but the POST
    branch re-checks — hiding isn't enforcement.
    """
    ctx = {'flat_items': _flat_prefs_items(request.user)}

    if has_feature_access(request.user, 'settings', 'full'):
        from billing.models import ServiceItem, ServiceProvider
        from health.models import VaccinationType

        from ..forms import BusinessSettingsForm
        from ..models import BusinessSettings, RateType

        business = BusinessSettings.get_settings()
        if request.method == 'POST' and 'save_business' in request.POST:
            biz_form = BusinessSettingsForm(request.POST, instance=business)
            if biz_form.is_valid():
                biz_form.save()
                messages.success(request, "Business settings saved.")
                return redirect('app_settings')
        else:
            biz_form = BusinessSettingsForm(instance=business)

        from ..reminders import reminder_rows
        ctx.update({
            'reminder_rows': reminder_rows(request.user, business),
            'providers': ServiceProvider.objects.filter(is_active=True).order_by('name'),
            'biz_form': biz_form,
            'rate_types': RateType.objects.all(),
            # Grouped in the order the work happens (Category order), not
            # alphabetically by code.
            'service_items': sorted(
                ServiceItem.objects.yard().select_related('vaccination_type'),
                key=lambda i: (ServiceItem.Category.values.index(i.category), i.sort_order, i.name),
            ),
            'vaccination_types': VaccinationType.objects.all(),
            'feed_types': _feed_types(),
            'location_groups': _location_groups(
                Location.objects.active().order_by('site', 'name')
            ),
            'archived_location_groups': _location_groups(
                Location.objects.archived().order_by('site', 'name')
            ),
        })

    if has_feature_access(request.user, 'xero', 'full'):
        from ..models import BillingBusiness, BusinessSettings
        from xero_integration.models import XeroConnection
        from xero_integration.credits import can_read_payments
        # The main business's Xero account, then each other business's.
        ctx['xero_accounts'] = []
        for business in [None, *BillingBusiness.objects.all()]:
            conn = XeroConnection.for_business(business)
            ctx['xero_accounts'].append({
                'business': business,
                'name': (business or BusinessSettings.get_settings()).business_name,
                'connection': conn,
                'reconnect': conn.is_connected and not can_read_payments(conn),
            })
        if settings.XERO_PAYROLL_ENABLED and len(ctx['xero_accounts']) > 1:
            ctx['xero_payroll_choice'] = XeroConnection.for_payroll().pk

    if has_feature_access(request.user, 'users', 'full'):
        from ..models import Role

        ctx.update({
            # Only the people of this yard (organisations/people.py).
            # With the name of each person's role in this yard.
            'app_users': (
                with_role_name(members())
                .order_by('-is_active', 'first_name', 'username')
            ),
            'roles': Role.objects.annotate(
                member_count=models.Count('memberships')
            ).order_by('-is_system', 'name'),
        })

    from .. import mfa
    ctx['can_view_audit_log'] = mfa.is_administrator(request.user)
    if ctx['can_view_audit_log']:
        from ..models import FailedTask
        from organisations.history import for_current_yard
        ctx['failed_task_count'] = for_current_yard(
            FailedTask.objects.filter(resolved_at__isnull=True)).count()

    # Import from Yardman (core/switching.py): Administrators only.
    from .. import mfa, switching
    ctx['yardman_admin'] = mfa.is_administrator(request.user)
    ctx['yardman_hidden'] = ctx['yardman_admin'] and switching.is_hidden()
    return render(request, 'settings.html', ctx)


@feature_required('settings')
def rate_type_create(request):
    """Create a new rate type."""
    from ..forms import RateTypeForm
    if request.method == 'POST':
        form = RateTypeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Rate type added.")
            return redirect('app_settings')
    else:
        form = RateTypeForm()
    return render(request, 'settings/rate_type_form.html', {'form': form})


@feature_required('settings')
def rate_type_update(request, pk):
    """Edit a rate type, and change its price from a chosen date."""
    from ..forms import RatePriceForm, RateTypeForm
    from ..models import RatePrice, RateType
    rate = get_object_or_404(RateType, pk=pk)
    form = RateTypeForm(instance=rate)
    price_form = RatePriceForm(initial={'effective_from': timezone.localdate()})
    if request.method == 'POST' and 'change_price' in request.POST:
        price_form = RatePriceForm(request.POST)
        if price_form.is_valid():
            day = price_form.cleaned_data['effective_from']
            RatePrice.objects.update_or_create(
                rate_type=rate, effective_from=day,
                defaults={'daily_rate': price_form.cleaned_data['daily_rate']},
            )
            rate.apply_current_price()
            messages.success(
                request,
                f"{rate.name} is {gbp(price_form.cleaned_data['daily_rate'])} per day "
                f"from {day:%d %b %Y}.",
            )
            _warn_if_already_invoiced(request, rate, day)
            return redirect('rate_type_update', pk=rate.pk)
    elif request.method == 'POST' and 'delete_price' in request.POST:
        price = RatePrice.objects.filter(
            pk=request.POST.get('delete_price'), rate_type=rate,
        ).exclude(effective_from=RateType.FIRST_PRICE_DATE).first()
        if price:
            price.delete()
            rate.apply_current_price()
            messages.success(request, f"Price change from {price.effective_from:%d %b %Y} removed.")
            _warn_if_already_invoiced(request, rate, price.effective_from)
        return redirect('rate_type_update', pk=rate.pk)
    elif request.method == 'POST':
        form = RateTypeForm(request.POST, instance=rate)
        if form.is_valid():
            form.save()
            messages.success(request, "Rate type updated.")
            return redirect('app_settings')
    return render(request, 'settings/rate_type_form.html', {
        'form': form, 'object': rate, 'price_form': price_form,
        'prices': rate.prices.order_by('-effective_from'),
        'first_price_date': RateType.FIRST_PRICE_DATE,
        'today': timezone.localdate(),
    })


def _warn_if_already_invoiced(request, rate, day):
    """Issued invoices keep their prices: say so when the change is inside them."""
    from invoicing.models import Invoice, InvoiceLineItem

    issued = InvoiceLineItem.objects.filter(
        line_type=InvoiceLineItem.LineType.LIVERY,
        placement__rate_type=rate,
        invoice__period_end__gte=day,
    ).exclude(invoice__status=Invoice.Status.CANCELLED).values('invoice').distinct().count()
    if issued:
        messages.warning(
            request,
            f"{issued} invoice{'s' if issued != 1 else ''} already cover days from "
            f"{day:%d %b %Y} and keep the price they were made with. To bill the "
            "difference, add a charge, or cancel and remake a draft.",
        )


@feature_required('settings')
def service_item_create(request):
    """Add a priced service to the directory."""
    from billing.forms import ServiceItemForm
    if request.method == 'POST':
        form = ServiceItemForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Service added.")
            return redirect(f"{reverse('app_settings')}#services")
    else:
        form = ServiceItemForm()
    return render(request, 'settings/service_item_form.html', {'form': form})


@feature_required('settings')
def service_item_update(request, pk):
    """Edit a priced service (change the price, retire it, and so on)."""
    from billing.forms import ServiceItemForm
    from billing.models import ServiceItem
    item = get_object_or_404(ServiceItem, pk=pk)
    if request.method == 'POST':
        form = ServiceItemForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, "Service updated.")
            return redirect(f"{reverse('app_settings')}#services")
    else:
        form = ServiceItemForm(instance=item)
    return render(request, 'settings/service_item_form.html', {'form': form, 'object': item})


# ──────────────────────────────────────────────────────────────────────────
# Per-user dashboard preferences
# ──────────────────────────────────────────────────────────────────────────


def _flat_prefs_items(user):
    """Ordered list of {key, name, visible} for the widgets this user can see.

    Order follows each widget's stored ``order`` (default = registry order).
    Widgets for feature areas the user's role hides are omitted — there's no
    point toggling a widget that can never render.
    """
    from ..permissions import access_map
    levels = access_map(user)
    pref = DashboardPreference.get_for(user)
    layout = pref.resolved_layout()
    items = []
    for w in WIDGETS:
        if levels[w['feature']] == 'hidden' or not widget_available(w):
            continue
        meta = layout.get(w['key']) or {}
        items.append({
            'key': w['key'],
            'name': w['name'],
            'visible': bool(meta.get('visible', True)),
            'order': int(meta.get('order', 0)),
        })
    items.sort(key=lambda x: x['order'])
    return items


@login_required
@require_POST
def dashboard_toggle(request):
    """Toggle a single widget's visibility for the current user."""
    key = request.POST.get('key', '').strip()
    visible_raw = request.POST.get('visible', '').strip().lower()

    if key not in WIDGETS_BY_KEY:
        return HttpResponseBadRequest("unknown widget")
    if visible_raw not in ('true', 'false', '1', '0', 'on', 'off'):
        return HttpResponseBadRequest("invalid 'visible' value")
    visible = visible_raw in ('true', '1', 'on')

    pref = DashboardPreference.get_for(request.user)
    layout = pref.resolved_layout()
    layout[key]['visible'] = visible
    pref.layout = layout
    pref.save(update_fields=['layout', 'updated_at'])
    return HttpResponse(status=204)


@feature_required('settings')
@require_POST
def reminder_toggle(request):
    """Switch one kind of dashboard reminder on or off for the whole yard."""
    from ..reminders import REMINDER_KEYS, set_reminder

    key = request.POST.get('key', '').strip()
    on_raw = request.POST.get('on', '').strip().lower()
    if key not in REMINDER_KEYS:
        return HttpResponseBadRequest("unknown reminder")
    if on_raw not in ('true', 'false', '1', '0', 'on', 'off'):
        return HttpResponseBadRequest("invalid 'on' value")
    set_reminder(key, on_raw in ('true', '1', 'on'))
    return HttpResponse(status=204)
