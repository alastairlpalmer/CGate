"""The yard records that C-vet makes say that the vet added them
(docs/TIMELINE_ADDED_BY_PLAN.md).

The Timeline of the horse page shows "Vet · <practice>" on them. The old
records get the vet from cvet 0013, which reads the notes inside this app.
"""

import importlib
from types import SimpleNamespace

from django.apps import apps as django_apps
from django.db import connection
from django.urls import reverse

from core import horse_record
from core.models import Horse
from core.roles_testutils import make_admin
from health.models import FarrierVisit, ProviderVisit, Vaccination, VaccinationType, VetVisit
from health.test_farrier_today import make_farrier

from .models import ClinicalNote
from .tests_billing import PRICES, BillingCase, line, price_data

fill = importlib.import_module('cvet.migrations.0013_added_by_old_supplier_rows').fill


class FromCVetTests(BillingCase):
    def finish_with_a_vaccination(self):
        flu = VaccinationType.objects.create(name='Flu/Tet', interval_months=12)
        data = price_data(vaccination_type_id=str(flu.pk))
        self.assertEqual(self.client.post(PRICES, data).status_code, 201)
        self.finish(self.visit((self.horse, [
            line(price_id=data['id']),
            line(description='Visit fee', unit_price='40.00'),
        ], {})))

    def test_the_records_are_added_by_the_vet(self):
        self.finish_with_a_vaccination()
        self.assertEqual(VetVisit.objects.get().created_by, self.vet)
        self.assertEqual(Vaccination.objects.get().created_by, self.vet)

    def test_the_label_is_the_practice(self):
        who = horse_record.who(self.vet)
        self.assertEqual((who.group, who.text), ('supplier', f'Vet · {self.practice.name}'))

    def test_the_yard_timeline_shows_the_label(self):
        self.finish_with_a_vaccination()
        self.client.force_login(make_admin('office'))
        response = self.client.get(reverse('horse_detail', args=[self.horse.pk]))
        rows = [e for e in response.context['timeline_events'] if e['type'] in ('vet_visit', 'vaccination')]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual([who.text for who in row['by']], [f'Vet · {self.practice.name}'])


class OldRowsTests(BillingCase):
    """cvet 0013: the old supplier rows get who added them."""

    def run_fill(self):
        # The migration's schema editor, as far as fill() uses it: on
        # Postgres it also runs SET CONSTRAINTS ALL IMMEDIATE.
        def execute(sql):
            with connection.cursor() as cursor:
                cursor.execute(sql)

        fill(django_apps, SimpleNamespace(connection=connection, execute=execute))

    def test_old_c_vet_records_get_the_vet(self):
        self.finish(self.visit((self.horse, [line(description='Visit fee', unit_price='40.00')], {})))
        VetVisit.objects.update(created_by=None)
        self.run_fill()
        self.assertEqual(VetVisit.objects.get().created_by, self.vet)
        self.assertTrue(ClinicalNote.objects.get().yard_records)

    def test_old_farrier_page_records_get_the_farrier(self):
        farrier, provider = make_farrier()
        visit = ProviderVisit.objects.create(provider=provider, created_by=farrier)
        from_page = FarrierVisit.objects.create(
            horse=self.horse, date=visit.date, work_done='trim', provider_visit=visit, service_provider=provider)
        typed = FarrierVisit.objects.create(
            horse=Horse.objects.create(name='Pip'), date=visit.date, work_done='trim')
        self.run_fill()
        from_page.refresh_from_db()
        typed.refresh_from_db()
        self.assertEqual(from_page.created_by, farrier)
        # A record that the yard typed: the app does not know who. No guess.
        self.assertIsNone(typed.created_by)

    def test_a_row_with_a_person_does_not_change(self):
        self.finish(self.visit((self.horse, [line(description='Visit fee', unit_price='40.00')], {})))
        office = make_admin('office')
        VetVisit.objects.update(created_by=office)
        self.run_fill()
        self.assertEqual(VetVisit.objects.get().created_by, office)
