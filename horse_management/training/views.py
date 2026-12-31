"""Training pages: the Log, Set up, and the pop-up forms (phase 1)."""

from datetime import date, timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Max, Prefetch, Q
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, ListView, UpdateView

from core.models import Horse
from core.permissions import (
    LEVEL_FULL, LEVEL_VIEW, FeatureAccessMixin, feature_required, has_feature_access,
)
from core.views._next import safe_next
from core.views._popup import PopupFormMixin, is_popup_request, popup_saved_response

from . import board, charges, load, overview, plan, planner, profile, services, share
from .access import TrainingEnabledMixin, training_enabled
from .forms import (
    ActivityForm, BoardSettingsForm, DayNoteForm, HorseTrainingForm, LotDayForm, LotForm, RiderForm,
    TrainingNoteForm, VenueForm, WeekPlanForm, WorkTypeForm, parse_who, who_value,
)
from .models import (
    Activity, DayNote, HorseTraining, Lot, LotDay, LotMember, Rider, TrainingNote, TrainingSettings, Venue,
    WorkType,
)

STATUS_FILTERS = [
    ('done', 'Done'),
    ('planned', 'Planned'),
    ('not_confirmed', 'Not confirmed'),
    ('not_done', 'Did not work'),
]


def _date_label(day):
    return f"{day:%a} {day.day} {day:%b %Y}"


def _charge_feedback(request, counts):
    """Phase 5: say when a charge could not be made. Prices are not shown (D11)."""
    if counts and counts.get('no_owner'):
        messages.warning(
            request,
            "Training recorded, but no charge was made: the horse has no current owner to bill.",
        )


def _report(request, result, done_word, horse=None):
    """One message for a status change on one or many rows. ``horse``: the
    horse of the one row that the person changed, so the message names it."""
    if result.changed:
        noun = 'record' if result.changed == 1 else 'records'
        who = horse.name if horse else f"{result.changed} {noun}"
        messages.success(request, f"{who} marked {done_word}.")
    if result.future:
        messages.warning(
            request,
            f"{result.future} not changed: work cannot be Done on a date after today.",
        )
    if result.other:
        messages.info(request, f"{result.other} not changed: only Planned work can be changed this way.")
    if result.left:
        messages.warning(
            request,
            f"{result.left} not changed: the horse left the yard before that date. "
            "Mark the work Did not work, or remove it.",
        )
    if not (result.changed or result.future or result.other or result.left):
        messages.info(request, "Nothing was changed.")
    charges.warn_no_owner(request, result.charges.get('no_owner', 0))


# The squares of "Work this week", and what each one means (load.day_cell).
WEEK_KEY = [
    ('E', 'easy', 'Easy'), ('S', 'steady', 'Steady'), ('F', 'fast', 'Fast'), ('R', 'rest', 'Rest'),
    ('×', 'missed', 'Did not work'), ('?', 'planned', 'Planned, not done yet'), ('', 'none', 'Nothing recorded'),
]


# ─── Home and Log ────────────────────────────────────────────────────

@training_enabled
@feature_required('training', LEVEL_VIEW)
def training_home(request):
    """The Overview: the sidebar's Training link and the first tab
    (docs/TRAINING_DASHBOARD_PLAN.md, T1 and T2)."""
    today = timezone.localdate()
    lot = None
    lot_param = request.GET.get('lot', '')
    if lot_param.isdigit():
        lot = Lot.objects.active().filter(pk=int(lot_param)).first()
    data = overview.build(
        today, lot=lot, show_health=has_feature_access(request.user, 'health', LEVEL_VIEW),
    )
    # No board yet: what it would start with. The board page starts it, where
    # the person can choose the horses first.
    start_preview = None
    if not data['today_data']['lot_days']:
        start_preview = board.preview_board(today)
        if lot is not None:
            start_preview.lot_days = [ld for ld in start_preview.lot_days if ld.lot_id == lot.pk]
    return render(request, 'training/overview.html', {
        **data,
        'today': today,
        'can_change': has_feature_access(request.user, 'training', LEVEL_FULL),
        'start_preview': start_preview,
        'week_key': WEEK_KEY,
        'day_note': DayNote.objects.filter(date=today).first(),
        'training_tab': 'overview',
    })


class ActivityLogView(TrainingEnabledMixin, FeatureAccessMixin, ListView):
    """The Log tab. ``?format=csv`` downloads every row the filters give."""

    def get(self, request, *args, **kwargs):
        if request.GET.get('format') == 'csv':
            return self.csv()
        return super().get(request, *args, **kwargs)

    def csv(self):
        from core.csv_export import csv_response
        rows = self.get_queryset().select_related('rider', 'venue').order_by('date', 'horse__name', 'pk')
        header = ['Date', 'Horse', 'Lot', 'Work', 'Effort', 'Minutes', 'Status', 'Reason',
                  'Rider', 'Venue', 'Gear', 'Notes', 'How it went', 'Instruction']
        data = (
            [a.date, a.horse.name, a.lot_day.lot.name if a.lot_day_id else '', a.work_type.name,
             a.effort_label, a.minutes, a.status_label, a.get_reason_display() if a.reason else '',
             a.rider_label, a.venue.name if a.venue_id else '', a.gear, a.notes, a.rating_label, a.instructions]
            for a in rows
        )
        return csv_response(f'training-log-{timezone.localdate().isoformat()}', header, data)

    feature = 'training'
    access_level = LEVEL_VIEW
    model = Activity
    template_name = 'training/log.html'
    context_object_name = 'activities'
    paginate_by = 50

    def _filters(self):
        get = self.request.GET
        return {
            'horse': get.get('horse', '') if get.get('horse', '').isdigit() else '',
            'lot': get.get('lot', '') if get.get('lot', '').isdigit() else '',
            'work_type': get.get('work_type', '') if get.get('work_type', '').isdigit() else '',
            'status': get.get('status', '') if get.get('status', '') in dict(STATUS_FILTERS) else '',
            'date_from': get.get('date_from', ''),
            'date_to': get.get('date_to', ''),
        }

    def get_queryset(self):
        queryset = Activity.objects.select_related('horse', 'work_type', 'updated_by', 'lot_day__lot')
        f = self._filters()
        if f['horse']:
            queryset = queryset.filter(horse_id=f['horse'])
        if f['lot']:
            # Work done in the lot on the board; work outside the board
            # counts for the lot the horse is in now.
            queryset = queryset.filter(
                Q(lot_day__lot_id=f['lot']) | Q(lot_day__isnull=True, horse__lot_members__lot_id=f['lot'])
            )
        if f['work_type']:
            queryset = queryset.filter(work_type_id=f['work_type'])
        if f['status'] == 'not_confirmed':
            queryset = queryset.not_confirmed()
        elif f['status']:
            queryset = queryset.filter(status=f['status'])
        for key, lookup in (('date_from', 'date__gte'), ('date_to', 'date__lte')):
            try:
                if f[key]:
                    queryset = queryset.filter(**{lookup: f[key]})
            except Exception:   # a malformed date in the address: ignore it
                f[key] = ''
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filters = self._filters()
        context.update({
            'filters': filters,
            'filter_query': urlencode({k: v for k, v in filters.items() if v}),
            'status_filters': STATUS_FILTERS,
            'horses': Horse.objects.filter(activities__isnull=False).distinct().order_by('name').only('pk', 'name'),
            'work_types': WorkType.objects.all(),
            'lots': Lot.objects.all(),
            'reasons': Activity.Reason.choices,
            'can_change': has_feature_access(self.request.user, 'training', LEVEL_FULL),
            'not_confirmed_count': Activity.objects.not_confirmed().count(),
            'today': timezone.localdate(),
            'training_tab': 'log',
        })
        return context


@training_enabled
@feature_required('training')
@require_POST
def log_mark(request):
    """Mark the ticked rows of the Log Done or Did not work."""
    ids = [i for i in request.POST.getlist('ids') if i.isdigit()]
    action = request.POST.get('action', '')
    back = safe_next(request, reverse('training_log'))
    if not ids:
        messages.info(request, "Tick at least one row first.")
        return redirect(back)
    if action == 'done':
        _report(request, services.mark_done(ids, user=request.user), 'Done')
    elif action == 'not_done':
        reason = request.POST.get('reason', '')
        if reason not in Activity.Reason.values:
            messages.error(request, "Choose why the horses did not work.")
            return redirect(back)
        _report(request, services.mark_not_done(ids, reason, user=request.user), 'Did not work')
    else:
        return HttpResponseBadRequest('Unknown action')
    return redirect(back)


# ─── One record ──────────────────────────────────────────────────────

def record_version(activity):
    """A value that changes each time the record is saved.

    The form for a saved record carries it. A save with an old value is
    refused (ActivityUpdateView): someone changed the record after the
    form opened.
    """
    return activity.updated_at.isoformat() if activity.updated_at else ''


class ActivityFormViewMixin:
    """Shared by add and change: who did it, where to go after.

    It comes before PopupFormMixin in the bases, so its pop-up template wins.
    """

    feature = 'training'
    model = Activity
    form_class = ActivityForm
    template_name = 'training/activity_form.html'
    popup_template_name = 'training/partials/activity_form_popup.html'

    def get_success_url(self):
        if 'save_and_add' in self.request.POST:
            query = self.request.GET.urlencode()
            return self.request.path + (f'?{query}' if query else '')
        horse_id = self.request.GET.get('horse', '')
        if horse_id.isdigit():
            fallback = reverse('horse_detail', kwargs={'pk': horse_id})
        elif self.object is not None and self.object.pk:
            fallback = reverse('horse_detail', kwargs={'pk': self.object.horse_id})
        else:
            fallback = reverse('training_log')
        return safe_next(self.request, fallback)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context.get('form')
        status = form['status'].value() if form is not None else Activity.Status.DONE
        context['initial_status'] = status or Activity.Status.DONE
        record = getattr(self, 'object', None)
        # A saved record: the form carries its version (record_version).
        context['record_version'] = record_version(record) if record is not None and record.pk else ''
        return context


class ActivityCreateView(TrainingEnabledMixin, ActivityFormViewMixin, PopupFormMixin,
                         FeatureAccessMixin, CreateView):

    def get_initial(self):
        initial = super().get_initial()
        horse_id = self.request.GET.get('horse', '')
        if horse_id.isdigit():
            initial['horse'] = horse_id
        day = self.request.GET.get('date', '')
        if day:
            initial['date'] = day
        return initial

    def form_valid(self, form):
        form.instance.source = Activity.Source.HORSE
        form.instance.created_by = self.request.user
        form.instance.updated_by = self.request.user
        activity = form.instance
        messages.success(
            self.request,
            f"Recorded {activity.work_type.name} for {activity.horse.name} on {_date_label(activity.date)}"
            f" ({activity.get_status_display().lower()}).",
        )
        response = super().form_valid(form)
        _charge_feedback(self.request, charges.sync([self.object]))
        return response


class ActivityUpdateView(TrainingEnabledMixin, ActivityFormViewMixin, PopupFormMixin,
                         FeatureAccessMixin, UpdateView):

    def get_queryset(self):
        return Activity.objects.select_related('horse', 'work_type')

    def form_valid(self, form):
        # Phase 5: a record whose charge is on a live invoice is not changed.
        # The row is locked from the check to the save, so an invoice made
        # in between waits (charges.sync locks the same row).
        with transaction.atomic():
            locked = (
                Activity.objects.select_for_update(of=('self',))
                .select_related('horse', 'extra_charge', 'updated_by').get(pk=self.object.pk)
            )
            # The sheet posts every field. If someone changed the record
            # after this sheet opened (Done on the board, for example), a
            # save put the old values back: Done became Planned again and
            # its charge was removed. So such a save is refused.
            sent = self.request.POST.get('version', '')
            if sent and sent != record_version(locked):
                return self._changed_since_opened(locked)
            billed = charges.refuse_if_billed([locked])
            if billed:
                form.add_error(None, charges.billed_message(billed))
                return self.form_invalid(form)
            form.instance.updated_by = self.request.user
            board.apply_row_edit(form.instance, set(form.changed_data))
            if 'work_type' in form.changed_data:
                charges.reset_cost(form.instance)   # the new work's price
            response = super().form_valid(form)
            counts = charges.sync([self.object])
        messages.success(self.request, f"Training record for {form.instance.horse.name} saved.")
        _charge_feedback(self.request, counts)
        return response

    def _changed_since_opened(self, current):
        """Show the record as it is now, with a notice. Nothing is saved."""
        self.object = current
        kwargs = self.get_form_kwargs()
        kwargs.pop('data', None)
        kwargs.pop('files', None)
        kwargs['instance'] = current
        who = current.updated_by
        name = (who.get_full_name() or who.get_username()) if who else 'Someone'
        when = timezone.localtime(current.updated_at)
        day = 'today' if when.date() == timezone.localdate() else f"on {date_format(when, 'j M')}"
        notice = (
            f"{name} changed this record {day} at {when:%H:%M}, after you opened it. "
            "Nothing was saved. This is the record as it is now: make your change again."
        )
        return self.render_to_response(
            self.get_context_data(form=self.get_form_class()(**kwargs), changed_notice=notice)
        )


@training_enabled
@feature_required('training')
def activity_delete(request, pk):
    """Ask, then delete one record. Deleting is for mistakes; history keeps it."""
    activity = get_object_or_404(Activity.objects.select_related('horse', 'work_type'), pk=pk)
    back = safe_next(request, reverse('horse_detail', kwargs={'pk': activity.horse_id}))
    if request.method == 'POST':
        name = activity.horse.name
        billed = charges.refuse_if_billed([activity])
        if billed:
            messages.error(request, charges.billed_message(billed, 'record'))
            if is_popup_request(request):
                return popup_saved_response()
            return redirect(back)
        if activity.extra_charge_id and not activity.extra_charge.is_deleted:
            activity.extra_charge.delete()  # phase 5: its unbilled charge goes too
        activity.delete()
        messages.success(request, f"Training record for {name} deleted.")
        if is_popup_request(request):
            return popup_saved_response()
        return redirect(back)
    template = 'training/partials/activity_delete.html' if is_popup_request(request) else 'training/activity_delete.html'
    return render(request, template, {'activity': activity, 'next': back})


@training_enabled
@feature_required('training')
@require_POST
def activity_mark(request, pk):
    """Mark done or Did not work on one row (the horse page's Training card)."""
    activity = get_object_or_404(Activity.objects.select_related('horse'), pk=pk)
    horse = activity.horse
    back = safe_next(request, reverse('horse_detail', kwargs={'pk': activity.horse_id}))
    action = request.POST.get('action', '')
    if action == 'done':
        _report(request, services.mark_done([activity.pk], user=request.user), 'Done', horse)
    elif action == 'not_done':
        reason = request.POST.get('reason', '')
        if reason not in Activity.Reason.values:
            messages.error(request, "Choose why the horse did not work.")
            return redirect(back)
        word = f"Did not work: {Activity.Reason(reason).label}"
        _report(request, services.mark_not_done([activity.pk], reason, user=request.user), word, horse)
    elif action == 'planned':
        _report(request, services.mark_planned([activity.pk], user=request.user), 'Planned again', horse)
    elif action == 'undo_done':
        # Board redesign, B1: the Undo of one horse's Done.
        result, billed = services.unmark_done([activity.pk], user=request.user)
        if billed:
            messages.error(request, charges.billed_message(billed, 'record'))
        else:
            _report(request, result, 'Planned again', horse)
    else:
        return HttpResponseBadRequest('Unknown action')
    return redirect(back)


# ─── Set up: work types ──────────────────────────────────────────────

@training_enabled
@feature_required('training')
def training_setup(request):
    # An aggregate drops Meta.ordering, so the order is given here.
    work_types = WorkType.objects.annotate(uses=Count('activities')).order_by('position', 'name')
    board_form = BoardSettingsForm(instance=TrainingSettings.load())
    if request.method == 'POST':
        board_form = BoardSettingsForm(request.POST, instance=TrainingSettings.load())
        if board_form.is_valid():
            board_form.save()
            messages.success(request, "Lot board setting saved.")
            return redirect('training_setup')
    lots = list(Lot.objects.active().select_related('usual_work_type').prefetch_related(
        'week_plan__work_type', 'week_plan__venue'))
    for lot in lots:
        by_day = {p.weekday: p for p in lot.week_plan.all()}
        lot.week = [by_day.get(day) for day in range(7)]
    return render(request, 'training/setup.html', {
        # Phase 5 (D11): prices show only to roles that can see charges.
        'show_prices': has_feature_access(request.user, 'charges', LEVEL_VIEW),
        'active_types': [w for w in work_types if w.is_active],
        'archived_types': [w for w in work_types if not w.is_active],
        'board_form': board_form,
        'venues': Venue.objects.all(),
        'riders': Rider.objects.select_related('user'),
        'week_lots': lots,
        'weekdays': ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        'training_tab': 'setup',
    })


class WorkTypeFormViewMixin:
    feature = 'training'
    model = WorkType
    form_class = WorkTypeForm
    template_name = 'training/work_type_form.html'
    popup_add_another = False

    def get_success_url(self):
        return reverse('training_setup')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['can_set_price'] = has_feature_access(self.request.user, 'charges', LEVEL_FULL)
        return kwargs


class WorkTypeCreateView(TrainingEnabledMixin, WorkTypeFormViewMixin, PopupFormMixin,
                         FeatureAccessMixin, CreateView):
    def form_valid(self, form):
        messages.success(self.request, f"Work type {form.instance.name} added.")
        return super().form_valid(form)


class WorkTypeUpdateView(TrainingEnabledMixin, WorkTypeFormViewMixin, PopupFormMixin,
                         FeatureAccessMixin, UpdateView):
    def form_valid(self, form):
        messages.success(self.request, f"Work type {form.instance.name} saved.")
        return super().form_valid(form)


@training_enabled
@feature_required('training')
@require_POST
def work_type_archive(request, pk):
    """Archive a work type, or bring it back. Old records keep its name."""
    work_type = get_object_or_404(WorkType, pk=pk)
    work_type.is_active = not work_type.is_active
    work_type.save(update_fields=['is_active'])
    if work_type.is_active:
        messages.success(request, f"{work_type.name} is back in the lists.")
    else:
        messages.success(request, f"{work_type.name} archived. Old records keep it.")
    return redirect('training_setup')


# ─── Phase 2a: lots and training status ──────────────────────────────

@training_enabled
@feature_required('training', LEVEL_VIEW)
def training_lots(request):
    """The Lots tab: the standing lots, their horses in order (8.3)."""
    members = LotMember.objects.select_related('horse', 'horse__training').order_by('position', 'pk')
    # A one-day lot (planner phase 3) is on its board only, not on this tab.
    lots = list(Lot.objects.filter(one_day=False).select_related('usual_work_type').prefetch_related(Prefetch('members', queryset=members)))
    for lot in lots:
        everyone = list(lot.members.all())
        lot.on_yard = [m for m in everyone if m.horse.is_active]
        lot.left_yard = [m for m in everyone if not m.horse.is_active]
    in_work_no_lot = (
        Horse.objects.filter(is_active=True, training__status__in=HorseTraining.ON_BOARD, lot_members__isnull=True)
        .order_by('name').only('pk', 'name')
    )
    return render(request, 'training/lots.html', {
        'lots': [lot for lot in lots if lot.is_active],
        'archived_lots': [lot for lot in lots if not lot.is_active],
        'other_lots': Lot.objects.active(),
        'in_work_no_lot': list(in_work_no_lot),
        'can_change': has_feature_access(request.user, 'training', LEVEL_FULL),
        'boards_started': board.boards_started_from(timezone.localdate()),
        'training_tab': 'lots',
    })


class LotFormViewMixin:
    feature = 'training'
    model = Lot
    form_class = LotForm
    template_name = 'training/lot_form.html'
    popup_add_another = False

    def get_success_url(self):
        return reverse('training_lots')


class LotCreateView(TrainingEnabledMixin, LotFormViewMixin, PopupFormMixin, FeatureAccessMixin, CreateView):
    def get_initial(self):
        initial = super().get_initial()
        top = Lot.objects.order_by('-position').values_list('position', flat=True).first()
        initial['position'] = 0 if top is None else top + 1
        return initial

    def form_valid(self, form):
        messages.success(self.request, f"{form.instance.name} added. Now add its horses.")
        return super().form_valid(form)


class LotUpdateView(TrainingEnabledMixin, LotFormViewMixin, PopupFormMixin, FeatureAccessMixin, UpdateView):
    def form_valid(self, form):
        messages.success(self.request, f"{form.instance.name} saved.")
        return super().form_valid(form)


@training_enabled
@feature_required('training')
@require_POST
def lot_archive(request, pk):
    """Archive an empty lot, or bring an archived one back (7.3)."""
    lot = get_object_or_404(Lot, pk=pk)
    if lot.is_active:
        error = services.archive_lot(lot)
        if error:
            messages.error(request, error)
        else:
            messages.success(request, f"{lot.name} archived.")
    else:
        lot.is_active = True
        lot.save(update_fields=['is_active'])
        messages.success(request, f"{lot.name} is back.")
    return redirect('training_lots')


def _no_horse_ticked(request):
    """The two horse pickers stay open when a person saves with no tick."""
    return "Tick at least one horse." if request.method == 'POST' else ''


@training_enabled
@feature_required('training')
def lot_add_horses(request, pk):
    """Pick horses for a lot. A horse in another lot shows that lot's name."""
    lot = get_object_or_404(Lot, pk=pk, is_active=True, one_day=False)
    ids = [i for i in request.POST.getlist('horses') if i.isdigit()]
    if ids:
        horses = list(Horse.objects.filter(pk__in=ids).order_by('name'))
        result = services.add_to_lot(lot, horses)
        if result.added:
            names = ', '.join(h.name for h in result.added)
            messages.success(request, f"Added to {lot.name}: {names}.")
        if result.started_work:
            names = ', '.join(h.name for h in result.started_work)
            messages.info(request, f"Now In work: {names}.")
        for horse, other in result.already:
            messages.warning(request, f"{horse.name} is already in {other.name}. Use Move to.")
        if result.left:
            messages.warning(request, f"Not added, as they have left the yard: {', '.join(h.name for h in result.left)}.")
        if is_popup_request(request):
            return popup_saved_response()
        return redirect('training_lots')
    current = dict(LotMember.objects.values_list('horse_id', 'lot__name'))
    candidates = [
        {'horse': h, 'lot_name': current.get(h.pk, '')}
        for h in Horse.objects.filter(is_active=True).order_by('name').only('pk', 'name')
    ]
    template = 'training/partials/lot_add_horses.html' if is_popup_request(request) else 'training/lot_add_horses.html'
    return render(request, template, {'lot': lot, 'candidates': candidates, 'error': _no_horse_ticked(request)})


@training_enabled
@feature_required('training')
@require_POST
def lot_member_action(request, pk):
    """Up, Down, Move to another lot, or Remove, for one horse in a lot."""
    member = get_object_or_404(LotMember.objects.select_related('horse', 'lot'), pk=pk)
    action = request.POST.get('action', '')
    horse = member.horse
    if action in ('up', 'down'):
        services.move_member(member, action)
    elif action == 'remove':
        services.remove_from_lot(horse)
        removed = 0
        if request.POST.get('also_boards'):
            removed = board.remove_from_started_boards(horse, member.lot)
        note = f" Taken off {removed} planned day{'s' if removed != 1 else ''} on the board." if removed else ''
        messages.success(request, f"{horse.name} removed from {member.lot.name}.{note}")
    elif action == 'move':
        target_id = request.POST.get('lot', '')
        target = Lot.objects.active().filter(pk=target_id).first() if target_id.isdigit() else None
        if target is None:
            messages.error(request, "Choose the lot to move to.")
        else:
            services.move_to_lot(horse, target)
            messages.success(request, f"{horse.name} moved to {target.name}.")
    else:
        return HttpResponseBadRequest('Unknown action')
    return redirect(safe_next(request, reverse('training_lots')))


@training_enabled
@feature_required('training')
def horse_training_edit(request, horse_pk):
    """Training status and standing lot for one horse (the horse card's Change)."""
    horse = get_object_or_404(Horse, pk=horse_pk)
    row = HorseTraining.objects.filter(horse=horse).first()
    current_lot = services.standing_lot(horse)
    initial = {
        'status': row.status if row else HorseTraining.Status.NOT_IN_TRAINING,
        'status_since': row.status_since if row else timezone.localdate(),
        'lot': current_lot,
        'notes': row.notes if row else '',
        'review_on': row.review_on if row else None,
        'default_who': who_value(row.default_rider_id, row.default_rider_is_owner) if row else '',
        'default_gear': row.default_gear if row else '',
        'days_per_week': row.days_per_week if row else None,
    }
    form = HorseTrainingForm(request.POST or None, initial=initial, current_lot=current_lot)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        chose_status = 'status' in form.changed_data
        if chose_status and 'status_since' not in form.changed_data:
            # A new status with the date left as it was starts today. The
            # old date is when the old status started, not the new one.
            data['status_since'] = timezone.localdate()
        new_lot = data['lot']
        if new_lot is None and current_lot is not None:
            services.remove_from_lot(horse)
        elif new_lot is not None and (current_lot is None or new_lot.pk != current_lot.pk):
            if not horse.is_active:
                messages.warning(request, f"{horse.name} has left the yard, so cannot join a lot.")
            else:
                services.move_to_lot(horse, new_lot, auto_status=not chose_status, day=data['status_since'])
        if chose_status or {'status_since', 'notes', 'review_on'} & set(form.changed_data):
            # Status not chosen: keep the status the horse has now, which a
            # move into a lot may have just set to In work.
            status = data['status'] if chose_status else services.training_status(horse)
            services.set_status(
                horse, status, data['status_since'], notes=data['notes'],
                since=data['status_since'] if 'status_since' in form.changed_data else None,
                review_on=data['review_on'],
            )
        if 'default_who' in form.changed_data or 'default_gear' in form.changed_data:
            rider, is_owner = parse_who(data['default_who'])
            services.set_defaults(horse, rider=rider, rider_is_owner=is_owner, gear=data['default_gear'])
        if 'days_per_week' in form.changed_data:
            services.set_days_per_week(horse, data['days_per_week'])
        if chose_status and data.get('update_boards'):
            effect = board.apply_status_to_boards(horse, data['status'], data['status_since'], user=request.user)
            if effect.not_done or effect.removed:
                messages.info(request, f"Lot boards changed for {horse.name}: "
                                       f"{effect.not_done} marked Did not work, {effect.removed} planned day"
                                       f"{'s' if effect.removed != 1 else ''} removed.")
            if effect.added_to:
                messages.info(request, f"{horse.name} is on today's board in {effect.added_to.lot.name}.")
        messages.success(request, f"Training for {horse.name} saved.")
        if is_popup_request(request):
            return popup_saved_response()
        return redirect(reverse('horse_detail', kwargs={'pk': horse.pk}) + '#training')
    template = 'training/partials/horse_training_form.html' if is_popup_request(request) else 'training/horse_training_form.html'
    return render(request, template, {
        'horse': horse, 'form': form,
        'boards_started': board.boards_started_from(timezone.localdate()),
    })


# ─── Phase 2b: the lot board ─────────────────────────────────────────

def _parse_day(value):
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise Http404("Not a date.")
    if not 1900 <= day.year <= 2999:    # the pages add and take days: keep clear of the limits
        raise Http404("Not a date.")
    return day


def _board_url(day, anchor=''):
    if day == timezone.localdate():
        url = reverse('training_board')
    else:
        url = reverse('training_board_day', args=[day.isoformat()])
    return url + (f'#{anchor}' if anchor else '')


START_HINTS = {
    'lots': "Each lot with its usual work, and its horses in their order.",
    'week_plan': "Each lot's work and venue for this day of the week, from the week plan.",
    'copy': "The lots, work, riders and gear of the last board. A horse's own work is kept.",
    'empty': "The lots with no horses. You add the horses.",
}


def _board_start(request, day, settings_row, last_board, can_change):
    """A date with no board: what a new board starts with, for the way the
    person chose (``?source=``) or the yard's usual way. Nothing is saved:
    ``board.preview_board`` only reads (principle 5.3)."""
    from .forms import rider_choices
    asked = request.GET.get('source', '')
    if not can_change or asked not in TrainingSettings.OFFERED_SOURCES:
        asked = settings_row.board_source
    preview = board.preview_board(day, asked)
    labels = dict(TrainingSettings.BoardSource.choices)
    sources = []
    for value in TrainingSettings.OFFERED_SOURCES:
        label = labels[value]
        if value == 'week_plan':
            label = f"From the week plan ({day:%A})"
        elif value == 'copy':
            label = (f"Copy {last_board:%a} {last_board.day} {last_board:%b}" if last_board
                     else "Copy the last board (there is none yet)")
        sources.append({
            'value': value, 'label': label, 'on': value == preview.source,
            'usual': value == settings_row.board_source, 'disabled': value == 'copy' and last_board is None,
        })
    if preview.nothing:
        note = f"The week plan has no lots on {day:%A}."
    elif asked == 'copy' and preview.source != 'copy':
        note = "There is no earlier board to copy. A new board starts from the lots."
    else:
        note = preview.note
    return {
        'preview': preview, 'start_sources': sources, 'start_note': note,
        'start_hint': START_HINTS.get(preview.source, ''),
        'start_choices': board.start_choices(preview) if can_change and preview.lot_days else None,
        'start_riders': rider_choices() if can_change and preview.lot_days else [],
    }


_ROW = 987654321      # a number no real row or horse has, swapped for the real one


def _row_links():
    """The links of a board row, as patterns: {row} and {horse}."""
    def pattern(name, kind):
        return reverse(name, args=[_ROW]).replace(str(_ROW), '{' + kind + '}')
    return {
        'mark': pattern('training_activity_mark', 'row'),
        'update': pattern('training_activity_update', 'row'),
        'delete': pattern('training_activity_delete', 'row'),
        'note': pattern('training_note_create', 'horse'),
        'profile': pattern('training_horse_profile', 'horse'),
        'injury': pattern('injury_create', 'horse'),
    }


@training_enabled
@feature_required('training', LEVEL_VIEW)
def training_board(request, day=None):
    """The lot board for one date (8.2). Showing it never writes it (5.3)."""
    today = timezone.localdate()
    day = _parse_day(day) if day else today
    can_change = has_feature_access(request.user, 'training', LEVEL_FULL)
    lot_days = board.board_days(day)
    rows = list(
        Activity.objects.filter(lot_day__in=lot_days)
        .select_related('horse', 'horse__training', 'work_type', 'rider', 'venue')
        .order_by('position', 'pk')
    )
    # Planner phase 3 (PL6): horses on the board in no lot, in rider order.
    rows += list(board.free_rows(day))
    # The Rider filter shows one rider's horses; a rider with a login sees
    # their own horses first, in a card at the top (phase 3).
    rider_filter = request.GET.get('rider', '')
    my_rider = Rider.objects.filter(user=request.user, is_active=True).first()
    lot_names = {ld.pk: ld.lot.name for ld in lot_days}
    my_rows = [r for r in rows if my_rider and r.rider_id == my_rider.pk]
    for r in my_rows:
        r.lot_name = lot_names.get(r.lot_day_id, '')
    if rider_filter == 'owner':
        rows = [r for r in rows if r.rider_is_owner]
    elif rider_filter.isdigit():
        rows = [r for r in rows if str(r.rider_id) == rider_filter]
    by_day = {}
    for row in rows:
        by_day.setdefault(row.lot_day_id, []).append(row)
    free = by_day.get(None, [])
    # One workload fact on each row: the most important one (plan 9.5).
    if rows:
        history = load.rows_for({r.horse_id for r in rows}, day)
        threshold = TrainingSettings.load().no_work_days
        for row in rows:
            status = getattr(row.horse, 'training', None)
            facts = load.chips(
                history.get(row.horse_id, []), day, threshold=threshold,
                days_per_week=status.days_per_week if status else None, on_board=True,
                since=status.status_since if status else None,
            )
            row.fact = facts[0] if facts else None
    # No Done button on work dated after its horse left the yard: Done
    # there is refused (services.left_before).
    gone = services.left_before(rows) if any(not r.horse.is_active for r in rows) else {}
    # Each link of a board row, from one pattern per page (a {% url %} for
    # each link of 120 rows was a sixth of the page's time).
    links = _row_links()
    for row in rows:
        row.left_before = row.pk in gone
        row.u = {name: pattern.format(row=row.pk, horse=row.horse_id) for name, pattern in links.items()}
    on_board = board.on_board_horse_ids() if lot_days and can_change else set()
    taken = board.horses_on_board(day) if lot_days else set()
    horse_count = 0
    # One read of the lots' members for every lot's "not on this board" hint.
    lot_members = board.members_by_lot([ld.lot_id for ld in lot_days]) if lot_days and can_change else {}
    for lot_day in lot_days:
        lot_day.rows = by_day.get(lot_day.pk, [])
        horse_count += len(lot_day.rows)
        lot_day.missing = (
            board.missing_members(lot_day, today=today, on_board=on_board, taken=taken,
                                  members=lot_members.get(lot_day.lot_id, [])) if can_change else []
        )
        lot_day.can_mark_done = lot_day.is_open and day <= today
        lot_day.other_days = [other for other in lot_days if other.pk != lot_day.pk and other.is_open]
        # Board redesign: "2 of 7 done" while the lot is open (B3), and the
        # lot as text to send (D2). The text is the lot as this page shows it.
        lot_day.done_rows = sum(1 for r in lot_day.rows if r.status == Activity.Status.DONE)
        lot_day.settled = sum(1 for r in lot_day.rows if r.status != Activity.Status.PLANNED)
        lot_day.share_text = share.day_title(day) + '\n\n' + share.lot_text(lot_day)
    day_note = DayNote.objects.filter(date=day).first()
    last_not_confirmed = board.last_not_confirmed_before(today)
    settings_row = TrainingSettings.load()
    last_board = board.last_board_before(day)
    # Planner phase 3: a yard with no lots plans by rider, with no start card.
    no_lots = not Lot.objects.active().exists()
    planning = bool(lot_days or free or no_lots)
    start = _board_start(request, day, settings_row, last_board, can_change) if not planning else {}
    # Planner (docs/TRAINING_PLANNER_PLAN.md): the same rows, by lot, by
    # rider, or riders × lots. The rider filter applies to every view.
    view, chosen = planner.chosen_view(request, settings_row)
    if no_lots and view == 'grid':
        view = 'rider'      # no lots: no grid
    columns = planner.rider_columns(lot_days, free) if planning and view == 'rider' else []
    grid_rows = planner.grid(lot_days, free, no_lot=bool(free)) if planning and view == 'grid' else []
    if planning and view in ('rider', 'grid'):
        by_rider = columns or [column for column, _ in grid_rows]
        rider_share = share.rider_text(day, by_rider, day_note.text if day_note else '')
    else:
        rider_share = ''
    response = render(request, 'training/board.html', {
        **start,
        'view': view,
        'views': TrainingSettings.PlanView.choices,
        'rider_columns': columns,
        'grid_rows': grid_rows,
        'tray': planner.not_planned(day) if planning else [],
        'planning': planning,
        'no_lots': no_lots,
        'free_rows': free,
        'is_past': day < today,
        'day': day,
        'today': today,
        'is_today': day == today,
        'is_future': day > today,
        'previous_day': day - timedelta(days=1),
        'next_day': day + timedelta(days=1),
        'lot_days': lot_days,
        'horse_count': horse_count,
        'done_count': sum(1 for ld in lot_days if ld.status == LotDay.Status.DONE),
        'lots_without_day': list(Lot.objects.active().exclude(days__date=day)) if lot_days else [],
        'not_on_board': board.not_on_board_summary(day) if lot_days else [],
        'last_not_confirmed': last_not_confirmed if last_not_confirmed != day else None,
        'sources': [(v, dict(TrainingSettings.BoardSource.choices)[v]) for v in TrainingSettings.OFFERED_SOURCES],
        'default_source': settings_row.board_source,
        'last_board': last_board,
        'reasons': Activity.Reason.choices,
        'riders': Rider.objects.active(),
        'rider_filter': rider_filter,
        'my_rider': my_rider,
        'my_rows': my_rows,
        'can_change': can_change,
        'can_record_health': has_feature_access(request.user, 'health', LEVEL_FULL),
        'board_url': request.get_full_path(),
        'place_url': reverse('training_board_place', args=[day.isoformat()]),
        'day_note': day_note,
        'share_title': share.day_title(day),
        'share_text': rider_share or (
            share.board_text(day, lot_days, day_note.text if day_note else '', free) if planning else ''),
        'training_tab': 'board',
    })
    if chosen:      # this device keeps its last view (PL2)
        response.set_cookie(planner.COOKIE, view, max_age=365 * 24 * 3600, samesite='Lax')
    return response


@training_enabled
@feature_required('training')
def board_new_lot(request, day):
    """+ New lot (planner phase 3, PL5): a lot on this day's board, for this
    day only or for every day. A one-day lot of the same name is used again."""
    from .forms import NewLotForm
    day = _parse_day(day)
    back = safe_next(request, _board_url(day))
    form = NewLotForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        one_day = data['keep'] == NewLotForm.TODAY
        lot = Lot.objects.filter(name__iexact=data['name'], one_day=True).first() if one_day else None
        if lot is None:
            last = Lot.objects.aggregate(top=Max('position'))['top']
            lot = Lot.objects.create(
                name=data['name'], usual_work_type=data['work_type'], usual_time=data['start_time'],
                position=(last or 0) + 1, one_day=one_day,
            )
        if LotDay.objects.filter(lot=lot, date=day).exists():
            messages.info(request, f"{lot.name} is on this board already.")
        else:
            lot_day = board.add_lot_to_board(lot, day, user=request.user)
            if lot_day.work_type_id != data['work_type'].pk or lot_day.start_time != data['start_time']:
                LotDay.objects.filter(pk=lot_day.pk).update(work_type=data['work_type'], start_time=data['start_time'])
            messages.success(request, f"{lot.name} added to the board{' for this day only' if one_day else ''}. "
                                      "Drag horses into it, or use Plan.")
        if is_popup_request(request):
            return popup_saved_response()
        return redirect(back)
    template = 'training/partials/new_lot_form.html' if is_popup_request(request) else 'training/new_lot_form.html'
    return render(request, template, {'form': form, 'day': day, 'next': back})


@training_enabled
@feature_required('training')
@require_POST
def lot_keep(request, pk):
    """Keep as a lot: a one-day lot becomes a standing lot (phase 3)."""
    lot = get_object_or_404(Lot, pk=pk, one_day=True)
    lot.one_day = False
    lot.save(update_fields=['one_day'])
    messages.success(request, f"{lot.name} is a lot now. Its horses and usual work are on the Lots tab.")
    return redirect(safe_next(request, reverse('training_lots')))


def _place_answer(request, wants_json, back, *, text='', error='', undo=None):
    """JSON for the planner script, else a message and the board (or the sheet's 204)."""
    if wants_json:
        return JsonResponse({'ok': not error, 'message': error or text, 'undo': undo}, status=400 if error else 200)
    if error:
        messages.error(request, error)
    else:
        messages.success(request, text)
    if is_popup_request(request):
        return popup_saved_response()
    return redirect(back)


@training_enabled
@feature_required('training')
def board_place(request, day):
    """The Move or give sheet (planner phase 1): a lot and a rider for one
    horse on this date. ``?row=`` a board row, or ``?horse=`` a horse from
    the Not planned tray. Phase 2's drag posts to the same address."""
    day = _parse_day(day)
    row_id = request.GET.get('row') or request.POST.get('row') or ''
    horse_id = request.GET.get('horse') or request.POST.get('horse') or ''
    activity = horse = None
    if row_id.isdigit():
        activity = get_object_or_404(
            Activity.objects.select_related('horse', 'lot_day__lot', 'rider'), pk=int(row_id), date=day,
        )
        horse = activity.horse
    elif horse_id.isdigit():
        horse = get_object_or_404(Horse, pk=int(horse_id), is_active=True)
    else:
        return HttpResponseBadRequest('Choose a horse')
    lot_days = [ld for ld in board.board_days(day) if ld.is_open or (activity and ld.pk == activity.lot_day_id)]
    back = safe_next(request, _board_url(day))
    if request.method == 'POST':
        # The script (drag, tap then tap, Undo) asks for JSON; the sheet for a page.
        wants_json = 'application/json' in request.headers.get('Accept', '')
        if request.POST.get('remove') and activity is not None:
            try:
                planner.remove_planned(activity)
            except planner.PlaceError as error:
                return _place_answer(request, wants_json, back, error=str(error))
            return _place_answer(request, wants_json, back, text=f"{horse.name} is not planned now.")
        lot_value = request.POST.get('lot_day', '')
        target = None
        if lot_value == planner.NO_LOT.pk:
            target = planner.NO_LOT
        elif lot_value.isdigit():
            target = next((ld for ld in lot_days if ld.pk == int(lot_value)), None)
            if target is None:
                if wants_json:
                    return _place_answer(request, True, back, error="That lot is closed or not on this board.")
                return HttpResponseBadRequest('Choose a lot on this board')
        who = request.POST.get('who')
        position = request.POST.get('position', '')
        work_id = request.POST.get('work', '')
        work = WorkType.objects.active().filter(pk=int(work_id)).first() if work_id.isdigit() else None
        existing = activity or board.board_rows(day).filter(horse=horse).first()
        before = planner.state(existing) if existing else None      # Undo puts back what was there
        try:
            row = planner.place(
                day, user=request.user, activity=activity, horse=horse, lot_day=target, who=who,
                position=int(position) if position.isdigit() else None, work_type=work,
            )
        except planner.PlaceError as error:
            return _place_answer(request, wants_json, back, error=str(error))
        row.refresh_from_db()
        text = f"{horse.name}: {row.lot_day.lot.name if row.lot_day_id else 'no lot'}, {row.rider_label or 'no rider'}."
        undo = before or {'row': row.pk, 'remove': 1}
        return _place_answer(request, wants_json, back, text=text, undo=undo)
    from .forms import rider_choices, who_value
    current_who = who_value(activity.rider_id, activity.rider_is_owner) if activity else None
    if activity is None:
        defaults = board.horse_defaults([horse.pk]).get(horse.pk, {})
        current_who = who_value(defaults.get('rider_id'), defaults.get('rider_is_owner'))
        standing = services.standing_lot(horse)
        current_lot = next((ld.pk for ld in lot_days if standing and ld.lot_id == standing.pk), None)
        if current_lot is None and not lot_days:
            current_lot = planner.NO_LOT.pk       # a yard with no lots (phase 3)
    else:
        current_lot = activity.lot_day_id or planner.NO_LOT.pk
    template = 'training/partials/place_form.html' if is_popup_request(request) else 'training/place_form.html'
    return render(request, template, {
        'day': day, 'horse': horse, 'activity': activity, 'lot_days': lot_days,
        'current_lot': current_lot, 'who_choices': rider_choices(activity.rider_id if activity else None),
        'current_who': current_who or '', 'next': back,
        # Phase 3: no lot; and the work, for a horse planned in no lot.
        'no_lot': planner.NO_LOT.pk,
        'can_leave_lot': activity is None or activity.lot_day_id is None or activity.status == Activity.Status.PLANNED,
        'work_types': WorkType.objects.active().exclude(kind=WorkType.Kind.REST) if activity is None else [],
        'first_work': planner._first_work(horse) if activity is None else None,
    })


def _chosen_horses(data, name):
    """The horses changed on the start page: values of "lot:horse", as
    ``{lot pk: [horse pk, ...]}``. A value of another form is ignored."""
    out = {}
    for value in data.getlist(name):
        lot, _, horse = value.partition(':')
        if lot.isdecimal() and horse.isdecimal():
            out.setdefault(int(lot), []).append(int(horse))
    return out


def _chosen_riders(data):
    """The riders chosen on the start page: values of "lot:horse:who", as
    ``{(lot pk, horse pk): who}``. ``who`` is empty for no rider."""
    out = {}
    for value in data.getlist('rider'):
        lot, _, rest = value.partition(':')
        horse, found, who = rest.partition(':')
        if found and lot.isdecimal() and horse.isdecimal():
            out[int(lot), int(horse)] = who
    return out


@training_enabled
@feature_required('training')
@require_POST
def board_start(request, day):
    day = _parse_day(day)
    add, remove = _chosen_horses(request.POST, 'add'), _chosen_horses(request.POST, 'remove')
    riders = _chosen_riders(request.POST)
    result = board.start_board(
        day, user=request.user, source=request.POST.get('source') or None, add=add, remove=remove,
        riders=riders,
    )
    if result.lot_days and not result.created and (add or remove or riders):
        messages.warning(request, "Someone started this board before you. Your changes to the horses and riders are not on it.")
    if result.left:
        messages.warning(request, f"Not added, as they have left the yard: {', '.join(result.left)}.")
    if result.note:
        messages.info(request, result.note)
    if result.created:
        count = Activity.objects.filter(lot_day__in=result.lot_days).count()
        lots = len(result.lot_days)
        messages.success(
            request, f"Board started: {lots} lot{'' if lots == 1 else 's'}, {count} horse{'' if count == 1 else 's'}.",
        )
    return redirect(safe_next(request, _board_url(day)))


@training_enabled
@feature_required('training')
@require_POST
def board_add_lot(request, day, lot_pk):
    day = _parse_day(day)
    lot = get_object_or_404(Lot, pk=lot_pk, is_active=True, one_day=False)
    lot_day = board.add_lot_to_board(lot, day, user=request.user)
    messages.success(request, f"{lot.name} added to the board.")
    return redirect(_board_url(day, f'lot-day-{lot_day.pk}'))


@training_enabled
@feature_required('training')
@require_POST
def lot_day_action(request, pk, action):
    """Mark lot done, Reopen lot, or Cancel lot with one reason."""
    lot_day = get_object_or_404(LotDay.objects.select_related('lot'), pk=pk)
    try:
        if action == 'done':
            result = board.mark_lot_done(lot_day, user=request.user)
            messages.success(request, f"{lot_day.lot.name} done: {result.changed} horse{'s' if result.changed != 1 else ''}.")
            if result.left_yard:
                messages.warning(request, f"Left the yard, so not marked: {', '.join(result.left_yard)}.")
            charges.warn_no_owner(request, result.charges.get('no_owner', 0))
        elif action == 'reopen':
            board.reopen_lot(lot_day, user=request.user)
            messages.success(request, f"{lot_day.lot.name} is open again.")
        elif action == 'cancel':
            count = board.cancel_lot(lot_day, request.POST.get('reason', ''), user=request.user)
            messages.success(request, f"{lot_day.lot.name} cancelled: {count} horse{'s' if count != 1 else ''} did not work.")
        else:
            return HttpResponseBadRequest('Unknown action')
    except board.BoardError as error:
        messages.error(request, str(error))
    if is_popup_request(request):
        return popup_saved_response()
    return redirect(_board_url(lot_day.date, f'lot-day-{lot_day.pk}'))


@training_enabled
@feature_required('training')
def lot_day_change(request, pk):
    """The lot's work, time and notes for this date, and Cancel lot."""
    lot_day = get_object_or_404(LotDay.objects.select_related('lot', 'work_type'), pk=pk)
    form = LotDayForm(request.POST or None, instance=lot_day)
    if request.method == 'POST' and form.is_valid():
        try:
            count = board.set_lot_work(
                lot_day, work_type=form.cleaned_data['work_type'], start_time=form.cleaned_data['start_time'],
                notes=form.cleaned_data['notes'], venue=form.cleaned_data['venue'], user=request.user,
            )
            messages.success(request, f"{lot_day.lot.name} saved. {count} horse{'s' if count != 1 else ''} follow the new work.")
        except board.BoardError as error:
            messages.error(request, str(error))
        if is_popup_request(request):
            return popup_saved_response()
        return redirect(_board_url(lot_day.date, f'lot-day-{lot_day.pk}'))
    template = 'training/partials/lot_day_change.html' if is_popup_request(request) else 'training/lot_day_change.html'
    return render(request, template, {'lot_day': lot_day, 'form': form, 'reasons': Activity.Reason.choices})


@training_enabled
@feature_required('training')
def lot_day_horses(request, pk):
    """Add horses to this lot day only. The standing lot does not change."""
    lot_day = get_object_or_404(LotDay.objects.select_related('lot'), pk=pk)
    ids = [i for i in request.POST.getlist('horses') if i.isdigit()]
    if ids:
        try:
            result = board.add_horses(lot_day, list(Horse.objects.filter(pk__in=ids).order_by('name')), user=request.user)
        except board.BoardError as error:
            messages.error(request, str(error))
        else:
            if result.added:
                messages.success(request, f"On {lot_day.lot.name} for the day: {', '.join(result.added)}.")
            if result.already:
                messages.info(request, f"Already in {lot_day.lot.name}: {', '.join(result.already)}.")
            if result.left:
                messages.warning(request, f"Not added, as they have left the yard: {', '.join(result.left)}.")
            charges.warn_no_owner(request, result.no_owner)
        if is_popup_request(request):
            return popup_saved_response()
        return redirect(_board_url(lot_day.date, f'lot-day-{lot_day.pk}'))
    here = set(lot_day.activities.values_list('horse_id', flat=True))
    elsewhere = dict(
        Activity.objects.filter(date=lot_day.date, lot_day__isnull=False).exclude(lot_day=lot_day)
        .values_list('horse_id', 'lot_day__lot__name')
    )
    candidates = [
        {**choice, 'here': choice['id'] in here, 'elsewhere': elsewhere.get(choice['id'], '')}
        for choice in board.horse_choices()
    ]
    template = 'training/partials/lot_day_horses.html' if is_popup_request(request) else 'training/lot_day_horses.html'
    return render(request, template, {
        'lot_day': lot_day, 'candidates': candidates, 'error': _no_horse_ticked(request)})


@training_enabled
@feature_required('training')
@require_POST
def activity_move(request, pk):
    """Move one row to another lot on the same date."""
    activity = get_object_or_404(Activity.objects.select_related('horse'), pk=pk)
    lot_day_id = request.POST.get('lot_day', '')
    if not lot_day_id.isdigit():
        return HttpResponseBadRequest('Choose a lot')
    target = get_object_or_404(LotDay.objects.select_related('lot'), pk=int(lot_day_id))
    try:
        board.move_horse(activity, target, user=request.user)
        messages.success(request, f"{activity.horse.name} moved to {target.lot.name} for the day.")
    except board.BoardError as error:
        messages.error(request, str(error))
    return redirect(safe_next(request, _board_url(target.date, f'lot-day-{target.pk}')))


# ─── Phase 3: venues, riders, the week plan ──────────────────────────

class SetupFormViewMixin:
    feature = 'training'
    popup_add_another = False
    template_name = 'training/simple_form.html'

    def get_success_url(self):
        return reverse('training_setup')

    def form_valid(self, form):
        messages.success(self.request, f"{form.instance} saved.")
        return super().form_valid(form)


class VenueCreateView(TrainingEnabledMixin, SetupFormViewMixin, PopupFormMixin, FeatureAccessMixin, CreateView):
    model = Venue
    form_class = VenueForm


class VenueUpdateView(TrainingEnabledMixin, SetupFormViewMixin, PopupFormMixin, FeatureAccessMixin, UpdateView):
    model = Venue
    form_class = VenueForm


class _RiderFormMixin:
    def get_form_kwargs(self):
        # The Staff box only for a person who can see Staff.
        kwargs = super().get_form_kwargs()
        kwargs['show_staff'] = has_feature_access(self.request.user, 'staff', LEVEL_VIEW)
        return kwargs


class RiderCreateView(TrainingEnabledMixin, SetupFormViewMixin, _RiderFormMixin, PopupFormMixin, FeatureAccessMixin,
                      CreateView):
    model = Rider
    form_class = RiderForm


class RiderUpdateView(TrainingEnabledMixin, SetupFormViewMixin, _RiderFormMixin, PopupFormMixin, FeatureAccessMixin,
                      UpdateView):
    model = Rider
    form_class = RiderForm


@training_enabled
@feature_required('training')
@require_POST
def setup_archive(request, kind, pk):
    """Archive or restore a venue or a rider. Old records keep the name."""
    model = {'venue': Venue, 'rider': Rider}.get(kind)
    if model is None:
        raise Http404
    item = get_object_or_404(model, pk=pk)
    item.is_active = not item.is_active
    item.save(update_fields=['is_active'])
    messages.success(request, f"{item} {'is back' if item.is_active else 'archived. Old records keep it'}.")
    return redirect('training_setup')


@training_enabled
@feature_required('training')
def lot_week_plan(request, pk):
    """The usual work and venue of one lot for each day of the week."""
    lot = get_object_or_404(Lot.objects.select_related('usual_work_type'), pk=pk, is_active=True, one_day=False)
    form = WeekPlanForm(request.POST or None, lot=lot)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"Week plan for {lot.name} saved.")
        if is_popup_request(request):
            return popup_saved_response()
        return redirect('training_setup')
    template = 'training/partials/week_plan_form.html' if is_popup_request(request) else 'training/week_plan_form.html'
    return render(request, template, {'lot': lot, 'form': form})


# ─── Phase 4: print, TV and CSV ──────────────────────────────────────

@training_enabled
@feature_required('training', LEVEL_VIEW)
def board_sheet(request, day, mode):
    """The board on paper (``print``) or on a tack-room TV (``tv``): no buttons.
    The TV page reloads itself each minute (8.6)."""
    if mode not in ('print', 'tv'):
        raise Http404
    day = _parse_day(day)
    lot_days = board.board_days(day)
    rows = (
        Activity.objects.filter(lot_day__in=lot_days)
        .select_related('horse', 'work_type', 'rider', 'venue').order_by('position', 'pk')
    )
    by_day = {}
    for row in rows:
        by_day.setdefault(row.lot_day_id, []).append(row)
    for lot_day in lot_days:
        lot_day.rows = by_day.get(lot_day.pk, [])
    free = list(board.free_rows(day))
    # Planner 4.6: the sheet by rider, from the By rider and grid views.
    by_rider = request.GET.get('view') == 'rider'
    columns = [c for c in planner.rider_columns(lot_days, free) if c.rows] if by_rider else []
    return render(request, 'training/board_sheet.html', {
        'by_rider': by_rider, 'rider_columns': columns, 'free_rows': free,
        'day': day, 'lot_days': lot_days, 'mode': mode, 'now': timezone.localtime(),
        'day_note': DayNote.objects.filter(date=day).first(),
    })


# ─── Board redesign (docs/TRAINING_BOARD_REDESIGN_PLAN.md) ───────────

@training_enabled
@feature_required('training', LEVEL_VIEW)
def training_plan(request, day=None):
    """The Plan tab: the week by lot (5.1). Showing it never writes (5.3)."""
    today = timezone.localdate()
    day = _parse_day(day) if day else today
    data = plan.build(day, today=today)
    return render(request, 'training/plan.html', {
        **data,
        'today': today,
        'can_change': has_feature_access(request.user, 'training', LEVEL_FULL),
        'plan_url': request.get_full_path(),
        'default_source_label': dict(TrainingSettings.BoardSource.choices).get(
            TrainingSettings.load().board_source, ''),
        'training_tab': 'plan',
    })


@training_enabled
@feature_required('training')
def day_note(request, day):
    """The note for the whole yard on one date (5.5, D3)."""
    day = _parse_day(day)
    current = DayNote.objects.filter(date=day).first()
    form = DayNoteForm(request.POST or None, initial={'text': current.text if current else ''})
    if request.method == 'POST' and form.is_valid():
        saved = services.set_day_note(day, form.cleaned_data['text'], user=request.user)
        messages.success(
            request, f"Note for {_date_label(day)} saved." if saved else f"Note for {_date_label(day)} removed.",
        )
        if is_popup_request(request):
            return popup_saved_response()
        return redirect(safe_next(request, _board_url(day)))
    template = 'training/partials/day_note_form.html' if is_popup_request(request) else 'training/day_note_form.html'
    return render(request, template, {'day': day, 'form': form, 'next': safe_next(request, _board_url(day))})


@training_enabled
@feature_required('training', LEVEL_VIEW)
def horse_profile(request, horse_pk):
    """A horse's training profile: the facts, 8 weeks, every record and note (5.3)."""
    horse = get_object_or_404(Horse, pk=horse_pk)
    today = timezone.localdate()
    data = profile.build(
        horse, today=today, only=request.GET.get('only', ''), page=request.GET.get('page') or 1,
        # Health data stays with the Health access level, as on the Overview.
        show_health=has_feature_access(request.user, 'health', LEVEL_VIEW),
    )
    return render(request, 'training/horse_profile.html', {
        **data,
        'horse': horse,
        'today': today,
        'can_change': has_feature_access(request.user, 'training', LEVEL_FULL),
        'can_see_horse': has_feature_access(request.user, 'horses', LEVEL_VIEW),
        'can_change_health': has_feature_access(request.user, 'health', LEVEL_FULL),
        'reasons': Activity.Reason.choices,
        'profile_url': request.get_full_path(),
        'training_tab': '',
    })


class TrainingNoteViewMixin:
    """A note about how a horse is going (5.4, C3). The same pop-up sheet
    as every other form."""

    feature = 'training'
    model = TrainingNote
    form_class = TrainingNoteForm
    template_name = 'training/note_form.html'
    popup_add_another = False
    popup_intro = 'A note about how the horse is going. A note about one piece of work goes on that record.'

    def get_success_url(self):
        return safe_next(self.request, reverse('training_horse_profile', args=[self.horse.pk]))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['horse'] = self.horse
        context['next'] = self.get_success_url()
        return context


class TrainingNoteCreateView(TrainingEnabledMixin, TrainingNoteViewMixin, PopupFormMixin,
                             FeatureAccessMixin, CreateView):

    def dispatch(self, request, *args, **kwargs):
        self.horse = get_object_or_404(Horse, pk=kwargs['horse_pk'])
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.horse = self.horse
        form.instance.created_by = self.request.user
        messages.success(self.request, f"Note for {self.horse.name} saved.")
        return super().form_valid(form)


class TrainingNoteUpdateView(TrainingEnabledMixin, TrainingNoteViewMixin, PopupFormMixin,
                             FeatureAccessMixin, UpdateView):

    def get_queryset(self):
        return TrainingNote.objects.select_related('horse')

    def get_object(self, queryset=None):
        note = super().get_object(queryset)
        self.horse = note.horse
        return note

    def form_valid(self, form):
        messages.success(self.request, f"Note for {self.horse.name} saved.")
        return super().form_valid(form)


@training_enabled
@feature_required('training')
def training_note_delete(request, pk):
    """Ask, then delete one note. History keeps it."""
    note = get_object_or_404(TrainingNote.objects.select_related('horse'), pk=pk)
    back = safe_next(request, reverse('training_horse_profile', args=[note.horse_id]))
    if request.method == 'POST':
        name = note.horse.name
        note.delete()
        messages.success(request, f"Note for {name} deleted.")
        if is_popup_request(request):
            return popup_saved_response()
        return redirect(back)
    template = 'training/partials/note_delete.html' if is_popup_request(request) else 'training/note_delete.html'
    return render(request, template, {'note': note, 'next': back})
