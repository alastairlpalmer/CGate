"""
Owner views — CRUD and detail.
"""

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Max, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.template.defaultfilters import pluralize
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.functional import cached_property
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .. import audit, owner_filters
from ..forms import OwnerContactNotesForm, OwnerForm
from ._next import safe_next
from ._popup import PopupFormMixin, is_popup_request, popup_saved_response
from ..permissions import LEVEL_FULL, LEVEL_VIEW, FeatureAccessMixin, feature_required, has_feature_access
from ..models import BillingBusiness, Horse, Owner, OwnershipShare, Placement


def with_balance(queryset):
    """Annotate ``balance`` (what the owner owes) and ``has_overdue``.

    The rule of the owner page and Aged Debtors: sent and overdue
    invoices, less their live payments, counting only invoices with money
    still owed. In the database, so the list can filter and sort on it.
    """
    from decimal import Decimal

    from django.db.models import DecimalField, Exists, ExpressionWrapper, F, OuterRef, Subquery, Sum, Value
    from django.db.models.functions import Coalesce

    from invoicing.models import Invoice, Payment

    money = DecimalField(max_digits=12, decimal_places=2)
    zero = Value(Decimal('0.00'), output_field=money)
    # Payment.objects hides voided payments.
    paid = (
        Payment.objects.filter(invoice=OuterRef('pk')).order_by()
        .values('invoice').annotate(total=Sum('amount')).values('total')
    )
    owing = (
        Invoice.objects.filter(owner=OuterRef('pk'), status__in=[Invoice.Status.SENT, Invoice.Status.OVERDUE])
        .annotate(owed=ExpressionWrapper(F('total') - Coalesce(Subquery(paid, output_field=money), zero),
                                         output_field=money))
        .filter(owed__gt=0)
    )
    return queryset.annotate(
        balance=Coalesce(
            Subquery(owing.order_by().values('owner').annotate(sum=Sum('owed')).values('sum'),
                     output_field=money),
            zero,
        ),
        has_overdue=Exists(owing.filter(status=Invoice.Status.OVERDUE)),
    )


# The owner list's sorts (December 2026). A click on a column header sorts
# by that column; a second click turns the order round. Each column starts
# in the order a person wants first: names A to Z, the most horses, the
# largest balance. The list opens on the most horses, for every yard.
# key: (column, aria-sort, order_by)
OWNER_SORTS = {
    'name': ('name', 'ascending', ('name', 'pk')),
    'name-desc': ('name', 'descending', ('-name', '-pk')),
    'horses': ('horses', 'descending', ('-horse_count', 'name', 'pk')),
    'horses-asc': ('horses', 'ascending', ('horse_count', 'name', 'pk')),
    'balance': ('balance', 'descending', ('-balance', 'name', 'pk')),
    'balance-asc': ('balance', 'ascending', ('balance', 'name', 'pk')),
}
OWNER_SORT_DEFAULT = 'horses'
# column: (label, first sort, second sort, title of each, needs money access)
OWNER_SORT_COLUMNS = (
    ('name', 'Name', 'name', 'name-desc', ('Sort A to Z', 'Sort Z to A'), False),
    ('horses', 'Horses', 'horses', 'horses-asc', ('Sort most horses first', 'Sort fewest horses first'), False),
    ('balance', 'Balance', 'balance', 'balance-asc',
     ('Sort largest balance first', 'Sort smallest balance first'), True),
)


class OwnerListView(FeatureAccessMixin, ListView):
    feature = 'owners'
    access_level = LEVEL_VIEW
    model = Owner
    template_name = 'owners/owner_list.html'
    context_object_name = 'owners'
    # 50 a page, as the health and charge lists: 120 owners made a 680 KB page.
    paginate_by = 50

    @property
    def showing_archived(self):
        return self.request.GET.get('archived') == '1'

    @property
    def shows_money(self):
        return has_feature_access(self.request.user, 'invoices', LEVEL_VIEW)

    @cached_property
    def filter_groups(self):
        return owner_filters.groups_for(self.request.GET, self.shows_money)

    @property
    def chosen(self):
        """The filters in use: ``{key: value}``."""
        return {group.key: group.value for group in self.filter_groups if group.value}

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        # The Filter menu sends every group, the empty ones also. Put the
        # short address in the browser: ?horses=yes, not ?balance=&horses=yes.
        if request.headers.get('HX-Target') == 'owner-rows':
            url = self._url(self.chosen, self.sort)
            response['HX-Push-Url'] = request.path + url if url.startswith('?') else url
        return response

    @property
    def sort(self):
        """The sort key from the URL. An unknown key, or a balance sort for a
        role that may not see money, gives the default."""
        key = self.request.GET.get('sort', '')
        if key not in OWNER_SORTS or (OWNER_SORTS[key][0] == 'balance' and not self.shows_money):
            return OWNER_SORT_DEFAULT
        return key

    def get_queryset(self):
        queryset = Owner.objects.archived() if self.showing_archived else Owner.objects.active()
        queryset = queryset.annotate(
            horse_count=Count(
                'ownership_shares__horse',
                filter=Q(
                    ownership_shares__horse__is_active=True,
                    ownership_shares__horse__placements__end_date__isnull=True,
                ),
                distinct=True,
            )
        )
        search = self.request.GET.get('search', '').strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(email__icontains=search)
                | Q(invoice_email__icontains=search)
                | Q(updates_email__icontains=search)
                | Q(phone__icontains=search)
            )
        if self.shows_money:
            queryset = with_balance(queryset)
        queryset = owner_filters.apply(queryset, self.filter_groups)
        order = OWNER_SORTS[self.sort][2]
        if self.chosen.get('balance') == 'owed':
            # The overdue ones first: they are the ones to chase. A sort
            # from a column header still sorts inside each group.
            order = ('-has_overdue', *order)
        # The racing colours of each owner, for the picture beside the name
        # (core/owner_pictures.py), in the same query.
        queryset = queryset.select_related('racing_colours', 'business')
        return queryset.order_by(*order)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['showing_archived'] = self.showing_archived
        context['archived_count'] = Owner.objects.archived().count()
        context['shows_money'] = self.shows_money
        context['shows_fix_reason'] = self.chosen.get('contact') == 'fix'
        context.update(self._filter_links())
        # The "Invoice from" column, and Select to set it for many owners
        # (owners_set_business): only with a choice of businesses.
        context['businesses'] = next((g.options for g in self.filter_groups if g.key == 'business'), [])
        context['main_business_name'] = context['businesses'][0][1] if context['businesses'] else ''
        context['can_set_business'] = bool(context['businesses']) and has_feature_access(self.request.user, 'owners', LEVEL_FULL)
        # The page's [Owners | Updates] switch (owners/_owners_switch.html).
        context['owners_view'] = 'owners'
        if settings.OWNER_UPDATES_ENABLED:
            from owner_updates.views import updates_waiting
            context['updates_waiting'] = updates_waiting()
        return context

    def _url(self, chosen, sort):
        """The list with these filters and this sort. It keeps the search
        and the archived tab, and starts again at page 1."""
        params = self.request.GET.copy()
        for key in (*owner_filters.PARAMS, 'sort', 'page'):
            params.pop(key, None)
        for key, value in chosen.items():
            params[key] = value
        if sort != OWNER_SORT_DEFAULT:
            params['sort'] = sort
        query = params.urlencode()
        return f'?{query}' if query else self.request.path

    def _filter_links(self):
        """The filter chips, the Filter menu and the sort headers."""
        sort, chosen = self.sort, self.chosen
        chips = [chip for chip in owner_filters.CHIPS if any(g.key == chip[0] for g in self.filter_groups)]
        # A chip changes the other chip's group, and keeps the rest of the menu.
        kept = {key: value for key, value in chosen.items() if key not in {chip[0] for chip in chips}}
        links = [{'label': 'All', 'url': self._url({}, sort), 'active': not chosen}]
        links += [
            {'label': label, 'url': self._url({**kept, key: value}, sort), 'active': chosen.get(key) == value}
            for key, value, label in chips
        ]
        active_column, direction, _ = OWNER_SORTS[sort]
        columns = {}
        for column, label, first, second, titles, needs_money in OWNER_SORT_COLUMNS:
            if needs_money and not self.shows_money:
                continue
            active = column == active_column
            # The next click: the other order of the column in use, or the
            # first order of another column.
            following = second if sort == first else first
            columns[column] = {
                'label': label,
                'url': self._url(chosen, following),
                'active': active,
                'direction': direction if active else '',
                'title': titles[0] if following == first else titles[1],
            }
        return {
            'owner_filter_links': links,
            'owner_sort_columns': columns,
            'filter_groups': self.filter_groups,
            'filter_count': len(chosen),
            'filter_summary': ' · '.join(g.value_label for g in self.filter_groups if g.value),
            'filter_clear_url': links[0]['url'],
        }


# The newest invoices on the owner's page; the list has them all.
PAGE_INVOICES = 5


class OwnerDetailView(FeatureAccessMixin, DetailView):
    feature = 'owners'
    access_level = LEVEL_VIEW
    model = Owner
    template_name = 'owners/owner_detail.html'
    context_object_name = 'owner'

    def get_queryset(self):
        # The racing colours for the picture and the colours card, in one query.
        return super().get_queryset().select_related('racing_colours')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['horses'], context['past_horses'] = _owner_horses(self.object)

        context['invoices'] = self.object.invoices.all()[:PAGE_INVOICES]
        context['invoice_count'] = self.object.invoices.count()
        context['documents'] = list(self.object.documents.all())
        context['documents_expired'] = sum(1 for doc in context['documents'] if doc.is_expired)
        context['extra_charges'] = _unbilled_charges(self.object)
        # One button, decided here: delete when nothing points at the
        # owner, otherwise archive (or say what blocks it).
        owner = self.object
        context['owner_has_history'] = owner.has_history
        context['archive_blockers'] = [] if owner.is_archived else owner.archive_blockers()
        context['history_entries'] = audit.history_for(owner)
        context['owner_has_invoices'] = context['invoice_count'] > 0
        if not context['owner_has_history']:
            context['legacy_ownership_count'] = owner.legacy_ownership_count
        context['owner_retention_years'] = settings.OWNER_RETENTION_YEARS
        context['money'] = _owner_money(self.request.user, owner, context['extra_charges'])
        if has_feature_access(self.request.user, 'invoices', LEVEL_VIEW):
            from invoicing.credit_views import card
            context['credit_card'] = card(owner)
        if settings.OWNER_UPDATES_ENABLED:
            from owner_updates.models import OwnerLink
            from owner_updates.views import owner_updates_context
            if owner.show_updates:
                context.update(owner_updates_context(owner))
            links = OwnerLink.objects.live().filter(owner=owner)
            context['owner_links'] = {
                'live': links.count(),
                'last_opened': links.aggregate(last=Max('last_opened_at'))['last'],
            }
        return context


def _owner_horses(owner):
    """The owner's horses, as (on the yard now, past horses).

    On the yard now: the owner has a share in the horse (or its open stay
    is billed to them) and the horse is current
    (``core.models.HorseQuerySet.current``).

    Past horses: all other horses the owner is linked to. That is a horse
    they own that left the yard, and a horse they do not own now but had
    a stay billed to them before (sold, or the owners changed). A sold
    horse can still be on the yard with its new owner: it then has
    ``owner_changed`` True. Each past horse has ``left_on``, the last day
    of the owner's last stay with it (or of its last stay), and
    ``left_stay``, that stay. Newest first.

    One query for all of them, split in Python. Each horse carries
    ``share_pct`` (this owner's share, or None) and its
    ``active_placements`` and ``last_placements``.
    """
    from django.db.models import Exists, OuterRef

    from ..models import is_past_horse

    active_placements = Prefetch(
        'placements',
        queryset=Placement.objects.filter(
            end_date__isnull=True
        ).select_related('location'),
        to_attr='active_placements',
    )
    last_placements = Prefetch(
        'placements',
        queryset=Placement.objects.select_related('location').order_by('-end_date', '-pk'),
        to_attr='last_placements',
    )
    shares = OwnershipShare.objects.filter(owner=owner)
    share_map = {s.horse_id: s.share_percentage for s in shares}

    all_horses = Horse.objects.filter(
        Exists(OwnershipShare.objects.filter(horse=OuterRef('pk'), owner=owner))
        | Exists(Placement.objects.filter(horse=OuterRef('pk'), owner=owner))
    ).prefetch_related(active_placements, last_placements)

    active_horses = []
    past_horses = []
    for horse in all_horses:
        horse.share_pct = share_map.get(horse.pk)
        owns_now = horse.pk in share_map or any(
            p.owner_id == owner.pk for p in horse.active_placements)
        if owns_now and not is_past_horse(horse):
            active_horses.append(horse)
            continue
        horse.owner_changed = not owns_now
        ended = [p for p in horse.last_placements if p.end_date]
        if horse.owner_changed:
            ended = [p for p in ended if p.owner_id == owner.pk] or ended
        horse.left_stay = max(ended, key=lambda p: (p.end_date, p.pk)) if ended else None
        horse.left_on = horse.left_stay.end_date if horse.left_stay else None
        past_horses.append(horse)
    past_horses.sort(key=lambda h: (h.left_on is not None, h.left_on), reverse=True)
    return active_horses, past_horses


PREVIEW_ROWS = 5


def owner_preview_context(user, owner):
    """What the owner pane shows (owners/partials/_preview_body.html).

    Shared by the owner list's pane and the Owner tab of the invoice
    list's pane, so the two always say the same thing. Money the user may
    not see is left out here, not only in the template.
    """
    horses, past_horses = _owner_horses(owner)
    extra_charges = []
    if has_feature_access(user, 'charges', LEVEL_VIEW):
        extra_charges = list(
            _unbilled_charges(owner)
        )
    invoices = []
    invoice_count = 0
    if has_feature_access(user, 'invoices', LEVEL_VIEW):
        invoice_count = owner.invoices.count()
        invoices = list(owner.invoices.all()[:PREVIEW_ROWS])
    context = {}
    if settings.OWNER_UPDATES_ENABLED and owner.show_updates and has_feature_access(user, 'owners', LEVEL_VIEW):
        from owner_updates.views import owner_updates_context
        context = owner_updates_context(owner)
    return {
        **context,
        'owner': owner,
        'horses': horses,
        'past_horses': past_horses,
        'money': _owner_money(user, owner, extra_charges),
        'extra_charges': extra_charges[:PREVIEW_ROWS],
        'extra_charge_count': len(extra_charges),
        'extra_charge_more': max(len(extra_charges) - PREVIEW_ROWS, 0),
        'invoices': invoices,
        'invoice_count': invoice_count,
        'documents': list(owner.documents.all()[:6]),
    }


@feature_required('owners', LEVEL_VIEW)
def owner_preview(request, pk):
    """The owner list's preview pane, and its sheet on a phone.

    A direct visit (or no JavaScript) goes to the owner's page instead, so
    every row on the list stays an ordinary link.
    """
    htmx = getattr(request, 'htmx', None)
    if not htmx or htmx.target != 'owner-preview-body':
        return redirect('owner_detail', pk=pk)
    owner = get_object_or_404(Owner.objects.select_related('racing_colours'), pk=pk)
    return render(
        request, 'owners/partials/preview.html',
        owner_preview_context(request.user, owner),
    )


@feature_required('owners')
def owner_contact_notes(request, pk):
    """How the owner likes to hear from the yard, and the yard's notes:
    the Edit of the Contact part of the owner's panel and page."""
    owner = get_object_or_404(Owner, pk=pk)
    in_popup = is_popup_request(request)
    if request.method == 'POST':
        form = OwnerContactNotesForm(request.POST, instance=owner)
        if form.is_valid():
            form.save()
            messages.success(request, f'Preferences and notes for {owner.name} saved.')
            if in_popup:
                return popup_saved_response()
            return redirect(safe_next(request, reverse('owner_detail', args=[owner.pk])))
    else:
        form = OwnerContactNotesForm(instance=owner)
    template = 'owners/partials/contact_notes_form.html' if in_popup else 'owners/contact_notes.html'
    return render(request, template, {'form': form, 'owner': owner, 'in_popup': in_popup, 'nav': 'owners'})


@feature_required('owners', LEVEL_VIEW)
def owner_documents(request, pk):
    """The owner's documents: in the side pop-out from the owner page, or a full page."""
    owner = get_object_or_404(Owner, pk=pk)
    in_popup = is_popup_request(request)
    template = 'owners/partials/_documents_sheet.html' if in_popup else 'owners/documents.html'
    return render(request, template, {
        'owner': owner, 'documents': owner.documents.all(), 'in_popup': in_popup, 'nav': 'owners',
    })


def _owner_money(user, owner, unbilled_charges):
    """The figures the owner page leads with (docs/UX_REVIEW_PLAN.md A3).

    Outstanding uses the aged-debtors rule: sent and overdue invoices, less
    live payments and credit notes. A figure is None when the user may not
    see that kind of money, so the page leaves the tile out.
    """
    from decimal import Decimal

    from django.db.models import DecimalField, ExpressionWrapper, F, Sum, Value
    from django.db.models.functions import Coalesce

    from invoicing.credit import NOT_RECEIVED, money_received
    from invoicing.models import LIVE_PAYMENTS, Invoice, Payment

    money = {'outstanding': None, 'drafts': None, 'last_payment': None, 'unbilled': None}
    if has_feature_access(user, 'invoices', LEVEL_VIEW):
        zero = Value(Decimal('0.00'))
        open_invoices = owner.invoices.filter(
            status__in=[Invoice.Status.SENT, Invoice.Status.OVERDUE],
        ).annotate(balance=ExpressionWrapper(
            F('total') - Coalesce(Sum('payments__amount', filter=LIVE_PAYMENTS), zero),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        ))
        money['outstanding'] = sum(
            (inv.balance for inv in open_invoices if inv.balance > 0), Decimal('0.00'))
        money['overdue'] = any(
            inv.balance > 0 and inv.status == Invoice.Status.OVERDUE for inv in open_invoices)
        money['drafts'] = owner.invoices.filter(status=Invoice.Status.DRAFT).aggregate(
            total=Coalesce(Sum('total'), zero))['total']
        money['last_payment'] = (
            Payment.objects.filter(invoice__owner=owner)
            .exclude(method__in=NOT_RECEIVED)
            .order_by('-date', '-pk').first()
        )
        credit = money_received().filter(owner=owner).order_by('-date', '-pk').first()
        if credit and (not money['last_payment'] or credit.date > money['last_payment'].date):
            money['last_payment'] = credit
    if has_feature_access(user, 'charges', LEVEL_VIEW):
        money['unbilled'] = sum((c.amount for c in unbilled_charges), Decimal('0.00'))
    return money


def _unbilled_charges(owner):
    """The owner's charges that the next invoice takes: not those up to the
    day that they were billed outside EquiTab."""
    charges = owner.extra_charges.filter(invoiced=False).select_related('horse')
    return charges.filter(date__gt=owner.billed_until) if owner.billed_until else charges


# The owner form's groups after Contact, as the full page draws them
# (owners/owner_form.html). The pop-up's grid draws Contact; these follow
# it under their own headings (owners/partials/_form_groups.html).
OWNER_FORM_GROUPS = (
    ('Invoices and payments', ('invoice_email', 'account_code', 'invoice_reference',
                               'invoice_per_horse', 'billed_until', 'pause_reminders')),
    ('Updates and reminders', ('updates_email', 'email_health_reminders', 'show_updates')),
    ('Notes', ('notes',)),
)


class OwnerFormGroups:
    """The pop-up sheet shows the owner form in the page's four groups."""

    popup_extra_template = 'owners/partials/_form_groups.html'
    popup_deferred_fields = tuple(name for _, names in OWNER_FORM_GROUPS for name in names)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['owner_form_groups'] = OWNER_FORM_GROUPS
        return context


class OwnerCreateView(OwnerFormGroups, PopupFormMixin, FeatureAccessMixin, CreateView):
    feature = 'owners'
    model = Owner
    form_class = OwnerForm
    template_name = 'owners/owner_form.html'
    success_url = reverse_lazy('owner_list')


class OwnerUpdateView(OwnerFormGroups, PopupFormMixin, FeatureAccessMixin, UpdateView):
    feature = 'owners'
    model = Owner
    form_class = OwnerForm
    template_name = 'owners/owner_form.html'

    def get_success_url(self):
        return reverse_lazy('owner_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Owner '{self.object.name}' updated.")
        return response


@feature_required('owners')
@require_POST
def owners_set_business(request):
    """Set "Invoice from" for the ticked owners of the list.

    Only the owners change. A draft keeps the business it was made with
    (invoicing/businesses.py), so the message counts the ones that differ.
    """
    from invoicing import businesses
    from invoicing.models import Invoice

    if not has_feature_access(request.user, 'invoices', LEVEL_VIEW):
        raise PermissionDenied
    back = redirect(safe_next(request, reverse('owner_list')))
    try:
        business = businesses.from_choice(request.POST.get('business', ''))
    except BillingBusiness.DoesNotExist:
        messages.error(request, 'No owner was changed. Choose a business.')
        return back
    ids = {int(pk) for pk in request.POST.getlist('owner_ids') if pk.isdecimal()}
    owners = list(Owner.objects.filter(pk__in=ids))
    if not owners:
        messages.error(request, 'No owner was changed. Select one or more owners.')
        return back
    changed = [owner for owner in owners if owner.business_id != (business and business.pk)]
    with transaction.atomic():
        # One save each, not update(): the change history keeps who and when.
        for owner in changed:
            owner.business = business
            owner.save(update_fields=['business', 'updated_at'])
    name = businesses.name_of(business)
    if changed:
        text = f"{len(changed)} owner{pluralize(len(changed))} changed. New invoices are from {name}."
    else:
        text = f"No change: {name} was already set."
    messages.success(request, text)
    drafts = Invoice.objects.filter(owner__in=owners, status=Invoice.Status.DRAFT).exclude(business=business).count()
    if drafts:
        messages.warning(
            request,
            f"{drafts} draft invoice{pluralize(drafts)} of {'this owner' if len(owners) == 1 else 'these owners'} "
            f"{'is' if drafts == 1 else 'are'} still from another business. Change Invoice from on each draft before you push it to Xero.")
    return back


# ── Archive / restore / delete ───────────────────────────────────────────
#
# An owner with history is archived: hidden from the Owners page and every
# picker, with every stay and invoice kept. Only an owner nothing points at
# is deleted. The owner page shows one button and says which it will do;
# the delete view also falls back to archiving if history appeared since
# the page was drawn.

def _archive_owner(owner):
    """Archive one owner. Returns the blocking reasons (empty = archived)."""
    blockers = owner.archive_blockers()
    if blockers:
        return blockers
    owner.is_archived = True
    owner.archived_at = timezone.now()
    owner.save(update_fields=['is_archived', 'archived_at', 'updated_at'])
    return []


@feature_required('owners')
@require_POST
def owner_archive(request, pk):
    """Archive an owner: hide them from lists and pickers, keep the records."""
    owner = get_object_or_404(Owner, pk=pk)
    fallback = reverse('owner_detail', kwargs={'pk': owner.pk})
    if owner.is_archived:
        messages.info(request, f"{owner.name} is already archived.")
        return redirect(safe_next(request, fallback))
    blockers = _archive_owner(owner)
    if blockers:
        messages.error(request, f"{owner.name} can't be archived. " + ' '.join(blockers))
    else:
        messages.success(
            request,
            f"{owner.name} archived. Their stays and invoices are kept, and "
            "you can restore them from their page.",
        )
    return redirect(safe_next(request, fallback))


@feature_required('owners')
@require_POST
def owner_restore(request, pk):
    """Bring an archived owner back into lists and pickers."""
    owner = get_object_or_404(Owner, pk=pk)
    if owner.is_archived:
        owner.is_archived = False
        owner.archived_at = None
        owner.save(update_fields=['is_archived', 'archived_at', 'updated_at'])
        messages.success(request, f"{owner.name} restored.")
    else:
        messages.info(request, f"{owner.name} is already in use.")
    return redirect(safe_next(request, reverse('owner_detail', kwargs={'pk': owner.pk})))


@feature_required('owners')
@require_POST
def owner_delete(request, pk):
    """Delete an owner nothing points at; archive one with history instead."""
    owner = get_object_or_404(Owner, pk=pk)
    fallback = reverse('owner_detail', kwargs={'pk': owner.pk})
    if owner.has_history:
        blockers = _archive_owner(owner)
        if blockers:
            messages.error(
                request,
                f"{owner.name} has history, so they can only be archived, and "
                "not yet: " + ' '.join(blockers),
            )
            return redirect(safe_next(request, fallback))
        messages.success(
            request,
            f"{owner.name} has stays or invoices, so they were archived rather "
            "than deleted. Every record is kept.",
        )
        return redirect(safe_next(request, fallback))

    name = owner.name
    # Delete the copies a plain delete leaves behind: the owner's record
    # history (email, phone, notes) and the files of their documents.
    from django.db import transaction
    from django.db.models.deletion import ProtectedError

    from .. import gdpr

    try:
        with transaction.atomic():
            gdpr.delete_documents(owner)
            gdpr.delete_picture(owner)
            # Legacy dated ownership rows go with the owner: the delete
            # confirmation names them (docs/OWNERSHIP_WITH_DATES_PLAN.md).
            owner.horse_ownerships.all().delete()
            owner_pk = owner.pk
            owner.delete()
            # After the delete: it writes a last history row of its own.
            Owner.history.filter(id=owner_pk).delete()
    except ProtectedError:
        _archive_owner(owner)
        messages.success(
            request,
            f"{name} still has records, so they were archived rather than deleted.",
        )
        return redirect(safe_next(request, fallback))
    messages.success(request, f"{name} deleted.")
    return redirect(safe_next(request, reverse('owner_list')))
