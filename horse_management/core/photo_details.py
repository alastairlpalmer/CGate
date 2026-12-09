"""Rows for the details panel of the photo viewer
(templates/includes/_photo_lightbox.html, static/js/lightbox.js).

A trigger gives the rows in ``data-lightbox-details`` as JSON: a list of
``{label, value, href}``. The viewer shows each value as text. A link must
be an address on this site.
"""

import json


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
