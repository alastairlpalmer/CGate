"""The example yard on the Home page: the invoice in the hero
(marketing/_hero_flow.html). Every name and number is made up.

The invoice is for last month, so the page never looks old
(docs/MARKETING_SITE_PLAN.md, F9): its livery uses that month's real
number of days. The Home view calls home(today) for each request.

GRANDPARENTS is for tools/demo_videos/seed_demo.py: the pedigrees of the
demo videos' yard.
"""

from datetime import timedelta
from decimal import Decimal

YARD_NAME = 'Hill Farm Livery'

# The hero's invoice: Pip, a mare on full livery, owned by Sarah Jones,
# with two extra charges last month.
HERO_INVOICE = {
    'number': 'INV00216', 'owner': 'Sarah Jones', 'horse': 'Pip', 'rate': 'Full livery', 'daily': Decimal('20.00'),
    'extras': [('Farrier: shod all round', Decimal('95.00')), ('Wormer', Decimal('12.50'))],
}

# The hero's dashboard: the example yard as the app's dashboard shows it,
# with the same names (core/dashboard/metrics.py, partials/dashboard/).
# The figures are invented. "week" is (days from today, what, which horses).
HERO_DASHBOARD = {
    'metrics': [('On today', '24'), ('Health due', '3'), ('Unbilled', '£486.50')],
    'week': [(0, 'Farrier', 'Bramble, Otis'), (1, 'Flu vaccination', 'Maple'), (3, 'Worm egg count', '4 horses')],
    'invoices': 24,
}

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
    return {'hero_invoice': {
        'number': HERO_INVOICE['number'], 'owner': HERO_INVOICE['owner'], 'horse': HERO_INVOICE['horse'],
        'month': f'{last_end:%B}', 'yard': YARD_NAME,
        'lines': [(f"{HERO_INVOICE['rate']}, {days} days", _pounds(livery))]
        + [(what, _pounds(cost)) for what, cost in extras],
        'total': _pounds(livery + sum(cost for _what, cost in extras)),
    }, 'hero_dashboard': {
        'yard': YARD_NAME,
        'metrics': HERO_DASHBOARD['metrics'],
        'week': [(_day_label(today, ahead), what, who) for ahead, what, who in HERO_DASHBOARD['week']],
        'invoices': HERO_DASHBOARD['invoices'], 'month': f'{last_end:%B}',
    }}


def _day_label(today, ahead):
    """Today, Tomorrow, then the short day name (Thu)."""
    if ahead == 0:
        return 'Today'
    if ahead == 1:
        return 'Tomorrow'
    return f'{today + timedelta(days=ahead):%a}'
