"""The words and prices on the marketing pages, in one place to edit.

Prices: Basic and Pro, each a price for each horse a month, and the
Accountancy add-on (PLANS, ACCOUNTANCY; docs/PRICING_PROPOSAL.md,
section 9, chosen on 16 December 2026). All prices exclude VAT.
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

# The features, in groups. Each group is in one area. Basic has the Yard
# groups, Pro has every group (PLANS, COMPARE). Training and Breeding (the Manage area) are coming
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
    # Barns and stables (your request of 13 December 2026, for racing yards): on in production (BARNS_ENABLED).
    {'key': 'stables', 'area': 'yard', 'icon': 'locations', 'title': 'Barns and stables',
     'line': 'A plan of each barn, with who\'s in each stable.',
     'points': ['A plan of each barn: a courtyard, a centre aisle or a row', 'Who\'s in each stable, and how many '
                'are free', 'Put a horse in a stable, swap two, and undo', 'Day turnout for barn horses',
                'Each stable keeps its history', 'Door tags in each owner\'s racing colours (racing yards)']},
    {'key': 'feed', 'area': 'yard', 'icon': 'feed', 'title': 'Feed',
     'line': 'What goes out to each field, and what\'s in stock.',
     'points': ['Feed for each field', 'Feed stock', 'Feed charged to owners']},
    {'key': 'maps', 'area': 'yard', 'icon': 'locations', 'title': 'Fields and the map',
     'line': 'A map of your fields, with who\'s in each.',
     'points': ['A map of your fields, with who\'s in each', 'Move a group of horses in one step',
                'Turnout and field rest', 'Every move on record']},
    {'key': 'owners', 'area': 'office', 'icon': 'owners', 'title': 'Owners',
     'line': 'Owners and co-owners, with their horses and contact details.',
     'points': ['Owners and co-owner shares', 'Each owner\'s horses on their record', 'Contact details and notes']},
    # Owner updates (your request of 13 December 2026): on in production (OWNER_UPDATES_ENABLED). The app drafts;
    # a person sends (docs/OWNER_UPDATES.md). Not "work done": that needs Training, which is not out.
    {'key': 'updates', 'area': 'office', 'icon': 'mail', 'title': 'Owner updates',
     'line': 'A weekly update for each horse, drafted for you. Add your word and photos, then send it.',
     'points': ['A weekly draft for each horse, from the week\'s records', 'Your word, photos and a voice note',
                'Race entries, declarations and results', 'Every co-owner gets it',
                'A page for each owner, with no password', 'Nothing is sent until you send it']},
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
     'line': 'Invoices go to Xero, and payments in Xero are marked paid in EquiTab.',
     'points': ['Invoices sent to Xero', 'Owners matched to Xero contacts', 'Payments in Xero marked paid in EquiTab']},
]
for _group in GROUPS:
    _group['area_name'] = _AREA_NAMES[_group['area']]

# In every yard's price, on Basic or Pro (your answer of 16 December 2026: a 2-month trial).
TRIAL = '2-month'
NOTICE = '1 month'
EVERY_YARD = {'key': 'support', 'icon': 'security', 'title': 'Included for every yard',
              'points': ['Set up with you', 'Your data moved in for you', 'Help for as long as you use EquiTab',
                         'A login for each member of staff', 'Phone, tablet and computer',
                         'Search for any horse or owner', 'Two-step sign-in', 'Backed up every day',
                         'Export your data at any time']}

# "Your data" (/your-data/, your request of 13 December 2026): how EquiTab keeps
# a yard's records safe. Only what the code does today (settings.py, core/mfa.py,
# core/features.py, core/backup/, core/gdpr.py, core/views/exports.py), and the
# providers as the privacy policy names them. Not claimed, because it is not
# confirmed: a hosting region, encryption at rest, certifications, a tested
# restore, separation between yards in the database, or security.txt (it is
# not live). Backups are on in production (D3, 7 December 2026).
YOUR_DATA = {
    'title': 'Your data: how EquiTab keeps your yard\'s records safe | EquiTab',
    'description': 'Backed up every night and encrypted, a login for each person with the right access, two-step '
                   'sign-in, and your data yours to export at any time.',
    'heading': 'Your data',
    'intro': 'Your yard\'s records are yours. This is how EquiTab keeps them safe, who can see them, and how you take '
             'them with you.',
    'sections': [
        ('security', 'Safe sign-in', ['Every page comes over HTTPS only',
                                      'Passwords are stored only as one-way hashes, and weak or common ones are '
                                      'refused',
                                      'Five wrong passwords lock the account for 30 minutes',
                                      'Two-step sign-in with an authenticator app, required for administrators',
                                      'Signed out after 7 days without use',
                                      'Sign out every other device in one step']),
        ('staff', 'The right access for each person', ['A login for each person, never a shared one',
                                                       'Each role sets every part of EquiTab to Hidden, View only or '
                                                       'Full',
                                                       'Invoices, payments, owners and settings keep a history of who '
                                                       'changed what',
                                                       'Sign-ins, password changes and data exports are in an audit '
                                                       'log, for administrators']),
        ('check', 'Backed up every night', ['The database and your uploaded files, every night',
                                            'Encrypted before the backup leaves the server',
                                            'Copies kept for a year: 7 daily, 4 weekly and 12 monthly',
                                            'Deleted charges, costs and documents can be restored for 30 days']),
        ('receipt', 'Photos and documents', ['Kept in a private store, not on the open web',
                                             'Each one opens only through a link that stops working after 15 '
                                             'minutes']),
        ('arrow', 'Yours to take with you', ['Export your horses, owners, charges and invoices as CSV, at any time',
                                             'Download everything about one owner in one file, when they ask',
                                             'Erase an owner\'s personal details when they ask']),
        ('owners', 'Privacy', ['We do not sell your data, and we do not use it for advertising',
                               'Visitors to this website are counted with no cookie and no IP address',
                               '"Do not measure me" and Global Privacy Control are respected']),
    ],
    'faq': [
        ('Can we take our data with us?',
         'Yes. Export your horses, owners, charges and invoices as CSV at any time. Each export needs a login with '
         'access to that part of EquiTab.'),
        ('Where is our data kept?',
         'With the providers that our privacy policy names: Railway runs the app, Supabase holds the database, and '
         'Cloudflare R2 holds uploaded files and the backups.'),
        ('Do you sell our data or use it for advertising?',
         'No. We do not sell your data, and we do not use it for advertising.'),
        ('Can every member of staff see the invoices?',
         'No. Each person sees only what their role allows. A role sets every part of EquiTab to Hidden, View only or '
         'Full.'),
        ('What happens to an owner\'s details when they ask us to delete them?',
         'Erase removes their email, phone, notes and documents. Names and addresses on invoices are kept for 6 '
         'years, as HMRC asks, and then replaced automatically.'),
        ('How do we report a security problem?',
         'Tell us on the contact page. We reply within 1 working day.'),
    ],
    'og_image_alt': 'EquiTab: your data. Backed up every night, a login for each person, yours to export.',
}


# The help centre (your request of 14 December 2026): the in-app guides
# (core/help.py, templates/help/articles/) that a visitor can read without
# signing in, at /help-centre/<slug>/. Not public: Training (off in
# production, TRAINING_ENABLED), Breeding (the site calls it "coming very
# soon") and Getting started (its sidebar and dashboard lines name both).
# A guide renders with public_help=True, which leaves out the lines about
# Training and Breeding (marketing/help_centre.py).
HELP_CENTRE = {
    'title': 'EquiTab help centre: step-by-step guides | EquiTab',
    'description': 'Step-by-step guides to EquiTab yard management software: horses, fields and barns, health, '
                   'feed, owners, invoices, Xero and the phone app.',
    'heading': 'Help centre',
    'intro': 'Step-by-step guides to EquiTab. Your team gets the same guides in the app, under Support.',
    'og_image_alt': 'EquiTab help centre: step-by-step guides for you and your team.',
    'guides': ('install-the-app', 'search', 'notifications', 'profile-and-security',
               'horses', 'locations', 'feed', 'owners', 'staff',
               'health', 'farrier',
               'charges-and-invoices', 'costs-and-finances', 'xero',
               'users-and-roles'),
}

# What an owner sees (_owner_view.html; your request of 13 December 2026), on
# the racing page and the Office page: the update email and the owner's own
# page, rebuilt from the app's own (notifications/email/owner_update.html,
# owner_updates/owner_page.html, as sent in the demo yard). All true of the
# app today, with Owner updates on (it is in production): the email comes
# from the yard (its name at the top, replies go to the yard's email), to
# every owner of the horse; quiet hours (default 21:00 to 07:00) hold an
# update until the morning; its link opens the owner's page, with every
# sent update and photo, and no password (docs/OWNER_UPDATES.md). The yard,
# the horse and the owner are invented, as on the racing page.
OWNER_VIEW = {
    'lead': 'Each update goes by email to every owner of the horse. Its link opens the owner\'s own page, with '
            'every update and photo.',
    'points': ['From your yard, with your name at the top', 'Every owner of the horse gets it, not only the main '
               'contact', 'Replies come straight back to you', 'Nothing arrives at night: quiet hours hold it until '
               'the morning', 'A page for each owner, with no password and no app to install'],
    'yard': 'Hill Farm Stables', 'owner': 'Olivia Reed', 'horse': 'Copper Comet',
    'updates': [
        {'title': 'Copper Comet: Ludlow, 17 December', 'date': '13 December 2026',
         'summary': 'Copper Comet is declared to run in the Novices\' Hurdle at Ludlow on Thu 17 Dec (2m), ridden '
                    'by J. Rowe.',
         'word': 'Schooled well on Tuesday and ate up. We expect a good run.', 'plans': '',
         'photo': 'marketing/see_it/horse-bay.webp'},
        {'title': 'Copper Comet: the week to 12 December', 'date': '12 December 2026', 'summary': '',
         'word': 'In great form. She schooled well over hurdles on Tuesday and is eating up.',
         'plans': 'Aim for Ludlow next week if the ground is good.', 'photo': 'marketing/l2h/horse-tall.webp'},
    ],
    'caption': 'What an owner sees, in an example yard. The email from Hill Farm Stables to Olivia Reed: Copper Comet '
               'is declared to run at Ludlow, with the yard\'s word, a photo, and a link to see the photos and every '
               'update. Beside it, on a phone, Olivia Reed\'s own page for Copper Comet: the race update and the '
               'weekly update, each with the yard\'s word and a photo.',
}

# EquiTab (your requests of 17 December 2026): the name of the company and of
# the whole product. It has two parts: the yard app (the software that runs
# the yard and the office) and Finance (the platform and team for owner
# bills, payments, Xero, the books, VAT, payroll and tax). Its brand pack:
# docs/EQUITAB_BRAND.md. The EquiTab brand files stay in static/brand, not
# shown for now. "parts" names each part where the site shows the logo over
# it (templates/marketing/_equitab.html).
EQUITAB = {'name': 'EquiTab',
           'parts': {'yard': 'Yard app: yard management software', 'finance': 'Finance: billing, books and tax'}}
# The tiles of the Finance part have the EquiTab chip in place of a badge
# (FEATURE_TILES "equitab"), on Deep Teal: teal stays in EquiTab's branding,
# with its Racing Green, Lime and Mint on it (your request of 17 December
# 2026).
EQUITAB_TINT = '#1C4A4A'

# Feature tiles (your request of 15 December 2026: tiles that fold over each
# other, as on notion.com; a tile opens a quick demo that starts from the full
# screen of the app). Each tile: its title, a short line on what it gives the
# yard (8 words or fewer), a photo with a colour, and its demo in one or more
# parts ("parts": each a SCROLL_DEMOS key and the name of its chip). Training
# and Breeding are "Coming soon", with no demo. FEATURE_TILES are all the
# tiles; Home (TILES) and the Features page (FEATURES_PAGE) pick from them.
# "card" (your request of 16 December 2026): the tile's picture, cut from the
# part of its demo that shows it best (the map, the owner in her colours, the
# hay billed to owners, the invoice in Xero), in place of the demo's first
# screen. A tile with no card shows its demo's still.
# "photo": the faint photo behind the tile, from marketing/tiles/bg/: a copy
# of the demo's photo, 720 pixels wide and lighter to load (16 December 2026).
FEATURE_TILES = {
    'horses': {'title': 'Horses', 'line': 'Each horse\'s records in one place.', 'parts': [('horses', 'Horses')],
               'photo': 'marketing/tiles/bg/horse.webp', 'tint': '#1C4A4A', 'card': 'marketing/tiles/horses.webp'},
    'locations': {'title': 'Stables and fields', 'line': 'See where every horse is.',
                  'parts': [('locations', 'Stables and fields')], 'photo': 'marketing/tiles/bg/map-yard.webp',
                  'tint': '#2F6B4F', 'card': 'marketing/tiles/locations.webp'},
    'health': {'title': 'Health and farrier', 'line': 'Know what is due. Bill the owner.',
               'parts': [('health', 'Health and farrier')], 'photo': 'marketing/tiles/bg/leg.webp', 'tint': '#6E3B2A',
               'card': 'marketing/tiles/health.webp'},
    'feed': {'title': 'Feed and hay', 'line': 'Hay to the field, split between owners.',
             'parts': [('feed', 'Feed and hay')], 'photo': 'marketing/tiles/bg/map-field.webp', 'tint': '#5A6430',
             'card': 'marketing/tiles/feed.webp'},
    # Racing yards only: a new yard has racing off until we turn it on (organisations.Organisation).
    'doortags': {'title': 'Door tags', 'line': 'Name tags in each owner\'s colours.',
                 'parts': [('doortags', 'Door tags')], 'badge': 'Racing yards',
                 'photo': 'marketing/tiles/bg/horse-bay.webp', 'tint': '#6B4A1A'},
    # Owners and Owner updates in one tile on the Features page (your request of 16 December 2026): its demo
    # in two parts. Home's tile (TILES) has its own words.
    'owners': {'title': 'Owners and owner updates', 'line': 'Bills by share, and a weekly update.',
               'parts': [('owners', 'Owners'), ('updates', 'Owner updates')],
               'photo': 'marketing/tiles/bg/horse-saffron.webp', 'tint': '#7A4A1E', 'card': 'marketing/tiles/owners.webp'},
    'updates': {'title': 'Owner updates', 'line': 'Drafted each week. Add a voice note.',
                'parts': [('updates', 'Owner updates')], 'photo': 'marketing/tiles/bg/horse-bay.webp',
                'tint': '#4A3B5C', 'card': 'marketing/tiles/updates.webp'},
    'extras': {'title': 'Extras from the yard', 'line': 'Staff ask. The office approves.',
               'parts': [('extras', 'Extras from the yard')], 'photo': 'marketing/tiles/bg/horse-tall.webp',
               'tint': '#7A3B4E'},
    'finances': {'title': 'Invoices and Xero', 'line': 'Monthly invoices, sent to Xero.',
                 'parts': [('finances', 'Invoices and Xero')], 'photo': 'marketing/tiles/bg/backdrop.webp',
                 'tint': EQUITAB_TINT, 'equitab': True, 'card': 'marketing/tiles/finances.webp'},
    'rota': {'title': 'Staff and the rota', 'line': 'Who is on, and hours for payroll.',
             'parts': [('rota', 'Staff and the rota')], 'photo': 'marketing/tiles/bg/backdrop.webp', 'tint': '#2E5A5E'},
    'notifications': {'title': 'Never miss a thing', 'line': 'What needs doing, in one list.',
                      'parts': [('notifications', 'Never miss a thing')], 'photo': 'marketing/tiles/bg/map-field.webp',
                      # The tile's picture (your request of 16 December 2026): the day's summary as a chat on the
                      # phone, with "Open in EquiTab" into Needs action, where the vaccination is recorded. A plain
                      # chat look, not any chat app's: the summary comes by email and on the phone (the demo).
                      'tint': '#3D5A63', 'card': 'marketing/tiles/notifications.webp'},
    # The payment portal (your request of 16 December 2026, from the partner's site): each owner's own page,
    # with their bill, each cost and their share, and a way to pay. Its demo: see_it/_portal.html.
    'portal': {'title': 'Payment portal', 'line': 'Owners see each cost, and pay sooner.',
               'parts': [('portal', 'Payment portal')], 'photo': 'marketing/tiles/bg/horse-bay.webp',
               'tint': EQUITAB_TINT, 'equitab': True, 'card': 'marketing/tiles/portal.webp'},
    # Accounts and tax (your request of 16 December 2026): the service add-on, our team keeps the books and
    # files the returns (FINANCES). It is EquiTab's (EQUITAB): its logo in place of the "Service add-on"
    # badge (17 December 2026). A border makes it stand out (featured); its "demo" is the year of the
    # books, month by month (see_it/_accounts.html).
    'accounts': {'title': 'Accounts and tax', 'line': 'Books, VAT and payroll, done by our team.',
                 'parts': [('accounts', 'Accounts and tax')], 'featured': True, 'equitab': True,
                 'photo': 'marketing/tiles/bg/backdrop.webp', 'tint': EQUITAB_TINT,
                 'card': 'marketing/tiles/accounts.webp'},
    'training': {'title': 'Training', 'line': 'Coming soon.', 'soon': True, 'poster': 'marketing/videos/training.jpg',
                 'photo': 'marketing/tiles/bg/horse-tall.webp', 'tint': '#55534C'},
    'breeding': {'title': 'Breeding', 'line': 'Coming soon.', 'soon': True, 'poster': 'marketing/videos/breeding.jpg',
                 'photo': 'marketing/tiles/bg/horse-bay.webp', 'tint': '#55534C'},
}

# Home, between the tiles and "In the yard, on your phone" (your request of
# 18 December 2026): live numbers from every yard on EquiTab
# (marketing/stats.live_stats), to show that EquiTab is real and growing,
# then a short newsletter form (views.newsletter). No yard is named.
LIVE = {
    'heading': 'Live across EquiTab',
    'growing': 'EquiTab is growing quickly.',
    'source': 'Counted from every site on EquiTab. Updated every hour.',
    'news_title': 'Get EquiTab news',
    'news_line': 'New features and updates, by email. You can stop them at any time.',
    'news_button': 'Subscribe',
    # The line after a send (views.newsletter: ?news=…).
    'said': {
        'thanks': 'Thank you. You are on the list.',
        'invalid': 'Enter an email address like name@example.com.',
        'busy': 'Too many tries from this address. Try again in an hour.',
    },
}

# "See each part working" on Home (your request of 15 December 2026): the main
# features only, then "See more", which names the rest and what is coming, and
# opens the Features page. Owners and Charge tracking each open a demo in parts.
# The heading and lead are the section's earlier words again (your request of
# 16 December 2026).
TILES = {
    'heading': 'Automate your office – use a platform that works for everyone',
    'lead': 'Each part of EquiTab uses the same records, so you enter a job only once.',
    'tiles': [
        {**FEATURE_TILES['horses'], 'key': 'horses'},
        {**FEATURE_TILES['locations'], 'key': 'locations'},
        {**FEATURE_TILES['owners'], 'key': 'owners', 'title': 'Owners', 'line': 'Owners, shares and weekly owner updates.',
         'parts': [('owners', 'Owners'), ('updates', 'Owner updates')], 'card': FEATURE_TILES['updates']['card']},
        {**FEATURE_TILES['health'], 'key': 'charges', 'title': 'Charge tracking',
         'line': 'Farrier, vet, feed, hay and extras, all billed.',
         'parts': [('health', 'Farrier and vet'), ('feed', 'Feed and hay'), ('extras', 'Extras from the yard')],
         'card': FEATURE_TILES['feed']['card']},
        {**FEATURE_TILES['finances'], 'key': 'finances', 'title': 'Finance and invoices'},
    ],
    'more': {'title': 'See more', 'line': 'More in EquiTab, and what comes next.',
             'also': ['Staff and the rota', 'Door tags, for racing yards', 'Never miss a thing'],
             'soon': ['Training', 'Breeding'], 'button': 'See all features'},
}

# The Features page, /features/ (your request of 15 December 2026: one page,
# in the tile design of Home). The old pages /features/yard/, /features/manage/
# and /features/office/ go to its parts (FEATURE_ANCHORS). Each part: its
# tiles. Each tile folds over to show its feature groups (FEATURE_DETAILS).
FEATURES_PAGE = {
    'title': 'Features: horses, owners, charges and invoices | EquiTab',
    'description': 'See each part of EquiTab working: horses, stables and fields, health and feed, owners and owner '
                   'updates, extras, invoices and Xero, and staff and the rota.',
    'heading': 'See each part of EquiTab working',
    'lead': 'Pick a part. It plays a short demo of the app.',
    'og_image': 'marketing/og/yard.jpg',
    'og_image_alt': 'EquiTab features: the Locations screen, in an example yard.',
    'parts': [
        {'key': 'yard', 'name': 'Yard', 'line': 'Know where every horse is, and what it\'s due.',
         'tiles': ['horses', 'locations', 'health', 'feed', 'doortags', 'notifications']},
        {'key': 'office', 'name': 'Office', 'line': 'Bill every owner correctly, with less admin.',
         'tiles': ['owners', 'portal', 'extras', 'finances', 'rota', 'accounts']},
        {'key': 'coming', 'name': 'Coming soon', 'line': 'Training and Breeding, in Pro.',
         'tiles': ['training', 'breeding']},
    ],
}
# The back of each tile on the Features page (your request of 16 December
# 2026: each tile folds over to show what is in it, in place of the
# "Everything in ..." cards that were under the tiles). For each tile, the
# feature groups (GROUPS) whose points it shows, with their help guides.
# Door tags shows DOOR_TAG's points, Never miss a thing its demo's line,
# Payment portal PORTAL's, Accounts and tax ACCOUNTS', and Training and
# Breeding their points from COMING.
FEATURE_DETAILS = {'horses': ['horses'], 'locations': ['stables', 'maps'], 'health': ['health'], 'feed': ['feed'],
                   'owners': ['owners', 'updates'], 'extras': ['charges'],
                   'finances': ['invoicing', 'xero'], 'rota': ['staff']}
# The back of the Payment portal tile (your request of 16 December 2026; the
# points of the partner's owner page). Owners pay by Apple Pay, from a
# payment link, or by Direct Debit (your answer of 16 December 2026).
PORTAL = {'line': 'Each owner gets their own page: the bill you send is the page they see. Fewer phone calls, and '
                  'bills paid on time.',
          'points': ['Their bill, any time: the month so far, on any phone or computer',
                     'Every cost explained: the date, what it was and their share',
                     'Their horses, and what they own of each',
                     'A notice when a large cost is added',
                     'Pay by Apple Pay from a payment link, or by Direct Debit',
                     'You see each bill viewed and paid']}
# The back of the Accounts and tax tile: what our team does, and when (FINANCES).
ACCOUNTS = {'line': 'A service add-on. Our team keeps your books, manages your HMRC returns and offers strategic '
                    'advice.',
            'link': 'Ask about finances'}
# Where each old feature page goes on /features/ (views.feature): a part of FEATURES_PAGE.
FEATURE_ANCHORS = {'yard': 'yard', 'office': 'office', 'manage': 'coming'}

# Features, a small picture on the back of three Office tiles (your request
# of 16 December 2026: the clear pictures of the partner's finance page; at
# first in the cards on Features, now on the tiles' backs, FEATURE_DETAILS).
# Each shows one step of a charge's way to the books, in the example yard (every name invented; the amounts are an example, not
# a claim). The owner portal picture is left out: the portal is not out yet.
#   owners:    a cost split between co-owners by their shares
#   charges:   an extra from the yard, checked by the office, then billed
#   invoicing: an owner's invoice, each line with their share, and paid
#   xero:      the invoice and its payment, in Xero and back in EquiTab
FEATURE_VISUALS = {
    'owners': {'kind': 'split', 'title': 'Vet visit', 'meta': 'Ember Lad', 'total': '£186.00',
               'note': 'Split between 3 owners',
               'rows': [('Helen Marsh', 50, '£93.00'), ('Tom Hart', 30, '£55.80'), ('Dan Price', 20, '£37.20')]},
    'charges': {'kind': 'steps', 'title': 'Full clip', 'meta': 'Ember Lad', 'total': '£45.00',
                'rows': [('Added from the yard', 'Groom, 9 Dec'), ('Approved by the office', 'Office, 9 Dec'),
                         ('On the month\'s invoice', '1 Jan')]},
    'invoicing': {'kind': 'bill', 'title': 'Helen Marsh', 'meta': 'Ember Lad, 50% share', 'total': '£473.00',
                  'state': 'Paid',
                  'rows': [('Full livery', '31 days', '£310.00'), ('Farrier, full set', '4 Dec', '£47.50'),
                           ('Vet visit', '8 Dec', '£93.00'), ('Full clip', '9 Dec', '£22.50')]},
    'xero': {'kind': 'checks', 'title': 'INV00074', 'meta': 'Helen Marsh', 'total': '£473.00',
             'rows': ['Sent to Xero', 'Paid in Xero', 'Marked paid in EquiTab']},
}

# Door tags for racing yards (docs/DOOR_TAGS_PLAN.md, steps 1 to 3, built on
# 14 December 2026): a name tag for each stable door, filled from the horse
# record, in the owner's racing colours. On in a yard when racing is on for
# it (RACING_ENABLED, on by default, and the yard's own switch, which we set
# up), so the site says it is for racing yards. The example tag is drawn by
# the app's own tag code (marketing/demo.py, door_tag): Copper Comet as on
# Home (PEDIGREE) and the racing example. Every name is invented.
DOOR_TAG = {
    'title': 'Door tags in your owners\' colours',
    'lead': 'Print a name tag for each stable door. EquiTab fills it from the horse\'s record, in the racing colours '
            'of its owner.',
    'points': [
        'Name, box, breeding, age and owners, from the horse\'s record',
        'Each owner\'s racing colours, drawn and said in words',
        'Change a line for the tag only: the horse\'s record stays as it is',
        'Five sizes, from C7 to A5: one tag on a page, or many on A4 with cut lines',
        'Print the tags of a whole barn in one go, in box order',
        'On 1 January every age goes up: EquiTab reminds you to print them again',
    ],
    'colours': {'body': 'royal_blue', 'body_design': 'chevron', 'body_design_colour': 'white', 'sleeves': 'red',
                'cap': 'white'},
    'tag': {'name': 'Copper Comet', 'box': 'Box 1', 'breeding': 'Kilbrook Star (IRE) – Silver Lark (GB)',
            'dam_line': 'Dam by Harbour Light (FR)', 'born_year': 2023, 'born_words': 'bay filly',
            'owners': 'Olivia Reed and James Whitlock', 'notes': 'Box walker. Feed last.'},
    'caption': 'An example door tag in EquiTab, C6 size. Copper Comet, box 1: the header is in royal blue, the main '
               'colour of her owner\'s silks, with a drawing of the silks (royal blue, white chevron, red sleeves, '
               'white cap), her breeding, her age, her two owners and a note for the door.',
}

# "In the yard, on your phone" on Home (_on_the_move.html; your request of 11
# December 2026), in place of Yard and Office and "One record, used
# everywhere". All true of the app today: a groom with "Request charges"
# opens the horse, selects Record, then Request charge, picks a service from
# the price list and sends it to the Office; the Office approves it, and it
# goes on the owner's next invoice (help: charges-and-invoices). Record has
# the health jobs. EquiTab installs on an iPhone or Android phone, opens on the
# full screen, and can send a notification of the work due today (help:
# install-the-app). The rows, the service and its price are invented, as in
# the demo yard (tools/demo_videos/seed_demo.py).
MOBILE = {
    'heading': 'In the yard, on your phone',
    'lead': 'Add a charge or record a job where it happens. The office checks it, and it goes on the owner\'s '
            'next invoice.',
    'points': [
        ('invoicing', 'Add charges on the move',
         'Pick a service from your price list and send it. When the office approves it, it is on the owner\'s '
         'next invoice.'),
        ('health', 'Record jobs as you do them',
         'Vaccinations, farrier and vet visits, worming and egg counts, from the horse.'),
        ('phone', 'An app on your home screen',
         'Install EquiTab on an iPhone or Android phone. It opens on the full screen, and it can tell you the work '
         'due today.'),
        # Your request of 18 December 2026: notes, notifications, splits and receipts.
        ('chat', 'Add notes to a horse',
         'Write a note in the horse\'s diary, from the stable door. The whole team can read it.'),
        ('bell', 'Get notifications in real time',
         'Your phone tells you when a horse moves, a charge needs approval or an invoice is paid.'),
        ('percent', 'Split charges, quicker',
         'Split a bill between co-owners, or across the horses in a field, in a few taps.'),
        ('receipt', 'Log receipts on the move',
         'Take a photo of a receipt when you pay. It goes to the office with the cost.'),
    ],
    # The list of horses on the phone: name, about, owner, where, the colour of the round picture.
    'rows': [
        ('Archie', '8yo · Bay · Gelding', 'James Whitlock', 'Barn B', 'bay'),
        ('Bonnie', '11yo · Skewbald · Mare', 'Nina Shah', 'Bottom Paddock', 'brown'),
        ('Clover', '10yo · Chestnut · Mare', 'Amy Cole', 'Mare Paddock', 'chestnut'),
        ('Duke', '15yo · Grey · Gelding', 'Tom Hart', 'Barn A', 'grey'),
        ('Ember', '7yo · Chestnut · Mare', 'Helen Marsh', 'Barn B', 'chestnut'),
        ('Fern', '12yo · Bay · Mare', 'Olivia Reed', 'Mare Paddock', 'bay'),
        ('Flint', '10yo · Grey · Gelding', 'Mark Ellis', 'Top Field', 'grey'),
        ('Hazel', '5yo · Roan · Mare', 'Sarah Jones', 'Long Meadow', 'brown'),
    ],
    # Record, on the horse: each item as the app lists it, with its icon (a symbol in _on_the_move.html).
    'record': [('syringe', 'Vaccination'), ('shoe', 'Farrier visit'), ('flask', 'Worming'), ('drop', 'Egg count'),
               ('steth', 'Vet visit'), ('heart', 'Condition'), ('pound', 'Request charge')],
    'service': 'Extra hay — £4.50',
    'caption': 'EquiTab on a phone, in an example yard. In the list of horses, Fern is opened. Record, then Request '
               'charge: Extra hay, £4.50, from the price list, is sent to the Office to approve. In the Office it '
               'is approved, and it goes on Olivia Reed\'s next invoice.',
}

# The pedigree on Home (_pedigree_build.html): an invented racehorse and
# its family, with racing-style names, as the horse page shows a pedigree
# (templates/pedigree/_tree.html). None is a real horse we know of.
PEDIGREE = {
    'horse': {'name': 'Copper Comet', 'sfx': 'IRE', 'meta': '2023 · Bay filly'},
    'sire': {'name': 'Kilbrook Star', 'sfx': 'IRE', 'meta': '2014 · Bay', 'rel': 'Sire'},
    'dam': {'name': 'Silver Lark', 'sfx': 'GB', 'meta': '2015 · Chestnut', 'rel': 'Dam'},
    'grand': [
        {'name': 'Northern Ember', 'sfx': 'GB', 'meta': '2006 · Bay', 'rel': 'Sire\'s sire'},
        {'name': 'Hollow Bay', 'sfx': 'IRE', 'meta': '2008 · Brown', 'rel': 'Sire\'s dam'},
        {'name': 'Harbour Light', 'sfx': 'FR', 'meta': '2005 · Grey', 'rel': 'Dam\'s sire'},
        {'name': 'Wild Meadow', 'sfx': 'GB', 'meta': '2009 · Bay', 'rel': 'Dam\'s dam'},
    ],
    'owner': 'Helen Marsh',
    'place': 'Barn A, box 4',
}

# "Location to Horse View", the Home hero's demo (_location_to_horse.html):
# the fields on its map (the yard's own field names, with their state) and
# the horses in The Big Field. The horses' names and owners are invented;
# four rows have real photos (static/marketing/l2h/avatar-n.webp), the
# second the horse of the quick view. (name, state, count, fill % or None)
L2H_FIELDS = [
    ('The Big Field', 'Grazing · in use · 9.2 ha', '6/18', 33),
    ('Front field', 'Grazing · rested 98 days · 1.6 ha', '3', None),
    ('Top Left of Drive', 'Grazing · in use · 1.4 ha', '1/6', 17),
    ('Bottom field', 'Empty · 4.8 ha', '0/12', None),
    ('Pony Paddocks', 'Rested · 17 days · 0.5 ha', '0', None),
    ('Sheep race field', 'Rested · 94 days · 2.6 ha', '0', None),
]
L2H_HORSES = [
    ('Juniper', 'Tom Hart', '10 Aug', ''),
    ('Ember Lad', 'Helen Marsh', '19 Sep', 'marketing/l2h/avatar-1.webp'),
    ('Kestrel', 'Raj Patel', '22 Sep', 'marketing/l2h/avatar-2.webp'),
    ('Domino', 'Claire Moss', '25 Sep', 'marketing/l2h/avatar-3.webp'),
    ('Maple', 'Amy Cole', '23 Nov', 'marketing/l2h/avatar-4.webp'),
    ('Otis', 'Sarah Jones', '25 Nov', ''),
]

# The section under the hero (your request of 15 December 2026): the two
# things we offer, as two large panels side by side, each with a small
# diagram, a title and one line. The CRM is the software. "Finances &
# payroll" is a service add-on: our team keeps the yard's books, runs
# payroll and files VAT and tax returns. Since 16 December 2026 (your
# request) the two panels are one flow: the CRM's Invoices node is joined
# across the gap to the payments that go into the books, the diagrams play
# one after the other, and a row of three results lights up in step. The
# heading says that each part helps the other; under it, the visit changes
# ("From a farrier visit to a paid invoice", as the section said before).
# Each diagram is decoration (aria-hidden): the titles, the lines and the
# results say it in words. Positions are in % of the square panel (the SVG
# lines use the same 0-100 box). Each node is (label, detail, icon, x, y).
# BRIDGE_Y: the height of the line that joins the two panels; the CRM's
# Invoices node and the payments in Finances sit on it.
# The visit in the section's smaller line: "From a <visit> visit to a paid
# invoice". It changes about every 2 seconds, with a button to pause it.
# Each takes "a", not "an". Screen readers hear the whole list once.
INVOICE_VISITS = ['farrier', 'vet', 'dentist', 'chiro', 'physio', 'saddler']
INVOICE_VISITS_SAID = ', '.join(INVOICE_VISITS[:-1]) + ' or ' + INVOICE_VISITS[-1]
OFFERS_BRIDGE_Y = 22
OFFERS = {
    'heading': 'Better records make better books',
    'crm': {
        'title': 'Yard Management App',
        'line': 'Every horse, owner, job and bill in one place. Invoices are made from the records.',
        'link': 'See the features',
        'hub': ('Juniper', 'Full training · Top Barn'),
        'nodes': [
            ('Owners', 'Tom Hart', 'owners', 22, 22),
            ('Invoices', 'Sent to owners', 'invoicing', 79, OFFERS_BRIDGE_Y),
            ('Locations', 'Top Field', 'locations', 20, 58),
            ('Health', 'Farrier due', 'health', 80, 58),
            ('Staff', 'On the rota', 'staff', 27, 85),
            ('Xero', 'Paid', 'xero', 73, 85),
        ],
    },
    'finances': {
        'title': 'Finances & payroll',
        'badge': 'Service add-on',
            'line': 'Our team keeps your books, runs payroll and files your VAT and tax returns.',
        'link': 'Ask about finances',
        'source': ('Invoices paid', '£8,420 this month', 24, OFFERS_BRIDGE_Y),
        'books': 'Your books',
        'nodes': [
            ('Bookkeeping', 'Each month', 'receipt', 14, 79),
            ('Payroll', 'Staff paid', 'staff', 38, 79),
            ('VAT', 'Filed', 'percent', 62, 79),
            ('Tax return', 'Year end', 'calendar', 86, 79),
        ],
    },
    # What the two together give a yard, in the order the flow reaches them.
    'results': [
        ('Better admin, faster', 'Invoices are made from the yard\'s records. Nobody types them twice.'),
        ('Paid sooner', 'Invoices go to owners as soon as the month ends.'),
        ('Books kept', 'Payments go straight to our team for bookkeeping, VAT and payroll.'),
    ],
}


def offer_panels():
    """OFFERS with the diagrams' lines drawn: an SVG path (in the panel's
    0-100 box) from the middle to each node, and each node's nudge on hover
    (it moves a little away from the middle). Used by Home (_offers.html)."""
    crm, fin = OFFERS['crm'], OFFERS['finances']
    y = OFFERS_BRIDGE_Y
    sx, sy = fin['source'][2], fin['source'][3]

    def curve(x, y):
        # From the CRM's middle card (50, 50) to a node, bent a little to one side.
        mx, my = (50 + x) / 2, (50 + y) / 2
        bend = 0.18
        cx, cy = mx - (y - 50) * bend, my + (x - 50) * bend
        return f'M50 50Q{cx:g} {cy:g} {x:g} {y:g}'

    def node(label, detail, icon, x, y, path, n):
        return {'label': label, 'detail': detail, 'icon': icon, 'x': x, 'y': y, 'path': path, 'n': n,
                'out': label == 'Invoices',
                'dx': round((x - 50) / 50 * 6, 1), 'dy': round((y - 50) / 50 * 6, 1)}

    return {
        **OFFERS, 'bridge_y': y,
        'crm': {**crm, 'out': f'M79 {y}H100',
                'nodes': [node(*item, curve(item[3], item[4]), n) for n, item in enumerate(crm['nodes'])]},
        # The bridge comes in at the left edge to the paid invoices, which go into the books (50, 44), then
        # down to each job (top of its card at y 70).
        'finances': {**fin, 'in': f'M0 {y}H{sx:g}', 'feed': f'M{sx:g} {sy + 5:g}C{sx:g} 32 50 30 50 36',
                     'nodes': [node(*item, f'M50 52C50 61 {item[3]:g} 61 {item[3]:g} 70', n)
                               for n, item in enumerate(fin['nodes'])]},
    }


# The Manage area: not out yet. When they are out, they are in every
# yard's price too. A design partner uses them first and helps shape them.
# On Home each is a greyed tab after the films ("Coming soon"): a still of
# it in the demo yard (static/marketing/videos/<still>), the explainer and
# the points.
COMING = [
    {'key': 'training', 'icon': 'training', 'name': 'Training', 'status': 'Coming very soon',
     'line': 'Track each horse\'s work, fitness and race entries.',
     'explainer': 'Track each horse\'s work, lot by lot. Enter horses in races, and track their fitness and '
                  'condition.',
     'still': 'training.jpg',
     'points': ['Track each horse\'s work', 'Enter horses in races', 'Track fitness and condition']},
    {'key': 'breeding', 'icon': 'breeding', 'name': 'Breeding', 'status': 'Coming very soon',
     'line': 'Coverings, scans, foaling and pedigree, for studs.',
     'explainer': 'Keep every mare, covering, scan and foal in one place, with what is due next.',
     # A frame of the training film at 18 s, on Breeding (ffmpeg -ss 18).
     'still': 'breeding.jpg',
     'points': ['Coverings and scans', 'Foaling dates', 'A pedigree tree for each horse']},
]
# The words under each one on Home, and the topic of its sign-up link.
PARTNER = {'line': 'In Pro when it\'s out. Design partners use it first and help shape it.',
           'button': 'Become a design partner', 'topic': 'partner'}
_COMING = {item['key']: item for item in COMING}


# The public help guide for each feature group (content.HELP_CENTRE): the
# feature pages link to it, so a yard can see how it works before it buys.
GROUP_GUIDES = {
    'horses': 'horses', 'health': 'health', 'stables': 'locations', 'feed': 'feed', 'maps': 'locations',
    'owners': 'owners', 'staff': 'staff', 'invoicing': 'charges-and-invoices', 'charges': 'charges-and-invoices',
    'xero': 'xero',
}

# Every feature group, for checks (tests).
FEATURES = GROUPS + [EVERY_YARD]


def areas():
    """The three areas, each with its feature groups (Manage: what is coming)."""
    return [{**area, 'groups': [group for group in GROUPS if group['area'] == area['key']],
             'coming': COMING if area['key'] == 'manage' else []} for area in AREAS]


# The short films of the app (tools/demo_videos/), in an example yard with
# invented horses and people. Each is in one area. The steps and their
# times come from the film's captions file (marketing/videos.py). "shows"
# names the feature groups (or add-ons) that the film shows. Home shows
# short films cut from these (HOME_FILMS, below).
VIDEOS = [
    {'key': 'locations', 'area': 'yard', 'title': 'Locations',
     'line': 'Every site and field on a map, and who\'s in each. Move a group of horses in one step, and record '
             'feed by the field.',
     'shows': ['maps', 'feed']},
    {'key': 'horses', 'area': 'yard', 'title': 'Horses',
     'line': 'Find a horse, open its record and add a vaccination. It\'s on the horse\'s timeline straight away.',
     'shows': ['horses', 'health']},
    {'key': 'health', 'area': 'yard', 'title': 'Health',
     'line': 'See what\'s due and what\'s overdue. Vet visits are logged with the reason and the cost, and injuries '
             'are followed up.',
     'shows': ['health']},
    {'key': 'arrival', 'area': 'yard', 'title': 'A horse comes back',
     'line': 'When a horse comes back, its old record is still there. Log the arrival and it\'s back on the yard and '
             'on the owner\'s bill.',
     'shows': ['horses', 'invoicing']},
    # "soon": the features are not out, so the pages show a still under a
    # sand tint with "Coming very soon", not the film (_soon_still.html).
    {'key': 'training', 'area': 'manage', 'title': 'Training and Breeding', 'soon': True,
     'line': 'Plan each horse\'s work, lot by lot, and see the week at a glance. Keep every mare, covering and foal '
             'in one place.',
     'shows': ['training', 'breeding']},
    {'key': 'office', 'area': 'office', 'title': 'Invoices',
     'line': 'Open an owner to see their horses, extras and invoices. Make the invoice from the month\'s records, and '
             'email it to the owner.',
     'shows': ['owners', 'invoicing']},
    {'key': 'charges', 'area': 'office', 'title': 'Charges and the rota',
     'line': 'Add an extra to one horse or a whole group, and it goes on the next invoice. The video ends with the '
             'week\'s staff rota.',
     'shows': ['charges', 'staff']},
]
# "See it working" on Home: a tab for each, in this order, then Training
# and Breeding (COMING, "Coming soon"). Each tab plays one short film, made
# from steps of the full films (tools/demo_videos/quick.py): "parts" names
# each full film and the steps (their captions) it keeps, in order; "speed"
# is how much faster it plays. Each is 10 to 16 seconds. Decision of
# 9 December 2026: Locations takes in Arrivals, Finances joins Charges and
# Invoices, and Health shows the vet and the condition tracker.
HOME_FILMS = [
    {'key': 'horses', 'tab': 'Horses', 'title': 'Horses', 'speed': 1.3,
     'line': 'Find a horse, open its record and add a vaccination. It\'s on the horse\'s timeline straight away.',
     'parts': [('horses', ['Open a horse beside the list', 'Step from horse to horse',
                           'Record a vaccination in two taps'])]},
    {'key': 'locations', 'tab': 'Locations', 'title': 'Locations and arrivals', 'speed': 1.5,
     'line': 'Every field on a map, and who\'s in each. Move a group of horses in one step. Log a horse\'s '
             'arrival, and it\'s on the yard and on the owner\'s bill.',
     'parts': [('locations', ['See each field on the map', 'Move a group in one step']),
               ('arrival', ['Log the arrival', 'Back on the yard and on the bill'])]},
    {'key': 'finances', 'tab': 'Finances', 'title': 'Charges and invoices', 'speed': 1.5,
     'line': 'Add an extra to one horse or a whole group. Each owner\'s invoice is made from the month\'s '
             'records, and sent by email.',
     'parts': [('charges', ['Charge one horse or many']),
               ('office', ['Made from the month\'s records', 'Send it', 'Emailed to the owner'])]},
    {'key': 'health', 'tab': 'Health', 'title': 'Vet visits and conditions', 'speed': 1.15,
     'line': 'Log each vet visit with the reason and the cost. Track injuries and conditions, and follow '
             'each one up.',
     'parts': [('health', ['Vet visits, with the reason and the cost', 'Injuries and conditions, followed up'])]},
]
# "See it working" on Home, moved by the scroll (decision of 10 December
# 2026; templates/marketing/_see_it.html). A tab for each, in this order,
# then Training and Breeding (COMING). "film" is the full film (VIDEOS) that
# "Watch the full video" opens, on its area's page; its poster is the
# still without the script. "steps" (made from the screenshots of each
# flow) moves the demo: each step has "at", how far through the demo's
# scroll it happens (0 to 1); "on" and "off", the classes it sets on the
# demo; "move", where the pointer goes (data-sd-at); "click"; and "cam",
# the part of the screen to show on a phone (PARTS). Without steps, the
# demo is its still.
SCROLL_DEMOS = [
    # "Dashboard to Horses" (templates/marketing/see_it/_horses.html).
    {'key': 'horses', 'tab': 'Horses', 'icon': 'horses', 'film': 'horses',
     'title': 'Horses',
     'line': 'From the dashboard to any horse in two clicks. Record a vet visit, and it\'s on the horse\'s '
             'timeline straight away.',
     'caption': 'The dashboard shows the month\'s calendar and the yard\'s latest news. Horses opens the list of '
                'horses. Fern\'s quick view opens, and a vet visit is recorded: Meadow Vets, an annual check, '
                '£65.00. It shows at the top of Fern\'s timeline.',
     'steps': [
         {'at': .05, 'move': 'yard', 'cam': 'nav'},
         {'at': .11, 'click': True, 'on': ['yard-open']},
         {'at': .15, 'move': 'nav-horses'},
         {'at': .21, 'click': True, 'on': ['at-list'], 'cam': 'list'},
         {'at': .27, 'move': 'row'},
         {'at': .33, 'click': True, 'on': ['at-quick'], 'cam': 'quick'},
         {'at': .40, 'move': 'record'},
         {'at': .45, 'click': True, 'on': ['menu']},
         {'at': .50, 'move': 'vet'},
         {'at': .55, 'click': True, 'off': ['menu'], 'on': ['at-form'], 'cam': 'form'},
         {'at': .60, 'move': 'vetpick'},
         {'at': .64, 'click': True, 'on': ['vet-picked']},
         {'at': .68, 'move': 'reason'},
         {'at': .71, 'click': True, 'on': ['typed']},
         {'at': .75, 'move': 'cost'},
         {'at': .78, 'click': True, 'on': ['costed'], 'cam': 'formfoot'},
         {'at': .82, 'move': 'save'},
         {'at': .87, 'click': True, 'off': ['at-form'], 'on': ['done', 'toast'], 'cam': 'quickline', 'move': None},
     ],
     # On a phone, the part of the 1280 x 836 screen to show: [x, y, width, height].
     'parts': {'start': [200, 36, 560, 700], 'nav': [0, 36, 470, 590], 'list': [200, 36, 560, 700],
               'quick': [826, 36, 454, 568], 'form': [712, 36, 568, 710], 'formfoot': [712, 126, 568, 710],
               'quickline': [826, 268, 454, 568]}},
    # "Locations Move Horse" (templates/marketing/see_it/_locations.html).
    # The tab says "Stables and fields" for racing yards (your request of 13 December 2026): it opens the barns
    # and shows who is in each stable.
    {'key': 'locations', 'tab': 'Stables and fields', 'icon': 'locations', 'film': 'locations',
     'title': 'Stables and fields',
     'line': 'Every barn, stable and field, with who\'s in each. Move a horse in a few clicks, and the whole '
             'team sees it.',
     'caption': 'The map of Hill Farm shows each field. Barns zooms in to the stables: five horses are there. '
                'Saffron\'s quick view opens, and Saffron is moved to The Big Field. The stables then show four '
                'horses.',
     'steps': [
         {'at': .04, 'move': 'site', 'cam': 'top'},
         {'at': .09, 'click': True, 'on': ['sites']},
         {'at': .13, 'move': 'site-hill'},
         {'at': .17, 'click': True, 'off': ['sites']},
         {'at': .21, 'move': 'barns', 'cam': 'panel'},
         {'at': .25, 'click': True, 'on': ['at-barns'], 'cam': 'map'},
         {'at': .31, 'move': 'barn', 'cam': 'panel'},
         {'at': .35, 'click': True, 'on': ['at-barn']},
         {'at': .40, 'move': 'horse'},
         {'at': .44, 'click': True, 'on': ['at-quick'], 'cam': 'quick'},
         {'at': .50, 'move': 'move'},
         {'at': .54, 'click': True, 'off': ['at-quick'], 'on': ['at-form'], 'cam': 'form'},
         {'at': .58, 'move': 'newloc'},
         {'at': .61, 'click': True, 'on': ['opts']},
         {'at': .65, 'move': 'opt'},
         {'at': .68, 'click': True, 'off': ['opts'], 'on': ['picked']},
         {'at': .72, 'move': 'more'},
         {'at': .75, 'click': True, 'on': ['more'], 'cam': 'formfoot'},
         {'at': .80, 'move': 'go'},
         {'at': .86, 'click': True, 'off': ['at-form'], 'on': ['moved', 'toast'], 'cam': 'panel', 'move': None},
     ],
     'parts': {'start': [200, 36, 560, 700], 'top': [200, 36, 520, 650], 'panel': [206, 86, 392, 490],
               'map': [560, 86, 560, 700], 'quick': [826, 36, 454, 568], 'form': [712, 36, 568, 710],
               'formfoot': [712, 126, 568, 710]}},
    # "Office Often Invoices", your label (read as Office → Owner → Invoices), in two parts:
    # Owners makes the invoice (see_it/_owners.html), Finances sends it (see_it/_finances.html).
    {'key': 'owners', 'tab': 'Owners', 'icon': 'owners', 'film': 'office',
     'title': 'Owners',
     'line': 'Each owner\'s horses, charges and invoices in one place. Make the month\'s invoice from the '
             'records in two clicks.',
     'caption': 'The Office dashboard, then the list of owners. Helen Marsh\'s quick view shows her five horses '
                'and one charge not billed yet. Create invoice shows each horse\'s livery and the farrier '
                'visit, £920.00, and the invoice is made.',
     'steps': [
         {'at': .05, 'move': 'nav-owners', 'cam': 'nav'},
         {'at': .12, 'click': True, 'on': ['at-list'], 'cam': 'list'},
         {'at': .19, 'move': 'row'},
         {'at': .25, 'click': True, 'on': ['at-quick'], 'cam': 'quick'},
         {'at': .33, 'move': 'create'},
         {'at': .38, 'click': True, 'on': ['at-form'], 'cam': 'form'},
         {'at': .47, 'move': 'preview', 'on': ['preview'], 'cam': 'formmid'},
         {'at': .58, 'move': 'make', 'cam': 'formfoot'},
         {'at': .65, 'click': True, 'off': ['at-form'], 'on': ['made', 'toast'], 'cam': 'quickfoot', 'move': None},
     ],
     'parts': {'start': [200, 36, 560, 700], 'nav': [0, 36, 470, 590], 'list': [200, 36, 560, 700],
               'quick': [826, 36, 454, 568], 'quickfoot': [826, 268, 454, 568], 'form': [712, 36, 568, 710],
               'formmid': [712, 126, 568, 710], 'formfoot': [712, 126, 568, 710]}},
    {'key': 'finances', 'tab': 'Finances', 'icon': 'invoicing', 'film': 'charges',
     'title': 'Finances',
     'line': 'Check each invoice, the owner and the PDF in one place. Send it, and it goes to the owner and to '
             'Xero.',
     'caption': 'The list of invoices: INV00074 for Helen Marsh is at the top, not sent yet. Its quick view shows '
                'the invoice, the owner and the PDF. Send invoice emails it to Helen Marsh and sends it to Xero.',
     'steps': [
         {'at': .04, 'move': 'row', 'cam': 'list'},
         {'at': .10, 'click': True, 'on': ['at-quick'], 'cam': 'quick'},
         {'at': .17, 'move': 'tab-owner'},
         {'at': .21, 'click': True, 'on': ['tab-owner']},
         {'at': .28, 'move': 'tab-pdf'},
         {'at': .32, 'click': True, 'off': ['tab-owner'], 'on': ['tab-pdf']},
         {'at': .40, 'move': 'tab-inv'},
         {'at': .44, 'click': True, 'off': ['tab-pdf']},
         {'at': .50, 'move': 'send'},
         {'at': .55, 'click': True, 'on': ['sending'], 'cam': 'send', 'move': None},
         {'at': .61, 'on': ['flying']},
         {'at': .69, 'on': ['sent']},
         {'at': .78, 'off': ['sending', 'flying'], 'on': ['synced', 'toast'], 'cam': 'quick'},
     ],
     'parts': {'start': [200, 36, 560, 700], 'list': [200, 36, 560, 700], 'quick': [826, 36, 454, 568],
               'send': [466, 100, 548, 685]}},
    # "Health Actions" (templates/marketing/see_it/_health.html).
    {'key': 'health', 'tab': 'Health', 'icon': 'health', 'film': 'health',
     'title': 'Health',
     'line': 'See what\'s due and what\'s overdue. Log the farrier and the vet in seconds, with photos of '
             'each injury.',
     'caption': 'The Health page shows what is due. Farrier: six horses are due; a visit for Bramble is added, '
                'and Bramble is no longer due. Vet: a visit for a cut leg has three photos; the first opens.',
     'steps': [
         {'at': .01, 'on': ['live']},
         {'at': .04, 'move': 'nav-farrier', 'cam': 'nav'},
         {'at': .09, 'click': True, 'on': ['at-farrier'], 'cam': 'list'},
         {'at': .14, 'move': 'add'},
         {'at': .18, 'click': True, 'on': ['at-form'], 'cam': 'form'},
         {'at': .23, 'move': 'fhorse'},
         {'at': .26, 'click': True, 'on': ['hopts']},
         {'at': .30, 'move': 'hopt'},
         {'at': .33, 'click': True, 'off': ['hopts'], 'on': ['hpicked']},
         {'at': .37, 'move': 'fwork'},
         {'at': .40, 'click': True, 'on': ['worked']},
         {'at': .44, 'move': 'fcost'},
         {'at': .47, 'click': True, 'on': ['priced']},
         {'at': .51, 'move': 'fsave'},
         {'at': .55, 'click': True, 'off': ['at-form'], 'on': ['saved', 'toast'], 'cam': 'list', 'move': None},
         {'at': .62, 'move': 'nav-vet', 'off': ['toast'], 'cam': 'nav'},
         {'at': .66, 'click': True, 'on': ['at-vet'], 'cam': 'list'},
         {'at': .72, 'move': 'photo'},
         {'at': .76, 'click': True, 'on': ['at-photo'], 'cam': 'photo', 'move': None},
         {'at': .84, 'on': ['zoom']},
     ],
     'parts': {'start': [200, 36, 560, 700], 'nav': [0, 36, 470, 590], 'list': [200, 36, 560, 700],
               'form': [712, 36, 568, 710], 'photo': [236, 60, 560, 700]}},
    # "Notifications", tagline "Never miss a thing" (templates/marketing/see_it/_notifications.html).
    {'key': 'notifications', 'tab': 'Notifications', 'icon': 'bell', 'film': None,
     'title': 'Never miss a thing',
     # Remade on 15 December 2026: the day's summary by email and on the phone, then Needs action. No
     # WhatsApp and no "Reply YES": they are not built.
     'line': 'One summary of the work to do each day, by email and on your phone. Do each job from the list.',
     'caption': 'At 07:00 the day\'s summary comes by email and on the phone: a vaccination is five days overdue '
                'for three horses. In EquiTab, Needs action shows it, and Record vaccination records it for all three.',
     'steps': [
         {'at': .04, 'on': ['reminding'], 'cam': 'cards'},
         {'at': .14, 'on': ['delivered']},
         {'at': .26, 'off': ['reminding'], 'move': 'nav-notes', 'cam': 'nav'},
         {'at': .32, 'click': True, 'on': ['at-notes'], 'cam': 'panel'},
         {'at': .42, 'move': 'tab-need'},
         {'at': .48, 'click': True, 'on': ['need']},
         {'at': .58, 'move': 'record'},
         {'at': .64, 'click': True, 'on': ['recorded']},
         {'at': .76, 'on': ['toast'], 'move': None},
     ],
     'parts': {'start': [200, 36, 560, 700], 'nav': [0, 300, 470, 536], 'panel': [200, 36, 460, 575],
               'cards': [650, 100, 600, 750]}},
    # "Owner updates" (templates/marketing/see_it/_updates.html; 15 December 2026, from your screenshots of
    # Owners → Updates): the weekly update gets the yard's word, plans, photos and a voice note, then goes out.
    {'key': 'updates', 'tab': 'Owner updates', 'icon': 'mail', 'film': None,
     'title': 'Owner updates',
     'line': 'EquiTab drafts each horse\'s update every week. Add your word, photos and a voice note, then send it.',
     'caption': 'Owners, Updates: Olivia Reed\'s update for Copper Comet needs the yard\'s word. Add your word '
                'opens the form: a word from the yard, plans, two photos and a voice note. Saved, it is ready, and '
                'Send now sends it to both of Copper Comet\'s owners.',
     'steps': [
         {'at': .05, 'move': 'row-olivia', 'cam': 'list'},
         {'at': .11, 'click': True, 'on': ['at-quick'], 'cam': 'panel'},
         {'at': .2, 'move': 'add-word'},
         {'at': .26, 'click': True, 'on': ['at-form'], 'cam': 'form', 'move': None},
         {'at': .34, 'on': ['typed']},
         {'at': .42, 'on': ['planned']},
         {'at': .5, 'on': ['photos']},
         {'at': .56, 'move': 'voice'},
         {'at': .62, 'click': True, 'on': ['voiced']},
         {'at': .68, 'move': 'save'},
         {'at': .73, 'click': True, 'on': ['saved'], 'off': ['at-form'], 'cam': 'panel', 'move': None},
         {'at': .82, 'move': 'send'},
         {'at': .88, 'click': True, 'on': ['toast'], 'move': None},
     ],
     'parts': {'start': [200, 36, 600, 700], 'list': [200, 36, 600, 700], 'panel': [806, 36, 474, 790],
               'form': [690, 36, 590, 790]}},
    # The 4 demos of 15 December 2026 (docs/MARKETING_SITE_PLAN.md, "4 more tiles"), made from the real screens
    # in the invented demo yard (tools/demo_videos/seed_demo.py). Each has its own still, a picture of its
    # first screen ("still", in static/), in place of a film's poster.
    # "Feed and hay" (templates/marketing/see_it/_feed.html): a feed out at a field, recharged to the owners there.
    {'key': 'feed', 'tab': 'Feed', 'icon': 'feed', 'film': None, 'still': 'marketing/see_it/still-feed.webp',
     'title': 'Feed and hay',
     'line': 'Record the hay that goes out to a field. Split its cost between the owners of the horses there.',
     'caption': 'Top Field has four horses. Feed Out records two round bales of hay, £70.00, and recharges it to '
                'the owners: £17.50 for each horse. The Office checks each owner\'s share before it is billed. '
                'The field\'s Feed History shows it as Recharged.',
     'steps': [
         {'at': .04, 'move': 'feed-out', 'cam': 'btns'},
         {'at': .1, 'click': True, 'on': ['at-pop'], 'cam': 'pop', 'move': None},
         {'at': .2, 'on': ['picked']},
         {'at': .28, 'on': ['costed']},
         {'at': .36, 'move': 'recharge'},
         {'at': .42, 'click': True, 'on': ['recharged']},
         {'at': .52, 'move': 'record'},
         {'at': .58, 'click': True, 'on': ['toast'], 'off': ['at-pop'], 'cam': 'btns', 'move': None},
         {'at': .7, 'move': 'tab-feed', 'cam': 'list'},
         {'at': .76, 'click': True, 'on': ['at-feed'], 'cam': 'list'},
         {'at': .9, 'off': ['toast'], 'move': None},
     ],
     'parts': {'start': [200, 36, 720, 520], 'btns': [560, 36, 720, 440], 'pop': [410, 36, 660, 800],
               'list': [200, 36, 800, 560]}},
    # "Extras from the yard" (templates/marketing/see_it/_extras.html): a groom asks for a charge on the phone;
    # the Office approves it, and it is on the next invoice.
    {'key': 'extras', 'tab': 'Extras', 'icon': 'check', 'film': None, 'still': 'marketing/see_it/still-extras.webp',
     'title': 'Extras from the yard',
     'line': 'Staff ask for an extra from the yard. The office approves it before it is billed.',
     'caption': 'On her phone, Ella Hughes opens Willow and asks for a charge: Transport to the vet, £45.00, from '
                'the price list, with a photo of the receipt. In the Office, To approve shows it. Approve: Bill the '
                'owner, Lucy Grant. It is on the next invoice.',
     'steps': [
         {'at': .03, 'on': ['phone'], 'cam': 'phone'},
         {'at': .1, 'move': 'ph-req'},
         {'at': .16, 'click': True, 'on': ['ph-form'], 'move': None},
         {'at': .26, 'on': ['ph-filled']},
         {'at': .34, 'move': 'ph-send'},
         {'at': .4, 'click': True, 'on': ['ph-sent'], 'move': None},
         {'at': .5, 'off': ['phone'], 'on': ['arrived'], 'cam': 'list'},
         {'at': .58, 'move': 'approve', 'cam': 'acts'},
         {'at': .64, 'click': True, 'on': ['at-pop'], 'cam': 'pop', 'move': None},
         {'at': .74, 'move': 'ok'},
         {'at': .8, 'click': True, 'on': ['approved', 'toast'], 'off': ['at-pop'], 'cam': 'acts', 'move': None},
     ],
     'parts': {'start': [200, 36, 720, 520], 'phone': [700, 60, 560, 640], 'list': [200, 36, 700, 520],
               'acts': [560, 36, 720, 480], 'pop': [440, 36, 600, 760]}},
    # "Staff and the rota" (templates/marketing/see_it/_rota.html): the week's rota, the hours from it, and the
    # month for payroll.
    {'key': 'rota', 'tab': 'Rota', 'icon': 'staff', 'film': None, 'still': 'marketing/see_it/still-rota.webp',
     'title': 'Staff and the rota',
     'line': 'Choose who is on each day. The hours start from the rota, and the month goes to payroll.',
     'caption': 'The rota: Josh Reed is on all day on Saturday, and the rota is saved. Hours: Start from the rota '
                'fills the week, and Ella Hughes has a day of holiday on Friday. The week is saved. Payroll: the month '
                'before is over, so it is sent to payroll.',
     'steps': [
         {'at': .04, 'move': 'cell', 'cam': 'cell'},
         {'at': .09, 'click': True, 'on': ['picked']},
         {'at': .17, 'move': 'save-rota'},
         {'at': .21, 'click': True, 'on': ['toast']},
         {'at': .29, 'off': ['toast'], 'move': 'tab-hours', 'cam': 'start'},
         {'at': .33, 'click': True, 'on': ['at-hours']},
         {'at': .39, 'move': 'from-rota', 'cam': 'hours'},
         {'at': .43, 'click': True, 'on': ['filled']},
         {'at': .5, 'move': 'ella-fri'},
         {'at': .54, 'click': True, 'on': ['holiday']},
         {'at': .61, 'move': 'save-week'},
         {'at': .65, 'click': True, 'on': ['saved']},
         {'at': .72, 'move': 'tab-month', 'cam': 'start'},
         {'at': .76, 'click': True, 'on': ['at-month'], 'off': ['at-hours']},
         {'at': .82, 'move': 'prev', 'cam': 'month'},
         {'at': .86, 'click': True, 'on': ['prev-month']},
         {'at': .91, 'move': 'lock'},
         {'at': .95, 'click': True, 'on': ['locked', 'toast2'], 'move': None},
     ],
     'parts': {'start': [200, 36, 640, 440], 'cell': [640, 36, 640, 520], 'hours': [600, 36, 680, 520],
               'month': [640, 36, 640, 440]}},
    # "Door tags" (templates/marketing/see_it/_doortags.html; racing yards): the horse's door tag, filled from
    # its record, with a line typed for the tag only, then its PDF. The tag is the app's own preview
    # (templates/racing/_door_tag_preview.html), drawn by the app's tag code (marketing/demo.py, door_tags).
    {'key': 'doortags', 'tab': 'Door tags', 'icon': 'horses', 'film': None,
     'still': 'marketing/see_it/still-doortags.webp',
     'title': 'Door tags',
     'line': 'For racing yards: a door tag for each horse, filled from its record, in its owner\'s colours.',
     'caption': 'Copper Comet\'s page, then Door tag: the tag fills from her record, in Olivia Reed\'s colours. The '
                'owners line is typed shorter for the tag only. Save and open PDF gives the tag, C6 size.',
     'steps': [
         {'at': .05, 'move': 'more', 'cam': 'menu'},
         {'at': .11, 'click': True, 'on': ['at-menu']},
         {'at': .2, 'move': 'menu-tag'},
         {'at': .26, 'click': True, 'on': ['at-edit'], 'off': ['at-menu'], 'cam': 'edit', 'move': None},
         {'at': .38, 'move': 'owners'},
         {'at': .44, 'click': True, 'on': ['typing']},
         {'at': .5, 'on': ['typed'], 'cam': 'tag'},
         {'at': .62, 'move': 'pdf', 'cam': 'edit'},
         {'at': .68, 'click': True, 'on': ['at-pdf'], 'cam': 'pdf', 'move': None},
     ],
     'parts': {'start': [200, 36, 720, 480], 'menu': [600, 36, 680, 440], 'edit': [200, 36, 640, 800],
               'tag': [780, 80, 500, 420],
               'pdf': [300, 60, 780, 740]}},
    # "Payment portal" (templates/marketing/see_it/_portal.html; your request of 16 December 2026, from the
    # partner's owner page): Helen Marsh's page on her phone, with her December bill, a new cost and her share,
    # every cost, then Pay now and Apple Pay. In the yard's invoices, her bill goes from Sent to Viewed to Paid.
    # Names and amounts are the example of the Owners and Invoices sheets (FEATURE_VISUALS); SD_PORTAL.
    {'key': 'portal', 'tab': 'Payment portal', 'icon': 'invoicing', 'film': None,
     'still': 'marketing/see_it/still-portal.webp',
     'title': 'Payment portal',
     'line': 'Each owner sees their bill, every cost and their share, and pays by Apple Pay or Direct Debit.',
     'caption': 'Helen Marsh opens her page: her December bill so far, and a new vet visit with her share. See every '
                'cost lists each item. Pay now, then Apple Pay: the bill is paid, and the yard sees it marked paid.',
     'steps': [
         {'at': .05, 'on': ['notice']},
         {'at': .14, 'move': 'costs'},
         {'at': .2, 'click': True, 'on': ['at-costs', 'viewed']},
         {'at': .34, 'move': 'pay-now'},
         {'at': .4, 'click': True, 'on': ['at-pay'], 'off': ['at-costs']},
         {'at': .5, 'move': 'apple'},
         {'at': .56, 'click': True, 'on': ['paying']},
         {'at': .64, 'on': ['paid'], 'off': ['at-pay', 'paying', 'notice'], 'move': None},
         {'at': .74, 'on': ['toast'], 'cam': 'list'},
     ],
     'parts': {'start': [720, 20, 440, 800], 'list': [40, 60, 700, 520]}},
    # "Accounts and tax" (templates/marketing/see_it/_accounts.html; your requests of 16 December 2026): the
    # service add-on, in three views with tabs (SD_ACCOUNTS). One cost: a vet visit goes into Helen Marsh's bill,
    # is split, is paid by Direct Debit and is in the books, with the clear pictures of the partner's finance
    # page. Who does what: the yard's part, then our team's. Your year: month by month, the money in and out
    # grows on the graph, and the jobs our team does that month are ticked (FINANCES): a VAT return each
    # quarter, the year-end accounts and tax in December. The graph has no figures: its shape is an example.
    {'key': 'accounts', 'tab': 'Accounts and tax', 'icon': 'receipt', 'film': None,
     'still': 'marketing/see_it/still-accounts.webp',
     'title': 'Accounts and tax',
     'line': 'Our team keeps your books, runs payroll and files your VAT and tax returns, month by month.',
     'caption': 'One cost, with example figures: a vet visit of £186.00 goes into Helen Marsh\'s bill, her 50% '
                'share is £93.00, she pays by Direct Debit, and it is in the yard\'s books. Who does what: the '
                'yard adds its costs and checks the invoices; our team does the books, payroll, VAT, payment '
                'chasing, the year-end accounts and tax, and gives advice. Your year: each month the money in and '
                'out is added; each quarter the VAT return is filed, and in December the year-end accounts and tax.',
     'steps': [
         {'at': .03, 'on': ['f-cost']},
         {'at': .08, 'on': ['f-split'], 'cam': 'side'},
         {'at': .13, 'on': ['f-paid'], 'cam': 'start'},
         {'at': .18, 'on': ['f-books'], 'cam': 'side'},
         {'at': .23, 'move': 'tab-team', 'cam': 'tabs'},
         {'at': .26, 'click': True, 'on': ['at-team'], 'move': None, 'cam': 'yours'},
         {'at': .3, 'on': ['t-yours']},
         {'at': .35, 'on': ['t-ours'], 'cam': 'ours'},
         {'at': .4, 'move': 'tab-year', 'cam': 'tabs'},
         {'at': .43, 'click': True, 'on': ['at-year'], 'off': ['at-team'], 'move': None, 'cam': 'graph'},
     ] + [{'at': round(.47 + n * .035, 3), 'on': [f'm{n + 1}'], **({'cam': 'year'} if n == 6 else {})}
          for n in range(12)] + [{'at': .9, 'on': ['done'], 'cam': 'graph'}],
     'parts': {'start': [30, 74, 760, 500], 'side': [780, 70, 480, 640], 'tabs': [820, 10, 460, 300],
               'yours': [30, 70, 400, 560], 'ours': [430, 70, 830, 560],
               'graph': [30, 70, 760, 720], 'year': [770, 70, 490, 720]}},
]
# "Dashboard to Horses": what the screens show. Every name is invented;
# the photos are real (static/marketing/see_it/).
SD_HORSES = {
    # The calendar: (day of December 2026, kind, words). Kinds: health, farrier, yard, office.
    'events': [
        (1, 'farrier', 'Farrier · 4'), (3, 'health', 'Vet · Clover'), (7, 'health', 'Worming · 12'),
        (8, 'health', 'Dentist · 3'), (10, 'yard', 'Shavings'), (10, 'farrier', 'Farrier · 2'),
        (11, 'health', 'Egg counts'), (14, 'health', 'Vaccinations · 6'), (16, 'yard', 'Hay delivery'),
        (18, 'farrier', 'Farrier · 5'), (21, 'yard', 'Arrival · Copper'), (23, 'office', 'Invoices out'),
        (28, 'health', 'Worming · 9'), (30, 'health', 'Physio · Briar'),
    ],
    # The yard's timeline: (date, kind, horses, words).
    'timeline': [
        ('Sunday · 6 Dec', 'stable', ['Copper'], 'Given a stable in Barn A'),
        ('Friday · 4 Dec', 'vet', ['Clover'], 'Vet visit · Lame front left'),
        ('Thu 3 Dec', 'vet', ['Blue Moon'], 'Vet visit · Check up'),
        ('Tue 1 Dec', 'vet', ['Briar'], 'Vet visit · Cut front leg'),
        ('Sat 28 Nov', 'stable', ['Gale'], 'Left Long Meadow'),
        ('Wed 25 Nov', 'stable', ['Hazel'], 'Moved from Barn A to Top Field'),
        ('Mon 23 Nov', 'stable', ['Holly', 'Indie'], 'Moved from Mare Paddock to Top Field'),
    ],
    # The list of horses: (name, about, owner, no passport, location, photo under static/marketing/, 'icon' or '').
    'rows': [
        ('Aurora – 2 white socks', '13yo · Bay · Mare', 'Mrs Helen Marsh', True, 'Top Field', 'l2h/avatar-1.webp'),
        ('Ballad – 4 white socks', '15yo · Chestnut · Mare', 'Mrs Helen Marsh', True, 'Top Field', 'l2h/avatar-2.webp'),
        ('Beacon', 'Gelding', 'Tom Hart', False, 'Barn A', ''),
        ('Blue Moon', '7yo · Bay · Gelding', 'Mr Raj Patel', True, 'Long Meadow', 'l2h/avatar-3.webp'),
        ('Bramble', '18yo · Bay · Mare', 'Ms Claire Moss', False, 'Barn A', 'icon'),
        ('Briar', '8yo · Bay · Mare', 'Amy Cole', True, 'River Field', 'l2h/avatar-4.webp'),
        ('Caspian', '14yo · Bay · Gelding', 'Mrs Helen Marsh', True, 'Top Field', 'icon'),
        ('Clover – 1 white sock', '15yo · Bay · Mare', 'Mrs Helen Marsh', True, 'Top Field', 'l2h/avatar-1.webp'),
        ('Copper', '8yo · Brown · Mare', 'Olivia Reed', False, 'Orchard Field', 'l2h/avatar-2.webp'),
        ('Fern – 1 white sock', '10yo · Brown · Mare', 'Olivia Reed', False, 'Orchard Field', 'see_it/avatar-bay.webp'),
        ('Flint', 'Grey · Gelding', 'Mr Peter Lowe', False, 'Mare Paddock', 'l2h/avatar-4.webp'),
        ('Gale', '9yo · Chestnut · Mare', 'Ms Nina Shah', False, 'River Field', 'l2h/avatar-1.webp'),
        ('Hazel', '17yo · Chestnut · Gelding', 'Mr Mark Ellis', False, 'Barn A', 'icon'),
        ('Holly', '12yo · Bay · Gelding', 'Mr Mark Ellis', False, 'Top Field', 'l2h/avatar-2.webp'),
        ('Indie', '8yo · Bay · Mare', 'Ms Nina Shah', True, 'Mare Paddock', 'l2h/avatar-3.webp'),
    ],
}


def _sd_calendar():
    """December 2026 for the dashboard, from Monday 30 November: one dict a day, with its events."""
    events = {}
    for day, kind, words in SD_HORSES['events']:
        events.setdefault(day, []).append((kind, words))
    days = [(30, False)] + [(day, True) for day in range(1, 32)] + [(day, False) for day in (1, 2, 3)]
    return [{'day': day, 'out': not here, 'weekend': n % 7 >= 5, 'today': here and day == 10,
             'events': events.get(day, []) if here else []} for n, (day, here) in enumerate(days)]


SD_HORSES['calendar'] = _sd_calendar()

# "Locations Move Horse": what the screens show. Every name is invented;
# the map and the photo are real (the place names are taken off the map).
SD_LOCATIONS = {
    # The site menu: (letter, name, about, horses).
    'sites': [
        ('', 'All sites', '40 fields · 1 barn · 37 on the map', 60),
        ('A', 'Ash Farm', '9 fields · 8 on the map', 0),
        ('B', 'Brook Lodge', '8 fields · 6 on the map', 0),
        ('H', 'Hill Farm', '7 fields · 1 barn · 7 on the map', 11),
        ('M', 'Meadow End', '16 fields · 16 on the map', 49),
    ],
    # The fields: (name, state, about, horses, of, fill).
    'fields': [
        ('The Big Field', 'Grazing', 'in use · 9.2 ha', 6, 18, 33),
        ('Front field', 'Grazing', 'rested 98 days · 1.6 ha', 3, 0, 0),
        ('Top Left of Drive', 'Grazing', 'in use · 1.4 ha', 1, 6, 17),
        ('Bottom field', 'Empty', '4.8 ha', 0, 12, 0),
        ('Pony Paddocks', 'Rested', 'rested 17 days · 0.5 ha', 0, 0, 0),
        ('Sheep race field', 'Rested', 'rested 94 days · 2.6 ha', 0, 0, 0),
    ],
    'barn': 'Main Yard Stables',
    # The horses in the stables: (name, owner, since, photo). The first is moved.
    'stabled': [
        ('Saffron', 'Mr Tom Hart', '1 Nov', 'see_it/avatar-saffron.webp'),
        ('Bramble', 'Ms Claire Moss', '14 Oct', 'l2h/avatar-1.webp'),
        ('Copper', 'Olivia Reed', '2 Oct', 'l2h/avatar-2.webp'),
        ('Juniper', 'Mr Raj Patel', '20 Sep', 'l2h/avatar-3.webp'),
        ('Maple', 'Amy Cole', '4 Sep', 'l2h/avatar-4.webp'),
    ],
    # Where Saffron can go: (name, spaces free).
    'to': [('The Big Field', 12), ('Top Left of Drive', 5), ('Bottom field', 12), ('Front field', 3)],
}
# "Office Often Invoices": what the screens show. Every name, number and
# address is invented: none comes from the yard's own screens.
SD_OFFICE = {
    'events': [
        (1, 'office', 'Invoices out'), (5, 'office', 'Xero sync'), (9, 'health', 'Vet bills · 3'),
        (12, 'office', 'Payments due'), (18, 'farrier', 'Farrier bills'), (23, 'office', 'Statements'),
        (30, 'office', 'Month end'),
    ],
    # The timeline of charges: (date, horses, words, amount).
    'timeline': [
        ('Wed 9 Dec', ['Clover'], 'Farrier charge', '£95.00'),
        ('Mon 7 Dec', ['Aurora', 'Ballad', 'Caspian'], 'Vaccination charge', '£180.00'),
        ('Fri 4 Dec', ['Copper'], 'Vet visit · Lame front left', '£65.00'),
        ('Tue 1 Dec', ['Mr Raj Patel'], 'Payment received · INV00061', '£516.90'),
        ('Fri 27 Nov', ['Briar'], 'Farrier charge', '£25.00'),
        ('Mon 23 Nov', ['Holly', 'Indie'], 'Hay delivery', '£60.00'),
    ],
    # The owners: (name, contact, horses, balance).
    'owners': [
        ('Amy Cole', 'amy.cole@example.com', 2, '—'), ('Ben Fisher', '', 0, '—'),
        ('Ms Claire Moss', '07700 900321', 1, '—'), ('Dan Price', '', 3, '£120.00'),
        ('Emma Lloyd', 'emma@example.com', 1, '—'), ('Mrs Helen Marsh', 'helen.marsh@example.com', 5, '—'),
        ('Isla Grant', '', 0, '—'), ('James Whitlock', 'james@example.com', 3, '£340.00'),
        ('Lucy Grant', '07700 900654', 2, '—'), ('Mr Mark Ellis', '', 2, '—'),
        ('Ms Nina Shah', 'nina.shah@example.com', 3, '£400.00'), ('Olivia Reed', '', 2, '—'),
        ('Mr Peter Lowe', '07700 900987', 1, '—'), ('Mr Raj Patel', 'raj@example.com', 1, '—'),
        ('Sarah Jones', 'sarah.jones@example.com', 4, '—'), ('Tom Hart', '', 2, '—'),
    ],
    # Helen Marsh's horses: (name, age, colour, sex, location).
    'horses': [
        ('Aurora', '13yo', 'Bay', 'Mare', 'Top Field'), ('Ballad', '15yo', 'Chestnut', 'Mare', 'Top Field'),
        ('Caspian', '14yo', 'Bay', 'Gelding', 'Top Field'), ('Clover', '15yo', 'Bay', 'Mare', 'Top Field'),
        ('Dancer', '18yo', 'Chestnut', 'Gelding', 'Long Meadow'),
    ],
    # The invoices: (number, owner, period, total, sent, due).
    'invoices': [
        ('INV00074', 'Mrs Helen Marsh', '1 Nov – 30 Nov 2026', '£920.00', False, '30 Dec 2026'),
        ('INV00073', 'James Whitlock', '1 Nov – 30 Nov 2026', '£340.00', True, '30 Dec 2026'),
        ('INV00072', 'Ms Nina Shah', '1 Nov – 30 Nov 2026', '£400.00', True, '30 Dec 2026'),
        ('INV00071', 'Dan Price', '1 Nov – 30 Nov 2026', '£733.00', True, '30 Dec 2026'),
        ('INV00070', 'Sarah Jones', '1 Oct – 31 Oct 2026', '£1,280.00', True, '30 Nov 2026'),
        ('INV00069', 'Mr Mark Ellis', '1 Oct – 31 Oct 2026', '£671.00', True, '30 Nov 2026'),
        ('INV00068', 'Lucy Grant', '1 Oct – 31 Oct 2026', '£1,397.00', True, '30 Nov 2026'),
        ('INV00067', 'Olivia Reed', '1 Oct – 31 Oct 2026', '£1,672.50', True, '30 Nov 2026'),
        ('INV00066', 'Tom Hart', '1 Oct – 31 Oct 2026', '£861.50', True, '30 Nov 2026'),
        ('INV00065', 'Amy Cole', '1 Oct – 31 Oct 2026', '£705.00', True, '30 Nov 2026'),
        ('INV00064', 'Mr Raj Patel', '1 Oct – 31 Oct 2026', '£516.90', True, '30 Nov 2026'),
    ],
    # The new invoice's lines: (horse, words, amount).
    'lines': [
        ('Aurora', 'Grass livery incl hay £5.50 per day · 30 days (1 to 30 Nov 2026)', '£165.00'),
        ('Ballad', 'Grass livery incl hay £5.50 per day · 30 days (1 to 30 Nov 2026)', '£165.00'),
        ('Caspian', 'Grass livery incl hay £5.50 per day · 30 days (1 to 30 Nov 2026)', '£165.00'),
        ('Clover', 'Grass livery incl hay £5.50 per day · 30 days (1 to 30 Nov 2026)', '£165.00'),
        ('', '18 Nov 2026: Farrier · shod all round', '£95.00'),
        ('Dancer', 'Grass livery incl hay £5.50 per day · 30 days (1 to 30 Nov 2026)', '£165.00'),
    ],
}
SD_OFFICE['calendar'] = [
    {**cell, 'events': [(kind, words) for day, kind, words in SD_OFFICE['events'] if day == cell['day'] and not cell['out']]}
    for cell in SD_HORSES['calendar']
]
# "Health Actions": what the screens show. Every name is invented; the
# photo is real.
SD_HEALTH = {
    # Farrier due: (horse, days overdue). The first gets its visit.
    'due': [('Bramble', 87), ('Copper', 87), ('Hazel', 56), ('Juniper', 56), ('Maple and Otis', 56), ('Briar', 16)],
    # Farrier records: (horse, date, work done, farrier, next due, cost).
    'farrier': [
        ('Clover', '4 Dec 2026', 'Trim only', '–', '15 Jan 2027', '£45.00'),
        ('Caspian', '4 Dec 2026', 'Trim only', '–', '15 Jan 2027', '£45.00'),
        ('Dancer', '4 Dec 2026', 'Trim only', '–', '15 Jan 2027', '£45.00'),
        ('Flint', '4 Dec 2026', 'Trim only', '–', '15 Jan 2027', '£45.00'),
        ('Gale', '4 Dec 2026', 'Trim only', '–', '15 Jan 2027', '£45.00'),
        ('Holly', '4 Dec 2026', 'Trim only', '–', '15 Jan 2027', '£45.00'),
        ('Indie', '4 Dec 2026', 'Trim only', '–', '15 Jan 2027', '£45.00'),
        ('Fern', '4 Dec 2026', 'Trim only', '–', '15 Jan 2027', '£45.00'),
        ('Saffron', '13 Oct 2026', 'Trim only', '–', '24 Nov 2026', '£20.00'),
        ('Saffron', '19 Sep 2026', 'Trim only', 'J. Wright', '31 Oct 2026', '£10.00'),
        ('Briar', '3 Sep 2026', 'Trim only', 'J. Wright', '15 Oct 2026', '£45.00'),
        ('Juniper', '3 Sep 2026', 'Trim only', 'J. Wright', '15 Oct 2026', '£45.00'),
    ],
    # Vet visits: (horse, date, reason, for, vet, follow-up, cost, photos).
    'vet': [
        ('Saffron', '4 Dec 2026', 'Check up', '', '–', '–', '£0.00', False),
        ('Bramble', '3 Dec 2026', 'Teeth rasp', '', 'Meadow Vets', '–', '£45.00', False),
        ('Saffron', '1 Dec 2026', 'Cut front leg', '', 'Meadow Vets', '2 Dec 2026', '£85.00', False),
        ('Saffron', '28 Nov 2026', 'Cut leg out hacking', 'For Cut to left hind hock', '–', '–', '£0.00', True),
        ('Copper', '27 Oct 2026', 'Medication', '', 'Meadow Vets', '–', '£60.10', False),
        ('Fern', '8 Oct 2026', 'Field injury', '', 'Meadow Vets', '–', '£100.77', False),
        ('Gale', '6 Oct 2026', 'Teeth', '', 'Dental Care', '–', '£22.00', False),
        ('Hazel', '19 Sep 2026', 'Sedation', '', 'Meadow Vets', '–', '£10.00', False),
    ],
    # What is due soon, on the Health page: (what, horses, when, overdue).
    'soon': [
        ('Vaccination · flu and tetanus', 'Holly, Indie, Gale', '5 days overdue', True),
        ('Farrier', 'Bramble, Copper and 4 more', '87 days overdue', True),
        ('Worming', 'Aurora, Ballad', 'Due 14 Dec', False),
        ('Dentist', 'Copper', 'Due 18 Dec', False),
        ('Vet follow-up · cut front leg', 'Saffron', 'Due 21 Dec', False),
    ],
}
# "Notifications": (icon, title, line, when, kind). Kinds: need (needs action), overdue, plain.
SD_NOTES = [
    # Training is not out (your choice of 13 December 2026), so no lot board: owner updates are (OWNER_UPDATES).
    ('mail', '2 owner updates to send', 'Ready to send · Fern, Copper', 'Today', 'need'),
    ('invoicing', 'INV00074 sent', 'Emailed to Mrs Helen Marsh, and in Xero', 'Just now', 'plain'),
    ('health', 'Vet visit recorded for Fern', 'Annual check · Meadow Vets · £65.00', '1 hour ago', 'plain'),
    ('locations', 'Saffron moved', 'To The Big Field, Hill Farm · 10 Dec', '2 hours ago', 'plain'),
    ('health', 'Holly, Indie, Gale', 'Vaccination · flu and tetanus booster · 3 horses, one visit', '5 days overdue',
     'overdue'),
    ('locations', 'Copper arrived', 'At Main Yard Stables, Hill Farm · 5 Dec', '3 days ago', 'plain'),
]
# How much scroll each stop takes, in screens: a demo, and a part that is coming. Raised from 1 and
# 0.5 on 10 December 2026 (your request: more resistance).
SCROLL_DEMO_LENGTH = 1.6

# The Payment portal demo (_portal.html): Helen Marsh's December bill, as on
# the Invoices sheet (FEATURE_VISUALS['invoicing']), and the yard's invoices.
SD_PORTAL = {
    'yard': 'Hill Farm', 'owner': 'Helen', 'name': 'Helen Marsh', 'initials': 'HM', 'month': 'December',
    'due': '5 January', 'total': '£473.00', 'horse': 'Ember Lad', 'share': '50%',
    'lines': FEATURE_VISUALS['invoicing']['rows'],
    'notice': {'what': 'Vet visit, annual check', 'when': '8 Dec', 'full': '£186.00', 'share': '£93.00'},
    'number': FEATURE_VISUALS['xero']['title'],
    # The yard's other invoices this month: (number, owner, amount, state).
    'others': [('INV00075', 'Tom Hart', '£283.80', 'Paid'), ('INV00076', 'Dan Price', '£196.20', 'Viewed'),
               ('INV00077', 'Olivia Reed', '£612.40', 'Sent')],
}


# The Accounts and tax demo (_accounts.html; your request of 16 December
# 2026: the clear pictures of the partner's finance page, beside the year).
# Three views, each a tab at the top:
#   flow:  one cost, start to end. The vet visit of the example yard goes in,
#          is split between its 3 owners, is paid by Helen Marsh by Direct
#          Debit, and is in the books. Names and amounts are the example of
#          FEATURE_VISUALS (owners and invoicing): invented, and marked
#          "Example figures" on the screen.
#   team:  who does what. The yard's part, then everything our team does
#          (the jobs of FINANCES and the advice of ACCOUNTS).
#   year:  the year of the books, month by month (sd_accounts, below).
SD_ACCOUNTS = {
    'tabs': [('flow', 'One cost'), ('team', 'Who does what'), ('year', 'Your year')],
    'example': 'Example figures',
    'steps': ['Cost in', 'Split', 'Paid', 'In your books'],
    # The new cost: (what, horse, when, full amount, her share in per cent, her share).
    'cost': {'what': 'Vet visit', 'note': 'Added by the yard, 8 Dec', 'full': '£186.00', 'share': 50,
             'part': '£93.00'},
    # Her bill before the vet visit goes in (310 + 47.50 + 22.50), and with the full £186.00 before it is split.
    'start': '£380.00', 'before': '£566.00',
    'paid': 'Paid by Direct Debit',
    'books_line': 'In your books. Nothing to type.',
    'split_head': 'Split between 3 owners',
    'books_head': 'In your books',
    'books': ['Invoice sent to Xero', 'Payment matched to the bank', 'In the month\'s accounts'],
    # Under the bill, the four steps in words: (who, what, line). Each lights up with its step.
    'how': [('You', 'You add the cost', 'The horse, what it was and the amount.'),
            ('Your owners', 'Each owner gets their share', 'Split by their shares, on their monthly bill.'),
            ('Your owners', 'Owners pay', 'By Direct Debit or Apple Pay. Late bills are chased.'),
            ('Our team', 'We do your books', 'The same numbers go into your books, VAT and accounts.')],
    'yours': {'head': 'Your part',
              'jobs': [('Add your costs', 'The horse, what it was and the amount.'),
                       ('Check the month\'s invoices', 'A quick look on the 1st, then send.'),
                       ('Answer the odd question', 'We ask, you reply.')],
              'foot': 'That is all. No spreadsheets.'},
    # The jobs of FINANCES, and the advice of ACCOUNTS.
    'ours': {'head': 'Everything else, done by our team',
             # Each is (icon, name, line, how often).
             'jobs': [('receipt', 'Bookkeeping', 'Every cost recorded and matched to the bank.', 'Each month'),
                      ('staff', 'Payroll', 'Wages and payslips for your staff.', 'Each month'),
                      ('percent', 'VAT returns', 'Prepared and filed with HMRC.', 'Each quarter'),
                      ('bell', 'Payment chasing', 'Reminders on time, and a follow-up on what is owed.',
                       'Each month'),
                      ('calendar', 'Year-end accounts and tax', 'Your annual accounts and tax return.', 'Each year'),
                      ('chat', 'Advice', 'A real person to ask about your yard\'s money.', 'When you need it')],
             'foot': 'Your accounts stay in Xero, in your name: you or your accountant can look at any time.'},
}


def sd_accounts():
    """The Accounts and tax demo (_accounts.html): SD_ACCOUNTS, then twelve
    months of an example yard's books, as heights (0 to 100) on a graph with
    no figures: money in from invoices, and costs. Busier in spring and
    summer. Each job of FINANCES is ticked in its months."""
    money_in = [62, 58, 66, 72, 80, 86, 88, 84, 76, 70, 64, 68]
    costs = [48, 46, 50, 54, 58, 62, 64, 60, 56, 52, 50, 55]
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    year = finance_year()
    bill = FEATURE_VISUALS['invoicing']
    split = FEATURE_VISUALS['owners']
    return {**SD_ACCOUNTS, 'name': bill['title'], 'horse': split['meta'], 'month': SD_PORTAL['month'],
            'total': bill['total'], 'number': FEATURE_VISUALS['xero']['title'],
            # Her bill: (what, note, amount, the new cost); the new cost is the vet visit.
            'lines': [{'what': what, 'note': note, 'amount': amount, 'new': what == SD_ACCOUNTS['cost']['what']}
                      for what, note, amount in bill['rows']],
            'owners': [{'name': name, 'share': share, 'amount': amount, 'n': n + 1}
                       for n, (name, share, amount) in enumerate(split['rows'])],
            'months': [{'n': n + 1, 'name': name, 'in': money_in[n], 'out': costs[n],
                        'vat': (n + 1) % 3 == 0} for n, name in enumerate(months)],
            # The costs as one line across the graph (an SVG path, 0 to 1200 wide, 0 to 100 high).
            'line': ' '.join(f'{"M" if n == 0 else "L"}{n * 100 + 50},{100 - c}' for n, c in enumerate(costs)),
            'jobs': year['jobs'], 'head': year['head'], 'letters': year['months']}
SCROLL_SOON_LENGTH = 0.6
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


# The plans (your answers of 16 December 2026; docs/PRICING_PROPOSAL.md,
# section 9): a price for each horse a month, in place of the three tiers
# by yard size. Basic runs the yard. Pro runs the yard and the office. The
# Accountancy add-on is our team's finance service (FINANCES), priced by
# the size of the yard, and goes with Basic or Pro. No minimum charge. We
# count the horses on the yard on the 1st of each month (PRICING_FAQ).
# The split of features between Basic and Pro is ours for now (COMPARE).
PLANS = [
    {'key': 'basic', 'name': 'Basic', 'per_horse': Decimal('1.25'),
     'line': 'Run the yard from one place: every horse, its health, its feed and where it is.',
     'points': ['Horse records, passports and history', 'Health, farrier and vet, with a due list',
                'Feed', 'Fields, barns, stables and the map', 'Owners and co-owners', 'Staff and the rota']},
    {'key': 'pro', 'name': 'Pro', 'per_horse': Decimal('1.75'), 'featured': True,
     'line': 'Run the yard and the office. Bill every owner correctly, and get paid faster.',
     'points': ['Everything in Basic', 'Invoices from the records, in one batch', 'Extras from the yard, checked '
                'by the office', 'Co-owner shares on each bill', 'Costs and receipts', 'Xero',
                'Owner updates by email']},
]
# The Accountancy add-on: (most horses, price a month); None is no limit.
ACCOUNTANCY = {
    'key': 'accountancy', 'name': 'Accountancy add-on',
    'line': 'Our team keeps your books, manages your HMRC returns and offers strategic advice.',
    'sizes': [(20, Decimal('350')), (50, Decimal('500')), (None, Decimal('650'))],
    'points': ['Bookkeeping and payroll, each month', 'Payment chasing, each month',
               'VAT returns and management accounts, each quarter', 'Year-end accounts and tax, each year',
               'Advice when you need it'],
    'with': 'Add it to Basic or Pro.',
}
# Pricing, "Compare Basic and Pro": (feature, in Basic, in Pro, coming soon).
COMPARE = [
    ('Horse records, passports and history', True, True, False),
    ('Health, farrier and vet, with a due list', True, True, False),
    ('Feed', True, True, False),
    ('Fields, barns, stables and the map', True, True, False),
    ('Owners and co-owners', True, True, False),
    ('Staff and the rota', True, True, False),
    ('Door tags', True, True, False),
    ('Phone, tablet and computer', True, True, False),
    ('Invoices and payments', False, True, False),
    ('Extras from the yard', False, True, False),
    ('Co-owner shares on each bill', False, True, False),
    ('Costs and receipts', False, True, False),
    ('Xero', False, True, False),
    ('Owner updates by email', False, True, False),
    ('Payment portal for owners', False, True, True),
    ('Training and Breeding', False, True, True),
]
# What every yard gets, on Basic or Pro (your answer of 16 December 2026).
# Set-up, data, training and support are in SETUP, under "Getting set up".
INCLUDED = [f'A free {TRIAL} trial', 'No charge for each member of staff',
            f'Month by month, with {NOTICE}\'s notice']
# Pricing, "Getting set up" (your request of 17 December 2026): what we do
# to start a yard on EquiTab. "yard" is for Basic and Pro (the yard app).
# "finance" is for EquiTab Finance: invoices and the owner payment portal
# (Pro), and our team's services (the Accountancy add-on). Each point is
# (what we do, one plain sentence about it).
SETUP = {
    'title': 'Getting set up',
    'intro': 'We do the set-up work with you, so your yard is ready on day one.',
    'yard': {'name': 'Your yard app', 'with': 'On Basic and Pro', 'points': [
        ('We move your data in', 'From spreadsheets, another system or paper lists. We do this as standard, and '
         'you check it before you go live.'),
        ('We train your team in person', 'We come to your yard, set EquiTab up with you and show each person how '
         'to use it.'),
        ('The app for all your users', 'Each member of staff has their own login on their phone or computer.'),
        ('Support and new features', 'We answer your questions for as long as you use EquiTab, and we keep making '
         'it better.'),
    ]},
    'finance': {'name': 'Your finances', 'with': 'With Pro and the Accountancy add-on', 'points': [
        ('We set up invoicing for every client', 'Your bills use the records from the yard app, so each charge '
         'is correct.'),
        ('Payment portals for owners and syndicates', 'Each bill is split out and itemised, so every owner sees '
         'what they pay for.'),
        ('Accountancy, payroll and VAT returns', 'Add our team to your subscription, and we do them for you.'),
        ('Strategic advice and guidance', 'Our team helps you plan, using your own figures.'),
    ]},
}
# The example yard under each price: "20 horses: £25 a month".
EXAMPLE_HORSES = 20
# MAX_HORSES only stops nonsense input (the Contact form).
MAX_HORSES = 100_000


def money(amount):
    """£39, £1.25, £1,200: no pence when the amount is whole (marketing prices)."""
    amount = Decimal(amount).quantize(Decimal('0.01'))
    return f'£{amount:,.0f}' if amount == amount.to_integral_value() else f'£{amount:,.2f}'


for _plan in PLANS:
    _plan['price_label'] = money(_plan['per_horse'])
    _plan['example_label'] = money(_plan['per_horse'] * EXAMPLE_HORSES)
_low = 1
ACCOUNTANCY['size_rows'] = []
for _up_to, _price in ACCOUNTANCY['sizes']:
    if _up_to is None:
        _label = f'More than {_low - 1} horses'
    elif _low == 1:
        _label = f'Up to {_up_to} horses'
    else:
        _label = f'{_low} to {_up_to} horses'
    ACCOUNTANCY['size_rows'].append({'label': _label, 'price_label': money(_price)})
    _low = (_up_to or 0) + 1
ACCOUNTANCY['from_label'] = money(ACCOUNTANCY['sizes'][0][1])
_PLANS = {plan['key']: plan for plan in PLANS}
# The lowest price: "from £1.25 per horse a month".
FROM_PRICE = f"{PLANS[0]['price_label']} per horse"
PRO_PRICE = f"{_PLANS['pro']['price_label']} per horse"


def accountancy_price(horses):
    """The Accountancy add-on's price a month for a yard of ``horses``."""
    return next(price for up_to, price in ACCOUNTANCY['sizes'] if up_to is None or horses <= up_to)


def _horses(value):
    try:
        return max(1, min(int(value), MAX_HORSES))
    except (TypeError, ValueError):
        return None


def quote(plan_key, horses=None):
    """The price for a plan (basic, pro or accountancy) and, if known, a yard of ``horses``, or None."""
    horses = _horses(horses) if horses is not None else None
    if plan_key == ACCOUNTANCY['key']:
        plan = ACCOUNTANCY
        total = accountancy_price(horses) if horses else None
        unit = f"from {ACCOUNTANCY['from_label']} a month"
    elif plan_key in _PLANS:
        plan = _PLANS[plan_key]
        total = plan['per_horse'] * horses if horses else None
        unit = f"{plan['price_label']} per horse a month"
    else:
        return None
    return {'key': plan['key'], 'name': plan['name'], 'horses': horses, 'unit': unit,
            'total_label': money(total) if total is not None else ''}


def quote_from_spec(spec):
    """A quote from "plan=pro" (a plan's button on Pricing), with "horses=22" if given, or None.
    An older link (band=medium, or horses only) gives no quote."""
    from urllib.parse import parse_qs

    values = parse_qs(spec or '')
    return quote((values.get('plan') or [''])[0], (values.get('horses') or [None])[0])


def quote_summary(q):
    """One line for the team's email and the admin."""
    if q['total_label']:
        return f"{q['name']}: {q['horses']} horses, {q['total_label']} a month + VAT ({q['unit']})"
    return f"{q['name']}: {q['unit']} + VAT"


PRICING_FAQ = [
    ('Can we try it first?',
     f'Yes. Ask us for a free {TRIAL} trial. We\'ll set it up with your own horses and owners, so you see '
     'EquiTab working on your yard before you decide.'),
    ('What is the difference between Basic and Pro?',
     'Basic runs the yard: horses, health, feed, fields, owners, staff and the rota. Pro adds the office: '
     'invoices, extras, co-owner shares, costs, Xero and owner updates. Training and Breeding come in Pro, when '
     'they\'re out.'),
    ('What is the Accountancy add-on?',
     'Our team keeps your books and payroll, chases late payments, and does your VAT returns, management '
     'accounts, year-end accounts and tax. You can add it to Basic or Pro. The price depends on the size of '
     'your yard.'),
    ('How do you count horses?',
     'We count the horses on your yard on the 1st of each month, and bill for that number. There is no minimum.'),
    ('How does billing work?',
     'One bill a month: the number of horses times your plan\'s price, plus VAT. For example, 20 horses on Pro '
     'is £35 a month. Set-up and moving your data in are included.'),
    ('Can we change plan?',
     'Yes. Move from Basic to Pro, or back, at the start of any month.'),
    ('Do you charge for each member of staff?',
     'No. The price is for the yard. Each member of staff can have their own login.'),
    ('How hard is it to get started?',
     'We do most of it. We set up your horses, owners, stables, fields, livery rates and staff logins with you, '
     'and you check everything before you go live.'),
    ('Do we have to type in all our data?',
     'No. We move your data in for you, from spreadsheets, another system or paper lists. You check it before you '
     'go live.'),
    ('What support do we get?',
     'We set you up in person, help with your first month and answer any question after that, for as long as '
     'you use EquiTab.'),
    ('Is there a contract? What if we want to leave?',
     f'There\'s no long contract. You pay month by month and can leave with {NOTICE}\'s notice. You can export '
     'your horses and owners at any time.'),
    ('Do the prices include VAT?',
     'No. All prices are plus VAT.'),
    ('Is our data safe?',
     'Every login can use two-step sign-in, your data is backed up every day, and only the people you give a '
     'login to can see it.'),
]

# What EquiTab does for a yard, as results (Home's "A horse CRM for your
# whole yard", and About). Each is true of the app today
# (templates/help/articles/). (icon, result, a short line for Home, how the
# app does it, for About)
RESULTS = [
    ('horses', 'Manage the yard quicker and easier',
     'One record for each horse, moves in one step, and a due list for today.',
     'Every horse has one record: its owners, where it is, its feed and its health dates. Move a horse, or a '
     'whole group, in one step. The dashboard and the due list show what needs doing today.'),
    ('invoicing', 'Get paid faster',
     'Invoices from the records in one batch, overdue reminders by email, and payments from Xero each night.',
     'The month\'s invoices are made from the records and emailed to owners in one batch. EquiTab emails a '
     'reminder when an invoice is overdue, and payments in Xero are marked paid each night.'),
    ('receipt', 'Track expenses',
     'Yard costs with the receipt, owner costs on the next invoice, and revenue against costs each month.',
     'Record yard costs, such as hay and rent, with the supplier, the VAT and a photo of the receipt. A cost '
     'that an owner pays goes on their next invoice. The dashboard shows revenue against costs each month.'),
    ('staff', 'Keep the team aligned',
     'A login for each person. Staff record the work on their phones, and the office sees it at once.',
     'Each person has their own login, with access to suit their job. Staff see what is due, and record the '
     'work on their phones as they do it. The office sees it at once. The rota shows who is on.'),
    ('mail', 'Keep owners informed',
     'Health reminders, invoices and statements, all by email.',
     'Owners get an email before a vaccination or a farrier visit is due. Their invoices and statements '
     'come by email. Each owner\'s record shows their horses, what they owe and what they paid.'),
]

# Home, "A horse CRM for your whole yard" (your request of 16 December 2026,
# plan "Plan: horse CRM section with rotating roles and tasks"): the people
# who use EquiTab, and the jobs each one does in it. Two columns turn like
# reels (js/crm_reels.js): a column of roles and a column of tasks. Each
# column moves a random number of rows, then both stop with a role and one
# of its own tasks side by side. A screen reader hears the plain list.
# Each task is (words, tag): '' for a part that is out today, 'soon' for
# Training and Breeding (content.COMING), 'add-on' for the Finances &
# payroll service (content.OFFERS). A role is 'soon' when all its tasks are.
CRM_ROLES = [
    {'key': 'yard-owner', 'name': 'Yard owner', 'icon': 'manager', 'tasks': [
        ('See revenue against costs each month', ''),
        ('Check who owes money', ''),
        ('Check the finance overview', ''),
        ('Give each person a login', ''),
        ('See who is on the rota', ''),
        ('Export the yard\'s data at any time', ''),
    ]},
    {'key': 'yard-manager', 'name': 'Yard manager', 'icon': 'locations', 'tasks': [
        ('Check today\'s due list', ''),
        ('Move a whole group in one step', ''),
        ('Plan turnout and field rest', ''),
        ('See who is in each stable', ''),
        ('Book the farrier and the vet', ''),
        ('Set the week\'s rota', ''),
        ('Make door tags in owners\' colours', ''),
    ]},
    {'key': 'groom', 'name': 'Groom', 'icon': 'staff', 'tasks': [
        ('See what is due today', ''),
        ('Record the work on a phone', ''),
        ('Check the feed for each field', ''),
        ('Add an extra, such as a clip', ''),
        ('Add photos to a horse\'s record', ''),
        ('See hours and holiday', ''),
    ]},
    {'key': 'office', 'name': 'Office manager', 'icon': 'invoicing', 'tasks': [
        ('Make the month\'s invoices in one batch', ''),
        ('Approve extras before they are billed', ''),
        ('Split a bill between co-owners', ''),
        ('Email statements to owners', ''),
        ('Send overdue reminders', ''),
        ('Record payments and credit notes', ''),
        ('Send invoices to Xero', ''),
    ]},
    {'key': 'horse-owner', 'name': 'Horse owner', 'icon': 'owners', 'tasks': [
        ('See their horses and their share', ''),
        ('Get a weekly update with photos', ''),
        ('Get a reminder before a vaccination', ''),
        ('Get invoices and statements by email', ''),
        ('See what they owe and paid', ''),
        ('See race entries and results', ''),
    ]},
    {'key': 'vet', 'name': 'Vet', 'icon': 'health', 'tasks': [
        ('See a horse\'s health history', ''),
        ('Record a visit, its reason and cost', ''),
        ('Record vaccinations and next due dates', ''),
        ('Record worm egg counts', ''),
        ('Add documents to a horse\'s record', ''),
    ]},
    {'key': 'farrier', 'name': 'Farrier', 'icon': 'farrier', 'tasks': [
        ('See which horses are due', ''),
        ('Record a visit on a phone', ''),
        ('Set the next due date', ''),
        ('Add notes for each horse', ''),
        ('Bill owners on the yard\'s invoice', ''),
    ]},
    {'key': 'bookkeeper', 'name': 'Bookkeeper', 'icon': 'receipt', 'tasks': [
        ('Record yard costs with the receipt', ''),
        ('Track the VAT on each cost', ''),
        ('See Xero payments marked paid', ''),
        ('Use rota hours for payroll', ''),
        ('Keep the books each month', 'add-on'),
        ('Run payroll', 'add-on'),
        ('File VAT returns', 'add-on'),
        ('File tax returns', 'add-on'),
    ]},
    {'key': 'trainer', 'name': 'Trainer', 'icon': 'training', 'tasks': [
        ('Plan each day\'s lots', 'soon'),
        ('Record each horse\'s work', 'soon'),
        ('Track fitness and condition', 'soon'),
        ('Enter horses in races', 'soon'),
    ]},
    {'key': 'stud', 'name': 'Stud manager', 'icon': 'breeding', 'tasks': [
        ('Record coverings and scans', 'soon'),
        ('Track foaling dates', 'soon'),
        ('Build a pedigree tree', 'soon'),
    ]},
]
# The words on a tag.
CRM_TAGS = {'soon': 'Soon', 'add-on': 'Add-on'}


def crm_roles():
    """CRM_ROLES for the template: each role with 'soon' set, and each task
    as a dict with its tag's words."""
    return [{**role, 'soon': all(tag == 'soon' for _words, tag in role['tasks']),
             'tasks': [{'words': words, 'tag': tag, 'tag_words': CRM_TAGS.get(tag, '')}
                       for words, tag in role['tasks']]}
            for role in CRM_ROLES]


# Under "A horse CRM for your whole yard" on Home (your request of 17 December 2026): a small phone, the same
# size and format as the owner's bill under the finance year (FINANCES['portal']). It is a short, clean
# version of "In the yard, on your phone" (MOBILE): open a horse, Record, Request charge, a service from the
# price list, send it to the Office (_crm_phone.html, js/crm_phone.js). Every name is invented.
CRM_PHONE = {
    'title': 'The app in the yard',
    'line': 'Open a horse, record the job or add a charge. The office checks it before it goes on the bill.',
    # The list of horses: name, where, the colour of the round picture (MOBILE['rows']).
    'rows': [('Archie', 'Barn B', 'bay'), ('Bonnie', 'Bottom Paddock', 'brown'), ('Clover', 'Mare Paddock', 'chestnut'),
             ('Duke', 'Barn A', 'grey'), ('Fern', 'Mare Paddock', 'bay'), ('Flint', 'Top Field', 'grey')],
    'record': ['Vaccination', 'Farrier visit', 'Worming', 'Request charge'],
    'service': ('Extra hay', '£4.50'),
    'sent': 'Sent to the Office',
    'caption': 'EquiTab on a phone, in an example yard: Fern is opened, then Record, then Request charge. Extra '
               'hay, £4.50, from the price list, is sent to the Office to approve.',
}

# Home, the bookkeeping and finances service (your requests of 16 December
# 2026; _finance_year.html). "Better records make better books" (OFFERS)
# shows where the money goes; this shows what our team does, and when.
# The four parts (your words): charges, splits and invoices; the yard's
# accounts, which most yards send out each month, quarter and year; payment
# chasing; and the owner portal, which is not out yet (roadmap phase 2,
# core.models), so it is tagged "Soon". No prices and no figures.
# Each part is (title, line, tag): tag '' or 'soon' (CRM_TAGS).
# Each job is (name, how often, the months it is done in, 1 to 12).
FINANCES = {
    'heading': 'A finance team, without hiring one',
    'lead': 'Our team keeps your books, manages your HMRC returns and offers strategic advice.',
    'parts': [
        ('Charges and invoices', 'Every charge tracked, split between owners and invoiced.', ''),
        ('Your accounts', 'The monthly, quarterly and yearly work most yards send out.', ''),
        ('Payment chasing', 'Reminders on time, and a follow-up on what is still owed.', ''),
        ('Owner portal', 'Each owner sees their bill, each item and what they have paid.', 'soon'),
    ],
    'link': 'Ask about finances',
    'head': 'Done for you',
    'jobs': [
        ('Charges and invoices', 'Each month', list(range(1, 13))),
        ('Payment chasing', 'Each month', list(range(1, 13))),
        ('Bookkeeping and payroll', 'Each month', list(range(1, 13))),
        ('VAT returns and accounts', 'Each quarter', [3, 6, 9, 12]),
        ('Year-end accounts and tax', 'Each year', [12]),
    ],
    'months': ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D'],
    # Under the year, the owner's side (your request of 16 December 2026): a small phone with one owner's
    # December bill, each charge on its own line, then Apple Pay. The bill is the example of the Payment
    # portal demo on Features (SD_PORTAL); its amounts are an example bill, not our prices.
    'portal': {'title': 'Owner portal', 'tag': 'soon',
               'line': 'Each owner sees their bill, every charge and their share, and pays by Apple Pay or Direct Debit.'},
}


def finance_year():
    """FINANCES for the template: each job with a cell for each month, on or
    off (a job is done in the months that are on), and the owner's bill for
    the phone (SD_PORTAL)."""
    return {**FINANCES,
            'parts': [{'title': title, 'line': line, 'tag': CRM_TAGS.get(tag, '')} for title, line, tag in FINANCES['parts']],
            'portal': {**FINANCES['portal'], 'tag': CRM_TAGS.get(FINANCES['portal']['tag'], ''), 'bill': SD_PORTAL},
            'jobs': [{'name': name, 'often': often,
                                  'cells': [{'n': n, 'on': n in months} for n in range(1, 13)]}
                                 for name, often, months in FINANCES['jobs']]}


# The last tile beside RESULTS (Home and About), in forest: the yards and
# parts we are building for next. None of these is out yet.
COMING_NEXT = {
    'tag': 'Coming next',
    'title': 'For every kind of yard',
    'items': ['Racehorse training', 'Chukka and lot management', 'Breeding programmes', 'Breaking and pre-training'],
    'line': 'Tell us what your yard needs, and help us build it.',
    'link': 'Become a design partner',
}

# Beside the Contact form: what we do to make the move easy, one for each
# worry a yard has before it changes system (decision of 9 December 2026:
# data move, set-up, meeting in person, data safety, help). Each is true of
# what we do today (FAQ above): (icon, title, line).
CONTACT_SUPPORT = [
    ('receipt', 'Your data moved in for you',
     'From spreadsheets, another system or paper lists. You check it before you go live.'),
    ('check', 'Set up around your yard',
     'We set up your horses, owners, fields, livery rates and staff logins with you.'),
    ('owners', 'Meet us in person',
     'We can arrange a meeting in person, to see how your yard works.'),
    ('security', 'Your data kept safe',
     'Two-step sign-in, a backup every day, and only your people can see it. Export it at any time.'),
    ('mail', 'Help when you need it',
     'Real people answer within 1 working day, for as long as you use EquiTab.'),
]

# The About page (/about/): what EquiTab is (a horse CRM), why we built it,
# and what it does for a yard. The facts are the founder's (9 December
# 2026); each result is true of the app today (templates/help/articles/).
# No name, company or place yet: add them when they are given
# (docs/DESIGN_REVIEW.md, batch E).
ABOUT = {
    'heading': 'A horse CRM, built by those doing it',
    'intro': 'EquiTab keeps every horse, owner, job and bill in one place. We built it to run our own farm, '
             'across two sites.',
    'why_title': 'Why we built it',
    'why': [
        'We manage a farm across two locations, with many owners, many horses and many different feeding '
        'regimes. Vet bills, farrier visits and extras were all done by hand, and then added to each owner\'s '
        'bill.',
        'We could pay someone to do the admin, or build a system to do it. We built EquiTab, and now we offer it '
        'to other yards.',
    ],
    'results_title': 'What EquiTab does for your yard',
    'results': RESULTS,
    # Your photos of the farm (11 December 2026), with a light grade: one even row, small on the page,
    # with no captions (your request). (file under static/marketing/about/, what it shows, width, height)
    'photos': [
        ('gate.webp', 'Seven horses wait at a field gate under a big oak tree.', 600, 299),
        ('farm.webp', 'The farm from the air: the yard, the barns, the house and the fields round them.', 600, 403),
        ('foal.webp', 'A skewbald mare grazes, with her chestnut foal and a sheep beside her.', 600, 427),
    ],
    # The live numbers under the photos come from our own yard on EquiTab (marketing/stats.py).
    'work_title': 'How we work with you',
    'work': [
        'We set EquiTab up with you, and we move your data in from your spreadsheets or paper lists. Then we help '
        'with your first invoice run, and with any question after it.',
        'EquiTab is for livery, racing, polo and stud yards. Basic runs the yard, and Pro runs the office too, each '
        'at a price for each horse.',
    ],
}

# The hero's example invoice on Home is in marketing/demo.py: its dates
# move with today. "See it working" on Home shows the short films
# (HOME_FILMS, above).


# Pages made for one search each (docs/MARKETING_SITE_PLAN.md, 3.4): a
# question a yard types into Google, answered by the part of the app that
# does it. Each has its own address, title, steps, video and questions.
# Every claim is true of the app today (xero_integration, invoicing).
# One line for the price, used on the search pages and guides.
PRICE_LINE = (f"Basic is {PLANS[0]['price_label']} and Pro is {PLANS[1]['price_label']} for each horse a month")
# The date of the last change to a search page's facts, shown on the page.
# Change it when a fact on the page changes (docs/AI_SEARCH_PLAN.md, part 3).
_CHECKED = date(2026, 12, 16)
# Optional parts of a search page (templates/marketing/topic.html):
#   steps_title  the heading over the steps (default "How it works")
#   checklist    numbered checks: (title, what to look for, what EquiTab does)
#   compare      a table: (task, in a spreadsheet, in EquiTab)
#   roles        two lists side by side, under roles_title (default "Who does what")
#   not_for      when EquiTab is not the right choice
#   points       the list next to the price box
TOPIC_PAGES = {
    'xero-for-livery-yards': {
        'area': 'office', 'label': 'Xero',
        'title': 'Xero for livery yards: invoices and payments in sync | EquiTab',
        'description': 'Send livery invoices from EquiTab to Xero in one click. Each owner is a Xero contact, and payments '
                       'in Xero are matched back each night. In Pro, ' + PRO_PRICE + ' a month.',
        'heading': 'Xero for livery yards',
        'intro': 'EquiTab is not accounting software. It does the yard\'s side: horses, owners and what each owes. '
                 'It makes the invoices and keeps Xero up to date, so your accounts stay in Xero and nothing is '
                 'typed twice.',
        # Who does what: EquiTab is the yard's side; Xero stays the accounts.
        'roles': [
            ('EquiTab: the yard\'s side', ['Horses, owners and co-owners, with contacts and notes',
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
            ('EquiTab makes the invoices', 'From the livery days, the extras and each co-owner\'s share.'),
            ('They go to Xero', 'Send one invoice, or the whole month at once. Each owner is matched to a Xero '
                                'contact, or a new contact is made.'),
            ('Payments come back', 'Each night EquiTab checks Xero. A paid invoice is marked paid in EquiTab, and its '
                                   'overdue reminders stop.'),
        ],
        'points_title': 'What the Xero link does',
        'points': ['Invoices sent to Xero, one at a time or the whole month', 'Owners matched to Xero contacts, or new '
                   'contacts made', 'Payments in Xero matched back to EquiTab each night', 'Overdue reminders stop when '
                   'Xero shows an invoice paid', 'An invoice voided in Xero is cancelled in EquiTab'],
        'videos': ['office'],
        'faq': [
            ('Is EquiTab accounting software?', 'No. EquiTab does the yard\'s side: horses, owners and what each owes, '
                                              'charges, invoices and reminders. Your accounts stay in Xero. EquiTab keeps '
                                              'Xero up to date, so the office does not type anything twice.'),
            ('Do we need Xero to use EquiTab?', 'No. EquiTab makes and emails the invoices without Xero. The Xero '
                                              'link is for yards that keep their accounts in Xero.'),
            ('Does the Xero link cost more?', f'The Xero link is in Pro: {PRO_PRICE} a month, plus VAT. There is '
                                              'no extra charge for it.'),
            ('Who sends the invoice to the owner?', 'EquiTab emails it to each owner, from your yard. The same invoice '
                                                    'is in Xero, for your accounts.'),
            ('Do we send each invoice to Xero by hand?', 'No. Send one invoice, or tick the whole month and send them '
                                                         'all at once.'),
            ('What happens when an owner pays?', 'Each night EquiTab checks Xero. When Xero shows an invoice paid, '
                                                 'EquiTab marks it paid and stops its reminders.'),
            ('Does EquiTab work with QuickBooks or Sage?', 'Not today. EquiTab works with Xero only.'),
        ],
        'og_image_alt': 'EquiTab: Xero for livery yards. The Owners screen, in an example yard.',
        'updated': _CHECKED,
        'cta_title': 'See an invoice go from EquiTab to Xero',
    },
    'livery-yard-invoicing': {
        'area': 'office', 'label': 'Invoicing',
        'title': 'Livery yard invoicing software: monthly invoices in one click | EquiTab',
        'description': 'Make every owner\'s monthly livery invoice from your records in one click: livery days, '
                       'extras and co-owner shares. Email each owner, and send them to Xero. In Pro, ' + PRO_PRICE + ' a month.',
        'heading': 'Livery yard invoicing',
        'intro': 'Each month\'s invoices come from what the yard already records: livery days, extras and co-owner '
                 'shares. Make the month\'s invoices in one go, then email them to owners.',
        'steps': [
            ('Record the month', 'EquiTab counts each horse\'s days on the yard at its livery rate. Staff add extras, such '
                                 'as a farrier visit, and the office approves them.'),
            ('Make the invoices', 'EquiTab makes each owner\'s invoice for the month in one click. Co-owners each get an '
                                  'invoice for their share.'),
            ('Send them', 'EquiTab emails each owner, and sends the invoices to Xero if you use it. Payments, credit '
                          'notes and owner statements are in EquiTab too.'),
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
            ('Do owners get reminders?', 'Yes. EquiTab emails an owner when an invoice is overdue.'),
            ('Is EquiTab accounting software?', 'No. EquiTab makes and sends the yard\'s invoices and follows them up. '
                                              'Your accounts stay in your accounting software. With Xero, EquiTab keeps it '
                                              'up to date.'),
            ('Do we need Xero?', 'No. EquiTab makes, sends and follows up invoices without it. The Xero link is there if '
                                 'your accounts are in Xero.'),
            ('Does invoicing cost more?', f'Invoicing is in Pro: {PRO_PRICE} a month, plus VAT.'),
        ],
        'og_image_alt': 'EquiTab: livery yard invoicing. The Charges screen, in an example yard.',
        'updated': _CHECKED,
        'cta_title': 'See a month\'s invoices from your own records',
    },
    # Guides (docs/AI_SEARCH_PLAN.md, part 3): the questions a yard asks
    # before it buys, answered honestly, EquiTab's limits included.
    'how-to-choose-livery-yard-software': {
        'area': 'yard', 'label': 'Buyer\'s guide',
        'title': 'How to choose livery yard software: 10 checks for UK yards | EquiTab',
        'description': 'What livery yard software must do, in 10 checks: horse records, health reminders, fields, '
                       'extras, invoices, Xero, staff, phone, price and moving your data. And when EquiTab is not '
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
             f'A price for each horse: {PRICE_LINE}, plus VAT. Monthly, with {NOTICE}\'s notice.'),
            ('Moving in, and moving out', 'Who moves your data in, and how you get it out if you leave.',
             'We move your data in. You can export your horses and owners at any time.'),
        ],
        'not_for': [
            'You keep your accounts in QuickBooks or Sage. EquiTab links to Xero only.',
            'You want the software to take card payments. EquiTab can put your own card payment link (for example '
            'SumUp) on invoices, but it does not take payments.',
            'You need lesson or arena bookings for a riding school. EquiTab does not do bookings.',
            'You need an app from the App Store or Google Play. EquiTab runs in the browser, and you can add it to '
            'your phone\'s home screen.',
            'You need training or breeding records today. They are coming very soon.',
        ],
        'videos': ['horses', 'office'],
        'faq': [
            ('How much does livery yard software cost?', 'Most products charge per horse each month, per module, or '
                                                         'a fixed fee. EquiTab charges for each horse: '
                                                         f'{PRICE_LINE}, plus VAT.'),
            ('What is the difference between livery yard software and accounting software?',
             'Livery yard software does the yard\'s side: horses, owners, health, fields, extras and invoices. '
             'Accounting software, such as Xero, keeps the ledger, the bank and VAT. EquiTab does the yard\'s side '
             'and sends the invoices to Xero.'),
            ('Can I try it before I pay?', f'Yes. Ask us for a free {TRIAL} trial. We set it up with your '
                                           'own horses and owners.'),
            ('Will I have to type in all my data?', 'No. We move your data in for you, from spreadsheets, another '
                                                    'system or paper lists. You check it before you go live.'),
            ('Does it work on a phone?', 'Yes. EquiTab runs in the browser on a phone, a tablet or a computer. You '
                                         'can add it to your phone\'s home screen.'),
            ('Can we leave if it is not right for us?', f'Yes. You pay month by month, with {NOTICE}\'s notice. You '
                                                        'can export your horses and owners at any time.'),
        ],
        'og_image_alt': 'EquiTab: how to choose livery yard software. The Horses screen, in an example yard.',
        'updated': _CHECKED,
        'cta_title': 'Put EquiTab through the 10 checks',
    },
    'livery-yard-spreadsheet': {
        'area': 'office', 'label': 'Spreadsheets',
        'title': 'Livery yard spreadsheet or software? When to move on | EquiTab',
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
            ('Price', 'Free', f'From {FROM_PRICE} a month, plus VAT'),
        ],
        'steps_title': 'Moving from a spreadsheet',
        'steps': [
            ('Send us your spreadsheet', 'We move your horses, owners, fields and rates into EquiTab for you. Paper '
                                         'lists are fine too.'),
            ('Check it', 'You check everything before you go live, so nothing is lost.'),
            ('Run your first month', 'We help you with your first invoice run, and with any question after that.'),
        ],
        'videos': ['office', 'locations'],
        'faq': [
            ('Can EquiTab use my spreadsheet?', 'Yes. Send it to us, and we move your horses, owners, fields and rates '
                                              'into EquiTab. You check it before you go live.'),
            ('Which features do I get?', 'Basic has horses, health, feed, fields, owners and staff. Pro adds '
                                         f'invoices, extras and Xero. {PRICE_LINE}, plus VAT.'),
            ('Can I get my data out again?', 'Yes. You can export your horses and owners at any time.'),
            ('Can I try it first?', f'Yes. Ask us for a free {TRIAL} trial, set up with your own horses and '
                                    'owners.'),
        ],
        'og_image_alt': 'EquiTab: a spreadsheet or livery yard software? The Owners screen, in an example yard.',
        'updated': _CHECKED,
        'cta_title': 'Send us your spreadsheet',
        'cta_line': 'We\'ll show you your own yard in EquiTab.',
    },
    # For racing yards (your request of 13 December 2026): their focus is the barns and the owners. All true of
    # the app today, with Barns and Owner updates on (they are on in production): stables in each barn, in a
    # courtyard, centre aisle or row plan; moves, swaps and undo; owners and co-owners billed by share; owner
    # updates drafted each Friday and for each race entry, declaration and result, sent by a person, to every
    # owner of the horse; a page for each owner with no password (docs/OWNER_UPDATES.md,
    # docs/BARNS_AND_STABLES_PLAN.md). Training stays "Coming very soon" (your choice).
    'racing-yard-software': {
        'area': 'yard', 'label': 'Racing',
        'title': 'Racing yard software: barns, stables and owners | EquiTab',
        'description': 'For racing yards: who is in each stable, co-owners billed by share, and owner updates with '
                       'photos, entries and results. From ' + FROM_PRICE + ' a month.',
        'heading': 'Racing yard software',
        'intro': 'EquiTab keeps your barns and your owners in one place. See who is in each stable, split each bill '
                 'between co-owners, and send owners updates with photos, race entries and results.',
        # The picture under the heading: a barn's stables beside an owner update (topic.html).
        'visual': 'marketing/_topic_visual.html',
        'owner_view': OWNER_VIEW,
        'door_tag': DOOR_TAG,
        # Its example yard: every name is invented. The race line is the app's own draft, word for word. The
        # bill: 30 days at £62.00 is £1,860.00; 60% and 40% of it are £1,116.00 and £744.00.
        'example': {
            'barn': 'Top Barn', 'site': 'Hill Farm', 'layout': 'Centre aisle',
            'rows': [[(1, 'Copper Comet', False), (2, 'Night Raid', False), (3, 'Harbour Light', True),
                      (4, 'Quiet Storm', False)],
                     [(5, 'Red Ensign', False), (6, '', False), (7, 'Kilbride Lass', False),
                      (8, 'Silver Arrow', False)]],
            'in_use': 7, 'stables': 8,
            # The barn's latest stable moves: a move, a swap of two horses, an arrival (each stable keeps its history).
            'moves': [('Night Raid moved into stable 2', 'Today'),
                      ('Quiet Storm and Red Ensign swapped stables', 'Yesterday'),
                      ('Kilbride Lass arrived, in stable 7', '2 Dec')],
            'people': 'Your owners',
            'update': {'horse': 'Copper Comet', 'chip': 'Race news', 'to': 'Olivia Reed, James Whitlock',
                       'summary': 'Copper Comet is declared to run in the Novices\' Hurdle at Ludlow on Thu 17 Dec '
                                  '(2m), ridden by J. Rowe.',
                       'word': 'Schooled well on Tuesday and ate up. We expect a good run.',
                       'photo': 'marketing/see_it/horse-bay.webp'},
            'bill': {'title': 'Copper Comet · November', 'note': 'Split by share',
                     'top': ('Livery £62.00 per day · 30 days (1 to 30 Nov 2026)', '£1,860.00'),
                     'rows': [('Olivia Reed', '60%', '£1,116.00'), ('James Whitlock', '40%', '£744.00')]},
            'caption': 'An example racing yard in EquiTab. Top Barn, a centre aisle barn, has 7 of its 8 stables in '
                       'use, with the horse\'s name in each stable. Beside it, a race update for Copper Comet waits '
                       'to be sent to both of its owners, with a photo and the yard\'s word. Its November livery of '
                       '£1,860.00 is split 60% and 40% between the two owners.',
        },
        'roles_title': 'Your barns and your owners',
        'roles': [
            ('Your barns and stables', ['A plan of each barn: a courtyard, a centre aisle or a row, with numbered '
                                        'stables',
                                        'Who is in each stable, and how many stables are free',
                                        'Move a horse to a stable, swap two horses, and undo',
                                        'Day turnout for barn horses, for one horse or the whole barn',
                                        'Each stable keeps its history',
                                        'Door tags in each owner\'s racing colours, for a whole barn at once']),
            ('Your owners', ['Owners and co-owners, each with a share of the horse',
                             'Each owner\'s racing colours on their record',
                             'Livery and extras split by share on each owner\'s invoice',
                             'A weekly update for each horse, drafted for you, with photos and a voice note',
                             'Race entries, declarations and results, sent to every owner of the horse',
                             'A page for each owner with their horse\'s updates, with no password',
                             'Statements, overdue reminders and Xero']),
        ],
        'steps_title': 'How a racing yard uses EquiTab',
        'steps': [
            ('Draw your barns', 'Add each barn as a courtyard, a centre aisle or a row, and number the stables. A tack '
                                'room or a feed room can take a place in the plan.'),
            ('Put each horse in its stable', 'Move a horse in one step, or swap two. EquiTab keeps the history, and '
                                             'shows how many stables are free.'),
            ('Keep the owners up to date', 'Each Friday EquiTab drafts an update for each horse. A race entry or a '
                                           'result starts one too. Add your word and photos, then send it.'),
        ],
        # Training is built but not out: shown as coming (topic.html), with the design partner link.
        'soon': 'Lots and the lot board, each horse\'s work, and the gallops. In Pro when it\'s out. '
                'Design partners use it first and help shape it.',
        'points_title': 'What a racing yard gets',
        'points': ['A plan of every barn, with who is in each stable', 'Door tags in each owner\'s racing colours',
                   'Owners and co-owners, billed by share',
                   'Owner updates with photos, voice notes, race entries and results',
                   'Health: vaccinations, farrier, vet visits and worming', 'Invoices, statements and overdue reminders',
                   'Xero, staff and the rota'],
        'videos': ['office', 'charges'],
        'faq': [
            ('Does EquiTab do training: lots, work and the gallops?',
             'Training is coming very soon: lots and the lot board, each horse\'s work, and the gallops. Design '
             'partners use it first. Race entries and results are in EquiTab today, in owner updates.'),
            ('How do owners hear about their horse?',
             'Each Friday EquiTab drafts an update for each horse from the week\'s records. A race entry, a declaration '
             'or a result starts a draft too. The yard adds its own word and photos, then sends it. Nothing is sent '
             'by itself.'),
            ('Do co-owners get the updates and the bills?',
             'Yes. Every owner of a horse gets its updates, not only the main contact. Each co-owner\'s invoice has '
             'their share of the livery and the extras.'),
            ('Can an owner see all their horse\'s updates in one place?',
             'Yes. Each update email has a link to the owner\'s own page, with the horse\'s updates, photos and voice '
             'notes. It needs no password, and the yard can stop the link at any time.'),
            ('Can EquiTab print the name tags for our stable doors?',
             'Yes. EquiTab fills each door tag from the horse\'s record: its name, box, breeding, age and owners, in '
             'the racing colours of its owner, with a note for the door. Print one tag, or every tag in a barn in '
             'box order, in five sizes from C7 to A5.'),
            ('Can we show the stables as they are laid out?',
             'Yes. Each barn is a courtyard, a centre aisle or a row, with numbered stables. A tack room or a feed '
             'room can take a place in the plan.'),
            ('Do owners get a login?',
             'Not today. Owners get their updates by email, with a link to their own page.'),
            ('What does it cost?',
             f'{PRICE_LINE}, plus VAT. Set-up and moving your data in are included.'),
        ],
        'og_image_alt': 'EquiTab for racing yards: a barn\'s stables and an owner update, in an example yard.',
        'updated': date(2026, 12, 14),
        'cta_title': 'See your barns and owners in EquiTab',
    },
    # For polo yards (your request of 13 December 2026). All true of the app today: every pony on record, the
    # map of the fields with who is in each, moving a group in one step, turnout and field rest, barns and
    # stables (on in production), health and farrier due dates, co-owners billed by share, livery by the day
    # and extras on each invoice, quick updates to every owner of the pony (Owner updates, on in production),
    # a login for each groom. Chukka and lot planning is part of Training: "Coming very soon".
    'polo-yard-software': {
        'area': 'yard', 'label': 'Polo',
        'title': 'Polo yard software: ponies, fields and patrons | EquiTab',
        'description': 'For polo yards: every pony on record, who is in each field and stable, farrier and vet due '
                       'dates, and patrons billed by the day. From ' + FROM_PRICE + ' a month.',
        'heading': 'Polo yard software',
        'intro': 'EquiTab keeps every pony, field and patron in one place. See where each pony is, keep the farrier '
                 'and the vet up to date, and bill each patron from your records.',
        'visual': 'marketing/_topic_visual.html',
        # Its example yard: every name is invented. The bill: 30 days at £45.00 is £1,350.00 a pony; three ponies
        # are £4,050.00.
        'example': {
            'barn': 'Pony Barn', 'site': 'Home Farm', 'layout': 'Centre aisle',
            'rows': [[(1, 'Tango', False), (2, 'Bonita', False), (3, 'Gaucha', True), (4, 'Pampa', False)],
                     [(5, 'Luna', False), (6, 'Mora', False), (7, 'Chispa', False), (8, '', False)]],
            'in_use': 7, 'stables': 8,
            'moves': [('Bonita in from the Summer Field, to stable 2', 'Today'),
                      ('Tango and Luna swapped stables', 'Yesterday'),
                      ('Chispa arrived, in stable 7', '2 Dec')],
            'people': 'Your patrons',
            'update': {'horse': 'Tango, Bonita, Luna', 'chip': 'Quick update', 'to': 'Clara Vane', 'summary': '',
                       'word': 'All three came back sound from Saturday\'s chukkas. Bonita is in from the field and '
                               'shod for the season.',
                       'photo': 'marketing/l2h/horse-tall.webp'},
            'bill': {'title': 'Clara Vane · November', 'note': '3 ponies',
                     'top': ('Livery £45.00 per day · 30 days (1 to 30 Nov 2026)', '£4,050.00'),
                     'rows': [('Tango', '30 days', '£1,350.00'), ('Bonita', '30 days', '£1,350.00'),
                              ('Luna', '30 days', '£1,350.00')]},
            'caption': 'An example polo yard in EquiTab. Pony Barn, a centre aisle barn, has 7 of its 8 stables in use, '
                       'with the pony\'s name in each stable, and its latest moves. Beside it, a quick update about '
                       'three ponies waits to be sent to their patron, Clara Vane, with a photo and the yard\'s word. '
                       'Her November livery for the three ponies is £4,050.00, £1,350.00 for each pony.',
        },
        'roles_title': 'Your ponies and your patrons',
        'roles': [
            ('Your ponies and fields', ['Every pony on record: passport, photos, owners and history',
                                        'A map of your fields, with the ponies in each',
                                        'Move a group of ponies in one step',
                                        'Turnout and field rest',
                                        'A plan of each barn, with who\'s in each stable',
                                        'Farrier, vet, vaccinations and worming, with a due list for the yard']),
            ('Your patrons and owners', ['Patrons and co-owners, each with a share of the pony',
                                         'Livery by the day, and extras such as transport, on each invoice',
                                         'Staff add extras from the yard, and the office checks them',
                                         'Quick updates with photos and a voice note, to every owner of the pony',
                                         'Statements, overdue reminders and Xero']),
        ],
        'steps_title': 'How a polo yard uses EquiTab',
        'steps': [
            ('Put every pony on record', 'Add each pony with its passport, photos and owners. We move your data in '
                                         'for you.'),
            ('See where each pony is', 'Each field and barn shows its ponies. Move a group in one step when the '
                                       'season starts or ends.'),
            ('Bill each patron from your records', 'EquiTab counts each pony\'s days at its rate, adds the extras, and '
                                                   'makes each patron\'s invoice.'),
        ],
        'soon': 'Lots and the lot board, and each pony\'s work. Chukka planning is part of it. In Pro when it\'s '
                'out. Design partners use it first and help shape it.',
        'points_title': 'What a polo yard gets',
        'points': ['Every pony on record, with a due list for health and the farrier',
                   'A map of your fields and a plan of each barn', 'Patrons and co-owners, billed by share',
                   'Livery by the day, extras and monthly invoices', 'Quick updates to owners, with photos',
                   'Xero, staff logins and the rota'],
        'videos': ['locations', 'office'],
        'faq': [
            ('Does EquiTab plan chukkas and lots?',
             'Not yet. Training is coming very soon: lots, the lot board and each pony\'s work. Design partners '
             'use it first.'),
            ('Can we see which ponies are in each field?',
             'Yes. Each field and barn shows its ponies, on a map of your yard. Move a group of ponies in one step.'),
            ('Can a patron share a pony with another owner?',
             'Yes. A pony can have co-owners, each with a share. Each one\'s invoice has their share of the livery '
             'and the extras.'),
            ('Can grooms use it on their phone?',
             'Yes. EquiTab works on a phone, a tablet and a computer, and installs on the home screen. Each groom has '
             'their own login, with access to suit their job.'),
            ('How do patrons hear about their ponies?',
             'Send a quick update with photos and a voice note, for one pony or many. Every owner of the pony gets '
             'it by email, with a link to their own page.'),
            ('What does it cost?',
             f'{PRICE_LINE}, plus VAT. Set-up and moving your data in are included.'),
            ('Can we try it first?', f'Yes. Ask us for a free {TRIAL} trial, set up with your own ponies '
                                     'and patrons.'),
        ],
        'og_image_alt': 'EquiTab for polo yards: a barn\'s stables, a quick update and a patron\'s bill, in an example '
                        'yard.',
        'updated': date(2026, 12, 13),
        'cta_title': 'See your ponies and patrons in EquiTab',
    },
    # Owner updates, for every kind of yard (13 December 2026: "continue improving the website"). All true of
    # the app today, with Owner updates on (it is in production): docs/OWNER_UPDATES.md, sections 1 to 6.
    'horse-owner-updates': {
        'area': 'office', 'label': 'Owner updates',
        'title': 'Horse owner updates: photos and news for every owner | EquiTab',
        'description': 'Each week EquiTab drafts an update for each horse from your records. Add your word and photos, '
                       'then send it to every owner. In Pro, ' + PRO_PRICE + ' a month.',
        'heading': 'Horse owner updates',
        'intro': 'Owners want to hear about their horse. Each week EquiTab drafts an update for each horse from what '
                 'the yard recorded. Add your word and photos, and send it to every owner.',
        'owner_view': OWNER_VIEW, 'owner_view_first': True,
        'roles_title': 'What the yard does, and what the owner gets',
        'roles': [
            ('The yard', ['Each Friday, a draft for each horse from the week\'s records',
                          'Moves, the farrier, vaccinations and worming go in by themselves',
                          'A vet visit, a new condition or a large cost waits for your own word',
                          'Add your word, plans, photos and a voice note',
                          'A quick update for one horse or many, from your phone',
                          'Nothing is sent until you send it']),
            ('The owner', ['One email with all their horses\' updates',
                           'Up to 3 photos in the email, and the rest on their own page',
                           'Their own page for each horse, with no password',
                           'Replies go straight to the yard',
                           'Nothing arrives at night: quiet hours hold it until the morning']),
        ],
        'steps': [
            ('EquiTab drafts it', 'Each Friday morning, a draft for each horse covers the last 7 days: moves, the '
                                'farrier, vaccinations, worming and photos.'),
            ('You add your word', 'Read the drafts, and add your word, plans and photos. A vet visit or a large '
                                  'cost waits for your word before it can go.'),
            ('Every owner gets it', 'One email for each owner, with all their horses. Its link opens their own '
                                    'page, with every update and photo.'),
        ],
        'points_title': 'What is in owner updates',
        'points': ['A weekly draft for each horse', 'Quick updates from your phone, with photos and a voice note',
                   'Race entries, declarations and results', 'Every co-owner gets it', 'Quiet hours at night',
                   'Share from your phone when an owner has no email'],
        'videos': ['office'],
        'faq': [
            ('Does EquiTab send updates by itself?',
             'No. EquiTab drafts them. A person reads each one and sends it.'),
            ('What goes in the weekly draft?',
             'The last 7 days from your records: moves, the farrier, vaccinations, worming and photos. A vet visit, '
             'a new condition or a large cost waits for your own word, and the amount is not in the text.'),
            ('Do co-owners get it too?',
             'Yes. Every owner of the horse gets it, not only the main contact. An owner of several horses gets one '
             'email with all of them.'),
            ('What if an owner has no email address?',
             'Share the update from your phone instead, by WhatsApp or a text message, then mark it as shared.'),
            ('Can an owner reply?', 'Yes. Replies go to your yard\'s email address.'),
            ('How long does the owner\'s link work?',
             'For 90 days after the last update that carried it, and only while they own the horse. You can stop an '
             'owner\'s links at any time, for example after a sale.'),
            ('What does it cost?',
             f'Owner updates are in Pro: {PRO_PRICE} a month, plus VAT.'),
        ],
        'og_image_alt': 'EquiTab: horse owner updates. The update email and the owner\'s own page, in an example yard.',
        'updated': date(2026, 12, 13),
        'cta_title': 'See an owner update from your own yard',
    },
    # Billing co-owners of a horse (13 December 2026: "continue improving the website"). All true of the app
    # today: invoicing/services.py splits livery and extras by each OwnershipShare percentage, rounds each
    # owner's share to the penny and gives the remainder to the primary contact; an extra can name the owner who
    # pays (Bill To); each owner gets their own invoice and statement. Not claimed: a change of owners part way
    # through a month (docs/OWNERSHIP_WITH_DATES_PLAN.md is not built).
    'horse-co-ownership-billing': {
        'area': 'office', 'label': 'Co-owners',
        'title': 'Billing co-owners of a horse: split livery by share | EquiTab',
        'description': 'Split each horse\'s livery and extras between its co-owners by share. Each owner gets their '
                       'own invoice, and every penny is billed. In Pro, ' + PRO_PRICE + ' a month.',
        'heading': 'Billing co-owners of a horse',
        'intro': 'A horse with two or more owners needs each bill split the same way, every month. EquiTab splits the '
                 'livery and the extras by each owner\'s share, and makes each owner their own invoice.',
        'steps': [
            ('Set each owner\'s share', 'Add the owners of the horse, each with a percentage, and choose the main '
                                       'contact.'),
            ('Record the month', 'EquiTab counts the livery days. Staff add extras from the yard, and the office '
                                 'checks them.'),
            ('Make the invoices', 'Each owner gets their own invoice, with their share of the livery and the extras. '
                                  'Send them all at once, and to Xero.'),
        ],
        'compare_title': 'A spreadsheet, or EquiTab',
        'compare': [
            ('Work out each owner\'s share', 'A formula for each horse, checked each month',
             'Set the shares once. Each invoice uses them'),
            ('The odd penny', 'Someone rounds it by hand',
             'The main contact\'s invoice takes it, so every penny is billed'),
            ('An extra for one owner only', 'A note to remember', 'Choose who pays when you add the extra'),
            ('Each owner\'s invoice', 'A copy for each owner, by hand', 'Made for each owner from the month\'s records'),
            ('Sending the invoices', 'One email at a time', 'Send the month\'s invoices at once, and to Xero'),
        ],
        'points_title': 'What co-owner billing includes',
        'points': ['Shares as percentages, with a main contact', 'Livery and extras split by share',
                   'Every penny billed: the main contact takes the rounding', 'An extra for one owner only, when '
                   'you choose', 'Each owner\'s own invoice and statement', 'A Xero contact for each owner'],
        'videos': ['office'],
        'faq': [
            ('Can a horse have more than two owners?',
             'Yes. Add as many owners as the horse has, each with a share.'),
            ('What happens to the odd penny?',
             'Each owner\'s share is rounded to the penny. The main contact\'s invoice takes what is left, so the '
             'full amount is always billed.'),
            ('Can one owner pay for an extra alone?',
             'Yes. When you add the extra, choose the owner who pays. If you do not, it is split by share.'),
            ('Does each co-owner get their own invoice?',
             'Yes. Each owner\'s invoice has their share of each horse they own, with the livery and the extras.'),
            ('Do co-owners get owner updates too?',
             'Yes. Every owner of the horse gets its updates, not only the main contact.'),
            ('What does it cost?',
             f'Co-owner billing is in Pro: {PRO_PRICE} a month, plus VAT.'),
        ],
        'og_image_alt': 'EquiTab: billing co-owners of a horse. The Owners screen, in an example yard.',
        'updated': date(2026, 12, 13),
        'cta_title': 'See your co-owned horses billed in EquiTab',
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
