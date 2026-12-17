"""Owners, Import owners: the pages of the import tool (core/owner_import.py).

Only an Administrator: the file is personal data. The checked rows wait
in the person's session between Check and Import, and are removed from it
at Import or Cancel. The file itself is not kept.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .. import audit, mfa, owner_import
from ..csv_export import csv_response
from ..models import AuditEvent, OwnerImport

SESSION_KEY = 'cgate_owner_import'


def _administrators_only(request):
    if not mfa.is_administrator(request.user):
        raise Http404


def _rows_from_session(request):
    data = request.session.get(SESSION_KEY)
    if not data:
        return None, ''
    rows = [owner_import.Row(number=r['number'], values=r['values'], problems=r['problems'],
                             status=r['status']) for r in data['rows']]
    return rows, data.get('file_name', '')


@login_required
def owner_import_page(request):
    _administrators_only(request)
    rows, file_name = _rows_from_session(request)
    unknown = []
    if request.method == 'POST' and request.FILES.get('file'):
        upload = request.FILES['file']
        try:
            if upload.size > owner_import.MAX_BYTES:
                raise owner_import.ImportError_('The file is larger than 2 MB. Split it into smaller files.')
            rows, unknown = owner_import.read(upload.read())
        except owner_import.ImportError_ as error:
            messages.error(request, str(error))
            return redirect('owner_import')
        owner_import.check(rows)
        file_name = upload.name
        request.session[SESSION_KEY] = {
            'file_name': file_name,
            'rows': [{'number': r.number, 'values': r.values, 'problems': r.problems, 'status': r.status}
                     for r in rows],  # check() runs again before anything is saved
        }
    elif rows is not None:
        owner_import.check(rows)  # the yard may have changed since the file was read
    counts = {}
    for row in rows or []:
        counts[row.status] = counts.get(row.status, 0) + 1
    return render(request, 'owners/owner_import.html', {
        'rows': rows,
        'file_name': file_name,
        'unknown': unknown,
        'counts': counts,
        'columns': owner_import.COLUMNS,
        'batches': OwnerImport.objects.all()[:10],
        'undo_days': owner_import.UNDO_DAYS,
    })


@login_required
@require_POST
def owner_import_save(request):
    _administrators_only(request)
    rows, file_name = _rows_from_session(request)
    if rows is None:
        messages.error(request, 'Upload the file again: the checked rows are not here any more.')
        return redirect('owner_import')
    batch = owner_import.save(rows, user=request.user, file_name=file_name)
    filled = sum(1 for row in rows if row.status == 'fill')
    request.session.pop(SESSION_KEY, None)
    audit.record(
        AuditEvent.Action.OWNERS_IMPORTED, request=request,
        detail=f'{len(batch.owner_ids)} owners from {file_name or "a file"}; {filled} filled in.',
    )
    text = f'{len(batch.owner_ids)} owners imported.'
    if filled:
        text += f' {filled} owners in the yard got their missing details.'
    messages.success(request, text)
    return redirect('owner_import')


@login_required
@require_POST
def owner_import_cancel(request):
    _administrators_only(request)
    request.session.pop(SESSION_KEY, None)
    return redirect('owner_import')


@login_required
@require_POST
def owner_import_undo(request, pk):
    _administrators_only(request)
    batch = get_object_or_404(OwnerImport, pk=pk)
    if not owner_import.can_undo(batch):
        messages.error(request, f'This import cannot be undone: it is undone already, or older than {owner_import.UNDO_DAYS} days.')
        return redirect('owner_import')
    deleted, kept = owner_import.undo(batch)
    audit.record(
        AuditEvent.Action.OWNER_IMPORT_UNDONE, request=request,
        detail=f'{deleted} owners deleted from {batch.file_name or "a file"}; {len(kept)} kept (they have records).',
    )
    text = f'{deleted} owners deleted.'
    if kept:
        text += f' {len(kept)} kept, because they have records now: {", ".join(kept[:5])}.'
    messages.success(request, text)
    return redirect('owner_import')


@login_required
def owner_import_template(request):
    _administrators_only(request)
    return csv_response('owners-template', owner_import.COLUMNS, [])
