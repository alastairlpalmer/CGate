"""The words and prices on the marketing pages, in one place to edit.

Prices: one price per horse, per month, for each plan (Core, Pro), plus
add-ons that are not out yet. All prices exclude VAT. Background: the
market model (docs/market/vet-app-market-model.xlsx) uses £10 per horse.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

# The app's three areas (the side bar of templates/base.html). The Home page
# and the feature pages group the features by area, in the app's words, so
# a visitor finds the same names in the app. Pricing groups them by plan.
AREAS = [
    {'key': 'yard', 'name': 'Yard', 'icon': 'horses',
     'line': 'The horses, where they are and their health, recorded where the work is done.'},
    {'key': 'manage', 'name': 'Manage', 'icon': 'training',
     'line': 'Training and breeding, for yards that do more than livery.'},
    {'key': 'office', 'name': 'Office', 'icon': 'invoicing',
     'line': 'Owners, invoices, charges and staff.'},
]
_AREA_NAMES = {area['key']: area['name'] for area in AREAS}

# The features, in groups. Each group is in one area and one plan. Pro is
# Core and its own groups, for one price per horse (PLANS). Training and
# Breeding (the Manage area) are add-ons, below. Each group has an anchor
# (#key) on the pages that show it.
GROUPS = [
    {'key': 'horses', 'area': 'yard', 'plan': 'core', 'icon': 'horses', 'title': 'Horses',
     'line': 'Every horse in one record.',
     'points': ['Horse records and passports', 'Photos and documents', 'Age, colour, breeding and weight',
                'A timeline of every event', 'Arrivals and departures']},
    {'key': 'health', 'area': 'yard', 'plan': 'core', 'icon': 'health', 'title': 'Health, farrier and vet',
     'line': 'Every health job, visit and due date for each horse.',
     'points': ['Vaccinations and worming', 'Farrier tracking', 'Vet tracking', 'Dentist and worm egg counts',
                'A due list for the whole yard', 'Email reminders to owners']},
    {'key': 'feed', 'area': 'yard', 'plan': 'core', 'icon': 'feed', 'title': 'Feed',
     'line': 'What goes out to each field, and what is in stock.',
     'points': ['Feed out by the field', 'Feed stock', 'Feed charged to owners']},
    {'key': 'maps', 'area': 'yard', 'plan': 'pro', 'icon': 'locations', 'title': 'Maps, stables and fields',
     'line': 'See where every horse is, on an interactive map.',
     'points': ['Interactive map tracking of horses', 'Stables, barns and fields', 'Turnout and field rest',
                'Every move recorded, with history']},
    {'key': 'owners', 'area': 'office', 'plan': 'core', 'icon': 'owners', 'title': 'Owners',
     'line': 'Every owner and co-owner, and their horses.',
     'points': ['Owners and co-owner shares', 'Each owner\'s horses in one place', 'Contact details and notes']},
    {'key': 'staff', 'area': 'office', 'plan': 'core', 'icon': 'staff', 'title': 'Staff',
     'line': 'Who works at the yard, and when.',
     'points': ['People, emergency contacts and certificates', 'The week\'s rota', 'Hours and holiday',
                'A login for each member of staff, with set access']},
    {'key': 'invoicing', 'area': 'office', 'plan': 'pro', 'icon': 'invoicing', 'title': 'Invoicing and payments',
     'line': 'Monthly livery invoices in one click, from what you record.',
     'points': ['Livery invoices in one click', 'Extra charges and co-owner splits',
                'Payments, credit notes and statements', 'Aged debtors and a finance overview']},
    {'key': 'charges', 'area': 'office', 'plan': 'pro', 'icon': 'check', 'title': 'Charges, approved by the office',
     'line': 'Yard staff add an extra. The office checks it before it is billed.',
     'points': ['Yard staff add a charge', 'The office approves it', 'It goes on the next invoice']},
    {'key': 'xero', 'area': 'office', 'plan': 'pro', 'icon': 'xero', 'title': 'Xero accounting',
     'line': 'Invoices go to Xero. Payments come back and are matched.',
     'points': ['Invoices sent to Xero', 'Payments matched back', 'No typing an invoice twice']},
]
for _group in GROUPS:
    _group['area_name'] = _AREA_NAMES[_group['area']]
CORE_GROUPS = [group for group in GROUPS if group['plan'] == 'core']
PRO_GROUPS = [group for group in GROUPS if group['plan'] == 'pro']

PLANS = [
    {'key': 'core', 'name': 'Core', 'price': Decimal('5'), 'for': 'Run the yard day to day',
     'includes': 'For every yard', 'groups': CORE_GROUPS},
    {'key': 'pro', 'name': 'Pro', 'price': Decimal('7'), 'for': 'Run the yard and its money',
     'includes': 'Everything in Core, plus', 'groups': PRO_GROUPS, 'recommended': True},
]
_PLANS = {plan['key']: plan for plan in PLANS}
DEFAULT_PLAN = 'pro'

# In every plan: shown once, under the plan cards, not inside one of them.
TRIAL_DAYS = 30
NOTICE = '1 month'
EVERY_PLAN = {'key': 'support', 'icon': 'security', 'title': 'Included in every plan',
              'points': ['Set-up fully supported', 'Data transfer done for you', 'Support throughout',
                         f'Free {TRIAL_DAYS}-day trial', f'{NOTICE} notice', 'Phone, tablet and computer',
                         'Quick find for any horse or owner', 'Two-step sign-in', 'Daily backups',
                         'Export your data at any time']}

# Modules that are not out yet: the Manage area. A yard that adds one helps
# us build it.
ADDONS = [
    {'key': 'training', 'icon': 'training', 'name': 'Training', 'price': Decimal('1.50'),
     'status': 'Coming next', 'call': 'Help develop it',
     'line': 'Plan and record the work for each horse and rider.',
     'points': ['A training log for each horse', 'Riders and work types', 'Work charged to the owner']},
    {'key': 'breeding', 'icon': 'breeding', 'name': 'Breeding', 'price': Decimal('0.50'),
     'status': 'Coming soon', 'call': 'Help shape it',
     'line': 'Coverings, scans, foaling and pedigree, for studs.',
     'points': ['Coverings and scans', 'Foaling dates', 'A pedigree tree for each horse']},
]
_ADDONS = {addon['key']: addon for addon in ADDONS}

# Every feature group, for checks (tests).
FEATURES = GROUPS + [EVERY_PLAN]


def areas():
    """The three areas, each with its feature groups (Manage: the add-ons)."""
    return [{**area, 'groups': [group for group in GROUPS if group['area'] == area['key']],
             'addons': ADDONS if area['key'] == 'manage' else []} for area in AREAS]


# A feature page for each area: /features/yard/ and so on (views.feature).
# The title and description are what a search engine shows.
AREA_PAGES = {
    'yard': {'title': 'Livery yard records: horses, fields, health and feed | Cgate',
             'description': 'Every horse on record, where it grazes, what is due for health, and feed by the field. '
                            'See the Yard area of Cgate working.',
             'heading': 'Every horse, field and health job in one place',
             'og_image_alt': 'Cgate: every horse, field and health job. The Locations screen, in an example yard.'},
    'manage': {'title': 'Training and breeding records for a yard | Cgate',
               'description': 'Training lots, the week\'s work, mares and coverings. The Manage area of Cgate is in '
                              'build: join as a build partner and use it free.',
               'heading': 'Training and breeding, built with yards',
               'og_image_alt': 'Cgate: training and breeding. The Training screen, in an example yard.'},
    'office': {'title': 'Livery invoicing, owners, charges and staff | Cgate',
               'description': 'Owners and what they owe, invoices in one click, extras charged to the right horse, '
                              'and the staff rota. See the Office area of Cgate working.',
               'heading': 'Owners, invoices and charges, without the paperwork',
               'og_image_alt': 'Cgate: owners, invoices and charges. The Owners screen, in an example yard.'},
}

# The short films of the app (tools/demo_videos/), in an example yard with
# invented horses and people. Each is in one area. The steps and their
# times come from the film's captions file (marketing/videos.py). "shows"
# names the feature groups (or add-ons) that the film shows. "tab" is its
# name on the Home page. "quick" is its quick version for Home
# (tools/demo_videos/quick.py): how much faster, and the steps it keeps.
VIDEOS = [
    {'key': 'locations', 'area': 'yard', 'title': 'Locations', 'tab': 'Locations',
     'line': 'Every site and field on a map, and who is in each. Move a group of horses in one step, and record '
             'feed by the field.',
     'shows': ['maps', 'feed'],
     'quick': (1.3, ['See each field on the map', 'Who is in each field', 'Move a group in one step'])},
    {'key': 'horses', 'area': 'yard', 'title': 'Horses', 'tab': 'Horses',
     'line': 'Find a horse, open its record and add a vaccination. The new record is on the horse\'s timeline at once.',
     'shows': ['horses', 'health'],
     'quick': (1.3, ['Open a horse beside the list', 'Step from horse to horse', 'Record a vaccination in two taps'])},
    {'key': 'health', 'area': 'yard', 'title': 'Health', 'tab': 'Health',
     'line': 'See what is due and what is overdue. Each vet visit has its reason and its cost, and an injury gets '
             'a follow-up.',
     'shows': ['health'],
     'quick': (1.3, ['What is due, and what is overdue', 'Vet visits, with the reason and the cost',
                     'Injuries and conditions, followed up'])},
    {'key': 'arrival', 'area': 'yard', 'title': 'A horse comes back', 'tab': 'Arrivals',
     'line': 'A horse that left keeps its record. Log its arrival, and it is on the yard and on the owner\'s bill '
             'again.',
     'shows': ['horses', 'invoicing'],
     'quick': (1.3, ['Log the arrival', 'Back on the yard and on the bill'])},
    {'key': 'training', 'area': 'manage', 'title': 'A first look at Training and Breeding', 'tab': 'Training',
     'line': 'Training and Breeding are in build. This is how they look now: horses in lots, the week\'s work, '
             'and each mare and covering.',
     'shows': ['training', 'breeding'],
     'quick': (1.6, ['The day and the week at a glance', 'Record a covering'])},
    {'key': 'office', 'area': 'office', 'title': 'Invoices', 'tab': 'Invoices',
     'line': 'Open an owner to see their horses, charges and invoices. The invoice builds itself, and one click '
             'sends it to the owner by email.',
     'shows': ['owners', 'invoicing'],
     'quick': (1.3, ['The invoice builds itself', 'One click', 'Sent to the owner by email'])},
    {'key': 'charges', 'area': 'office', 'title': 'Charges and the rota', 'tab': 'Charges',
     'line': 'Add an extra to one horse or to many, and it goes on the next invoice. Then plan the week\'s rota.',
     'shows': ['charges', 'staff'],
     'quick': (1.3, ['Charge one horse or many', 'It goes on the next invoice'])},
]
# The order of the tabs of "See it working" on Home: Locations first, as
# it is one of the biggest parts of the app.
HOME_VIDEOS = ['locations', 'horses', 'health', 'office', 'charges', 'arrival', 'training']
# The date the films were made, for search engines (views.feature).
VIDEOS_MADE = '2026-12-07'


def _shown(key):
    """A feature group or add-on, as a tag under a film."""
    if key in _ADDONS:
        addon = _ADDONS[key]
        return {'key': key, 'area': 'manage', 'title': addon['name'], 'plan_label': addon['status']}
    group = next(group for group in GROUPS if group['key'] == key)
    return {'key': key, 'area': group['area'], 'title': group['title'], 'plan_label': _PLANS[group['plan']]['name']}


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

EXAMPLE_HORSES = 20
# No upper limit on yard size: the price is per horse at any size. The
# slider goes to SLIDER_MAX for quick picking; the box takes any number.
# MAX_HORSES only stops nonsense input.
SLIDER_MAX = 250
MAX_HORSES = 100_000

# The sign-up offer: OFFER_PERCENT off the plan for the first OFFER_MONTHS
# months. A yard that adds a module that is not out yet helps us build it:
# that module costs nothing until it is out, and for PARTNER_FREE_MONTHS
# months after (decision D1, docs/MARKETING_SITE_PLAN.md). So an add-on
# never makes a bill lower: during the offer it adds nothing.
OFFER_MONTHS = 6
OFFER_PERCENT = 25
PARTNER_FREE_MONTHS = 6


def money(amount):
    """£5, £7.50, £1,200: no pence when the amount is whole (marketing prices)."""
    amount = Decimal(amount).quantize(Decimal('0.01'))
    return f'£{amount:,.0f}' if amount == amount.to_integral_value() else f'£{amount:,.2f}'


for _item in PLANS + ADDONS:
    _item['price_label'] = money(_item['price'])


def quote(horses, plan='pro', addons=()):
    """The monthly price for ``horses`` on ``plan`` with ``addons``.

    The Pricing page's script (js/marketing.js) does the same sum; the
    server does it again for the quote sent with a Contact message.
    """
    try:
        horses = max(1, min(int(horses), MAX_HORSES))
    except (TypeError, ValueError):
        horses = EXAMPLE_HORSES
    chosen_plan = _PLANS.get(plan) or _PLANS[DEFAULT_PLAN]
    chosen = [addon for addon in ADDONS if addon['key'] in set(addons)]
    per_horse = chosen_plan['price'] + sum(addon['price'] for addon in chosen)
    monthly = per_horse * horses
    partner = [addon['name'] for addon in chosen]
    percent = OFFER_PERCENT
    # The offer is off the plan. An add-on that is not out yet adds nothing to it.
    plan_monthly = chosen_plan['price'] * horses
    offer_monthly = (plan_monthly * (100 - percent) / 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    saving = (monthly - offer_monthly) * OFFER_MONTHS
    return {
        'horses': horses, 'plan': chosen_plan, 'addons': chosen, 'addon_keys': [a['key'] for a in chosen],
        'names': [chosen_plan['name']] + [addon['name'] for addon in chosen],
        'per_horse': per_horse, 'monthly': monthly, 'percent': percent, 'partner': partner,
        'offer_monthly': offer_monthly, 'saving': saving,
        'monthly_label': money(monthly), 'per_horse_label': money(per_horse),
        'offer_label': money(offer_monthly), 'saving_label': money(saving),
    }


def quote_from_spec(spec):
    """A quote from "horses=22&plan=pro&addons=training" (the Contact link), or None."""
    from urllib.parse import parse_qs

    values = parse_qs(spec or '')
    if 'horses' not in values:
        return None
    addons = [key for key in (values.get('addons') or [''])[0].split(',') if key in _ADDONS]
    return quote(values['horses'][0], (values.get('plan') or [DEFAULT_PLAN])[0], addons)


def quote_summary(q):
    """One line for the team's email and the admin."""
    offer = f"{q['percent']}% off for {OFFER_MONTHS} months ({money(q['offer_monthly'])} a month)"
    if q['partner']:
        offer += (f"; build partner: {' and '.join(q['partner'])} free until it is out, "
                  f"then for {PARTNER_FREE_MONTHS} months")
    return (f"{q['horses']} horses · {' + '.join(q['names'])} · {money(q['monthly'])} a month + VAT "
            f"({money(q['per_horse'])} per horse) · Offer: {offer}")


PRICING_FAQ = [
    ('Can we try it first?',
     f'Yes. Ask us for a free {TRIAL_DAYS}-day trial. We set it up with your own horses and owners, so you see '
     'Cgate working on your yard before you decide.'),
    ('How hard is it to get started?',
     'Not hard: set-up is fully supported. We set up your yard with you: horses, owners, stables, fields, '
     'livery rates and staff logins. You do not need any technical knowledge.'),
    ('Do we have to type in all our data?',
     'No. We transfer your data for you, from spreadsheets, another system or paper lists. You check it '
     'before you go live, so nothing is lost.'),
    ('What support do we get?',
     'Support is there throughout, not only at the start. A real person helps you with set-up, with your '
     'first invoice run, and with any question after that.'),
    ('How does billing work?',
     'Simply. One bill each month: the number of horses times your plan price, plus any add-on, plus VAT. '
     'Onboarding and data transfer are included.'),
    ('Is there a contract? What if we want to leave?',
     f'No long contract. You pay month by month and can leave with {NOTICE}\'s notice. Your data is yours: '
     'you can export your horses and owners at any time.'),
    ('How do you count horses?',
     'We count the horses at your yard each month. A horse that leaves stops counting the next month, so '
     'your bill follows your yard.'),
    ('Can I change plan?',
     'Yes. Move between Core and Pro, or add a module, at any time. The new price starts from your next '
     'monthly bill.'),
    ('How does the sign-up offer work?',
     f'Your first {OFFER_MONTHS} months are {OFFER_PERCENT}% off. If you add a module that is coming next or '
     f'coming soon, you help us build it: that module costs nothing until it is out, and for '
     f'{PARTNER_FREE_MONTHS} months after.'),
    ('Do the prices include VAT?',
     'No. All prices exclude VAT.'),
    ('Is our data safe?',
     'Yes. Every login can use two-step sign-in, the data is backed up every day, and only the people you '
     'give a login to can see it.'),
]

# Home page lists.
STEPS = [
    ('Set up your yard', 'We set it up with you and move your data across: horses, owners, stables and rates.'),
    ('Record the day', 'Moves, health jobs, visits and extras go in once, on a phone in the yard.'),
    ('The office work follows', 'Records, due dates, owner reminders, invoices and Xero stay up to date from it.'),
]

BELIEFS = [
    ('invoicing', 'Record it once', 'A stay, a visit or a charge goes in once. The invoices, the reminders and the records follow from it.'),
    ('phone', 'Simple on a phone', 'The work happens in the yard, not at a desk. Cgate is made for one hand and a busy day.'),
    ('owners', 'Everyone connected', 'Yard, owners, vets and farriers see the same facts about each horse.'),
    ('security', 'Your data is yours', 'Safe, backed up every day, and yours to take with you.'),
]

CONTACT_STEPS = [
    ('We read your message', 'A person reads every message. No automatic sales emails.'),
    ('We reply within 1 working day', 'By email. We answer your question, or find a time for a demo.'),
    ('You see Cgate on your yard', 'We show you the app with your own horses and owners.'),
]

# The hero's example invoice on Home is in marketing/demo.py: its dates
# move with today. "See it working" on Home shows the quick videos
# (HOME_VIDEOS, below).


# Pages made for one search each (docs/MARKETING_SITE_PLAN.md, 3.4): a
# question a yard types into Google, answered by the part of the app that
# does it. Each has its own address, title, steps, video and questions.
# Every claim is true of the app today (xero_integration, invoicing).
_PRO = _PLANS['pro']
_CORE = _PLANS['core']
# The date of the last change to a search page's facts, shown on the page.
# Change it when a fact on the page changes (docs/AI_SEARCH_PLAN.md, part 3).
_CHECKED = date(2026, 12, 8)
# Optional parts of a search page (templates/marketing/topic.html):
#   steps_title  the heading over the steps (default "How it works")
#   checklist    numbered checks: (title, what to look for, what Cgate does)
#   compare      a table: (task, in a spreadsheet, in Cgate)
#   roles        two lists side by side, under roles_title (default "Who does what")
#   not_for      when Cgate is not the right choice
#   points       the list next to the Pro plan box
TOPIC_PAGES = {
    'xero-for-livery-yards': {
        'area': 'office', 'label': 'Xero',
        'title': 'Xero for livery yards: invoices and payments in sync | Cgate',
        'description': 'Send livery invoices from Cgate to Xero in one click. Each owner is a Xero contact, and payments '
                       'in Xero are matched back each night. On the Pro plan.',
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
            ('Cgate makes the invoices', 'From the livery days, the extras and each co-owner\'s share. Nothing is '
                                         'typed twice.'),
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
            ('Do we need Xero to use Cgate?', 'No. On Pro, Cgate makes and emails the invoices without Xero. The Xero '
                                              'link is for yards that keep their accounts in Xero.'),
            ('Which plan has the Xero link?', f'Pro, at {_PRO["price_label"]} per horse, per month, plus VAT. Core '
                                              'does not include invoicing.'),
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
    },
    'livery-yard-invoicing': {
        'area': 'office', 'label': 'Invoicing',
        'title': 'Livery yard invoicing software: monthly invoices in one click | Cgate',
        'description': 'Make every owner\'s monthly livery invoice from your records in one click: livery days, '
                       'extras and co-owner shares. Email each owner, and send them to Xero. On the Pro plan.',
        'heading': 'Livery yard invoicing',
        'intro': 'Each month\'s invoices come from what the yard already records: livery days, extras and co-owner '
                 'shares. One click makes them, and one click sends them.',
        'steps': [
            ('Record the month', 'Each horse\'s placement counts its livery days. Staff add extras, such as a farrier '
                                 'visit, and the office approves them.'),
            ('Make the invoices', 'One click makes each owner\'s invoice for the month. Co-owners each get an invoice '
                                  'for their share.'),
            ('Send them', 'Cgate emails each owner, and sends the invoices to Xero if you use it. Payments, credit '
                          'notes and statements are in one place.'),
        ],
        'points_title': 'What is in invoicing',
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
            ('Which plan has invoicing?', f'Pro, at {_PRO["price_label"]} per horse, per month, plus VAT.'),
        ],
        'og_image_alt': 'Cgate: livery yard invoicing. The Charges screen, in an example yard.',
        'updated': _CHECKED,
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
        'intro': 'Good livery yard software keeps each horse, the yard\'s work and each owner\'s bill in one place, '
                 'and it makes the invoices from what the yard records. Use the 10 checks below to compare '
                 'products, Cgate included.',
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
             'Fields, barns and stables on a map, with who is in each (Pro).'),
            ('Extras', 'Staff record extras where they happen, such as a farrier visit or more hay, so that none are '
                       'lost before the bill.', 'Staff add charges, and the office approves them (Pro).'),
            ('Invoices from the records', 'Each owner\'s monthly invoice comes from the livery days and the extras, '
                                          'with a share for each co-owner. Nothing is typed again.',
             'Monthly invoices in one click, emailed to each owner (Pro).'),
            ('A link to your accounts', 'Invoices and payments go to your accounting software, so that nothing is '
                                        'typed twice.',
             'Invoices go to Xero, and payments are matched back each night (Pro). Xero only.'),
            ('Staff access', 'Each person has a login and sees only what their job needs. A rota, hours and '
                             'holiday.', 'A login for each person, with set access. A weekly rota, hours and holiday.'),
            ('It works at the yard', 'It works on a phone in the yard, not only on the office computer.',
             'It runs in the browser on a phone, a tablet or a computer.'),
            ('A clear price', 'The price for your number of horses, what costs more, the contract and the notice.',
             f'{_CORE["price_label"]} or {_PRO["price_label"]} per horse a month, plus VAT. Monthly, with '
             f'{NOTICE}\'s notice.'),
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
            'You need training or breeding records today. They are in build.',
        ],
        'videos': ['horses', 'office'],
        'faq': [
            ('How much does livery yard software cost?', 'Most products charge per horse each month, or a fixed fee. '
                                                         f'Cgate is {_CORE["price_label"]} per horse a month on Core and '
                                                         f'{_PRO["price_label"]} on Pro, plus VAT. For example, 30 '
                                                         f'horses on Pro is {money(30 * _PRO["price"])} a month, plus '
                                                         'VAT.'),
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
             'Made from the records in one click (Pro)'),
            ('Co-owners', 'You split each bill by hand', 'Each co-owner gets an invoice for their share (Pro)'),
            ('Extras', 'On paper or a whiteboard, then typed in', 'Staff add them, and the office approves them (Pro)'),
            ('Health due dates', 'You look down the sheet', 'A due list, and email reminders to owners'),
            ('Fields', 'A list that you keep up to date', 'A map with who is in each field (Pro)'),
            ('Staff', 'One shared file: anyone can change anything', 'A login for each person, with set access'),
            ('Xero', 'You type each invoice again', 'Invoices go to Xero, and payments come back (Pro)'),
            ('On a phone', 'Hard to read and to change', 'Made for a phone at the yard'),
            ('Price', 'Free', f'From {_CORE["price_label"]} per horse a month, plus VAT'),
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
            ('Which plan do I need?', f'For invoices, extras, the field map and Xero: Pro, at {_PRO["price_label"]} '
                                      f'per horse a month, plus VAT. Core, at {_CORE["price_label"]}, has horses, '
                                      'health, feed, owners and staff.'),
            ('Can I get my data out again?', 'Yes. You can export your horses and owners at any time.'),
            ('Can I try it first?', f'Yes. Ask us for a free {TRIAL_DAYS}-day trial, set up with your own horses and '
                                    'owners.'),
        ],
        'og_image_alt': 'Cgate: a spreadsheet or livery yard software? The Owners screen, in an example yard.',
        'updated': _CHECKED,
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
