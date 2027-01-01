"""More data for the browser tests, on top of the three seeds of tools/qa.

    python manage.py shell < e2e/seed.py

run.py runs this after seed_qa.py, mobile_seed.py and phone_yard_seed.py.
The tests name horses by their number. Each test has its own horses, so
that one test does not change what another test counts:

| Horses | Test |
|---|---|
| 59, 68 | injury_flow, then injury_more (it reads the injuries that injury_flow made) |
| 1 to 5, 7 | injury_more |
| 41, 50 | injury_edge |
| 6 | horse_diary (it adds one note and deletes it) |
| 8, 9 | visit_injury_link |
| 12, 13 | injury_tile |
| 14, 15 | visit_vaccinations |
| 16, 17 | worming_egg_count |
| 18 to 21 | visit_photos |
| 24, 25 | weak_signal (the role Yard staff adds a note, a photo and two injuries to each) |
| 30, 31 | departure (it sets their expected departure to today, then they leave) |
| the first mare | record_tiles (it reads the tiles and records nothing) |
| the first horse with a place on the yard | phone_screens (it reads the screens and records nothing) |
| none | push_settings (it changes only the notification choices and devices of the administrator) |
| none | arrival_dates (it adds two horses of Alice Anderson in Ridge Field) |
| none | month_end (it adds an owner with two invoices) |
| none | training_day (it adds two lots, each with 16 horses, to the board of today) |
| none | bulk_invoices (it adds four owners, each with a horse, and makes drafts for them) |
| none | locations_filters (two sites of its own, Brook Farm and Hilltop, with no horse) |
| the last three horses with a place on the yard, from 22 up | horse_popup (it moves them to a field of its own, Popup Paddock on Popup Farm, then reads the screens) |
"""

from django.contrib.auth import get_user_model

from core.models import Horse, HorsePhoto, Location, Role
from core.roles_testutils import assign_role
from core.stables import add_stables
from health.models import (
    MedicalCondition,
    Vaccination,
    VaccinationType,
    VetVisit,
    WormEggCount,
    WormingTreatment,
)
from training import services
from training.models import Lot, WorkType

User = get_user_model()

# Three roles for the tests of who sees what: Health to view, no Health,
# and Health in full.
base = dict(Role.objects.get(name='Viewer').access)
for name, health, horses in (('healthview', 'view', 'view'), ('nohealth', 'hidden', 'view'), ('healthfull', 'full', 'full')):
    training = 'full' if name == 'healthfull' else 'hidden'
    role, _ = Role.objects.get_or_create(
        name=f'QA {name}',
        defaults={'access': {**base, 'health': health, 'horses': horses, 'training': training}},
    )
    user, _ = User.objects.get_or_create(username=name, defaults={'email': f'{name}@example.com'})
    user.set_password('QaPass12345!')
    user.save()
    assign_role(user, role)

# weak_signal: a person with the starter role for the yard.
yardhand, _ = User.objects.get_or_create(username='yardhand', defaults={'email': 'yardhand@example.com'})
yardhand.set_password('QaPass12345!')
yardhand.save()
assign_role(yardhand, Role.objects.get(name='Yard staff'))

# A lot with three horses, for the Training part of an injury.
canter, _ = WorkType.objects.get_or_create(name='Canter', defaults={'kind': 'ridden', 'effort': 2})
lot, _ = Lot.objects.get_or_create(name='First lot', defaults={'usual_work_type': canter})
services.add_to_lot(lot, list(Horse.objects.filter(pk__in=[4, 5, 6])))

# visit_vaccinations: three vaccination types, and two horses with no vaccination.
VaccinationType.objects.get_or_create(name='Tetanus', defaults={'interval_months': 24})
VaccinationType.objects.get_or_create(name='Herpes (EHV)', defaults={'interval_months': 6})
Vaccination.objects.filter(horse_id__in=[14, 15]).delete()

# worming_egg_count: two horses with no egg count and no worming treatment.
WormingTreatment.objects.filter(horse_id__in=[16, 17]).delete()
WormEggCount.objects.filter(horse_id__in=[16, 17]).delete()

# visit_photos: four horses with no vet visit, no condition and no photo.
VetVisit.objects.filter(horse_id__in=[18, 19, 20, 21]).delete()
MedicalCondition.objects.filter(horse_id__in=[18, 19, 20, 21]).delete()
HorsePhoto.all_objects.filter(horse_id__in=[18, 19, 20, 21]).delete()

# locations_filters: two sites with a map, far apart, and a barn on one
# (docs/LOCATIONS_FILTERS_PLAN.md). No horse is on them, so the screens of
# the other tests do not change.
def square(west, south, side=0.003):
    return {'type': 'Polygon', 'coordinates': [[
        [west, south], [west + side, south], [west + side, south + side],
        [west, south + side], [west, south],
    ]]}


for site, name, west, south in (
    ('Brook Farm', 'Brook Meadow', -2.400, 51.700),
    ('Hilltop', 'Ridge Field', -2.200, 51.550),
    ('Hilltop', 'Spring Field', -2.196, 51.550),
):
    Location.objects.update_or_create(
        site=site, name=name, defaults={'capacity': 6, 'boundary': square(west, south)},
    )
hilltop_barn, made = Location.objects.get_or_create(
    site='Hilltop', name='Hilltop Barn', defaults={'location_type': Location.LocationType.BARN},
)
if made:
    add_stables(hilltop_barn, 4)

print(
    'e2e seed done:', User.objects.count(), 'users;', lot.members.count(), 'horses in the lot;',
    VaccinationType.objects.filter(is_active=True).count(), 'vaccination types',
)
