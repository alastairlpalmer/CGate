"""An edit of a saved record keeps each choice that the record has.

A list in a form offers the choices in use: active vets, horses on the yard,
locations that are not archived. A saved record can have a choice that is not
in use now. When the list did not have that choice, the page showed the box as
empty, and a save of another box took the choice off the record, with no
message. Each test sends the form as a browser does: what the page shows.
"""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.forms import FileField
from django.forms.models import ModelChoiceField
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from billing.models import ServiceItem, ServiceProvider
from core.models import CalendarEntry, Horse, Location
from core.roles_testutils import make_admin, make_user_with_access
from health.models import BreedingRecord, Vaccination, VaccinationType
from staff.models import StaffMember
from training.models import Rider

POPUP = {'HTTP_HX_REQUEST': 'true', 'HTTP_HX_TARGET': 'popup-body'}


@override_settings(TRAINING_ENABLED=True)
class EditKeepsChoicesTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.client.force_login(make_admin())
        self.horse = Horse.objects.create(name='Otis')

    def edit(self, url, **typed):
        """Open the form, change ``typed``, and save it."""
        form = self.client.get(url, **POPUP).context['form']
        data = {}
        for name, field in form.fields.items():
            if isinstance(field, FileField):
                continue
            value = form[name].value()
            if isinstance(field, ModelChoiceField):
                # A box shows as empty when its value is not in its list.
                options = {str(option) for option, _label in field.choices}
                value = value if str(value) in options else ''
            if value is not None and value is not False:
                data[name] = value
        response = self.client.post(url, {**data, **typed}, **POPUP)
        # 200 is the form again, with a fault.
        self.assertNotEqual(response.status_code, 200)

    def test_a_vaccination_keeps_a_vet_that_is_not_active_now(self):
        vet = ServiceProvider.objects.create(name='Downland Vets', provider_type='vet')
        flu = VaccinationType.objects.create(name='Flu')
        vaccination = Vaccination.objects.create(
            horse=self.horse, vaccination_type=flu, date_given=self.today, vet=vet)
        ServiceProvider.objects.filter(pk=vet.pk).update(is_active=False)

        self.edit(reverse('vaccination_update', args=[vaccination.pk]), batch_number='B-2')

        vaccination.refresh_from_db()
        self.assertEqual(vaccination.batch_number, 'B-2')
        self.assertEqual(vaccination.vet, vet)
        # A new record still offers active vets only.
        new = self.client.get(reverse('vaccination_create')).context['form']
        self.assertNotIn(vet, new.fields['vet'].queryset)

    def test_the_breeding_record_of_a_mare_that_has_left_can_be_edited(self):
        mare = Horse.objects.create(name='Vivian', sex=Horse.Sex.MARE)
        record = BreedingRecord.objects.create(
            mare=mare, stallion_name='Storm', date_covered=self.today - timedelta(days=60))
        Horse.objects.filter(pk=mare.pk).update(is_active=False)

        self.edit(reverse('breeding_update', args=[record.pk]), status='lost')

        record.refresh_from_db()
        self.assertEqual((record.status, record.mare), ('lost', mare))
        new = self.client.get(reverse('breeding_create')).context['form']
        self.assertNotIn(mare, new.fields['mare'].queryset)

    def test_a_calendar_item_keeps_its_horse_and_its_location(self):
        field = Location.objects.create(name='Top field', site='Home')
        entry = CalendarEntry.objects.create(
            title='Sale vetting', date=self.today, horse=self.horse, location=field)
        Horse.objects.filter(pk=self.horse.pk).update(is_active=False)
        Location.objects.filter(pk=field.pk).update(is_archived=True)

        self.edit(reverse('calendar_entry_edit', args=[entry.pk]), title='Vetting')

        entry.refresh_from_db()
        self.assertEqual((entry.title, entry.horse, entry.location), ('Vetting', self.horse, field))

    def test_a_service_keeps_its_vaccination_type(self):
        tetanus = VaccinationType.objects.create(name='Tetanus', is_active=False)
        item = ServiceItem.objects.create(
            name='Tetanus jab', category='vaccination', price=Decimal('40'), vaccination_type=tetanus)

        self.edit(reverse('service_item_update', args=[item.pk]), price='45')

        item.refresh_from_db()
        self.assertEqual((item.price, item.vaccination_type), (Decimal('45'), tetanus))
        new = self.client.get(reverse('service_item_create')).context['form']
        self.assertNotIn(tetanus, new.fields['vaccination_type'].queryset)

    def test_staff_and_riders_keep_a_login_that_is_switched_off(self):
        user = make_user_with_access('jo', horses='view')
        person = StaffMember.objects.create(name='Jo', user=user)
        rider = Rider.objects.create(name='Jo', user=user)
        get_user_model().objects.filter(pk=user.pk).update(is_active=False)

        self.edit(reverse('staff_update', args=[person.pk]), job_title='Groom')
        self.edit(reverse('training_rider_update', args=[rider.pk]), name='Jo B')

        person.refresh_from_db()
        rider.refresh_from_db()
        self.assertEqual((person.user, rider.user, rider.name), (user, user, 'Jo B'))
