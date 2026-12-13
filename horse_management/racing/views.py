"""Racing colours and door tags (docs/DOOR_TAGS_PLAN.md, steps 1 and 2).

The colours belong to an owner, so the Owners feature decides access:
view access sees them on the owner page, full access changes them. A
door tag belongs to a horse, so the Horses feature decides: view access
prints it, full access changes it.
"""

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.downloads import attachment_header
from core.features import LEVEL_FULL, LEVEL_VIEW
from core.models import Horse, Owner
from core.permissions import feature_required

from .access import racing_enabled
from .door_tag_pdf import DEFAULT_SIZE, SHEETS, SIZES, layout_for_size
from .door_tag_pdf import render as render_pdf
from .door_tags import TagView, apply_form
from .forms import DoorTagForm, RacingColoursForm, silks_from_data
from .models import TAG_LINES, RacingColours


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


# --- door tags (docs/DOOR_TAGS_PLAN.md, step 2) -------------------------------

def _preview_context(view, size_key):
    """What the tag preview needs: the lines and sizes of the PDF."""
    size_key = size_key if size_key in SIZES else DEFAULT_SIZE
    label, width, height = SIZES[size_key]
    content = view.content()
    return {
        'content': content,
        'tag': layout_for_size(content, size_key),
        'size_label': label,
        'width_mm': width,
        'height_mm': height,
    }


@racing_enabled
@feature_required('horses', LEVEL_FULL)
def door_tag_edit(request, horse_pk):
    horse = get_object_or_404(Horse, pk=horse_pk)
    view = TagView(horse)
    if request.method == 'POST':
        form = DoorTagForm(request.POST, view=view)
        if form.is_valid():
            tag = view.tag
            apply_form(tag, form.cleaned_data)
            tag.updated_by = request.user
            tag.full_clean(exclude=['horse', 'colours', 'updated_by'])
            tag.save()
            if request.POST.get('then') == 'pdf':
                return redirect(reverse('racing:door_tag_pdf', args=[horse.pk]))
            messages.success(request, f"Door tag saved for {horse.name}.")
            return redirect('horse_detail', pk=horse.pk)
        shown = apply_form(view.tag, form.cleaned_data)
    else:
        form = DoorTagForm(view=view)
        shown = view
    return render(request, 'racing/door_tag_form.html', {
        'horse': horse,
        'form': form,
        'line_fields': [form[key] for key in TAG_LINES if key != 'colours_words'],
        # For Alpine: the text of each line, the record's text, and the
        # colours in words for each choice of colours.
        'editor_state': {
            'values': {key: form[key].value() or '' for key in TAG_LINES},
            'records': {line.key: line.record for line in view.lines},
            'words': view.words_by_choice(),
            'choice': form['colours_choice'].value() or '',
        },
        **_preview_context(shown, form['size'].value()),
    })


@racing_enabled
@feature_required('horses', LEVEL_FULL)
@require_POST
def door_tag_preview(request, horse_pk):
    """The tag as the form is now. Saves nothing."""
    horse = get_object_or_404(Horse, pk=horse_pk)
    view = TagView(horse)
    form = DoorTagForm(request.POST, view=view)
    form.is_valid()
    shown = apply_form(view.tag, form.cleaned_data)
    return render(request, 'racing/_door_tag_preview.html',
                  _preview_context(shown, form.cleaned_data.get('size')))


@racing_enabled
@feature_required('horses', LEVEL_VIEW)
def door_tag_pdf(request, horse_pk):
    """The saved tag as a PDF. ``?size=C7&sheet=a4`` print it another way."""
    horse = get_object_or_404(Horse, pk=horse_pk)
    view = TagView(horse)
    size = request.GET.get('size')
    sheet = request.GET.get('sheet')
    pdf = render_pdf(
        [view.content()],
        size if size in SIZES else view.tag.size,
        sheet if sheet in SHEETS else view.tag.sheet,
        title=f'Door tag - {horse.name}',
    )
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = attachment_header(f'Door tag - {horse.name}.pdf', inline=True)
    return response
