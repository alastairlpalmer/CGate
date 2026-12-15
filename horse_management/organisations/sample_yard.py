"""The sample yard: a yard with made-up data, to show and to learn the app.

    python manage.py create_sample_yard --admin-email you@example.com

Every name, place and number is made up, so it is a demo yard
(``Organisation.is_demo``). Dates count from today. It has
2 sites with fields and a barn, 6 owners, 10 horses with their places
and rates, vaccinations, farrier visits and 2 service providers. It is a
yard like any other: its data is its own, and another yard cannot see it.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .context import organisation_context
from .models import Organisation
from .new_yard import create_yard

SAMPLE_NAME = 'Sample Yard'

OWNERS = ('Tom Hart', 'Amy Cole', 'Sarah Jones', 'Raj Patel', 'Claire Moss', 'Helen Marsh')

# name, colour, sex, age, height in inches, owner, place, rate, days on the yard
HORSES = (
    ('Bramble', 'chestnut', 'gelding', 12, 65, 'Tom Hart', 'Top Field', 'grass', 640),
    ('Duke', 'grey', 'gelding', 15, 67, 'Amy Cole', 'Barn A', 'full', 1060),
    ('Pip', 'bay', 'mare', 9, 62, 'Sarah Jones', 'Barn A', 'full', 210),
    ('Maple', 'dun', 'mare', 6, 60, 'Raj Patel', 'Top Field', 'grass', 96),
    ('Otis', 'black', 'gelding', 7, 68, 'Claire Moss', 'Long Meadow', 'grass', 36),
    ('Rosa', 'bay', 'mare', 14, 63, 'Helen Marsh', 'Long Meadow', 'grass', 800),
    ('Willow', 'grey', 'mare', 8, 61, 'Amy Cole', 'Long Meadow', 'part', 300),
    ('Hector', 'brown', 'gelding', 16, 66, 'Tom Hart', 'Barn A', 'full', 1500),
    ('Juniper', 'dun', 'mare', 13, 58, 'Sarah Jones', 'River Paddock', 'grass', 380),
    ('Monty', 'bay', 'gelding', 17, 64, 'Raj Patel', 'River Paddock', 'part', 1200),
)


def _fill(today):
    from billing.models import ServiceProvider
    from core.models import (
        BusinessSettings,
        Horse,
        Location,
        Owner,
        OwnershipShare,
        Placement,
        RateType,
        Stable,
        StableStay,
    )
    from core.stables import add_stables
    from health.models import FarrierVisit, Vaccination, VaccinationType

    def ago(days):
        return today - timedelta(days=days)

    settings = BusinessSettings.get_settings()
    settings.address = 'Sample Farm\nExample Lane\nExampleton\nZZ99 9ZZ'
    settings.phone = '01632 960123'
    settings.email = 'office@example.com'
    settings.save()

    ServiceProvider.objects.create(name='Brookside Equine Vets', provider_type='vet', phone='01632 960200')
    farrier = ServiceProvider.objects.create(name='R. Lane Farrier', provider_type='farrier', phone='07700 900300')

    rates = {
        'grass': RateType.objects.create(name='Grass livery', daily_rate=Decimal('6.00'), applies_to='field'),
        'part': RateType.objects.create(name='Part livery', daily_rate=Decimal('14.00'), applies_to='any'),
        'full': RateType.objects.create(name='Full livery', daily_rate=Decimal('20.00'), applies_to='barn'),
    }

    places = {}
    for site, name, usage, capacity in (
        ('Sample Farm', 'Top Field', 'horses', 8),
        ('Sample Farm', 'Long Meadow', 'mixed', 6),
        ('Sample Farm', 'Hay Field', 'hay', 0),
        ('Brook Yard', 'River Paddock', 'horses', 6),
    ):
        places[name] = Location.objects.create(site=site, name=name, usage=usage, capacity=capacity)
    barn = Location.objects.create(
        site='Sample Farm', name='Barn A', location_type=Location.LocationType.BARN, layout='row',
    )
    add_stables(barn, 6)
    places['Barn A'] = barn

    owners = {}
    for number, name in enumerate(OWNERS, start=1):
        owners[name] = Owner.objects.create(
            name=name, email=f'{name.split()[0].lower()}@example.com', phone=f'07700 900{100 + number:03d}',
            address=f'{number} Example Road\nExampleton\nZZ99 9ZZ',
        )

    flu = VaccinationType.objects.get_or_create(name='Equine influenza', defaults={'interval_months': 12})[0]
    stables = list(Stable.objects.filter(location=barn).order_by('position'))
    for number, (name, colour, sex, age, height, owner, place, rate, days) in enumerate(HORSES):
        horse = Horse.objects.create(
            name=name, color=colour, sex=sex, date_of_birth=date(today.year - age, 4, 20),
            dob_precision='year', height_inches=height,
        )
        OwnershipShare.objects.create(
            horse=horse, owner=owners[owner], share_percentage=Decimal(100), is_primary_contact=True,
        )
        Placement(
            horse=horse, owner=owners[owner], location=places[place], rate_type=rates[rate],
            start_date=ago(days),
        ).save()
        if place == 'Barn A':
            StableStay.objects.create(horse=horse, stable=stables.pop(0), start_date=ago(days))
        # One vaccination in date, one due soon, and one overdue.
        given = ago((number * 37) % 400 + 20)
        Vaccination.objects.create(
            horse=horse, vaccination_type=flu, date_given=given,
            next_due_date=given + timedelta(days=365),
        )
        visit_day = ago((number * 11) % 60 + 5)
        FarrierVisit.objects.create(
            horse=horse, service_provider=farrier, date=visit_day,
            next_due_date=visit_day + timedelta(weeks=6),
        )


def create_sample_yard(*, name=SAMPLE_NAME, administrator_email='', today=None):
    """Make the sample yard. Returns (yard, person, made), as create_yard."""
    with transaction.atomic():
        yard, person, made = create_yard(
            name, status=Organisation.Status.TRIAL, administrator_email=administrator_email,
        )
        # Made-up owners, vets and farriers: its email goes only to its own
        # people with a sign-in (core/outbound.py).
        yard.is_demo = True
        yard.save(update_fields=['is_demo'])
        with organisation_context(yard):
            _fill(today or timezone.localdate())
    return yard, person, made
