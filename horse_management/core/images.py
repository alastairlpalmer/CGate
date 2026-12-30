"""Image upload normalisation helpers.

iPhones (and some Androids) upload photos as HEIC/HEIF by default. With
pillow-heif registered (see core.apps.CoreConfig.ready) Django can validate
them, but most browsers still can't *display* HEIC, so uploads are converted
to JPEG before they're saved. Other formats pass through untouched.
"""

import io
import logging
from pathlib import Path

from django.core.files.uploadedfile import InMemoryUploadedFile, UploadedFile

logger = logging.getLogger(__name__)

_HEIF_FORMATS = {'HEIF', 'HEIC', 'AVIF'}

# Converted photos are capped at this size (longest edge, px) so the JPEG
# stays comfortably under the app's 5MB upload validator — a full-resolution
# phone photo re-encoded as JPEG can exceed the original HEIC's size.
_MAX_DIMENSION = 2560

# Above this many pixels an upload is always downscaled, whatever the
# caller asked for. The size validator caps bytes, not pixels: a 5MB PNG
# can be 12000x12000, and decoding it (here, then again for the thumbnail)
# needs ~430MB — enough to OOM-kill a worker rather than raise. 50MP is
# above any current phone camera's full-resolution output.
_MAX_PIXELS = 50_000_000


# The only file types that Pillow opens for an uploaded photo. Pillow knows
# about 40 types; without this list the content of the file selects the
# reader, whatever the file name says. A phone's JPEG with more than one
# picture in it opens as MPO, from the JPEG reader.
PHOTO_FORMATS = ('JPEG', 'PNG', 'WEBP', 'HEIF', 'AVIF')
_JPEG_FORMATS = {'JPEG', 'MPO'}


def open_photo(file):
    """``Image.open`` for an uploaded photo: the types of PHOTO_FORMATS only.

    Any other type raises ``UnidentifiedImageError``, as a file that is not
    an image does.
    """
    from PIL import Image

    Image.init()  # the readers register themselves here, one time
    return Image.open(file, formats=[f for f in PHOTO_FORMATS if f in Image.OPEN])


def _normalise_upload(upload, downscale_oversized):
    """Re-encode ``upload`` to JPEG when it needs it, else return it as-is.

    HEIC/HEIF/AVIF always converts (browsers can't display it). When
    ``downscale_oversized`` is set, any raster image whose longest edge
    exceeds ``_MAX_DIMENSION`` is also downscaled and re-encoded, so a
    full-resolution phone JPEG can't bounce off the 5MB size validator.

    Only acts on freshly uploaded files. Anything else a form's
    ``clean_<field>`` may hand us — ``None`` (no file), ``False`` (the
    "clear" checkbox) or the model's existing ``FieldFile`` when the photo
    wasn't changed — passes straight through without touching storage, so a
    stale database path whose file no longer exists can't break the save.

    Conversion failures fall back to the original upload rather than
    raising: the caller's own checks then refuse it. One check is here,
    because it must come before the photo is decoded: a photo with more
    than ``_MAX_PIXELS`` raises ``ValidationError``. A JPEG is the
    exception, because it can be decoded at a smaller size.
    """
    from PIL import ImageOps

    from .uploads import check_pixels

    if not isinstance(upload, UploadedFile):
        return upload

    try:
        upload.seek(0)
        image = open_photo(upload)
    except Exception:
        logger.warning('Photo not opened: %r is not a photo of a known type.', upload.name)
        upload.seek(0)
        return upload
    is_jpeg = image.format in _JPEG_FORMATS
    if not is_jpeg:
        check_pixels(*image.size)

    try:
        needs_convert = (image.format or '').upper() in _HEIF_FORMATS
        # A phone photo can hold where it was taken (EXIF GPS). Re-encoding
        # drops all EXIF, after the rotation is applied (pre-launch review:
        # photos of horses at an owner's home kept the address).
        try:
            has_gps = bool(image.getexif().get(0x8825))
        except Exception:
            has_gps = False
        needs_convert = needs_convert or has_gps
        width, height = image.size
        needs_downscale = (
            (downscale_oversized and max(image.size) > _MAX_DIMENSION)
            or width * height > _MAX_PIXELS
        )
        if not needs_convert and not needs_downscale:
            upload.seek(0)
            return upload

        # JPEG can decode straight to a reduced size (DCT scaling), which
        # keeps the peak memory of a huge upload far below a full decode.
        if needs_downscale and is_jpeg:
            image.draft('RGB', (_MAX_DIMENSION, _MAX_DIMENSION))
        # Apply the EXIF rotation before it is lost in conversion, then
        # flatten to RGB (JPEG has no alpha channel).
        image = ImageOps.exif_transpose(image)
        if image.mode not in ('RGB', 'L'):
            image = image.convert('RGB')
        image.thumbnail((_MAX_DIMENSION, _MAX_DIMENSION))

        buffer = io.BytesIO()
        image.save(buffer, format='JPEG', quality=90)
    except Exception:
        logger.exception("Photo normalisation failed for upload %r", upload.name)
        upload.seek(0)
        return upload

    buffer.seek(0)
    return InMemoryUploadedFile(
        file=buffer,
        field_name=getattr(upload, 'field_name', None),
        name=Path(upload.name).stem + '.jpg',
        content_type='image/jpeg',
        size=buffer.getbuffer().nbytes,
        charset=None,
    )


def heic_to_jpeg(upload):
    """Return ``upload`` converted to JPEG if it is HEIC/HEIF, else unchanged.

    See ``_normalise_upload`` for the pass-through and failure semantics.
    """
    return _normalise_upload(upload, downscale_oversized=False)


def normalise_photo(upload):
    """Return ``upload`` converted to JPEG if it is HEIC/HEIF or oversized.

    Superset of ``heic_to_jpeg`` used by the quick-add photo flow, where
    downscaling must happen *before* size validation runs.
    """
    return _normalise_upload(upload, downscale_oversized=True)


# Avatar thumbnails are square cover-crops at this edge length — 320px covers
# the largest avatar (96px) at 3x retina density with margin.
THUMB_SIZE = 320

# The small copy of a photo in the photo log: the whole photo, so a list can
# show all of it. Photo-grid tiles are roughly half a phone viewport wide; a
# 640px long side gives them about 480px on the short side.
GRID_THUMB_MAX_SIDE = 640


# The whole photo, not cropped, for the horse page: 1280px is sharp at the
# largest size on a screen with two or three pixels to the dot.
DISPLAY_MAX_SIDE = 1280

# How far a person can zoom the small picture (a percentage).
FRAME_MIN_ZOOM = 100
FRAME_MAX_ZOOM = 400


def frame_box(width, height, x=50, y=50, zoom=100):
    """The square to cut from a ``width`` by ``height`` photo.

    ``x`` and ``y`` are the centre of the square, as a percentage of the
    photo. ``zoom`` 100 is the largest square that fits. The square stays
    inside the photo. static/js/photo_frame.js has the same sum, so the
    person sees the square that is saved.
    """
    side = min(width, height) * 100 / min(max(zoom, FRAME_MIN_ZOOM), FRAME_MAX_ZOOM)
    left = min(max(width * x / 100 - side / 2, 0), width - side)
    top = min(max(height * y / 100 - side / 2, 0), height - side)
    return left, top, left + side, top + side


def make_whole_photo(photo_file, max_side=DISPLAY_MAX_SIDE):
    """A smaller JPEG of the whole photo, upright and not cropped.

    Returns ``(ContentFile, width, height)``, or ``None`` when the source
    cannot be read, as make_avatar_thumbnail does.
    """
    from django.core.files.base import ContentFile
    from PIL import Image, ImageOps

    try:
        photo_file.open('rb')
        image = open_photo(photo_file)
        if image.format in _JPEG_FORMATS:
            # Decode at a reduced size: less memory for a large photo.
            image.draft('RGB', (max_side, max_side))
        image = ImageOps.exif_transpose(image)
        if image.mode not in ('RGB', 'L'):
            image = image.convert('RGB')
        image.thumbnail((max_side, max_side), Image.LANCZOS)
        buffer = io.BytesIO()
        image.save(buffer, format='JPEG', quality=82)
        return ContentFile(buffer.getvalue()), image.width, image.height
    except Exception:
        logger.exception("Photo rendition failed for %r", getattr(photo_file, 'name', photo_file))
        return None
    finally:
        try:
            photo_file.seek(0)
        except Exception:
            pass


def make_avatar_thumbnail(photo_file, size=THUMB_SIZE, frame=(50, 50, 100)):
    """Build a square JPEG thumbnail from a model ImageField file.

    ``frame`` is the part of the photo to show: see ``frame_box``. Returns a ``ContentFile`` ready to assign to an ImageField, or ``None``
    when the source can't be read (missing file, corrupt image) — callers
    treat that as "no thumbnail" rather than an error, so a bad photo never
    blocks saving the record.
    """
    from django.core.files.base import ContentFile
    from PIL import Image, ImageOps

    try:
        photo_file.open('rb')
        image = open_photo(photo_file)
        image = ImageOps.exif_transpose(image)
        if image.mode not in ('RGB', 'L'):
            image = image.convert('RGB')
        # Crop to the square of the frame, then resize down.
        image = image.resize((size, size), Image.LANCZOS, box=frame_box(*image.size, *frame))
        buffer = io.BytesIO()
        image.save(buffer, format='JPEG', quality=80)
        return ContentFile(buffer.getvalue())
    except Exception:
        logger.exception("Thumbnail generation failed for %r", getattr(photo_file, 'name', photo_file))
        return None
    finally:
        # Rewind rather than close: for a fresh upload this same file object
        # is about to be written to storage by the photo field's save.
        try:
            photo_file.seek(0)
        except Exception:
            pass


# An owner's picture (docs/OWNER_PICTURES.md): the edge of the square, px.
OWNER_PICTURE_SIZE = 320
# A picture with sides nearer than this ratio is a photo: it fills the circle.
_SQUARE_ENOUGH = 1.25
# A logo of another shape fits inside the circle: its diagonal is this part
# of the circle's width, so its corners are not cut off.
_LOGO_DIAGONAL = 0.86


def make_owner_picture(upload, size=OWNER_PICTURE_SIZE):
    """A square JPEG for an owner's round picture, from an upload.

    A photo (sides near the same length) is cropped to fill the square. A
    logo of another shape (a wide name) is made smaller to fit inside the
    circle, on white, so no part of it is cut off. A see-through part
    becomes white, not black. The JPEG has no EXIF (no place, no camera).

    Returns a ``ContentFile``, or ``None`` when the upload cannot be read.
    """
    import math

    from django.core.files.base import ContentFile
    from PIL import Image, ImageOps

    try:
        upload.seek(0)
        image = open_photo(upload)
        if image.size[0] * image.size[1] > _MAX_PIXELS:
            # Too many pixels to decode safely (see _MAX_PIXELS).
            return None
        if image.format in _JPEG_FORMATS:
            # Decode at a reduced size: the result is small.
            image.draft('RGB', (2 * size, 2 * size))
        image = ImageOps.exif_transpose(image)
        if image.mode in ('RGBA', 'LA', 'P', 'PA'):
            image = image.convert('RGBA')
            white = Image.new('RGBA', image.size, (255, 255, 255, 255))
            image = Image.alpha_composite(white, image)
        image = image.convert('RGB')
        width, height = image.size
        if max(width, height) / max(min(width, height), 1) <= _SQUARE_ENOUGH:
            image = ImageOps.fit(image, (size, size), Image.LANCZOS)
        else:
            scale = _LOGO_DIAGONAL * size / math.hypot(width, height)
            inner = (max(1, round(width * scale)), max(1, round(height * scale)))
            square = Image.new('RGB', (size, size), (255, 255, 255))
            square.paste(image.resize(inner, Image.LANCZOS),
                         ((size - inner[0]) // 2, (size - inner[1]) // 2))
            image = square
        buffer = io.BytesIO()
        image.save(buffer, format='JPEG', quality=85)
        return ContentFile(buffer.getvalue())
    except Exception:
        logger.exception("Owner picture failed for %r", getattr(upload, 'name', upload))
        return None
    finally:
        try:
            upload.seek(0)
        except Exception:
            pass
