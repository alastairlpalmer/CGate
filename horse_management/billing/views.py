"""
Views for billing app.
"""

from datetime import date
from decimal import ROUND_DOWN, Decimal
from itertools import chain
from operator import attrgetter

from django.contrib import messages

from core.permissions import (
    LEVEL_FULL, LEVEL_VIEW, FeatureAccessMixin, SettingsReturnMixin, deny, feature_required, has_feature_access,
)
from core.views._popup import PopupFormMixin, is_popup_request, popup_saved_response
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.utils.functional import cached_property
from django.utils.http import urlencode
from django.views.generic import CreateView, DeleteView, FormView, ListView, UpdateView

from core import audit
from core.models import Horse, Owner
from core.views._next import safe_next
from core.views._undo import undo_tag

from .forms import (
    ChargeRequestApproveForm, ChargeRequestForm, ChargeRequestRefuseForm, ExtraChargeForm, FeedOutForm,
    FeedStockForm, FeedTypeForm, MultiHorseChargeForm, ServiceProviderForm, YardCostForm,
)
from . import charge_requests, quick_log
from .models import ChargeRequest, ExtraCharge, FeedOut, FeedStock, FeedType, ServiceProvider, YardCost
from core.templatetags.ui_extras import gbp


class ExtraChargeListView(FeatureAccessMixin, ListView):
    feature = 'charges'
    access_level = LEVEL_VIEW
    model = ExtraCharge
    template_name = 'billing/charge_list.html'
    context_object_name = 'charges'
    paginate_by = 50

    def get_queryset(self):
        queryset = ExtraCharge.objects.select_related(
            'horse', 'owner', 'service_provider', 'invoice'
        )

        # Filter by invoiced status
        invoiced = self.request.GET.get('invoiced')
        if invoiced == 'yes':
            queryset = queryset.filter(invoiced=True)
        elif invoiced == 'no':
            queryset = queryset.filter(invoiced=False)

        # Filter by type
        charge_type = self.request.GET.get('type')
        if charge_type:
            queryset = queryset.filter(charge_type=charge_type)

        # Filter by horse
        horse = self.request.GET.get('horse')
        if horse and horse.isdigit():
            queryset = queryset.filter(horse_id=horse)

        # Filter by owner
        owner = self.request.GET.get('owner')
        if owner and owner.isdigit():
            queryset = queryset.filter(owner_id=owner)

        search = self.request.GET.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(description__icontains=search)
                | Q(horse__name__icontains=search)
                | Q(owner__name__icontains=search)
                | Q(service_provider__name__icontains=search)
            )

        return queryset.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['horses'] = Horse.objects.only('pk', 'name', 'is_active').order_by('-is_active', 'name')
        context['owners'] = Owner.objects.only('pk', 'name')
        context['charge_types'] = ExtraCharge.ChargeType.choices
        return context


@feature_required('charges')
def charge_margin(request):
    """Add margin: put the yard's margin on many unbilled charges in one step.

    GET shows the unbilled charges that match the filters, each with its
    cost and its amount at the margin typed. POST sets the margin on the
    ticked charges. The rules are in ``billing.margin``.
    """
    from django.utils.dateparse import parse_date

    from . import margin

    source = request.POST if request.method == 'POST' else request.GET
    filters = {
        'type': source.get('type', ''),
        'provider': source.get('provider', '') if source.get('provider', '').isdigit() else '',
        'from': source.get('from', ''),
        'to': source.get('to', ''),
        'search': source.get('search', '').strip()[:100],
    }
    raw_percent = source.get('percent', request.session.get('charge_margin_percent', ''))
    percent = margin.parse_percent(raw_percent) if str(raw_percent).strip() != '' else None
    percent_error = str(raw_percent).strip() != '' and percent is None

    if request.method == 'POST':
        # Each charge once, in the order sent.
        ids = list(dict.fromkeys(int(pk) for pk in request.POST.getlist('charge') if pk.isdigit()))
        back = f"{reverse('charge_margin')}?{urlencode(dict(filters, percent=raw_percent))}"
        if percent is None:
            messages.error(request, "Type the margin as a number from 0 to 500, for example 10 or 12.5.")
        elif not ids:
            messages.error(request, "Tick one charge or more first.")
        else:
            changed, skipped = margin.apply_margin(ids, percent)
            request.session['charge_margin_percent'] = str(percent.normalize())
            messages.success(
                request,
                f"Margin of {percent.normalize():f}% set on {changed} charge{'s' if changed != 1 else ''}."
                if percent else f"Margin taken off {changed} charge{'s' if changed != 1 else ''}.",
            )
            if skipped:
                messages.warning(
                    request,
                    f"{skipped} charge{'s were' if skipped != 1 else ' was'} not changed: "
                    f"already on an invoice, or deleted.",
                )
        return redirect(back)

    charges = margin.filtered(
        charge_type=filters['type'], provider_id=filters['provider'],
        date_from=parse_date(filters['from']) if filters['from'] else None,
        date_to=parse_date(filters['to']) if filters['to'] else None,
        search=filters['search'],
    )
    total = charges.count()
    shown = list(charges[:MARGIN_PAGE_ROWS])
    return render(request, 'billing/charge_margin.html', dict(
        margin.preview(shown, percent),
        filters=filters,
        percent=percent,
        percent_text='' if percent is None else f'{percent.normalize():f}',
        percent_raw=raw_percent,
        percent_error=percent_error,
        total=total,
        hidden=total - len(shown),
        charge_types=ExtraCharge.ChargeType.choices,
        providers=ServiceProvider.objects.filter(is_active=True).only('pk', 'name'),
    ))


# ── Charge requests (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, phase C1) ──

class ChargeRequestCreateView(PopupFormMixin, FeatureAccessMixin, CreateView):
    """Request a charge for one horse, for the Office to approve.

    A person with Full on Charges adds the charge itself, so this page
    sends them to Add Charge.
    """

    feature = 'charge_requests'
    model = ChargeRequest
    form_class = ChargeRequestForm
    template_name = 'billing/charge_request_form.html'
    success_url = reverse_lazy('my_charge_requests')
    popup_intro = 'The Office checks the charge before it is billed.'
    popup_main_fields = ('horse', 'service_item', 'date', 'description', 'amount')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and charge_requests.can_bill(request.user):
            url = reverse('charge_create')
            # Keep the horse and the service (the Quick log card).
            query = {key: request.GET[key] for key in ('horse', 'service') if request.GET.get(key, '').isdigit()}
            return redirect(f'{url}?{urlencode(query)}' if query else url)
        return super().dispatch(request, *args, **kwargs)

    def get_popup_submit_label(self):
        return 'Send to the Office'

    def get_initial(self):
        initial = super().get_initial()
        initial['date'] = timezone.localdate()
        horse_id = self.request.GET.get('horse', '')
        if horse_id.isdigit():
            initial['horse'] = horse_id
        initial.update(quick_log.initial_for(self.request))
        return initial

    def form_valid(self, form):
        item = form.cleaned_data.get('service_item')
        request_row = form.instance
        request_row.requested_by = self.request.user
        request_row.owner = request_row.horse.current_owner
        request_row.service_item = item
        request_row.list_price = item.price if item is not None else None
        messages.info(
            self.request,
            f"Charge of {gbp(request_row.amount)} for {request_row.horse.name} sent to the "
            "Office to approve. See it in My charge requests.",
        )
        return super().form_valid(form)


@feature_required('charge_requests')
def my_charge_requests(request):
    """The person's own charge requests, with what the Office decided."""
    page = Paginator(charge_requests.mine(request.user), 50).get_page(request.GET.get('page'))
    return render(request, 'billing/my_charge_requests.html', {
        'page_obj': page,
        'charge_requests': page.object_list,
        'is_paginated': page.has_other_pages(),
        'can_bill': charge_requests.can_bill(request.user),
    })


# ── To approve (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, C2) ──────────

# The edit page of each kind of health record a request can be for.
RECORD_EDIT_URLS = {
    'vaccination': 'vaccination_update',
    'farriervisit': 'farrier_update',
    'wormingtreatment': 'worming_update',
    'wormeggcount': 'egg_count_update',
    'vetvisit': 'vet_visit_update',
}


def _record_url(req):
    url_name = RECORD_EDIT_URLS.get(req.record_type.model) if req.record_type_id else None
    return reverse(url_name, args=[req.record_id]) if url_name else ''


@feature_required('charges')
def charge_approvals(request):
    """The Charges page's To approve tab: charge requests, and farrier
    visits to check (the other check the Office makes, F5)."""
    from health import farrier_yard

    today = timezone.localdate()
    reqs = list(charge_requests.waiting()[:200])
    for req in reqs:
        req.days_waiting = (today - timezone.localtime(req.requested_at).date()).days
        req.is_old = req.days_waiting > charge_requests.OLD_DAYS
        req.record_url = _record_url(req)
    visits = list(
        farrier_yard.visits_needing_attention()
        .select_related('provider').prefetch_related('farrier_visits').order_by('date', 'pk')[:100]
    )
    for visit in visits:
        visit.line_count = len(visit.farrier_visits.all())
        visit.line_total = sum((r.cost for r in visit.farrier_visits.all()), Decimal('0'))
    return render(request, 'billing/charge_approvals.html', {
        'charge_requests': reqs,
        'farrier_visits': visits,
        'old_days': charge_requests.OLD_DAYS,
    })


class _DecideRequestView(PopupFormMixin, FeatureAccessMixin, FormView):
    """Approve or refuse one waiting request, in the pop-up sheet or a page."""

    feature = 'charges'
    template_name = 'billing/charge_request_decide.html'
    popup_add_another = False
    popup_intro_template = 'billing/partials/_charge_request_summary.html'

    @cached_property
    def charge_request(self):
        return get_object_or_404(
            ChargeRequest.objects.select_related('horse', 'owner', 'requested_by', 'service_item', 'record_type'),
            pk=self.kwargs['pk'],
        )

    def _decided(self):
        messages.info(self.request, "Someone decided this request already.")
        if self.in_popup:
            return popup_saved_response()
        return redirect('charge_approvals')

    def get(self, request, *args, **kwargs):
        if not self.charge_request.is_waiting:
            return self._decided()
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if not self.charge_request.is_waiting:
            return self._decided()
        return super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        req = self.charge_request
        req.record_url = _record_url(req)
        context['charge_request'] = req
        context['decide_title'] = self.decide_title
        return context

    def done(self, level, text):
        level(self.request, text)
        if self.in_popup:
            return popup_saved_response()
        return redirect('charge_approvals')


class ChargeRequestApproveView(_DecideRequestView):
    form_class = ChargeRequestApproveForm
    decide_title = 'Approve charge request'

    def get_popup_submit_label(self):
        return 'Approve'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['charge_request'] = self.charge_request
        return kwargs

    def get_initial(self):
        req = self.charge_request
        return {'amount': req.amount, 'owner': req.owner or req.horse.current_owner}

    def form_valid(self, form):
        req = self.charge_request
        if form.cleaned_data['outcome'] == ChargeRequestApproveForm.ABSORB:
            status, req = charge_requests.absorb(
                req.pk, self.request.user, amount=form.cleaned_data['amount'],
                note=form.cleaned_data.get('note', ''), yard_cost=form.cleaned_data.get('add_yard_cost', False),
            )
            if status == 'decided':
                return self._decided()
            cost = ' Added to the yard\'s costs.' if req.yard_cost_id else ''
            return self.done(
                messages.success,
                f"Approved: the yard pays {gbp(form.cleaned_data['amount'])} for {req.horse.name}. "
                f"Nothing is billed to the owner.{cost}",
            )
        status, req = charge_requests.approve(
            req.pk, self.request.user,
            amount=form.cleaned_data['amount'], owner=form.cleaned_data['owner'],
        )
        name = req.horse.name
        if status == 'approved':
            return self.done(messages.success, f"Approved: {gbp(req.charge.amount)} for {name} is on the next invoice.")
        if status == 'record_billed':
            return self.done(messages.info, f"The record for {name} has a cost already, so it is billed. The request is closed.")
        if status == 'decided':
            return self._decided()
        if status == 'record_gone':
            form.add_error(None, "Its health record was deleted. Refuse the request, or add the charge on the Charges page.")
        else:
            form.add_error(None, f"{name} has no current owner to bill. Give the horse an owner, then approve.")
        return self.form_invalid(form)


class ChargeRequestRefuseView(_DecideRequestView):
    form_class = ChargeRequestRefuseForm
    decide_title = 'Refuse charge request'

    def get_popup_submit_label(self):
        return 'Refuse'

    def form_valid(self, form):
        status, req = charge_requests.refuse(self.charge_request.pk, self.request.user, form.cleaned_data['reason'])
        if status == 'decided':
            return self._decided()
        who = req.requested_by.get_full_name() or req.requested_by.get_username() if req.requested_by else 'The person who asked'
        return self.done(messages.success, f"Refused. {who} sees the reason in My charge requests.")


# The most charges the Add margin page shows, and so changes, at one time.
MARGIN_PAGE_ROWS = 300


class ExtraChargeCreateView(PopupFormMixin, FeatureAccessMixin, CreateView):
    feature = 'charges'
    model = ExtraCharge
    form_class = ExtraChargeForm
    template_name = 'billing/charge_form.html'
    success_url = reverse_lazy('charge_list')
    popup_intro = 'Bill something that has no health record, for example transport or feed.'
    # The sheet shows the page: the horse list with its ticks and "Each
    # horse's current owner" are not in the short form.
    popup_full_page = True

    def get_form_class(self):
        # The pop-up sheet (a horse's Quick Action) is about one horse; the
        # full page lets the user tick several and adds a charge for each.
        return ExtraChargeForm if self.in_popup else MultiHorseChargeForm

    def get_initial(self):
        initial = super().get_initial()
        initial['date'] = timezone.localdate()
        # A service of the Quick log card (billing/quick_log.py).
        initial.update(quick_log.initial_for(self.request))
        horse_id = self.request.GET.get('horse', '')
        if not horse_id.isdigit():
            return initial
        if not self.in_popup:
            # Pre-tick it. Bill To stays on "Each horse's current owner",
            # which bills this horse's owner anyway.
            initial['horses'] = [horse_id]
            return initial
        initial['horse'] = horse_id
        horse = Horse.objects.filter(pk=horse_id).first()
        if horse and horse.current_owner:
            initial['owner'] = horse.current_owner.pk
        return initial

    def form_valid(self, form):
        if not isinstance(form, MultiHorseChargeForm):
            messages.success(self.request, "Charge added successfully.")
            _warn_if_owner_unrelated(self.request, form)
            return super().form_valid(form)
        charges = form.save_charges()
        self.object = charges[0]
        if len(charges) == 1:
            messages.success(self.request, "Charge added successfully.")
        else:
            messages.success(
                self.request,
                f"{len(charges)} charges added, one for each horse "
                f"({gbp(form.cleaned_data['amount'])} each).",
            )
        if form.cleaned_data.get('owner'):
            for charge in charges:
                _warn_if_owner_unrelated(self.request, horse=charge.horse, owner=charge.owner)
        if self.in_sheet:
            # In the pop-up sheet: close it and read the page beneath again.
            return popup_saved_response()
        return HttpResponseRedirect(self.get_success_url())


@feature_required('charges', LEVEL_VIEW)
def horse_owner(request):
    """Return the current owner for a horse (used to prefill Bill To)."""
    horse_id = request.GET.get('horse', '')
    owner_id = None
    if horse_id.isdigit():
        horse = Horse.objects.filter(pk=horse_id).first()
        if horse and horse.current_owner:
            owner_id = horse.current_owner.pk
    return JsonResponse({'owner_id': owner_id})


def _warn_if_owner_unrelated(request, form=None, horse=None, owner=None):
    """Warn (without blocking) when a charge bills someone who neither owns
    nor part-owns the horse — usually a mis-picked dropdown."""
    if form is not None:
        horse = form.cleaned_data.get('horse')
        owner = form.cleaned_data.get('owner')
    if not horse or not owner:
        return
    related_ids = set(
        horse.ownership_shares.values_list('owner_id', flat=True)
    )
    if horse.current_owner:
        related_ids.add(horse.current_owner.pk)
    if owner.pk not in related_ids:
        messages.warning(
            request,
            f"Heads up: {owner.name} is not recorded as an owner of "
            f"{horse.name} — double-check the Bill To selection."
        )


def _on_live_invoice(charge):
    """True when the charge is billed on any non-cancelled invoice.

    Thin wrapper over ``ExtraCharge.on_live_invoice``, which is the single
    definition — the health record → charge sync asks the same question.
    """
    return charge.on_live_invoice


class ExtraChargeUpdateView(PopupFormMixin, FeatureAccessMixin, UpdateView):
    feature = 'charges'
    model = ExtraCharge
    form_class = ExtraChargeForm
    template_name = 'billing/charge_form.html'
    success_url = reverse_lazy('charge_list')
    # The sheet shows the page: the receipt and the history of the charge
    # are not in the short form.
    popup_full_page = True

    def dispatch(self, request, *args, **kwargs):
        # Access check first: the old order ran get_object() and answered
        # "already invoiced" before FeatureAccessMixin got to deny, leaking
        # the charge's existence and billing state to anyone.
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not has_feature_access(request.user, self.feature, self.access_level):
            return deny(request)
        obj = self.get_object()
        if _on_live_invoice(obj):
            messages.error(request, "This charge has already been invoiced and cannot be edited.")
            return redirect('charge_list')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if not self.in_popup:
            # Who added the charge, and every change since (core/audit.py).
            context['history_entries'] = audit.history_for(self.object)
        return context

    def form_valid(self, form):
        messages.success(self.request, "Charge updated successfully.")
        _warn_if_owner_unrelated(self.request, form)
        response = super().form_valid(form)
        # A charge made from a health record is rebuilt from record.cost
        # each time the record is saved. Keep the record's cost in step, or
        # a discount given here is undone by the next edit to the record.
        record = self.object.linked_health_record()
        if record is not None and record.cost != self.object.amount:
            record.cost = self.object.amount
            record.save(update_fields=['cost'])
        return response


class ExtraChargeDeleteView(FeatureAccessMixin, DeleteView):
    """Soft delete: the charge moves to Recently Deleted and can be restored.

    A charge made from a health record stays linked to it while deleted,
    and sync_record_charge leaves a deleted charge alone, so editing the
    record does not bring the charge back (core/softdelete.py).
    """

    feature = 'charges'
    model = ExtraCharge
    template_name = 'billing/charge_confirm_delete.html'
    success_url = reverse_lazy('charge_list')

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not has_feature_access(request.user, self.feature, self.access_level):
            return deny(request)
        obj = self.get_object()
        if _on_live_invoice(obj):
            messages.error(request, "This charge has already been invoiced and cannot be deleted.")
            return redirect('charge_list')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        charge = self.object
        charge.soft_delete(self.request.user)
        messages.success(
            self.request, "Charge deleted.",
            extra_tags=undo_tag(reverse('charge_restore', args=[charge.pk])),
        )
        return redirect(self.success_url)


@feature_required('charges')
@require_POST
def charge_restore(request, pk):
    charge = get_object_or_404(ExtraCharge.all_objects.deleted(), pk=pk)
    # A charge made from a health record follows the record. While the
    # charge was deleted, edits to the record's cost were not passed on, so
    # the restored charge could bill an old amount: bring it in line now.
    record = charge.linked_health_record()
    if record is not None and (not record.cost or record.cost <= 0):
        messages.warning(
            request,
            "Not restored: the health record this charge was for now has no "
            "cost. Enter the cost on the record to bill it again.",
        )
        return redirect(safe_next(request, reverse('charge_list')))
    charge.restore()
    if record is not None:
        from health.views import sync_record_charge

        old_amount = charge.amount
        record.refresh_from_db(fields=['extra_charge'])
        sync_record_charge(record)
        charge.refresh_from_db()
        if charge.amount != old_amount:
            messages.info(
                request,
                f"The amount was updated from {gbp(old_amount)} to {gbp(charge.amount)} "
                "to match the cost on the health record.",
            )
    messages.success(request, f"Charge restored: {charge.description or charge.get_charge_type_display()}, {gbp(charge.amount)}.")
    return redirect(safe_next(request, reverse('charge_list')))


class ServiceProviderListView(FeatureAccessMixin, ListView):
    feature = 'settings'
    model = ServiceProvider
    template_name = 'billing/provider_list.html'
    context_object_name = 'providers'

    def get_queryset(self):
        queryset = ServiceProvider.objects.select_related('user')

        provider_type = self.request.GET.get('type')
        if provider_type:
            queryset = queryset.filter(provider_type=provider_type)

        return queryset.order_by('provider_type', 'name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['provider_types'] = ServiceProvider.ProviderType.choices
        return context


class ServiceProviderCreateView(SettingsReturnMixin, FeatureAccessMixin, CreateView):
    feature = 'settings'
    settings_group = 'set-providers'
    model = ServiceProvider
    form_class = ServiceProviderForm
    template_name = 'billing/provider_form.html'
    success_url = reverse_lazy('provider_list')


class ServiceProviderUpdateView(SettingsReturnMixin, FeatureAccessMixin, UpdateView):
    feature = 'settings'
    settings_group = 'set-providers'
    model = ServiceProvider
    form_class = ServiceProviderForm
    template_name = 'billing/provider_form.html'
    success_url = reverse_lazy('provider_list')


# ── Unified Costs View ──────────────────────────────────────────

class CostsListView(FeatureAccessMixin, ListView):
    feature = 'costs'
    access_level = LEVEL_VIEW
    template_name = 'billing/costs_list.html'
    context_object_name = 'costs'
    paginate_by = 50

    def _date_range(self):
        """Return (start_date, end_date, period_label) based on GET params."""
        today = timezone.localdate()
        period = self.request.GET.get('period', 'month')
        if period == 'quarter':
            q_start_month = ((today.month - 1) // 3) * 3 + 1
            start = today.replace(month=q_start_month, day=1)
            label = 'This Quarter'
        elif period == 'year':
            start = today.replace(month=1, day=1)
            label = 'This Year'
        elif period == 'custom':
            from_str = self.request.GET.get('from', '')
            to_str = self.request.GET.get('to', '')
            try:
                start = date.fromisoformat(from_str)
                end = date.fromisoformat(to_str)
                return start, end, 'Custom'
            except (ValueError, TypeError):
                start = today.replace(day=1)
                label = 'This Month'
        else:
            start = today.replace(day=1)
            label = 'This Month'
        return start, today, label

    def get_queryset(self):
        # We don't use a real queryset — we merge in get_context_data
        return ExtraCharge.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        start_date, end_date, period_label = self._date_range()

        # Base querysets
        charges_qs = ExtraCharge.objects.select_related(
            'horse', 'owner', 'service_provider'
        )
        yard_qs = YardCost.objects.all()

        # Apply date filter
        charges_qs = charges_qs.filter(date__gte=start_date, date__lte=end_date)
        yard_qs = yard_qs.filter(date__gte=start_date, date__lte=end_date)

        # Category filter
        category = self.request.GET.get('category', '')
        if category:
            charges_qs = charges_qs.filter(charge_type=category)
            yard_qs = yard_qs.filter(category=category)

        # Rechargeable filter
        source = self.request.GET.get('source', '')
        if source == 'rechargeable':
            yard_qs = YardCost.objects.none()
        elif source == 'yard':
            charges_qs = ExtraCharge.objects.none()

        # Supplier search
        supplier = self.request.GET.get('supplier', '')
        if supplier:
            charges_qs = charges_qs.filter(service_provider__name__icontains=supplier)
            yard_qs = yard_qs.filter(supplier__icontains=supplier)

        # Normalize into dicts for merged display
        merged = []
        for c in charges_qs:
            merged.append({
                'source': 'charge',
                'date': c.date,
                'category': c.get_charge_type_display(),
                'category_key': c.charge_type,
                'description': c.description,
                'supplier': c.service_provider.name if c.service_provider else '',
                'amount': c.amount,
                'horse': c.horse.name if c.horse else '',
                'horse_pk': c.horse.pk if c.horse else None,
                'invoiced': c.invoiced,
                'is_recurring': False,
                'pk': c.pk,
                'edit_url': f'/billing/charges/{c.pk}/edit/',
                'delete_url': f'/billing/charges/{c.pk}/delete/',
            })
        for y in yard_qs:
            merged.append({
                'source': 'yard',
                'date': y.date,
                'category': y.get_category_display(),
                'category_key': y.category,
                'description': y.description,
                'supplier': y.supplier,
                'amount': y.amount,
                'horse': '',
                'horse_pk': None,
                'invoiced': False,
                'is_recurring': y.is_recurring,
                'is_repeat': y.recurrence_source_id is not None,
                'pk': y.pk,
                'edit_url': f'/billing/costs/yard/{y.pk}/edit/',
                'delete_url': f'/billing/costs/yard/{y.pk}/delete/',
            })
        merged.sort(key=lambda x: x['date'], reverse=True)

        # Paginate the merged list
        paginator = Paginator(merged, self.paginate_by)
        page_number = self.request.GET.get('page', 1)
        page_obj = paginator.get_page(page_number)

        context['costs'] = page_obj
        context['page_obj'] = page_obj
        context['paginator'] = paginator
        context['is_paginated'] = page_obj.has_other_pages()

        # Summary totals — batch into 2 queries instead of 7
        month_start = today.replace(day=1)
        year_start = today.replace(month=1, day=1)
        # A recharged feed-out's charges pass on a cost already booked as a
        # YardCost (the delivery or the feed-out itself): counting both
        # showed £1,000 for £500 of hay.
        # Up to today, as the list is: a cost entered early for next month
        # (or next January) counted in "This month" and "This year".
        to_date = Q(date__lte=today)
        charge_agg = ExtraCharge.objects.filter(feed_out__isnull=True).aggregate(
            month=Sum('amount', filter=Q(date__gte=month_start) & to_date),
            year=Sum('amount', filter=Q(date__gte=year_start) & to_date),
        )
        yard_agg = YardCost.objects.aggregate(
            month=Sum('amount', filter=Q(date__gte=month_start) & to_date),
            year=Sum('amount', filter=Q(date__gte=year_start) & to_date),
        )
        context['month_total'] = (charge_agg['month'] or Decimal('0')) + (yard_agg['month'] or Decimal('0'))
        context['year_total'] = (charge_agg['year'] or Decimal('0')) + (yard_agg['year'] or Decimal('0'))
        # unbilled_total() subtracts the portions of split charges already on
        # live invoices — a plain Sum over invoiced=False double-counts them
        # (QA #6, previously fixed on the dashboard and finances pages).
        context['unbilled_total'] = ExtraCharge.unbilled_total()
        context['yard_month_total'] = yard_agg['month'] or Decimal('0')

        context['period_label'] = period_label
        context['current_period'] = self.request.GET.get('period', 'month')
        # Drives the period rail in the template, so the options live in one
        # place rather than three near-identical links.
        context['period_options'] = (
            ('month', 'Month'), ('quarter', 'Quarter'), ('year', 'Year'),
        )

        # Merged category choices for filter dropdown
        all_categories = []
        for val, label in ExtraCharge.ChargeType.choices:
            all_categories.append((val, label))
        for val, label in YardCost.CostCategory.choices:
            if val not in dict(ExtraCharge.ChargeType.choices):
                all_categories.append((val, label))
        all_categories.sort(key=lambda x: x[1])
        context['all_categories'] = all_categories

        return context


# ── YardCost CRUD ────────────────────────────────────────────────

class _YardCostFormMixin:
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        # "Paid to" (a person on the Staff page): Full on Staff hours and pay.
        kwargs['show_staff'] = has_feature_access(self.request.user, 'staff_hours', LEVEL_FULL)
        return kwargs


class YardCostCreateView(FeatureAccessMixin, _YardCostFormMixin, CreateView):
    feature = 'costs'
    model = YardCost
    form_class = YardCostForm
    template_name = 'billing/yard_cost_form.html'
    success_url = reverse_lazy('costs_list')

    def get_initial(self):
        initial = super().get_initial()
        initial['date'] = timezone.localdate()
        # From a person's page: "Add a payment" (staff/views.py).
        staff = self.request.GET.get('staff', '')
        if staff.isdigit():
            initial['staff'] = int(staff)
            initial['category'] = YardCost.CostCategory.STAFF
        return initial

    def get_success_url(self):
        return safe_next(self.request) or super().get_success_url()

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Yard cost added." + _repeats_made(self.object))
        return response


class YardCostUpdateView(FeatureAccessMixin, _YardCostFormMixin, UpdateView):
    feature = 'costs'
    model = YardCost
    form_class = YardCostForm
    template_name = 'billing/yard_cost_form.html'
    success_url = reverse_lazy('costs_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Yard cost updated." + _repeats_made(self.object))
        return response


def _repeats_made(cost):
    """Make the copies of a recurring cost that are due by today, at once
    rather than at the night's job, and say how many (billing/recurring.py)."""
    from .recurring import create_repeats
    made = create_repeats(costs=[cost]) if cost.is_recurring and not cost.recurrence_source_id else 0
    if not made:
        return ''
    return f" {made} repeat{'s' if made != 1 else ''} added, up to today."


class YardCostDeleteView(FeatureAccessMixin, DeleteView):
    feature = 'costs'
    model = YardCost
    template_name = 'billing/yard_cost_confirm_delete.html'
    success_url = reverse_lazy('costs_list')

    def form_valid(self, form):
        cost = self.object
        cost.soft_delete(self.request.user)
        messages.success(
            self.request, "Yard cost deleted.",
            extra_tags=undo_tag(reverse('yard_cost_restore', args=[cost.pk])),
        )
        return redirect(self.success_url)


@feature_required('costs')
@require_POST
def yard_cost_restore(request, pk):
    cost = get_object_or_404(YardCost.all_objects.deleted(), pk=pk)
    cost.restore()
    messages.success(request, f"Yard cost restored: {cost.description}, {gbp(cost.amount)}.")
    return redirect(safe_next(request, reverse('costs_list')))


@feature_required('costs')
@require_POST
def yard_cost_duplicate(request, pk):
    """Duplicate a yard cost with today's date. The copy is a one-off: a
    second recurring cost would repeat the same cost twice."""
    original = get_object_or_404(YardCost, pk=pk)
    YardCost.objects.create(
        category=original.category,
        date=timezone.localdate(),
        supplier=original.supplier,
        description=original.description,
        amount=original.amount,
        vat_amount=original.vat_amount,
        notes=original.notes,
    )
    messages.success(request, f"Duplicated '{original.description}' with today's date.")
    return redirect('costs_list')


@feature_required('feed', LEVEL_VIEW)
def feed_dashboard(request):
    """Standalone feed store dashboard."""
    from core.models import Location
    from .models import FeedUnit

    FeedType.ensure_defaults()
    # The filter is a type's id. Anything else (an old link with a word)
    # shows every type.
    feed_filter = request.GET.get('feed_type', '')
    if not feed_filter.isdigit():
        feed_filter = ''
    site_filter = request.GET.get('site', '')

    stock_qs = FeedStock.objects.all()
    out_qs = FeedOut.objects.filter(quantity_numeric__isnull=False, unit__gt='')

    if feed_filter:
        stock_qs = stock_qs.filter(feed_type=feed_filter)
        out_qs = out_qs.filter(feed_type=feed_filter)
    if site_filter:
        stock_qs = stock_qs.filter(site=site_filter)
        out_qs = out_qs.filter(location__site=site_filter)

    # Stock rows: positive in, negative (waste, a downward adjustment) out.
    # Summed together, a waste-only line read "+-3 in".
    stock_in = stock_qs.values('site', 'feed_type', 'unit').annotate(
        added=Sum('quantity', filter=Q(quantity__gt=0)),
        removed=Sum('quantity', filter=Q(quantity__lt=0)),
    )
    stock_out = out_qs.values('location__site', 'feed_type', 'unit').annotate(total=Sum('quantity_numeric'))

    balances = {}
    for s in stock_in:
        key = (s['site'] or 'Unassigned', s['feed_type'], s['unit'])
        balances[key] = {'in': float(s['added'] or 0), 'out': -float(s['removed'] or 0)}
    for s in stock_out:
        key = (s['location__site'] or 'Unassigned', s['feed_type'], s['unit'])
        if key not in balances:
            balances[key] = {'in': 0, 'out': 0}
        balances[key]['out'] += float(s['total'] or 0)

    # Every type, in use or not: a removed type can still have stock.
    type_names = dict(FeedType.objects.values_list('pk', 'name'))
    stock_summary = []
    for (site, ft, unit), vals in sorted(balances.items(), key=lambda item: (item[0][0], type_names.get(item[0][1], ''), item[0][2])):
        balance = vals['in'] - vals['out']
        stock_summary.append({
            'site': site,
            'feed_type': ft,
            'feed_type_display': type_names.get(ft, ''),
            'unit': unit,
            'unit_display': dict(FeedUnit.choices).get(unit, unit),
            'total_in': vals['in'],
            'total_out': vals['out'],
            'balance': balance,
        })

    ledger = []
    for s in stock_qs.select_related('feed_type').order_by('-date')[:30]:
        ledger.append({
            # Waste and downward adjustments are stored negative: show them
            # as stock going out ("-3"), not "+-3".
            'date': s.date, 'direction': 'in' if s.quantity >= 0 else 'out', 'site': s.site or '',
            'feed_type': s.feed_type.name, 'quantity': abs(s.quantity),
            'unit': s.get_unit_display(), 'entry_type': s.get_entry_type_display(),
            'detail': s.supplier or s.notes or s.get_entry_type_display(),
            'cost': s.cost if s.cost else None,
        })
    for fo in out_qs.select_related('location', 'feed_type').order_by('-date')[:30]:
        ledger.append({
            'date': fo.date, 'direction': 'out', 'site': fo.location.site,
            'feed_type': fo.feed_type.name, 'quantity': fo.quantity_numeric,
            'unit': fo.get_unit_display(), 'entry_type': 'Feed Out',
            'detail': fo.location.name,
            'cost': fo.total_cost if fo.total_cost else None,
        })
    ledger.sort(key=lambda x: x['date'], reverse=True)
    ledger = ledger[:40]

    all_sites = list(Location.objects.values_list('site', flat=True).distinct().order_by('site'))

    return render(request, 'billing/feed_dashboard.html', {
        'stock_summary': stock_summary,
        'ledger': ledger,
        'feed_types': [(str(pk), name) for pk, name in FeedType.objects.values_list('pk', 'name')],
        'all_sites': all_sites,
        'current_feed_filter': feed_filter,
        'current_site_filter': site_filter,
    })


class FeedStockCreateView(FeatureAccessMixin, CreateView):
    feature = 'feed'
    model = FeedStock
    form_class = FeedStockForm
    template_name = 'billing/feed_stock_form.html'
    success_url = reverse_lazy('feed_dashboard')

    def get_initial(self):
        initial = super().get_initial()
        initial['date'] = timezone.localdate()
        return initial

    def get_form(self, form_class=None):
        FeedType.ensure_defaults()
        return super().get_form(form_class)

    def get_success_url(self):
        return reverse_lazy('feed_dashboard')

    def form_valid(self, form):
        response = super().form_valid(form)
        stock = self.object
        # A yard cost only for a delivery: waste or an adjustment is not a
        # new purchase.
        if stock.entry_type == FeedStock.EntryType.DELIVERY and stock.cost and stock.cost > 0:
            cat = stock.feed_type.cost_category
            YardCost.objects.create(
                category=cat,
                date=stock.date,
                supplier=stock.supplier,
                description=f"Feed delivery: {stock.quantity} {stock.get_unit_display()} {stock.feed_type.name}",
                amount=stock.cost,
            )
        messages.success(self.request, f"Logged {stock.quantity} {stock.get_unit_display()} of {stock.feed_type.name}.")
        return response


@feature_required('feed')
def feed_stock_adjust(request):
    """Manually adjust feed stock (reduce/increase without a feed-out)."""
    from .forms import FeedStockForm

    FeedType.ensure_defaults()
    if request.method == 'POST':
        form = FeedStockForm(request.POST)
        if form.is_valid():
            # FeedStockForm.clean makes waste negative.
            stock = form.save()
            messages.success(request, f"Stock adjusted: {stock.quantity:+g} {stock.get_unit_display()} {stock.feed_type.name} at {stock.site}.")
            return redirect('feed_dashboard')
    else:
        form = FeedStockForm(initial={
            'date': timezone.localdate(),
            'entry_type': 'adjustment',
        })

    return render(request, 'billing/feed_stock_adjust.html', {'form': form})


@feature_required('feed')
def feed_stock_clear(request):
    """Clear all feed stock records to start fresh."""
    if request.method == 'POST':
        count = FeedStock.objects.count()
        FeedStock.objects.all().delete()
        messages.success(request, f"Cleared {count} stock records. You can now start tracking from scratch.")
        return redirect('feed_dashboard')
    return render(request, 'billing/feed_stock_clear.html', {
        'count': FeedStock.objects.count(),
    })


# ─── Feed types (Settings, Feed Types) ───────────────────────────────

class _FeedTypeFormView(SettingsReturnMixin, FeatureAccessMixin):
    """Add or change a feed type. Opened only from Settings, so it always
    goes back there."""

    feature = 'settings'
    settings_group = 'set-feed-types'
    model = FeedType
    form_class = FeedTypeForm
    template_name = 'billing/feed_type_form.html'

    def opened_from_settings(self):
        return True

    def get_success_url(self):
        return self.settings_url()


class FeedTypeCreateView(_FeedTypeFormView, CreateView):
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Feed type \u201c{self.object.name}\u201d added.")
        return response


class FeedTypeUpdateView(_FeedTypeFormView, UpdateView):
    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Feed type \u201c{self.object.name}\u201d saved.")
        return response


@feature_required('settings')
@require_POST
def feed_type_remove(request, pk):
    """Remove a feed type. A type that a record uses is kept for its records
    and taken out of the forms. A type with no records is deleted."""
    feed_type = get_object_or_404(FeedType, pk=pk)
    back = reverse('app_settings') + '#set-feed-types'
    if feed_type.in_use():
        if feed_type.is_active:
            feed_type.is_active = False
            feed_type.save(update_fields=['is_active', 'updated_at'])
        messages.success(
            request,
            f"\u201c{feed_type.name}\u201d is not in the feed forms now. Its records keep it. "
            "To use it again, edit it and select In use.",
        )
        return redirect(back)
    name = feed_type.name
    feed_type.delete()
    messages.success(request, f"Feed type \u201c{name}\u201d deleted.")
    return redirect(back)


@feature_required('costs', LEVEL_VIEW)
def supplier_autocomplete(request):
    """Return distinct supplier names for autocomplete."""
    q = request.GET.get('q', '')
    if len(q) < 2:
        return JsonResponse([], safe=False)
    suppliers = (
        YardCost.objects
        .filter(supplier__icontains=q)
        .values_list('supplier', flat=True)
        .distinct()[:10]
    )
    return JsonResponse(list(suppliers), safe=False)


# ── Feed Out ─────────────────────────────────────────────────────

@feature_required('feed')
def feed_out_create(request, location_pk):
    """Record feed delivered to a location, optionally recharging to horse owners."""
    from django.db import transaction

    from core.models import Location

    location = get_object_or_404(Location, pk=location_pk)
    in_popup = is_popup_request(request)
    horses_at_location = Horse.objects.filter(
        placements__location=location,
        placements__end_date__isnull=True,
    ).distinct().select_related()

    # Build list with owner info for the template
    horses_with_owners = []
    for h in horses_at_location:
        owner = h.current_owner
        horses_with_owners.append({
            'horse': h,
            'owner_name': owner.name if owner else 'No owner',
            'has_owner': owner is not None,
        })

    # Recharging bills owners, so it follows the cost rule of a health
    # record: Full on Charges bills, Request charges sends requests, and a
    # person with neither gets no recharge option
    # (docs/STAFF_AND_CHARGE_REQUESTS_PLAN.md, the feed gap).
    request_only = charge_requests.can_request(request.user)
    can_recharge = request_only or charge_requests.can_bill(request.user)

    FeedType.ensure_defaults()
    if request.method == 'POST':
        form = FeedOutForm(request.POST)
        if not can_recharge:
            form.fields.pop('is_recharged', None)
        if form.is_valid():
            with transaction.atomic():
                feed_out = form.save(commit=False)
                feed_out.location = location

                # Auto-calculate cost from stock if not provided
                cost_from_stock = False
                if not feed_out.total_cost and feed_out.quantity_numeric and feed_out.unit:
                    # The price of the latest priced delivery (billing/feed.py).
                    from .feed import cost_from_stock as stock_cost
                    cost = stock_cost(
                        feed_out.feed_type, feed_out.unit, feed_out.quantity_numeric, location.site)
                    if cost is not None:
                        feed_out.total_cost = cost
                        cost_from_stock = True
                    else:
                        feed_out.total_cost = Decimal('0.00')
                elif not feed_out.total_cost:
                    feed_out.total_cost = Decimal('0.00')

                feed_out.save()

                # Record a YardCost only for manually-entered costs. A cost
                # derived from purchased stock was already recorded as a
                # YardCost when the delivery was logged — creating another
                # here double-counted every bale in cost reporting (~£1,500
                # reported for £500 actually spent once fed out + recharged).
                if not cost_from_stock and feed_out.total_cost > 0:
                    cat = feed_out.feed_type.cost_category
                    yard_cost = YardCost.objects.create(
                        category=cat,
                        date=feed_out.date,
                        description=f"Feed out: {feed_out.feed_type.name} to {location.name}"
                                    + (f" ({feed_out.quantity})" if feed_out.quantity else ""),
                        amount=feed_out.total_cost,
                    )
                    feed_out.yard_cost = yard_cost
                    feed_out.save(update_fields=['yard_cost'])

                # Recharge to horse owners. Only horses with an owner share
                # the cost — an owner-less horse in the selection used to
                # silently absorb its slice (and sometimes the rounding
                # remainder) with the yard eating the difference.
                skipped_ownerless = []
                zero_cost_recharge = False
                # "Request charges" without Full on Charges: the recharge
                # goes in as requests (request_only, above).
                requested = 0
                if feed_out.is_recharged and feed_out.total_cost <= 0:
                    # No cost and no priced stock to derive one from: every
                    # selected horse used to get a permanent £0.00 charge
                    # that no invoice run could ever clear.
                    zero_cost_recharge = True
                    feed_out.is_recharged = False
                    feed_out.save(update_fields=['is_recharged'])
                if feed_out.is_recharged:
                    selected_ids = [
                        i for i in request.POST.getlist('recharge_horses')
                        if i.isdigit()
                    ]
                    selected = horses_at_location.filter(pk__in=selected_ids)
                    billable = []
                    for horse in selected:
                        owner = horse.current_owner
                        if owner:
                            billable.append((horse, owner))
                        else:
                            skipped_ownerless.append(horse.name)
                    count = len(billable)
                    if count > 0:
                        # Round each share down, then give the leftover
                        # pennies out one at a time. Rounding to the nearest
                        # penny could round up, and the negative remainder
                        # put on the first horse took it below £0 (a 500 on
                        # £0.04 over 7 horses).
                        per_horse = (feed_out.total_cost / Decimal(count)).quantize(
                            Decimal('0.01'), rounding=ROUND_DOWN,
                        )
                        leftover_pennies = int(
                            (feed_out.total_cost - per_horse * count) / Decimal('0.01')
                        )
                        description = (
                            f"{feed_out.feed_type.name} - {location.name}"
                            + (f" ({feed_out.quantity})" if feed_out.quantity else "")
                        )
                        for i, (horse, owner) in enumerate(billable):
                            amount = per_horse + (Decimal('0.01') if i < leftover_pennies else 0)
                            if request_only:
                                # Phase C1: the Office approves each share.
                                # A share of £0.00 bills nothing, so it is
                                # not a request.
                                if amount > 0:
                                    ChargeRequest.objects.create(
                                        horse=horse, owner=owner, charge_type='feed',
                                        date=feed_out.date, description=description,
                                        amount=amount, feed_out=feed_out,
                                        requested_by=request.user,
                                    )
                                    requested += 1
                                continue
                            ExtraCharge.objects.create(
                                horse=horse,
                                owner=owner,
                                charge_type='feed',
                                date=feed_out.date,
                                description=description,
                                amount=amount,
                                split_by_ownership=True,
                                feed_out=feed_out,
                            )

            messages.success(request, f"Feed out recorded for {location.name}.")
            if requested:
                messages.info(
                    request,
                    f"Recharge sent to the Office to approve: {requested} "
                    f"request{'s' if requested != 1 else ''}. See them in My charge requests.",
                )
            if zero_cost_recharge:
                messages.warning(
                    request,
                    "Not recharged: this feed out has no cost (enter a total "
                    "cost, or log the stock purchase first so one can be "
                    "worked out).",
                )
            if skipped_ownerless:
                messages.warning(
                    request,
                    "Not recharged (no owner to bill): "
                    + ", ".join(skipped_ownerless)
                    + ". The full cost was spread across the owned horses.",
                )
            if in_popup:
                return popup_saved_response()
            return redirect('location_detail', pk=location.pk)
    else:
        form = FeedOutForm(initial={'date': timezone.localdate()})
        if not can_recharge:
            form.fields.pop('is_recharged', None)

    template = 'billing/partials/feed_out_form.html' if in_popup else 'billing/feed_out_form.html'
    return render(request, template, {
        'in_popup': in_popup,
        'form': form,
        'recharge_is_request': request_only,
        'location': location,
        'horses_with_owners': horses_with_owners,
    })
