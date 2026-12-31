"""Add, change or remove an owner's picture or logo (docs/OWNER_PICTURES.md).

In the side pop-out from the owner page (the picture beside the name), or
a full page. Full access to Owners changes it. The app keeps only a small
square JPEG that it makes (core.images.make_owner_picture), under the
yard's folder: ``org/<yard>/owners/pictures/``.
"""

import uuid

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..forms import OwnerPictureForm
from ..images import make_owner_picture
from ..models import Owner
from ..owner_pictures import picture_of
from ..permissions import feature_required
from ._popup import is_popup_request, popup_saved_response


def _delete_file_after_commit(storage, name):
    """Delete the old file only when the new row is saved: a rollback then
    keeps a row that names a file that is still there."""
    if name:
        transaction.on_commit(lambda: storage.delete(name))


def _save(owner, field_names):
    # Not a change of contact details: no history row (Owner.history
    # leaves the picture out).
    owner.skip_history_when_saving = True
    try:
        owner.save(update_fields=field_names)
    finally:
        del owner.skip_history_when_saving


def set_picture(owner, content):
    """Store ``content`` (a square JPEG) as the owner's picture. A new name
    each time, so a browser does not show the old picture from its cache."""
    old = owner.picture.name if owner.picture else ''
    owner.picture.save(f'owner-{owner.pk}-{uuid.uuid4().hex[:8]}.jpg', content, save=False)
    owner.colours_as_picture = False  # a new picture shows
    _save(owner, ['picture', 'colours_as_picture', 'updated_at'])
    _delete_file_after_commit(owner.picture.storage, old)


def remove_picture(owner):
    if not owner.picture:
        return False
    old = owner.picture.name
    storage = owner.picture.storage
    owner.picture = None
    owner.colours_as_picture = False
    _save(owner, ['picture', 'colours_as_picture', 'updated_at'])
    _delete_file_after_commit(storage, old)
    return True


@feature_required('owners')
def owner_picture(request, pk):
    owner = get_object_or_404(Owner, pk=pk)
    in_popup = is_popup_request(request)
    posted = request.method == 'POST'
    form = OwnerPictureForm(request.POST if posted else None, request.FILES if posted else None)
    if posted and form.is_valid():
        done = True
        if form.cleaned_data.get('remove'):
            with transaction.atomic():
                removed = remove_picture(owner)
            if removed:
                messages.success(request, f"Picture removed from {owner.name}.")
        else:
            content = make_owner_picture(form.cleaned_data['picture'])
            if content is None:
                form.add_error('picture', 'This file is not a picture we can read. Use a JPEG, PNG or HEIC file.')
                done = False
            else:
                with transaction.atomic():
                    set_picture(owner, content)
                messages.success(request, f"Picture saved for {owner.name}.")
        if done:
            if in_popup:
                return popup_saved_response()
            return redirect('owner_detail', pk=owner.pk)
    context = {
        'owner': owner,
        'form': form,
        'picture': picture_of(owner),
        'in_popup': in_popup,
    }
    template = 'owners/partials/_picture_form.html' if in_popup else 'owners/picture_form.html'
    return render(request, template, context)


@require_POST
@feature_required('owners')
def owner_picture_show(request, pk):
    """Which one shows beside the name, for an owner with a picture and
    racing colours: ``show`` is ``picture`` or ``colours``."""
    owner = get_object_or_404(Owner, pk=pk)
    owner.colours_as_picture = request.POST.get('show') == 'colours'
    _save(owner, ['colours_as_picture', 'updated_at'])
    return redirect('owner_detail', pk=owner.pk)
