"""Rows for the details panel of the photo viewer
(templates/includes/_photo_lightbox.html, static/js/lightbox.js).

A trigger gives the rows in ``data-lightbox-details`` as JSON: a list of
``{label, value, href}``. The viewer shows each value as text. A link must
be an address on this site.
"""

import json
import re
from pathlib import PurePosixPath
from urllib.parse import urlsplit


def day_text(day):
    """"Wed 9 Dec 2026"."""
    return f"{day:%a} {day.day} {day:%b %Y}"


def rows(*pairs):
    """``(label, value)`` or ``(label, value, href)`` pairs as rows. A pair
    with no value is left out."""
    result = []
    for pair in pairs:
        label, value = pair[0], pair[1]
        if value in (None, ''):
            continue
        row = {'label': label, 'value': str(value)}
        if len(pair) > 2 and pair[2]:
            row['href'] = pair[2]
        result.append(row)
    return result


def as_attribute(*pairs):
    """The rows as the text of ``data-lightbox-details``."""
    return json.dumps(rows(*pairs))


def actions(photo, profile_photo_pk=None, next_url=''):
    """Where the viewer's "Delete" and "Use as profile picture" post to,
    for one HorsePhoto (the text of ``data-lightbox-actions`` after
    ``json.dumps``).

    The photo that the profile picture came from has no "Use as profile
    picture", and a photo with the Injury category has none. ``next_url`` is the page to show after the action; without
    it, that is the horse page.
    """
    from django.urls import reverse

    result = {'delete': reverse('horse_photo_delete', args=[photo.pk])}
    # A photo of an injury (a wound, a bandage) is not a profile picture.
    if photo.pk != profile_photo_pk and photo.category != 'injury':
        result['profile'] = reverse('horse_photo_set_profile', args=[photo.pk])
    if next_url:
        result['next'] = next_url
    return result


_PROFILE_FROM = re.compile(r'^profile-from-(\d+)(?:_[A-Za-z0-9]{7})?$')


def profile_pk(horse):
    """The pk of the photo that "Use as profile picture" made the profile
    picture of ``horse`` from, read from the name of the file, or None."""
    name = horse.photo.name if horse.photo else ''
    marked = _PROFILE_FROM.match(PurePosixPath(name).stem) if name else None
    return int(marked.group(1)) if marked else None


def page_now(request):
    """The address of the page that the person sees, as a path on this
    site. A part of a page that htmx asked for (a pop-up, a list that a
    filter loads again) has the address of the page in ``HX-Current-URL``;
    a full page, and a boosted link, is the address of the request."""
    if request.headers.get('HX-Request') and not request.headers.get('HX-Boosted'):
        shown = urlsplit(request.headers.get('HX-Current-URL', ''))
        if not shown.path.startswith('/') or shown.path.startswith('//'):
            return ''
        return shown.path + (f'?{shown.query}' if shown.query else '')
    return request.get_full_path()


def actions_for(request, photo):
    """The text of ``data-lightbox-actions`` for a photo in a strip (a vet
    visit, a treatment, a Timeline row), or '' for a person who cannot
    change the photos of the horse. The action comes back to the page that
    the person sees."""
    from core.permissions import LEVEL_FULL, has_feature_access

    if request is None or not has_feature_access(request.user, 'horses', LEVEL_FULL):
        return ''
    return json.dumps(actions(photo, profile_pk(photo.horse), page_now(request)))
