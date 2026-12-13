"""Uploaded files for each yard (wave 2, step 3).
docs/MULTI_TENANCY_PLAN.md, section 7.6 ("Wave 2 in steps").

A new file of a yard model goes under ``org/<yard id>/``, for example
``org/1/documents/2026/12/passport.pdf``. So:

- the files of one yard are in one folder: "move one yard" and the
  removal of a closed yard's data find them by the folder;
- the media view (``SERVE_MEDIA``, horse_management/urls.py) refuses a
  file of another yard before it looks at anything else.

The files of today keep their paths (``documents/2026/11/...``): a row
keeps the name it has, and the media view still serves it by its row's
rules. "Move one yard" moves them.

With S3 (production), a signed link is made from a row, and a row is
found through the yard manager: a yard cannot get a link to another
yard's file.

``organisations/tests/test_files.py`` checks that each file field of a
yard model uses ``YardPath``.
"""

import datetime
import posixpath
import re

from django.utils.deconstruct import deconstructible

# org/<id>/<the rest>. The id has no leading zero.
_YARD_FILE = re.compile(r'org/([1-9][0-9]*)/(.+)')


@deconstructible
class YardPath:
    """``upload_to`` for a file of a yard model: ``org/<yard id>/`` and then
    ``path``, with the same ``strftime`` codes as a plain ``upload_to``."""

    def __init__(self, path):
        self.path = path

    def __call__(self, instance, filename):
        if instance.organisation_id is None:
            raise ValueError(f'{type(instance).__name__} has no yard: its file has no folder.')
        # The same clock as Django's own upload_to.
        folder = datetime.datetime.now().strftime(self.path)
        return posixpath.join(f'org/{int(instance.organisation_id)}', folder, filename)

    def __eq__(self, other):
        return isinstance(other, YardPath) and self.path == other.path

    def __hash__(self):
        return hash(self.path)


def split_yard_path(name):
    """(yard id, the rest) of ``org/<id>/<the rest>``; (None, name) for a
    file with no yard folder (a file from before step 3, a person's photo)."""
    match = _YARD_FILE.fullmatch(name)
    if match is None:
        return None, name
    return int(match.group(1)), match.group(2)
