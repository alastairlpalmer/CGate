"""Draw the app icon and the start picture of the iPhone app.

Both come from the EquiTab brand files (docs/EQUITAB_BRAND.md), so the
app looks the same as the web app on the Home Screen:

- AppIcon: 1024 x 1024, the two-bar mark (Sage over white) on Teal, with
  no transparency (App Store Connect refuses an icon with transparency).
  iOS rounds the corners itself.
- Splash: 2732 x 2732, the rounded app icon in the middle of the page
  colour (Paper), as static/start/ does for the web app.

The source pictures are made by horse_management/tools/equitab_brand
(render_png.js). Run that first when the logo changes, then this:

    python ios-app/scripts/make_images.py      (from the top of the repo)

It needs Pillow (the Django app already uses it).
"""

from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
BRAND = REPO / 'horse_management' / 'static' / 'brand' / 'equitab'
ASSETS = REPO / 'ios-app' / 'ios' / 'App' / 'App' / 'Assets.xcassets'

TEAL = (28, 74, 74)         # #1C4A4A
PAGE = (247, 247, 247)      # #F7F7F7, Paper (manifest background_color)

# The icon's width as a part of the splash picture. The launch screen
# fills the screen with the square picture, so on a phone the icon is
# about a quarter of the screen width, as on static/start/.
SPLASH_SIZE = 2732
SPLASH_ICON = 324


def app_icon():
    full = Image.open(BRAND / 'equitab-app-icon-ios-1024.png').convert('RGBA')
    flat = Image.new('RGB', full.size, TEAL)
    flat.paste(full, mask=full.getchannel('A'))
    return flat


def splash():
    rounded = Image.open(BRAND / 'equitab-app-icon-512.png').convert('RGBA')
    icon = rounded.resize((SPLASH_ICON, SPLASH_ICON), Image.LANCZOS)
    picture = Image.new('RGB', (SPLASH_SIZE, SPLASH_SIZE), PAGE)
    offset = (SPLASH_SIZE - SPLASH_ICON) // 2
    picture.paste(icon, (offset, offset), icon.getchannel('A'))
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
