"""The example yard on the Home page: the invoice in the hero
(marketing/_hero_flow.html). Every name and number is made up.

The invoice is for last month, so the page never looks old
(docs/MARKETING_SITE_PLAN.md, F9): its livery uses that month's real
number of days. The Home view calls home(today) for each request.

GRANDPARENTS is for tools/demo_videos/seed_demo.py: the pedigrees of the
demo videos' yard.
"""

import calendar
from datetime import timedelta
from decimal import Decimal

YARD_NAME = 'Hill Farm Livery'

# The hero's invoice: Pip, a mare on full livery, owned by Sarah Jones,
# with two extra charges last month.
HERO_INVOICE = {
    'number': 'INV00216', 'owner': 'Sarah Jones', 'horse': 'Pip', 'rate': 'Full livery', 'daily': Decimal('20.00'),
    'extras': [('Farrier: shod all round', Decimal('95.00')), ('Wormer', Decimal('12.50'))],
}

# The hero's dashboard: the example yard as the app shows it, with the
# app's own names (core/dashboard/metrics.py, the sidebar). The figures are
# invented. Each horse is (name, owner, where, what's next, kind). Pip's
# "what's next" is what is not billed yet: the wormer, and then the farrier
# visit that the hero adds as a charge (both on HERO_INVOICE).
HERO_DASHBOARD = {
    'metrics': [('Horses', '24'), ('Health due', '3'), ('Unbilled', '£486.50')],
    'menu': [('dashboard', 'Dashboard'), ('horses', 'Horses'), ('locations', 'Locations'), ('health', 'Health'),
             ('owners', 'Owners'), ('invoices', 'Invoices')],
    'horses': [
        ('Bramble', 'Tom Hart', 'Top Field', 'Vaccination due', 'due'),
        ('Maple', 'Raj Patel', 'Top Field', 'Up to date', 'ok'),
        ('Otis', 'Claire Moss', 'Long Meadow', 'Worming due', 'due'),
        ('Pip', 'Sarah Jones', 'Barn A', None, 'bill'),
    ],
    'invoices': 24,
    # The other owners on the Invoices screen: (owner, horse, amount for the month).
    'owners': [('Tom Hart', 'Bramble', '£648.00'), ('Raj Patel', 'Maple', '£600.00'),
               ('Claire Moss', 'Otis', '£612.50')],
}
HERO_HORSE = {'about': '9yo · Bay · Mare', 'where': 'Barn A'}

# The pedigree of each horse: sire, dam, then the sire's sire and dam and
# the dam's sire and dam.
GRANDPARENTS = {
    'bramble': ('Brigadoon', 'Hazel Wood', 'Highland Mist', 'Glen Rosa', 'Oak Ridge', 'Fern Hollow'),
    'duke': ('Silver Duke', 'Moonlight', 'Grey Baron', 'Duchess Ann', 'Night Owl', 'Luna Bay'),
    'pip': ('Dun Harley', 'Mistral Lady', 'Harley Star', 'Dunmore Belle', 'West Wind', 'Lady Grace'),
    'maple': ('Golden Oak', 'Sycamore', 'Sunny Acre', 'Goldie', 'Woodland Way', 'Silver Birch'),
    'otis': ('Night Watch', 'Ebony Rose', 'Dark Knight', 'Watchful', 'Black Tulip', 'Rosebay'),
}


def _pounds(amount):
    return f'£{amount:,.2f}'


def home(today):
    """What the Home page shows of the example yard, dated from ``today``."""
    last_end = today.replace(day=1) - timedelta(days=1)
    days = last_end.day
    livery = HERO_INVOICE['daily'] * days
    extras = HERO_INVOICE['extras']
    unbilled = sum(cost for _what, cost in extras)
    # The first extra is the farrier visit: "Farrier: shod all round".
    charge_type, charge_what = extras[0][0].split(': ', 1)
    charge_what = charge_what[0].upper() + charge_what[1:]
    charge = extras[0][1]
    return {'hero_invoice': {
        'number': HERO_INVOICE['number'], 'owner': HERO_INVOICE['owner'], 'horse': HERO_INVOICE['horse'],
        'month': f'{last_end:%B}', 'yard': YARD_NAME,
        'lines': [(f"{HERO_INVOICE['rate']}, {days} days", _pounds(livery))]
        + [(what, _pounds(cost)) for what, cost in extras],
        'total': _pounds(livery + sum(cost for _what, cost in extras)),
    }, 'hero_dashboard': {
        'yard': YARD_NAME,
        'metrics': HERO_DASHBOARD['metrics'], 'menu': HERO_DASHBOARD['menu'],
        'horses': [(name, owner, where, nxt or f'{_pounds(unbilled)} unbilled', kind)
                   for name, owner, where, nxt, kind in HERO_DASHBOARD['horses']],
        'invoices': HERO_DASHBOARD['invoices'], 'month': f'{last_end:%B}',
        'owners': HERO_DASHBOARD['owners'],
    }, 'hero_horse': {
        # Pip's page: the charge the hero adds (the farrier visit), and what
        # is not billed before it (the wormer) and after it.
        'name': HERO_INVOICE['horse'], 'owner': HERO_INVOICE['owner'], 'rate_name': HERO_INVOICE['rate'],
        'rate': f"{_pounds(HERO_INVOICE['daily'])} a day", **HERO_HORSE,
        'charge_type': charge_type, 'charge_what': charge_what, 'charge_amount': _pounds(charge),
        'unbilled_before': [(what, _pounds(cost)) for what, cost in extras[1:]],
        'before': f'{_pounds(unbilled - charge)} unbilled', 'after': f'{_pounds(unbilled)} unbilled',
        'total_before': _pounds(unbilled - charge), 'total_after': _pounds(unbilled),
    }}


def door_tag(today):
    """The racing page's example door tag (content.DOOR_TAG), drawn by the
    app's own tag code: the same lines, sizes and silks as the editor's
    preview (racing/door_tag_pdf.py, layout; templates/racing/_door_tag_preview.html).
    Her age goes up on 1 January, as on a real tag."""
    from racing.door_tag_pdf import SIZES, TagContent, layout_for_size
    from racing.silks import Silks

    from .content import DOOR_TAG

    example = DOOR_TAG['tag']
    born = f'{example["born_year"]} · {example["born_words"]} · {today.year - example["born_year"]}yo'
    content = TagContent(
        name=example['name'], box=example['box'], breeding=example['breeding'], dam_line=example['dam_line'],
        born=born, owners=example['owners'], notes=example['notes'], silks=Silks(**DOOR_TAG['colours']),
    )
    label, width, height = SIZES['C6']
    return {'content': content, 'tag': layout_for_size(content, 'C6'), 'size_label': label,
            'width_mm': width, 'height_mm': height}


def flow(today):
    """The numbers of "See it working" by role (content.FLOW): Copper Comet's
    invoices for this month, split 60% and 40% between her owners. Livery is
    by the day, so the month's real number of days is used. Each share of
    these amounts is a whole penny."""
    days = calendar.monthrange(today.year, today.month)[1]
    start, end = today.replace(day=1), today.replace(day=days)
    period = f'{start.day} – {end.day} {end:%b %Y}'
    rate = Decimal('62.00')
    lines = [
        (f'Livery {_pounds(rate)} per day · {days} days', rate * days),
        ('Vet visit · lame left fore', Decimal('85.00')),
        ('Transport to Ludlow races', Decimal('60.00')),
    ]
    invoices = []
    for number, owner, share in (('INV00081', 'Olivia Reed', 60), ('INV00082', 'James Whitlock', 40)):
        rows = [(words, _pounds(amount), _pounds(amount * share / 100)) for words, amount in lines]
        total = sum(amount * share / 100 for _, amount in lines)
        invoices.append({'number': number, 'owner': owner, 'share': f'{share}%', 'rows': rows,
                         'total': _pounds(total)})
    # Olivia Reed's racing colours as her picture, as the app shows an owner
    # with colours (content.DOOR_TAG: royal blue, white chevron, red sleeves).
    from django.utils.safestring import mark_safe
    from racing.silks import Silks, token_svg

    from .content import DOOR_TAG

    silks = mark_safe(token_svg(Silks(**DOOR_TAG['colours']), prefix='fl-olivia'))  # nosec B308 B703
    return {'period': period, 'invoices': invoices, 'today': today, 'silks': silks}
