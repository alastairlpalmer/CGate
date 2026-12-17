"""{% srcset %}: let a browser download a picture at the size it shows.

tools/make_image_sizes.py puts smaller copies of a picture next to it,
named "<name>-<width>w.<ext>". This tag lists the picture and its copies
as a srcset, with the width each one is, and the "sizes" given (the width
the picture shows at, in CSS). A browser then takes the smallest that is
sharp at its pixel ratio: a high-density screen still gets the original.

    <img src="{% static 'marketing/tiles/horses.webp' %}"{% srcset 'marketing/tiles/horses.webp' '340px' %} ...>

For a picture with object-fit: cover, give its box in CSS pixels in place
of sizes: cover='336x362'. The tag works out the width the picture fills
in that box from its own shape, so the copy chosen is never too small.
For a box whose width changes with the screen, give sizes for the box's
width and its shape: box='4:3'. A picture wider than the box fills more
than that width, and the tag makes each width in sizes bigger to match.

The path can also be the address that {% static %} gave. A picture with
no copies gives nothing, so the <img> works as before. bust=True adds the
deploy's ?v= to each address, as {% static_v %} does. preload=True gives
imagesrcset and imagesizes, for <link rel="preload" as="image">.
"""

import functools
import re
from pathlib import Path

from django import template
from django.conf import settings
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils.html import format_html

from core.templatetags.cache_bust import static_v

register = template.Library()


def _path(path_or_url):
    """A static path from a path, or from the address {% static %} gave."""
    path = path_or_url.split('?', 1)[0]
    prefix = settings.STATIC_URL
    return path[len(prefix):] if path.startswith(prefix) else path


@functools.lru_cache(maxsize=256)
def candidates(path):
    """([(static path, width)], aspect) for the picture and its copies,
    smallest first, and the picture's width over its height; ([], 0) when
    the picture has no copies or is not found. Read once for each path."""
    from PIL import Image

    found = finders.find(path)
    if not found:
        return [], 0
    file = Path(found)
    copies = []
    for copy in file.parent.glob(f'{file.stem}-*w{file.suffix}'):
        width = copy.stem[len(file.stem) + 1:-1]
        if width.isdigit():
            copies.append((str(Path(path).with_name(copy.name)), int(width)))
    if not copies:
        return [], 0
    with Image.open(file) as picture:
        width, height = picture.size
    return sorted(copies + [(path, width)], key=lambda item: item[1]), width / height


def cover_width(box, aspect):
    """The CSS width a picture fills in a box ("336x362") with cover."""
    box_width, box_height = (int(part) for part in box.lower().split('x'))
    return f'{max(box_width, round(box_height * aspect))}px'


def wider(sizes, box, aspect):
    """sizes with each width made bigger by how much wider than the box
    ("4:3") the picture is, with cover; sizes as it is when it is not."""
    box_width, box_height = (int(part) for part in box.split(':'))
    scale = aspect / (box_width / box_height)
    if scale <= 1:
        return sizes

    def scaled(part):
        # The width is after the media condition, which is in brackets.
        cut = part.rfind(')') + 1
        width = re.sub(r'(\d+(?:\.\d+)?)(px|vw)\b',
                       lambda m: f'{round(float(m.group(1)) * scale)}{m.group(2)}', part[cut:])
        return part[:cut] + width
    return ','.join(scaled(part) for part in sizes.split(','))


@register.simple_tag
def srcset(path_or_url, sizes='', cover='', box='', bust=False, preload=False):
    """ srcset="..." sizes="..." for an <img> or <source>, or ''."""
    found, aspect = candidates(_path(path_or_url))
    if not found or not (sizes or cover):
        return ''
    if cover:
        sizes = cover_width(cover, aspect)
    elif box:
        sizes = wider(sizes, box, aspect)
    url = static_v if bust else static
    listed = ', '.join(f'{url(path)} {width}w' for path, width in found)
    names = ('imagesrcset', 'imagesizes') if preload else ('srcset', 'sizes')
    return format_html(' {}="{}" {}="{}"', names[0], listed, names[1], sizes)
