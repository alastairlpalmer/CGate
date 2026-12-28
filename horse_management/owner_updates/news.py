"""What happened to a horse in a period, from the yard's records.

``week_news`` gives the lines of a weekly update, and says which ones
need a personal word before the update can go: a vet visit, a new
condition or injury, a large cost. Routine care (farrier, vaccination,
worming), work and moves can go as they are.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from core.templatetags.ui_extras import gbp

# Photos of these kinds are never added to an update by themselves: they
# can show an injury. The yard can still add one by hand.
PRIVATE_PHOTO_KINDS = ('injury', 'vet')
MAX_AUTO_PHOTOS = 6


@dataclass
class News:
    lines: list = field(default_factory=list)       # what happened, one line each
    held_for: list = field(default_factory=list)    # why it needs a personal word
    photos: list = field(default_factory=list)      # HorsePhoto, newest first

    @property
    def text(self):
        return '\n'.join(f'- {line}' for line in self.lines)


def _day(d):
    return f'{d:%a} {d.day} {d:%b}'


def _plural(n, word):
    return f'{n} {word}' + ('' if n == 1 else 's')


def week_news(horses, start, end):
    """The news of each of ``horses`` from ``start`` to ``end`` (both
    included): ``{horse id: News}``.

    One query for each kind of record, for all the horses together: the
    weekly drafts of a whole yard asked nine queries for each horse.
    """
    from billing.models import ExtraCharge
    from core.models import HorsePhoto, Placement
    from health.models import FarrierVisit, MedicalCondition, Vaccination, VetVisit, WormingTreatment
    from training.access import training_on

    horses = list(horses)
    found = {horse.pk: News() for horse in horses}
    if not found:
        return found
    span = {'horse__in': list(found), 'date__gte': start, 'date__lte': end}

    training = {yard: training_on(yard) for yard in {horse.organisation_id for horse in horses}}
    in_training = [horse.pk for horse in horses if training[horse.organisation_id]]
    if in_training:
        from training.models import Activity
        work = defaultdict(list)
        for horse_id, name in (
            Activity.objects.filter(status=Activity.Status.DONE, **{**span, 'horse__in': in_training})
            .order_by('date', 'pk').values_list('horse_id', 'work_type__name')
        ):
            work[horse_id].append(name.lower())
        for horse_id, names in work.items():
            detail = ', '.join(f'{n} {name}' for name, n in Counter(names).most_common())
            found[horse_id].lines.append(f'Worked {_plural(len(names), "time")}: {detail}.')

    for stay in Placement.objects.filter(horse__in=list(found), start_date__gte=start, start_date__lte=end) \
            .select_related('location').order_by('start_date', 'pk'):
        found[stay.horse_id].lines.append(f'Moved to {stay.location.name} on {_day(stay.start_date)}.')

    for visit in FarrierVisit.objects.filter(**span).order_by('date', 'pk'):
        work_done = f' ({visit.work_done.lower()})' if visit.work_done else ''
        found[visit.horse_id].lines.append(f'Saw the farrier on {_day(visit.date)}{work_done}.')

    for jab in Vaccination.objects.filter(horse__in=list(found), date_given__gte=start, date_given__lte=end) \
            .select_related('vaccination_type').order_by('date_given', 'pk'):
        found[jab.horse_id].lines.append(f'Vaccinated ({jab.vaccination_type.name}) on {_day(jab.date_given)}.')

    for dose in WormingTreatment.objects.filter(**span).order_by('date', 'pk'):
        found[dose.horse_id].lines.append(f'Wormed on {_day(dose.date)}.')

    for visit in VetVisit.objects.filter(**span).order_by('date', 'pk'):
        reason = f': {visit.reason}' if visit.reason else ''
        news = found[visit.horse_id]
        news.lines.append(f'Seen by the vet on {_day(visit.date)}{reason}.')
        news.held_for.append(f'A vet visit on {_day(visit.date)}')

    # The day of a condition: when it was diagnosed, else when it was written down.
    for condition in MedicalCondition.objects.filter(horse__in=list(found)).filter(
        Q(diagnosed_date__gte=start, diagnosed_date__lte=end)
        | Q(diagnosed_date__isnull=True, created_at__date__gte=start, created_at__date__lte=end)
    ).order_by('created_at', 'pk'):
        day = condition.diagnosed_date or timezone.localtime(condition.created_at).date()
        news = found[condition.horse_id]
        news.lines.append(f'New condition: {condition.name} ({_day(day)}).')
        news.held_for.append(f'A new condition: {condition.name}')

    limit = Decimal(settings.OWNER_UPDATES_LARGE_COST)
    for charge in ExtraCharge.objects.filter(amount__gte=limit, **span).order_by('date', 'pk'):
        what = charge.description or charge.get_charge_type_display()
        found[charge.horse_id].held_for.append(f'A cost of {gbp(charge.amount)} ({what})')

    for photo in HorsePhoto.objects.filter(
        horse__in=list(found), uploaded_at__date__gte=start, uploaded_at__date__lte=end,
    ).exclude(category__in=PRIVATE_PHOTO_KINDS).order_by('-uploaded_at', '-pk'):
        photos = found[photo.horse_id].photos
        if len(photos) < MAX_AUTO_PHOTOS:
            photos.append(photo)

    for news in found.values():
        if not news.lines and not news.photos:
            news.held_for.append('Nothing was recorded this week')
    return found
