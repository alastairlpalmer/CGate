"""The words and prices on the marketing pages, in one place to edit.

Prices: one price a month for each size of yard (BANDS), and every yard
gets every feature (docs/PRICING_PROPOSAL.md, Option A, chosen on
8 December 2026). All prices exclude VAT.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

# The app's three areas (the side bar of templates/base.html). The Home page
# and the feature pages group the features by area, in the app's words, so
# a visitor finds the same names in the app.
AREAS = [
    {'key': 'yard', 'name': 'Yard', 'icon': 'horses',
     'outcome': 'Know where every horse is, and what it\'s due.',
     'line': 'Track every horse\'s moves, health and feed as it happens, so nothing is missed and the office has '
             'the facts.'},
    {'key': 'manage', 'name': 'Manage', 'icon': 'training',
     'line': 'Training and breeding, for yards that do more than livery.'},
    {'key': 'office', 'name': 'Office', 'icon': 'invoicing',
     'outcome': 'Bill every owner correctly, with less admin.',
     'line': 'Bill every owner correctly with less admin. Extras come in from the yard, the office checks them, '
             'and the month\'s invoices are made from the records.'},
]
_AREA_NAMES = {area['key']: area['name'] for area in AREAS}

# The features, in groups. Each group is in one area, and every yard gets
# every group (BANDS). Training and Breeding (the Manage area) are coming
# soon (COMING, below). Each group has an anchor (#key) on the pages that
# show it.
GROUPS = [
    {'key': 'horses', 'area': 'yard', 'icon': 'horses', 'title': 'Horses',
     'line': 'Passport, photos, owners and each horse\'s history.',
     'points': ['Horse records and passports', 'Photos and documents', 'Age, colour, breeding and weight',
                'Each horse\'s history on a timeline', 'Arrivals and departures']},
    {'key': 'health', 'area': 'yard', 'icon': 'health', 'title': 'Health, farrier and vet',
     'line': 'Vaccinations, worming, farrier, vet and dentist, with a due list for the yard.',
     'points': ['Vaccinations and worming', 'Farrier visits and next due dates', 'Vet visits, with the reason and cost',
                'Dentist and worm egg counts', 'A due list for the whole yard', 'Email reminders to owners']},
    {'key': 'feed', 'area': 'yard', 'icon': 'feed', 'title': 'Feed',
     'line': 'What goes out to each field, and what\'s in stock.',
     'points': ['Feed for each field', 'Feed stock', 'Feed charged to owners']},
    {'key': 'maps', 'area': 'yard', 'icon': 'locations', 'title': 'Fields and stables',
     'line': 'A map of your fields and stables, with who\'s in each.',
     'points': ['A map of your fields, with who\'s in each', 'Stables, barns and fields', 'Turnout and field rest',
                'Every move on record']},
    {'key': 'owners', 'area': 'office', 'icon': 'owners', 'title': 'Owners',
     'line': 'Owners and co-owners, with their horses and contact details.',
     'points': ['Owners and co-owner shares', 'Each owner\'s horses on their record', 'Contact details and notes']},
    {'key': 'staff', 'area': 'office', 'icon': 'staff', 'title': 'Staff',
     'line': 'Logins, the week\'s rota, hours and holiday.',
     'points': ['People, emergency contacts and certificates', 'The week\'s rota', 'Hours and holiday',
                'A login for each person, with access to suit their job']},
    {'key': 'invoicing', 'area': 'office', 'icon': 'invoicing', 'title': 'Invoices and payments',
     'line': 'Monthly invoices made from your records, with payments and statements.',
     'points': ['Monthly invoices made from your records', 'Extras and co-owner splits',
                'Payments, credit notes and statements', 'Aged debtors and a finance overview']},
    {'key': 'charges', 'area': 'office', 'icon': 'check', 'title': 'Extras, checked by the office',
     'line': 'Staff add extras from the yard, and the office checks them before they\'re billed.',
     'points': ['Staff add extras from the yard', 'The office approves them before they\'re billed',
                'Extras for one horse or a whole group']},
    {'key': 'xero', 'area': 'office', 'icon': 'xero', 'title': 'Xero link',
     'line': 'Invoices go to Xero, and payments in Xero are marked paid in Cgate.',
     'points': ['Invoices sent to Xero', 'Owners matched to Xero contacts', 'Payments in Xero marked paid in Cgate']},
]
for _group in GROUPS:
    _group['area_name'] = _AREA_NAMES[_group['area']]

# In every yard's price: shown once, under the bands.
TRIAL_DAYS = 30
NOTICE = '1 month'
EVERY_YARD = {'key': 'support', 'icon': 'security', 'title': 'Included for every yard',
              'points': ['Set up with you', 'Your data moved in for you', 'Help for as long as you use Cgate',
                         'A login for each member of staff', 'Phone, tablet and computer',
                         'Search for any horse or owner', 'Two-step sign-in', 'Backed up every day',
                         'Export your data at any time']}

# The Manage area: not out yet. When they are out, they are in every
# yard's price too. A build partner uses them first and helps shape them.
COMING = [
    {'key': 'training', 'icon': 'training', 'name': 'Training', 'status': 'Coming very soon',
     'line': 'Plan and record the work for each horse and rider.',
     'points': ['A training log for each horse', 'Riders and work types', 'Work charged to the owner']},
    {'key': 'breeding', 'icon': 'breeding', 'name': 'Breeding', 'status': 'Coming very soon',
     'line': 'Coverings, scans, foaling and pedigree, for studs.',
     'points': ['Coverings and scans', 'Foaling dates', 'A pedigree tree for each horse']},
]
_COMING = {item['key']: item for item in COMING}

# Every feature group, for checks (tests).
FEATURES = GROUPS + [EVERY_YARD]


def areas():
    """The three areas, each with its feature groups (Manage: what is coming)."""
    return [{**area, 'groups': [group for group in GROUPS if group['area'] == area['key']],
             'coming': COMING if area['key'] == 'manage' else []} for area in AREAS]


# A feature page for each area: /features/yard/ and so on (views.feature).
# The title and description are what a search engine shows.
AREA_PAGES = {
    'yard': {'title': 'Livery yard records: horses, fields, health and feed | Cgate',
             'description': 'Every horse on record, where it grazes, what is due for health, and feed by the field. '
                            'See the Yard area of Cgate working.',
             'heading': 'Know where every horse is, and what it\'s due',
             'og_image_alt': 'Cgate: every horse, field and health job. The Locations screen, in an example yard.',
             'cta_title': 'See your own horses in Cgate'},
    'manage': {'title': 'Training and breeding records for a yard | Cgate',
               'description': 'Training lots, the week\'s work, mares and coverings. Training and Breeding are coming '
                              'very soon, in every yard\'s price. Join as a build partner and use them first.',
               'heading': 'Training and Breeding, coming very soon',
               'og_image_alt': 'Cgate: Training and Breeding, coming very soon.',
               'cta_title': 'Help shape Training and Breeding',
               'cta_line': 'They\'re in every yard\'s price. Build partners use them first.',
               'cta_button': 'Join as a build partner'},
    'office': {'title': 'Livery invoicing, owners, charges and staff | Cgate',
               'description': 'Owners and what they owe, monthly invoices from your records, extras charged to the right '
                              'horse, and the staff rota. See the Office area of Cgate working.',
               'heading': 'Know what each owner owes, and bill it',
               'og_image_alt': 'Cgate: owners, invoices and charges. The Owners screen, in an example yard.',
               'cta_title': 'See a month\'s invoices from your own records'},
}

# The short films of the app (tools/demo_videos/), in an example yard with
# invented horses and people. Each is in one area. The steps and their
# times come from the film's captions file (marketing/videos.py). "shows"
# names the feature groups (or add-ons) that the film shows. "tab" is its
# name on the Home page. "quick" is its quick version for Home
# (tools/demo_videos/quick.py): how much faster, and the steps it keeps.
VIDEOS = [
    {'key': 'locations', 'area': 'yard', 'title': 'Locations', 'tab': 'Locations',
     'line': 'Every site and field on a map, and who\'s in each. Move a group of horses in one step, and record '
             'feed by the field.',
     'shows': ['maps', 'feed'],
     'quick': (1.3, ['See each field on the map', 'Who is in each field', 'Move a group in one step'])},
    {'key': 'horses', 'area': 'yard', 'title': 'Horses', 'tab': 'Horses',
     'line': 'Find a horse, open its record and add a vaccination. It\'s on the horse\'s timeline straight away.',
     'shows': ['horses', 'health'],
     'quick': (1.3, ['Open a horse beside the list', 'Step from horse to horse', 'Record a vaccination in two taps'])},
    {'key': 'health', 'area': 'yard', 'title': 'Health', 'tab': 'Health',
     'line': 'See what\'s due and what\'s overdue. Vet visits are logged with the reason and the cost, and injuries '
             'are followed up.',
     'shows': ['health'],
     'quick': (1.3, ['What\'s due, and what\'s overdue', 'Vet visits, with the reason and the cost',
                     'Injuries and conditions, followed up'])},
    {'key': 'arrival', 'area': 'yard', 'title': 'A horse comes back', 'tab': 'Arrivals',
     'line': 'When a horse comes back, its old record is still there. Log the arrival and it\'s back on the yard and '
             'on the owner\'s bill.',
     'shows': ['horses', 'invoicing'],
     'quick': (1.3, ['Log the arrival', 'Back on the yard and on the bill'])},
    # "soon": the features are not out, so the pages show a still under a
    # sand tint with "Coming very soon", not the film (_soon_still.html).
    {'key': 'training', 'area': 'manage', 'title': 'Training and Breeding', 'tab': 'Training', 'soon': True,
     'line': 'Plan each horse\'s work, lot by lot, and see the week at a glance. Keep every mare, covering and foal '
             'in one place.',
     'shows': ['training', 'breeding'],
     'quick': (1.6, ['The day and the week at a glance', 'Record a covering'])},
    {'key': 'office', 'area': 'office', 'title': 'Invoices', 'tab': 'Invoices',
     'line': 'Open an owner to see their horses, extras and invoices. Make the invoice from the month\'s records, and '
             'email it to the owner.',
     'shows': ['owners', 'invoicing'],
     'quick': (1.3, ['Made from the month\'s records', 'Send it', 'Emailed to the owner'])},
    {'key': 'charges', 'area': 'office', 'title': 'Charges and the rota', 'tab': 'Charges',
     'line': 'Add an extra to one horse or a whole group, and it goes on the next invoice. The video ends with the '
             'week\'s staff rota.',
     'shows': ['charges', 'staff'],
     'quick': (1.3, ['Charge one horse or many', 'It goes on the next invoice'])},
]
# The order of the tabs of "See it working" on Home: Locations first, as
# it is one of the biggest parts of the app. Training is not here: it is
# not out yet, and Home shows it as "Coming very soon".
HOME_VIDEOS = ['locations', 'horses', 'health', 'office', 'charges', 'arrival']
# The kinds of yard in the Home heading: "Software for <kind>". The word
# changes about every 2 seconds, round and round, with a button to pause it
# (js/marketing.js). Screen readers hear the whole list once.
HERO_YARDS = ['livery yards', 'racing yards', 'polo yards', 'studs', 'every yard']
# The same list as one sentence, for screen readers: "livery yards, racing yards, polo yards and studs".
HERO_YARDS_SAID = ', '.join(HERO_YARDS[:-2]) + ' and ' + HERO_YARDS[-2]
# The date the films were made, for search engines (views.feature).
VIDEOS_MADE = '2026-12-07'


def _shown(key):
    """A feature group, or a part that is coming, that a film shows."""
    if key in _COMING:
        return {'key': key, 'area': 'manage', 'title': _COMING[key]['name']}
    group = next(group for group in GROUPS if group['key'] == key)
    return {'key': key, 'area': group['area'], 'title': group['title']}


def area_page(key):
    """The words for one feature page, or None for an area that does not exist."""
    area = next((area for area in areas() if area['key'] == key), None)
    if area is None:
        return None
    films = [{**video, 'shows': [_shown(shown) for shown in video['shows']]}
             for video in VIDEOS if video['area'] == key]
    # The search pages about this area (TOPIC_PAGES), linked from it.
    topics = [{'slug': slug, 'heading': page['heading']} for slug, page in TOPIC_PAGES.items() if page['area'] == key]
    return {**area, **AREA_PAGES[key], 'videos': films, 'tabs': AREAS, 'topics': topics}

# The bands: one price a month for each size of yard, with every feature.
# "up_to" is the most horses in the band. Above the last band we agree a
# price with the yard. We count the horses on the yard on the 1st of each
# month (PRICING_FAQ).
BANDS = [
    {'key': 'small', 'name': 'Small yard', 'up_to': 15, 'price': Decimal('39')},
    {'key': 'medium', 'name': 'Medium yard', 'up_to': 40, 'price': Decimal('99')},
    {'key': 'large', 'name': 'Large yard', 'up_to': 80, 'price': Decimal('179')},
    {'key': 'very-large', 'name': 'Very large yard', 'up_to': 150, 'price': Decimal('279')},
]
# Pay for a year: 12 months for the price of YEAR_MONTHS_PAID.
YEAR_MONTHS_PAID = 10
EXAMPLE_HORSES = 20
# The slider on Pricing goes a little past the last band; the box takes any
# number. MAX_HORSES only stops nonsense input.
SLIDER_MAX = 200
MAX_HORSES = 100_000


def money(amount):
    """£39, £7.50, £1,200: no pence when the amount is whole (marketing prices)."""
    amount = Decimal(amount).quantize(Decimal('0.01'))
    return f'£{amount:,.0f}' if amount == amount.to_integral_value() else f'£{amount:,.2f}'


_low = 1
for _band in BANDS:
    _band['from'] = _low
    _band['horses_label'] = f"Up to {_band['up_to']} horses" if _low == 1 else f"{_low} to {_band['up_to']} horses"
    _band['price_label'] = money(_band['price'])
    _band['year_label'] = money(_band['price'] * YEAR_MONTHS_PAID)
    _low = _band['up_to'] + 1
# The most horses in a band, and the lowest price: "from £39 a month".
MOST_IN_A_BAND = BANDS[-1]['up_to']
FROM_PRICE = BANDS[0]['price_label']


def band_for(horses):
    """The band for a number of horses, or None above the last band."""
    return next((band for band in BANDS if horses <= band['up_to']), None)


def quote(horses):
    """The price for a yard of ``horses``.

    The Pricing page's script (js/marketing.js) picks the same band; the
    server does it again for the quote sent with a Contact message.
    """
    try:
        horses = max(1, min(int(horses), MAX_HORSES))
    except (TypeError, ValueError):
        horses = EXAMPLE_HORSES
    band = band_for(horses)
    return {'horses': horses, 'band': band, 'custom': band is None}


def quote_from_spec(spec):
    """A quote from "horses=22" (the Contact link), or None. Older links may
    also have a plan and add-ons: they no longer change the price."""
    from urllib.parse import parse_qs

    values = parse_qs(spec or '')
    if 'horses' not in values:
        return None
    return quote(values['horses'][0])


def quote_summary(q):
    """One line for the team's email and the admin."""
    if q['custom']:
        return f"{q['horses']} horses · more than {MOST_IN_A_BAND}: we agree a price"
    band = q['band']
    return (f"{q['horses']} horses · {band['name']} ({band['horses_label']}) · {band['price_label']} a month + VAT, "
            f"or {band['year_label']} a year")


PRICING_FAQ = [
    ('Can we try it first?',
     f'Yes. Ask us for a free {TRIAL_DAYS}-day trial. We\'ll set it up with your own horses and owners, so you see '
     'Cgate working on your yard before you decide.'),
    ('What do we get for the price?',
     'Every feature: horses, health, feed, fields and the map, owners, invoices, extras, Xero, staff and the rota. '
     'Training and Breeding too, when they\'re out. There are no add-ons.'),
    ('How do you count horses?',
     'We count the horses on your yard on the 1st of each month. If you\'re over your band for 2 months in a row, '
     'you move up. If you go under it, you move down the next month.'),
    ('How does billing work?',
     'One bill a month for your band, plus VAT. Or pay for a year, and get 2 months free. Set-up and moving your '
     'data in are included.'),
    ('Do you charge for each member of staff?',
     'No. The price is for the yard. Each member of staff can have their own login.'),
    (f'What if we have more than {MOST_IN_A_BAND} horses?',
     'We\'ll agree a price with you. Ask us, and tell us how many horses you have.'),
    ('How hard is it to get started?',
     'We do most of it. We set up your horses, owners, stables, fields, livery rates and staff logins with you, '
     'and you check everything before you go live.'),
    ('Do we have to type in all our data?',
     'No. We move your data in for you, from spreadsheets, another system or paper lists. You check it before you '
     'go live.'),
    ('What support do we get?',
     'We help with set-up, your first invoice run and any question after that, for as long as you use Cgate.'),
    ('Is there a contract? What if we want to leave?',
     f'There\'s no long contract. You pay month by month and can leave with {NOTICE}\'s notice. You can export '
     'your horses and owners at any time.'),
    ('Do the prices include VAT?',
     'No. All prices are plus VAT.'),
    ('Is our data safe?',
     'Every login can use two-step sign-in, your data is backed up every day, and only the people you give a '
     'login to can see it.'),
]

# Home page list: why a yard moves to Cgate (home.html, #about).
BELIEFS = [
    ('No extras go unbilled', 'Staff log the farrier, extra hay or a clip as it happens. The office checks it, and it '
                              'goes on the owner\'s next invoice.'),
    ('Month end in one go', 'The month\'s invoices are made from the records, emailed to each owner and sent to Xero. '
                            'No copying from a spreadsheet.'),
    ('Nothing slips past its date', 'A due list for vaccinations, worming, the farrier and the dentist, and an email to '
                                    'owners before a vaccination or the farrier is due.'),
    ('One set of records', 'Staff record on their phones in the yard, and the office sees it straight away. No '
                           'whiteboard, no retyping.'),
]

CONTACT_STEPS = [
    ('We read your message', 'One of us reads every message. No automated sales emails.'),
    ('We reply within 1 working day', 'By email. We\'ll answer your question, or find a time for a demo.'),
    ('Your demo', 'With your own horses and owners, at a time that suits you.'),
]

# The About page (/about/): how Cgate started, as a story, and how it fixes
# the same problems for other yards. The facts are the founder's (9 December
# 2026). No name, company or place yet: add them when they are given
# (docs/DESIGN_REVIEW.md, batch E).
ABOUT = {
    'heading': 'Built on our own farm, for yards like yours',
    'intro': 'Cgate did not start as a software idea. It started as a problem on our own farm.',
    # The story: (heading, paragraphs).
    'story': [
        ('It started on our own farm', [
            'We manage a farm across two locations. Horses move between the sites, and each site has its own '
            'fields, stables and staff. On any day, someone needs to know where a horse is, what it eats and what '
            'it is due.',
            'There are many owners and many horses, and almost every horse has its own feeding regime. Each one '
            'also has its own vaccination, worming and farrier dates. We kept track of all of it by hand.',
        ]),
        ('The admin behind every horse', [
            'Then there was the money. Every vet bill and every farrier visit was done by hand, and each one had '
            'to go on the right owner\'s bill. In a busy yard the paperwork waits, and an extra is easy to miss.',
            'The work with the horses was never the problem. The admin around it was.',
        ]),
        ('Pay someone, or build it', [
            'So we had a choice. We could pay someone to do the admin. Or we could build a system that does it '
            'for us, from the work that the yard already does.',
        ]),
    ],
    'quote': 'We chose to build it. That system is Cgate.',
    'pains_title': 'The problems we set out to fix',
    'pains_intro': 'We built Cgate around the problems we had. If you run a yard, you know them too.',
    # (the question a yard asks, how Cgate answers it)
    'pains': [
        ('Where is every horse?',
         'Every site, field and stable is in Cgate, with who is where. Staff move a horse, or a whole group, in '
         'one step, and the move stays on record.'),
        ('What does each horse need?',
         'Each horse has one record: its owners, its feed and its health dates. A due list shows what is due '
         'across the yard, and owners get a reminder by email.'),
        ('Has every job been billed?',
         'Staff record the vet, the farrier and the extras on their phones as the work happens. The office '
         'checks each one, and it goes on the right owner\'s next invoice.'),
        ('How long will month end take?',
         'The month\'s invoices are made from the records, emailed to each owner and sent to Xero. Nothing is '
         'typed twice.'),
    ],
    'work_title': 'How we work with you',
    'work': [
        'We know what it is like to change how a yard works, because we did it on our own farm. So we set Cgate '
        'up with you, and we move your data in from your spreadsheets or paper lists. Then we help you with your '
        'first invoice run, and with any question after it.',
        'Cgate is for livery, racing, polo and stud yards. Every yard gets every feature, at one price for its '
        'size.',
    ],
}

# The hero's example invoice on Home is in marketing/demo.py: its dates
# move with today. "See it working" on Home shows the quick videos
# (HOME_VIDEOS, below).


# Pages made for one search each (docs/MARKETING_SITE_PLAN.md, 3.4): a
# question a yard types into Google, answered by the part of the app that
# does it. Each has its own address, title, steps, video and questions.
# Every claim is true of the app today (xero_integration, invoicing).
# One line for the price, used on the search pages and guides.
_PRICE_LINE = (', '.join(f"{band['price_label']} up to {band['up_to']}" for band in BANDS[:-1])
               + f" and {BANDS[-1]['price_label']} up to {BANDS[-1]['up_to']} horses")
# The date of the last change to a search page's facts, shown on the page.
# Change it when a fact on the page changes (docs/AI_SEARCH_PLAN.md, part 3).
_CHECKED = date(2026, 12, 8)
# Optional parts of a search page (templates/marketing/topic.html):
#   steps_title  the heading over the steps (default "How it works")
#   checklist    numbered checks: (title, what to look for, what Cgate does)
#   compare      a table: (task, in a spreadsheet, in Cgate)
#   roles        two lists side by side, under roles_title (default "Who does what")
#   not_for      when Cgate is not the right choice
#   points       the list next to the price box
TOPIC_PAGES = {
    'xero-for-livery-yards': {
        'area': 'office', 'label': 'Xero',
        'title': 'Xero for livery yards: invoices and payments in sync | Cgate',
        'description': 'Send livery invoices from Cgate to Xero in one click. Each owner is a Xero contact, and payments '
                       'in Xero are matched back each night. From ' + FROM_PRICE + ' a month.',
        'heading': 'Xero for livery yards',
        'intro': 'Cgate is not accounting software. It does the yard\'s side: horses, owners and what each owes. '
                 'It makes the invoices and keeps Xero up to date, so your accounts stay in Xero and nothing is '
                 'typed twice.',
        # Who does what: Cgate is the yard's side; Xero stays the accounts.
        'roles': [
            ('Cgate: the yard\'s side', ['Horses, owners and co-owners, with contacts and notes',
                                          'What each owner owes, and why: livery days, extras and shares',
                                          'Charges from the yard, checked by the office',
                                          'Invoices made and emailed to each owner',
                                          'Reminders when an invoice is overdue']),
            ('Xero: your accounts', ['Your ledger and your bank',
                                     'Payments matched to your bank',
                                     'VAT returns',
                                     'Reports for you and your accountant']),
        ],
        'steps': [
            ('Cgate makes the invoices', 'From the livery days, the extras and each co-owner\'s share.'),
            ('They go to Xero', 'Send one invoice, or the whole month at once. Each owner is matched to a Xero '
                                'contact, or a new contact is made.'),
            ('Payments come back', 'Each night Cgate checks Xero. A paid invoice is marked paid in Cgate, and its '
                                   'overdue reminders stop.'),
        ],
        'points_title': 'What the Xero link does',
        'points': ['Invoices sent to Xero, one at a time or the whole month', 'Owners matched to Xero contacts, or new '
                   'contacts made', 'Payments in Xero matched back to Cgate each night', 'Overdue reminders stop when '
                   'Xero shows an invoice paid', 'An invoice voided in Xero is cancelled in Cgate'],
        'videos': ['office'],
        'faq': [
            ('Is Cgate accounting software?', 'No. Cgate does the yard\'s side: horses, owners and what each owes, '
                                              'charges, invoices and reminders. Your accounts stay in Xero. Cgate keeps '
                                              'Xero up to date, so the office does not type anything twice.'),
            ('Do we need Xero to use Cgate?', 'No. Cgate makes and emails the invoices without Xero. The Xero '
                                              'link is for yards that keep their accounts in Xero.'),
            ('Does the Xero link cost more?', f'No. Every yard gets every feature, the Xero link too: {FROM_PRICE} a '
                                              'month for up to 15 horses, plus VAT.'),
            ('Who sends the invoice to the owner?', 'Cgate emails it to each owner, from your yard. The same invoice '
                                                    'is in Xero, for your accounts.'),
            ('Do we send each invoice to Xero by hand?', 'No. Send one invoice, or tick the whole month and send them '
                                                         'all at once.'),
            ('What happens when an owner pays?', 'Each night Cgate checks Xero. When Xero shows an invoice paid, '
                                                 'Cgate marks it paid and stops its reminders.'),
            ('Does Cgate work with QuickBooks or Sage?', 'Not today. Cgate works with Xero only.'),
        ],
        'og_image_alt': 'Cgate: Xero for livery yards. The Owners screen, in an example yard.',
        'updated': _CHECKED,
        'cta_title': 'See an invoice go from Cgate to Xero',
    },
    'livery-yard-invoicing': {
        'area': 'office', 'label': 'Invoicing',
        'title': 'Livery yard invoicing software: monthly invoices in one click | Cgate',
        'description': 'Make every owner\'s monthly livery invoice from your records in one click: livery days, '
                       'extras and co-owner shares. Email each owner, and send them to Xero. From ' + FROM_PRICE + ' a month.',
        'heading': 'Livery yard invoicing',
        'intro': 'Each month\'s invoices come from what the yard already records: livery days, extras and co-owner '
                 'shares. Make the month\'s invoices in one go, then email them to owners.',
        'steps': [
            ('Record the month', 'Cgate counts each horse\'s days on the yard at its livery rate. Staff add extras, such '
                                 'as a farrier visit, and the office approves them.'),
            ('Make the invoices', 'Cgate makes each owner\'s invoice for the month in one click. Co-owners each get an '
                                  'invoice for their share.'),
            ('Send them', 'Cgate emails each owner, and sends the invoices to Xero if you use it. Payments, credit '
                          'notes and owner statements are in Cgate too.'),
        ],
        'points_title': 'What you get with invoicing',
        'points': next(group for group in GROUPS if group['key'] == 'invoicing')['points']
        + next(group for group in GROUPS if group['key'] == 'charges')['points'],
        'videos': ['office', 'charges'],
        'faq': [
            ('How are livery days counted?', 'From each horse\'s placement: the days it was on the yard that month, '
                                             'at its rate. A horse that came mid-month pays from the day it came.'),
            ('Can co-owners get their own invoices?', 'Yes. Each co-owner gets an invoice for their share.'),
            ('Can we add one-off extras?', 'Yes. Add a charge to one horse or to many, and it goes on the next invoice. '
                                           'The office approves the charges that staff add.'),
            ('Do owners get reminders?', 'Yes. Cgate emails an owner when an invoice is overdue.'),
            ('Is Cgate accounting software?', 'No. Cgate makes and sends the yard\'s invoices and follows them up. '
                                              'Your accounts stay in your accounting software. With Xero, Cgate keeps it '
                                              'up to date.'),
            ('Do we need Xero?', 'No. Cgate makes, sends and follows up invoices without it. The Xero link is there if '
                                 'your accounts are in Xero.'),
            ('Does invoicing cost more?', f'No. Every yard gets every feature: {_PRICE_LINE} a month, plus VAT.'),
        ],
        'og_image_alt': 'Cgate: livery yard invoicing. The Charges screen, in an example yard.',
        'updated': _CHECKED,
        'cta_title': 'See a month\'s invoices from your own records',
    },
    # Guides (docs/AI_SEARCH_PLAN.md, part 3): the questions a yard asks
    # before it buys, answered honestly, Cgate's limits included.
    'how-to-choose-livery-yard-software': {
        'area': 'yard', 'label': 'Buyer\'s guide',
        'title': 'How to choose livery yard software: 10 checks for UK yards | Cgate',
        'description': 'What livery yard software must do, in 10 checks: horse records, health reminders, fields, '
                       'extras, invoices, Xero, staff, phone, price and moving your data. And when Cgate is not '
                       'the right choice.',
        'heading': 'How to choose livery yard software',
        'intro': 'The right software saves the office hours at month end and stops extras going unbilled. Use '
                 'these 10 checks to compare products, including ours.',
        'steps_title': 'How to choose',
        'steps': [
            ('Write down your week', 'List what the yard records each week: horses, health jobs, fields, extras and '
                                     'staff hours. Then list what the office does each month.'),
            ('Check each product', 'Take the 10 checks below to each product. Ask to see each one working, not only '
                                   'a list of features.'),
            ('Try it with your own yard', 'Ask for a trial with your own horses and owners. A month of real use '
                                          'shows more than a demo.'),
        ],
        'checklist': [
            ('One record for each horse', 'Passport, photos, owners, where the horse is kept, and a history of each '
                                          'event.', 'One record for each horse, with a timeline of each event.'),
            ('Health due dates and reminders', 'Vaccinations, worming, the farrier, the vet and the dentist, with a '
                                               'due list for the whole yard.',
             'A due list for the yard, and email reminders to owners.'),
            ('Fields and stables', 'Who is in which field or stable today, and which ground is resting.',
             'Fields, barns and stables on a map, with who is in each.'),
            ('Extras', 'Staff record extras where they happen, such as a farrier visit or more hay, so that none are '
                       'lost before the bill.', 'Staff add charges, and the office approves them.'),
            ('Invoices from the records', 'Each owner\'s monthly invoice comes from the livery days and the extras, '
                                          'with a share for each co-owner.',
             'Each owner\'s invoice made from the month\'s records, and emailed.'),
            ('A link to your accounts', 'Invoices and payments go to your accounting software, without anyone '
                                        'retyping them.',
             'Invoices go to Xero, and payments are matched back each night. Xero only.'),
            ('Staff access', 'Each person has a login and sees only what their job needs. A rota, hours and '
                             'holiday.', 'A login for each person, with set access. A weekly rota, hours and holiday.'),
            ('Works on a phone', 'Staff can use it in the yard, not only on the office computer.',
             'It runs in the browser on a phone, a tablet or a computer.'),
            ('A clear price', 'The price for your number of horses, what costs more, the contract and the notice.',
             f'One price for your size of yard, with every feature: from {FROM_PRICE} a month, plus VAT. Monthly, '
             f'with {NOTICE}\'s notice.'),
            ('Moving in, and moving out', 'Who moves your data in, and how you get it out if you leave.',
             'We move your data in. You can export your horses and owners at any time.'),
        ],
        'not_for': [
            'You keep your accounts in QuickBooks or Sage. Cgate links to Xero only.',
            'You want the software to take card payments. Cgate can put your own card payment link (for example '
            'SumUp) on invoices, but it does not take payments.',
            'You need lesson or arena bookings for a riding school. Cgate does not do bookings.',
            'You need an app from the App Store or Google Play. Cgate runs in the browser, and you can add it to '
            'your phone\'s home screen.',
            'You need training or breeding records today. They are coming very soon.',
        ],
        'videos': ['horses', 'office'],
        'faq': [
            ('How much does livery yard software cost?', 'Most products charge per horse each month, per module, or '
                                                         'a fixed fee. Cgate charges one price for your size of yard, '
                                                         f'with every feature: {_PRICE_LINE} a month, plus VAT.'),
            ('What is the difference between livery yard software and accounting software?',
             'Livery yard software does the yard\'s side: horses, owners, health, fields, extras and invoices. '
             'Accounting software, such as Xero, keeps the ledger, the bank and VAT. Cgate does the yard\'s side '
             'and sends the invoices to Xero.'),
            ('Can I try it before I pay?', f'Yes. Ask us for a free {TRIAL_DAYS}-day trial. We set it up with your '
                                           'own horses and owners.'),
            ('Will I have to type in all my data?', 'No. We move your data in for you, from spreadsheets, another '
                                                    'system or paper lists. You check it before you go live.'),
            ('Does it work on a phone?', 'Yes. Cgate runs in the browser on a phone, a tablet or a computer. You '
                                         'can add it to your phone\'s home screen.'),
            ('Can we leave if it is not right for us?', f'Yes. You pay month by month, with {NOTICE}\'s notice. You '
                                                        'can export your horses and owners at any time.'),
        ],
        'og_image_alt': 'Cgate: how to choose livery yard software. The Horses screen, in an example yard.',
        'updated': _CHECKED,
        'cta_title': 'Put Cgate through the 10 checks',
    },
    'livery-yard-spreadsheet': {
        'area': 'office', 'label': 'Spreadsheets',
        'title': 'Livery yard spreadsheet or software? When to move on | Cgate',
        'description': 'A spreadsheet works for a small, simple yard. Co-owners, monthly extras, health reminders, '
                       'staff and Xero make it hard. Compare the two task by task, and see how a move works.',
        'heading': 'A spreadsheet or livery yard software?',
        'intro': 'A spreadsheet is enough for a small yard with one person in charge and few extras. It gets hard '
                 'with co-owners, extras each month, health reminders, staff and Xero. Compare the two below, task '
                 'by task.',
        'roles_title': 'Which one fits your yard',
        'roles': [
            ('Move to software when', ['Owners share horses, and each pays a part',
                                       'There are extras every month: the farrier, hay, rugs',
                                       'Staff record the work, and the office makes the bills',
                                       'You need health reminders for many horses',
                                       'You keep your accounts in Xero',
                                       'The invoices take you hours each month']),
            ('A spreadsheet is enough when', ['You run the yard alone',
                                              'Each owner pays one fixed price',
                                              'There are few extras',
                                              'The owners do their own health jobs']),
        ],
        'compare_title': 'Task by task',
        'compare': [
            ('Monthly invoices', 'You copy the days and the extras into each invoice',
             'Made from the month\'s records'),
            ('Co-owners', 'You split each bill by hand', 'Each co-owner gets an invoice for their share'),
            ('Extras', 'On paper or a whiteboard, then typed in', 'Staff add them, and the office approves them'),
            ('Health due dates', 'You look down the sheet', 'A due list, and email reminders to owners'),
            ('Fields', 'A list that you keep up to date', 'A map with who is in each field'),
            ('Staff', 'One shared file: anyone can change anything', 'A login for each person, with set access'),
            ('Xero', 'You type each invoice again', 'Invoices go to Xero, and payments come back'),
            ('On a phone', 'Hard to read and to change', 'Made for a phone at the yard'),
            ('Price', 'Free', f'From {FROM_PRICE} a month, plus VAT, with every feature'),
        ],
        'steps_title': 'Moving from a spreadsheet',
        'steps': [
            ('Send us your spreadsheet', 'We move your horses, owners, fields and rates into Cgate for you. Paper '
                                         'lists are fine too.'),
            ('Check it', 'You check everything before you go live, so nothing is lost.'),
            ('Run your first month', 'We help you with your first invoice run, and with any question after that.'),
        ],
        'videos': ['office', 'locations'],
        'faq': [
            ('Can Cgate use my spreadsheet?', 'Yes. Send it to us, and we move your horses, owners, fields and rates '
                                              'into Cgate. You check it before you go live.'),
            ('Which features do I get?', 'All of them: horses, health, feed, fields, owners, invoices, extras, '
                                         f'Xero and staff. The price depends only on your number of horses: '
                                         f'{_PRICE_LINE} a month, plus VAT.'),
            ('Can I get my data out again?', 'Yes. You can export your horses and owners at any time.'),
            ('Can I try it first?', f'Yes. Ask us for a free {TRIAL_DAYS}-day trial, set up with your own horses and '
                                    'owners.'),
        ],
        'og_image_alt': 'Cgate: a spreadsheet or livery yard software? The Owners screen, in an example yard.',
        'updated': _CHECKED,
        'cta_title': 'Send us your spreadsheet',
        'cta_line': 'We\'ll show you your own yard in Cgate.',
    },
}


def topic_page(slug):
    """The words for one search page (TOPIC_PAGES), or None for one that does not exist."""
    page = TOPIC_PAGES.get(slug)
    if page is None:
        return None
    by_key = {video['key']: video for video in VIDEOS}
    films = [{**by_key[key], 'shows': [_shown(shown) for shown in by_key[key]['shows']]} for key in page['videos']]
    related = [{'slug': other, 'heading': TOPIC_PAGES[other]['heading']} for other in TOPIC_PAGES if other != slug]
    return {**page, 'slug': slug, 'videos': films, 'related': related, 'area_name': _AREA_NAMES[page['area']]}
