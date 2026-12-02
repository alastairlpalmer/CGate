"""One form that records an injury (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.6).

An injury was four steps: Did not work on the board, a condition, a vet
visit, and a new training status. This form does them in one save:

- a condition with the kind Injury, always;
- a vet visit, when a vet saw the horse. The visit is joined to the injury
  (``VetVisit.condition``). A vet visit that was recorded before the
  injury can be joined also (plan 9.9);
- when Training is on and the person can change it: the planned work from
  the date of the injury becomes Did not work (Lame or sore), the horse
  gets its new training status with a review date, and it comes off the
  lot boards.

Everything is one transaction: a fault in one part saves no part. The form
needs Full on Health. The training part also needs Full on Training; with
Training off, or with no access to it, the form records the health part.

The form also takes photos (plan 9.7). They are saved after the injury:
a photo that cannot be saved is reported, and the injury stays recorded.
"""

from dataclasses import dataclass

from django import forms
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from billing.models import ServiceProvider
from core.forms import MultipleFileField
from core.models import Horse
from core.permissions import LEVEL_FULL, feature_required, has_feature_access
from core.views._popup import is_popup_request, popup_saved_response

from .forms import quick_dates
from .injury_photos import attach_photos, saved_text
from .injury_visits import reason_for, recent_loose_visits, visit_label
from .models import MedicalCondition, VetVisit

NO_CHANGE = ''


def _date_input(**attrs):
    return forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **attrs})


def can_use_training(user):
    """Training is on, and this person can change it."""
    from training.access import training_on
    return training_on() and has_feature_access(user, 'training', LEVEL_FULL)


class InjuryForm(forms.Form):
    name = forms.CharField(
        max_length=200, label='What is the injury?',
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'For example: tendon strain, cut, foot abscess'}),
    )
    body_part = forms.ChoiceField(
        required=False, label='Part of the body',
        choices=[('', 'Not set')] + list(MedicalCondition.BodyPart.choices),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text='Near is the left side of the horse. Off is the right side.',
    )
    date = forms.DateField(label='Date of the injury', widget=_date_input())
    notes = forms.CharField(
        required=False, widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
        help_text='For example: how it happened, and how the horse trots up.',
    )
    # Photos of the injury on this day. Each file is checked by itself
    # after the injury is saved (``attach_photos``).
    images = MultipleFileField(required=False)
    # The training part: only with ``with_training``.
    status = forms.ChoiceField(required=False, label='Training status from this date')
    review_on = forms.DateField(
        required=False, label='Review on', widget=_date_input(**quick_dates('+1w +2w', 'date')),
        help_text='The date to check the horse again. The Training Overview shows it when it is due.',
    )
    not_worked = forms.BooleanField(
        required=False, initial=True, label='Mark the planned work from this date as Did not work',
        widget=forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        help_text='Planned work from the date of the injury to today becomes Did not work: Lame or sore.',
    )
    # The vet part. First the visits that are recorded already and joined
    # to no condition: a person often records the vet visit first, and the
    # injury after it. Only with such a visit (``__init__``).
    existing_visits = forms.ModelMultipleChoiceField(
        queryset=VetVisit.objects.none(), required=False, label='Vet visits that are recorded',
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-checkbox'}),
        help_text='Tick a visit that was for this injury. It is then joined to the injury.',
    )
    vet_visit = forms.BooleanField(
        required=False, label='A vet saw the horse',
        widget=forms.CheckboxInput(attrs={'class': 'form-checkbox', 'x-model': 'vet'}),
    )
    vet = forms.ModelChoiceField(
        queryset=ServiceProvider.objects.none(), required=False, empty_label='No vet named',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    treatment = forms.CharField(
        required=False, widget=forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2}),
    )
    follow_up_date = forms.DateField(
        required=False, label='Vet follow-up on', widget=_date_input(**quick_dates('+1w +2w', 'date')),
    )

    def __init__(self, *args, horse, with_training, **kwargs):
        super().__init__(*args, **kwargs)
        self.horse = horse
        self.with_training = with_training
        self.fields['vet'].queryset = ServiceProvider.objects.filter(provider_type='vet', is_active=True)
        recorded = recent_loose_visits(horse.pk)
        if recorded.exists():
            self.fields['existing_visits'].queryset = recorded
            self.fields['existing_visits'].label_from_instance = visit_label
            # The tick below makes a new visit: say so, when a visit is listed.
            self.fields['vet_visit'].label = 'A vet saw the horse, and that visit is not recorded'
        else:
            del self.fields['existing_visits']
        self.fields['date'].initial = timezone.localdate()
        # The quick buttons under the box and the browser both stop at today.
        self.fields['date'].widget.attrs['max'] = timezone.localdate().isoformat()
        if with_training:
            from training.models import HorseTraining
            from training.services import training_status
            labels = dict(HorseTraining.Status.choices)
            self.fields['status'].choices = [
                (HorseTraining.Status.BOX_REST, labels[HorseTraining.Status.BOX_REST]),
                (HorseTraining.Status.RESTING, labels[HorseTraining.Status.RESTING]),
                (HorseTraining.Status.LIGHT, labels[HorseTraining.Status.LIGHT]),
                (NO_CHANGE, 'No change'),
            ]
            self.current_status = training_status(horse)
            self.current_status_label = labels[self.current_status]
            # A horse in work most often comes out of work. A horse that is
            # not in work (a broodmare, a horse on rest) keeps its status.
            in_work = self.current_status in HorseTraining.ON_BOARD
            self.fields['status'].initial = HorseTraining.Status.BOX_REST if in_work else NO_CHANGE
        else:
            for name in ('status', 'review_on', 'not_worked'):
                del self.fields[name]

    def clean_date(self):
        day = self.cleaned_data['date']
        if day > timezone.localdate():
            raise forms.ValidationError('An injury cannot have a date after today.')
        return day

    def clean(self):
        cleaned = super().clean()
        day = cleaned.get('date')
        for name, label in (('review_on', 'The review date'), ('follow_up_date', 'The follow-up date')):
            later = cleaned.get(name)
            if day and later and later <= day:
                self.add_error(name, f'{label} must be after the date of the injury.')
        if not cleaned.get('vet_visit'):
            # The vet inputs are hidden then: values left in them are not a visit.
            cleaned['vet'], cleaned['treatment'], cleaned['follow_up_date'] = None, '', None
        return cleaned


@dataclass
class InjuryResult:
    condition: object
    visit: object = None
    joined: int = 0             # vet visits recorded before, joined to the injury
    status_label: str = ''      # the new training status, when it changed
    not_done: int = 0           # planned records marked Did not work
    removed: int = 0            # planned days after today taken off the boards


@transaction.atomic
def record_injury(horse, data, *, user, with_training):
    """Save the injury and what follows from it. ``data`` is the form's
    cleaned data."""
    day = data['date']
    condition = MedicalCondition.objects.create(
        horse=horse, name=data['name'], kind=MedicalCondition.Kind.INJURY,
        body_part=data.get('body_part') or '', diagnosed_date=day,
        status=MedicalCondition.Status.ACTIVE, notes=data.get('notes') or '',
    )
    result = InjuryResult(condition)
    recorded = data.get('existing_visits')
    if recorded:
        # Of this horse and joined to nothing: the same rule as the form's list.
        result.joined = VetVisit.objects.filter(
            pk__in=[visit.pk for visit in recorded], horse=horse, condition__isnull=True,
        ).update(condition=condition)
    if data.get('vet_visit'):
        result.visit = VetVisit.objects.create(
            horse=horse, date=day, vet=data.get('vet'), reason=reason_for(condition), condition=condition,
            treatment=data.get('treatment') or '', follow_up_date=data.get('follow_up_date'),
        )
    if with_training:
        _apply_to_training(horse, data, condition, result, user)
    return result


def _apply_to_training(horse, data, condition, result, user):
    from training import board, services
    from training.models import Activity, HorseTraining

    day, today = data['date'], timezone.localdate()
    if data.get('not_worked'):
        planned = Activity.objects.filter(
            horse=horse, status=Activity.Status.PLANNED, date__gte=day, date__lte=today,
        ).values_list('pk', flat=True)
        result.not_done = services.mark_not_done(list(planned), Activity.Reason.UNSOUND, user=user).changed
    status = data.get('status')
    if not status:
        return
    before = services.training_status(horse)
    where = f", {condition.get_body_part_display().lower()}" if condition.body_part else ''
    services.set_status(
        horse, status, day, notes=f"{condition.name}{where}", review_on=data.get('review_on'),
    )
    if status != before:
        result.status_label = HorseTraining.Status(status).label
    if status not in HorseTraining.ON_BOARD:
        # Off the boards: planned work that is left on this date becomes Did
        # not work, and planned work after today is removed.
        effect = board.apply_status_to_boards(horse, status, day, user=user)
        result.not_done += effect.not_done
        result.removed = effect.removed


def _safe_next(request, fallback):
    candidate = request.POST.get('next') or request.GET.get('next') or ''
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        return candidate
    return fallback


def _summary(horse, result):
    parts = [f"Injury recorded for {horse.name}: {result.condition.name}."]
    if result.joined:
        parts.append(f"{result.joined} vet visit{'s' if result.joined != 1 else ''} joined.")
    if result.visit:
        parts.append("Vet visit recorded.")
    if result.status_label:
        parts.append(f"Training status: {result.status_label}.")
    if result.not_done:
        parts.append(f"{result.not_done} planned record{'s' if result.not_done != 1 else ''} marked Did not work.")
    if result.removed:
        parts.append(f"{result.removed} planned day{'s' if result.removed != 1 else ''} taken off the boards.")
    return ' '.join(parts)


@feature_required('health')
def injury_create(request, horse_pk):
    """The injury form for one horse, in the pop-up sheet or as a page."""
    horse = get_object_or_404(Horse, pk=horse_pk)
    with_training = can_use_training(request.user)
    back = _safe_next(request, reverse('horse_detail', kwargs={'pk': horse.pk}))
    in_popup = is_popup_request(request)
    form = InjuryForm(request.POST or None, request.FILES or None, horse=horse, with_training=with_training)
    if request.method == 'POST' and form.is_valid():
        result = record_injury(horse, form.cleaned_data, user=request.user, with_training=with_training)
        # After the transaction: a file that cannot be saved must not undo the injury.
        photos, skipped = attach_photos(result.condition, form.cleaned_data.get('images') or [], user=request.user)
        summary = _summary(horse, result)
        if photos:
            summary += f" {saved_text(len(photos))}."
        messages.success(request, summary)
        for name, reason in skipped:
            messages.error(request, f"The photo {name} was not saved: {reason}")
        if in_popup:
            return popup_saved_response()
        return redirect(back)
    template = 'health/partials/injury_form.html' if in_popup else 'health/injury_form.html'
    return render(request, template, {
        'horse': horse, 'form': form, 'with_training': with_training, 'next': back,
        'in_popup': in_popup,
        'initial_status': form['status'].value() if with_training else '',
        'initial_vet': bool(form['vet_visit'].value()),
        # A browser cannot put files back in a form that comes back with a fault.
        'photos_lost': request.method == 'POST' and bool(request.FILES.getlist('images')),
    })
