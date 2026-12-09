"""A treatment: care that the yard gives a horse itself, not the vet
(docs/INJURY_CARE_PLAN.md, 2.2). Walking in hand, stretches, a new
bandage, cold hosing, a poultice, medicine.

Most often a treatment is for an injury. The injury pop-out lists its
treatments, and the horse's Timeline shows each one on its day. A
treatment can have photos. They are photos of the horse with the Injury
category (``core.HorsePhoto``) and a link row (``TreatmentPhoto``): the
same shape as the photos of a vet visit (``health.visit_photos``). The
injury reads them from its treatments, so the link is stored one time.

A treatment has no cost and makes no charge.

Where a person adds one:

- the Treatment tile of the Record card (``horses/_quick_actions.html``);
- "Add treatment" in the injury pop-out, which chooses that injury. After
  the save the pop-out shows again, with the new treatment.

To see a treatment needs View on Health. To add, edit or delete one needs
Full on Health.
"""

from collections import defaultdict

from django import forms
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core import photo_details
from core.forms import MultipleFileField
from core.models import Horse, HorsePhoto
from core.permissions import feature_required
from core.photos import check_upload, photo_time
from core.views._popup import is_popup_request, popup_saved_response

from .injury_visits import condition_label, conditions_of
from .models import MedicalCondition, Treatment, TreatmentPhoto

# The buttons under "What did you do?". Each one adds its words to the box.
QUICK_WHAT = (
    'Changed the bandage',
    'Cold hosed',
    'Walked in hand',
    'Stretches',
    'Poultice',
    'Gave medicine',
)

# One day is the longest a treatment can be, in minutes.
MAX_MINUTES = 24 * 60


def _date_input(**attrs):
    return forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date', **attrs})


def open_conditions(horse_id):
    """The conditions of a horse that are not resolved."""
    return MedicalCondition.objects.filter(horse_id=horse_id).exclude(status=MedicalCondition.Status.RESOLVED)


class TreatmentForm(forms.ModelForm):
    # Photos of the treatment. Not a field of the treatment: the view saves
    # each file after it saves the treatment, and each file is checked by
    # itself there, so one bad file does not stop the treatment.
    images = MultipleFileField(required=False, label='Photos')
    minutes = forms.IntegerField(
        required=False, min_value=1, max_value=MAX_MINUTES, label='How long (minutes)',
        widget=forms.NumberInput(attrs={'class': 'form-input', 'inputmode': 'numeric', 'min': '1', 'max': str(MAX_MINUTES)}),
    )

    class Meta:
        model = Treatment
        fields = ['condition', 'date', 'what', 'minutes', 'notes']
        widgets = {
            'condition': forms.Select(attrs={'class': 'form-select'}),
            'date': _date_input(),
            'what': forms.TextInput(attrs={
                'class': 'form-input', 'placeholder': 'For example: changed the bandage',
                'x-model': 'what', 'autocomplete': 'off',
            }),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2, 'placeholder': 'Optional. For example: swelling is down'}),
        }
        error_messages = {'what': {'required': 'Say what you did.'}}

    def __init__(self, *args, horse, condition=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.horse = horse
        today = timezone.localdate()
        self.fields['date'].widget.attrs['max'] = today.isoformat()
        field = self.fields['condition']
        field.queryset = conditions_of(horse.pk)
        if not field.queryset.exists():
            # Nothing to choose: the treatment is for no condition.
            del self.fields['condition']
        else:
            field.empty_label = 'Not for an injury or condition'
            field.label_from_instance = condition_label
            field.error_messages['invalid_choice'] = 'Choose an injury or condition of this horse.'
        if self.instance.pk:
            return
        self.fields['date'].initial = today
        if 'condition' in self.fields:
            if condition is None:
                # One open condition: it is most likely what the care is for.
                open_ones = list(open_conditions(horse.pk)[:2])
                condition = open_ones[0] if len(open_ones) == 1 else None
            if condition is not None:
                self.fields['condition'].initial = condition.pk

    def clean_date(self):
        day = self.cleaned_data['date']
        if day > timezone.localdate():
            raise forms.ValidationError('A treatment cannot have a date after today.')
        return day

    def clean_what(self):
        what = ' '.join((self.cleaned_data.get('what') or '').split())
        if not what:
            raise forms.ValidationError('Say what you did.')
        return what

    def clean(self):
        cleaned = super().clean()
        day, condition = cleaned.get('date'), cleaned.get('condition')
        if day and condition is not None and day < condition.start_date:
            self.add_error('date', f'The date cannot be before the date of {condition.name} ({condition.start_date:%d %b %Y}).')
        return cleaned

    def save(self, commit=True):
        self.instance.horse = self.horse
        return super().save(commit=commit)


# ─── Photos ───────────────────────────────────────────────────────────

def caption_for(treatment):
    """The note of the photos of a treatment: what was done. The injury
    shows it with the photos of that day."""
    return treatment.what[:200]


def attach_photos(treatment, uploads, *, user):
    """Save each good file as an Injury photo of the horse, linked to
    ``treatment``, with the date of the treatment. One bad file does not
    stop the others.

    Returns ``(photos, skipped)``: the saved photos, and a
    ``(file name, reason)`` pair for each file that was not saved.
    """
    taken_at = photo_time(treatment.date)
    photos, skipped = [], []
    for upload in uploads:
        upload, reason = check_upload(upload)
        if reason:
            skipped.append((upload.name, reason))
            continue
        with transaction.atomic():
            photo = HorsePhoto.objects.create(
                horse_id=treatment.horse_id, image=upload, category=HorsePhoto.Category.INJURY,
                caption=caption_for(treatment), taken_at=taken_at, uploaded_by=user,
            )
            TreatmentPhoto.objects.create(treatment=treatment, photo=photo)
        photos.append(photo)
    return photos, skipped


def treatment_caption(treatment):
    """The line the viewer shows under a photo of this treatment:
    "Treatment · Sun 6 Dec 2026: Changed the bandage"."""
    day = treatment.date
    return f"Treatment · {day:%a} {day.day} {day:%b %Y}: {treatment.what}"


def with_photos(treatments):
    """Give each treatment its photos as ``treatment.photos``, oldest
    first, with one query for all the treatments. A deleted photo is not
    there. Returns the treatments as a list."""
    treatments = list(treatments)
    by_treatment = defaultdict(list)
    if treatments:
        photos = HorsePhoto.objects.filter(
            treatment_link__treatment__in=[t.pk for t in treatments],
        ).select_related('treatment_link', 'horse').order_by('pk')
        for photo in photos:
            by_treatment[photo.treatment_link.treatment_id].append(photo)
    for treatment in treatments:
        treatment.photos = by_treatment.get(treatment.pk, [])
        caption = treatment_caption(treatment)
        details = photo_details.as_attribute(
            ('Type', 'Treatment'),
            ('Date', photo_details.day_text(treatment.date)),
            ('What was done', treatment.what),
            ('Time', f'{treatment.minutes} min' if treatment.minutes else ''),
            ('Notes', treatment.notes),
        )
        for photo in treatment.photos:
            photo.viewer_caption = caption
            photo.viewer_details = details
    return treatments


def photos_of(treatment):
    """The photos of one saved treatment, oldest first."""
    return with_photos([treatment])[0].photos if treatment.pk else []


def _photos_follow(treatment, changed):
    """A saved treatment got another date or another text: its photos are
    a part of it, so they get the new date (the injury counts its days from
    the date of each photo) and the new note."""
    updates = {}
    if 'date' in changed:
        updates['taken_at'] = photo_time(treatment.date)
    if 'what' in changed:
        updates['caption'] = caption_for(treatment)
    if updates:
        HorsePhoto.objects.filter(treatment_link__treatment=treatment).update(**updates)


def _tell_photos(request, photos, skipped):
    if photos:
        count = len(photos)
        messages.success(request, f"{count} photo{'s' if count != 1 else ''} saved with the treatment.")
    for name, reason in skipped:
        messages.error(request, f"The photo {name} was not saved: {reason}")


# ─── Views ────────────────────────────────────────────────────────────

def _injury_asked(request, horse_id):
    """The injury that the pop-out asks the answer to go back to
    (``?injury=<id>``), if it is a condition of this horse."""
    raw = request.GET.get('injury', '')
    if not raw.isdigit():
        return None
    return MedicalCondition.objects.filter(pk=raw, horse_id=horse_id).select_related('horse').first()


def _back_to_injury(request, injury, note):
    """The injury pop-out again, with a line that says what was saved. The
    page beneath reads its data again."""
    from .injury_photos import CHANGED_TRIGGER, detail_context

    html = render_to_string(
        'health/partials/injury_detail.html', detail_context(request, injury, saved_note=note), request=request,
    )
    return HttpResponse(html, headers={'HX-Trigger': CHANGED_TRIGGER})


def _safe_next(request, fallback):
    candidate = request.POST.get('next') or request.GET.get('next') or ''
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        return candidate
    return fallback


def _saved(request, horse, injury, note):
    """The answer to a save: the injury pop-out when it asked, else the
    sheet closes (a pop-up) or the page goes back."""
    if is_popup_request(request) and injury is not None:
        return _back_to_injury(request, injury, note)
    messages.success(request, note)
    if is_popup_request(request):
        return popup_saved_response()
    return redirect(_safe_next(request, reverse('horse_detail', kwargs={'pk': horse.pk})))


def _render_form(request, form, *, horse, treatment=None, injury=None):
    in_popup = is_popup_request(request)
    template = 'health/partials/treatment_form.html' if in_popup else 'health/treatment_form.html'
    return render(request, template, {
        'horse': horse,
        'form': form,
        'treatment': treatment,
        'injury': injury,
        'in_popup': in_popup,
        'quick_what': QUICK_WHAT,
        'next': _safe_next(request, reverse('horse_detail', kwargs={'pk': horse.pk})),
        'saved_photos': photos_of(treatment) if treatment is not None else [],
        # A browser cannot put files back in a form that comes back with a fault.
        'photos_lost': request.method == 'POST' and bool(request.FILES.getlist('images')),
    })


@feature_required('health')
def treatment_create(request, horse_pk):
    """A treatment for one horse, in the pop-up sheet or as a page.
    ``?injury=<id>`` chooses that injury, and after the save the answer is
    the injury pop-out again."""
    horse = get_object_or_404(Horse, pk=horse_pk)
    injury = _injury_asked(request, horse.pk)
    form = TreatmentForm(request.POST or None, request.FILES or None, horse=horse, condition=injury)
    if request.method == 'POST' and form.is_valid():
        treatment = form.save(commit=False)
        treatment.recorded_by = request.user
        treatment.save()
        # After the save: a file that cannot be saved must not undo the treatment.
        photos, skipped = attach_photos(treatment, form.cleaned_data.get('images') or [], user=request.user)
        back = injury if injury is not None and treatment.condition_id == injury.pk else None
        if back is None:
            _tell_photos(request, photos, skipped)
        note = f"Treatment recorded for {horse.name}: {treatment.what}."
        if back is not None and photos:
            note = note[:-1] + f", with {len(photos)} photo{'s' if len(photos) != 1 else ''}."
        return _saved(request, horse, back, note)
    return _render_form(request, form, horse=horse, injury=injury)


@feature_required('health')
def treatment_update(request, pk):
    """Change a treatment, add photos to it, or delete it (the form posts
    Delete to ``treatment_delete``)."""
    treatment = get_object_or_404(Treatment.objects.select_related('horse', 'condition'), pk=pk)
    horse = treatment.horse
    injury = _injury_asked(request, horse.pk)
    form = TreatmentForm(request.POST or None, request.FILES or None, instance=treatment, horse=horse)
    if request.method == 'POST' and form.is_valid():
        changed = form.changed_data
        treatment = form.save()
        _photos_follow(treatment, changed)
        photos, skipped = attach_photos(treatment, form.cleaned_data.get('images') or [], user=request.user)
        if injury is None:
            _tell_photos(request, photos, skipped)
        return _saved(request, horse, injury, 'Treatment saved.')
    return _render_form(request, form, horse=horse, treatment=treatment, injury=injury)


@require_POST
@feature_required('health')
def treatment_delete(request, pk):
    """Delete a treatment. Its photos stay on the horse's Photos card."""
    treatment = get_object_or_404(Treatment.objects.select_related('horse'), pk=pk)
    horse = treatment.horse
    injury = _injury_asked(request, horse.pk)
    what = treatment.what
    treatment.delete()
    return _saved(request, horse, injury, f"Treatment deleted: {what}.")
