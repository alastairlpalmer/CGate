"""
Views for health app.
"""

from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required

from core.dashboard import attention
from core.permissions import (
    LEVEL_FULL,
    LEVEL_VIEW,
    FeatureAccessMixin,
    SettingsReturnMixin,
    feature_required,
    has_feature_access,
)
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Case, F, IntegerField, Q, Value, When
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.html import format_html
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.dateformat import format as date_format
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from billing import charge_requests
from billing.forms import BulkChargeForm
from billing.models import ExtraCharge
from core.models import Horse, Placement
from core.views._popup import PopupFormMixin, is_popup_request, popup_saved_response
from core.views._undo import group_move_undo_url, undo_tag

from .forms import (
    hide_cost,
    BreedingRecordForm,
    CoveringForm,
    FoalDetailsForm,
    FoalNoteForm,
    FoalingForm,
    ScanResultForm,
    WeaningForm,
    BulkActualDepartureForm,
    BulkExpectedDepartureForm,
    BulkFarrierVisitForm,
    BulkMedicalConditionForm,
    BulkMoveForm,
    BulkRestoreForm,
    BulkVaccinationForm,
    BulkVetVisitForm,
    BulkWormEggCountForm,
    BulkWormingTreatmentForm,
    FarrierVisitForm,
    MeasurementForm,
    MedicalConditionForm,
    VaccinationForm,
    VaccinationTypeForm,
    VetVisitForm,
    WormEggCountForm,
    WormingTreatmentForm,
)
from .models import (
    BreedingRecord,
    Covering,
    FoalNote,
    PregnancyScan,
    FarrierVisit,
    HorseMeasurement,
    MedicalCondition,
    Vaccination,
    VaccinationType,
    FARRIER_GROUP,
    VACCINATION_GROUP,
    VetVisit,
    WormEggCount,
    WormingTreatment,
    annotate_superseded,
    current_farrier_visits,
    current_vaccinations,
)
from .visit_photos import (
    attach_photos,
    photos_of,
    tell as tell_photos,
    when_the_visit_changed as photos_when_the_visit_changed,
    with_photos,
)
from .visit_vaccinations import name_with_due
from core.templatetags.ui_extras import gbp


# ─── Health Dashboard ────────────────────────────────────────────────

HEALTH_TABS = [
    ('overview', 'Overview'),
    ('vaccinations', 'Vaccinations'),
    ('worming', 'Worming'),
    ('egg_counts', 'Egg Counts'),
    ('conditions', 'Conditions'),
    ('vet_visits', 'Vet Visits'),
]

# The health records are on three pages, each with its own tabs (the
# sidebar puts Vet and Conditions under Health). Health is the overview.
# Worming and egg counts are one tab of Conditions, with a switch between
# the two lists (health/partials/_worming_switch.html).
HEALTH_HUBS = {
    'health': {
        'url': 'health_dashboard', 'title': 'Health',
        'subtitle': 'Overview of health records across all horses',
        'tabs': [('overview', 'Overview')],
    },
    'vet': {
        'url': 'vet_hub', 'title': 'Vet',
        'subtitle': 'Vet visits and vaccinations for all horses',
        'tabs': [('vet_visits', 'Vet Visits'), ('vaccinations', 'Vaccinations')],
    },
    'conditions': {
        'url': 'conditions_hub', 'title': 'Conditions',
        'subtitle': 'Conditions, worming and egg counts for all horses',
        'tabs': [('conditions', 'Conditions'), ('worming', 'Worming and egg counts')],
    },
}
TAB_HUB = {
    'overview': 'health',
    'vet_visits': 'vet', 'vaccinations': 'vet',
    'conditions': 'conditions', 'worming': 'conditions', 'egg_counts': 'conditions',
}
# The tab of the tab bar that a tab sits under.
TOP_TAB = {'egg_counts': 'worming'}


def health_tab_url(tab):
    """'worming' -> '/health/conditions-and-worming/?type=worming'."""
    hub = HEALTH_HUBS[TAB_HUB.get(tab, 'health')]
    url = reverse(hub['url'])
    return url if tab == 'overview' else f'{url}?type={tab}'


# The Health overview: the vet work comes first.
# Egg counts are routine tracking, so they are one line under the
# conditions, not a headline. Farrier work has its own page, so it is one
# figure that opens that page.
OVERVIEW_LIST_DAYS = 30
OVERVIEW_DUE_DAYS = 14
VET_TIMELINE_ROWS = 30
OVERVIEW_CONDITIONS = 10


def _overview_context(user, today):
    from core.dashboard import activity
    from core.views.dashboard import _fold_activity

    # Overdue / Due in 30 days come from the dashboard's collectors, so the
    # two pages can never disagree about what is overdue.
    # One collect for every kind on the page (one read of the placements).
    items = attention.collect(
        user, today=today, horizon_days=OVERVIEW_LIST_DAYS,
        kinds=attention.HEALTH_LIST_KINDS | {'farrier', 'worming', 'egg_count'},
    )
    action_required, coming_up = attention.health_lists(user, today=today, items=items)
    # Farrier and worming: 14 days ahead, as on the Farrier page. A high egg
    # count has no due date: it is due now.
    soon = today + timedelta(days=OVERVIEW_DUE_DAYS)
    routine = [item for item in items if item.due_date is None or item.due_date <= soon]
    farrier = [item for item in routine if item.kind == 'farrier']
    worming = [item for item in routine if item.kind in ('worming', 'egg_count')]
    # A yard has few open conditions: one read gives the figure and the list.
    conditions = list(MedicalCondition.objects.select_related('horse').filter(
        horse__is_active=True, status='active',
    ).order_by('-created_at'))
    condition_rows = [c.horse_id for c in conditions]
    vet_days = activity.recent(
        user, today=today, limit=VET_TIMELINE_ROWS, max_rows=VET_TIMELINE_ROWS,
        sources={'health'}, kinds={'vet', 'vaccination'},
    )
    figures = _overview_figures(action_required, coming_up, farrier, condition_rows)
    return {
        'action_required': action_required,
        # The same entries, under one heading for each job.
        'action_groups': attention.group_health_entries(
            action_required, can_record=has_feature_access(user, 'health', LEVEL_FULL),
        ),
        'coming_up': coming_up,
        'active_conditions': conditions[:OVERVIEW_CONDITIONS],
        'worming_horses': len({item.horse.pk for item in worming}),
        'worming_after_count': len({item.horse.pk for item in worming if item.kind == 'egg_count'}),
        'metrics': figures,
        'metrics_quiet': not any(m['tone'] for m in figures),
        'visible': {'metrics'},
        # The Vet timeline (partials/dashboard/activity.html).
        'vet_link': {'url': reverse('vet_hub'), 'label': 'Vet'},
        'days': vet_days,
        'groups': activity.groups(vet_days),
        'folded_count': _fold_activity(vet_days),
    }


def _plural(count, word):
    return f'{count} {word}{"" if count == 1 else "s"}'


def _overview_figures(action_required, coming_up, farrier, condition_rows):
    """The figures across the top of the Health overview, in the shape of
    core.dashboard.metrics (partials/dashboard/metrics.html)."""
    vet_url = reverse('vet_hub')
    overdue_vax = sum(1 for e in action_required if e['type'] == 'Vaccination')
    overdue_vet = len(action_required) - overdue_vax
    # Each number once (UX plan D2): the line under a figure splits it, and
    # does not say the figure again.
    if overdue_vax and overdue_vet:
        overdue_meta = f"{_plural(overdue_vax, 'vaccination')}, {overdue_vet} vet"
    elif overdue_vet:
        overdue_meta = 'Vet follow-ups'
    elif overdue_vax:
        overdue_meta = 'Vaccinations'
    else:
        overdue_meta = 'Vaccinations and vet'
    farrier_overdue = sum(1 for item in farrier if item.severity == 'overdue')
    horses = len(set(condition_rows))
    return [
        {
            'key': 'overdue', 'label': 'Overdue', 'value': len(action_required),
            'meta': overdue_meta,
            'url': '#overdue' if action_required else vet_url,
            'tone': 'alert' if action_required else '',
        },
        {
            'key': 'due_soon', 'label': 'Due in 30 days', 'value': len(coming_up),
            'meta': 'Vaccinations and vet',
            'url': '#coming-up' if coming_up else vet_url, 'tone': '',
        },
        {
            'key': 'farrier', 'label': 'Farrier due', 'value': len(farrier),
            'meta': (f'{farrier_overdue} overdue' if farrier_overdue
                     else f'In the next {OVERVIEW_DUE_DAYS} days'),
            'url': reverse('farrier_list'), 'tone': 'alert' if farrier_overdue else '',
        },
        {
            'key': 'conditions', 'label': 'Active conditions', 'value': len(condition_rows),
            'meta': (f'On {_plural(horses, "horse")}' if horses != len(condition_rows)
                     else ('Not resolved' if horses else 'None open')),
            'url': reverse('conditions_hub'), 'tone': '',
        },
    ]


def farrier_records_context(request, today):
    """The farrier records table (any farrier, staff-entered or from the
    farrier page) with its Status and Horse filters, 50 a page."""
    context = {}
    queryset = FarrierVisit.objects.select_related(
        'horse', 'service_provider'
    ).filter(horse__is_active=True)
    status = request.GET.get('status')
    if status == 'due':
        queryset = current_farrier_visits(queryset).filter(
            next_due_date__lte=today + timedelta(days=14),
            next_due_date__gte=today,
        )
    elif status == 'overdue':
        queryset = current_farrier_visits(queryset).filter(
            next_due_date__lt=today,
        )
    else:
        # Every record, each marked when a newer one replaced it: a
        # replaced record's past due date is not \"Overdue\".
        queryset = annotate_superseded(queryset, **FARRIER_GROUP)
    horse = request.GET.get('horse')
    if horse and horse.isdigit():
        queryset = queryset.filter(horse_id=horse)
    paginator = Paginator(queryset.order_by('-date'), 50)
    page_obj = paginator.get_page(request.GET.get('page'))
    context['visits'] = page_obj
    context['page_obj'] = page_obj
    context['is_paginated'] = page_obj.has_other_pages()
    context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')
    return context


@feature_required('health', LEVEL_VIEW)
def vet_hub(request):
    return _health_hub(request, 'vet')


@feature_required('health', LEVEL_VIEW)
def conditions_hub(request):
    return _health_hub(request, 'conditions')


@feature_required('health', LEVEL_VIEW)
def health_dashboard(request):
    return _health_hub(request, 'health')


def _health_hub(request, hub):
    tab = request.GET.get('type') or HEALTH_HUBS[hub]['tabs'][0][0]
    if tab == 'farrier':
        # Farrier records moved to the Farrier page (one place for all
        # farrier work). Old links, bookmarks and the dashboard's "due"
        # rows keep their filters.
        query = request.GET.copy()
        query.pop('type', None)
        url = reverse('farrier_list')
        return redirect(f'{url}?{query.urlencode()}' if query else url)
    if tab not in TAB_HUB:
        # The tab name is interpolated into a partial template path below;
        # an unknown value was a TemplateDoesNotExist 500 (or a
        # SuspiciousFileOperation for '../'), not an empty page.
        tab = HEALTH_HUBS[hub]['tabs'][0][0]
    today = timezone.localdate()
    is_htmx = request.headers.get('HX-Request') == 'true'
    htmx_target = request.headers.get('HX-Target', '')
    partial = is_htmx and htmx_target == 'health-table-area'

    # A tab of another page (an old link such as /health/?type=vaccinations)
    # opens that page, with its filters. A tab swap gets its tab here.
    if TAB_HUB[tab] != hub and not partial:
        return redirect(f'{reverse(HEALTH_HUBS[TAB_HUB[tab]]["url"])}?{request.GET.urlencode()}')
    hub = TAB_HUB[tab]
    page = HEALTH_HUBS[hub]
    hub_url = reverse(page['url'])

    context = {
        'tabs': page['tabs'],
        'active_tab': tab,
        'active_top': TOP_TAB.get(tab, tab),
        'page_title': page['title'],
        'page_subtitle': page['subtitle'],
        'hub_url': hub_url,
        'pagination_url': hub_url,
        'worming_lists': (('worming', 'Worming'), ('egg_counts', 'Egg counts')),
        'today': today,
    }

    if tab == 'overview':
        context.update(_overview_context(request.user, today))

    elif tab == 'vaccinations':
        queryset = Vaccination.objects.select_related(
            'horse', 'vaccination_type'
        ).filter(horse__is_active=True)
        status = request.GET.get('status')
        if status == 'due':
            queryset = current_vaccinations(queryset).filter(
                next_due_date__lte=today + timedelta(days=30),
                next_due_date__gte=today,
            )
        elif status == 'overdue':
            queryset = current_vaccinations(queryset).filter(
                next_due_date__lt=today,
            )
        else:
            # Every record, each marked when a newer one replaced it: a
            # replaced record's past due date is not \"Overdue\".
            queryset = annotate_superseded(queryset, **VACCINATION_GROUP)
        horse = request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        paginator = Paginator(queryset.order_by('is_superseded', 'next_due_date'), 50)
        page_obj = paginator.get_page(request.GET.get('page'))
        context['vaccinations'] = page_obj
        context['page_obj'] = page_obj
        context['is_paginated'] = page_obj.has_other_pages()
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')

    elif tab == 'worming':
        queryset = WormingTreatment.objects.select_related('horse', 'egg_count').filter(
            horse__is_active=True
        )
        horse = request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        paginator = Paginator(queryset.order_by('-date'), 50)
        page_obj = paginator.get_page(request.GET.get('page'))
        context['treatments'] = page_obj
        context['page_obj'] = page_obj
        context['is_paginated'] = page_obj.has_other_pages()
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')

    elif tab == 'egg_counts':
        queryset = WormEggCount.objects.select_related('horse').prefetch_related('treatments').filter(
            horse__is_active=True
        )
        horse = request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        paginator = Paginator(queryset.order_by('-date'), 50)
        page_obj = paginator.get_page(request.GET.get('page'))
        context['egg_counts'] = page_obj
        context['page_obj'] = page_obj
        context['is_paginated'] = page_obj.has_other_pages()
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')

    elif tab == 'conditions':
        queryset = MedicalCondition.objects.select_related('horse').filter(
            horse__is_active=True
        )
        horse = request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        status = request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        paginator = Paginator(queryset.order_by('-created_at'), 50)
        page_obj = paginator.get_page(request.GET.get('page'))
        context['conditions'] = page_obj
        context['page_obj'] = page_obj
        context['is_paginated'] = page_obj.has_other_pages()
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')

    elif tab == 'vet_visits':
        queryset = VetVisit.objects.select_related('horse', 'vet', 'condition').prefetch_related(
            'vaccinations__vaccination_type',
        ).filter(horse__is_active=True)
        horse = request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        paginator = Paginator(queryset.order_by('-date'), 50)
        page_obj = paginator.get_page(request.GET.get('page'))
        # Each visit of the page with its photos (plan 9.13).
        page_obj.object_list = with_photos(page_obj.object_list)
        context['vet_visits'] = page_obj
        context['page_obj'] = page_obj
        context['is_paginated'] = page_obj.has_other_pages()
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')

    if partial:
        template = f'health/partials/{tab}_content.html'
        return render(request, template, context)

    return render(request, 'health/health_dashboard.html', context)


# ─── Bulk Health Actions ─────────────────────────────────────────────

BULK_FORM_MAP = {
    'vaccination': BulkVaccinationForm,
    'farrier': BulkFarrierVisitForm,
    'worming': BulkWormingTreatmentForm,
    'egg_count': BulkWormEggCountForm,
    'vet_visit': BulkVetVisitForm,
    'condition': BulkMedicalConditionForm,
    'expected_departure': BulkExpectedDepartureForm,
    'actual_departure': BulkActualDepartureForm,
    'move': BulkMoveForm,
    'restore': BulkRestoreForm,
    'charge': BulkChargeForm,
}

BULK_MODEL_MAP = {
    'vaccination': Vaccination,
    'farrier': FarrierVisit,
    'worming': WormingTreatment,
    'egg_count': WormEggCount,
    'vet_visit': VetVisit,
    'condition': MedicalCondition,
}

BULK_LABELS = {
    'vaccination': 'Vaccination',
    'farrier': 'Farrier Visit',
    'worming': 'Worming Treatment',
    'egg_count': 'Egg Count',
    'vet_visit': 'Vet Visit',
    'condition': 'Medical Condition',
    'expected_departure': 'Expected Departure',
    'actual_departure': 'Departure Date',
    'move': 'Move to Location',
    'restore': 'Undo Departure',
    'charge': 'Charge',
}

def _charge_details(record):
    """ExtraCharge fields derived from a billable health record, or None
    for record types that don't bill (conditions, egg counts)."""
    if isinstance(record, FarrierVisit):
        return {'charge_type': 'farrier', 'service_provider': record.service_provider,
                'description': f"Farrier - {record.get_work_done_display()}",
                'date': record.date}
    if isinstance(record, VetVisit):
        return {'charge_type': 'vet', 'service_provider': record.vet,
                'description': f"Vet - {record.reason[:200]}",
                'date': record.date}
    if isinstance(record, Vaccination):
        return {'charge_type': 'vaccination', 'service_provider': record.vet,
                'description': f"Vaccination - {record.vaccination_type.name}",
                'date': record.date_given}
    if isinstance(record, WormingTreatment):
        return {'charge_type': 'medication', 'service_provider': None,
                'description': f"Worming - {record.product_name}",
                'date': record.date}
    if isinstance(record, WormEggCount):
        return {'charge_type': 'vet', 'service_provider': None,
                'description': f"Worm egg count - {record.get_sample_type_display()}",
                'date': record.date}
    return None


def sync_record_charge(record):
    """Create or update the ExtraCharge behind a billable health record.

    The single definition of record→charge billing, shared by the create,
    update and bulk flows for farrier, vet, vaccination and worming records:
    cost > 0 with no charge yet → create one for the horse's current owner;
    an existing unbilled charge → resync amount/date/description/provider;
    cost cleared/zeroed → delete the unbilled charge (no £0.00 invoice
    lines). Charges already on a live invoice are never touched.

    "Already billed" is ``ExtraCharge.on_live_invoice``, not the ``invoiced``
    flag: a split charge on a co-owned horse keeps ``invoiced=False`` until
    every co-owner has been billed, so between the first co-owner's invoice
    and the last there is a window where the flag says unbilled and a live
    invoice already carries a line. Editing the cost in that window billed
    the co-owners fractions of two different totals (£50 of £100 to one,
    £100 of £200 to the other); clearing it deleted the charge and orphaned
    the line already issued. The charge screens ask the same question — see
    billing.views._on_live_invoice.

    Returns a status string so views can give honest feedback:
    'created' | 'updated' | 'deleted' | 'no_owner' (cost recorded but not
    billable — nobody to invoice) | 'invoiced' (charge already billed; the
    edit does NOT change what was billed) | None (nothing to do).
    """
    details = _charge_details(record)
    if details is None:
        return None
    # Lock the record and read its charge link again: two saves at once (a
    # double-click on Save) both saw "no charge yet" and each created one,
    # and the second link overwrote the first, leaving a live charge that
    # no record could remove.
    with transaction.atomic():
        type(record)._default_manager.select_for_update().filter(pk=record.pk).first()
        record.refresh_from_db(fields=['extra_charge'])
        return _sync_locked_record_charge(record, details)


def _sync_locked_record_charge(record, details):
    charge = record.extra_charge
    if charge is not None and charge.is_deleted:
        # Someone deleted this charge on purpose (it is in Recently
        # Deleted). Leave it alone: neither recreate nor update it, so an
        # edit to the record cannot bring a disputed fee back.
        return None
    if charge is None:
        if not record.cost or record.cost <= 0:
            # A request can wait for the cost of this record.
            charge_requests.follow_horse(record)
            return None
        owner = record.horse.current_owner
        if not owner:
            return 'no_owner'
        record.extra_charge = ExtraCharge.objects.create(
            horse=record.horse,
            owner=owner,
            amount=record.cost,
            **details,
        )
        record.save(update_fields=['extra_charge'])
        # A request that waits for this record is now billed: close it, so
        # an approval cannot bill the record twice.
        charge_requests.close_for_record(record, record.extra_charge)
        return 'created'
    if charge.on_live_invoice:
        # The bill is already on an invoice; silently diverging would lose
        # money — callers surface this so staff know to raise an adjustment.
        return 'invoiced' if record.cost != charge.amount else None
    if not record.cost or record.cost <= 0:
        # Cost cleared: remove the pending charge rather than letting a
        # £0.00 line land on the next invoice.
        record.extra_charge = None
        record.save(update_fields=['extra_charge'])
        charge.delete()
        return 'deleted'
    fields = ['amount', 'date', 'description', 'service_provider']
    if charge.horse_id != record.horse_id:
        # The record was moved to another horse, so its bill goes to that
        # horse's owner. Left alone, the first owner was billed for a
        # horse that is not theirs and the right owner never was.
        owner = record.horse.current_owner
        if not owner:
            record.extra_charge = None
            record.save(update_fields=['extra_charge'])
            charge.delete()
            return 'no_owner'
        charge.horse = record.horse
        charge.owner = owner
        # Payers kept at a change of owners are the first horse's owners.
        charge.payers.all().delete()
        fields += ['horse', 'owner']
    charge.amount = record.cost
    charge.date = details['date']
    charge.description = details['description']
    charge.service_provider = details['service_provider']
    charge.save(update_fields=fields)
    return 'updated'


CHARGE_SYNC_MESSAGES = {
    'no_owner': (
        "Cost recorded, but no charge was raised — {horse} has no current "
        "owner to bill. Assign an owner and re-save the record to bill it."
    ),
    'invoiced': (
        "The charge for this record is already on an invoice — the amount "
        "billed has NOT changed. (On a co-owned horse this applies from the "
        "moment the first owner is invoiced, while the charge still reads "
        "as not invoiced.) Raise a separate charge for any difference."
    ),
}


def can_set_cost(user):
    """A cost above 0 bills the owner, so setting it needs Full on Charges."""
    return has_feature_access(user, 'charges', LEVEL_FULL)


REQUEST_COST_HELP = "The Office checks this cost before it is billed."

CHARGE_REQUEST_MESSAGES = {
    'requested': "Cost of {amount} sent to the Office to approve. See it in My charge requests.",
    'updated': "Your request for {horse} is now {amount}. The Office has not approved it yet.",
    'withdrawn': "Your cost request for {horse} is withdrawn.",
    'no_owner': "No cost request was sent: {horse} has no current owner to bill.",
}


class CostNeedsChargesMixin:
    """Health record forms: the cost field follows the person's access.

    * Full on Charges: the cost bills the owner (``sync_record_charge``).
    * Request charges: the cost goes in as a request for the Office to
      approve (``billing.charge_requests``). The record keeps the cost it
      had (0), so no later save of the record can bill it first. The
      service picker keeps its prices: they are the Office's price list.
    * Neither: no cost field. Without this, Full access to Health alone
      could create, change or delete billable charges by typing a cost.
    """

    cost_request = False

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        user = self.request.user
        record = getattr(self, 'object', None)
        if can_set_cost(user):
            waiting = charge_requests.waiting_for(record)
            if waiting is not None and 'cost' in form.fields:
                who = waiting.requested_by.get_full_name() or waiting.requested_by.get_username() if waiting.requested_by else 'Someone'
                form.fields['cost'].help_text = (
                    f"{who} asked for {gbp(waiting.amount)}. It waits on Charges, To approve. "
                    "A cost you type here bills the owner and closes the request."
                )
            return form
        if 'cost' in form.fields and charge_requests.can_request(user) and charge_requests.may_request_cost(record):
            self.cost_request = True
            # Read now: validation writes the typed cost onto the record.
            self.kept_cost = record.cost if record is not None else Decimal('0.00')
            form.fields['cost'].help_text = REQUEST_COST_HELP
            waiting = charge_requests.waiting_for(record)
            if waiting is not None and not form.is_bound:
                form.initial['cost'] = waiting.amount
            return form
        hide_cost(form)
        return form

    def form_valid(self, form):
        if not self.cost_request:
            return super().form_valid(form)
        amount = form.cleaned_data.get('cost') or Decimal('0.00')
        form.instance.cost = self.kept_cost
        response = super().form_valid(form)
        record = form.instance
        status = charge_requests.request_for_record(
            record, amount, self.request.user, _charge_details(record),
            service_item=form.cleaned_data.get('service_item'),
        )
        template = CHARGE_REQUEST_MESSAGES.get(status)
        if template:
            level = messages.warning if status == 'no_owner' else messages.info
            level(self.request, template.format(horse=record.horse.name, amount=gbp(amount)))
        return response

    def post(self, request, *args, **kwargs):
        # An edit saves the record and then syncs its charge. Lock the
        # record for the whole request, so a second Save (a double-click)
        # waits, then loads the record with the charge the first one
        # linked. Without the lock both saw "no charge yet", both created
        # one, and the second save wrote the first link away.
        if 'pk' not in kwargs:
            return super().post(request, *args, **kwargs)
        with transaction.atomic():
            self.model._default_manager.select_for_update().filter(pk=kwargs['pk']).first()
            return super().post(request, *args, **kwargs)


def _report_charge_sync(request, record, status):
    """Surface non-silent sync outcomes to the user."""
    template = CHARGE_SYNC_MESSAGES.get(status)
    if template:
        messages.warning(
            request, template.format(horse=record.horse.name),
        )


# Placement-lifecycle bulk actions are gated on the same feature as their
# single-horse equivalents (horse_move, horse_depart, horse_reactivate,
# confirm/cancel_departure all require horses=full); everything else in the
# bulk bar is a health record and requires health=full. The bar template
# mirrors these gates so users are never offered an action they'd 403 on.
PLACEMENT_BULK_ACTIONS = ('move', 'restore', 'expected_departure', 'actual_departure')


def _bulk_action_allowed(user, action_type):
    if action_type == 'training':
        return has_feature_access(user, 'training', LEVEL_FULL)
    if action_type in PLACEMENT_BULK_ACTIONS:
        return has_feature_access(user, 'horses', LEVEL_FULL)
    if action_type == 'charge':
        return has_feature_access(user, 'charges', LEVEL_FULL)
    return has_feature_access(user, 'health', LEVEL_FULL)


def _hide_bulk_cost(user, action_type, form):
    """The bulk health record forms follow the single-record rule."""
    if action_type in PLACEMENT_BULK_ACTIONS or action_type == 'charge':
        return
    if 'cost' in form.fields and not can_set_cost(user):
        hide_cost(form)


def _bulk_horse_ids(data):
    """Numeric ``horse_ids`` from a QueryDict, in order and de-duplicated.

    Non-numeric ids would raise ValueError inside a pk__in filter.
    """
    return list(dict.fromkeys(
        i for i in data.getlist('horse_ids') if i.isdigit()
    ))


@login_required
def bulk_health_form(request):
    """Render the bulk-action form into the shared pop-up sheet.

    The selected horses come in the query string and are rendered as
    hidden inputs, so the form carries its own selection: a re-render
    after a validation error keeps them (the old modal appended them
    client-side, and lost them on the first error).
    """
    action_type = request.GET.get('action_type', '')
    if action_type == 'training':
        # The training app owns its form, rules and save (training/bulk.py).
        from training.bulk import bulk_form
        return bulk_form(request)
    if action_type == 'owner':
        # A change of owners has its own form and save (core/bulk_owners.py).
        from core.bulk_owners import bulk_form
        return bulk_form(request)
    form_class = BULK_FORM_MAP.get(action_type)
    if not form_class:
        return HttpResponseBadRequest('Invalid action type')
    if not _bulk_action_allowed(request.user, action_type):
        raise PermissionDenied
    horse_ids = _bulk_horse_ids(request.GET)

    # Determine initial date value
    if action_type == 'vaccination':
        form = form_class(initial={'date_given': timezone.localdate()})
    elif action_type in ('expected_departure', 'actual_departure'):
        form = form_class(initial={'date': timezone.localdate()})
    elif action_type == 'move':
        form = form_class(initial={'move_date': timezone.localdate()})
    elif hasattr(form_class, 'Meta') and hasattr(form_class.Meta, 'model') and 'date' in [f.name for f in form_class.Meta.model._meta.get_fields()]:
        form = form_class(initial={'date': timezone.localdate()})
    else:
        form = form_class()
    _hide_bulk_cost(request.user, action_type, form)

    return render(request, 'health/partials/bulk_health_form.html', {
        'form': form,
        'action_type': action_type,
        'action_label': BULK_LABELS.get(action_type, action_type),
        **_bulk_form_context(horse_ids),
    })


def _bulk_form_context(horse_ids):
    """The selection the bulk form carries: ids as hidden inputs, names for
    the "For N horses: …" line. Both the list pages' action bar and the
    dashboard's "Record for N" open the form in the pop-up sheet with the
    horses already chosen in the query string."""
    horse_names = list(
        Horse.objects.filter(pk__in=horse_ids, is_active=True)
        .order_by('name').values_list('name', flat=True)
    ) if horse_ids else []
    return {
        'horse_ids': horse_ids,
        'horse_names': horse_names,
    }


@login_required
def bulk_health_apply(request):
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')

    action_type = request.POST.get('action_type', '')
    if action_type == 'training':
        from training.bulk import bulk_apply
        return bulk_apply(request)
    if action_type == 'owner':
        from core.bulk_owners import bulk_apply
        return bulk_apply(request)
    horse_ids = _bulk_horse_ids(request.POST)
    form_class = BULK_FORM_MAP.get(action_type)

    if not form_class or not horse_ids:
        return HttpResponseBadRequest('Invalid request')

    if not _bulk_action_allowed(request.user, action_type):
        raise PermissionDenied

    form = form_class(request.POST)
    _hide_bulk_cost(request.user, action_type, form)
    if not form.is_valid():
        return render(request, 'health/partials/bulk_health_form.html', {
            'form': form,
            'action_type': action_type,
            'action_label': BULK_LABELS.get(action_type, action_type),
            **_bulk_form_context(horse_ids),
        })

    from django.db.models import Exists, OuterRef

    from core.services import PlacementService

    open_placements = Placement.objects.filter(
        horse=OuterRef('pk'), end_date__isnull=True
    )
    if action_type == 'restore':
        # Restore targets departed (inactive) horses — the one bulk action
        # that must not be limited to active ones. The annotation replaces a
        # per-horse open-placement query in the skip check below.
        horses = Horse.objects.filter(pk__in=horse_ids).annotate(
            has_open_placement=Exists(open_placements)
        )
    else:
        horses = Horse.objects.filter(pk__in=horse_ids, is_active=True)
    count = 0
    # Failures are appended with their message prefix baked in, so one shared
    # loop below reports them for every action type.
    action_errors = []
    restore_skipped = []
    wrong_rate = []
    from core.rates import rate_mismatch

    with transaction.atomic():
        # Placement actions go through PlacementService so per-horse
        # validation applies and the model-level lifecycle hooks keep
        # is_active and field-usage history correct.
        if action_type == 'restore':
            for horse in horses:
                if horse.is_active and horse.has_open_placement:
                    # Active and placed — nothing to undo
                    restore_skipped.append(horse.name)
                    continue
                try:
                    if PlacementService.cancel_departure(horse):
                        count += 1
                    else:
                        # No placement history to re-open
                        restore_skipped.append(horse.name)
                except ValidationError as e:
                    # Re-opening re-validates the placement; one bad horse
                    # must be reported, not 500 the whole batch.
                    action_errors.append(
                        f"Not restored — {horse.name}: {'; '.join(e.messages)}"
                    )
        elif action_type == 'move':
            # The same code as "Move horses" on a location
            # (core.views.locations.location_move_horses).
            moved, failed = PlacementService.move_group(
                horses,
                new_location=form.cleaned_data['new_location'],
                move_date=form.cleaned_data['move_date'],
                new_rate_type=form.cleaned_data.get('new_rate_type'),
                notes=form.cleaned_data.get('notes', ''),
            )
            count = len(moved)
            # One rate for the whole batch cannot suit a batch that came
            # off different rates: name the ones left on a rate that
            # belongs elsewhere (core/rates.py).
            wrong_rate = [
                (placement.horse.name, placement.rate_type.name) for placement in moved
                if rate_mismatch(placement.rate_type, placement.location)
            ]
            action_errors += [f"Not moved — {horse.name}: {reason}" for horse, reason in failed]
        # Departure date actions update placements, not health records.
        # Placement saves re-validate dates (e.g. departure before arrival),
        # so each horse gets its own savepoint and failures are reported by
        # name instead of 500-ing the whole batch.
        elif action_type in ('expected_departure', 'actual_departure'):
            date_val = form.cleaned_data['date']
            # One query for every open placement in the batch; priming
            # current_placement stops depart_horse re-fetching it per horse.
            placements_by_horse = {
                p.horse_id: p
                for p in Placement.objects.filter(
                    horse__in=horses, end_date__isnull=True
                )
            }
            for horse in horses:
                placement = placements_by_horse.get(horse.pk)
                if not placement:
                    continue
                try:
                    with transaction.atomic():
                        if action_type == 'expected_departure':
                            placement.expected_departure = date_val
                            placement.save()
                        else:
                            # Same path as the single-horse Depart button:
                            # validates dates, deactivates when due, and
                            # rests the field if it empties out.
                            horse.current_placement = placement
                            PlacementService.depart_horse(horse, date_val)
                    count += 1
                except ValidationError as e:
                    action_errors.append(
                        f"Not set — {horse.name}: {'; '.join(e.messages)}"
                    )
        elif action_type == 'charge':
            # A plain charge (transport, worm test, anything in the services
            # directory) per horse, billed to its current owner — the same
            # owner rule sync_record_charge applies to health records.
            for horse in horses:
                owner = horse.current_owner
                if not owner:
                    action_errors.append(
                        f"Not charged — {horse.name} has no current owner to bill."
                    )
                    continue
                charge = form.save(commit=False)
                charge.pk = None
                charge.horse = horse
                charge.owner = owner
                charge.save()
                count += 1
        else:
            standing = {}
            if action_type == 'worming':
                # A dose for a horse with a high egg count and no dose after
                # it is the answer to that count (health.egg_worming): the
                # same count that the form for one horse chooses.
                from .egg_worming import standing_counts

                standing = standing_counts([horse.pk for horse in horses], form.cleaned_data['date'])
            for horse in horses:
                obj = form.save(commit=False)
                obj.pk = None
                obj.horse = horse
                if action_type == 'worming':
                    obj.egg_count = standing.get(horse.pk)
                if hasattr(obj, 'extra_charge'):
                    # form.save reuses one instance across the loop — without
                    # this, horse #2 inherits horse #1's charge FK and hits
                    # the one-to-one constraint.
                    obj.extra_charge = None
                obj.save()

                # Farrier/vet/vaccination/worming records with a cost bill
                # the horse's owner — same helper as the single-record views.
                _report_charge_sync(request, obj, sync_record_charge(obj))

                count += 1

    # One shared reporting tail: branches only pick the success wording;
    # errors carry their prefix from where they were appended.
    label = BULK_LABELS.get(action_type, action_type)
    plural = 's' if count != 1 else ''
    if action_type == 'restore':
        success_msg = (
            f"{count} horse{plural} restored to "
            f"{'their' if count != 1 else 'its'} last location."
        )
    elif action_type == 'move':
        success_msg = (
            f"{count} horse{plural} moved to "
            f"{form.cleaned_data['new_location'].name}."
        )
    elif action_type in ('expected_departure', 'actual_departure'):
        success_msg = f"{label} set for {count} horse{plural}."
    elif action_type == 'charge':
        success_msg = (
            f"{gbp(form.cleaned_data['amount'])} charged to the owner"
            f"{'s' if count != 1 else ''} of {count} horse{plural}."
        )
    else:
        success_msg = f"{label} recorded for {count} horse{plural}."
    if count or not (action_errors or restore_skipped):
        # A move can be undone, as "Move horses" on a location can
        # (core.views.locations.group_move_undo).
        undo = group_move_undo_url(request.user, moved) if action_type == 'move' else ''
        messages.success(request, success_msg, extra_tags=undo_tag(undo) if undo else '')
    for err in action_errors:
        messages.error(request, err)
    if wrong_rate:
        rates = sorted({rate for _name, rate in wrong_rate})
        names = ', '.join(name for name, _rate in wrong_rate)
        messages.warning(
            request,
            f"Check the rate: {names} "
            f"{'is' if len(wrong_rate) == 1 else 'are'} still on {' / '.join(rates)}, "
            f"which is not a rate for this type of location.",
        )
    if restore_skipped:
        messages.warning(
            request,
            "Not restored (already active, or no placement history): "
            + ", ".join(restore_skipped)
        )

    # Same contract as every other pop-up form: 204 + popup:saved closes
    # the sheet and refreshes #main-content in place (static/js/popup.js).
    return popup_saved_response()


# ─── Vaccination Views ───────────────────────────────────────────────

class VaccinationListView(FeatureAccessMixin, ListView):
    feature = 'health'
    access_level = LEVEL_VIEW
    model = Vaccination
    template_name = 'health/vaccination_list.html'
    context_object_name = 'vaccinations'
    paginate_by = 50

    def get_queryset(self):
        queryset = Vaccination.objects.select_related(
            'horse', 'vaccination_type'
        ).filter(horse__is_active=True)

        # Filter by status
        status = self.request.GET.get('status')
        today = timezone.localdate()

        if status == 'due':
            thirty_days = today + timedelta(days=30)
            queryset = current_vaccinations(queryset).filter(
                next_due_date__lte=thirty_days,
                next_due_date__gte=today
            )
        elif status == 'overdue':
            queryset = current_vaccinations(queryset).filter(
                next_due_date__lt=today,
            )
        else:
            # Every record, each marked when a newer one replaced it: a
            # replaced record's past due date is not \"Overdue\".
            queryset = annotate_superseded(queryset, **VACCINATION_GROUP)

        # Filter by horse
        horse = self.request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)

        return queryset.order_by('is_superseded', 'next_due_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')
        context['today'] = timezone.localdate()
        return context


class HealthRecordSuccessUrlMixin:
    """Send the user back to where they started after saving a record.

    Priority: "Save & add another" re-opens the same blank form with the same
    context; an explicit safe ?next= URL wins next; then the horse page when
    the form was opened via a ?horse= quick action (so recording three things
    after a vet visit doesn't mean re-finding the horse three times); and
    finally the relevant health dashboard tab.
    """

    dashboard_type = ''

    def get_success_url(self):
        if 'save_and_add' in self.request.POST:
            query = self.request.GET.urlencode()
            return self.request.path + (f'?{query}' if query else '')
        next_url = self.request.GET.get('next')
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={self.request.get_host()},
            require_https=self.request.is_secure(),
        ):
            return next_url
        horse_id = self.request.GET.get('horse', '')
        if horse_id.isdigit():
            return reverse('horse_detail', kwargs={'pk': horse_id})
        if self.dashboard_type == 'farrier':
            return reverse('farrier_list')
        return health_tab_url(self.dashboard_type)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        horse_id = self.request.GET.get('horse', '')
        # Validated here so templates can safely reverse horse_detail with it.
        context['from_horse_id'] = horse_id if horse_id.isdigit() else ''
        return context


class VaccinationCreateView(CostNeedsChargesMixin, PopupFormMixin, HealthRecordSuccessUrlMixin, FeatureAccessMixin, CreateView):
    # The sheet shows these first; the rest wait under "More details".
    popup_main_fields = ('horse', 'vaccination_type', 'date_given')
    # The Vet box has "Add new vet", as in the full form.
    popup_custom_field = 'vet'
    popup_custom_field_template = 'health/partials/_vet_field.html'
    feature = 'health'
    model = Vaccination
    form_class = VaccinationForm
    template_name = 'health/vaccination_form.html'
    dashboard_type = 'vaccinations'

    def get_initial(self):
        initial = super().get_initial()
        horse_id = self.request.GET.get('horse')
        if horse_id:
            initial['horse'] = horse_id
        # "Record vaccination" on a vaccination that is due names its type.
        type_id = self.request.GET.get('vaccination_type', '')
        if type_id.isdecimal() and VaccinationType.objects.filter(pk=type_id, is_active=True).exists():
            initial['vaccination_type'] = type_id
        initial['date_given'] = timezone.localdate()
        return initial

    def form_valid(self, form):
        response = super().form_valid(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        messages.success(
            self.request,
            f"Vaccination recorded for {form.instance.horse.name}: {name_with_due(form.instance)}.")
        return response


class VaccinationUpdateView(CostNeedsChargesMixin, PopupFormMixin, FeatureAccessMixin, UpdateView):
    # The sheet shows these first; the rest wait under "More details".
    popup_main_fields = ('horse', 'vaccination_type', 'date_given')
    # The Vet box has "Add new vet", as in the full form.
    popup_custom_field = 'vet'
    popup_custom_field_template = 'health/partials/_vet_field.html'
    feature = 'health'
    model = Vaccination
    form_class = VaccinationForm
    template_name = 'health/vaccination_form.html'

    def get_success_url(self):
        return health_tab_url('vaccinations')

    def form_valid(self, form):
        response = super().form_valid(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        return response


# ─── Vaccination Type Views ──────────────────────────────────────────

class VaccinationTypeListView(FeatureAccessMixin, ListView):
    feature = 'settings'
    model = VaccinationType
    template_name = 'health/vaccination_type_list.html'
    context_object_name = 'vaccination_types'
    paginate_by = 50

    def get_queryset(self):
        queryset = VaccinationType.objects.all()
        status = self.request.GET.get('status')
        if status == 'active':
            queryset = queryset.filter(is_active=True)
        elif status == 'inactive':
            queryset = queryset.filter(is_active=False)
        return queryset.order_by('name')


class VaccinationTypeCreateView(SettingsReturnMixin, FeatureAccessMixin, CreateView):
    feature = 'settings'
    settings_group = 'set-vaccinations'
    model = VaccinationType
    form_class = VaccinationTypeForm
    template_name = 'health/vaccination_type_form.html'
    success_url = reverse_lazy('vaccination_type_list')

    def form_valid(self, form):
        messages.success(self.request, "Vaccination type added successfully.")
        return super().form_valid(form)


class VaccinationTypeUpdateView(SettingsReturnMixin, FeatureAccessMixin, UpdateView):
    feature = 'settings'
    settings_group = 'set-vaccinations'
    model = VaccinationType
    form_class = VaccinationTypeForm
    template_name = 'health/vaccination_type_form.html'
    success_url = reverse_lazy('vaccination_type_list')

    def form_valid(self, form):
        messages.success(self.request, "Vaccination type updated successfully.")
        return super().form_valid(form)


# ─── Farrier Views ───────────────────────────────────────────────────

class FarrierCreateView(CostNeedsChargesMixin, PopupFormMixin, HealthRecordSuccessUrlMixin, FeatureAccessMixin, CreateView):
    # The sheet shows these first; the rest wait under "More details".
    popup_main_fields = ('horse', 'service_item', 'date', 'work_done', 'cost')
    feature = 'health'
    model = FarrierVisit
    form_class = FarrierVisitForm
    template_name = 'health/farrier_form.html'
    dashboard_type = 'farrier'

    def get_initial(self):
        initial = super().get_initial()
        horse_id = self.request.GET.get('horse')
        if horse_id:
            initial['horse'] = horse_id
        initial['date'] = timezone.localdate()
        return initial

    def form_valid(self, form):
        response = super().form_valid(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        messages.success(self.request, "Farrier visit recorded successfully.")
        return response


class FarrierUpdateView(CostNeedsChargesMixin, PopupFormMixin, FeatureAccessMixin, UpdateView):
    # The sheet shows these first; the rest wait under "More details".
    popup_main_fields = ('horse', 'service_item', 'date', 'work_done', 'cost')
    feature = 'health'
    model = FarrierVisit
    form_class = FarrierVisitForm
    template_name = 'health/farrier_form.html'

    def get_success_url(self):
        return reverse('farrier_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        messages.success(self.request, "Farrier visit updated successfully.")
        return response


# ─── Worming Treatment Views ─────────────────────────────────────────

class WormingListView(FeatureAccessMixin, ListView):
    feature = 'health'
    access_level = LEVEL_VIEW
    model = WormingTreatment
    template_name = 'health/worming_list.html'
    context_object_name = 'treatments'
    paginate_by = 50

    def get_queryset(self):
        queryset = WormingTreatment.objects.select_related('horse', 'egg_count').filter(
            horse__is_active=True
        )
        horse = self.request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        return queryset.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')
        return context


class WormingCreateView(CostNeedsChargesMixin, PopupFormMixin, HealthRecordSuccessUrlMixin, FeatureAccessMixin, CreateView):
    # The sheet shows these first; the rest wait under "More details".
    popup_main_fields = ('horse', 'date', 'product_name', 'egg_count')
    # The last egg count of the horse: a person looks at it before a dose.
    popup_intro_template = 'health/partials/_worming_last_count.html'
    feature = 'health'
    model = WormingTreatment
    form_class = WormingTreatmentForm
    template_name = 'health/worming_form.html'
    dashboard_type = 'worming'

    def get_initial(self):
        from .egg_worming import standing_count

        initial = super().get_initial()
        horse_id = self.request.GET.get('horse')
        if horse_id:
            initial['horse'] = horse_id
        initial['date'] = timezone.localdate()
        if horse_id and horse_id.isdigit():
            # A high count with no dose after it: this dose is its answer,
            # so it is chosen when the form opens. The person can change it.
            count = standing_count(int(horse_id))
            if count is not None:
                initial['egg_count'] = count.pk
        return initial

    def get_context_data(self, **kwargs):
        from .egg_worming import last_count

        context = super().get_context_data(**kwargs)
        horse_id = context.get('from_horse_id')
        context['last_egg_count'] = last_count(int(horse_id)) if horse_id else None
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        messages.success(self.request, "Worming treatment recorded successfully.")
        return response


class WormingUpdateView(CostNeedsChargesMixin, PopupFormMixin, FeatureAccessMixin, UpdateView):
    # The sheet shows these first; the rest wait under "More details".
    popup_main_fields = ('horse', 'date', 'product_name', 'egg_count')
    feature = 'health'
    model = WormingTreatment
    form_class = WormingTreatmentForm
    template_name = 'health/worming_form.html'

    def get_success_url(self):
        return health_tab_url('worming')

    def form_valid(self, form):
        response = super().form_valid(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        return response


# ─── Worm Egg Count Views ────────────────────────────────────────────

class WormEggCountListView(FeatureAccessMixin, ListView):
    feature = 'health'
    access_level = LEVEL_VIEW
    model = WormEggCount
    template_name = 'health/egg_count_list.html'
    context_object_name = 'egg_counts'
    paginate_by = 50

    def get_queryset(self):
        queryset = WormEggCount.objects.select_related('horse').prefetch_related('treatments').filter(
            horse__is_active=True
        )
        horse = self.request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        return queryset.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')
        return context


class WormEggCountCreateView(CostNeedsChargesMixin, PopupFormMixin, HealthRecordSuccessUrlMixin, FeatureAccessMixin, CreateView):
    # The sheet shows these first; the rest wait under "More details".
    popup_main_fields = ('horse', 'date', 'count', 'sample_type')
    # The last dose of the horse: a count is read against it.
    popup_intro_template = 'health/partials/_egg_count_last_dose.html'
    feature = 'health'
    model = WormEggCount
    form_class = WormEggCountForm
    template_name = 'health/egg_count_form.html'
    dashboard_type = 'egg_counts'

    def get_initial(self):
        initial = super().get_initial()
        horse_id = self.request.GET.get('horse')
        if horse_id:
            initial['horse'] = horse_id
        initial['date'] = timezone.localdate()
        return initial

    def get_context_data(self, **kwargs):
        from .egg_worming import last_dose

        context = super().get_context_data(**kwargs)
        horse_id = context.get('from_horse_id')
        context['last_worming'] = last_dose(int(horse_id)) if horse_id else None
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        messages.success(self.request, "Egg count recorded successfully.")
        count = form.instance
        if count.is_high:
            # The next step is a dose: say so, and say where the two are joined.
            messages.warning(
                self.request,
                f"{count.count} EPG is {WormEggCount.TREATMENT_THRESHOLD} or more: {count.horse.name} needs worming. "
                f"Record the dose with Worming. That form chooses this egg count.",
            )
        return response


class WormEggCountUpdateView(CostNeedsChargesMixin, PopupFormMixin, FeatureAccessMixin, UpdateView):
    # The sheet shows these first; the rest wait under "More details".
    popup_main_fields = ('horse', 'date', 'count', 'sample_type')
    feature = 'health'
    model = WormEggCount
    form_class = WormEggCountForm
    template_name = 'health/egg_count_form.html'

    def get_success_url(self):
        return health_tab_url('egg_counts')

    def form_valid(self, form):
        response = super().form_valid(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        return response


# ─── Medical Condition Views ─────────────────────────────────────────

class MedicalConditionListView(FeatureAccessMixin, ListView):
    feature = 'health'
    access_level = LEVEL_VIEW
    model = MedicalCondition
    template_name = 'health/condition_list.html'
    context_object_name = 'conditions'
    paginate_by = 50

    def get_queryset(self):
        queryset = MedicalCondition.objects.select_related('horse').filter(
            horse__is_active=True
        )
        horse = self.request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        kind = self.request.GET.get('kind')
        if kind in MedicalCondition.Kind.values:
            queryset = queryset.filter(kind=kind)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')
        context['kinds'] = MedicalCondition.Kind.choices
        return context


def _sync_horse_height(measurement):
    """A height on the latest measured day is the horse's height now."""
    from .models import HorseMeasurement
    if not measurement.height_inches:
        return
    latest = (HorseMeasurement.objects.filter(horse=measurement.horse, height_inches__isnull=False)
              .order_by('-date', '-created_at').first())
    if latest and latest.pk == measurement.pk and measurement.horse.height_inches != measurement.height_inches:
        measurement.horse.height_inches = measurement.height_inches
        measurement.horse.save(update_fields=['height_inches'])


class MeasurementCreateView(PopupFormMixin, HealthRecordSuccessUrlMixin, FeatureAccessMixin, CreateView):
    feature = 'health'
    model = HorseMeasurement
    form_class = MeasurementForm
    template_name = 'health/measurement_form.html'
    dashboard_type = ''
    popup_intro = 'Fill in what you measured today. Leave the others blank.'

    def get_initial(self):
        initial = super().get_initial()
        horse_id = self.request.GET.get('horse')
        if horse_id:
            initial['horse'] = horse_id
        initial['date'] = timezone.localdate()
        return initial

    def form_valid(self, form):
        response = super().form_valid(form)
        _sync_horse_height(form.instance)
        messages.success(self.request, f"Measurement for {form.instance.horse.name} recorded.")
        return response

    def get_success_url(self):
        url = super().get_success_url()
        if url == reverse('health_dashboard'):
            return reverse('horse_detail', args=[self.object.horse_id])
        return url


class MeasurementUpdateView(PopupFormMixin, FeatureAccessMixin, UpdateView):
    feature = 'health'
    model = HorseMeasurement
    form_class = MeasurementForm
    template_name = 'health/measurement_form.html'

    def form_valid(self, form):
        response = super().form_valid(form)
        _sync_horse_height(form.instance)
        messages.success(self.request, f"Measurement for {form.instance.horse.name} updated.")
        return response

    def get_success_url(self):
        return reverse('horse_detail', args=[self.object.horse_id]) + '#measurements'


@feature_required('health')
@require_POST
def measurement_delete(request, pk):
    measurement = get_object_or_404(HorseMeasurement.objects.select_related('horse'), pk=pk)
    horse = measurement.horse
    measurement.delete()
    messages.success(request, f"Measurement of {date_format(measurement.date, 'j M Y')} deleted.")
    if request.headers.get('HX-Request'):
        return popup_saved_response()
    return redirect(reverse('horse_detail', args=[horse.pk]) + '#measurements')


class MedicalConditionCreateView(PopupFormMixin, HealthRecordSuccessUrlMixin, FeatureAccessMixin, CreateView):
    feature = 'health'
    model = MedicalCondition
    form_class = MedicalConditionForm
    template_name = 'health/condition_form.html'
    dashboard_type = 'conditions'

    def get_initial(self):
        initial = super().get_initial()
        horse_id = self.request.GET.get('horse')
        if horse_id:
            initial['horse'] = horse_id
        return initial

    def form_valid(self, form):
        messages.success(self.request, "Medical condition recorded successfully.")
        return super().form_valid(form)


class MedicalConditionUpdateView(PopupFormMixin, FeatureAccessMixin, UpdateView):
    feature = 'health'
    model = MedicalCondition
    form_class = MedicalConditionForm
    template_name = 'health/condition_form.html'

    def form_valid(self, form):
        messages.success(self.request, f"{form.instance.name} updated.")
        return super().form_valid(form)

    def get_success_url(self):
        return health_tab_url('conditions')


# ─── Vet Visit Views ─────────────────────────────────────────────────

class VetVisitListView(FeatureAccessMixin, ListView):
    feature = 'health'
    access_level = LEVEL_VIEW
    model = VetVisit
    template_name = 'health/vet_visit_list.html'
    context_object_name = 'vet_visits'
    paginate_by = 50

    def get_queryset(self):
        queryset = VetVisit.objects.select_related('horse', 'vet', 'condition').prefetch_related(
            'vaccinations__vaccination_type',
        ).filter(horse__is_active=True)
        horse = self.request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)
        return queryset.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['horses'] = Horse.objects.filter(is_active=True).only('pk', 'name')
        # Each visit of the page with its photos (plan 9.13).
        context['vet_visits'] = with_photos(context['vet_visits'])
        return context


class VisitPhotosMixin:
    """The Photos part of the vet visit form (health.visit_photos)."""

    # The vaccinations and the photos have their own blocks below the boxes.
    popup_extra_template = 'health/partials/_vet_visit_extras.html'
    # The injury or condition is a part of its own, with the first boxes:
    # "New injury or condition…" opens more boxes (docs/INJURY_CARE_PLAN.md, 2.3).
    # The tick list "What did the vet do?" takes the place of Reason, with
    # Reason after it and the injury or condition after that: a visit with
    # a tick, or for an injury, can leave Reason empty.
    popup_main_extra_template = 'health/partials/_vet_visit_main.html'
    popup_main_extra_at = 'reason'
    popup_deferred_fields = (
        'checks', 'coggins_reason', 'dental_notes',
        'condition', 'new_condition_name', 'new_condition_kind', 'new_condition_body_part',
        'vaccinated', 'vaccination_dose', 'vaccination_types', 'images',
        *(f'supply_{key}' for key, _label in VetVisit.SUPPLIES),
    )
    # Treatment, with the bandaging and dressings list under it.
    popup_custom_field = 'treatment'
    popup_custom_field_template = 'health/partials/_vet_visit_treatment.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # A browser cannot put files back in a form that comes back with a fault.
        context['photos_lost'] = self.request.method == 'POST' and bool(self.request.FILES.getlist('images'))
        return context

    def tell_new_condition(self, form):
        """The visit made a new injury or condition: say so."""
        condition = form.new_condition
        if condition is not None:
            messages.success(
                self.request, f"{condition.kind_label} recorded for {condition.horse.name}: {condition.name}.")

    def save_photos(self, form):
        """After the transaction of the visit: a file that cannot be
        saved must not undo the visit."""
        photos, skipped = attach_photos(
            form.instance, form.cleaned_data.get('images') or [], user=self.request.user)
        tell_photos(self.request, photos, skipped)


class VetVisitCreateView(VisitPhotosMixin, CostNeedsChargesMixin, PopupFormMixin, HealthRecordSuccessUrlMixin, FeatureAccessMixin, CreateView):
    # The sheet shows these first; the rest wait under "More details". The
    # vet is one of them: who came is a main fact of a visit, and under
    # "More details" a person did not find the yard's vet (phone test,
    # December 2026).
    popup_main_fields = ('horse', 'service_item', 'date', 'vet', 'reason', 'cost')
    feature = 'health'
    model = VetVisit
    form_class = VetVisitForm
    template_name = 'health/vet_visit_form.html'
    dashboard_type = 'vet_visits'
    # Where the injury form is: this form records no injury.
    popup_intro_template = 'health/partials/_vet_visit_injury_hint.html'

    def get_context_data(self, **kwargs):
        from .injury import can_use_training

        context = super().get_context_data(**kwargs)
        horse_id = context.get('from_horse_id')
        # The injury form only adds the training status now: the box below
        # makes a new injury (docs/INJURY_CARE_PLAN.md, 2.3). So the line
        # shows only to a person who can set that status.
        context['injury_horse'] = (
            Horse.objects.filter(pk=horse_id).only('name').first()
            if horse_id and can_use_training(self.request.user) else None
        )
        return context

    def _asked_condition(self):
        """The injury that "Add a vet visit" in the injury pop-out asks for
        (``?horse=<id>&condition=<id>``), if it is a condition of that horse."""
        horse_id = self.request.GET.get('horse', '')
        condition_id = self.request.GET.get('condition', '')
        if not (horse_id.isdigit() and condition_id.isdigit()):
            return None
        return MedicalCondition.objects.filter(pk=condition_id, horse_id=horse_id).first()

    def get_initial(self):
        initial = super().get_initial()
        horse_id = self.request.GET.get('horse')
        if horse_id:
            initial['horse'] = horse_id
        initial['date'] = timezone.localdate()
        condition = self._asked_condition()
        if condition is not None:
            from .injury_visits import reason_for

            initial['condition'] = condition.pk
            initial['reason'] = reason_for(condition)
        return initial

    def form_valid(self, form):
        from .visit_vaccinations import give

        # The visit and its vaccinations are one save: a fault in a
        # vaccination saves no visit.
        with transaction.atomic():
            response = super().form_valid(form)
            given = give(form.instance, form.vaccines_given(), form.cleaned_data.get('vaccination_dose'))
        self.tell_new_condition(form)
        self.save_photos(form)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        for sentence in given.messages():
            messages.success(self.request, sentence)
        back = self._back_to_the_injury(form.instance)
        if back is not None:
            return back
        messages.success(self.request, "Vet visit recorded successfully.")
        return response

    def _back_to_the_injury(self, visit):
        """A visit added from the injury pop-out: the answer is the injury
        again, with the new visit, and the page beneath reads its data again."""
        asked = self._asked_condition()
        if not self.in_popup or 'save_and_add' in self.request.POST:
            return None
        if asked is None or visit.condition_id != asked.pk:
            return None
        from .injury_photos import CHANGED_TRIGGER, detail_context

        html = render_to_string(
            'health/partials/injury_detail.html',
            detail_context(self.request, asked, saved_note='Vet visit recorded.'), request=self.request,
        )
        return HttpResponse(html, headers={'HX-Trigger': CHANGED_TRIGGER})


class VetVisitUpdateView(VisitPhotosMixin, CostNeedsChargesMixin, PopupFormMixin, FeatureAccessMixin, UpdateView):
    # The sheet shows these first; the rest wait under "More details". The
    # vet is one of them: who came is a main fact of a visit, and under
    # "More details" a person did not find the yard's vet (phone test,
    # December 2026).
    popup_main_fields = ('horse', 'service_item', 'date', 'vet', 'reason', 'cost')
    feature = 'health'
    model = VetVisit
    form_class = VetVisitForm
    template_name = 'health/vet_visit_form.html'

    def get_success_url(self):
        return health_tab_url('vet_visits')

    def get_context_data(self, **kwargs):
        from .visit_vaccinations import of_visit

        context = super().get_context_data(**kwargs)
        # The vaccinations that the visit has: the form lists them above the tick.
        context['visit_vaccinations'] = of_visit(self.object)
        # The photos that the visit has: the form shows them above the buttons.
        context['visit_photos'] = photos_of(self.object)
        return context

    def form_valid(self, form):
        from .visit_vaccinations import give, when_the_visit_changed

        with transaction.atomic():
            response = super().form_valid(form)
            # First the vaccinations that the visit had, then the new ones:
            # the new ones are of the horse and the date as they are now.
            told = when_the_visit_changed(form.instance, form.changed_data)
            given = give(form.instance, form.vaccines_given(), form.cleaned_data.get('vaccination_dose'))
            # The photos go with the visit: to its horse and to its date.
            moved = photos_when_the_visit_changed(form.instance, form.changed_data)
            remove_visit_photos(self.request, form.instance)
        self.tell_new_condition(form)
        self.save_photos(form)
        for sentence in told:
            messages.warning(self.request, sentence)
        for sentence in given.messages() + moved:
            messages.success(self.request, sentence)
        _report_charge_sync(
            self.request, form.instance,
            sync_record_charge(form.instance),
        )
        messages.success(self.request, "Vet visit updated successfully.")
        return response


def remove_visit_photos(request, visit):
    """The saved photos that the person ticked Remove on, on the edit form.
    A soft delete, as on the Photos card: the photo is in Recently Deleted."""
    wanted = {value for value in request.POST.getlist('remove_photos') if value.isdigit()}
    if not wanted:
        return 0
    from core.models import HorsePhoto

    photos = HorsePhoto.objects.filter(pk__in=wanted, visit_link__visit=visit)
    count = 0
    for photo in photos:
        photo.soft_delete(request.user)
        count += 1
    if count:
        messages.success(request, f"{count} photo{'s' if count != 1 else ''} removed from the visit.")
    return count


@feature_required('health')
@require_POST
def vet_visit_delete(request, pk):
    """Delete a vet visit. A charge that is on an invoice stops it: the
    invoice would have a line with no visit. An unbilled charge goes to
    Recently Deleted. The vaccinations and the photos stay on the horse,
    and the injury keeps its other visits."""
    visit = get_object_or_404(VetVisit.objects.select_related('horse', 'extra_charge'), pk=pk)
    horse = visit.horse
    charge = visit.extra_charge
    if charge is not None and not charge.is_deleted and charge.on_live_invoice:
        messages.error(request, "This visit is on an invoice, so it cannot be deleted. Cancel the invoice first.")
    else:
        with transaction.atomic():
            if charge is not None and not charge.is_deleted:
                charge.soft_delete(request.user)
            visit.delete()
        messages.success(request, f"Vet visit of {date_format(visit.date, 'j M Y')} for {horse.name} deleted.")
    if request.headers.get('HX-Request'):
        return popup_saved_response()
    return redirect(health_tab_url('vet_visits'))


@feature_required('health')
@require_POST
def vet_follow_up_clear(request, pk):
    """Clear a vet follow-up from the Due lists: the person says it is done
    or not needed. The date stays on the visit."""
    visit = get_object_or_404(VetVisit.objects.select_related('horse'), pk=pk)
    VetVisit.objects.filter(pk=visit.pk).update(follow_up_cleared=True)
    messages.success(request, f"Vet follow-up for {visit.horse.name} cleared.")
    if request.headers.get('HX-Request'):
        return popup_saved_response()
    target = request.POST.get('next', '')
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        target = reverse('horse_detail', args=[visit.horse_id])
    return redirect(target)


# ─── Breeding Record Views ───────────────────────────────────────────

def breeding_seasons():
    """Years with at least one covering, newest first."""
    return sorted({
        d.year for d in Covering.objects.values_list('date', flat=True)
    }, reverse=True)


def season_results(season):
    """Outcome figures for one season: mares, pregnancies, foals, rates,
    and the same broken down by stallion. Backdated records count too, so
    old seasons can be reconciled and compared."""
    records = list(
        BreedingRecord.objects.filter(coverings__date__year=season)
        .select_related('mare', 'foal').prefetch_related('coverings', 'scans').distinct()
    )
    open_statuses = set(BreedingRecord.ACTIVE_STATUSES)

    def tally(rows):
        mares = {r.mare_id for r in rows}
        covers = sum(r.covering_count for r in rows)
        held = [r for r in rows if r.status in ('confirmed', 'born', 'lost')]
        born = [r for r in rows if r.status == 'born']
        lost = [r for r in rows if r.status == 'lost']
        barren = [r for r in rows if r.status == 'barren']
        still_open = [r for r in rows if r.status in open_statuses]
        settled = len(rows) - len([r for r in rows if r.status == 'covered'])
        return {
            'records': len(rows),
            'mares': len(mares),
            'covers': covers,
            'covers_per_record': round(covers / len(rows), 1) if rows else 0,
            'held': len(held),
            'born': len(born),
            'lost': len(lost),
            'barren': len(barren),
            'open': len(still_open),
            'conception_rate': round(100 * len(held) / settled) if settled else None,
            'live_foal_rate': round(100 * len(born) / len(rows)) if rows else None,
            'colts': sum(1 for r in born if r.foal_sex == 'colt'),
            'fillies': sum(1 for r in born if r.foal_sex == 'filly'),
        }

    by_stallion = {}
    for r in records:
        by_stallion.setdefault(r.stallion_name or '(no stallion)', []).append(r)
    stallions = [
        {'name': name, **tally(rows)}
        for name, rows in sorted(by_stallion.items(), key=lambda kv: kv[0].lower())
    ]
    records.sort(key=lambda r: (r.mare.name.lower(), r.date_covered))
    return {'season': season, 'totals': tally(records), 'stallions': stallions, 'records': records}


@feature_required('breeding', LEVEL_VIEW)
def breeding_results(request):
    """Season results: conception and live-foal rates, by stallion, with
    every record of the season listed so the figures can be checked."""
    seasons = breeding_seasons()
    season = request.GET.get('season', '')
    if season.isdigit() and int(season) in seasons:
        season = int(season)
    else:
        season = seasons[0] if seasons else timezone.localdate().year
    results = season_results(season)
    # Year-on-year comparison line for the previous seasons.
    history = [
        {'season': yr, **season_results(yr)['totals']}
        for yr in seasons if yr != season
    ][:5]
    return render(request, 'health/breeding_results.html', {
        'seasons': seasons,
        'season': season,
        'results': results,
        'history': history,
        'can_edit': has_feature_access(request.user, 'breeding', LEVEL_FULL),
    })


@feature_required('breeding', LEVEL_VIEW)
def breeding_calendar(request):
    """The foaling calendar: one season on a month timeline, and the
    foaling watch (mares due within three weeks) with its checklist."""
    from .calendar import default_season, foaling_watch, season_calendar, seasons_with_foalings

    today = timezone.localdate()
    seasons = seasons_with_foalings()
    season = request.GET.get('season', '')
    if season.isdigit() and int(season) in seasons:
        season = int(season)
    else:
        season = default_season(today, seasons)
    cal = season_calendar(season, today=today)
    return render(request, 'health/breeding_calendar.html', {
        'seasons': seasons or [season],
        'season': season,
        'cal': cal,
        'watch': foaling_watch(today=today),
        'today': today,
        'can_edit': has_feature_access(request.user, 'breeding', LEVEL_FULL),
    })


@feature_required('breeding')
def breeding_watch_update(request, pk):
    """Tick or untick a foaling-watch item, or save the watch notes (POST).

    Answers the refreshed watch card for htmx; a plain post goes back to
    the calendar.
    """
    record = get_object_or_404(BreedingRecord.objects.select_related('mare'), pk=pk)
    if request.method != 'POST':
        return HttpResponseBadRequest("POST required")
    watch = dict(record.foaling_watch or {})
    items = dict(watch.get('items', {}))
    item = request.POST.get('item', '')
    valid = {key for key, _ in BreedingRecord.FOALING_WATCH_ITEMS}
    if item in valid:
        items[item] = not items.get(item, False)
    if 'notes' in request.POST:
        watch['notes'] = request.POST.get('notes', '').strip()[:1000]
    watch['items'] = items
    record.foaling_watch = watch
    record.save(update_fields=['foaling_watch', 'updated_at'])
    if request.headers.get('HX-Request') == 'true':
        return render(request, 'health/partials/foaling_watch_card.html', {
            'br': record, 'today': timezone.localdate(), 'can_edit': True,
        })
    return redirect('breeding_calendar')


BREEDING_STATUS_FILTERS = [
    ('', 'All'),
    ('active', 'Active (covered or in foal)'),
    ('covered', 'Covered — awaiting scan'),
    ('confirmed', 'Confirmed in foal'),
    ('born', 'Born'),
    ('lost', 'Lost'),
    ('barren', 'Barren'),
]


class BreedingRecordListView(FeatureAccessMixin, ListView):
    feature = 'breeding'
    access_level = LEVEL_VIEW
    model = BreedingRecord
    template_name = 'health/breeding_list.html'
    context_object_name = 'breeding_records'
    paginate_by = 50

    def get_queryset(self):
        queryset = BreedingRecord.objects.select_related('mare', 'foal').filter(
            mare__is_active=True
        )
        horse = self.request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(mare_id=horse)
        season = self.request.GET.get('season', '')
        if season.isdigit():
            queryset = queryset.filter(coverings__date__year=int(season)).distinct()
        status = self.request.GET.get('status', '')
        if status == 'active':
            queryset = queryset.filter(status__in=BreedingRecord.ACTIVE_STATUSES)
        elif status in BreedingRecord.Status.values:
            queryset = queryset.filter(status=status)
        # Open pregnancies first, soonest foal at the top; closed records
        # follow, newest covering first.
        return queryset.prefetch_related('coverings', 'scans').order_by(
            Case(
                When(status__in=BreedingRecord.ACTIVE_STATUSES, then=Value(0)),
                default=Value(1), output_field=IntegerField(),
            ),
            F('date_foal_due').asc(nulls_last=True),
            '-date_covered',
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        context['today'] = today
        context['horses'] = Horse.objects.filter(is_active=True, sex='mare').order_by('name')
        context['status_filters'] = BREEDING_STATUS_FILTERS
        context['status_filter'] = self.request.GET.get('status', '')
        context['season_filter'] = self.request.GET.get('season', '')
        context['seasons'] = breeding_seasons()
        context['can_edit'] = has_feature_access(self.request.user, 'breeding', LEVEL_FULL)

        # Season at a glance — unfiltered, so the tiles read the same
        # whatever the list below is narrowed to.
        live = BreedingRecord.objects.filter(mare__is_active=True)
        open_records = live.filter(status__in=BreedingRecord.ACTIVE_STATUSES)
        context['summary'] = {
            'in_foal': open_records.filter(status=BreedingRecord.Status.CONFIRMED).count(),
            'awaiting_scan': open_records.filter(status=BreedingRecord.Status.COVERED).count(),
            'due_30': open_records.filter(
                date_foal_due__gte=today, date_foal_due__lte=today + timedelta(days=30),
            ).count(),
            'past_due': open_records.filter(date_foal_due__lt=today).count(),
            'born_this_year': live.filter(
                status=BreedingRecord.Status.BORN, foal_dob__year=today.year,
            ).count(),
        }
        return context


class BreedingRecordCreateView(PopupFormMixin, FeatureAccessMixin, CreateView):
    feature = 'breeding'
    model = BreedingRecord
    form_class = BreedingRecordForm
    template_name = 'health/breeding_form.html'
    success_url = reverse_lazy('breeding_list')

    def get_initial(self):
        initial = super().get_initial()
        horse_id = self.request.GET.get('horse')
        if horse_id:
            initial['mare'] = horse_id
        return initial

    def form_valid(self, form):
        messages.success(self.request, "Breeding record added successfully.")
        return super().form_valid(form)


class BreedingRecordUpdateView(PopupFormMixin, FeatureAccessMixin, UpdateView):
    feature = 'breeding'
    model = BreedingRecord
    form_class = BreedingRecordForm
    template_name = 'health/breeding_form.html'
    success_url = reverse_lazy('breeding_list')

    def form_valid(self, form):
        messages.success(self.request, "Breeding record updated.")
        return super().form_valid(form)


@feature_required('breeding')
def breeding_foaling(request, pk):
    """Record a foaling: create (or link) the foal and close the record as Born.

    Serves the pop-up sheet too (HX-Target: popup-body): the form partial
    alone, 204 + ``popup:saved`` on success.
    """
    from .services import record_foaling

    record = get_object_or_404(BreedingRecord.objects.select_related('mare'), pk=pk)
    in_popup = is_popup_request(request)
    today = timezone.localdate()

    if not record.can_record_foaling:
        messages.info(
            request,
            f"{record.mare.name}'s record with {record.stallion_name} is "
            f"{record.get_status_display().lower()}, so there is no foaling to record.",
        )
        if in_popup:
            return popup_saved_response()
        return redirect('horse_detail', pk=record.mare_id)

    if request.method == 'POST':
        form = FoalingForm(request.POST, record=record)
        if form.is_valid():
            try:
                foal = record_foaling(
                    record,
                    foal_dob=form.cleaned_data['foal_dob'],
                    foal_sex=form.cleaned_data['foal_sex'],
                    foal_colour=form.cleaned_data['foal_colour'],
                    foal_name=form.cleaned_data['foal_name'],
                    foal_microchip=form.cleaned_data['foal_microchip'],
                    foaling_notes=form.cleaned_data['foaling_notes'],
                    existing_foal=form.cleaned_data['existing_foal'],
                    mare_rate_type=form.cleaned_data.get('mare_rate_type'),
                    place_foal=bool(form.cleaned_data.get('place_foal')),
                    foal_rate_type=form.cleaned_data.get('foal_rate_type'),
                )
            except ValidationError as e:
                form.add_error(None, e)
            else:
                messages.success(request, format_html(
                    'Foaling recorded: <a href="{}" class="underline font-semibold">{}</a> '
                    'born {} to {}. <a href="{}?category=foaling" class="underline font-semibold">Add foaling photos</a>',
                    reverse('horse_detail', args=[foal.pk]),
                    foal.name,
                    form.cleaned_data['foal_dob'].strftime('%d %b %Y'),
                    record.mare.name,
                    reverse('horse_photo_add', args=[record.mare.pk]),
                ))
                if in_popup:
                    return popup_saved_response()
                return redirect('horse_detail', pk=foal.pk)
    else:
        initial = {'foal_dob': today}
        if record.foal_sex:
            initial['foal_sex'] = record.foal_sex
        if record.foal_colour:
            initial['foal_colour'] = record.foal_colour
        form = FoalingForm(initial=initial, record=record)

    template = 'health/partials/foaling_form.html' if in_popup else 'health/breeding_foaling.html'
    return render(request, template, {
        'record': record,
        'mare': record.mare,
        'form': form,
        'in_popup': in_popup,
        'today': today,
    })


@feature_required('breeding')
def breeding_scan(request, pk):
    """Record a scan result: confirm the pregnancy, or close it as Barren/Lost.

    Serves the pop-up sheet too (HX-Target: popup-body).
    """
    from .services import record_scan

    record = get_object_or_404(BreedingRecord.objects.select_related('mare'), pk=pk)
    in_popup = is_popup_request(request)
    today = timezone.localdate()

    if not record.is_active_pregnancy:
        messages.info(
            request,
            f"{record.mare.name}'s record with {record.stallion_name} is "
            f"{record.get_status_display().lower()}, so there is no scan to record.",
        )
        if in_popup:
            return popup_saved_response()
        return redirect('horse_detail', pk=record.mare_id)

    if request.method == 'POST':
        form = ScanResultForm(request.POST, record=record)
        if form.is_valid():
            try:
                status = record_scan(
                    record,
                    scan_type=form.cleaned_data['scan_type'],
                    scan_date=form.cleaned_data['scan_date'],
                    result=form.cleaned_data['result'],
                    notes=form.cleaned_data['notes'],
                    vet=form.cleaned_data['vet'],
                )
            except ValidationError as e:
                form.add_error(None, e)
            else:
                label = dict(BreedingRecord.Status.choices)[status]
                messages.success(
                    request,
                    f"Scan recorded for {record.mare.name}: {label.lower()}.",
                )
                if in_popup:
                    return popup_saved_response()
                return redirect('horse_detail', pk=record.mare_id)
    else:
        # The first scan is the 14-day one; once that is in, the next is
        # the heartbeat scan.
        scan_type = (
            ScanResultForm.SCAN_HEARTBEAT if record.date_scanned_14_days
            else ScanResultForm.SCAN_14
        )
        form = ScanResultForm(
            initial={'scan_type': scan_type, 'scan_date': today, 'result': 'in_foal'},
            record=record,
        )

    template = 'health/partials/scan_form.html' if in_popup else 'health/breeding_scan.html'
    return render(request, template, {
        'record': record,
        'mare': record.mare,
        'form': form,
        'in_popup': in_popup,
        'today': today,
    })


@feature_required('breeding')
def breeding_covering_add(request, pk):
    """Add a covering (first, repeat or re-cover) to a breeding record.

    Serves the pop-up sheet too (HX-Target: popup-body).
    """
    from .services import add_covering

    record = get_object_or_404(BreedingRecord.objects.select_related('mare'), pk=pk)
    in_popup = is_popup_request(request)
    today = timezone.localdate()

    if not record.can_add_covering:
        messages.info(
            request,
            f"{record.mare.name}'s record with {record.stallion_name} is "
            f"{record.get_status_display().lower()}; start a new record for another covering.",
        )
        if in_popup:
            return popup_saved_response()
        return redirect('horse_detail', pk=record.mare_id)

    if request.method == 'POST':
        form = CoveringForm(request.POST, record=record)
        if form.is_valid():
            try:
                add_covering(
                    record,
                    date=form.cleaned_data['date'],
                    method=form.cleaned_data['method'],
                    stallion_name=form.cleaned_data['stallion_name'].strip(),
                    vet=form.cleaned_data['vet'],
                    notes=form.cleaned_data['notes'],
                )
            except ValidationError as e:
                form.add_error(None, e)
            else:
                messages.success(
                    request,
                    f"Covering recorded for {record.mare.name} on "
                    f"{form.cleaned_data['date']:%d %b %Y}. "
                    f"Foal due {record.date_foal_due:%d %b %Y}.",
                )
                if in_popup:
                    return popup_saved_response()
                return redirect('horse_detail', pk=record.mare_id)
    else:
        form = CoveringForm(
            initial={'date': today, 'stallion_name': record.stallion_name,
                     'method': record.coverings.order_by('-date').values_list('method', flat=True).first() or ''},
            record=record,
        )

    template = 'health/partials/covering_form.html' if in_popup else 'health/breeding_covering.html'
    return render(request, template, {
        'record': record,
        'mare': record.mare,
        'form': form,
        'in_popup': in_popup,
        'today': today,
    })


@feature_required('breeding')
def breeding_covering_delete(request, pk):
    """Remove a covering added by mistake (POST). The record's dates follow
    the remaining coverings; the last covering cannot be removed."""
    covering = get_object_or_404(Covering.objects.select_related('record__mare'), pk=pk)
    record = covering.record
    if request.method != 'POST':
        return HttpResponseBadRequest("POST required")
    if record.status not in BreedingRecord.ACTIVE_STATUSES and record.status != BreedingRecord.Status.BARREN:
        # A finished record (born, lost): removing a covering moved its
        # covering and due dates after the fact.
        messages.error(request, f"This record is {record.get_status_display().lower()}; its coverings can't be changed.")
    elif record.coverings.count() <= 1:
        messages.error(request, "A record needs at least one covering; edit the date instead.")
    else:
        with transaction.atomic():
            covering.delete()
            record.refresh_from_db()
            # Undoing a re-cover: if a negative scan came after the covering
            # that is now the latest, the mare is barren again (adding the
            # covering had reopened her as Covered).
            if record.status == BreedingRecord.Status.COVERED and record.scans.filter(
                result=PregnancyScan.Result.NOT_IN_FOAL, date__gte=record.date_covered,
            ).exists():
                record.status = BreedingRecord.Status.BARREN
                record.save(update_fields=['status', 'updated_at'])
        messages.success(request, f"Covering on {covering.date:%d %b %Y} removed.")
    return redirect('horse_detail', pk=record.mare_id)


@feature_required('breeding')
def breeding_scan_delete(request, pk):
    """Remove a scan entered by mistake (POST). The status is not rewound;
    use Edit if the outcome needs changing too."""
    scan = get_object_or_404(PregnancyScan.objects.select_related('record__mare'), pk=pk)
    record = scan.record
    if request.method != 'POST':
        return HttpResponseBadRequest("POST required")
    scan.delete()
    # Keep the denormalised positive dates in step with what is left.
    changed = []
    for scan_type, field_name in (
        (PregnancyScan.ScanType.DAY_14, 'date_scanned_14_days'),
        (PregnancyScan.ScanType.HEARTBEAT, 'date_scanned_heartbeat'),
    ):
        latest = record.scans.filter(
            scan_type=scan_type, result__in=('in_foal', 'twins'),
        ).order_by('-date').values_list('date', flat=True).first()
        if getattr(record, field_name) != latest:
            setattr(record, field_name, latest)
            changed.append(field_name)
    if changed:
        record.save(update_fields=changed + ['updated_at'])
    messages.success(request, f"{scan.get_scan_type_display()} on {scan.date:%d %b %Y} removed.")
    return redirect('horse_detail', pk=record.mare_id)


# ─── Foal record: details, weaning, notes ─────────────────────────

def _foal_return(record):
    """Where the foal workflows go back to: the foal's page, else the mare's."""
    return redirect('horse_detail', pk=record.foal_id or record.mare_id)


@feature_required('breeding')
def breeding_foal_edit(request, pk):
    """Edit the foal's birth details (date foaled, sex, colour, microchip,
    notes) on the record and the foal's horse record together."""
    from .services import update_foal_details

    record = get_object_or_404(BreedingRecord.objects.select_related('mare', 'foal'), pk=pk)
    in_popup = is_popup_request(request)
    if record.status != BreedingRecord.Status.BORN:
        messages.info(request, f"{record.mare.name}'s record has no foal yet; use Record foaling first.")
        if in_popup:
            return popup_saved_response()
        return redirect('horse_detail', pk=record.mare_id)

    if request.method == 'POST':
        form = FoalDetailsForm(request.POST, record=record)
        if form.is_valid():
            try:
                update_foal_details(record, **form.cleaned_data)
            except ValidationError as e:
                # A date the foal's stays do not allow (it moved before the
                # new date foaled, for example). The service saved nothing
                # and its message says what to do. Before, this was an
                # error page.
                form.add_error(None, e)
            else:
                messages.success(request, "Foal details updated.")
                if in_popup:
                    return popup_saved_response()
                return _foal_return(record)
    else:
        form = FoalDetailsForm(initial={
            'foal_name': record.foal.name if record.foal else '',
            'foal_dob': record.foal_dob,
            'foal_sex': record.foal_sex or (record.foal.sex if record.foal else ''),
            'foal_colour': record.foal_colour or (record.foal.color if record.foal else ''),
            'foal_microchip': record.foal_microchip,
            'foaling_notes': record.foaling_notes,
        }, record=record)

    template = 'health/partials/foal_details_form.html' if in_popup else 'health/breeding_foal_edit.html'
    return render(request, template, {
        'record': record, 'mare': record.mare, 'foal': record.foal,
        'form': form, 'in_popup': in_popup, 'today': timezone.localdate(),
    })


@feature_required('breeding')
def breeding_wean(request, pk):
    """Wean the foal: date it, optionally move the foal and re-rate the
    mare and foal from that date."""
    from .services import record_weaning

    record = get_object_or_404(BreedingRecord.objects.select_related('mare', 'foal'), pk=pk)
    in_popup = is_popup_request(request)
    today = timezone.localdate()
    if not record.can_wean:
        messages.info(
            request,
            f"{record.mare.name}'s foal "
            f"{'is already weaned' if record.is_weaned else 'has not been born yet'}.",
        )
        if in_popup:
            return popup_saved_response()
        return _foal_return(record)

    if request.method == 'POST':
        form = WeaningForm(request.POST, record=record)
        if form.is_valid():
            try:
                record_weaning(record, **form.cleaned_data)
            except ValidationError as e:
                form.add_error(None, e)
            else:
                foal_name = record.foal.name if record.foal else 'The foal'
                messages.success(
                    request,
                    f"{foal_name} weaned from {record.mare.name} on {form.cleaned_data['weaned_date']:%d %b %Y}.",
                )
                if in_popup:
                    return popup_saved_response()
                return _foal_return(record)
    else:
        form = WeaningForm(initial={'weaned_date': today}, record=record)

    template = 'health/partials/wean_form.html' if in_popup else 'health/breeding_wean.html'
    return render(request, template, {
        'record': record, 'mare': record.mare, 'foal': record.foal,
        'form': form, 'in_popup': in_popup, 'today': today,
    })


def _foal_notes_response(request, record):
    """The notes block, re-rendered after a change (htmx) or a redirect."""
    if request.headers.get('HX-Request') == 'true':
        return render(request, 'health/partials/foal_notes.html', {
            'record': record, 'notes': record.foal_notes.all(),
            'note_form': FoalNoteForm(initial={'date': timezone.localdate()}),
            'can_edit': True, 'today': timezone.localdate(),
        })
    return _foal_return(record)


@feature_required('breeding')
def breeding_foal_note_add(request, pk):
    """Add a dated note on the foal (POST)."""
    record = get_object_or_404(BreedingRecord.objects.select_related('mare', 'foal'), pk=pk)
    if request.method != 'POST':
        return HttpResponseBadRequest("POST required")
    form = FoalNoteForm(request.POST)
    if form.is_valid():
        note = form.save(commit=False)
        note.record = record
        note.save()
        if request.headers.get('HX-Request') != 'true':
            messages.success(request, "Note added.")
    elif request.headers.get('HX-Request') == 'true':
        return render(request, 'health/partials/foal_notes.html', {
            'record': record, 'notes': record.foal_notes.all(),
            'note_form': form, 'can_edit': True, 'today': timezone.localdate(),
        })
    else:
        messages.error(request, "The note wasn't saved: " + '; '.join(
            f'{field}: {errs[0]}' for field, errs in form.errors.items()
        ))
    return _foal_notes_response(request, record)


@feature_required('breeding')
def breeding_foal_note_delete(request, pk):
    """Remove a foal note (POST)."""
    note = get_object_or_404(FoalNote.objects.select_related('record__mare'), pk=pk)
    record = note.record
    if request.method != 'POST':
        return HttpResponseBadRequest("POST required")
    note.delete()
    return _foal_notes_response(request, record)


# ─── Quick-add vet (HTMX) ───────────────────────────────────────────

@feature_required('health')
def quick_add_vet(request):
    """Create a ServiceProvider (vet) inline and return an <option> element."""
    if request.method != 'POST':
        return HttpResponseBadRequest("POST required")
    name = request.POST.get('vet_name', '').strip()
    if not name:
        return HttpResponseBadRequest("Name is required")
    from billing.models import ServiceProvider
    provider = ServiceProvider.objects.create(
        name=name,
        provider_type='vet',
    )
    html = format_html(
        '<option value="{}" selected>{} (Veterinarian)</option>',
        provider.pk,
        provider.name,
    )
    return HttpResponse(html)
