"""Bulk invoices: the list, the run, and the check of each draft.
The rules are in bulk.py and checking.py."""

from datetime import date

from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.models import BillingBusiness, Owner
from core.permissions import LEVEL_FULL, feature_required, has_feature_access

from . import bulk, businesses, checking
from .models import BulkInvoiceRun, Invoice
from .tasks import make_bulk_drafts
from .utils import group_line_items_by_horse


def _day(value):
    try:
        return date.fromisoformat(value or '')
    except ValueError:
        return None


def _business_choices():
    others = businesses.others()
    if not others:
        return []
    return [(businesses.MAIN, businesses.name_of(None)), *((str(b.pk), str(b)) for b in others)]


@feature_required('invoices')
def bulk_invoices(request):
    """Choose the last day. The list loads after the page (bulk_list): it
    works out the livery of every client."""
    if request.method == 'POST':
        return _start(request)
    until = _day(request.GET.get('until')) or bulk.default_until()
    problem = bulk.why_not_until(until)
    return render(request, 'invoicing/bulk/page.html', {'until': until, 'problem': problem})


def _start(request):
    rows = list(dict.fromkeys(request.POST.getlist('row')))
    until = _day(request.POST.get('until')) or bulk.default_until()
    if not rows:
        messages.error(request, 'Tick at least one client.')
        return redirect(f"{reverse('bulk_invoices')}?until={until.isoformat()}")
    run = BulkInvoiceRun.objects.create(until=until, rows=rows, created_by=request.user)
    if getattr(settings, 'INVOICE_SEND_ASYNC', False):
        make_bulk_drafts.delay(run.pk)
    else:
        make_bulk_drafts(run.pk)
    return redirect(f"{reverse('invoice_check')}?run={run.pk}")


@feature_required('invoices')
def bulk_list(request):
    until = _day(request.GET.get('until')) or bulk.default_until()
    if bulk.why_not_until(until):
        return redirect('bulk_invoices')
    clients = bulk.find_clients(until)
    return render(request, 'invoicing/bulk/_list.html', {
        'until': until,
        'clients': [c for c in clients if c.rows],
        'look': [c for c in clients if not c.rows and c.look],
        'nothing': [c for c in clients if not c.rows and not c.look],
        'business_choices': _business_choices(),
        'xero': _xero_state(),
        'can_edit_owner': has_feature_access(request.user, 'owners', LEVEL_FULL),
    })


def _xero_state():
    """How complete the invoices from Xero are, or None without Xero."""
    from xero_integration.models import XeroConnection

    accounts = XeroConnection.connected()
    if not accounts:
        return None
    read = [a.found_read_at for a in accounts]
    return {
        'read_at': min(read) if all(read) else None,
        'unmatched': sorted({name for a in accounts for name in a.unmatched_names or []}),
    }


@feature_required('invoices')
def bulk_row(request):
    """One row again, with the days or the business that staff chose."""
    context = {'until': _day(request.GET.get('until')) or bulk.default_until(), 'business_choices': _business_choices()}
    try:
        owner, horse, start, end, with_charges, business = bulk.read_key(request.GET.get('key'))
        context['row'] = row = bulk.price(owner, horse, start, end, with_charges, business)
        try:
            row = bulk.price(
                owner, horse, _day(request.GET.get('start')) or start, _day(request.GET.get('end')) or end,
                with_charges, businesses.from_choice(request.GET.get('business') or row.business_choice))
        except (bulk.RowRefused, BillingBusiness.DoesNotExist) as refused:
            context['error'] = str(refused) or 'Choose a business.'
        row.changed = 'error' not in context
        bulk.add_warnings(row, bulk.Client(owner, [], xero_invoices=list(owner.xero_found_invoices.all()[:12])))
        context['row'] = row
    except bulk.RowRefused as refused:
        # The list is old: the days are billed now, or the client is gone.
        context = {'gone': str(refused)}
    return render(request, 'invoicing/bulk/_row.html', context)


@feature_required('invoices')
@require_POST
def bulk_billed_until(request, owner_pk):
    """Save "Already billed until" for a client, and show their rows again."""
    owner = get_object_or_404(Owner.objects.select_related('business'), pk=owner_pk)
    can_edit = has_feature_access(request.user, 'owners', LEVEL_FULL)
    value, error = request.POST.get('billed_until', '').strip(), ''
    if not can_edit:
        error = 'You need full access to Owners to change this.'
    elif value and _day(value) is None:
        error = 'Enter a date.'
    else:
        owner.billed_until = _day(value)
        owner.save(update_fields=['billed_until', 'updated_at'])
    until = _day(request.POST.get('until')) or bulk.default_until()
    return render(request, 'invoicing/bulk/_client.html', {
        'client': bulk.client_for(owner, until), 'until': until, 'business_choices': _business_choices(),
        'can_edit_owner': can_edit, 'billed_error': error,
    })


# ── Check the drafts ──────────────────────────────────────────────────

def _run_of(request):
    pk = request.GET.get('run') or request.POST.get('run') or ''
    return BulkInvoiceRun.objects.filter(pk=pk).first() if pk.isdigit() else None


def _drafts(run):
    """The drafts to check: of one run, or every draft."""
    drafts = checking.drafts()
    return drafts if run is None else drafts.filter(pk__in=run.invoice_ids)


def _list_address(run):
    return reverse('invoice_check') + (f'?run={run.pk}' if run else '')


@feature_required('invoices')
def invoice_check(request):
    """The drafts with their marks, and the button that sends the checked ones."""
    run = _run_of(request)
    if run and not run.is_done:
        template = 'invoicing/bulk/_progress.html' if request.GET.get('progress') else 'invoicing/bulk/check_list.html'
        return render(request, template, {'run': run, 'running': True, 'made': len(run.results)})
    if request.GET.get('progress'):
        # The run is done: the page loads again.
        response = render(request, 'invoicing/bulk/_progress.html', {'run': run, 'made': len(run.results) if run else 0})
        response['HX-Redirect'] = _list_address(run)
        return response
    drafts = list(_drafts(run).prefetch_related('line_items'))
    for draft in drafts:
        draft.changes = checking.changes(draft)
    ready = [d for d in drafts if d.checked_at and not d.changes and not d.is_send_queued]
    return render(request, 'invoicing/bulk/check_list.html', {
        'run': run, 'drafts': drafts,
        'checked': sum(1 for d in drafts if d.checked_at),
        'next': next((d for d in drafts if not d.checked_at), None),
        'ready': [d for d in ready if d.owner.billing_email],
        'no_email': [d for d in ready if not d.owner.billing_email],
        'ready_total': sum(d.total for d in ready if d.owner.billing_email),
        'list_address': _list_address(run),
    })


@feature_required('invoices')
def invoice_check_one(request, pk):
    """One draft: look, correct, then "Checked, next"."""
    run = _run_of(request)
    invoice = get_object_or_404(Invoice.objects.select_related('owner', 'horse', 'business'), pk=pk)
    if invoice.status != Invoice.Status.DRAFT:
        messages.info(request, f'{invoice.invoice_number} is not a draft any more.')
        return redirect(_list_address(run))
    if request.method == 'POST':
        return _act(request, run, invoice)

    drafts = list(_drafts(run).values_list('pk', 'checked_at'))
    order = [i for i, _ in drafts]
    place = order.index(invoice.pk) if invoice.pk in order else 0
    lines = invoice.line_items.select_related('horse', 'placement', 'charge').order_by('line_type', 'description')
    problem = checking.why_not(invoice)
    return render(request, 'invoicing/bulk/check_one.html', {
        'run': run, 'invoice': invoice, 'horse_groups': group_line_items_by_horse(lines),
        'number': place + 1, 'count': len(order),
        'checked': sum(1 for _, at in drafts if at),
        'before': order[place - 1] if place else None,
        'after': order[place + 1] if place + 1 < len(order) else None,
        'changes': checking.changes(invoice), 'problem': problem,
        'xero_invoices': invoice.owner.xero_found_invoices.filter(
            date__gte=invoice.period_start).select_related('business')[:6],
        'business_choices': [] if problem or businesses.why_not(invoice) else _business_choices(),
        'business_choice': str(invoice.business_id or businesses.MAIN),
        'credit_used': invoice.amount_paid, 'balance_due': invoice.balance_due,
        'list_address': _list_address(run),
        'can_delete': invoice.can_be_deleted,
    })


def _act(request, run, invoice):
    here = reverse('invoice_check_one', args=[invoice.pk]) + (f'?run={run.pk}' if run else '')
    action = request.POST.get('action')
    if action == 'checked':
        if checking.changes(invoice):
            messages.error(request, 'This draft is out of date. Select "Update draft", look at it again, then mark it as checked.')
            return redirect(here)
        checking.mark(invoice)
        return redirect(_next_address(run, invoice))
    if action == 'not_checked':
        checking.mark(invoice, checked=False)
        return redirect(here)
    if action == 'notes':
        Invoice.objects.filter(pk=invoice.pk, status=Invoice.Status.DRAFT).update(notes=request.POST.get('notes', '').strip())
        messages.success(request, 'Notes saved.')
        return redirect(here)
    if action in ('dates', 'update'):
        start, end = _day(request.POST.get('start')), _day(request.POST.get('end'))
        if action == 'dates' and not (start and end):
            messages.error(request, 'Enter the first day and the last day.')
            return redirect(here)
        try:
            changed = checking.rebuild(invoice, *((start, end) if action == 'dates' else ()))
        except checking.RebuildRefused as refused:
            messages.error(request, f'Nothing changed. {refused}')
        else:
            messages.success(request, f'{changed.invoice_number} is now {bulk.gbp(changed.total)}, '
                                      f'{bulk.day(changed.period_start)} to {bulk.day(changed.period_end)}.')
        return redirect(here)
    if action == 'business':
        try:
            businesses.change_business(invoice, businesses.from_choice(request.POST.get('business')))
        except (businesses.BusinessChangeRefused, BillingBusiness.DoesNotExist) as refused:
            messages.error(request, str(refused) or 'Choose a business.')
        else:
            messages.success(request, f'This draft is now {invoice.invoice_number}, from {businesses.name_of(invoice.business)}.')
        return redirect(here)
    if action == 'delete':
        blocker = invoice.deletion_blocker
        if blocker:
            messages.error(request, blocker)
            return redirect(here)
        after, number = _next_address(run, invoice), invoice.invoice_number
        with transaction.atomic():
            invoice.release_extra_charges()
            invoice.delete()
        messages.success(request, f'Draft {number} deleted. Its days and charges are not billed.')
        return redirect(after)
    messages.error(request, 'Unknown action.')
    return redirect(here)


def _next_address(run, invoice):
    """The next draft that nobody checked, after this one and then from the
    start. The list when each one is checked."""
    waiting = _drafts(run).exclude(pk=invoice.pk).filter(checked_at=None)
    key = (invoice.owner.name, invoice.owner_id, invoice.period_start, invoice.pk)
    later = waiting.filter(
        Q(owner__name__gt=key[0])
        | Q(owner__name=key[0], owner_id__gt=key[1])
        | Q(owner_id=key[1], period_start__gt=key[2])
        | Q(owner_id=key[1], period_start=key[2], pk__gt=key[3])
    ).first() or waiting.first()
    if later is None:
        return _list_address(run)
    return reverse('invoice_check_one', args=[later.pk]) + (f'?run={run.pk}' if run else '')
