"""Bulk add: the same training for many horses, from the bulk bar.

The bar sends ``action_type=training`` to health's bulk views, which pass
the request here before their own form lookup (docs/TRAINING_MODULE_PLAN.md,
6, "Bulk actions"). This keeps the training form, its rules and its save in
the training app.
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import render

from core.models import Horse
from core.permissions import LEVEL_FULL, has_feature_access
from core.views._popup import popup_saved_response

from .access import training_on
from .board import horse_defaults
from .forms import BulkActivityForm, parse_who
from .models import Activity, Rider

TEMPLATE = 'training/partials/bulk_form.html'


def _horse_ids(data):
    """Numeric ``horse_ids``, in order and de-duplicated."""
    return list(dict.fromkeys(i for i in data.getlist('horse_ids') if i.isdigit()))


def _check(request):
    if not training_on():
        raise Http404("Training is switched off.")
    if not has_feature_access(request.user, 'training', LEVEL_FULL):
        raise PermissionDenied


def _context(form, horse_ids):
    horses = Horse.objects.filter(pk__in=horse_ids).order_by('name').only('pk', 'name', 'is_active')
    return {
        'form': form,
        'horse_ids': horse_ids,
        'horse_names': [h.name for h in horses if h.is_active],
        'skipped_names': [h.name for h in horses if not h.is_active],
        'initial_status': form['status'].value() or Activity.Status.DONE,
    }


def bulk_form(request):
    _check(request)
    horse_ids = _horse_ids(request.GET)
    return render(request, TEMPLATE, _context(BulkActivityForm(), horse_ids))


def bulk_apply(request):
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')
    _check(request)
    horse_ids = _horse_ids(request.POST)
    if not horse_ids:
        return HttpResponseBadRequest('Invalid request')
    form = BulkActivityForm(request.POST)
    if not form.is_valid():
        return render(request, TEMPLATE, _context(form, horse_ids))

    horses = list(Horse.objects.filter(pk__in=horse_ids).order_by('name'))
    active = [h for h in horses if h.is_active]
    skipped = [h.name for h in horses if not h.is_active]
    data = form.cleaned_data
    defaults = horse_defaults([h.pk for h in active])
    chosen_rider, chosen_owner = parse_who(data.get('who') or '')
    made = []
    with transaction.atomic():
        for horse in active:
            own = defaults.get(horse.pk, {})
            if data.get('who'):
                rider, is_owner = chosen_rider, chosen_owner
            else:   # no rider chosen: each horse takes its usual rider (R5)
                rider_id, is_owner = own.get('rider_id'), own.get('rider_is_owner', False)
                rider = None
                if rider_id:
                    rider = Rider.objects.filter(pk=rider_id).first()
            activity = Activity(
                horse=horse,
                date=data['date'],
                work_type=data['work_type'],
                status=data['status'],
                reason=data.get('reason') or '',
                minutes=data.get('minutes'),
                effort=data.get('effort'),
                venue=data.get('venue'),
                rider=rider,
                rider_is_owner=is_owner,
                gear=data.get('gear') or own.get('gear', ''),
                notes=data.get('notes') or '',
                instructions=data.get('instructions') or '',
                rating=data.get('rating'),
                source=Activity.Source.BULK,
                created_by=request.user,
                updated_by=request.user,
            )
            if activity.minutes is None and activity.status != Activity.Status.NOT_DONE:
                activity.minutes = activity.work_type.default_minutes
            activity.save()
            made.append(activity)
        from . import charges
        counts = charges.sync(made)     # phase 5: a Done priced session makes a charge

    if active:
        count = len(active)
        messages.success(
            request,
            f"Recorded {data['work_type'].name} for {count} horse{'s' if count != 1 else ''}"
            f" on {data['date']:%a} {data['date'].day} {data['date']:%b}"
            f" ({Activity.Status(data['status']).label.lower()}).",
        )
    charges.warn_no_owner(request, counts['no_owner'])
    if skipped:
        messages.warning(request, f"Not recorded, as they have left the yard: {', '.join(skipped)}.")
    return popup_saved_response()
