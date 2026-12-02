"""A worming treatment is for an egg count
(docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.12).

An egg count and a worming treatment belong together: the count says if
the horse needs a dose. Before, they were two records with no link. The
dashboard joined them by date only: a dose on or after a high count was
the answer to it (``core.dashboard.attention._standing_egg_counts``).

Now ``WormingTreatment.egg_count`` says which count a dose was for, and
the count shows its dose. The date rule of the dashboard is the same as
before: a joined dose is never before its count, so the two agree.

- The worming form has "For an egg count": the counts of the horse of
  the last 90 days. A high count that has no dose after it is chosen
  when the form opens, because that dose is the answer to it.
- "Record for several horses" joins each dose to such a count by itself.
- The forms show the last egg count (worming) and the last dose (egg
  count), so the person sees them together.
"""

from collections import defaultdict
from datetime import timedelta

from django.utils import timezone

from .models import WormEggCount, WormingTreatment

# The same number of days as the dashboard's "high egg count" item.
WINDOW_DAYS = 90


def _day(day):
    return f"{day:%a} {day.day} {day:%b %Y}"


def count_label(count):
    """One line for an egg count in the box: "450 EPG, mild · Sat 28 Nov 2026"."""
    return f"{count.count} EPG, {count.level_label.lower()} · {_day(count.date)}"


def counts_to_choose(horse_id, keep=None):
    """The egg counts a dose of this horse can be for: the counts of the
    last WINDOW_DAYS days, newest first. ``keep``: a count that stays in
    the list at any age (the one a saved dose has)."""
    if not horse_id:
        return WormEggCount.objects.none()
    since = timezone.localdate() - timedelta(days=WINDOW_DAYS)
    counts = WormEggCount.objects.filter(horse_id=horse_id, date__gte=since)
    if keep:
        counts = counts | WormEggCount.objects.filter(pk=keep)
    return counts.order_by('-date', '-pk')


def standing_counts(horse_ids, on):
    """``{horse id: egg count}``: for each horse, its latest high count of
    the WINDOW_DAYS days to ``on`` that has no dose on or after it.

    This is the count that a dose on ``on`` answers: the same rule as the
    dashboard's (``core.dashboard.attention._standing_egg_counts``).
    """
    horse_ids = [pk for pk in horse_ids if pk]
    if not horse_ids:
        return {}
    since = on - timedelta(days=WINDOW_DAYS)
    counts = WormEggCount.objects.filter(
        horse_id__in=horse_ids, date__gte=since, date__lte=on, count__gte=WormEggCount.TREATMENT_THRESHOLD,
    ).order_by('-date', '-pk')
    doses = defaultdict(list)
    for horse_id, day in WormingTreatment.objects.filter(
        horse_id__in=horse_ids, date__gte=since,
    ).values_list('horse_id', 'date'):
        doses[horse_id].append(day)
    standing = {}
    for count in counts:
        if count.horse_id in standing:
            continue
        if any(day >= count.date for day in doses[count.horse_id]):
            continue
        standing[count.horse_id] = count
    return standing


def standing_count(horse_id, on=None):
    """The count that a dose of this horse on ``on`` (today) answers, or None."""
    return standing_counts([horse_id], on or timezone.localdate()).get(horse_id)


def last_count(horse_id):
    """The newest egg count of the horse, of any age, or None."""
    return WormEggCount.objects.filter(horse_id=horse_id).order_by('-date', '-pk').first() if horse_id else None


def last_dose(horse_id):
    """The newest worming treatment of the horse, or None."""
    return WormingTreatment.objects.filter(horse_id=horse_id).order_by('-date', '-pk').first() if horse_id else None


def keeps_its_count(dose):
    """False for a dose that cannot keep its egg count: the count is of
    another horse, or it is after the dose."""
    count = dose.egg_count if dose.egg_count_id else None
    return count is None or (count.horse_id == dose.horse_id and count.date <= dose.date)


def drop_doses_that_do_not_fit(count):
    """After a change to an egg count: the doses that are joined to it,
    and are of another horse or before it now, leave it."""
    return (
        WormingTreatment.objects.filter(egg_count=count)
        .exclude(horse_id=count.horse_id, date__gte=count.date).update(egg_count=None)
    )
