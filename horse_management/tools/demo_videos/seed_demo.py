"""The demo yard for the demo videos (tools/demo_videos/README.md).

    python manage.py shell < tools/demo_videos/seed_demo.py

Every name, place and number here is made up. Pip, Sarah Jones and the
pedigrees are the same as on the marketing site (marketing/demo.py), so
the videos and the Home page agree. Dates count from today, so a video
made next year still looks current.

It makes a sign-in with a known password, so it runs only on a new SQLite
database with DEMO_YARD=1 in the environment: make.py sets both.
"""

import os
import random
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

if os.environ.get('DEMO_YARD') != '1' or 'sqlite' not in settings.DATABASES['default']['ENGINE']:
    raise SystemExit('seed_demo.py runs only on a throwaway SQLite database with DEMO_YARD=1 (use make.py).')

from billing.models import ExtraCharge, FeedOut, FeedType, ServiceProvider  # noqa: E402
from core.models import (  # noqa: E402
    BusinessSettings, Horse, Location, OwnershipShare, Placement, RateType, Stable, StableStay,
)
from core.models import Owner  # noqa: E402
from core.stables import add_stables  # noqa: E402
from health.models import (  # noqa: E402
    BreedingRecord, FarrierVisit, MedicalCondition, Vaccination, VaccinationType, VetVisit,
    WormEggCount, WormingTreatment,
)
from invoicing.models import Invoice, Payment  # noqa: E402
from invoicing.services import InvoiceService  # noqa: E402
from staff.models import Shift, StaffMember  # noqa: E402
from training.models import Activity, HorseTraining, Lot, LotWeekPlan, Rider, Venue, WorkType  # noqa: E402
from training import services as training  # noqa: E402

random.seed(23)
User = get_user_model()
today = timezone.localdate()


def ago(days):
    return today - timedelta(days=days)


# ── The yard and its people ──────────────────────────────────────────────
sam = User.objects.create_superuser('sam', 'sam@example.com', 'DemoYard123!', first_name='Sam', last_name='Carter')

yard = BusinessSettings.get_settings()
yard.business_name = 'Hill Farm Livery'
yard.address = 'Hill Farm\nExample Lane\nExampleton\nZZ99 9ZZ'
yard.phone = '01632 960123'
yard.email = 'office@example.com'
yard.website = ''
yard.bank_details = 'Example Bank. Sort code 00-00-00. Account 00000000.'
yard.invoice_prefix = 'INV'
yard.next_invoice_number = 201
yard.default_payment_terms = 14
yard.save()

vets = ServiceProvider.objects.create(name='Brookside Equine Vets', provider_type='vet', phone='01632 960200')
farrier = ServiceProvider.objects.create(name='R. Lane Farrier', provider_type='farrier', phone='07700 900300')
dentist = ServiceProvider.objects.create(name='Vale Equine Dentistry', provider_type='dentist')

grass = RateType.objects.create(name='Grass livery', daily_rate=Decimal('6.00'), applies_to='field')
part = RateType.objects.create(name='Part livery', daily_rate=Decimal('14.00'), applies_to='any')
full = RateType.objects.create(name='Full livery', daily_rate=Decimal('20.00'), applies_to='barn')
training_rate = RateType.objects.create(
    name='Full livery and exercise', daily_rate=Decimal('28.00'), applies_to='barn', includes_exercise=True,
)

# ── The sites, fields and barns ──────────────────────────────────────────
# The fields of Hill Farm: shapes drawn in a 520 x 340 box (the old Home
# page map), turned into map points. One unit is 1.25 m here.
BASE_LAT, BASE_LON = 51.9000, -1.6000
M_LAT, M_LON = 1 / 111_320, 1 / 68_700


def polygon(points, east=0.0):
    ring = [[round(BASE_LON + east + x * 1.25 * M_LON, 6), round(BASE_LAT - y * 1.25 * M_LAT, 6)] for x, y in points]
    return {'type': 'Polygon', 'coordinates': [ring + [ring[0]]]}


def middle(shape):
    ring = shape['coordinates'][0][:-1]
    return (Decimal(str(round(sum(p[1] for p in ring) / len(ring), 6))),
            Decimal(str(round(sum(p[0] for p in ring) / len(ring), 6))))


def field(site, name, points, usage='horses', capacity=6, east=0.0):
    shape = polygon(points, east)
    lat, lon = middle(shape)
    return Location.objects.create(
        site=site, name=name, usage=usage, capacity=capacity, boundary=shape, boundary_source='manual',
        latitude=lat, longitude=lon,
    )


places = {
    'Top Field': field('Hill Farm', 'Top Field', [(20, 30), (190, 20), (200, 120), (24, 132)], capacity=8),
    'Long Meadow': field('Hill Farm', 'Long Meadow', [(190, 20), (360, 26), (356, 112), (200, 120)], 'mixed', 6),
    'Hay Field': field('Hill Farm', 'Hay Field', [(360, 26), (500, 40), (496, 150), (356, 112)], 'hay', 0),
    'Bottom Paddock': field('Hill Farm', 'Bottom Paddock', [(24, 132), (200, 120), (206, 228), (30, 238)], capacity=4),
    'Mare Paddock': field('Hill Farm', 'Mare Paddock', [(200, 120), (356, 112), (360, 210), (206, 228)], capacity=5),
    'Winter Field': field('Hill Farm', 'Winter Field', [(356, 112), (496, 150), (490, 300), (372, 300), (360, 210)],
                          'rested', 6),
    'River Paddock': field('Brook Yard', 'River Paddock', [(0, 0), (150, 10), (140, 110), (10, 120)], east=0.018),
    'Orchard': field('Brook Yard', 'Orchard', [(150, 10), (280, 0), (290, 100), (140, 110)], east=0.018, capacity=4),
    'Far Ley': field('Brook Yard', 'Far Ley', [(10, 120), (140, 110), (150, 230), (0, 240)], 'rested', east=0.018),
}
# Rested ground: the app counts the days from the start of the rest. After
# 14 days a field is ready, so it shows under "Nearest ready ground".
from core.models import LocationUsagePeriod  # noqa: E402

for name, days in (('Winter Field', 45), ('Far Ley', 30)):
    LocationUsagePeriod.objects.create(location=places[name], usage='rested', start_date=ago(days))

barns = {}
for site, name, count, lat, lon in (
    # South of the fields of each site, so a barn's mark is not on a field.
    ('Hill Farm', 'Barn A', 6, BASE_LAT - 0.0041, BASE_LON + 0.0012),
    ('Hill Farm', 'Barn B', 6, BASE_LAT - 0.0041, BASE_LON + 0.0035),
    ('Brook Yard', 'Stable Yard', 4, BASE_LAT - 0.0032, BASE_LON + 0.0215),
):
    barn = Location.objects.create(
        site=site, name=name, location_type=Location.LocationType.BARN, layout='row',
        latitude=Decimal(str(round(lat, 6))), longitude=Decimal(str(round(lon, 6))),
    )
    add_stables(barn, count)
    barns[name] = barn
places.update(barns)

# ── Owners ───────────────────────────────────────────────────────────────
OWNERS = [
    'Tom Hart', 'Amy Cole', 'Ben Cole', 'Sarah Jones', 'Raj Patel', 'Priya Patel', 'Claire Moss',
    'Helen Marsh', 'James Whitlock', 'Lucy Grant', 'Mark Ellis', 'Nina Shah', 'Olivia Reed', 'Peter Lowe',
]
owners = {}
for number, name in enumerate(OWNERS, start=1):
    owners[name] = Owner.objects.create(
        name=name, email=name.split()[0].lower() + '@example.com', phone=f'07700 900{100 + number:03d}',
        address=f'{number} Example Road\nExampleton\nZZ99 9ZZ',
    )

# ── Horses ───────────────────────────────────────────────────────────────
# name, colour, sex, age, height (hands.inches), owners and shares, place, rate,
# days on the yard, sire, dam
HORSES = [
    ('Bramble', 'chestnut', 'gelding', 12, '16.1', [('Tom Hart', 100)], 'Top Field', grass, 640, 'Brigadoon', 'Hazel Wood'),
    ('Duke', 'grey', 'gelding', 15, '16.3', [('Amy Cole', 50), ('Ben Cole', 50)], 'Barn A', full, 1060,
     'Silver Duke', 'Moonlight'),
    ('Pip', 'bay', 'mare', 9, '15.2', [('Sarah Jones', 100)], 'Barn A', full, 210, 'Dun Harley', 'Mistral Lady'),
    ('Maple', 'dun', 'mare', 6, '15.0', [('Raj Patel', 60), ('Priya Patel', 40)], 'Top Field', grass, 96,
     'Golden Oak', 'Sycamore'),
    ('Otis', 'black', 'gelding', 7, '17.0', [('Claire Moss', 100)], 'Long Meadow', grass, 36, 'Night Watch',
     'Ebony Rose'),
    ('Rosa', 'bay', 'mare', 14, '15.3', [('Helen Marsh', 100)], 'Long Meadow', grass, 800, '', ''),
    ('Jet', 'black', 'gelding', 10, '16.0', [('James Whitlock', 100)], 'Long Meadow', grass, 420, '', ''),
    ('Willow', 'grey', 'mare', 8, '15.1', [('Lucy Grant', 100)], 'Long Meadow', part, 300, 'Grey Fox', 'Wild Rose'),
    ('Hector', 'brown', 'gelding', 16, '16.2', [('Mark Ellis', 100)], 'Barn A', full, 1500, '', ''),
    ('Bonnie', 'skewbald', 'mare', 11, '14.2', [('Nina Shah', 100)], 'Bottom Paddock', grass, 260, '', ''),
    ('Clover', 'chestnut', 'mare', 10, '15.2', [('Olivia Reed', 100)], 'Mare Paddock', grass, 700, 'Clover Hill',
     'Red Poppy'),
    ('Daisy', 'palomino', 'mare', 7, '14.3', [('Peter Lowe', 100)], 'Mare Paddock', grass, 180, '', ''),
    ('Fern', 'bay', 'mare', 12, '16.0', [('Olivia Reed', 100)], 'Mare Paddock', grass, 900, 'Kilbrook Star',
     'Bracken'),
    ('Hazel', 'roan', 'mare', 5, '15.1', [('Sarah Jones', 100)], 'Mare Paddock', grass, 120, '', ''),
    ('Archie', 'bay', 'gelding', 8, '16.2', [('James Whitlock', 100)], 'Barn B', training_rate, 330, 'Archway',
     'Fair Lady'),
    ('Captain', 'grey', 'gelding', 9, '16.3', [('Lucy Grant', 100)], 'Barn B', training_rate, 520, '', ''),
    ('Domino', 'piebald', 'gelding', 6, '15.2', [('Mark Ellis', 100)], 'Barn B', training_rate, 150, '', ''),
    ('Ember', 'chestnut', 'mare', 7, '16.0', [('Helen Marsh', 100)], 'Barn B', training_rate, 240, 'Fire Opal',
     'Amber Glow'),
    ('Flint', 'grey', 'gelding', 10, '16.1', [('Nina Shah', 100)], 'Barn B', training_rate, 610, '', ''),
    ('Kestrel', 'bay', 'mare', 6, '15.3', [('Peter Lowe', 100)], 'Barn A', training_rate, 90, '', ''),
    ('Juniper', 'dun', 'mare', 13, '14.2', [('Tom Hart', 100)], 'River Paddock', grass, 380, '', ''),
    ('Lark', 'grey', 'mare', 9, '15.0', [('Claire Moss', 100)], 'River Paddock', grass, 200, '', ''),
    ('Monty', 'bay', 'gelding', 17, '16.0', [('Ben Cole', 100)], 'Orchard', part, 1200, '', ''),
    ('Nutmeg', 'chestnut', 'gelding', 11, '15.1', [('Priya Patel', 100)], 'Orchard', grass, 450, '', ''),
    ('Poppy', 'chestnut', 'mare', 8, '14.1', [('Amy Cole', 100)], 'River Paddock', grass, 310, '', ''),
    ('Rowan', 'brown', 'gelding', 12, '16.2', [('Raj Patel', 100)], 'Stable Yard', full, 740, '', ''),
    ('Sorrel', 'chestnut', 'mare', 15, '15.0', [('Olivia Reed', 100)], 'Stable Yard', full, 990, '', ''),
    ('Teasel', 'roan', 'gelding', 4, '15.2', [('Lucy Grant', 100)], 'River Paddock', grass, 60, '', ''),
]


def inches(hands):
    whole, part_ = hands.split('.')
    return int(whole) * 4 + int(part_)


horses = {}
barn_next = {name: 0 for name in barns}
for name, colour, sex, age, hands, shares, place, rate, days, sire, dam in HORSES:
    horse = Horse.objects.create(
        name=name, color=colour, sex=sex, date_of_birth=date(today.year - age, 4, 20), dob_precision='year',
        height_inches=inches(hands), sire_name=sire, dam_name=dam, has_passport=name not in ('Teasel', 'Hazel'),
        passport_number='' if name in ('Teasel', 'Hazel') else f'826000{random.randint(10_000_000, 99_999_999)}',
        microchip='' if name == 'Teasel' else f'826098{random.randint(100_000_000, 999_999_999)}',
    )
    horses[name] = horse
    for owner_name, share in shares:
        OwnershipShare.objects.create(
            horse=horse, owner=owners[owner_name], share_percentage=Decimal(share),
            is_primary_contact=owner_name == shares[0][0],
        )
    location = places[place]
    Placement(horse=horse, owner=owners[shares[0][0]], location=location, rate_type=rate,
              start_date=ago(days)).save()
    if location.location_type == Location.LocationType.BARN:
        stable = Stable.objects.filter(location=location).order_by('position')[barn_next[place]]
        barn_next[place] += 1
        StableStay.objects.create(horse=horse, stable=stable, start_date=ago(days))

# A recent move: Bramble came from Long Meadow to Top Field this week.
bramble_now = Placement.objects.get(horse=horses['Bramble'], end_date__isnull=True)
Placement.objects.filter(pk=bramble_now.pk).update(start_date=ago(3))
Placement(horse=horses['Bramble'], owner=owners['Tom Hart'], location=places['Long Meadow'], rate_type=grass,
          start_date=ago(640), end_date=ago(4)).save()

# Teasel arrived two days ago, and Daisy moved to Mare Paddock yesterday.
Placement.objects.filter(horse=horses['Teasel']).update(start_date=ago(2))
daisy_now = Placement.objects.get(horse=horses['Daisy'], end_date__isnull=True)
Placement.objects.filter(pk=daisy_now.pk).update(start_date=ago(1))
Placement(horse=horses['Daisy'], owner=owners['Peter Lowe'], location=places['Bottom Paddock'], rate_type=grass,
          start_date=ago(180), end_date=ago(2)).save()

# Wren left this week. The Arrival video brings her back.
wren = Horse.objects.create(
    name='Wren', color='bay', sex='mare', date_of_birth=date(today.year - 11, 5, 1), dob_precision='year',
    height_inches=inches('15.2'), sire_name='Woodlark', dam_name='Summer Rain', has_passport=True,
    passport_number='826000' + str(random.randint(10_000_000, 99_999_999)),
)
OwnershipShare.objects.create(horse=wren, owner=owners['Helen Marsh'], share_percentage=100, is_primary_contact=True)
Placement(horse=wren, owner=owners['Helen Marsh'], location=places['Long Meadow'], rate_type=grass,
          start_date=ago(400), end_date=ago(5)).save()
horses['Wren'] = wren

# ── Pedigrees ────────────────────────────────────────────────────────────
# The app keeps pedigrees in their own table. The five horses of the Home
# page get two generations, from the same names as the page.
from marketing.demo import GRANDPARENTS  # noqa: E402
from pedigree.models import PedigreeHorse  # noqa: E402


def ancestor(name, sex):
    return PedigreeHorse.objects.get_or_create(name=name, defaults={'sex': sex})[0] if name else None


for name, horse in horses.items():
    family = GRANDPARENTS.get(name.lower()) or (horse.sire_name, horse.dam_name, '', '', '', '')
    sire, dam, sire_sire, sire_dam, dam_sire, dam_dam = family
    if not sire and not dam:
        continue
    sire_row, dam_row = ancestor(sire, 'M'), ancestor(dam, 'F')
    if sire_row and (sire_sire or sire_dam):
        sire_row.sire, sire_row.dam = ancestor(sire_sire, 'M'), ancestor(sire_dam, 'F')
        sire_row.save()
    if dam_row and (dam_sire or dam_dam):
        dam_row.sire, dam_row.dam = ancestor(dam_sire, 'M'), ancestor(dam_dam, 'F')
        dam_row.save()
    # The app makes a pedigree row for each new horse: fill in that one.
    PedigreeHorse.objects.update_or_create(horse=horse, defaults={
        'name': name, 'sex': 'F' if horse.sex == 'mare' else 'M', 'colour': horse.color,
        'year_of_birth': horse.date_of_birth.year, 'sire': sire_row, 'dam': dam_row,
    })

# ── Health ───────────────────────────────────────────────────────────────
flu = VaccinationType.objects.get_or_create(
    name='Flu and tetanus', defaults={'interval_months': 12, 'reminder_days_before': 30})[0]
FARRIER_PRICE = {'trim': Decimal('40.00'), 'front_shoes': Decimal('75.00'), 'full_set': Decimal('95.00')}
on_yard = [h for n, h in horses.items() if n != 'Wren']
for number, horse in enumerate(on_yard):
    given = ago(random.choice([40, 90, 150, 220, 300, 340, 352, 371]))
    Vaccination.objects.create(horse=horse, vaccination_type=flu, date_given=given,
                               next_due_date=given + timedelta(days=365), vet=vets, cost=Decimal('55.00'))
    # The last visit was 3 to 50 days ago, so a few horses are overdue.
    last = random.randint(3, 50)
    work = random.choice(['trim', 'trim', 'front_shoes', 'full_set'])
    for visit in range(3):
        shod = ago(last + visit * 42)
        FarrierVisit.objects.create(
            horse=horse, date=shod, service_provider=farrier, work_done=work,
            next_due_date=shod + timedelta(days=42), cost=FARRIER_PRICE[work],
        )
    wormed = ago(random.choice([25, 60, 95]))
    WormingTreatment.objects.create(horse=horse, date=wormed, next_due_date=wormed + timedelta(days=90),
                                    product_name=random.choice(['Equest', 'Eqvalan', 'Panacur']))
    if number % 3 == 0:
        WormEggCount.objects.create(horse=horse, date=ago(random.choice([30, 70])), count=random.choice([0, 50, 150, 300]),
                                    lab_name='Example Lab')

for horse, days, reason, follow, cost in (
    ('Maple', 6, 'Lameness check, near fore', 8, '145.00'),
    ('Hector', 9, 'Cut on the off hind', 5, '96.50'),
    ('Duke', 15, 'Routine dental check', None, '65.00'),
    ('Rosa', 26, 'Annual health check', None, '80.00'),
    ('Otis', 34, 'Pre-arrival check', None, '120.00'),
    ('Captain', 48, 'Sore back, physio referral', None, '110.00'),
):
    VetVisit.objects.create(horse=horses[horse], date=ago(days), vet=vets, reason=reason, cost=Decimal(cost),
                            follow_up_date=ago(-follow) if follow else None)

for horse, name, kind, part_, days, status in (
    ('Hector', 'Cut on the off hind', 'injury', 'off_hind', 9, 'active'),
    ('Maple', 'Lame on the near fore', 'injury', 'near_fore', 6, 'monitoring'),
    ('Bonnie', 'Sweet itch', 'illness', 'body', 120, 'monitoring'),
    ('Jet', 'Mud fever', 'illness', 'near_hind', 60, 'resolved'),
    ('Captain', 'Sore back', 'other', 'back', 48, 'resolved'),
):
    MedicalCondition.objects.create(horse=horses[horse], name=name, kind=kind, body_part=part_,
                                    diagnosed_date=ago(days), status=status)

# ── Breeding ─────────────────────────────────────────────────────────────
BreedingRecord.objects.create(
    mare=horses['Pip'], stallion_name='Kilbrook Star', date_covered=ago(240), date_scanned_14_days=ago(226),
    date_scanned_heartbeat=ago(212), date_foal_due=ago(240) + timedelta(days=340), status='confirmed',
)
BreedingRecord.objects.create(
    mare=horses['Clover'], stallion_name='Clover Hill', date_covered=ago(560), date_foal_due=ago(220),
    foal_dob=ago(214), foal_sex='filly', foal_colour='chestnut', status='born',
)
BreedingRecord.objects.create(mare=horses['Fern'], stallion_name='Golden Ember', date_covered=ago(9), status='covered')

# ── Training ─────────────────────────────────────────────────────────────
canter = WorkType.objects.filter(name__iexact='Canter').first() or WorkType.objects.create(name='Canter', kind='ridden', effort=2)
hack = WorkType.objects.filter(name__iexact='Hack').first() or WorkType.objects.create(name='Hack', kind='ridden', effort=1)
flat = WorkType.objects.filter(name__iexact='Flatwork').first() or WorkType.objects.create(name='Flatwork', kind='ridden', effort=2)
arena = Venue.objects.get_or_create(name='Arena')[0]
gallop = Venue.objects.get_or_create(name='Gallop')[0]
first = Lot.objects.create(name='First lot', position=1, usual_work_type=canter)
second = Lot.objects.create(name='Second lot', position=2, usual_work_type=hack)
for horse in ('Archie', 'Captain', 'Ember', 'Duke'):
    HorseTraining.objects.update_or_create(horse=horses[horse], defaults={'status': 'in_work', 'status_since': ago(60)})
for horse in ('Domino', 'Flint', 'Kestrel', 'Otis'):
    HorseTraining.objects.update_or_create(horse=horses[horse], defaults={'status': 'light', 'status_since': ago(20)})
HorseTraining.objects.update_or_create(horse=horses['Hector'], defaults={'status': 'box_rest', 'status_since': ago(9)})
training.add_to_lot(first, [horses[n] for n in ('Archie', 'Captain', 'Ember', 'Duke')])
training.add_to_lot(second, [horses[n] for n in ('Domino', 'Flint', 'Kestrel', 'Otis')])
for weekday in range(7):
    LotWeekPlan.objects.create(lot=first, weekday=weekday, no_lot=weekday == 6,
                               work_type=None if weekday == 6 else (flat if weekday in (1, 4) else canter),
                               venue=None if weekday == 6 else (arena if weekday in (1, 4) else gallop))
    LotWeekPlan.objects.create(lot=second, weekday=weekday, no_lot=weekday == 6,
                               work_type=None if weekday == 6 else hack)
for name in ('Ella Hughes', 'Josh Reed'):
    Rider.objects.get_or_create(name=name)
# Two weeks of lot boards, done: the yard has used Training for a while, so
# its first-run checklist does not show.
from training.models import LotDay, TrainingSettings  # noqa: E402

TrainingSettings.current()  # the yard's one row (organisations/yard_settings.py)
for days in range(1, 15):
    day = ago(days)
    if day.weekday() == 6:
        continue
    LotDay.objects.create(lot=first, date=day, work_type=canter, status='done', created_by=sam)
    LotDay.objects.create(lot=second, date=day, work_type=hack, status='done', created_by=sam)
    for lot_horses, work in ((('Archie', 'Captain', 'Ember', 'Duke'), canter), (('Domino', 'Flint', 'Kestrel', 'Otis'), hack)):
        for name in lot_horses:
            Activity.objects.create(horse=horses[name], date=day, work_type=work, minutes=random.choice([30, 40, 45]),
                                    status='done', source='board')

# ── Charges, feed and invoices ───────────────────────────────────────────
month_start = today.replace(day=1)
last_month_end = month_start - timedelta(days=1)
last_month_start = last_month_end.replace(day=1)

for horse, kind, days, what, amount in (
    ('Duke', 'farrier', 4, 'Farrier: front shoes', '75.00'),
    ('Duke', 'dentist', 15, 'Dentist: routine', '65.00'),
    ('Maple', 'vet', 6, 'Vet: lameness check', '145.00'),
    ('Hector', 'vet', 9, 'Vet: cut on the off hind', '96.50'),
    ('Pip', 'farrier', 4, 'Farrier: trim', '40.00'),
    ('Bramble', 'farrier', 12, 'Farrier: trim', '40.00'),
    ('Otis', 'vaccination', 3, 'Flu and tetanus', '55.00'),
    ('Rosa', 'vet', 26, 'Vet: annual health check', '80.00'),
    ('Clover', 'feed', 5, 'Hard feed, 2 bags', '32.00'),
    ('Willow', 'transport', 2, 'Transport to the vet', '45.00'),
    ('Captain', 'physio', 20, 'Physio', '60.00'),
    ('Juniper', 'farrier', 10, 'Farrier: trim', '40.00'),
):
    horse_obj = horses[horse]
    share = OwnershipShare.objects.filter(horse=horse_obj, is_primary_contact=True).first()
    ExtraCharge.objects.create(horse=horse_obj, owner=share.owner, charge_type=kind, date=ago(days), description=what,
                               amount=Decimal(amount), split_by_ownership=True, created_by=sam)

for place, days, feed, quantity in (
    ('Long Meadow', 1, 'hay', '2 bales'), ('Top Field', 1, 'hay', '3 bales'), ('Mare Paddock', 2, 'haylage', '1 bale'),
    ('Long Meadow', 3, 'hay', '2 bales'), ('Bottom Paddock', 4, 'hay', '1 bale'),
):
    FeedOut.objects.create(location=places[place], date=ago(days), feed_type=FeedType.starting(feed), quantity=quantity)

# Two months of invoices, made by the app's own sums. October's are all
# paid. November's went out on 1 December, and five owners have paid, one
# a day, so the payments do not fill the dashboard's Timeline.
def at(day):
    return timezone.make_aware(timezone.datetime.combine(day, timezone.datetime.min.time()))


month_before_start = (last_month_start - timedelta(days=1)).replace(day=1)
for start, end in ((month_before_start, last_month_start - timedelta(days=1)), (last_month_start, last_month_end)):
    made = []
    for owner in Owner.objects.all():
        try:
            made += list(InvoiceService.create_invoices(owner, start, end))
        except Exception:  # noqa: BLE001 - an owner with nothing to bill is not an error here
            continue
    sent = end + timedelta(days=1)
    for number, invoice in enumerate(made):
        Invoice.objects.filter(pk=invoice.pk).update(status='sent', sent_at=at(sent))
        if end == last_month_end and number >= 5:
            continue
        paid = sent + timedelta(days=4 + number) if end != last_month_end else ago(5 - number)
        Payment.objects.create(invoice=invoice, date=paid, amount=invoice.total, method='bank', reference='Example')
        Invoice.objects.filter(pk=invoice.pk).update(status='paid', paid_at=at(paid))

# ── Staff and the rota ───────────────────────────────────────────────────
sites = ['Hill Farm', 'Brook Yard']
sam_staff = StaffMember.objects.create(name='Sam Carter', job_title='Yard manager', sites=sites, user=sam,
                                       start_date=ago(900), phone='07700 900401')
ella = StaffMember.objects.create(name='Ella Hughes', job_title='Groom', sites=sites, start_date=ago(400),
                                  phone='07700 900402')
josh = StaffMember.objects.create(name='Josh Reed', job_title='Rider', sites=['Hill Farm'], start_date=ago(200),
                                  phone='07700 900403')
week_start = today - timedelta(days=today.weekday())
for offset in range(6):
    day = week_start + timedelta(days=offset)
    Shift.objects.create(staff=ella, date=day, part='am' if offset % 2 else 'all', site='Hill Farm')
    if offset < 5:
        Shift.objects.create(staff=josh, date=day, part='am', site='Hill Farm')
    if offset in (2, 3, 4):
        Shift.objects.create(staff=sam_staff, date=day, part='all', site='Brook Yard' if offset == 3 else 'Hill Farm')

print('demo yard:', Horse.objects.count(), 'horses,', Owner.objects.count(), 'owners,',
      Location.objects.count(), 'places,', Invoice.objects.count(), 'invoices')
