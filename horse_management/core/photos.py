"""One photo upload, made ready and checked.

Shared by the quick-add photo form (core.views.photos) and the injury
forms (health.injury_photos): each file is checked by itself, so one bad
file does not stop the others.
"""

from datetime import datetime, time
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils import timezone

from .images import normalise_photo, open_photo
from .models import validate_file_size

_image_extension_validator = FileExtensionValidator(
    allowed_extensions=['jpg', 'jpeg', 'png', 'webp', 'heic', 'heif'],
)


# The extensions of each type of photo that is stored. The first is the one
# a file gets when its name says another type.
_EXTENSIONS = {
    'JPEG': ('jpg', 'jpeg'), 'MPO': ('jpg', 'jpeg'), 'PNG': ('png',), 'WEBP': ('webp',),
    'HEIF': ('heic', 'heif'),
}


def _validate_decodes_as_image(upload):
    """The type of the photo, as Pillow names it.

    Rejects files that only look like images by extension.

    objects.create() skips field validation entirely, so the ImageField's
    Pillow check never ran on this path — a renamed non-image was stored
    as a broken asset.
    """
    from PIL import Image, UnidentifiedImageError
    try:
        upload.seek(0)
        with open_photo(upload) as img:
            found = img.format
            img.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        # DecompressionBombError: a tiny file that opens to a huge image
        # (it is not an OSError, and was a 500).
        raise ValidationError("File is not a valid image, or is too large to open.")
    finally:
        upload.seek(0)
    if found not in _EXTENSIONS:
        raise ValidationError("Use a JPEG, PNG, WebP or HEIC photo.")
    return found


def check_upload(upload):
    """Make one upload ready (HEIC to JPEG, a smaller size) and check it.

    Returns ``(file, reason)``. ``reason`` is empty for a file to save,
    and says why for a file to skip. ``file`` is the file after the
    change, so its name is the name to show. The extension of a file to save
    is the type that its content has: phones and chat apps often send a
    JPEG that is called .png.
    """
    try:
        upload = normalise_photo(upload)
        _image_extension_validator(upload)
        validate_file_size(upload)
        found = _validate_decodes_as_image(upload)
    except ValidationError as e:
        return upload, '; '.join(e.messages)
    name = Path(upload.name)
    if name.suffix.lower().lstrip('.') not in _EXTENSIONS[found]:
        upload.name = f'{name.stem}.{_EXTENSIONS[found][0]}'
    return upload, ''


def photo_time(day=None):
    """The time to record for a photo taken on ``day``: now for today (or
    no date), and midday for an earlier date."""
    now = timezone.now()
    if day is None or day >= timezone.localdate():
        return now
    return timezone.make_aware(datetime.combine(day, time(12, 0)))
