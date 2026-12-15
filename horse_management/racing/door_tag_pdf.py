"""The door tag PDF: one tag on each page, or many tags on A4 with cut lines.

docs/DOOR_TAGS_PLAN.md, sections 2 and 5. ReportLab and DejaVu Sans, as
the invoice PDF (invoicing/pdf.py). Every measure on a tag is a part of
its height, so one layout works at each size.

No Django here: ``racing/door_tags.py`` reads the record and gives a
``TagContent``.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .silks import Silks, draw_on_canvas

# The invoice PDF's fonts (invoicing/fonts/README.md): they have Polish,
# Czech, Greek and Cyrillic letters, which Helvetica has not.
FONT_DIR = Path(__file__).resolve().parent.parent / 'invoicing' / 'fonts'
FONT, BOLD = 'DejaVuSans', 'DejaVuSans-Bold'
REPLACEMENT = '?'

# Width x height in mm, landscape.
SIZES = {
    'C7': ('C7, 114 x 81 mm', 114, 81),
    'A6': ('A6, 148 x 105 mm', 148, 105),
    'C6': ('C6, 162 x 114 mm', 162, 114),
    'DL': ('DL, 220 x 110 mm', 220, 110),
    'A5': ('A5, 210 x 148 mm', 210, 148),
}
DEFAULT_SIZE = 'C6'
SHEETS = {
    'tag': 'One tag on each page',
    'a4': 'On A4, with cut lines',
}
DEFAULT_SHEET = 'tag'

INK = '#1F2933'
MUTED = '#5F6B76'
RULE = '#C9CFD4'
# The header of a tag with no colours: the app's own dark blue-green.
PLAIN_HEADER = '#1E4A4C'
# A QR code needs this much height to scan from a phone (step 3).
QR_MIN_HEIGHT_MM = 100


@dataclass
class TagContent:
    """The text of one tag. An empty line is left out."""

    name: str
    box: str = ''
    breeding: str = ''
    dam_line: str = ''
    born: str = ''
    owners: str = ''
    notes: str = ''
    silks: Silks | None = None
    colours_words: str = ''
    qr_url: str = ''


@lru_cache(maxsize=1)
def _glyphs():
    """Register DejaVu Sans once; return the characters it can draw."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    regular = TTFont(FONT, str(FONT_DIR / 'DejaVuSans.ttf'))
    pdfmetrics.registerFont(regular)
    pdfmetrics.registerFont(TTFont(BOLD, str(FONT_DIR / 'DejaVuSans-Bold.ttf')))
    return frozenset(regular.face.charToGlyph)


def drawable(text):
    """Characters the font cannot draw become '?', not an empty box."""
    glyphs = _glyphs()
    return ''.join(ch if ord(ch) in glyphs or ch in '\n\r\t' else REPLACEMENT for ch in (text or ''))


def _hex(value):
    from reportlab.lib.colors import HexColor
    return HexColor(value)


def _luminance(hex_colour):
    h = hex_colour.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def linear(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)


def text_colour_on(hex_colour):
    """Black or white: the one that reads better on ``hex_colour``."""
    return '#111111' if _luminance(hex_colour) > 0.35 else '#FFFFFF'


def _width(text, font, size):
    from reportlab.pdfbase import pdfmetrics
    return pdfmetrics.stringWidth(text, font, size)


def _fit(text, font, size, width, smallest):
    while size > smallest and _width(text, font, size) > width:
        size -= 0.25
    return size


def _lines(text, font, size, width, most):
    """``text`` wrapped to ``width``, at most ``most`` lines; the last ends
    with '…' when text is cut."""
    from reportlab.lib.utils import simpleSplit

    out = []
    for para in (text or '').splitlines() or ['']:
        out += simpleSplit(para, font, size, width) or ['']
    if len(out) > most:
        out = out[:most]
        last = out[-1]
        while last and _width(last + '…', font, size) > width:
            last = last[:-1]
        out[-1] = last.rstrip() + '…'
    return out


def qr_matrix(url):
    """The QR code for ``url``: rows of True (black) and False (white)."""
    import qrcode

    qr = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    return qr.get_matrix()


def _qr(canvas, url, x, y, size):
    matrix = qr_matrix(url)
    cell = size / len(matrix)
    canvas.setFillColor(_hex(INK))
    for r, row in enumerate(matrix):
        for c, on in enumerate(row):
            if on:
                canvas.rect(x + c * cell, y + size - (r + 1) * cell, cell, cell, stroke=0, fill=1)


# Measures on a tag, as parts of its height (1 = 1 %).
HEAD, STRIP, MARGIN, NOTES = 18, 3, 5, 25
LABEL, BOX, NAME, NAME_SMALLEST = 3.3, 6.2, 11, 5
VALUE, VALUE_SMALLEST, SUB, NOTE, WORDS = 5.4, 3.6, 3.9, 4.6, 3.2
# The drawing of the silks and its words take this part of the width.
SILKS_COLUMN = 0.30


@dataclass
class Row:
    """One fact in the middle of the tag: 'BREEDING' and its lines."""

    title: str
    bold: bool
    size: float      # a part of the tag's height
    lines: list
    sub: str = ''


@dataclass
class TagLayout:
    """Where the words of one tag go, and in what size.

    The PDF draws from it, and the preview on screen shows it
    (racing/_door_tag_preview.html), so the two have the same lines.
    Each size is a part of the tag's height (1 = 1 %): ``cqh`` on screen.
    """

    head: str        # the colour of the header
    ink_on_head: str
    strip: list      # the other colours of the silks, under the header
    white_edge: bool  # a line under the strip, so white shows on white paper
    name: str
    name_size: float
    box: str
    rows: list
    words: list      # the colours in words, in lines
    silks_size: float
    notes: list
    qr: bool


def layout(tag: TagContent, w, h) -> TagLayout:
    """Fit ``tag`` on a tag ``w`` x ``h`` points.

    Long text in the middle gets smaller, down to VALUE_SMALLEST, until all
    of it fits. Then text that is still too long is cut with '…'.
    """
    from reportlab.lib.units import mm

    _glyphs()
    u = h / 100
    m = MARGIN * u
    silks = tag.silks
    head = silks.hex(silks.body) if silks else PLAIN_HEADER
    others = [k for k in silks.colour_set() if k != silks.body] if silks else []

    box = drawable(tag.box).strip().upper()
    box_w = _width(box, BOLD, BOX * u) + 3 * u if box else 0
    name = drawable(tag.name).strip().upper()
    name_w = w - 2 * m - box_w
    name_size = _fit(name, BOLD, NAME * u, name_w, NAME_SMALLEST * u)

    qr = bool(tag.qr_url) and h >= QR_MIN_HEIGHT_MM * mm
    notes = drawable(tag.notes).strip()
    notes = _lines(notes, FONT, NOTE * u, w - 2 * m - _qr_width(u) * qr, 3) if notes else []

    mid_h = (h - HEAD * u - (STRIP * u if silks else 0) - 3.5 * u) - (NOTES * u + 4.5 * u)
    words, silks_w, tw = [], 0, w - 2 * m
    if silks:
        col_w = SILKS_COLUMN * w
        words = _lines(drawable(tag.colours_words or silks.description()), FONT, WORDS * u, col_w, 4)
        silks_w = max(10 * u, min(col_w, mid_h - len(words) * WORDS * u * 1.2 - u))
        tw = w - 2 * m - col_w - 4 * u

    def fit_rows(v_size):
        """The rows at ``v_size``, and the height they take."""
        out, total = [], 0
        for title, text, sub, most in (('BREEDING', tag.breeding, tag.dam_line, 2),
                                       ('BORN', tag.born, '', 1),
                                       ('OWNERS', tag.owners, '', 2)):
            text, sub = drawable(text).strip(), drawable(sub).strip()
            if not text and not sub:
                continue
            bold, size = title == 'BREEDING', v_size
            if bold:
                # A little smaller to keep sire and dam on one line, if that is enough.
                fitted = _fit(text, BOLD, v_size, tw, v_size * 0.84)
                if _width(text, BOLD, fitted) <= tw:
                    size = fitted
            lines = _lines(text, BOLD if bold else FONT, size, tw, most) if text else []
            out.append(Row(title, bold, size / u, lines,
                           _lines(sub, FONT, SUB * u, tw, 1)[0] if sub else ''))
            total += LABEL * u * 1.25 + len(lines) * size * 1.18 + (SUB * u * 1.2 if sub else 0) + 2.2 * u
        return out, total

    value = VALUE * u
    rows, used = fit_rows(value)
    while value > VALUE_SMALLEST * u and used > mid_h:
        value -= 0.2 * u
        rows, used = fit_rows(value)

    return TagLayout(
        head=head,
        ink_on_head=text_colour_on(head),
        strip=[silks.hex(k) for k in others],
        white_edge=bool(silks) and ('white' in others or silks.body == 'white'),
        name=_lines(name, BOLD, name_size, name_w, 1)[0],
        name_size=name_size / u,
        box=box,
        rows=rows,
        words=words,
        silks_size=silks_w / u,
        notes=notes,
        qr=qr,
    )


def layout_for_size(tag: TagContent, size_key) -> TagLayout:
    from reportlab.lib.units import mm

    _, wmm, hmm = SIZES[size_key if size_key in SIZES else DEFAULT_SIZE]
    return layout(tag, wmm * mm, hmm * mm)


def _qr_width(u):
    """The QR code's side, and the gap beside it."""
    return (NOTES - 2 * MARGIN + 2) * u + 3 * u


def draw_tag(canvas, tag: TagContent, x0, y0, w, h):
    """Draw one tag with its bottom-left corner at (x0, y0)."""
    lay = layout(tag, w, h)
    u = h / 100
    m = MARGIN * u

    # 1. The header: the main colour of the silks, with the horse's name.
    head_h = HEAD * u
    canvas.setFillColor(_hex(lay.head))
    canvas.rect(x0, y0 + h - head_h, w, head_h, stroke=0, fill=1)

    # Under it, a strip with each of the other colours of the silks.
    strip_h = STRIP * u if tag.silks else 0
    strip_y = y0 + h - head_h - strip_h
    for i, colour in enumerate(lay.strip):
        canvas.setFillColor(_hex(colour))
        canvas.rect(x0 + w * i / len(lay.strip), strip_y, w / len(lay.strip) + 0.5, strip_h, stroke=0, fill=1)
    if lay.white_edge:
        canvas.setStrokeColor(_hex(RULE))
        canvas.setLineWidth(0.6)
        line_y = strip_y if lay.strip else y0 + h - head_h
        canvas.line(x0, line_y, x0 + w, line_y)

    ink_on_head = _hex(lay.ink_on_head)
    canvas.setFillColor(ink_on_head)
    if lay.box:
        size = BOX * u
        canvas.setFont(BOLD, size)
        canvas.drawRightString(x0 + w - m, y0 + h - head_h / 2 - size * 0.36, lay.box)
    size = lay.name_size * u
    canvas.setFont(BOLD, size)
    canvas.drawString(x0 + m, y0 + h - head_h / 2 - size * 0.36, lay.name)

    # 2. The notes box at the bottom. With no notes, ruled lines to write on.
    notes_h = NOTES * u
    top_of_notes = y0 + notes_h
    canvas.setStrokeColor(_hex(RULE))
    canvas.setLineWidth(0.6)
    canvas.line(x0 + m, top_of_notes, x0 + w - m, top_of_notes)

    if lay.qr:
        qr_size = notes_h - 2 * m + 2 * u
        _qr(canvas, tag.qr_url, x0 + w - m - qr_size, y0 + m - u, qr_size)

    label = LABEL * u
    canvas.setFillColor(_hex(MUTED))
    canvas.setFont(BOLD, label)
    canvas.drawString(x0 + m, top_of_notes - m * 0.75 - label * 0.6, 'NOTES')
    note_size = NOTE * u
    note_w = w - 2 * m - _qr_width(u) * lay.qr
    first_line_y = top_of_notes - m * 0.75 - label - 1.4 * u - note_size * 0.8
    if lay.notes:
        canvas.setFont(FONT, note_size)
        canvas.setFillColor(_hex(INK))
        for i, line in enumerate(lay.notes):
            canvas.drawString(x0 + m, first_line_y - i * note_size * 1.22, line)
    else:
        canvas.setStrokeColor(_hex(RULE))
        for i in range(2):
            ly = first_line_y - i * note_size * 1.6 - 0.6 * u
            canvas.line(x0 + m, ly, x0 + m + note_w, ly)

    # 3. The middle: the silks on the left, the facts on the right.
    mid_top = y0 + h - head_h - strip_h - 3.5 * u
    tx = x0 + m
    if tag.silks:
        col_w = SILKS_COLUMN * w
        silks_w = lay.silks_size * u
        draw_on_canvas(canvas, tag.silks, x0 + m + (col_w - silks_w) / 2, mid_top - silks_w, silks_w)
        words = WORDS * u
        canvas.setFillColor(_hex(MUTED))
        canvas.setFont(FONT, words)
        for i, line in enumerate(lay.words):
            canvas.drawCentredString(x0 + m + col_w / 2, mid_top - silks_w - words * (1.1 + i * 1.2), line)
        tx = x0 + m + col_w + 4 * u

    small = SUB * u
    cy = mid_top
    for row in lay.rows:
        canvas.setFillColor(_hex(MUTED))
        canvas.setFont(BOLD, label)
        cy -= label
        canvas.drawString(tx, cy, row.title)
        cy -= label * 0.25
        size = row.size * u
        canvas.setFillColor(_hex(INK))
        canvas.setFont(BOLD if row.bold else FONT, size)
        for line in row.lines:
            cy -= size
            canvas.drawString(tx, cy, line)
            cy -= size * 0.18
        if row.sub:
            canvas.setFillColor(_hex(MUTED))
            canvas.setFont(FONT, small)
            cy -= small
            canvas.drawString(tx, cy, row.sub)
            cy -= small * 0.2
        cy -= 2.2 * u


def _cut_lines(canvas, x, y, w, h):
    canvas.saveState()
    canvas.setStrokeColor(_hex('#9AA0A6'))
    canvas.setLineWidth(0.4)
    canvas.setDash(2, 2)
    canvas.rect(x, y, w, h, stroke=1, fill=0)
    canvas.restoreState()


def a4_grid(size_key):
    """(page size, columns, rows) that put the most tags on one A4 sheet."""
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm

    _, wmm, hmm = SIZES[size_key]
    w, h = wmm * mm, hmm * mm
    margin, gap = 8 * mm, 5 * mm
    best = None
    for page in (A4, landscape(A4)):
        cols = int((page[0] - 2 * margin + gap) // (w + gap))
        rows = int((page[1] - 2 * margin + gap) // (h + gap))
        if cols * rows and (best is None or cols * rows > best[1] * best[2]):
            best = (page, cols, rows)
    return best


def render(tags, size_key=DEFAULT_SIZE, sheet=DEFAULT_SHEET, title='Door tags'):
    """The PDF, as bytes.

    ``sheet='tag'``: each page is the size of the tag. ``sheet='a4'``: as
    many tags as fit on each A4 sheet, with dashed lines to cut along.
    """
    from reportlab.lib.units import mm
    from reportlab.pdfgen.canvas import Canvas

    if size_key not in SIZES:
        size_key = DEFAULT_SIZE
    _, wmm, hmm = SIZES[size_key]
    w, h = wmm * mm, hmm * mm
    buffer = io.BytesIO()
    if sheet != 'a4':
        canvas = Canvas(buffer, pagesize=(w, h))
        canvas.setTitle(drawable(title))
        for tag in tags:
            draw_tag(canvas, tag, 0, 0, w, h)
            canvas.showPage()
    else:
        page, cols, rows = a4_grid(size_key)
        gap = 5 * mm
        canvas = Canvas(buffer, pagesize=page)
        canvas.setTitle(drawable(title))
        left = (page[0] - (cols * w + (cols - 1) * gap)) / 2
        top = (page[1] + (rows * h + (rows - 1) * gap)) / 2
        per_page = cols * rows
        for i, tag in enumerate(tags):
            if i and i % per_page == 0:
                canvas.showPage()
            k = i % per_page
            x = left + (k % cols) * (w + gap)
            y = top - (k // cols + 1) * h - (k // cols) * gap
            canvas.saveState()
            clip = canvas.beginPath()
            clip.rect(x, y, w, h)
            canvas.clipPath(clip, stroke=0, fill=0)
            draw_tag(canvas, tag, x, y, w, h)
            canvas.restoreState()
            _cut_lines(canvas, x, y, w, h)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()
