"""Make the sample door tags for the plan. Invented horses and owners."""

import sys
from pathlib import Path

from silks import BODY_DESIGNS, SLEEVE_DESIGNS, CAP_DESIGNS, Silks, to_svg
from tag_pdf import TagContent, render

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out')
OUT.mkdir(exist_ok=True)

TAGS = [
    TagContent(
        name='Midnight Bramble', stable='Box 12',
        silks=Silks(body='royal_blue', body_design='chevron', body_design_colour='white',
                    sleeves='red', cap='white'),
        breeding='Copper Ridge (IRE) – Hedgerow Lady (GB)', dam_line='Dam by Northern Veil (USA)',
        born='2022 · bay filly · 4yo',
        owners='The Bramble Partnership',
        notes='Box walker. Feed last. Hay soaked 30 minutes.',
        qr_url='https://app.example.com/horses/1842/',
    ),
    TagContent(
        name='Silver Lantern', stable='Box 4',
        silks=Silks(body='emerald_green', body_design='hoops', body_design_colour='yellow',
                    sleeves='emerald_green', sleeve_design='armlets', sleeve_design_colour='yellow',
                    cap='yellow'),
        breeding='Harbour Wall (GB) – Lantern Glow (IRE)', dam_line='Dam by Quiet Storm (FR)',
        born='2020 · grey gelding · 6yo',
        owners='Mr J. Harper & Mrs A. Harper',
        notes='Kicks. Tie up outside the box for the farrier.',
        qr_url='https://app.example.com/horses/1790/',
    ),
    TagContent(
        name='Queen of Tides', stable='Box 7',
        silks=Silks(body='maroon', body_design='sash', body_design_colour='light_blue',
                    sleeves='light_blue', cap='maroon', cap_design='star', cap_design_colour='light_blue'),
        breeding='Sea Lord (IRE) – Tidal Song (GB)', dam_line='Dam by Moorland Piper (GB)',
        born='2023 · bay filly · 3yo',
        owners='Cotswold Racing Club',
        notes='',
        qr_url='https://app.example.com/horses/1911/',
    ),
    TagContent(
        name='Harbour Light', stable='Box 21',
        silks=Silks(body='black', body_design='quartered', body_design_colour='white',
                    sleeves='black', sleeve_design='hooped', sleeve_design_colour='white',
                    cap='red'),
        breeding='Long Pier (GB) – Beacon Bay (GB)', dam_line='Dam by Saltmarsh (IRE)',
        born='2021 · chestnut colt · 5yo',
        owners='K. Osei, P. Lindqvist, R. Moran and S. Chaudhry',
        notes='Lip strap in the string. No haylage. Turn out with Silver Lantern only.',
        qr_url='https://app.example.com/horses/1655/',
    ),
]

(OUT / 'door-tags-C6.pdf').write_bytes(render(TAGS, 'C6', 'tag'))
(OUT / 'door-tags-DL.pdf').write_bytes(render(TAGS[:2], 'DL', 'tag'))
(OUT / 'door-tags-C7-on-A4.pdf').write_bytes(render(TAGS, 'C7', 'a4'))
(OUT / 'door-tags-C6-on-A4.pdf').write_bytes(render(TAGS, 'C6', 'a4'))

# A sheet of every body design, to check the drawings by eye.
cells = []
for key, label in BODY_DESIGNS.items():
    svg = to_svg(Silks(body='royal_blue', body_design=key, body_design_colour='yellow',
                       sleeves='royal_blue', cap='yellow'), prefix=f'b-{key}', size=110)
    cells.append(f'<figure>{svg}<figcaption>{label}</figcaption></figure>')
for key, label in SLEEVE_DESIGNS.items():
    svg = to_svg(Silks(body='white', sleeves='red', sleeve_design=key, sleeve_design_colour='dark_blue',
                       cap='dark_blue'), prefix=f's-{key}', size=110)
    cells.append(f'<figure>{svg}<figcaption>Sleeves: {label}</figcaption></figure>')
for key, label in CAP_DESIGNS.items():
    svg = to_svg(Silks(body='purple', cap='white', cap_design=key, cap_design_colour='red'),
                 prefix=f'c-{key}', size=110)
    cells.append(f'<figure>{svg}<figcaption>Cap: {label}</figcaption></figure>')
(OUT / 'designs.html').write_text(
    '<!doctype html><meta charset="utf-8"><style>body{font:13px system-ui;display:flex;flex-wrap:wrap;'
    'gap:8px;padding:12px;background:#f4f5f6}figure{margin:0;background:#fff;padding:6px;border-radius:6px;'
    'text-align:center;width:120px}figcaption{color:#444}</style>' + ''.join(cells))
print('ok')
