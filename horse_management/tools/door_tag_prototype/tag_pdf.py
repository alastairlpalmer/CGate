"""Door tag PDF: one tag for each page, or many tags on an A4 sheet.

Prototype for docs/DOOR_TAGS_PLAN.md. Uses ReportLab and DejaVu Sans, as
the invoice PDF does.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from silks import COLOURS, Silks, draw_on_canvas  # noqa: F401

# The invoice PDF's fonts (invoicing/fonts/README.md).
FONTS = Path(__file__).resolve().parents[2] / 'invoicing' / 'fonts'
FONT, BOLD = 'DejaVuSans', 'DejaVuSans-Bold'
pdfmetrics.registerFont(TTFont(FONT, str(FONTS / 'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont(BOLD, str(FONTS / 'DejaVuSans-Bold.ttf')))

# Width x height in mm, landscape. C6 fits a C6 envelope or a C6 pocket.
SIZES = {
    'C7': ('C7 (114 x 81 mm)', 114, 81),
    'A6': ('A6 (148 x 105 mm)', 148, 105),
    'C6': ('C6 (162 x 114 mm)', 162, 114),
    'DL': ('DL (220 x 110 mm)', 220, 110),
    'A5': ('A5 (210 x 148 mm)', 210, 148),
}

INK = HexColor('#1F2933')
MUTED = HexColor('#5F6B76')
RULE = HexColor('#C9CFD4')


@dataclass
class TagContent:
    name: str
    silks: Silks
    breeding: str = ''
    dam_line: str = ''
    born: str = ''
    owners: str = ''
    notes: str = ''
    stable: str = ''
    colours_text: str = ''      # blank: made from the silks
    qr_url: str = ''
    extra: dict = field(default_factory=dict)


def _luminance(hex_colour):
    h = hex_colour.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _text_on(hex_colour):
    return HexColor('#111111') if _luminance(hex_colour) > 0.35 else HexColor('#FFFFFF')


def _fit(text, font, size, width, smallest):
    while size > smallest and pdfmetrics.stringWidth(text, font, size) > width:
        size -= 0.25
    return size


def _lines(text, font, size, width, most):
    out = []
    for para in (text or '').splitlines() or ['']:
        out += simpleSplit(para, font, size, width) or ['']
    if len(out) > most:
        out = out[:most]
        last = out[-1]
        while last and pdfmetrics.stringWidth(last + '…', font, size) > width:
            last = last[:-1]
        out[-1] = last.rstrip() + '…'
    return out


def _qr(canvas, url, x, y, size):
    import qrcode
    qr = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(url)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)
    cell = size / n
    canvas.setFillColor(INK)
    for r, row in enumerate(matrix):
        for c, on in enumerate(row):
            if on:
                canvas.rect(x + c * cell, y + size - (r + 1) * cell, cell, cell, stroke=0, fill=1)


def draw_tag(canvas, tag: TagContent, x0, y0, w, h):
    """Draw one tag with its bottom-left corner at (x0, y0)."""
    u = h / 100                       # every measure is a part of the height
    m = 5 * u
    s = tag.silks
    body_hex = s.hex(s.body)

    # 1. The header: the owner's main colour, with the horse's name.
    head_h = 18 * u
    canvas.setFillColor(HexColor(body_hex))
    canvas.rect(x0, y0 + h - head_h, w, head_h, stroke=0, fill=1)
    # Under it, a strip with each of the other colours of the silks.
    others = [k for k in s.colour_set() if k != s.body]
    strip_h = 3 * u
    strip_y = y0 + h - head_h - strip_h
    for i, key in enumerate(others):
        canvas.setFillColor(HexColor(s.hex(key)))
        canvas.rect(x0 + w * i / len(others), strip_y, w / len(others) + 0.5, strip_h, stroke=0, fill=1)
    if 'white' in others or s.body == 'white':
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.6)
        line_y = strip_y if others else y0 + h - head_h
        canvas.line(x0, line_y, x0 + w, line_y)

    ink_on_head = _text_on(body_hex)
    stable_w = 0
    if tag.stable:
        canvas.setFillColor(ink_on_head)
        size = 6.2 * u
        stable_w = pdfmetrics.stringWidth(tag.stable.upper(), BOLD, size) + 3 * u
        canvas.setFont(BOLD, size)
        canvas.drawRightString(x0 + w - m, y0 + h - head_h / 2 - size * 0.36, tag.stable.upper())
    name = tag.name.upper()
    size = _fit(name, BOLD, 11 * u, w - 2 * m - stable_w, 5 * u)
    canvas.setFillColor(ink_on_head)
    canvas.setFont(BOLD, size)
    canvas.drawString(x0 + m, y0 + h - head_h / 2 - size * 0.36, name)

    # 2. The notes box at the bottom.
    notes_h = 25 * u
    top_of_notes = y0 + notes_h
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.6)
    canvas.line(x0 + m, top_of_notes, x0 + w - m, top_of_notes)

    qr_size = 0
    if tag.qr_url and h >= 100 * mm:
        qr_size = notes_h - 2 * m + 2 * u
        _qr(canvas, tag.qr_url, x0 + w - m - qr_size, y0 + m - u, qr_size)
        qr_size += 3 * u

    label = 3.3 * u
    canvas.setFillColor(MUTED)
    canvas.setFont(BOLD, label)
    canvas.drawString(x0 + m, top_of_notes - m * 0.75 - label * 0.6, 'NOTES')
    note_size = 4.6 * u
    note_w = w - 2 * m - qr_size
    canvas.setFont(FONT, note_size)
    canvas.setFillColor(INK)
    first_line_y = top_of_notes - m * 0.75 - label - 1.4 * u - note_size * 0.8
    if tag.notes.strip():
        for i, line in enumerate(_lines(tag.notes, FONT, note_size, note_w, 3)):
            canvas.drawString(x0 + m, first_line_y - i * note_size * 1.22, line)
    else:
        canvas.setStrokeColor(RULE)
        for i in range(2):
            ly = first_line_y - i * note_size * 1.6 - 0.6 * u
            canvas.line(x0 + m, ly, x0 + m + note_w, ly)

    # 3. The middle: the silks on the left, the facts on the right.
    mid_top = y0 + h - head_h - 3 * u - 3.5 * u
    mid_bottom = top_of_notes + 4.5 * u
    col_w = 0.30 * w                  # the left column: silks and their words
    colours_text = tag.colours_text or s.description()
    desc_size = 3.2 * u
    desc_lines = _lines(colours_text, FONT, desc_size, col_w, 4)
    desc_h = len(desc_lines) * desc_size * 1.2
    silks_w = min(col_w, (mid_top - mid_bottom) - desc_h - u)
    col_x = x0 + m
    draw_on_canvas(canvas, s, col_x + (col_w - silks_w) / 2, mid_top - silks_w, silks_w)
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT, desc_size)
    for i, line in enumerate(desc_lines):
        canvas.drawCentredString(col_x + col_w / 2,
                                 mid_top - silks_w - desc_size * (1.1 + i * 1.2), line)

    tx = col_x + col_w + 4 * u
    tw = x0 + w - m - tx
    value = 5.4 * u
    small = 3.9 * u

    def layout(v_size):
        """[(title, font, size, lines, sub)] and the height they take."""
        out, total = [], 0
        for title, text, sub, most in (('BREEDING', tag.breeding, tag.dam_line, 2),
                                       ('BORN', tag.born, '', 1),
                                       ('OWNERS', tag.owners, '', 2)):
            text = text or '—'
            font, size = FONT, v_size
            if title == 'BREEDING':
                # A little smaller to keep sire and dam on one line, if that is enough.
                font = BOLD
                fitted = _fit(text, font, v_size, tw, v_size * 0.84)
                if pdfmetrics.stringWidth(text, font, fitted) <= tw:
                    size = fitted
            lines = _lines(text, font, size, tw, most)
            out.append((title, font, size, lines, sub))
            total += label * 1.25 + len(lines) * size * 1.18 + (small * 1.2 if sub else 0) + 2.2 * u
        return out, total

    rows, used = layout(value)
    while value > 3.6 * u and used > (mid_top - mid_bottom):
        value -= 0.2 * u
        rows, used = layout(value)

    cy = mid_top
    for title, font, size, lines, sub in rows:
        canvas.setFillColor(MUTED)
        canvas.setFont(BOLD, label)
        cy -= label
        canvas.drawString(tx, cy, title)
        cy -= label * 0.25
        canvas.setFillColor(INK)
        canvas.setFont(font, size)
        for line in lines:
            cy -= size
            canvas.drawString(tx, cy, line)
            cy -= size * 0.18
        if sub:
            canvas.setFillColor(MUTED)
            canvas.setFont(FONT, small)
            cy -= small
            canvas.drawString(tx, cy, sub)
            cy -= small * 0.2
        cy -= 2.2 * u


def _cut_marks(canvas, x, y, w, h):
    canvas.saveState()
    canvas.setStrokeColor(HexColor('#9AA0A6'))
    canvas.setLineWidth(0.4)
    canvas.setDash(2, 2)
    canvas.rect(x, y, w, h, stroke=1, fill=0)
    canvas.restoreState()


def render(tags, size_key='C6', sheet='tag'):
    """PDF bytes. sheet='tag': each page is the tag size. sheet='a4': tile on A4."""
    _, wmm, hmm = SIZES[size_key]
    w, h = wmm * mm, hmm * mm
    buf = io.BytesIO()
    if sheet == 'tag':
        c = Canvas(buf, pagesize=(w, h))
        c.setTitle('Door tags')
        for tag in tags:
            draw_tag(c, tag, 0, 0, w, h)
            c.showPage()
    else:
        margin, gap = 8 * mm, 5 * mm
        best = None
        for page in (A4, landscape(A4)):
            cols = int((page[0] - 2 * margin + gap) // (w + gap))
            rows = int((page[1] - 2 * margin + gap) // (h + gap))
            if cols * rows and (best is None or cols * rows > best[1] * best[2]):
                best = (page, cols, rows)
        page, cols, rows = best
        c = Canvas(buf, pagesize=page)
        c.setTitle('Door tags')
        used_w = cols * w + (cols - 1) * gap
        used_h = rows * h + (rows - 1) * gap
        left = (page[0] - used_w) / 2
        top = (page[1] + used_h) / 2
        per_page = cols * rows
        for i, tag in enumerate(tags):
            if i and i % per_page == 0:
                c.showPage()
            k = i % per_page
            col, row = k % cols, k // cols
            x = left + col * (w + gap)
            y = top - (row + 1) * h - row * gap
            c.saveState()
            p = c.beginPath()
            p.rect(x, y, w, h)
            c.clipPath(p, stroke=0, fill=0)
            draw_tag(c, tag, x, y, w, h)
            c.restoreState()
            _cut_marks(c, x, y, w, h)
        c.showPage()
    c.save()
    return buf.getvalue()


__all__ = ['COLOURS', 'SIZES', 'TagContent', 'render', 'draw_tag']
