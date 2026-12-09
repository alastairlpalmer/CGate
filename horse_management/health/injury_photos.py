"""Photos on an injury (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.7).

A photo of an injury is a photo of the horse (``core.HorsePhoto``, with
the Injury category) and a link to the condition (``ConditionPhoto``). So
it is in the horse's Photos card, and the photo rules of the horse apply
to it.

Two places add photos: the injury form (``health.injury``), and "Add
photos" in the injury pop-out, here. The pop-out shows the photos by day,
counted from the date of the injury, with the first and the latest photo
side by side.

The photos of a vet visit that is for the injury are photos of the injury
also (plan 9.13, ``health.visit_photos``). The pop-out reads them from the
visit, so the link is stored one time.

To see an injury needs View on Health. To add photos needs Full on Health.
"""

import json
from dataclasses import dataclass

from django import forms
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from core import photo_details
from core.forms import MultipleFileField
from core.models import HorsePhoto
from core.permissions import LEVEL_FULL, LEVEL_VIEW, feature_required, has_feature_access
from core.photos import check_upload, photo_time
from core.views._popup import is_popup_request

from .models import ConditionPhoto, MedicalCondition

# The pop-up answers with this trigger when it saved and stays open: the
# page beneath it reads its data again (static/js/popup.js).
CHANGED_TRIGGER = 'popup:changed'


def attach_photos(condition, uploads, *, user, day=None, caption=''):
    """Save each good file as an Injury photo of the horse, linked to
    ``condition``. One bad file does not stop the others.

    Returns ``(photos, skipped)``: the saved photos, and a
    ``(file name, reason)`` pair for each file that was not saved.
    """
    taken_at = photo_time(day)
    photos, skipped = [], []
    for upload in uploads:
        upload, reason = check_upload(upload)
        if reason:
            skipped.append((upload.name, reason))
            continue
        with transaction.atomic():
            photo = HorsePhoto.objects.create(
                horse=condition.horse, image=upload, category=HorsePhoto.Category.INJURY,
                caption=caption, taken_at=taken_at, uploaded_by=user,
            )
            ConditionPhoto.objects.create(condition=condition, photo=photo)
        photos.append(photo)
    return photos, skipped


def saved_text(count):
    return f"{count} photo{'s' if count != 1 else ''} saved"


def condition_photos(condition):
    """The photos of a condition, oldest first: its own photos, and the
    photos of the vet visits and the treatments that are for it
    (docs/INJURY_CARE_PLAN.md, 2.2). A deleted photo is not here."""
    photos = list(HorsePhoto.objects.filter(
        Q(condition_link__condition=condition)
        | Q(visit_link__visit__condition=condition)
        | Q(treatment_link__treatment__condition=condition),
    ).select_related('visit_link', 'treatment_link'))
    photos.sort(key=lambda photo: (photo.taken_on, photo.pk))
    return photos


def day_label(number):
    """"Day 3" for a day from the date of the injury. A photo of a vet
    visit can be from before that date: "2 days before"."""
    if number >= 0:
        return f'Day {number}'
    return f"{-number} day{'s' if number != -1 else ''} before"


@dataclass
class DayGroup:
    """The photos of one day."""
    day: object
    number: int         # days from the date of the injury
    photos: list
    notes: list         # the notes typed with these photos, each one once

    @property
    def label(self):
        return day_label(self.number)


def _mark(photo, start):
    """Give a photo its day number and the text the viewer shows."""
    photo.day_number = (photo.taken_on - start).days
    photo.day_label = day_label(photo.day_number)
    # A photo that was added on a vet visit or a treatment of the injury says so.
    photo.from_visit = getattr(photo, 'visit_link', None) is not None
    photo.from_treatment = getattr(photo, 'treatment_link', None) is not None
    text = f"{photo.day_label} · {photo.taken_on:%a} {photo.taken_on.day} {photo.taken_on:%b %Y}"
    if photo.from_visit:
        text += ' · vet visit'
    elif photo.from_treatment:
        text += ' · treatment'
    photo.viewer_caption = f'{text}: {photo.caption}' if photo.caption else text
    photo.viewer_details = photo_details.as_attribute(
        ('Day', photo.day_label),
        ('Date', photo_details.day_text(photo.taken_on)),
        ('From', 'Vet visit' if photo.from_visit else 'Treatment' if photo.from_treatment else ''),
        ('Note', photo.caption),
    )
    return photo


def day_groups(condition, photos):
    """``photos`` (oldest first) as one group for each day, newest day first."""
    start = condition.start_date
    groups = {}
    for photo in photos:
        _mark(photo, start)
        group = groups.setdefault(photo.taken_on, DayGroup(photo.taken_on, photo.day_number, [], []))
        group.photos.append(photo)
        if photo.caption and photo.caption not in group.notes:
            group.notes.append(photo.caption)
    return sorted(groups.values(), key=lambda group: group.day, reverse=True)


@dataclass
class PhotoDay:
    """For the horse's Timeline: the photos that one condition got on one
    day after its first day (docs/INJURY_CARE_PLAN.md, 2.1)."""
    condition: object
    day: object
    number: int         # days from the date of the injury
    photos: list
    notes: list         # the notes typed with these photos, each one once

    @property
    def label(self):
        return day_label(self.number)

    @property
    def key(self):
        """One name for the day of this condition: each row is its own set in the photo viewer."""
        return f"{self.condition.pk}-{self.number}"


def timeline_photo_days(conditions):
    """The photos of each condition for the horse's Timeline, with one query.

    Only the photos of the condition itself: "Add photos" and the injury
    form. The photos of a vet visit or a treatment show on the row of that
    visit or treatment. The photos of the first day go on the condition,
    as ``condition.first_photos``: its own row shows them. Each later day
    is a ``PhotoDay``, which is its own row. Returns the PhotoDays, newest
    day first.
    """
    conditions = list(conditions)
    by_pk = {condition.pk: condition for condition in conditions}
    for condition in conditions:
        condition.first_photos = []
    if not conditions:
        return []
    photos = list(HorsePhoto.objects.filter(
        condition_link__condition__in=list(by_pk),
    ).select_related('condition_link', 'horse'))
    photos.sort(key=lambda photo: (photo.taken_on, photo.pk))
    days = {}
    for photo in photos:
        condition = by_pk[photo.condition_link.condition_id]
        _mark(photo, condition.start_date)
        if photo.day_number <= 0:
            condition.first_photos.append(photo)
            continue
        key = (condition.pk, photo.taken_on)
        if key not in days:
            days[key] = PhotoDay(condition, photo.taken_on, photo.day_number, [], [])
        group = days[key]
        group.photos.append(photo)
        if photo.caption and photo.caption not in group.notes:
            group.notes.append(photo.caption)
    return sorted(days.values(), key=lambda group: (group.day, group.condition.pk), reverse=True)


def detail_context(request, condition, **more):
    from .injury_visits import visits_context
    from .treatments import with_photos as treatments_with_photos

    photos = condition_photos(condition)
    groups = day_groups(condition, photos)
    today = timezone.localdate()
    # The pair shows a change over time: it needs photos from two days.
    pair = (photos[0], photos[-1]) if len(groups) > 1 else None
    can_change = has_feature_access(request.user, 'health', LEVEL_FULL)
    in_popup = is_popup_request(request)
    # The viewer has "Delete" and "Use as profile picture" for a person who
    # can change the photos of the horse, as in the horse's Photos card.
    # From the page of the injury, the action comes back to that page; from
    # the pop-out, it shows the horse page.
    if has_feature_access(request.user, 'horses', LEVEL_FULL):
        from core.views.horses import _profile_source

        horse = condition.horse
        source = _profile_source(horse.photo.name if horse.photo else '', photos)
        next_url = '' if in_popup else reverse('injury_detail', args=[condition.pk])
        for photo in photos:
            photo.viewer_actions = json.dumps(
                photo_details.actions(photo, source.pk if source else None, next_url))
    return {
        'condition': condition,
        'horse': condition.horse,
        'groups': groups,
        'pair': pair,
        'photo_count': len(photos),
        'day_now': max((today - condition.start_date).days, 0),
        'can_change': can_change,
        'in_popup': in_popup,
        # The vet visits of the injury, and the ones that can join it (plan 9.9).
        **visits_context(condition, can_change),
        # The care that the yard gave, newest first (docs/INJURY_CARE_PLAN.md, 2.2).
        'treatments': treatments_with_photos(
            condition.treatments.select_related('recorded_by').order_by('-date', '-pk')),
        **more,
    }


def _condition(pk):
    return get_object_or_404(MedicalCondition.objects.select_related('horse'), pk=pk)


@feature_required('health', LEVEL_VIEW)
def injury_detail(request, pk):
    """One injury with its photos: the pop-out on the horse page, or a page."""
    condition = _condition(pk)
    template = 'health/partials/injury_detail.html' if is_popup_request(request) else 'health/injury_detail.html'
    return render(request, template, detail_context(request, condition))


class InjuryPhotosForm(forms.Form):
    """More photos for an injury. Each file is checked by itself in
    ``attach_photos``, so ``images`` has no checks here."""

    images = MultipleFileField(required=True)
    date = forms.DateField(
        label='Date of the photos',
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'class': 'form-input', 'type': 'date'}),
        help_text='Change this for photos from a day before today.',
    )
    caption = forms.CharField(
        required=False, max_length=200, label='Note',
        widget=forms.TextInput(attrs={
            'class': 'form-input', 'placeholder': 'Optional. For example: swelling is down',
        }),
    )

    def __init__(self, *args, condition, **kwargs):
        super().__init__(*args, **kwargs)
        self.condition = condition
        today = timezone.localdate()
        self.fields['date'].initial = today
        self.fields['date'].widget.attrs.update(
            {'min': condition.start_date.isoformat(), 'max': today.isoformat()})

    def clean_images(self):
        # An empty list passes the field's own check.
        images = self.cleaned_data.get('images')
        if not images:
            raise forms.ValidationError('Add a photo first.')
        return images

    def clean_date(self):
        day = self.cleaned_data['date']
        if day > timezone.localdate():
            raise forms.ValidationError('A photo cannot have a date after today.')
        if day < self.condition.start_date:
            raise forms.ValidationError('The date cannot be before the date of the injury.')
        return day


@feature_required('health')
def injury_photos_add(request, pk):
    """Add photos to an injury. In the pop-out, a save shows the injury
    again with the new photos, and the page beneath reads its data again."""
    condition = _condition(pk)
    in_popup = is_popup_request(request)
    skipped = []
    form = InjuryPhotosForm(request.POST or None, request.FILES or None, condition=condition)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        photos, skipped = attach_photos(
            condition, data['images'], user=request.user, day=data['date'], caption=data['caption'])
        if photos:
            note = saved_text(len(photos)) + '.'
            if in_popup:
                html = render_to_string(
                    'health/partials/injury_detail.html',
                    detail_context(request, condition, saved_note=note, skipped=skipped),
                    request=request,
                )
                return HttpResponse(html, headers={'HX-Trigger': CHANGED_TRIGGER})
            messages.success(request, f"{saved_text(len(photos))} to {condition.name}.")
            for name, reason in skipped:
                messages.error(request, f"Skipped {name}: {reason}")
            return redirect('injury_detail', pk=condition.pk)
        # No file was good: show the form again, with the reason for each file.
    photos = condition_photos(condition)
    template = 'health/partials/injury_photos_form.html' if in_popup else 'health/injury_photos_form.html'
    return render(request, template, {
        'condition': condition,
        'horse': condition.horse,
        'form': form,
        'in_popup': in_popup,
        'skipped': skipped,
        # The last photo, to take the next one from the same side.
        'last_photo': _mark(photos[-1], condition.start_date) if photos else None,
        'back_url': reverse('injury_detail', args=[condition.pk]),
    })
