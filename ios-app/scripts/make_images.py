"""Draw the app icon and the start picture of the iPhone app.

Both come from the icons of the web app, so the app looks the same as
the web app on the Home Screen:

- AppIcon: 1024 x 1024, the horseshoe on forest green, no transparency
  (App Store Connect refuses an icon with transparency).
- Splash: 2732 x 2732, the rounded icon in the middle of the page colour,
  as static/start/ does for the web app.

The source icons are 512 pixels with hard pixel edges (no smoothing). To
get smooth, sharp edges at a larger size, the script finds the edge of
each shape again: it enlarges each mask 8 times, blurs it a little (this
removes the pixel steps), cuts it at half, then makes it smaller. The
source has only two colours, so this is safe.

Run it again only when the icon of the web app changes:

    python ios-app/scripts/make_images.py      (from the top of the repo)

It needs Pillow (the Django app already uses it).
"""

from pathlib import Path

from PIL import Image, ImageFilter

REPO = Path(__file__).resolve().parents[2]
ICONS = REPO / 'horse_management' / 'static' / 'icons'
ASSETS = REPO / 'ios-app' / 'ios' / 'App' / 'App' / 'Assets.xcassets'

FOREST = (61, 90, 99)       # #3D5A63, the theme colour
SHOE = (250, 248, 243)      # the horseshoe
PAGE = (245, 242, 234)      # #F5F2EA, the page colour (manifest background_color)

# The icon's width as a part of the splash picture. The launch screen
# fills the screen with the square picture, so on a phone the icon is
# about a quarter of the screen width, as on static/start/.
SPLASH_SIZE = 2732
SPLASH_ICON = 324


def sharp(mask, size):
    """A grey mask, drawn again at ``size`` with sharp edges."""
    big = mask.resize((size * 8, size * 8), Image.BICUBIC)
    # About 2 source pixels: enough to round off the pixel steps,
    # small enough to keep the notches of the shoe sharp.
    big = big.filter(ImageFilter.GaussianBlur(radius=size * 8 / mask.size[0] * 2))
    big = big.point(lambda value: 255 if value >= 128 else 0)
    return big.resize((size, size), Image.LANCZOS)


def shoe_mask(icon):
    """Where the horseshoe is: 255 on the shoe, 0 on the green."""
    red = icon.convert('RGB').getchannel('R')
    low, high = FOREST[0], SHOE[0]
    return red.point(lambda value: max(0, min(255, round((value - low) * 255 / (high - low)))))


def paint(mask, size):
    """The horseshoe on forest green, ``size`` pixels, no transparency."""
    green = Image.new('RGB', (size, size), FOREST)
    shoe = Image.new('RGB', (size, size), SHOE)
    return Image.composite(shoe, green, sharp(mask, size))


def app_icon():
    full = Image.open(ICONS / 'icon-maskable-512.png')
    return paint(shoe_mask(full), 1024)


def splash():
    rounded = Image.open(ICONS / 'icon-512.png').convert('RGBA')
    # Put the rounded icon on green first, so the shoe mask sees no transparency.
    flat = Image.new('RGB', rounded.size, FOREST)
    flat.paste(rounded, mask=rounded.getchannel('A'))
    icon = paint(shoe_mask(flat), SPLASH_ICON)
    corners = sharp(rounded.getchannel('A'), SPLASH_ICON)
    picture = Image.new('RGB', (SPLASH_SIZE, SPLASH_SIZE), PAGE)
    offset = (SPLASH_SIZE - SPLASH_ICON) // 2
    picture.paste(icon, (offset, offset), corners)
    return picture


def save(picture, path, colours=None):
    if colours:
        picture = picture.quantize(colors=colours, method=Image.Quantize.MEDIANCUT)
    picture.save(path, optimize=True)
    print(f'{path.relative_to(REPO)}  {picture.size[0]}x{picture.size[1]}  {path.stat().st_size // 1024} KB')


def main():
    save(app_icon(), ASSETS / 'AppIcon.appiconset' / 'AppIcon-512@2x.png')
    picture = splash()
    for name in ('splash-2732x2732.png', 'splash-2732x2732-1.png', 'splash-2732x2732-2.png'):
        save(picture, ASSETS / 'Splash.imageset' / name, colours=64)
    # Nothing in the icon may be transparent.
    icon = Image.open(ASSETS / 'AppIcon.appiconset' / 'AppIcon-512@2x.png')
    assert icon.mode == 'RGB', icon.mode


if __name__ == '__main__':
    main()
