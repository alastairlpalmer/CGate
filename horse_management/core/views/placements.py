"""
Placement views — CRUD and list.
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import CreateView, ListView, UpdateView

from ..forms import PlacementForm
from ._next import safe_next
from ._popup import PopupFormMixin
from ..permissions import LEVEL_VIEW, FeatureAccessMixin, feature_required
from ..models import Location, Owner, Placement
from ..services import PlacementService


MOVEMENT_STATUSES = ('active', 'ended', 'all')


def movement_history(request, default_status='active'):
    """The filtered placement log, newest first.

    Shared by the Locations page's Movement History tab and the horse
    list's Movements tab, so the two can never drift apart. Reads the
    same ``status``/``location``/``owner`` params on both.

    Returns ``(placements, status)``. Capped at 50 rows, matching the
    Locations tab this was lifted from — neither view pages it.
    """
    status = request.GET.get('status', default_status)
    if status not in MOVEMENT_STATUSES:
        status = default_status

    placements = Placement.objects.select_related(
        'horse', 'owner', 'location', 'rate_type'
    )
    if status == 'active':
        placements = placements.filter(end_date__isnull=True)
    elif status == 'ended':
        placements = placements.filter(end_date__isnull=False)

    # Non-numeric ids raise ValueError at query time — treat as unset.
    location = request.GET.get('location')
    if location and location.isdigit():
        placements = placements.filter(location_id=location)
    owner = request.GET.get('owner')
    if owner and owner.isdigit():
        placements = placements.filter(owner_id=owner)

    return placements.order_by('-start_date')[:50], status


class PlacementListView(FeatureAccessMixin, ListView):
    feature = 'locations'
    access_level = LEVEL_VIEW
    model = Placement
    template_name = 'placements/placement_list.html'
    context_object_name = 'placements'
    paginate_by = 50

    def get_queryset(self):
        queryset = Placement.objects.select_related(
            'horse', 'owner', 'location', 'rate_type'
        )

        # Status filter
        status = self.request.GET.get('status', 'active')
        if status == 'active':
            queryset = queryset.filter(end_date__isnull=True)
        elif status == 'ended':
            queryset = queryset.filter(end_date__isnull=False)
        # 'all' = no end_date filter

        # Location filter
        location = self.request.GET.get('location')
        if location and location.isdigit():
            queryset = queryset.filter(location_id=location)

        # Owner filter
        owner = self.request.GET.get('owner')
        if owner and owner.isdigit():
            queryset = queryset.filter(owner_id=owner)

        return queryset.order_by('-start_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['current_status'] = self.request.GET.get('status', 'active')
        context['locations'] = Location.objects.active().order_by('site', 'name')
        context['owners'] = Owner.objects.all()
        return context


class _PlacementFormViewMixin:
    """Shared next-URL handling: the validated target is used for both the
    post-save redirect and the template's Cancel link, so an off-site or
    javascript: ?next= can never end up in a rendered href.

    Also keeps ownership in step: when the stay being saved is the open
    one, a singly-owned horse's share follows its owner (the same rule as
    arrivals and moves), so the Ownership card and the stay never
    disagree. Past stays are history and are left alone.
    """

    def form_valid(self, form):
        response = super().form_valid(form)
        placement = self.object
        if placement.end_date is None:
            owner_was = PlacementService._sync_single_owner_share(placement.horse, placement.owner)
            PlacementService._charges_stay_with(placement.horse, owner_was, placement.start_date)
        elif 'owner' in form.changed_data:
            # A past stay from before a change of owners keeps who pays
            # for it (PlacementPayer). When that is one owner, it is the
            # stay's owner: a correction here must change the payer too,
            # or the invoice run still bills the owner it had.
            payers = list(placement.payers.all())
            if len(payers) == 1 and payers[0].owner_id != placement.owner_id:
                payers[0].owner = placement.owner
                payers[0].save(update_fields=['owner'])
        return response

    def get_success_url(self):
        return safe_next(self.request) or (
            reverse('location_list') + '?tab=history'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['back_url'] = (
            safe_next(self.request) or reverse('placement_list')
        )
        return context


class PlacementCreateView(_PlacementFormViewMixin, FeatureAccessMixin, CreateView):
    feature = 'locations'
    model = Placement
    form_class = PlacementForm
    template_name = 'placements/placement_form.html'


class PlacementUpdateView(PopupFormMixin, _PlacementFormViewMixin, FeatureAccessMixin, UpdateView):
    feature = 'locations'
    model = Placement
    form_class = PlacementForm
    template_name = 'placements/placement_form.html'
    # The sheet shows the page: "Delete Placement" is only there.
    popup_full_page = True


@feature_required('locations')
def placement_delete(request, pk):
    """Delete a placement outright (POST only).

    For rows that should never have existed — e.g. a stay created by a
    mis-click — where editing the dates can't express "this never happened".
    Removing the stay also removes its days from billing.
    """
    placement = get_object_or_404(
        Placement.objects.select_related('horse', 'location'), pk=pk
    )
    horse = placement.horse
    if request.method == 'POST':
        location_name = placement.location.name
        invoiced_lines = placement.invoice_items.exclude(
            invoice__status='cancelled',
        ).count()
        placement.delete()
        messages.success(
            request,
            f"Placement of {horse.name} at {location_name} "
            f"({placement.start_date} – {placement.end_date or 'present'}) deleted."
        )
        if invoiced_lines:
            messages.warning(
                request,
                f"This stay was billed on {invoiced_lines} invoice line"
                f"{'s' if invoiced_lines != 1 else ''} — those invoices keep "
                "their amounts, but the placement record behind them is gone. "
                "Raise a credit/adjustment if the stay shouldn't have been billed.",
            )
    return redirect(
        safe_next(request) or reverse('horse_detail', args=[horse.pk])
    )
