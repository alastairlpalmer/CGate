"""The rows of the horse Timeline that are not health records: the Diary
notes, the photos of a day, the training notes, the documents and the days
the horse left (docs/HORSE_TIMELINE_RECORD.md).

The Timeline is the full record of a horse: each thing that a person wrote
or added about the horse is a row of it. The cards of the page stay; a card
is where a person adds or changes a record, the Timeline is where a person
reads all of them in date order.

Each row also says who added it: a person of the yard or a supplier
(``mark_added_by``, docs/TIMELINE_ADDED_BY_PLAN.md).
"""

from dataclasses import dataclass
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from . import photo_details

# How many of each kind the Timeline shows, newest first.
NOTES = 30
TRAINING_NOTES = 20
PHOTOS = 60
DOCUMENTS = 20
MEASUREMENTS = 20
ACTIVITIES = 20


@dataclass
class PhotoDay:
    """The general photos of one day: one row of the Timeline."""
    day: object
    photos: list
    notes: list     # the note typed with each photo, each one once

    @property
    def key(self):
        return f'{self.day:%Y%m%d}'

    @property
    def label(self):
        count = len(self.photos)
        return f"{count} photo{'s' if count != 1 else ''}"


def _name(user):
    return (user.get_full_name() or user.get_username()) if user else ''


def photo_days(horse, limit=PHOTOS):
    """The newest photos of the horse, one group for each day, newest day
    first. A photo of an injury, a vet visit or a treatment is not here: it
    is on the row of that record."""
    photos = list(
        horse.photos.filter(
            condition_link__isnull=True, visit_link__isnull=True, treatment_link__isnull=True,
        ).select_related('uploaded_by')[:limit]
    )
    groups = {}
    for photo in sorted(photos, key=lambda p: (p.taken_on, p.pk)):
        group = groups.setdefault(photo.taken_on, PhotoDay(day=photo.taken_on, photos=[], notes=[]))
        text = f'{photo.get_category_display()} · {photo_details.day_text(photo.taken_on)}'
        photo.viewer_caption = f'{text}: {photo.caption}' if photo.caption else text
        photo.viewer_details = photo_details.as_attribute(
            ('Type', photo.get_category_display()),
            ('Date', photo_details.day_text(photo.taken_on)),
            ('Note', photo.caption),
            ('Added by', _name(photo.uploaded_by if photo.uploaded_by_id else None)),
        )
        group.photos.append(photo)
        if photo.caption and photo.caption not in group.notes:
            group.notes.append(photo.caption)
    return sorted(groups.values(), key=lambda group: group.day, reverse=True)


def departures(placements, today=None):
    """The placements that ended with the horse leaving the yard: no other
    placement starts on the day after (a move ends the old placement on the
    day before the new one starts). A planned end in the future is not a
    departure yet."""
    today = today or timezone.localdate()
    starts = {p.start_date for p in placements}
    return [
        p for p in placements
        if p.end_date and p.end_date <= today
        and p.end_date + timedelta(days=1) not in starts
        and not any(o.start_date == p.end_date and o.pk != p.pk for o in placements)
    ]


def local_day(stamp):
    """The date, in the yard's time, of a saved date and time."""
    return timezone.localtime(stamp).date()


# --- Who added each row (docs/TIMELINE_ADDED_BY_PLAN.md) --------------------

# The field of each kind that holds the user who added it. A kind that is
# not here uses ``created_by_id``. A photo row reads the photos.
ADDED_BY_FIELD = {
    'treatment': 'recorded_by_id',
    'document': 'uploaded_by_id',
    'training_status': 'user_id',
}
PHOTO_ROWS = ('photos', 'condition_photos')
# A departure is the end of a placement: the app does not keep who ended it.
NO_ADDED_BY = ('departure',)
# A photo row of a day can have photos of more than one person.
ADDED_BY_SHOWN = 2

# The short name and the icon of each supplier type (ServiceProvider.ProviderType).
SUPPLIER_KINDS = {
    'vet': ('Vet', 'i-stethoscope'),
    'farrier': ('Farrier', 'i-horseshoe'),
    'dentist': ('Dentist', 'i-user'),
    'physio': ('Physio', 'i-user'),
    'saddler': ('Saddler', 'i-user'),
}
SUPPLIER = ('Supplier', 'i-user')


@dataclass(frozen=True)
class Who:
    """Who added a Timeline row: ``group`` is 'yard' or 'supplier'."""
    group: str
    kind: str       # 'Yard', 'Vet', 'Farrier' ...
    name: str
    icon: str
    full: str = ''  # the full name of a person, for the tooltip

    @property
    def text(self):
        return f'{self.kind} · {self.name}'

    @property
    def title(self):
        return f'Added by {self.full or self.name} ({self.kind.lower()})'


def _related(user, name):
    try:
        return getattr(user, name)
    except AttributeError:
        # A reverse one-to-one with no row raises a subclass of
        # ObjectDoesNotExist and AttributeError.
        return None


_LOOK_UP = object()


def _provider_of(user):
    """The login's service provider in the current yard, or None."""
    from billing.models import ServiceProvider

    return ServiceProvider.objects.filter(user=user).first()


def who(user, provider=_LOOK_UP):
    """The ``Who`` for a user, or None for no user.

    A supplier is a login of a ServiceProvider (the farrier page) or of a
    C-vet practice. The name of a supplier is the business: the provider
    or the practice. All other logins are people of the yard: the name is
    the first name.
    """
    if user is None:
        return None
    # The provider of this yard only: a login can be a provider in each
    # yard (organisations/tests/test_one_login_in_each_yard.py).
    if provider is _LOOK_UP:
        provider = _provider_of(user)
    if provider is not None:
        kind, icon = SUPPLIER_KINDS.get(provider.provider_type, SUPPLIER)
        return Who('supplier', kind, provider.name, icon)
    member = _related(user, 'practice_membership')
    if member is not None:
        return Who('supplier', 'Vet', member.practice.name, 'i-stethoscope')
    full = user.get_full_name() or user.get_username().split('@')[0]
    return Who('yard', 'Yard', user.first_name or full, 'i-user', full)


def _user_ids(event):
    kind = event['type']
    if kind in NO_ADDED_BY:
        return []
    obj = event['obj']
    if kind in PHOTO_ROWS:
        found = [photo.uploaded_by_id for photo in obj.photos]
    else:
        found = [getattr(obj, ADDED_BY_FIELD.get(kind, 'created_by_id'), None)]
    return list(dict.fromkeys(pk for pk in found if pk))


def mark_added_by(events):
    """Give each Timeline event ``by`` (a list of ``Who``, at most
    ADDED_BY_SHOWN, empty when the app does not know) and ``by_more`` (the
    number of other people). Two queries for all the rows."""
    ids = [_user_ids(event) for event in events]
    wanted = {pk for row in ids for pk in row}
    users, providers = {}, {}
    if wanted:
        from billing.models import ServiceProvider

        users = {
            user.pk: user for user in get_user_model().objects.filter(pk__in=wanted)
            .select_related('practice_membership__practice')
        }
        providers = {p.user_id: p for p in ServiceProvider.objects.filter(user_id__in=wanted)}
    for event, row in zip(events, ids):
        people = [w for w in (who(users.get(pk), providers.get(pk)) for pk in row) if w]
        # Two photos of one supplier login and one of another are one
        # supplier: show each label once.
        people = list(dict.fromkeys(people))
        event['by'] = people[:ADDED_BY_SHOWN]
        event['by_more'] = max(len(people) - ADDED_BY_SHOWN, 0)
    return events
