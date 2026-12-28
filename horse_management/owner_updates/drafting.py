"""The drafts the app writes: one weekly update for each horse on the yard,
and race news when a race entry changes. The yard reads them, adds its
own words, plans and photos, and sends (sending.py)."""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from .models import OwnerUpdate, RaceEntry
from .news import week_news


def week_to(today):
    """The 7 days that end yesterday: (first day, last day)."""
    end = today - timedelta(days=1)
    return end - timedelta(days=6), end


def horses_on_the_yard():
    """Active horses with an open stay. An Exists, not a join, so a
    caller can add counts and maxima without duplicate rows."""
    from core.models import Horse, Placement
    here = Placement.objects.filter(horse=OuterRef('pk'), end_date__isnull=True)
    return Horse.objects.filter(is_active=True).filter(Exists(here)).order_by('name')


def horses_with_owners():
    """Horses on the yard that have an owner to tell: a share, or the
    owner of the open stay."""
    from core.models import OwnershipShare, Placement
    shares = OwnershipShare.objects.filter(horse=OuterRef('pk'))
    stay = Placement.objects.filter(horse=OuterRef('pk'), end_date__isnull=True, owner__isnull=False)
    return horses_on_the_yard().filter(Q(Exists(shares)) | Q(Exists(stay)))


def draft_weekly(today=None, user=None, horses=None):
    """A weekly draft for each horse on the yard with an owner, that has
    none for this week; or only for ``horses`` (one owner's, from their
    panel). Returns the number made. Safe to run twice."""
    today = today or timezone.localdate()
    start, end = week_to(today)
    have = set(OwnerUpdate.objects.filter(kind=OwnerUpdate.Kind.WEEKLY, period_end=end)
               .values_list('horse_id', flat=True))
    made = 0
    chosen = horses_with_owners()
    if horses is not None:
        chosen = chosen.filter(pk__in=horses.values('pk'))
    chosen = [horse for horse in chosen if horse.pk not in have]
    news_of = week_news(chosen, start, end)
    for horse in chosen:
        news = news_of[horse.pk]
        try:
            with transaction.atomic():
                update = OwnerUpdate.objects.create(
                    horse=horse, kind=OwnerUpdate.Kind.WEEKLY, period_start=start, period_end=end,
                    summary=news.text, held_for=news.held_for, created_by=user,
                )
                if news.photos:
                    update.photos.set(news.photos)
        except IntegrityError:
            continue    # made by another run a moment ago
        made += 1
    return made


def _day(d):
    return f'{d:%a} {d.day} {d:%b}'


def race_text(entry):
    """The race news for the status of ``entry``, and why it needs a word."""
    horse, day = entry.horse.name, _day(entry.race_date)
    race = f'the {entry.race_name} at {entry.course}' if entry.race_name else entry.course
    distance = f' ({entry.distance})' if entry.distance else ''
    ridden = f', ridden by {entry.jockey}' if entry.jockey else ''
    status = RaceEntry.Status
    if entry.status == status.ENTERED:
        return f'{horse} is entered for {race} on {day}{distance}.', []
    if entry.status == status.DECLARED:
        return f'{horse} is declared to run in {race} on {day}{distance}{ridden}.', []
    if entry.status == status.NON_RUNNER:
        return f'{horse} will not run in {race} on {day}.', ['A non-runner: say why']
    if entry.place:
        return f'{horse} finished {entry.place} in {race} on {day}{ridden}.', []
    return f'{horse} ran in {race} on {day}{ridden}.', []


def draft_for_race(entry, user=None):
    """Start (or refresh) the draft race update for ``entry``.

    A draft that is not sent yet is brought up to date, so two changes
    on one day make one update, not two.
    """
    text, held_for = race_text(entry)
    update = OwnerUpdate.objects.drafts().filter(race_entry=entry).first()
    if update is None:
        update = OwnerUpdate(horse=entry.horse, kind=OwnerUpdate.Kind.RACE, race_entry=entry, created_by=user)
    update.summary = text
    update.held_for = held_for
    update.save()
    return update
