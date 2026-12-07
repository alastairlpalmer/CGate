"""The example yard on the Home page: the hero's horses and "See it working".

Every name and number is made up. The dates move with today, so the page
never looks old (docs/MARKETING_SITE_PLAN.md, F9). A date here is either a
number of days before today (0 is today; a negative number is after
today), or ('m', day): that day of last month. The invoices are for last
month, and their sums use its real number of days.

home(today) gives the dated copy of everything; the Home view calls it for
each request. The hero cards, the demo's lists, its invoices and its map
all come from the same horses here, so they agree.
tools/demo_videos/seed_demo.py makes the same horses in a real database.
"""

import copy
from calendar import monthrange
from datetime import timedelta
from decimal import Decimal

DAILY = {'Grass livery': Decimal('6.00'), 'Full livery': Decimal('20.00')}
YARD_NAME = 'Hill Farm Livery'

# The five horses. "timeline" and "due" are for the hero card; "arrived"
# is when the horse came to the yard.
HORSES = [
    {'key': 'bramble', 'name': 'Bramble', 'desc': 'Chestnut gelding · 12 yrs · 16.1hh', 'coat': '#9A4A22',
     'weight': '565 kg', 'sire': 'Brigadoon', 'dam': 'Hazel Wood', 'shares': [('Tom Hart', 100)],
     'age': '12yo', 'colour': 'Chestnut', 'sex': 'Gelding', 'rate': 'Grass livery', 'location': 'Top Field',
     'place': 'Top Field', 'light': False, 'arrived': 630,
     'timeline': [('Moved to Top Field', 0), ('Worm egg count: low', 21), ('Farrier: trim', 34)],
     'due': ('Dentist due', -41)},
    {'key': 'duke', 'name': 'Duke', 'desc': 'Grey gelding · 15 yrs · 16.3hh', 'coat': '#8C8F94',
     'weight': '610 kg', 'sire': 'Silver Duke', 'dam': 'Moonlight', 'shares': [('Amy Cole', 50), ('Ben Cole', 50)],
     'age': '15yo', 'colour': 'Grey', 'sex': 'Gelding', 'rate': 'Full livery', 'location': 'Barn A',
     'place': 'Barn A, stall 2', 'light': True, 'arrived': 1046,
     'timeline': [('Dentist: routine', 2), ('Farrier: shod', 24), ('Flu and tetanus', 75)],
     'due': ('Farrier due', -1)},
    {'key': 'pip', 'name': 'Pip', 'desc': 'Bay mare · 9 yrs · 15.2hh', 'coat': '#6B3A1F',
     'weight': '520 kg', 'sire': 'Dun Harley', 'dam': 'Mistral Lady', 'shares': [('Sarah Jones', 100)],
     'age': '9yo', 'colour': 'Bay', 'sex': 'Mare', 'rate': 'Full livery', 'location': 'Barn A',
     'place': 'Barn A, stall 3', 'light': False, 'arrived': 196,
     'timeline': [('Farrier: shod all round', ('m', 12)), ('Wormer', ('m', 3)), ('Flu and tetanus', 365)],
     'due': ('Flu jab due', 0)},
    {'key': 'maple', 'name': 'Maple', 'desc': 'Dun mare · 6 yrs · 15.0hh', 'coat': '#B98A4E',
     'weight': '480 kg', 'sire': 'Golden Oak', 'dam': 'Sycamore', 'shares': [('Raj Patel', 60), ('Priya Patel', 40)],
     'age': '6yo', 'colour': 'Dun', 'sex': 'Mare', 'rate': 'Grass livery', 'location': 'Top Field',
     'place': 'Top Field', 'light': True, 'arrived': 82,
     'timeline': [('Moved to Top Field', 0), ('Vet visit: lameness check', 8), ('Weight recorded', 22)],
     'due': ('Vet recheck', -6)},
    {'key': 'otis', 'name': 'Otis', 'desc': 'Black gelding · 7 yrs · 17.0hh', 'coat': '#2A2622',
     'weight': '640 kg', 'sire': 'Night Watch', 'dam': 'Ebony Rose', 'shares': [('Claire Moss', 100)],
     'age': '7yo', 'colour': 'Black', 'sex': 'Gelding', 'rate': 'Grass livery', 'location': 'Long Meadow',
     'place': 'Long Meadow', 'light': False, 'arrived': ('m', 2),
     'timeline': [('Flu and tetanus', 2), ('Arrived at the yard', ('m', 2))],
     'due': ('Worming due', -8)},
]
for _horse in HORSES:
    _horse['coowned'] = len(_horse['shares']) > 1
    _horse['owner_line'] = ', '.join(name for name, _share in _horse['shares'])
    _horse['rate_label'] = f"{_horse['rate']} · £{DAILY[_horse['rate']]}/day"

# The pedigree of each horse: sire, dam, then the sire's sire and dam and
# the dam's sire and dam.
GRANDPARENTS = {
    'bramble': ('Brigadoon', 'Hazel Wood', 'Highland Mist', 'Glen Rosa', 'Oak Ridge', 'Fern Hollow'),
    'duke': ('Silver Duke', 'Moonlight', 'Grey Baron', 'Duchess Ann', 'Night Owl', 'Luna Bay'),
    'pip': ('Dun Harley', 'Mistral Lady', 'Harley Star', 'Dunmore Belle', 'West Wind', 'Lady Grace'),
    'maple': ('Golden Oak', 'Sycamore', 'Sunny Acre', 'Goldie', 'Woodland Way', 'Silver Birch'),
    'otis': ('Night Watch', 'Ebony Rose', 'Dark Knight', 'Watchful', 'Black Tulip', 'Rosebay'),
}
BREEDING = {
    'pip': [('Covered by Kilbrook Star', 225), ('Scanned in foal', 207), ('Foal due', 225 - 340)],
    'maple': [('Covered by Golden Ember', 205), ('Scanned: not in foal', 187)],
}

# Last month's invoices: number, owner, the horse and the owner's share,
# the extra charges (words, day of last month, amount), status, sent to Xero.
INVOICES = [
    ('INV00216', 'Sarah Jones', 'pip', 100, [('Farrier: shod all round', 12, '95.00'), ('Wormer', 3, '12.50')], 'Paid', True),
    ('INV00215', 'Amy Cole', 'duke', 50, [], 'Sent', True),
    ('INV00214', 'Ben Cole', 'duke', 50, [], 'Sent', True),
    ('INV00213', 'Tom Hart', 'bramble', 100, [], 'Paid', True),
    ('INV00212', 'Claire Moss', 'otis', 100, [], 'Draft', False),
]
OWNERS = [('sarah', 'Sarah Jones'), ('tom', 'Tom Hart'), ('amy', 'Amy Cole'),
          ('ben', 'Ben Cole'), ('raj', 'Raj Patel'), ('claire', 'Claire Moss')]

# The yard map, drawn in a 520 x 340 box. Usage words as in the app
# (core.models.Location.Usage). Area as the app works it out from the
# drawn boundary (hectares). "since" is the start of a field's rest.
FIELDS = [
    {'key': 'top', 'name': 'Top Field', 'path': 'M20 30 190 20 200 120 24 132Z', 'lx': 40, 'ly': 58,
     'usage': 'Horses', 'area': '2.1', 'capacity': 6, 'horses': ['Bramble', 'Maple'],
     'dots': [(95, 112), (130, 96)]},
    {'key': 'meadow', 'name': 'Long Meadow', 'path': 'M190 20 360 26 356 112 200 120Z', 'lx': 210, 'ly': 52,
     'usage': 'Mixed grazing', 'area': '1.8', 'capacity': 4, 'horses': ['Otis', 'Rosa', 'Jet', 'Willow'],
     'dots': [(225, 96), (260, 104), (295, 90), (330, 100)]},
    {'key': 'hay', 'name': 'Hay Field', 'path': 'M360 26 500 40 496 150 356 112Z', 'lx': 376, 'ly': 58,
     'usage': 'Hay', 'area': '2.6', 'capacity': 0, 'horses': [], 'since': ('Shut up for hay since', 236),
     'dots': []},
    {'key': 'bottom', 'name': 'Bottom Paddock', 'path': 'M24 132 200 120 206 228 30 238Z', 'lx': 42, 'ly': 160,
     'usage': 'Horses', 'area': '1.2', 'capacity': 3, 'horses': ['Hector', 'Bonnie'],
     'dots': [(80, 205), (130, 200)]},
    {'key': 'mare', 'name': 'Mare Paddock', 'path': 'M200 120 356 112 360 210 206 228Z', 'lx': 218, 'ly': 150,
     'usage': 'Horses', 'area': '1.4', 'capacity': 4, 'horses': ['Clover', 'Daisy', 'Fern', 'Hazel'],
     'dots': [(232, 200), (268, 196), (300, 186), (332, 198)]},
    {'key': 'winter', 'name': 'Winter Field', 'path': 'M356 112 496 150 490 300 372 300 360 210Z', 'lx': 382, 'ly': 176,
     'usage': 'Rested', 'area': '2.3', 'capacity': 6, 'horses': [], 'since': ('Resting since', 53),
     'dots': []},
]
for _field in FIELDS:
    # The capacity ring (marketing/_location_card.html): 88 is its length.
    _field['dash'] = round(88 * len(_field['horses']) / _field['capacity'], 1) if _field['capacity'] else 0

TABS = [
    ('dashboard', 'Dashboard', 'manager'),
    ('horses', 'Horses', 'horses'),
    ('maps', 'Locations', 'locations'),
    ('owners', 'Owners', 'owners'),
    ('invoicing', 'Invoices', 'invoicing'),
]
# The app's side bar (templates/base.html): its three areas, Yard, Manage
# and Office, in its order and words. The first key of an item is the tab
# that lights it. An icon is from the app's set (includes/_icons.html), or
# "mk-" and a name from marketing/_icon.html where the app draws its own.
NAV = [
    ('', [('dashboard', 'Dashboard', 'calendar')]),
    ('Yard', [('horses', 'Horses', 'horse'), ('maps', 'Locations', 'fence'), ('health', 'Health', 'stethoscope'),
              ('feed', 'Feed', 'hay')]),
    ('Manage', [('training', 'Training', 'stopwatch'), ('breeding', 'Breeding', 'foal')]),
    ('Office', [('owners', 'Owners', 'mk-owners'), ('invoicing', 'Invoices', 'document'), ('charges', 'Charges', 'pound'),
                ('staff', 'Staff', 'mk-staff')]),
]
# A horse page's own tabs in the demo.
HORSE_TABS = [('overview', 'Overview'), ('timeline', 'Timeline'), ('breeding', 'Breeding')]


def _short(day):
    return f'{day.day} {day:%b}'


def _long(day):
    return f'{day.day} {day:%b %Y}'


def _pounds(amount):
    return f'£{amount:,.2f}'


def _stay(arrived, today):
    """'1 year 8 months on site', '6 months on site', '3 weeks on site'."""
    months = (today.year - arrived.year) * 12 + today.month - arrived.month - (today.day < arrived.day)
    years, months = divmod(months, 12)
    if years:
        words = [f"{years} year{'s' if years > 1 else ''}"] + ([f"{months} month{'s' if months > 1 else ''}"] if months else [])
        return ' '.join(words) + ' on site'
    if months:
        return f"{months} month{'s' if months > 1 else ''} on site"
    weeks = max(1, (today - arrived).days // 7)
    return f"{weeks} week{'s' if weeks > 1 else ''} on site"


def home(today):
    """Everything the Home page shows of the example yard, dated from ``today``."""
    month_start = today.replace(day=1)
    last_end = month_start - timedelta(days=1)
    last_start = last_end.replace(day=1)

    def when(spec):
        if isinstance(spec, tuple):
            return last_start.replace(day=min(spec[1], monthrange(last_start.year, last_start.month)[1]))
        return today - timedelta(days=spec)

    def ago(spec):
        day = when(spec)
        return 'Today' if day == today else _short(day)

    horses = copy.deepcopy(HORSES)
    by_key = {horse['key']: horse for horse in horses}
    arrived = {horse['key']: when(horse['arrived']) for horse in horses}

    # Last month's livery for one horse: the days it was on the yard.
    def livery(horse):
        first = max(last_start, arrived[horse['key']])
        days = (last_end - first).days + 1
        words = f"{horse['rate']} £{DAILY[horse['rate']]} per day - {days} days ({_short(first)} to {_long(last_end)})"
        return words, DAILY[horse['rate']] * days

    invoices = []
    for number, owner, key, share, extras, status, xero in INVOICES:
        horse = by_key[key]
        words, amount = livery(horse)
        share_text = f' ({share:.2f}% share)' if share != 100 else ''
        lines = [(horse['name'], f'{share:.2f}% share' if share != 100 else '', words + share_text,
                  (amount * share / 100).quantize(Decimal('0.01')))]
        for what, day, cost in extras:
            lines.append((horse['name'], '', f'{what} ({_short(when(("m", day)))})', Decimal(cost)))
        total = sum(line[3] for line in lines)
        invoices.append({
            'key': f'inv{number[-1]}', 'number': number, 'owner': owner, 'email': owner.split()[0].lower() + '@example.com',
            'total': _pounds(total), 'total_value': total, 'status': status, 'xero': xero,
            'paid': _pounds(total if status == 'Paid' else 0), 'due': _pounds(0 if status == 'Paid' else total),
            'lines': [(name, share_words, item, _pounds(value)) for name, share_words, item, value in lines],
        })

    # The hero's invoice (marketing/_hero_flow.html): the demo's first one,
    # with each line as short as a small card needs.
    number, owner, key, _share, extras, _status, _xero = INVOICES[0]
    first_day = max(last_start, arrived[key])
    hero_invoice = {
        'number': number, 'owner': owner, 'horse': by_key[key]['name'], 'month': f'{last_start:%B}',
        'yard': YARD_NAME, 'total': invoices[0]['total'],
        'lines': [(f"{by_key[key]['rate']}, {(last_end - first_day).days + 1} days", invoices[0]['lines'][0][3])]
        + [(what, _pounds(Decimal(cost))) for what, _day, cost in extras],
    }

    for horse in horses:
        horse['arrived_on'] = arrived[horse['key']]
        horse['arrived'] = _long(horse['arrived_on'])
        horse['stay'] = _stay(horse['arrived_on'], today)
        horse['timeline'] = [(event, ago(spec)) for event, spec in horse['timeline']]
        words, day = horse['due']
        due_day = when(day)
        horse['due'] = f"{words} {'today' if due_day == today else 'tomorrow' if due_day == today + timedelta(days=1) else _short(due_day)}"
        # The hero card's invoice: the whole horse, all owners, as the demo's invoices say.
        own = [inv for inv in invoices if inv['lines'][0][0] == horse['name']]
        total = sum(inv['total_value'] for inv in own) if own else livery(horse)[1]
        status = own[0]['status'] if own else 'Sent'
        split = ', split ' + ':'.join(str(share) for _name, share in horse['shares']) if horse['coowned'] else ''
        horse['invoice'] = f"{last_start:%B} £{total:,.2f}".replace('.00', '') + f'{split} · {status}'
        sire, dam, ss, sd, ds, dd = GRANDPARENTS[horse['key']]
        horse['pedigree'] = {'sire': sire, 'dam': dam, 'ss': ss, 'sd': sd, 'ds': ds, 'dd': dd}
        horse['breeding'] = [(what, _long(when(spec))) for what, spec in BREEDING.get(horse['key'], [])]
        given = when(51)
        full = [
            ('Weight', 'Weight recorded', horse['weight'], today),
            ('Farrier', 'Farrier visit', 'Shod all round', when(('m', 12))),
            ('Vaccination', 'Flu and tetanus', f'Next due {_long(given + timedelta(days=365))}', given),
            ('Move', 'Moved to ' + horse['location'], 'Placement updated', when(56)),
            ('Dentist', 'Dentist: routine', 'No issues found', when(113)),
            ('Worming', 'Worm egg count', 'Low: no dose needed', when(132)),
        ]
        # Nothing from before the horse came; then the arrival, last.
        full = sorted((row for row in full if row[3] >= horse['arrived_on']), key=lambda row: row[3], reverse=True)
        full.append(('Arrived', 'Arrived at the yard', horse['rate_label'], horse['arrived_on']))
        horse['timeline_full'] = [(kind, title, detail, 'Today' if day == today else _short(day))
                                  for kind, title, detail, day in full]

    # The owners demo: an owner's page, and the invoice it makes for last month.
    owners = []
    for key, name in OWNERS:
        own_horses, lines, total = [], [], Decimal('0')
        for horse in horses:
            for owner, share in horse['shares']:
                if owner != name:
                    continue
                words, amount = livery(horse)
                share_text = f' ({share:.2f}% share)' if share != 100 else ''
                part = (amount * share / 100).quantize(Decimal('0.01'))
                own_horses.append({'name': horse['name'], 'share': share, 'location': horse['location'],
                                   'details': f"{horse['age']} {horse['colour']} {horse['sex']}"})
                lines.append({'horse': horse['name'] + share_text, 'item': words + share_text, 'amount': _pounds(part)})
                total += part
        owners.append({'key': key, 'name': name, 'initial': name[0], 'email': name.split()[0].lower() + '@example.com',
                       'horses': own_horses, 'lines': lines, 'total': _pounds(total), 'outstanding': '£0.00',
                       'last_payment': _short(when(('m', 3))), 'number': 'INV00217'})

    fields = copy.deepcopy(FIELDS)
    for field in fields:
        if 'since' in field:
            words, days = field.pop('since')
            field['note'] = f'{words} {_short(when(days))}'

    open_invoices = [inv for inv in invoices if inv['status'] != 'Paid']
    outstanding = sum(inv['total_value'] for inv in open_invoices)
    return {
        'hero_horses': horses, 'hero_invoice': hero_invoice,
        'showcase_tabs': TABS, 'showcase_nav': NAV, 'horse_tabs': HORSE_TABS,
        'showcase_fields': fields, 'showcase_invoices': invoices, 'showcase_owners': owners,
        'showcase_stats': [
            ('Horses', '22', '18 owners'), ('Capacity', '22/32', '1 resting'), ('Notifications', '3', 'Need action'),
            ('Outstanding', _pounds(outstanding), f'{len(open_invoices)} invoices'),
        ],
        'showcase_week': [
            ('Today', f'{today:%a} {_short(today)}',
             [('Pip', 'Vaccination · Flu and tetanus · Barn A', 'Record vaccination', False)]),
            ('Tomorrow', f'{when(-1):%a} {_short(when(-1))}', [('Farrier', '3 horses · Barn A', 'Record for 3', True)]),
            (f'{when(-4):%A}', f'{when(-4):%a} {_short(when(-4))}',
             [('Vaccination · Flu and tetanus', '2 horses · Top Field', 'Record for 2', True)]),
        ],
        'showcase_timeline': [
            (f'{today:%a} {_short(today)}', [([('Bramble', '#9A4A22'), ('Maple', '#B98A4E')], 'Moved to Top Field'),
                                             ([('Rosa', '#7A4A2B')], 'Farrier · trim')]),
            (f'{when(2):%a} {_short(when(2))}', [([('Duke', '#8C8F94')], 'Dentist · routine'),
                                                 ([('Otis', '#2A2622')], 'Flu and tetanus')]),
        ],
        'demo_today': f'{today:%A} {today.day} {today:%B}',
        'period_label': f'{_short(last_start)} – {_long(last_end)}',
        'period_start_input': f'{last_start:%d/%m/%Y}',
        'period_end_input': f'{last_end:%d/%m/%Y}',
        'invoiced_label': _pounds(sum(inv['total_value'] for inv in invoices)),
        'outstanding_label': _pounds(outstanding),
    }
