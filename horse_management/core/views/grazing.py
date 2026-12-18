"""Grazing: grass mixes, sowings, cattle and sheep on a field, and the
report that compares fields and mixes by the grazing days they gave.

The numbers are worked out in core.grazing. The forms open in the shared
pop-up sheet from a field's Grazing tab and from the report; a GET outside
the sheet goes back to the page the buttons are on.
"""

from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Min
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..forms import FieldSowingForm, GrassMixForm, LivestockGrazingForm
from ..grazing import grazing_report
from ..models import FieldSowing, GrassMix, LivestockGrazing, Location, Placement
from ..permissions import LEVEL_VIEW, feature_required
from ._popup import is_popup_request, popup_saved_response


def _field_or_404(pk):
    location = get_object_or_404(Location, pk=pk)
    if location.is_barn:
        raise Http404("A barn is not grazed.")
    return location


def _grazing_tab(location):
    return redirect(f"{reverse('location_detail', kwargs={'pk': location.pk})}?tab=grazing")


def _report_page():
    return redirect('grazing_report')


def _sheet(request, form, submit_label, intro=''):
    return render(request, 'includes/popup_form.html', {
        'form': form, 'in_popup': True,
        'popup_submit_label': submit_label, 'popup_intro': intro,
    })


def _form_view(request, form_class, back, submit_label, save, *, instance=None, intro='', initial=None):
    """GET opens the form in the sheet; POST saves it.

    ``save(form)`` stores the record and returns the success message.
    Outside the sheet a GET goes back to ``back``, and an invalid post
    shows its errors there as messages.
    """
    in_popup = is_popup_request(request)
    kwargs = {'instance': instance} if instance is not None else {}
    if request.method != 'POST':
        if in_popup:
            return _sheet(request, form_class(initial=initial, **kwargs), submit_label, intro)
        return back
    form = form_class(request.POST, **kwargs)
    if not form.is_valid():
        if in_popup:
            return _sheet(request, form, submit_label, intro)
        for errors in form.errors.values():
            for err in errors:
                messages.error(request, err)
        return back
    messages.success(request, save(form))
    return popup_saved_response() if in_popup else back


# ── Report ───────────────────────────────────────────────────────────────

@feature_required('locations', LEVEL_VIEW)
def grazing_report_view(request):
    from .locations import resolve_usage_window, _usage_year_choices
    window = resolve_usage_window(request)
    report = grazing_report(window)
    first_stay = Placement.objects.aggregate(first=Min('start_date'))['first']
    earliest = first_stay.year if first_stay else None
    return render(request, 'locations/grazing_report.html', {
        'report': report,
        'window': window,
        'usage_range': window['range'],
        'usage_year': window['year'],
        'usage_year_choices': _usage_year_choices(earliest),
        'grass_mixes': GrassMix.objects.order_by('name'),
    })


# ── Grass mixes ──────────────────────────────────────────────────────────

@feature_required('locations')
def grass_mix_add(request):
    def save(form):
        mix = form.save()
        return f"Grass mix {mix.name} added."
    return _form_view(request, GrassMixForm, _report_page(), 'Add mix', save,
                      initial={'reseed_after_years': 7})


@feature_required('locations')
def grass_mix_edit(request, mix_pk):
    mix = get_object_or_404(GrassMix, pk=mix_pk)

    def save(form):
        form.save()
        return f"Grass mix {mix.name} saved."
    return _form_view(request, GrassMixForm, _report_page(), 'Save changes', save, instance=mix)


# ── Sowings ──────────────────────────────────────────────────────────────

@feature_required('locations')
def field_sowing_add(request, pk):
    location = _field_or_404(pk)

    def save(form):
        sowing = form.save(location)
        return f"{location.name}: sown with {sowing.grass_mix.name} on {sowing.sown_on:%-d %b %Y}."
    return _form_view(
        request, FieldSowingForm, _grazing_tab(location), 'Save sowing', save,
        initial={'sown_on': timezone.localdate()},
        intro="Record the day this field was sown or re-seeded, and the mix that went in.",
    )


@feature_required('locations')
@require_POST
def field_sowing_delete(request, pk, sowing_pk):
    location = _field_or_404(pk)
    sowing = get_object_or_404(FieldSowing, pk=sowing_pk, location=location)
    sowing.delete()
    messages.success(request, f"Sowing of {sowing.grass_mix.name} on {sowing.sown_on:%-d %b %Y} removed.")
    return _grazing_tab(location)


# ── Cattle and sheep ─────────────────────────────────────────────────────

@feature_required('locations')
def livestock_add(request, pk):
    location = _field_or_404(pk)

    def save(form):
        group = form.save(commit=False)
        group.location = location
        group.save()
        return f"{group.head_count} {group.get_kind_display().lower()} added to {location.name}."
    return _form_view(
        request, LivestockGrazingForm, _grazing_tab(location), 'Add', save,
        initial={'start_date': timezone.localdate()},
        intro="Horses are counted from their moves. Add cattle and sheep here.",
    )


@feature_required('locations')
def livestock_edit(request, pk, group_pk):
    location = _field_or_404(pk)
    group = get_object_or_404(LivestockGrazing, pk=group_pk, location=location)

    def save(form):
        form.save()
        return f"{group.head_count} {group.get_kind_display().lower()} on {location.name} saved."
    return _form_view(request, LivestockGrazingForm, _grazing_tab(location), 'Save changes', save,
                      instance=group)


@feature_required('locations')
@require_POST
def livestock_delete(request, pk, group_pk):
    location = _field_or_404(pk)
    group = get_object_or_404(LivestockGrazing, pk=group_pk, location=location)
    group.delete()
    messages.success(request, f"{group.head_count} {group.get_kind_display().lower()} removed from {location.name}.")
    return _grazing_tab(location)
