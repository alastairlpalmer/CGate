"""Make the EquiTab logo and icon files (docs/EQUITAB_BRAND.md).

The approved logo (18 December 2026) is 2 bars, Sage over Teal, with a
soft corner at the top left of the top bar and the bottom right of the
bottom bar, and the word EQUITAB beside or under them. The shapes here are
measured from the approved artwork, in its own units: the mark is 226 x
143, the capitals of the word are 142 high.

Run from horse_management/ (needs fontTools and brotli: pip install
fonttools brotli):

    python tools/equitab_brand/build_brand.py
    node tools/equitab_brand/render_png.js

The first command writes the SVG files, the second the PNG files from
them. The word is drawn from static/fonts/Montserrat-Variable.woff2 at
weight 600, with a round E drawn here, and turned into outlines: the files
need no font.
"""
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / 'static' / 'brand' / 'equitab'
ICONS = ROOT / 'static' / 'icons'
FONT = ROOT / 'static' / 'fonts' / 'Montserrat-Variable.woff2'

TEAL = '#1C4A4A'
DEEP_TEAL = '#123535'
SAGE = '#88B4A5'
WHITE = '#FFFFFF'

# --- the mark --------------------------------------------------------------
# Each bar is B = 57 high; the gap is 29 (half a bar); the mark is 226 wide.
# Paths use absolute M, L, C and Z only (racing/qr_brand.py reads them).
W, B, GAP = 226, 57, 29
MARK_W, MARK_H = W, 2 * B + GAP  # 226 x 143
K = 0.5523  # a quarter circle as one cubic curve


def _top_bar():
    r = B / 2
    k, kb = r * K, B * K
    return (f'M{B} 0L{W - r} 0C{W - r + k:.2f} 0 {W} {r - k:.2f} {W} {r}'
            f'C{W} {r + k:.2f} {W - r + k:.2f} {B} {W - r} {B}L0 {B}'
            f'C0 {B - kb:.2f} {B - kb:.2f} 0 {B} 0Z')


def _bottom_bar():
    r, y = B / 2, B + GAP
    k, kb = r * K, B * K
    return (f'M{r} {y}L{W} {y}C{W} {y + kb:.2f} {W - B + kb:.2f} {y + B} {W - B} {y + B}'
            f'L{r} {y + B}C{r - k:.2f} {y + B} 0 {y + B - r + k:.2f} 0 {y + r}'
            f'C0 {y + r - k:.2f} {r - k:.2f} {y} {r} {y}Z')


TOP, BOTTOM = _top_bar(), _bottom_bar()


def mark(top, bottom):
    return f'<path d="{TOP}" fill="{top}"/><path d="{BOTTOM}" fill="{bottom}"/>'


# --- the word ----------------------------------------------------------------
CAP = 142
WORD_W = 947
TAIL = 28  # the Q's tail goes this far below the line
# Each letter's middle, from the left of the word, as in the artwork.
CENTRES = {'E': 50.5, 'Q': 202, 'U': 371.5, 'I': 488.5, 'T': 589.5, 'A': 725, 'B': 887}
E_W = 101


def _word():
    font = instantiateVariableFont(TTFont(FONT), {'wght': 600})
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    s = CAP / font['OS/2'].sCapHeight
    bp = BoundsPen(glyphs)
    glyphs[cmap[ord('I')]].draw(bp)
    stem = (bp.bounds[2] - bp.bounds[0]) * s

    def round_e(x):
        # The E of the artwork: its corners on the left are round.
        o = 0.30 * CAP
        i, mid, arm = o - stem, CAP / 2, E_W * 0.88
        return (f'M{x + E_W:.2f} 0H{x + o:.2f}A{o:.2f} {o:.2f} 0 0 0 {x:.2f} {o:.2f}V{CAP - o:.2f}'
                f'A{o:.2f} {o:.2f} 0 0 0 {x + o:.2f} {CAP}H{x + E_W:.2f}V{CAP - stem:.2f}H{x + o:.2f}'
                f'A{i:.2f} {i:.2f} 0 0 1 {x + stem:.2f} {CAP - o:.2f}V{mid + stem / 2:.2f}H{x + arm:.2f}'
                f'V{mid - stem / 2:.2f}H{x + stem:.2f}V{o:.2f}A{i:.2f} {i:.2f} 0 0 1 {x + o:.2f} {stem:.2f}'
                f'H{x + E_W:.2f}Z')

    d = ''
    for ch in 'EQUITAB':
        if ch == 'E':
            d += round_e(CENTRES['E'] - E_W / 2)
            continue
        g = glyphs[cmap[ord(ch)]]
        bp = BoundsPen(glyphs)
        g.draw(bp)
        x0, _, x1, _ = bp.bounds
        left = CENTRES[ch] - (x1 - x0) * s / 2
        pen = SVGPathPen(glyphs, ntos=lambda v: f'{v:.2f}'.rstrip('0').rstrip('.'))
        g.draw(TransformPen(pen, (s, 0, 0, -s, left - x0 * s, CAP)))
        d += pen.getCommands()
    return d


WORD = _word()


# --- files -------------------------------------------------------------------
def svg(w, h, body, title='EquiTab', style=''):
    st = f' style="{style}"' if style else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" width="{w:g}" '
            f'height="{h:g}" role="img"{st}><title>{title}</title>{body}</svg>\n')


GAP_H = 81  # mark to word, horizontal logo
GAP_S = 70  # mark to word, stacked logo
HOR_W, HOR_H = MARK_W + GAP_H + WORD_W, CAP + TAIL
ST_W, ST_H = WORD_W, MARK_H + GAP_S + CAP + TAIL


def horizontal(top, bottom, text):
    return svg(HOR_W, HOR_H, mark(top, bottom) +
               f'<path transform="translate({MARK_W + GAP_H} 0)" d="{WORD}" fill="{text}"/>')


def stacked(top, bottom, text):
    return svg(ST_W, ST_H,
               f'<g transform="translate({(WORD_W - MARK_W) / 2:g} 0)">{mark(top, bottom)}</g>'
               f'<path transform="translate(0 {MARK_H + GAP_S})" d="{WORD}" fill="{text}"/>')


def mark_file(top, bottom_default):
    # A symbol, so a page can use it with <svg><use href="...#mark"/></svg>:
    # the bottom bar takes the text colour (currentColor) and the top bar
    # --eq-top (Sage when not set).
    body = (f'<symbol id="mark" viewBox="0 0 {MARK_W} {MARK_H}">'
            f'<path id="mark-top" d="{TOP}" style="fill:var(--eq-top,{top})"/>'
            f'<path id="mark-bottom" d="{BOTTOM}" fill="currentColor"/></symbol>'
            f'<use href="#mark"/>')
    return svg(MARK_W, MARK_H, body, style=f'color:{bottom_default}')


def icon(size, radius, mark_w, ground=TEAL, title='EquiTab'):
    sc = mark_w / MARK_W
    rx = f' rx="{radius:g}"' if radius else ''
    return svg(size, size,
               f'<rect width="{size}" height="{size}"{rx} fill="{ground}"/>'
               f'<g transform="translate({(size - mark_w) / 2:g} {(size - MARK_H * sc) / 2:g}) scale({sc:g})">'
               f'{mark(SAGE, WHITE)}</g>', title=title)


FILES = {
    BRAND / 'equitab-logo-horizontal.svg': horizontal(SAGE, TEAL, TEAL),
    BRAND / 'equitab-logo-horizontal-reverse.svg': horizontal(SAGE, WHITE, WHITE),
    BRAND / 'equitab-logo.svg': stacked(SAGE, TEAL, TEAL),
    BRAND / 'equitab-logo-reverse.svg': stacked(SAGE, WHITE, WHITE),
    BRAND / 'equitab-mark.svg': mark_file(SAGE, TEAL),
    BRAND / 'equitab-mark-reverse.svg': svg(MARK_W, MARK_H, mark(SAGE, WHITE)),
    # The app icon: the mark on a Teal square with round corners.
    BRAND / 'equitab-app-icon.svg': icon(512, 113, 300),
    ICONS / 'favicon.svg': icon(512, 113, 300),
}

if __name__ == '__main__':
    for path, text in FILES.items():
        path.write_text(text)
        print(path.relative_to(ROOT))
