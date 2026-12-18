"""Racing colours and door tags (docs/DOOR_TAGS_PLAN.md, steps 1 to 3).

The colours belong to an owner, so the Owners feature decides access:
view access sees them on the owner page, full access changes them. A
door tag belongs to a horse, so the Horses feature decides: view access
prints it, full access changes it. The yard's door tag defaults are a
setting: full access to Settings changes them.
"""

from dataclasses import dataclass, field

from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core import tag_links
from core.downloads import attachment_header
from core.features import LEVEL_FULL, LEVEL_VIEW
from core.models import Horse, Location, Owner
from core.permissions import feature_required, has_feature_access
from core.views._popup import is_popup_request, popup_saved_response

from .access import racing_enabled
from .door_tag_pdf import DEFAULT_SIZE, SHEETS, SIZES, layout_for_size
from .door_tag_pdf import render as render_pdf
from .door_tags import TagView, apply_form, in_box_order
from .forms import DoorTagForm, DoorTagSettingsForm, DoorTagsPrintForm, RacingColoursForm, silks_from_data
from .models import TAG_LINES, DoorTagSettings, RacingColours


def _colours_of(owner):
    return RacingColours.objects.filter(owner=owner).first()


@racing_enabled
@feature_required('owners', LEVEL_FULL)
def colours_edit(request, owner_pk):
    """The colours editor: in the side pop-out from the owner page, or a full page.

    In the pop-out a save answers 204 + popup:saved, so the sheet closes and
    the owner page shows the colours and the message.
    """
    owner = get_object_or_404(Owner, pk=owner_pk)
    colours = _colours_of(owner)
    in_popup = is_popup_request(request)
    if request.method == 'POST':
        form = RacingColoursForm(request.POST, instance=colours or RacingColours(owner=owner))
        if form.is_valid():
            form.save()
            messages.success(request, f"Racing colours saved for {owner.name}.")
            if in_popup:
                return popup_saved_response()
            return redirect('owner_detail', pk=owner.pk)
        silks = silks_from_data(request.POST)
    else:
        form = RacingColoursForm(instance=colours)
        silks = colours.silks if colours else silks_from_data({})
    return render(request, 'racing/_colours_form_sheet.html' if in_popup else 'racing/colours_form.html', {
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
        'in_sheet': request.POST.get('in_sheet') == '1',
    })


@racing_enabled
@feature_required('owners', LEVEL_FULL)
@require_POST
def colours_remove(request, owner_pk):
    owner = get_object_or_404(Owner, pk=owner_pk)
    deleted, _ = RacingColours.objects.filter(owner=owner).delete()
    if deleted:
        messages.success(request, f"Racing colours removed from {owner.name}.")
    if is_popup_request(request):
        return popup_saved_response()
    return redirect('owner_detail', pk=owner.pk)


# --- door tags (docs/DOOR_TAGS_PLAN.md, step 2) -------------------------------

# A preview never makes a key (no row on a GET). Until the first print it
# shows this address: the same length as a real one, so the same code size.
PREVIEW_KEY = 'preview-xxxxxxxx'


def _qr_url(request, horse, defaults, key=None):
    """The address of the QR code, if the yard shows QR codes: the scan
    address with the horse's secret key (docs/DOOR_TAG_QR_PLAN.md), never
    the horse's id. ``key`` given: use it (a print of many tags reads all
    the keys with one query)."""
    if not defaults.show_qr:
        return ''
    return tag_links.scan_url(request, key or tag_links.key_for(horse))


def _preview_qr_url(request, horse, defaults):
    """The QR code of a preview: the horse's key if it has one, else a
    stand-in. Makes nothing."""
    if not defaults.show_qr:
        return ''
    link = getattr(horse, 'tag_link', None)  # no row: None (the error is an AttributeError)
    return tag_links.scan_url(request, link.key if link else PREVIEW_KEY)


def _preview_context(view, size_key, qr_url=''):
    """What the tag preview needs: the lines and sizes of the PDF."""
    size_key = size_key if size_key in SIZES else DEFAULT_SIZE
    label, width, height = SIZES[size_key]
    content = view.content(qr_url=qr_url)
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
    defaults = DoorTagSettings.load()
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
        **_preview_context(shown, form['size'].value(), _preview_qr_url(request, horse, defaults)),
        # The "New QR code" button: only for a horse with a printed code.
        'can_new_code': defaults.show_qr and hasattr(horse, 'tag_link'),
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
                  _preview_context(shown, form.cleaned_data.get('size'),
                                   _preview_qr_url(request, horse, DoorTagSettings.load())))


@racing_enabled
@feature_required('horses', LEVEL_VIEW)
def door_tag_pdf(request, horse_pk):
    """The saved tag as a PDF. ``?size=C7&sheet=a4`` print it another way."""
    horse = get_object_or_404(Horse, pk=horse_pk)
    view = TagView(horse)
    size = request.GET.get('size')
    sheet = request.GET.get('sheet')
    pdf = render_pdf(
        [view.content(qr_url=_qr_url(request, horse, DoorTagSettings.load()))],
        size if size in SIZES else view.tag.size,
        sheet if sheet in SHEETS else view.tag.sheet,
        title=f'Door tag - {horse.name}',
    )
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = attachment_header(f'Door tag - {horse.name}.pdf', inline=True)
    return response


# --- many tags (docs/DOOR_TAGS_PLAN.md, step 3) --------------------------------

# One print makes at most this many tags. A yard with more prints a barn at a time.
MOST_TAGS = 200


@dataclass
class Chosen:
    """The horses of one print of many tags, and how to ask for them again."""

    horses: list
    label: str                                  # 'Top barn', '3 selected horses'
    query: list = field(default_factory=list)   # [(name, value)] for the PDF link


def _chosen(request):
    """The horses that ``?location=``, ``?horse_ids=`` or ``?all=1`` name, in box order.

    Each query goes through the yard manager, so another yard's barn or
    horse is not found.
    """
    data = request.GET
    if data.get('location', '').isdigit():
        location = get_object_or_404(Location, pk=int(data['location']))
        horses = (Horse.objects.filter(is_active=True, placements__location=location,
                                       placements__end_date__isnull=True).distinct())
        return Chosen(in_box_order(horses), location.name, [('location', location.pk)])
    ids = list(dict.fromkeys(int(i) for i in data.getlist('horse_ids') if i.isdigit()))
    if ids:
        horses = in_box_order(Horse.objects.filter(pk__in=ids[:MOST_TAGS + 1]))
        count = len(horses)
        return Chosen(horses, f"{count} selected horse{'s' if count != 1 else ''}",
                      [('horse_ids', horse.pk) for horse in horses])
    if data.get('all') == '1':
        horses = (Horse.objects.filter(is_active=True, placements__end_date__isnull=True).distinct())
        return Chosen(in_box_order(horses), 'All the horses on the yard', [('all', 1)])
    raise Http404('No horses named.')


@racing_enabled
@feature_required('horses', LEVEL_VIEW)
def door_tags_print(request):
    """Print the door tags of many horses: the size and paper, then the PDF.

    In the pop-up sheet from a barn (Locations), from the bulk bar of a
    list, or from the January reminder; a full page for a direct visit.
    """
    chosen = _chosen(request)
    defaults = DoorTagSettings.load()
    in_popup = is_popup_request(request)
    return render(request, 'racing/_door_tags_print_form.html' if in_popup else 'racing/door_tags_print.html', {
        'chosen': chosen,
        'names': [horse.name for horse in chosen.horses[:8]],
        'more': max(len(chosen.horses) - 8, 0),
        'too_many': len(chosen.horses) > MOST_TAGS,
        'most_tags': MOST_TAGS,
        'form': DoorTagsPrintForm(initial={'size': defaults.size, 'sheet': defaults.sheet}),
        'show_qr': defaults.show_qr,
        'can_change_defaults': has_feature_access(request.user, 'settings', LEVEL_FULL),
        'in_popup': in_popup,
    })


@racing_enabled
@feature_required('horses', LEVEL_VIEW)
def door_tags_pdf(request):
    """One PDF with the tag of each horse, in box order."""
    chosen = _chosen(request)
    if not chosen.horses:
        raise Http404('No horses to print.')
    if len(chosen.horses) > MOST_TAGS:
        return HttpResponse(f'At most {MOST_TAGS} tags in one print. Print a barn at a time.',
                            status=400, content_type='text/plain')
    defaults = DoorTagSettings.load()
    size = request.GET.get('size')
    sheet = request.GET.get('sheet')
    keys = tag_links.keys_for(chosen.horses) if defaults.show_qr else {}
    pdf = render_pdf(
        [TagView(horse).content(qr_url=_qr_url(request, horse, defaults, keys.get(horse.pk)))
         for horse in chosen.horses],
        size if size in SIZES else defaults.size,
        sheet if sheet in SHEETS else defaults.sheet,
        title=f'Door tags - {chosen.label}',
    )
    # The January reminder stops after a print of many tags.
    DoorTagSettings.objects.filter(pk=DoorTagSettings.current().pk).update(
        printed_many_on=timezone.localdate())
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = attachment_header(f'Door tags - {chosen.label}.pdf', inline=True)
    return response


@racing_enabled
@feature_required('settings', LEVEL_FULL)
def door_tag_settings(request):
    """The yard's door tag defaults: size, paper, QR code."""
    row = DoorTagSettings.load()
    if request.method == 'POST':
        form = DoorTagSettingsForm(request.POST, instance=row)
        if form.is_valid():
            form.save()
            messages.success(request, 'Door tag settings saved.')
            return redirect(reverse('app_settings') + '#set-door-tags')
    else:
        form = DoorTagSettingsForm(instance=row)
    return render(request, 'racing/door_tag_settings.html', {'form': form})


# --- new QR codes (docs/DOOR_TAG_QR_PLAN.md, section 3) ------------------------

@racing_enabled
@feature_required('horses', LEVEL_FULL)
@require_POST
def door_tag_new_code(request, horse_pk):
    """A new QR code for one horse: a lost tag. The old code stops."""
    horse = get_object_or_404(Horse, pk=horse_pk)
    tag_links.new_key(horse)
    messages.success(
        request, f"New QR code for {horse.name}. The old code no longer works: print the tag again.")
    return redirect('racing:door_tag_edit', horse_pk=horse.pk)


@racing_enabled
@feature_required('settings', LEVEL_FULL)
@require_POST
def door_tags_new_codes(request):
    """A new QR code for every horse of the yard. Every old code stops."""
    count = tag_links.new_keys_for_yard()
    if count:
        messages.success(
            request, f"New QR codes for {count} horse{'s' if count != 1 else ''}. "
                     "The old codes no longer work: print the door tags again.")
    else:
        messages.info(request, 'No horse has a QR code yet. A code is made when a tag is printed.')
    return redirect('racing:door_tag_settings')
