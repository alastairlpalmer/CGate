"""
Quick-add photo views: camera-first capture of condition/markings/passport
shots against a horse's record, with far fewer steps than the full
document or horse-edit forms.
"""

from pathlib import Path

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.html import format_html
from django.views.decorators.http import require_POST

from core.permissions import (
    LEVEL_FULL,
    add_to_horse_required,
    can_delete_from_horse,
    deny,
    feature_required,
    has_feature_access,
)

from ..forms import QUICK_PHOTO_PASSPORT, PhotoFrameForm, QuickPhotoForm
from ..models import Document, Horse, HorsePhoto
from ..photos import check_upload
from ._popup import is_popup_request, popup_saved_response
from ._next import safe_next
from ._undo import undo_tag


def _passport_title(index, total):
    """Auto-title for a passport Document, unique within one batch."""
    title = f"Passport photo — {date_format(timezone.localdate(), 'j M Y')}"
    if total > 1:
        title += f" ({index + 1})"
    return title


def _use_as_profile(horse, photo):
    """Copy a HorsePhoto's image onto Horse.photo — the picture shown next
    to the horse's name. The log entry keeps its own file; Horse.save()
    regenerates the avatar thumbnail from the new photo.

    The copy is named ``profile-from-<photo pk>``, so the preview gallery
    can tell it is the same picture and show it once
    (core.views.horses._profile_source)."""
    photo.image.open('rb')
    try:
        suffix = Path(photo.image.name).suffix.lower() or '.jpg'
        horse.photo.save(f'profile-from-{photo.pk}{suffix}', photo.image, save=False)
    finally:
        photo.image.close()
    horse.save(update_fields=['photo'])


def _with_frame_link(text, horse):
    """``text``, then a link to move the new photo in the small picture:
    the middle of a photo often leaves out the head."""
    return format_html(
        '{} <a href="{}" class="underline font-semibold">Adjust small picture</a>',
        text, reverse('horse_photo_frame', args=[horse.pk]),
    )


@add_to_horse_required
def horse_photo_add(request, pk):
    """Quick-add one or more photos to a horse (?category= preselects).

    Files are normalised (HEIC→JPEG, downscale) and validated one by one:
    valid files are saved and invalid ones reported per file, because a
    browser can't re-populate a file input on redisplay — all-or-nothing
    would force re-shooting the whole batch over yard 4G.

    Serves the pop-up sheet too (HX-Target: popup-body): the form partial
    alone, 204 + ``popup:saved`` once anything is saved (per-file skips
    ride along as toasts on the refresh), and the partial with the skips
    inline when nothing could be saved.
    """
    horse = get_object_or_404(Horse, pk=pk)
    in_popup = is_popup_request(request)
    # The profile picture and the passport change the record of the horse,
    # so they need Full on Horses.
    can_edit = has_feature_access(request.user, 'horses', LEVEL_FULL)
    skipped = []

    if request.method == 'POST':
        form = QuickPhotoForm(request.POST, request.FILES, can_edit_horse=can_edit)
        if form.is_valid():
            category = form.cleaned_data['category']
            caption = form.cleaned_data['caption']
            uploads = form.cleaned_data['images']
            set_profile = (
                form.cleaned_data.get('set_profile') and category != QUICK_PHOTO_PASSPORT
            )

            saved = 0
            first_photo = None
            passport_marked = False
            for index, upload in enumerate(uploads):
                upload, reason = check_upload(upload)
                if reason:
                    skipped.append((upload.name, reason))
                    continue

                if category == QUICK_PHOTO_PASSPORT:
                    passport_doc = Document.objects.create(
                        horse=horse,
                        doc_type=Document.DocType.PASSPORT,
                        title=_passport_title(index, len(uploads)),
                        file=upload,
                        notes=caption,
                        uploaded_by=request.user,
                    )
                    passport_marked = passport_marked or passport_doc.horse_passport_marked
                else:
                    photo = HorsePhoto.objects.create(
                        horse=horse,
                        image=upload,
                        category=category,
                        caption=caption,
                        uploaded_by=request.user,
                    )
                    if first_photo is None:
                        first_photo = photo
                saved += 1

            if saved:
                for name, reason in skipped:
                    messages.error(request, f"Skipped {name}: {reason}")
                noun = 'photo' if saved == 1 else 'photos'
                msg = f"{saved} {noun} saved to {horse.name}."
                if set_profile and first_photo is not None:
                    _use_as_profile(horse, first_photo)
                    msg = _with_frame_link(f"{msg} Profile picture updated.", horse)
                if passport_marked:
                    msg += f" {horse.name} now shows as having a passport."
                messages.success(request, msg)
                if in_popup:
                    return popup_saved_response()
                return redirect('horse_detail', pk=horse.pk)
            # Nothing survived: fall through and redisplay the form with
            # the per-file errors shown inline.
    else:
        initial = {}
        category = request.GET.get('category', '')
        valid_categories = {c for c, _ in QuickPhotoForm.base_fields['category'].choices}
        if category in valid_categories:
            initial['category'] = category
        form = QuickPhotoForm(initial=initial, can_edit_horse=can_edit)

    template = 'horses/partials/photo_form.html' if in_popup else 'horses/photo_quick_add.html'
    return render(request, template, {
        'form': form,
        'horse': horse,
        'in_popup': in_popup,
        'skipped': skipped,
    })


@add_to_horse_required
def horse_photo_delete(request, pk):
    """Delete a horse photo (POST only). A soft delete with Undo, and no
    confirm step (UX review B4): the files stay until the nightly purge."""
    photo = get_object_or_404(HorsePhoto, pk=pk)
    if not can_delete_from_horse(request.user, photo.uploaded_by_id):
        return deny(request)
    horse = photo.horse

    if request.method != 'POST':
        return redirect('horse_detail', pk=horse.pk)

    photo.soft_delete(request.user)
    messages.success(
        request, f"Photo of {horse.name} deleted.",
        extra_tags=undo_tag(reverse('horse_photo_restore', args=[photo.pk])),
    )
    # The photo viewer on an injury page gives that page as ``next``.
    return redirect(safe_next(request, reverse('horse_detail', args=[horse.pk])))


@add_to_horse_required
@require_POST
def horse_photo_restore(request, pk):
    """Undo a photo delete (the toast's Undo, or Recently Deleted)."""
    photo = get_object_or_404(HorsePhoto.all_objects.deleted(), pk=pk)
    if not can_delete_from_horse(request.user, photo.uploaded_by_id):
        return deny(request)
    photo.restore()
    messages.success(request, f"Photo of {photo.horse.name} restored.")
    return redirect(safe_next(request, reverse('horse_detail', args=[photo.horse_id])))


@feature_required('horses')
def horse_photo_set_profile(request, pk):
    """Make a logged photo the horse's profile picture (POST only)."""
    photo = get_object_or_404(HorsePhoto, pk=pk)
    horse = photo.horse

    if request.method == 'POST':
        target = safe_next(request, reverse('horse_detail', args=[horse.pk]))
        # A photo of an injury (a wound, a bandage) is not a profile picture.
        # No page has a button for it; this stops a request made by hand.
        if photo.category == HorsePhoto.Category.INJURY:
            messages.error(request, "A photo of an injury cannot be the profile picture.")
            return redirect(target)
        _use_as_profile(horse, photo)
        messages.success(request, _with_frame_link(f"{horse.name}'s profile picture updated.", horse))
        return redirect(target)
    return redirect('horse_detail', pk=horse.pk)


@feature_required('horses')
def horse_photo_frame(request, pk):
    """Move and zoom the photo in the horse's small round picture. In the
    pop-up sheet, or a full page. The photo itself does not change."""
    horse = get_object_or_404(Horse, pk=pk)
    if not horse.photo:
        return redirect('horse_detail', pk=horse.pk)
    in_popup = is_popup_request(request)
    error = ''
    if request.method == 'POST':
        form = PhotoFrameForm(request.POST)
        if not form.is_valid():
            error = 'The position of the photo is not correct. Try again.'
        elif not horse.set_photo_frame(**form.cleaned_data):
            error = 'We cannot read this photo. Add the photo again.'
        else:
            messages.success(request, f"Small picture of {horse.name} saved.")
            return popup_saved_response() if in_popup else redirect('horse_detail', pk=horse.pk)
    template = 'horses/partials/photo_frame_form.html' if in_popup else 'horses/photo_frame.html'
    return render(request, template, {'horse': horse, 'in_popup': in_popup, 'error': error})
