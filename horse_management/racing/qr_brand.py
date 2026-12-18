"""The EquiTab QR code of a door tag (docs/DOOR_TAG_QR_PLAN.md, section 6).

Teal squares, with the EquiTab mark (a Sage bar over a Teal bar) on a
white square in the middle, and "Scan me" with the mark under the code. The code uses error
correction H: a phone reads it with up to 30 % of it covered, and the
mark covers less than 10 %.

The PDF (racing/door_tag_pdf.py) and the preview on screen
(racing/templatetags/racing_tags.py) both draw it from here, so they are
the same.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from django.conf import settings

TEAL = '#1C4A4A'   # the squares, the bottom bar and the words
SAGE = '#88B4A5'   # the top bar of the mark
HOLE = '#FFFFFF'   # the square in the middle

# The mark's drawing (static/brand/equitab/equitab-mark.svg): two paths,
# the top bar and the bottom bar.
MARK_FILE = Path(settings.BASE_DIR) / 'static' / 'brand' / 'equitab' / 'equitab-mark.svg'
MARK_WIDTH, MARK_HEIGHT = 226.0, 143.0
MARK_COLOURS = (SAGE, TEAL)

# The white square in the middle: this part of the code's width, and of
# its own width for its height.
HOLE_WIDTH = 0.30
HOLE_SHAPE = 0.62


def matrix(url):
    """The QR code for ``url``, error correction H: rows of True (a square)."""
    import qrcode

    code = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_H)
    code.add_data(url)
    code.make(fit=True)
    return code.get_matrix()


def _centred(n, size):
    # Same parity as n, so that the hole is in the exact middle.
    size = max(1, round(size))
    if size % 2 != n % 2:
        size += 1
    return size


def hole(n):
    """``(column, row, width, height)`` in squares of the white square in
    the middle of a code with ``n`` squares in each line."""
    width = _centred(n, n * HOLE_WIDTH)
    height = _centred(n, width * HOLE_SHAPE)
    return (n - width) // 2, (n - height) // 2, width, height


def squares(url):
    """``(n, squares, hole)``: the code's size, the (column, row) of each
    square outside the hole, and the hole."""
    rows = matrix(url)
    n = len(rows)
    c0, r0, w, h = hole(n)
    cells = [
        (c, r) for r, row in enumerate(rows) for c, on in enumerate(row)
        if on and not (c0 <= c < c0 + w and r0 <= r < r0 + h)
    ]
    return n, cells, (c0, r0, w, h)


def mark_box(hole_box):
    """``(x, y, width, height)``, in squares, of the mark in the hole: one
    square from the edge, in the mark's own shape."""
    c0, r0, w, h = hole_box
    room_w, room_h = w - 2, h - 2
    scale = min(room_w / MARK_WIDTH, room_h / MARK_HEIGHT)
    mw, mh = MARK_WIDTH * scale, MARK_HEIGHT * scale
    return c0 + (w - mw) / 2, r0 + (h - mh) / 2, mw, mh


@lru_cache(maxsize=1)
def mark_paths():
    """The ``d`` of each of the mark's paths, top bar first: absolute M, L,
    C and Z only."""
    text = MARK_FILE.read_text()
    return tuple(re.findall(r' d="([^"]+)"', text))


def _commands(d):
    out = []
    for letter, numbers in re.findall(r'([MLCZ])([^MLCZ]*)', d):
        out.append((letter, [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', numbers)]))
    return out


@lru_cache(maxsize=1)
def mark_commands():
    """All of the mark's paths as one ``[(letter, [numbers]), ...]``."""
    return [command for d in mark_paths() for command in _commands(d)]


def _mark_svg_paths():
    return ''.join(f'<path fill="{colour}" d="{d}"/>' for colour, d in zip(MARK_COLOURS, mark_paths()))


# --- on screen -------------------------------------------------------------

def svg(url):
    """The code as an SVG element. It holds only numbers and the mark."""
    n, cells, box = squares(url)
    c0, r0, w, h = box
    mx, my, mw, mh = mark_box(box)
    path = ''.join(f'M{c} {r}h1v1h-1z' for c, r in cells)
    return (
        f'<svg viewBox="0 0 {n} {n}" width="100%" height="100%" shape-rendering="crispEdges" '
        f'role="img" aria-label="QR code">'
        f'<path fill="{TEAL}" d="{path}"/>'
        f'<rect x="{c0}" y="{r0}" width="{w}" height="{h}" fill="{HOLE}"/>'
        f'<svg x="{mx:.3f}" y="{my:.3f}" width="{mw:.3f}" height="{mh:.3f}" '
        f'viewBox="0 0 {MARK_WIDTH:g} {MARK_HEIGHT:g}" shape-rendering="geometricPrecision">'
        f'{_mark_svg_paths()}</svg>'
        f'</svg>'
    )


def mark_svg():
    """The mark alone, for the "Scan me" line under the code."""
    return (
        f'<svg viewBox="0 0 {MARK_WIDTH:g} {MARK_HEIGHT:g}" height="100%" aria-hidden="true">'
        f'{_mark_svg_paths()}</svg>'
    )


# --- in the PDF ------------------------------------------------------------

def _colour(hex_value):
    from reportlab.lib.colors import HexColor

    return HexColor(hex_value)


def draw_mark(canvas, x, y, width, height):
    """The mark in the box with its bottom-left corner at (x, y). The PDF's
    y goes up and the SVG's goes down, so the drawing is turned over."""
    scale = min(width / MARK_WIDTH, height / MARK_HEIGHT)
    x += (width - MARK_WIDTH * scale) / 2
    top = y + (height + MARK_HEIGHT * scale) / 2

    def point(px, py):
        return x + px * scale, top - py * scale

    for colour, d in zip(MARK_COLOURS, mark_paths()):
        path = canvas.beginPath()
        for letter, numbers in _commands(d):
            if letter == 'M':
                path.moveTo(*point(*numbers[:2]))
            elif letter == 'L':
                for i in range(0, len(numbers), 2):
                    path.lineTo(*point(numbers[i], numbers[i + 1]))
            elif letter == 'C':
                for i in range(0, len(numbers), 6):
                    path.curveTo(*point(*numbers[i:i + 2]), *point(*numbers[i + 2:i + 4]),
                                 *point(*numbers[i + 4:i + 6]))
            else:
                path.close()
        canvas.setFillColor(_colour(colour))
        canvas.drawPath(path, stroke=0, fill=1, fillMode=0)


def draw(canvas, url, x, y, size):
    """The code with its bottom-left corner at (x, y), ``size`` on each side."""
    n, cells, box = squares(url)
    cell = size / n

    def at(c, r, w=1, h=1):
        return x + c * cell, y + size - (r + h) * cell, w * cell, h * cell

    canvas.setFillColor(_colour(TEAL))
    for c, r in cells:
        canvas.rect(*at(c, r), stroke=0, fill=1)
    c0, r0, w, h = box
    canvas.setFillColor(_colour(HOLE))
    canvas.rect(*at(c0, r0, w, h), stroke=0, fill=1)
    mx, my, mw, mh = mark_box(box)
    bx, by, bw, bh = at(mx, my, mw, mh)
    draw_mark(canvas, bx, by, bw, bh)


CAPTION = 'Scan me'


def draw_caption(canvas, font, x, y, width, size):
    """The mark and "Scan me", in the middle of ``width``, on the line ``y``.
    Smaller than ``size`` if they do not fit."""
    from reportlab.pdfbase.pdfmetrics import stringWidth

    gap = 0.35
    mark_w = MARK_WIDTH / MARK_HEIGHT * 0.95
    need = stringWidth(CAPTION, font, 1) + (mark_w + gap)
    size = min(size, width / need)
    total = need * size
    left = x + (width - total) / 2
    draw_mark(canvas, left, y - size * 0.08, mark_w * size, 0.95 * size)
    canvas.setFillColor(_colour(TEAL))
    canvas.setFont(font, size)
    canvas.drawString(left + (mark_w + gap) * size, y, CAPTION)
