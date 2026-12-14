"""Racing colours (silks): the colours in fields, in words, and as a drawing.

docs/DOOR_TAGS_PLAN.md, section 3. No Django here: the model
(``RacingColours.silks``) and the door tag read the same ``Silks``.

The drawing is a list of shapes in a 100 x 100 box (y goes down, as in
SVG). Two renderers read the same list: ``to_svg`` for the screen, and
``draw_on_canvas`` for a ReportLab PDF (the door tag, step 2). So the
screen and the paper always agree.
"""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass
from html import escape

# The colour names used on British racecards, with a print colour each.
COLOURS = {
    'beige': ('Beige', '#D8C9A3'),
    'black': ('Black', '#1A1A1A'),
    'brown': ('Brown', '#6B4226'),
    'dark_blue': ('Dark blue', '#1B2A5C'),
    'dark_green': ('Dark green', '#1E4D2B'),
    'emerald_green': ('Emerald green', '#1F9D55'),
    'grey': ('Grey', '#9AA0A6'),
    'light_blue': ('Light blue', '#8EC5EA'),
    'light_green': ('Light green', '#9ED37A'),
    'maroon': ('Maroon', '#6E1A2E'),
    'mauve': ('Mauve', '#B784A7'),
    'orange': ('Orange', '#F28C28'),
    'pink': ('Pink', '#F4A6C1'),
    'purple': ('Purple', '#5B2A86'),
    'red': ('Red', '#D2232A'),
    'royal_blue': ('Royal blue', '#2346B8'),
    'white': ('White', '#FFFFFF'),
    'yellow': ('Yellow', '#FFD200'),
}

BODY_DESIGNS = {
    'plain': 'Plain', 'hoop': 'Hoop', 'hoops': 'Hoops', 'stripe': 'Stripe',
    'stripes': 'Striped', 'braces': 'Braces', 'chevron': 'Chevron',
    'chevrons': 'Chevrons', 'inverted_triangle': 'Inverted triangle',
    'sash': 'Sash', 'cross_belts': 'Cross-belts', 'quartered': 'Quartered',
    'halved': 'Halved', 'diamond': 'Diamond', 'triple_diamond': 'Triple diamond',
    'diamonds': 'Diamonds', 'spots': 'Spots', 'large_spots': 'Large spots',
    'disc': 'Disc', 'star': 'Star', 'stars': 'Stars', 'check': 'Check',
    'epaulets': 'Epaulets', 'diabolo': 'Diabolo',
}
SLEEVE_DESIGNS = {
    'plain': 'Plain', 'hooped': 'Hooped', 'striped': 'Striped',
    'armlet': 'Armlet', 'armlets': 'Armlets', 'chevrons': 'Chevrons',
    'diamonds': 'Diamonds', 'spots': 'Spots', 'stars': 'Stars',
    'check': 'Check', 'halved': 'Halved',
}
# Said as 'Black and white quartered', not 'Black, white quartered'.
TWO_COLOUR_DESIGNS = {'hoops', 'stripes', 'quartered', 'halved', 'check'}
BODY_WORDS = {'stripes': 'stripes'}
# A mark on the sleeve or the cap: 'red sleeves, white stars', 'white cap, red star'.
SLEEVE_MARKS = {'armlet', 'armlets', 'chevrons', 'diamonds', 'spots', 'stars'}
CAP_MARKS = {'star', 'spots', 'diamond', 'peak'}

CAP_DESIGNS = {
    'plain': 'Plain', 'hooped': 'Hooped', 'striped': 'Striped',
    'quartered': 'Quartered', 'star': 'Star', 'spots': 'Spots',
    'diamond': 'Diamond', 'check': 'Check', 'peak': 'Peak',
}


@dataclass
class Silks:
    body: str = 'white'
    body_design: str = 'plain'
    body_design_colour: str = ''
    sleeves: str = ''          # blank: same as the body
    sleeve_design: str = 'plain'
    sleeve_design_colour: str = ''
    cap: str = ''              # blank: same as the body
    cap_design: str = 'plain'
    cap_design_colour: str = ''

    # --- the colours, with the blanks filled -----------------------------
    @property
    def sleeves_colour(self):
        return self.sleeves or self.body

    @property
    def cap_colour(self):
        return self.cap or self.body

    def hex(self, key):
        return COLOURS.get(key, ('', '#CCCCCC'))[1]

    def colour_set(self):
        """Every colour in the silks once, body first."""
        keys = [self.body]
        if self.body_design != 'plain':
            keys.append(self.body_design_colour)
        keys.append(self.sleeves_colour)
        if self.sleeve_design != 'plain':
            keys.append(self.sleeve_design_colour)
        keys.append(self.cap_colour)
        if self.cap_design != 'plain':
            keys.append(self.cap_design_colour)
        return list(dict.fromkeys(k for k in keys if k))

    def description(self):
        """'Royal blue, white chevron, red sleeves, white cap'.

        The order of a racecard: body, sleeves, cap. Two colours in a
        pattern are joined with 'and' ('Emerald green and yellow hoops');
        a mark on a colour follows a comma ('Royal blue, white chevron').
        Sleeves the same as the body are not said.
        """
        def name(key):
            return COLOURS.get(key, (key,))[0].lower()

        body = COLOURS.get(self.body, (self.body,))[0]
        words = [body]
        if self.body_design != 'plain' and self.body_design_colour:
            design = BODY_WORDS.get(self.body_design, BODY_DESIGNS.get(self.body_design, '').lower())
            joint = ' and ' if self.body_design in TWO_COLOUR_DESIGNS else ', '
            words[0] = f'{body}{joint}{name(self.body_design_colour)} {design}'
        sleeves = name(self.sleeves_colour)
        if self.sleeve_design != 'plain' and self.sleeve_design_colour:
            design = SLEEVE_DESIGNS.get(self.sleeve_design, '').lower()
            if self.sleeve_design in SLEEVE_MARKS:
                words.append(f'{sleeves} sleeves, {name(self.sleeve_design_colour)} {design}')
            else:
                words.append(f'{sleeves} and {name(self.sleeve_design_colour)} {design} sleeves')
        elif self.sleeves_colour != self.body:
            words.append(f'{sleeves} sleeves')
        cap = name(self.cap_colour)
        if self.cap_design != 'plain' and self.cap_design_colour:
            design = CAP_DESIGNS.get(self.cap_design, '').lower()
            if self.cap_design in CAP_MARKS:
                words.append(f'{cap} cap, {name(self.cap_design_colour)} {design}')
            else:
                words.append(f'{cap} and {name(self.cap_design_colour)} {design} cap')
        else:
            words.append(f'{cap} cap')
        return ', '.join(words)


# --- outlines ---------------------------------------------------------------

def _arc(cx, cy, r, start, end, steps=18):
    return [(cx + r * math.cos(start + (end - start) * i / steps),
             cy - r * math.sin(start + (end - start) * i / steps)) for i in range(steps + 1)]


CAP_DOME = _arc(50, 17, 9.5, 0, math.pi) + [(40.5, 20.5), (59.5, 20.5)]
CAP_PEAK = [(59.5, 17), (69, 18.6), (71, 20.8), (59.5, 20.5)]
CAP = CAP_DOME[:-1] + [(59.5, 20.5), (71, 20.8), (69, 18.6)]
BODY = [(41, 25), (59, 25), (73, 30), (71, 47), (69, 91), (31, 91), (29, 47), (27, 30)]
NECK = [(41, 25), (45.5, 30), (50, 31.5), (54.5, 30), (59, 25)]
# A sleeve is four corners: shoulder outer, shoulder inner, cuff inner, cuff outer.
LEFT_SLEEVE = [(27, 30), (29, 47), (17, 81), (5.5, 75)]
RIGHT_SLEEVE = [(100 - x, y) for x, y in LEFT_SLEEVE]


def _rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def _diamond(cx, cy, rx, ry):
    return [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]


def _star(cx, cy, r, inner=0.42):
    pts = []
    for i in range(10):
        rad = r if i % 2 == 0 else r * inner
        a = math.pi / 2 + i * math.pi / 5
        pts.append((cx + rad * math.cos(a), cy - rad * math.sin(a)))
    return pts


def _band(p1, p2, width):
    """A straight band of ``width`` from point p1 to point p2."""
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    return [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)]


def _grid(x0, y0, x1, y1, step, offset_rows=True):
    row = 0
    y = y0
    while y <= y1:
        x = x0 + (step / 2 if offset_rows and row % 2 else 0)
        while x <= x1:
            yield x, y
            x += step
        y += step
        row += 1


# --- design shapes ------------------------------------------------------------
# Each returns polygons (lists of points) or ('circle', cx, cy, r).

def _body_shapes(design):
    s = []
    if design == 'hoop':
        s.append(_rect(0, 53, 100, 10))
    elif design == 'hoops':
        s += [_rect(0, y, 100, 8) for y in range(33, 91, 16)]
    elif design == 'stripe':
        s.append(_rect(45, 0, 10, 100))
    elif design == 'stripes':
        s += [_rect(x, 0, 5, 100) for x in range(31, 73, 10)]
    elif design == 'braces':
        s += [_band((37, 26), (38, 91), 4), _band((63, 26), (62, 91), 4)]
    elif design == 'chevron':
        s.append([(20, 37), (50, 62), (80, 37), (80, 48), (50, 73), (20, 48)])
    elif design == 'chevrons':
        for dy in (0, 17, 34):
            s.append([(20, 30 + dy), (50, 50 + dy), (80, 30 + dy), (80, 37 + dy), (50, 57 + dy), (20, 37 + dy)])
    elif design == 'inverted_triangle':
        s.append([(27, 25), (73, 25), (50, 62)])
    elif design == 'sash':
        s.append(_band((30, 24), (74, 92), 11))
    elif design == 'cross_belts':
        s += [_band((30, 24), (74, 92), 8), _band((70, 24), (26, 92), 8)]
    elif design == 'quartered':
        s += [_rect(0, 0, 50, 58), _rect(50, 58, 50, 50)]
    elif design == 'halved':
        s.append(_rect(0, 0, 50, 100))
    elif design == 'diamond':
        s.append(_diamond(50, 58, 12, 16))
    elif design == 'triple_diamond':
        s += [_diamond(50, y, 7.5, 9.5) for y in (39, 58, 77)]
    elif design == 'diamonds':
        s += [_diamond(x, y, 4, 5) for x, y in _grid(27, 30, 75, 92, 10)]
    elif design == 'spots':
        s += [('circle', x, y, 2.6) for x, y in _grid(30, 32, 72, 90, 9)]
    elif design == 'large_spots':
        s += [('circle', x, y, 4.8) for x, y in _grid(32, 34, 72, 90, 15)]
    elif design == 'disc':
        s.append(('circle', 50, 58, 13))
    elif design == 'star':
        s.append(_star(50, 57, 13))
    elif design == 'stars':
        s += [_star(x, y, 4.2) for x, y in _grid(32, 33, 72, 90, 12)]
    elif design == 'check':
        for i, x in enumerate(range(26, 76, 8)):
            for j, y in enumerate(range(25, 92, 8)):
                if (i + j) % 2 == 0:
                    s.append(_rect(x, y, 8, 8))
    elif design == 'epaulets':
        s += [[(27, 30), (41, 25), (44, 30), (29, 38)], [(73, 30), (59, 25), (56, 30), (71, 38)]]
    elif design == 'diabolo':
        s.append([(27, 25), (73, 25), (53, 58), (73, 92), (27, 92), (47, 58)])
    return s


def _uv_quad(quad, u0, u1, v0, v1):
    """A patch of a sleeve, by fractions along it (u) and across it (v)."""
    so, si, ci, co = quad

    def at(u, v):
        ox, oy = so[0] + (co[0] - so[0]) * u, so[1] + (co[1] - so[1]) * u
        ix, iy = si[0] + (ci[0] - si[0]) * u, si[1] + (ci[1] - si[1]) * u
        return ox + (ix - ox) * v, oy + (iy - oy) * v
    return [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)], at


def _sleeve_shapes(design, quad):
    s = []
    patch = lambda u0, u1, v0, v1: _uv_quad(quad, u0, u1, v0, v1)[0]  # noqa: E731
    at = _uv_quad(quad, 0, 1, 0, 1)[1]
    if design == 'hooped':
        s += [patch(i / 7, (i + 1) / 7, -0.1, 1.1) for i in range(1, 7, 2)]
    elif design == 'striped':
        s += [patch(-0.05, 1.05, i / 5, (i + 1) / 5) for i in range(0, 5, 2)]
    elif design == 'armlet':
        s.append(patch(0.52, 0.66, -0.1, 1.1))
    elif design == 'armlets':
        s += [patch(0.44, 0.54, -0.1, 1.1), patch(0.64, 0.74, -0.1, 1.1)]
    elif design == 'halved':
        s.append(patch(-0.05, 1.05, -0.1, 0.5))
    elif design == 'chevrons':
        for u in (0.3, 0.55, 0.8):
            s.append([at(u, -0.1), at(u - 0.12, 0.5), at(u, 1.1), at(u + 0.09, 1.1), at(u - 0.03, 0.5), at(u + 0.09, -0.1)])
    elif design == 'diamonds':
        for u in (0.2, 0.45, 0.7, 0.92):
            cx, cy = at(u, 0.5)
            s.append(_diamond(cx, cy, 3.4, 4))
    elif design == 'spots':
        for u, v in ((0.2, 0.3), (0.35, 0.72), (0.52, 0.3), (0.68, 0.72), (0.85, 0.35)):
            cx, cy = at(u, v)
            s.append(('circle', cx, cy, 2.3))
    elif design == 'stars':
        for u in (0.22, 0.5, 0.8):
            cx, cy = at(u, 0.5)
            s.append(_star(cx, cy, 3.6))
    elif design == 'check':
        for i in range(6):
            for j in range(3):
                if (i + j) % 2 == 0:
                    s.append(patch(i / 6, (i + 1) / 6, j / 3, (j + 1) / 3))
    return s


def _cap_shapes(design):
    s = []
    if design == 'hooped':
        s += [_rect(0, 9.5, 100, 2.8), _rect(0, 15, 100, 2.8)]
    elif design == 'striped':
        s += [_rect(x, 0, 2.6, 30) for x in (42.5, 47.7, 52.9, 58.1)]
    elif design == 'quartered':
        s += [_rect(0, 0, 50, 15), _rect(50, 15, 30, 10)]
    elif design == 'star':
        s.append(_star(50, 14, 5))
    elif design == 'spots':
        s += [('circle', x, y, 1.4) for x, y in ((45, 11), (51, 9.5), (55.5, 13), (47, 16.5), (53, 17.5))]
    elif design == 'diamond':
        s.append(_diamond(50, 14, 3.6, 4.8))
    elif design == 'check':
        for i, x in enumerate(range(40, 62, 4)):
            for j, y in enumerate(range(7, 22, 4)):
                if (i + j) % 2 == 0:
                    s.append(_rect(x, y, 4, 4))
    elif design == 'peak':
        s.append(CAP_PEAK)
    return s


def parts(silks: Silks):
    """[(outline, base colour, [(shape, colour)])] in the order to draw."""
    h = silks.hex
    out = []
    for quad in (LEFT_SLEEVE, RIGHT_SLEEVE):
        shapes = _sleeve_shapes(silks.sleeve_design, quad)
        out.append((quad, h(silks.sleeves_colour),
                    [(sh, h(silks.sleeve_design_colour)) for sh in shapes]))
    body_shapes = _body_shapes(silks.body_design) if silks.body_design_colour else []
    out.append((BODY, h(silks.body), [(sh, h(silks.body_design_colour)) for sh in body_shapes]))
    cap_shapes = _cap_shapes(silks.cap_design) if silks.cap_design_colour else []
    out.append((CAP, h(silks.cap_colour), [(sh, h(silks.cap_design_colour)) for sh in cap_shapes]))
    return out


OUTLINE = '#2B2B2B'


# --- SVG ------------------------------------------------------------------------

def _svg_shape(shape, fill):
    if shape[0] == 'circle':
        _, cx, cy, r = shape
        return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}"/>'
    pts = ' '.join(f'{x:.2f},{y:.2f}' for x, y in shape)
    return f'<polygon points="{pts}" fill="{fill}"/>'


def _drawing(silks: Silks, prefix: str):
    """(defs, shapes) of the drawing in a 100 x 100 box, as SVG text."""
    defs, body = [], []
    for i, (outline, base, shapes) in enumerate(parts(silks)):
        pts = ' '.join(f'{x:.2f},{y:.2f}' for x, y in outline)
        cid = f'{prefix}-clip-{i}'
        defs.append(f'<clipPath id="{cid}"><polygon points="{pts}"/></clipPath>')
        body.append(f'<g clip-path="url(#{cid})"><polygon points="{pts}" fill="{base}"/>'
                    + ''.join(_svg_shape(sh, c) for sh, c in shapes) + '</g>')
        body.append(f'<polygon points="{pts}" fill="none" stroke="{OUTLINE}" '
                    f'stroke-width="0.9" stroke-linejoin="round"/>')
    neck = ' '.join(f'{x:.2f},{y:.2f}' for x, y in NECK)
    body.append(f'<polyline points="{neck}" fill="none" stroke="{OUTLINE}" stroke-width="0.7"/>')
    return ''.join(defs), ''.join(body)


def to_svg(silks: Silks, *, size=None, prefix=None) -> str:
    """The drawing as an SVG element.

    Each drawing has its own clip ids (``prefix``), so two drawings on one
    page do not use each other's outlines. The colours come from
    ``COLOURS`` only, and the words are escaped, so the result is safe to
    put in a page.
    """
    prefix = prefix or f'silks-{uuid.uuid4().hex[:8]}'
    size_attr = f' width="{int(size)}" height="{int(size)}"' if size else ''
    defs, body = _drawing(silks, prefix)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"{size_attr} '
            f'role="img" aria-label="{escape(silks.description())}"><defs>{defs}</defs>{body}</svg>')


# --- the round picture of an owner (docs/OWNER_PICTURES.md) ------------------------
# The jacket and cap in a light circle. An owner with colours and no picture
# or logo has this beside their name. (The body pattern alone, with a ring
# of the sleeves colour, looked like a road sign: a sash in a red ring.)

TOKEN_BOX = (-1, 2, 102)      # x, y and side of the square around the circle
TOKEN_BACKGROUND = '#EEF1EC'


def token_svg(silks: Silks, *, prefix=None) -> str:
    """The colours as a round SVG: the drawing in a light circle.

    Each drawing has its own clip ids (``prefix``). The colours come from
    ``COLOURS`` only and the words are escaped, so it is safe in a page.
    """
    prefix = prefix or f'token-{uuid.uuid4().hex[:8]}'
    x, y, side = TOKEN_BOX
    cx, cy, r = x + side / 2, y + side / 2, side / 2
    defs, body = _drawing(silks, prefix)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {side} {side}" '
            f'role="img" aria-label="{escape(silks.description())}">'
            f'<defs>{defs}<clipPath id="{prefix}-round"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>'
            f'<g clip-path="url(#{prefix}-round)"><circle cx="{cx}" cy="{cy}" r="{r}" fill="{TOKEN_BACKGROUND}"/>'
            f'{body}</g>'
            # A thin edge, so the circle shows on a white page.
            f'<circle cx="{cx}" cy="{cy}" r="{r - 0.6}" fill="none" stroke="{OUTLINE}" '
            f'stroke-opacity="0.15" stroke-width="1.2"/></svg>')


# --- ReportLab -----------------------------------------------------------------------

def draw_on_canvas(canvas, silks: Silks, x, y, size):
    """Draw the silks in a square of ``size`` points, bottom-left at (x, y)."""
    from reportlab.lib.colors import HexColor

    def path(points):
        p = canvas.beginPath()
        p.moveTo(*points[0])
        for pt in points[1:]:
            p.lineTo(*pt)
        p.close()
        return p

    canvas.saveState()
    canvas.translate(x, y + size)
    canvas.scale(size / 100, -size / 100)
    canvas.setLineJoin(1)
    canvas.setStrokeColor(HexColor(OUTLINE))
    for outline, base, shapes in parts(silks):
        canvas.saveState()
        canvas.clipPath(path(outline), stroke=0, fill=0)
        canvas.setFillColor(HexColor(base))
        canvas.drawPath(path(outline), stroke=0, fill=1)
        for shape, colour in shapes:
            canvas.setFillColor(HexColor(colour))
            if shape[0] == 'circle':
                _, cx, cy, r = shape
                canvas.circle(cx, cy, r, stroke=0, fill=1)
            else:
                canvas.drawPath(path(shape), stroke=0, fill=1)
        canvas.restoreState()
        canvas.setLineWidth(0.9)
        canvas.drawPath(path(outline), stroke=1, fill=0)
    neck = canvas.beginPath()
    neck.moveTo(*NECK[0])
    for pt in NECK[1:]:
        neck.lineTo(*pt)
    canvas.setLineWidth(0.7)
    canvas.drawPath(neck, stroke=1, fill=0)
    canvas.restoreState()
