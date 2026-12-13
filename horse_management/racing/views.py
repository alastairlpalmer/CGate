"""Racing colours: edit, preview and remove (docs/DOOR_TAGS_PLAN.md, step 1).

The colours belong to an owner, so the Owners feature decides access:
view access sees them on the owner page, full access changes them.
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.features import LEVEL_FULL
from core.models import Owner
from core.permissions import feature_required

from .access import racing_enabled
from .forms import RacingColoursForm, silks_from_data
from .models import RacingColours


def _colours_of(owner):
    return RacingColours.objects.filter(owner=owner).first()


@racing_enabled
@feature_required('owners', LEVEL_FULL)
def colours_edit(request, owner_pk):
    owner = get_object_or_404(Owner, pk=owner_pk)
    colours = _colours_of(owner)
    if request.method == 'POST':
        form = RacingColoursForm(request.POST, instance=colours or RacingColours(owner=owner))
        if form.is_valid():
            form.save()
            messages.success(request, f"Racing colours saved for {owner.name}.")
            return redirect('owner_detail', pk=owner.pk)
        silks = silks_from_data(request.POST)
    else:
        form = RacingColoursForm(instance=colours)
        silks = colours.silks if colours else silks_from_data({})
    return render(request, 'racing/colours_form.html', {
        'owner': owner,
        'colours': colours,
        'form': form,
        'silks': silks,
        'registered_words': form['registered_words'].value() or '',
    })


@racing_enabled
@feature_required('owners', LEVEL_FULL)
@require_POST
def colours_preview(request, owner_pk):
    """The drawing and the words for the form as it is now. Saves nothing."""
    owner = get_object_or_404(Owner, pk=owner_pk)
    return render(request, 'racing/_colours_preview.html', {
        'owner': owner,
        'silks': silks_from_data(request.POST),
        'registered_words': request.POST.get('registered_words', '').strip()[:200],
    })


@racing_enabled
@feature_required('owners', LEVEL_FULL)
@require_POST
def colours_remove(request, owner_pk):
    owner = get_object_or_404(Owner, pk=owner_pk)
    deleted, _ = RacingColours.objects.filter(owner=owner).delete()
    if deleted:
        messages.success(request, f"Racing colours removed from {owner.name}.")
    return redirect('owner_detail', pk=owner.pk)
