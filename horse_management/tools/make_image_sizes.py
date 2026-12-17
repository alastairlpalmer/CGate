"""Make smaller copies of the big pictures on the public pages, so a
screen gets a picture that is the size it shows (marketing/templatetags/
marketing_images.py, the {% srcset %} tag).

For each picture in PICTURES, two copies: at 3/4 and at 1/2 of its width,
named "<name>-<width>w.<ext>" next to it (tiles/horses.webp gives
tiles/horses-660w.webp and tiles/horses-440w.webp). The original stays:
a high-density screen still gets it, so nothing looks less sharp there.
A browser picks the smallest copy that is sharp at its pixel ratio.

Run it again when a picture in the list changes, or after you add one:

    python tools/make_image_sizes.py        (from horse_management/)

It needs Pillow, which the app already uses. It writes over old copies and
deletes nothing: remove the copies by hand when a picture leaves the list.
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / 'static'

# Pictures (under static/) that show smaller than they are on most screens.
# Globs are fine. A copy ("-<width>w") never matches, so it is not copied again.
PICTURES = [
    'marketing/tiles/*.webp',            # the tiles' pictures (_tile.html)
    'marketing/see_it/still-*.webp',     # a demo's first screen, in its tile
    'marketing/videos/*.jpg',            # a film's poster, in its tile
    'marketing/l2h/horse.webp',          # Location to Horse View (phones)
    'marketing/l2h/horse-tall.webp',
    'marketing/yard/yard-still.webp',    # the 3D hero's still (big screens)
    'marketing/about/*.webp',            # the About page's three photos
]
PARTS = (3 / 4, 1 / 2)
# The same quality as the originals' (tools/yard_hero/README.md: WebP 80),
# a little higher for JPEG.
WEBP = {'quality': 82, 'method': 6}
JPEG = {'quality': 85, 'optimize': True, 'progressive': True}


def is_copy(path):
    """True for a copy this script made: the name ends in -<digits>w."""
    tail = path.stem.rsplit('-', 1)[-1]
    return tail[:-1].isdigit() and tail.endswith('w')


def pictures():
    for pattern in PICTURES:
        for path in sorted(STATIC.glob(pattern)):
            if not is_copy(path):
                yield path


def main():
    for path in pictures():
        with Image.open(path) as picture:
            picture.load()
            width, height = picture.size
            for part in PARTS:
                size = (round(width * part), round(height * part))
                small = picture.resize(size, Image.Resampling.LANCZOS)
                out = path.with_name(f'{path.stem}-{size[0]}w{path.suffix}')
                if path.suffix == '.webp':
                    small.save(out, 'WEBP', **WEBP)
                else:
                    small.convert('RGB').save(out, 'JPEG', **JPEG)
                print(f'{out.relative_to(STATIC)}  {size[0]} x {size[1]}  {out.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
