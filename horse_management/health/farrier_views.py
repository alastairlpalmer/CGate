"""Views for the farrier page (docs/FARRIER_PAGE_PLAN.md, section 5).

Step 2 built the gate and the scoped pages. Step 3 adds Today's visit:
the horse list (due first, search, location filter) and the price panel
that records a line. Step 4 adds Finish visit, which bills every line
and sends the farrier and the yard a summary. Step 5 adds My prices (add,
edit, hide) and same-day changes to a finished visit. Every view here is wrapped in ``provider_page`` and
reads data only through the scoped helpers in ``health.farrier``.
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.formats import date_format
from django.views.decorators.http import require_POST

from core.models import Horse

from . import farrier
from .farrier import LineError, provider_page
from .models import FarrierVisit


def _open_panel(horse, prices):
    """Give the open horse its "Work done" tiles and its Cost value."""
    horse.choices, horse.cost_value = farrier.work_choices(prices, horse)


def _list_context(request, provider, open_pk=None):
    search = request.GET.get('q', '').strip()[:100]
    on_list, results = farrier.today_rows(provider, search=search, extra_pk=open_pk)
    prices = list(farrier.price_list(provider))
    for horse in on_list + results:
        if horse.pk == open_pk:
            _open_panel(horse, prices)
    return {
        'provider': provider,
        'visit': farrier.open_visit(provider),
        # A visit left open on an earlier day: the page says so.
        'earlier_visit': farrier.earlier_open_visit(provider),
        'list_horses': on_list,
        'results': results,
        'search': search,
        'open_pk': open_pk,
    }


@provider_page
def today(request):
    """Today's visit: the farrier's main screen.

    Only the yard's list for today and the horses already added are
    shown. Every other horse is found with the search box; an HTMX
    search gets only the results. ``?open=<horse id>`` opens that horse's
    panel without script.
    """
    provider = request.provider
    open_pk = request.GET.get('open')
    open_pk = int(open_pk) if open_pk and open_pk.isdigit() else None
    context = _list_context(request, provider, open_pk=open_pk)
    if getattr(request, 'htmx', False):
        return render(request, 'farrier/_search_results.html', context)
    return render(request, 'farrier/today.html', context)


def _active_horse(pk):
    return get_object_or_404(Horse, pk=pk, is_active=True)


def _row_response(request, provider, horse_pk, *, open_panel=False, error='', saved=''):
    """One horse row, plus the visit counter swapped out of band."""
    due, others = farrier.horse_rows(provider)
    horse = next((h for h in due + others if h.pk == horse_pk), None)
    if horse is None:
        return redirect('farrier:today')
    if open_panel:
        _open_panel(horse, list(farrier.price_list(provider)))
    return render(request, 'farrier/_horse_row_response.html', {
        'provider': provider,
        'horse': horse,
        'open_pk': horse.pk if open_panel else None,
        'error': error,
        'saved': saved,
        'visit': farrier.open_visit(provider),
    })


@provider_page
def horse_panel(request, pk):
    """Open (or, with ?close=1, close) one horse's panel."""
    provider = request.provider
    horse = _active_horse(pk)
    open_panel = request.GET.get('close') != '1'
    if not getattr(request, 'htmx', False):
        url = reverse('farrier:today')
        return redirect(f'{url}?open={horse.pk}#horse-{horse.pk}' if open_panel else url)
    return _row_response(request, provider, horse.pk, open_panel=open_panel)


def _chosen_work(request, provider):
    """``(item, work_done)`` from the "Work done" tiles.

    A tile posts ``choice`` as ``item:<price id>`` or ``work:<work type>``.
    The older ``item`` and ``work_done`` fields still work.
    """
    choice = request.POST.get('choice', '')
    item_pk = request.POST.get('item', '')
    work_done = request.POST.get('work_done') or None
    if choice.startswith('item:'):
        item_pk = choice[5:]
    elif choice.startswith('work:'):
        work_done = choice[5:] or None
    item = farrier.get_price(provider, int(item_pk)) if item_pk.isdigit() else None
    return item, work_done


@provider_page
@require_POST
def horse_add(request, pk):
    """Save this horse: work done, cost and notes, in one form.

    With no work chosen and no cost, a note is saved on its own, with no
    work and no charge (as ``horse_note``).
    """
    provider = request.provider
    horse = _active_horse(pk)
    item, work_done = _chosen_work(request, provider)
    price = request.POST.get('price', '').strip() or None
    note = request.POST.get('note', '')
    error = saved = ''
    earlier = None
    try:
        if item is None and work_done is None and price is None:
            if not note.strip():
                raise LineError("Choose the work done, or write a note.")
            farrier.add_note(provider, request.user, horse, note)
            saved = 'Note saved. No charge.'
        else:
            line = farrier.record_line(
                provider, request.user, horse,
                item=item, work_done=work_done, price=price, note=note,
            )
            earlier = line.earlier_visit
    except LineError as exc:
        error = str(exc)
    if earlier is not None:
        # A visit left open on an earlier day was finished first. Every row
        # on the page showed that visit's lines, so load the page again.
        messages.info(
            request,
            f"Your visit of {date_format(earlier.date, 'j M')} was not finished. It is finished now, "
            f"and the yard has it. {horse.name} is on today's visit.",
        )
        url = f"{reverse('farrier:today')}#horse-{horse.pk}"
        if getattr(request, 'htmx', False):
            from django_htmx.http import HttpResponseClientRedirect
            return HttpResponseClientRedirect(url)
        return redirect(url)
    if getattr(request, 'htmx', False):
        return _row_response(request, provider, horse.pk, open_panel=bool(error or saved), error=error, saved=saved)
    if error:
        messages.error(request, f"{horse.name}: {error}")
        return redirect(f"{reverse('farrier:today')}?open={horse.pk}#horse-{horse.pk}")
    if saved:
        messages.success(request, f"{horse.name}: {saved}")
    return redirect(f"{reverse('farrier:today')}#horse-{horse.pk}")


@provider_page
@require_POST
def horse_remove(request, pk):
    """Take this horse off today's visit."""
    provider = request.provider
    horse = _active_horse(pk)
    error = ''
    try:
        farrier.remove_line(provider, horse)
    except LineError as exc:
        error = str(exc)
    if getattr(request, 'htmx', False):
        return _row_response(request, provider, horse.pk, open_panel=bool(error), error=error)
    if error:
        messages.error(request, f"{horse.name}: {error}")
    return redirect(f"{reverse('farrier:today')}#horse-{horse.pk}")


@provider_page
@require_POST
def visit_finish(request):
    """Finish visit: bill every line and send the summaries.

    A second tap (or a slow network resending) finds no open visit and
    goes to the last finished visit instead of billing again.
    """
    provider = request.provider
    try:
        result = farrier.finish_visit(provider, request.user)
    except LineError as exc:
        messages.error(request, str(exc))
        return redirect('farrier:today')
    if result is None:
        last = farrier.visits(provider).filter(status='finished').first()
        if last is None:
            return redirect('farrier:today')
        return redirect(f"{reverse('farrier:visit_detail', args=[last.pk])}?done=1")
    visit, _ = result
    url = f"{reverse('farrier:visit_detail', args=[visit.pk])}?done=1"
    if getattr(request, 'htmx', False):
        from django_htmx.http import HttpResponseClientRedirect
        return HttpResponseClientRedirect(url)
    return redirect(url)


@provider_page
def visit_list(request):
    """My visits: every visit this farrier has recorded."""
    provider = request.provider
    return render(request, 'farrier/visit_list.html', {
        'provider': provider,
        'visits': farrier.visits(provider).prefetch_related('farrier_visits'),
    })


@provider_page
def visit_detail(request, pk):
    """One visit, its lines and its total."""
    provider = request.provider
    visit = farrier.get_visit(provider, pk)
    return render(request, 'farrier/visit_detail.html', {
        'provider': provider,
        'visit': visit,
        'lines': visit.farrier_visits.select_related('horse').order_by('horse__name'),
        'notes': visit.notes.select_related('horse').order_by('horse__name', 'created_at'),
        'done': request.GET.get('done') == '1' and not visit.is_open,
        'can_change': farrier.can_change_finished(visit),
        'email_to': farrier.farrier_email_address(provider),
    })


@provider_page
def price_list(request):
    """My prices: this farrier's own price list."""
    provider = request.provider
    return render(request, 'farrier/price_list.html', {
        'provider': provider,
        'prices': farrier.price_list(provider, active_only=False),
    })


def _price_form(request, provider, item=None):
    """Add or edit one of the farrier's prices (one view for both)."""
    values = {
        'name': item.name if item else '',
        'work_done': item.farrier_work if item else '',
        'price': f'{item.price:.2f}' if item else '',
    }
    error = ''
    if request.method == 'POST':
        values = {key: request.POST.get(key, '').strip() for key in values}
        try:
            farrier.save_price(
                provider, name=values['name'], work_done=values['work_done'],
                price=values['price'], item=item,
            )
        except LineError as exc:
            error = str(exc)
        else:
            messages.success(request, f"Saved {values['name']}.")
            return redirect('farrier:price_list')
    return render(request, 'farrier/price_form.html', {
        'provider': provider,
        'item': item,
        'values': values,
        'error': error,
        'work_types': FarrierVisit.WorkType.choices,
    })


@provider_page
def price_add(request):
    return _price_form(request, request.provider)


@provider_page
def price_edit(request, pk):
    return _price_form(request, request.provider, farrier.get_price(request.provider, pk))


@provider_page
@require_POST
def price_toggle(request, pk):
    """Hide a price from the visit screen, or show it again."""
    item = farrier.get_price(request.provider, pk)
    item.is_active = not item.is_active
    item.save(update_fields=['is_active', 'updated_at'])
    messages.success(request, f"{item.name} is {'shown' if item.is_active else 'hidden'}.")
    return redirect('farrier:price_list')


@provider_page
def line_edit(request, visit_pk, pk):
    """Change one line of a finished visit, on the same day."""
    provider = request.provider
    visit, line = farrier.get_finished_line(provider, visit_pk, pk)
    detail_url = reverse('farrier:visit_detail', args=[visit.pk])
    if not farrier.can_change_finished(visit):
        messages.error(request, "This visit can no longer be changed here. Ask the yard.")
        return redirect(detail_url)
    error = ''
    if request.method == 'POST':
        item_pk = request.POST.get('item', '')
        item = farrier.get_price(provider, int(item_pk)) if item_pk.isdigit() else None
        try:
            farrier.change_finished_line(
                provider, visit, line,
                item=item,
                work_done=request.POST.get('work_done') or None,
                price=request.POST.get('price') or None,
                note=request.POST.get('note', ''),
            )
        except LineError as exc:
            error = str(exc)
        else:
            messages.success(request, f"Changed {line.horse.name}. The yard's charge is updated.")
            return redirect(detail_url)
    return render(request, 'farrier/line_form.html', {
        'provider': provider,
        'visit': visit,
        'line': line,
        'prices': farrier.price_list(provider),
        'work_types': FarrierVisit.WorkType.choices,
        'error': error,
    })


@provider_page
@require_POST
def line_remove(request, visit_pk, pk):
    """Take one line off a finished visit, on the same day."""
    provider = request.provider
    visit, line = farrier.get_finished_line(provider, visit_pk, pk)
    name = line.horse.name
    try:
        farrier.remove_finished_line(provider, visit, line)
    except LineError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Removed {name} from this visit. The yard's charge is removed.")
    return redirect('farrier:visit_detail', visit.pk)


@provider_page
@require_POST
def horse_note(request, pk):
    """Leave a note on this horse, with no work and no charge."""
    provider = request.provider
    horse = _active_horse(pk)
    error = ''
    try:
        farrier.add_note(provider, request.user, horse, request.POST.get('text', ''))
    except LineError as exc:
        error = str(exc)
    if getattr(request, 'htmx', False):
        return _row_response(request, provider, horse.pk, open_panel=True, error=error)
    if error:
        messages.error(request, f"{horse.name}: {error}")
    else:
        messages.success(request, f"Note saved on {horse.name}.")
    return redirect(f"{reverse('farrier:today')}?open={horse.pk}#horse-{horse.pk}")


def who(request, token=''):
    """"Who is on the yard today?": the page the yard's QR code opens.

    The address in the QR code holds the yard's secret
    (``farrier.qr_token``). Only that address shows the list of names. With
    no secret, or an old one, the page asks the farrier to scan the code at
    the yard, and nobody can sign in.

    The farrier picks their name and is signed in with no password, by the
    yard's choice (docs/FARRIER_PAGE_PLAN.md, section 15). Only farriers
    with a farrier-only login are offered (farrier.qr_sign_in_farriers). An
    anonymous request never makes a login: staff make them from the QR
    code page. Picks and wrong secrets are rate limited for each address.
    Every sign-in is in the audit log as "QR code, name picked", with the
    address it came from.
    """
    from django.conf import settings
    from django.contrib.auth import login

    from core import ratelimit
    from core.audit import client_ip
    from core.auth_backends import FARRIER_QR_BACKEND

    from organisations.middleware import choose_yard, use_yard_of

    if request.user.is_authenticated:
        # A farrier goes to Today's visit; staff get the page that
        # explains the farrier page (farrier/staff_notice.html).
        return redirect('farrier:today')
    ip = client_ip(request) or ''
    window = settings.FARRIER_QR_LIMIT_WINDOW
    yard = farrier.yard_of_qr_token(token)
    if yard is not None:
        use_yard_of(request, yard)  # the yard of the QR code
    if yard is None:
        status = 200
        if token:
            # Count wrong secrets, so nobody can guess one. A guess is
            # hopeless anyway (32 random bytes); this keeps the log quiet.
            status = 404
            if not ratelimit.allow('farrier-qr-token', ip, settings.FARRIER_QR_LIMIT_PER_IP, window):
                status = 429
        return render(request, 'farrier/who_scan.html', status=status)
    farriers = farrier.qr_sign_in_farriers()
    error = ''
    if request.method == 'POST':
        if not ratelimit.allow('farrier-qr-pick', ip, settings.FARRIER_QR_LIMIT_PER_IP, window):
            return render(request, 'farrier/who.html', {
                'farriers': farriers, 'token': token,
                'error': 'Too many tries from this phone. Wait 15 minutes, then try again.',
            }, status=429)
        chosen = next((p for p in farriers if str(p.pk) == request.POST.get('provider', '')), None)
        if chosen is None:
            error = 'Choose your name from the list.'
        else:
            login(request, chosen.user, backend=FARRIER_QR_BACKEND)
            choose_yard(request, yard)  # their next pages are this yard's
            return redirect('farrier:today')
    return render(request, 'farrier/who.html', {'farriers': farriers, 'error': error, 'token': token})
