"""Photos on a vet visit (docs/TRAINING_BOARD_REDESIGN_PLAN.md, 9.13).

A person at a vet visit takes photos: the injury on that day, an X-ray on
the vet's screen, the vet's written notes. Before, the vet visit form took
no photo. Now it has a Photos part, for a new visit and for a saved one.

A photo of a vet visit is a photo of the horse (``core.HorsePhoto``, with
the Vet visit category) and a link to the visit (``VisitPhoto``): the same
shape as a photo of an injury (``health.injury_photos``). So it is in the
horse's Photos card, and the photo rules of the horse apply to it: a
smaller size, no location data, delete with Undo.

Where a person sees the photos of a visit:

- in the row of the visit: the horse's Timeline, the vet visit lists;
- in the vet visit form, on Edit;
- in the injury, when the visit is for an injury. The link is not stored
  two times: the injury reads the photos of its visits
  (``health.injury_photos.condition_photos``). So a visit that joins an
  injury later brings its photos, and a visit that leaves takes them.

The photos are saved after the visit: a photo that cannot be saved is
reported, and the visit stays recorded.
"""

from collections import defaultdict

from django.contrib import messages
from django.db import transaction

from core import photo_details
from core.models import HorsePhoto
from core.photos import check_upload, photo_time

from .models import VisitPhoto


def attach_photos(visit, uploads, *, user):
    """Save each good file as a Vet visit photo of the visit's horse,
    linked to ``visit``, with the date of the visit. One bad file does not
    stop the others.

    Returns ``(photos, skipped)``: the saved photos, and a
    ``(file name, reason)`` pair for each file that was not saved.
    """
    taken_at = photo_time(visit.date)
    photos, skipped = [], []
    for upload in uploads:
        upload, reason = check_upload(upload)
        if reason:
            skipped.append((upload.name, reason))
            continue
        with transaction.atomic():
            photo = HorsePhoto.objects.create(
                horse_id=visit.horse_id, image=upload, category=HorsePhoto.Category.VET,
                taken_at=taken_at, uploaded_by=user,
            )
            VisitPhoto.objects.create(visit=visit, photo=photo)
        photos.append(photo)
    return photos, skipped


def tell(request, photos, skipped):
    """Tell the person what was saved, and each file that was not."""
    if photos:
        count = len(photos)
        messages.success(request, f"{count} photo{'s' if count != 1 else ''} saved with the vet visit.")
    for name, reason in skipped:
        messages.error(request, f"The photo {name} was not saved: {reason}")


def visit_caption(visit):
    """The line the viewer shows under a photo of this visit:
    "Vet visit · Wed 2 Dec 2026: Lame near fore"."""
    return f"Vet visit · {visit.date:%a} {visit.date.day} {visit.date:%b %Y}: {visit.reason}"


def with_photos(visits):
    """Give each visit its photos as ``visit.photos``, oldest first, with
    one query for all the visits. A deleted photo is not there. Returns
    the visits as a list."""
    visits = list(visits)
    by_visit = defaultdict(list)
    if visits:
        photos = HorsePhoto.objects.filter(
            visit_link__visit__in=[visit.pk for visit in visits],
        ).select_related('visit_link', 'horse').order_by('pk')
        for photo in photos:
            by_visit[photo.visit_link.visit_id].append(photo)
    for visit in visits:
        visit.photos = by_visit.get(visit.pk, [])
        caption = visit_caption(visit)
        details = photo_details.as_attribute(
            ('Type', 'Vet visit'),
            ('Date', photo_details.day_text(visit.date)),
            ('Reason', visit.reason),
            ('Diagnosis', visit.diagnosis),
        )
        for photo in visit.photos:
            photo.viewer_caption = caption
            photo.viewer_details = details
    return visits


def photos_of(visit):
    """The photos of one saved visit, oldest first."""
    return with_photos([visit])[0].photos if visit.pk else []


def when_the_visit_changed(visit, changed):
    """A saved visit with photos got another horse or another date. The
    photos are a part of the visit, so they go with it. Returns the
    sentences to tell the person.

    Another horse: a visit that was recorded for the wrong horse has
    photos of the right horse, so the photos move to that horse. Another
    date: the photos get the new date, because the injury counts its days
    from the date of each photo.
    """
    photos = HorsePhoto.objects.filter(visit_link__visit=visit)
    count = photos.count()
    if not count:
        return []
    said = []
    plural = 's' if count != 1 else ''
    if 'horse' in changed:
        photos.update(horse_id=visit.horse_id)
        said.append(f"The {count} photo{plural} of this visit moved to {visit.horse.name} also.")
    if 'date' in changed:
        photos.update(taken_at=photo_time(visit.date))
    return said
