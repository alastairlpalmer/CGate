"""Owners, Import from Yardman: the pages of the Yardman import
(core/yardman_import.py, docs/YARDMAN_IMPORT_PLAN.md).

Only an Administrator: the files are personal data. What was read from
the files waits in a checked batch row until Import or Cancel. The files
themselves are not kept.
"""

from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django_htmx.http import HttpResponseClientRefresh

from .. import audit, mfa, switching
from .. import yardman_import as importer
from ..models import AuditEvent, Horse, YardmanImport

SESSION_KEY = 'cgate_yardman_import'
# A checked batch that nobody imported or cancelled is deleted after this.
CHECKED_KEPT_FOR = timedelta(days=1)


def _administrators_only(request):
    if not mfa.is_administrator(request.user):
        raise Http404


def _checked_batch(request):
    pk = request.session.get(SESSION_KEY)
    if not pk:
        return None
    return YardmanImport.objects.filter(
        pk=pk, status=YardmanImport.Status.CHECKED, created_by=request.user,
    ).first()


def _remove_old_checked():
    YardmanImport.objects.filter(
        status=YardmanImport.Status.CHECKED, created_at__lt=timezone.now() - CHECKED_KEPT_FOR,
    ).delete()


@login_required
def yardman_import_page(request):
    _administrators_only(request)
    _remove_old_checked()
    if request.method == 'POST':
        uploads = request.FILES.getlist('files')
        try:
            if any(upload.size > importer.MAX_BYTES for upload in uploads):
                raise importer.ImportError_('A file is larger than 2 MB.')
            data = importer.read_files([(upload.name, upload.read()) for upload in uploads])
        except importer.ImportError_ as error:
            messages.error(request, str(error))
            return redirect('yardman_import')
        old = _checked_batch(request)
        if old is not None:
            old.delete()
        batch = YardmanImport.objects.create(
            created_by=request.user, files=data['files'], data=data,
            corrections={'away': importer.AWAY_STAY},
        )
        request.session[SESSION_KEY] = batch.pk
        return redirect('yardman_import')
    return _page(request)


def _page(request, **extra):
    batch = _checked_batch(request)
    batches = list(YardmanImport.objects.exclude(status=YardmanImport.Status.CHECKED)[:10])
    importing = next((b for b in batches if b.status == YardmanImport.Status.IMPORTING), None)
    for item in batches:
        item.can_undo = importer.can_undo(item)
    plan = importer.build(batch.data, batch.corrections) if batch else None
    return render(request, 'owners/yardman_import.html', {
        'switch': switching.state(request),
        'to_check': _to_check(batches),
        'hidden': switching.is_hidden(),
        'batch': batch,
        'importing': importing,
        'plan': plan,
        'counts': plan.counts if plan else {},
        'labels': [label for _kind, _columns, label in importer.KINDS][::-1],
        'batches': batches,
        'undo_days': importer.UNDO_DAYS,
        'away_stay': importer.AWAY_STAY,
        'away_left': importer.AWAY_LEFT,
        **extra,
    })


def _to_check(batches):
    """The horses of the last import that have something to check, with
    the problems, while they are in the yard."""
    last = next((b for b in batches if b.status == YardmanImport.Status.IMPORTED), None)
    if last is None:
        return []
    problems = {horse_id: items for horse_id, items in last.made.get('to_check', [])}
    horses = Horse.objects.filter(pk__in=problems).order_by('name')
    return [(horse, problems[horse.pk]) for horse in horses]


@login_required
@require_POST
def yardman_switch_choose(request):
    """ "Finish" or "We do not use Yardman" (hide), or Settings, "Show"."""
    _administrators_only(request)
    choice = request.POST.get('choice')
    if choice == switching.DONE:
        switching.choose(switching.DONE)
        messages.success(request, 'Import from Yardman is hidden. You can open it again from Settings, Data.')
    elif choice == switching.SHOWN:
        switching.choose(switching.SHOWN)
        messages.success(request, 'Import from Yardman shows again on the dashboard, Horses and Owners.')
    next_url = request.POST.get('next', '')
    if next_url == 'app_settings':
        return redirect(reverse('app_settings') + '#data')
    if next_url == 'yardman_import':
        return redirect('yardman_import')
    return redirect('dashboard')


@login_required
@require_POST
def yardman_import_correct(request):
    """The person's changes on the check page: sites, fields, rates, and
    what an "Away (temp)" horse becomes."""
    _administrators_only(request)
    batch = _checked_batch(request)
    if batch is None:
        messages.error(request, 'Upload the files again: the checked files are not here any more.')
        if request.htmx:
            return HttpResponseClientRefresh()
        return redirect('yardman_import')
    corrections = dict(batch.corrections)
    away = request.POST.get('away')
    if away in (importer.AWAY_STAY, importer.AWAY_LEFT):
        corrections['away'] = away
    if request.POST.get('gone_shown'):
        corrections['gone'] = bool(request.POST.get('gone'))
    if request.POST.get('updates_shown'):
        corrections['updates'] = bool(request.POST.get('updates'))
    billed_from = importer.parse_date(request.POST.get('billed_from', ''))
    if billed_from:
        corrections['billed_from'] = billed_from.isoformat()
    locations = dict(corrections.get('locations', {}))
    for raw in request.POST.getlist('location'):
        site = request.POST.get(f'site:{raw}', '').strip()
        name = request.POST.get(f'name:{raw}', '').strip()
        if site and name:
            locations[raw] = [site[:100], name[:200]]
    corrections['locations'] = locations
    rates = dict(corrections.get('rates', {}))
    problems = []
    for key in request.POST.getlist('rate'):
        name = request.POST.get(f'rate_name:{key}', '').strip()
        value = request.POST.get(f'rate_value:{key}', '').strip().lstrip('£')
        merge_into = request.POST.get(f'rate_merge:{key}', '')
        if '|' in merge_into:
            # "Merge into" another rate with the same name: its name and price.
            name, value = merge_into.rsplit('|', 1)
        try:
            if not name or float(value) < 0 or float(value) > 100000:
                raise ValueError
        except ValueError:
            problems.append(name or key.split('|')[0])
            continue
        rates[key] = [name[:100], value]
    corrections['rates'] = rates
    batch.corrections = corrections
    batch.save(update_fields=['corrections'])
    error = (f'These rates are not changed, because the daily rate is not a number: {", ".join(problems)}.'
             if problems else None)
    if request.htmx:
        # Saved on each change (hx-trigger="change"): the check part of the
        # page comes back with the new numbers.
        return _page(request, correct_saved=True, correct_error=error)
    if error:
        messages.error(request, error)
    else:
        messages.success(request, 'Changes saved. Nothing is imported yet.')
    return redirect('yardman_import')


@login_required
@require_POST
def yardman_import_save(request):
    _administrators_only(request)
    batch = _checked_batch(request)
    if batch is None:
        messages.error(request, 'Upload the files again: the checked files are not here any more.')
        return redirect('yardman_import')
    if importer.runs_in_background(importer.build(batch.data, batch.corrections)):
        from ..tasks import run_yardman_import

        YardmanImport.objects.filter(pk=batch.pk).update(status=YardmanImport.Status.IMPORTING)
        request.session.pop(SESSION_KEY, None)
        run_yardman_import.delay(batch.pk, request.user.pk)
        messages.info(request, 'The import runs in the background. This page shows when it is done.')
        return redirect('yardman_import')
    importer.save(batch, user=request.user)
    request.session.pop(SESSION_KEY, None)
    counts = batch.counts
    audit.record(AuditEvent.Action.YARDMAN_IMPORTED, request=request, detail=importer.audit_detail(batch))
    messages.success(
        request,
        f'Imported: {counts.get("horses", 0)} horses, {counts.get("owners", 0)} new owners, '
        f'{counts.get("locations", 0)} new locations, {counts.get("rate_types", 0)} new rates and '
        f'{counts.get("placements", 0)} stays.'
        + (f' {counts["updates"]} horses in the yard updated.' if counts.get('updates') else '')
        + (f' {counts["gone"]} of the horses are past horses (they have gone).' if counts.get('gone') else ''),
    )
    return redirect('yardman_import')


@login_required
@require_POST
def yardman_import_cancel(request):
    _administrators_only(request)
    batch = _checked_batch(request)
    if batch is not None:
        batch.delete()
    request.session.pop(SESSION_KEY, None)
    return redirect('yardman_import')


@login_required
@require_POST
def yardman_import_undo(request, pk):
    _administrators_only(request)
    batch = get_object_or_404(YardmanImport, pk=pk)
    if not importer.can_undo(batch):
        messages.error(request, f'This import cannot be undone: it is undone already, or older than {importer.UNDO_DAYS} days.')
        return redirect('yardman_import')
    deleted, kept = importer.undo(batch)
    audit.record(
        AuditEvent.Action.YARDMAN_IMPORT_UNDONE, request=request,
        detail=(f'{deleted["horses"]} horses and {deleted["owners"]} owners deleted; '
                f'{len(kept)} records kept (they have other records now).')[:500],
    )
    text = f'Import undone: {deleted["horses"]} horses and {deleted["owners"]} owners deleted.'
    if deleted.get('moves'):
        text += f' {deleted["moves"]} horses in the yard are back as they were before.'
    if kept:
        text += f' {len(kept)} kept, because they have other records now: {", ".join(kept[:5])}.'
    messages.success(request, text)
    return redirect('yardman_import')
