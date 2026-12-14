"""What happened to a horse in a period, from the yard's records.

``week_news`` gives the lines of a weekly update, and says which ones
need a personal word before the update can go: a vet visit, a new
condition or injury, a large cost. Routine care (farrier, vaccination,
worming), work and moves can go as they are.
"""

from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal

from django.conf import settings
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


def week_news(horse, start, end):
    """The news of ``horse`` from ``start`` to ``end`` (both included)."""
    from billing.models import ExtraCharge
    from core.models import HorsePhoto, Placement
    from health.models import FarrierVisit, MedicalCondition, Vaccination, VetVisit, WormingTreatment

    news = News()
    span = {'horse': horse, 'date__gte': start, 'date__lte': end}

    from training.access import training_on

    if training_on(horse.organisation_id):
        from training.models import Activity
        done = list(
            Activity.objects.filter(status=Activity.Status.DONE, **span)
            .select_related('work_type').order_by('date')
        )
        if done:
            kinds = Counter(a.work_type.name.lower() for a in done if a.work_type_id)
            detail = ', '.join(f'{n} {name}' for name, n in kinds.most_common())
            news.lines.append(f'Worked {_plural(len(done), "time")}' + (f': {detail}' if detail else '') + '.')

    for stay in Placement.objects.filter(horse=horse, start_date__gte=start, start_date__lte=end) \
            .select_related('location').order_by('start_date'):
        news.lines.append(f'Moved to {stay.location.name} on {_day(stay.start_date)}.')

    for visit in FarrierVisit.objects.filter(**span).order_by('date'):
        work = f' ({visit.work_done.lower()})' if visit.work_done else ''
        news.lines.append(f'Saw the farrier on {_day(visit.date)}{work}.')

    for jab in Vaccination.objects.filter(horse=horse, date_given__gte=start, date_given__lte=end) \
            .select_related('vaccination_type').order_by('date_given'):
        news.lines.append(f'Vaccinated ({jab.vaccination_type.name}) on {_day(jab.date_given)}.')

    for dose in WormingTreatment.objects.filter(**span).order_by('date'):
        news.lines.append(f'Wormed on {_day(dose.date)}.')

    for visit in VetVisit.objects.filter(**span).order_by('date'):
        reason = f': {visit.reason}' if visit.reason else ''
        news.lines.append(f'Seen by the vet on {_day(visit.date)}{reason}.')
        news.held_for.append(f'A vet visit on {_day(visit.date)}')

    tz = timezone.get_current_timezone()
    for condition in MedicalCondition.objects.filter(horse=horse).order_by('created_at'):
        day = condition.diagnosed_date or timezone.localtime(condition.created_at, tz).date()
        if start <= day <= end:
            news.lines.append(f'New condition: {condition.name} ({_day(day)}).')
            news.held_for.append(f'A new condition: {condition.name}')

    limit = Decimal(settings.OWNER_UPDATES_LARGE_COST)
    for charge in ExtraCharge.objects.filter(amount__gte=limit, **span).order_by('date'):
        what = charge.description or charge.get_charge_type_display()
        news.held_for.append(f'A cost of {gbp(charge.amount)} ({what})')

    news.photos = list(
        HorsePhoto.objects.filter(horse=horse, uploaded_at__date__gte=start, uploaded_at__date__lte=end)
        .exclude(category__in=PRIVATE_PHOTO_KINDS).order_by('-uploaded_at')[:MAX_AUTO_PHOTOS]
    )
    if not news.lines and not news.photos:
        news.held_for.append('Nothing was recorded this week')
    return news
