"""The Diary card of the horse page: dated notes about a horse."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.permissions import feature_required

from ..models import Horse, HorseNote

NOTE_MAX = 2000


def _back(horse_pk):
    return redirect(reverse('horse_detail', args=[horse_pk]) + '#diary')


@feature_required('horses')
@require_POST
def horse_note_add(request, pk):
    horse = get_object_or_404(Horse, pk=pk)
    text = (request.POST.get('text') or '').strip()
    if not text:
        messages.error(request, 'Type the note first.')
    elif len(text) > NOTE_MAX:
        messages.error(request, f'The note is too long ({len(text)} characters). The limit is {NOTE_MAX}.')
    else:
        HorseNote.objects.create(horse=horse, text=text, created_by=request.user)
        messages.success(request, f'Note for {horse.name} saved.')
    return _back(horse.pk)


@feature_required('horses')
@require_POST
def horse_note_delete(request, pk):
    """Delete one note. The history table keeps it."""
    note = get_object_or_404(HorseNote, pk=pk)
    horse = note.horse
    note.delete()
    messages.success(request, f'Note for {horse.name} deleted.')
    return _back(horse.pk)
