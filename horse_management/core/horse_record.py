"""The rows of the horse Timeline that are not health records: the Diary
notes, the photos of a day, the training notes, the documents and the days
the horse left (docs/HORSE_TIMELINE_RECORD.md).

The Timeline is the full record of a horse: each thing that a person wrote
or added about the horse is a row of it. The cards of the page stay; a card
is where a person adds or changes a record, the Timeline is where a person
reads all of them in date order.
"""

from dataclasses import dataclass
from datetime import timedelta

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
