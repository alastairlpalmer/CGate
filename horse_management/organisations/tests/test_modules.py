"""The modules that platform staff switch on or off for each yard
(organisations/modules.py). Racing is the first, Training the second."""

from importlib import import_module
from types import SimpleNamespace

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import models
from django.test import TestCase, override_settings
from django.urls import reverse

from organisations.context import organisation_context
from organisations.models import Organisation
from organisations.modules import BY_KEY, MODULES, module_on
from organisations.new_yard import create_yard

User = get_user_model()


class CacheClearedMixin:
    def setUp(self):
        # The switch is cached for each yard; the test database rolls back,
        # the cache does not.
        cache.clear()
        self.addCleanup(cache.clear)
        super().setUp()


class ModuleTests(CacheClearedMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')

    def test_each_module_has_a_field_and_a_server_switch(self):
        self.assertEqual(set(BY_KEY), {'racing', 'training'})
        for module in MODULES:
            field = Organisation._meta.get_field(module.field)
            self.assertIsInstance(field, models.BooleanField)
            self.assertFalse(field.default, module.key)
            self.assertTrue(hasattr(settings, module.setting), module.setting)

    def test_a_new_yard_starts_with_racing_off_and_yard_1_with_it_on(self):
        self.assertTrue(self.yard_a.racing_enabled)
        self.assertFalse(self.yard_b.racing_enabled)
        yard, _person, _made = create_yard('Hill Farm', administrator_email='sam@hillfarm.example')
        self.assertFalse(yard.racing_enabled)

    def test_it_reads_the_current_yard(self):
        with organisation_context(self.yard_a):
            self.assertTrue(module_on('racing'))
        with organisation_context(self.yard_b):
            self.assertFalse(module_on('racing'))
        self.assertTrue(module_on('racing', self.yard_a.pk))
        self.assertFalse(module_on('racing', self.yard_b.pk))

    def test_with_no_current_yard_it_reads_organisation_1(self):
        self.assertTrue(module_on('racing'))

    @override_settings(RACING_ENABLED=False)
    def test_the_server_switch_off_turns_it_off_in_every_yard(self):
        self.assertFalse(module_on('racing', self.yard_a.pk))

    def test_a_yard_that_does_not_exist_has_no_modules(self):
        self.assertFalse(module_on('racing', 999_999))

    def test_the_cache_saves_queries_and_a_saved_yard_is_read_again(self):
        self.assertFalse(module_on('racing', self.yard_b.pk))
        with self.assertNumQueries(0):
            self.assertFalse(module_on('racing', self.yard_b.pk))
        self.yard_b.racing_enabled = True
        self.yard_b.save()
        self.assertTrue(module_on('racing', self.yard_b.pk))
        self.assertTrue(module_on('racing', self.yard_a.pk))

    def test_in_a_request_it_reads_the_loaded_yard_with_no_query(self):
        from organisations.modules import request_yard

        # The row as the request loaded it; the database still says off.
        self.yard_b.racing_enabled = True
        with organisation_context(self.yard_b), request_yard(self.yard_b), self.assertNumQueries(0):
            self.assertTrue(module_on('racing'))

    def test_a_loaded_row_of_another_yard_is_not_used(self):
        from organisations.modules import request_yard

        yard_c = Organisation.objects.create(name='Yard C', slug='yard-c')
        self.yard_b.racing_enabled = True
        with organisation_context(yard_c), request_yard(self.yard_b):
            self.assertFalse(module_on('racing'))

    def test_the_migration_turns_racing_on_for_the_yards_that_exist(self):
        migration = import_module('organisations.migrations.0005_racing_switch')
        migration.racing_on_for_existing_yards(apps, SimpleNamespace(connection=SimpleNamespace(alias='default')))
        self.yard_b.refresh_from_db()
        self.assertTrue(self.yard_b.racing_enabled)


class AdminSwitchTests(CacheClearedMixin, TestCase):
    """Only platform staff switch a module, on the yard's page in the
    Django admin (Organisations)."""

    def setUp(self):
        super().setUp()
        self.root = User.objects.create_superuser('root', 'root@example.com', 'pw')
        self.client.force_login(self.root)
        self.yard = Organisation.objects.create(name='Yard B', slug='yard-b')
        self.change = reverse('admin:organisations_organisation_change', args=[self.yard.pk])

    def test_platform_staff_switch_racing_on_and_the_history_keeps_who(self):
        self.assertContains(self.client.get(self.change), 'name="racing_enabled"')
        response = self.client.post(self.change, {
            'name': 'Yard B', 'slug': 'yard-b', 'status': 'trial', 'plan': '', 'data_region': '',
            'racing_enabled': 'on',
        })
        self.assertEqual(response.status_code, 302)
        self.yard.refresh_from_db()
        self.assertTrue(self.yard.racing_enabled)
        latest = self.yard.history.first()
        self.assertTrue(latest.racing_enabled)
        self.assertEqual(latest.history_user, self.root)
        self.assertTrue(module_on('racing', self.yard.pk))

    def test_the_list_of_yards_shows_and_filters_racing(self):
        response = self.client.get(reverse('admin:organisations_organisation_changelist'), {'racing_enabled__exact': '0'})
        self.assertContains(response, 'column-racing_enabled')
        self.assertContains(response, 'Yard B')

    def test_the_new_yard_form_offers_racing_off(self):
        response = self.client.get(reverse('admin:organisations_organisation_add'))
        self.assertContains(response, 'name="racing_enabled"')
        self.assertFalse(response.context['adminform'].form['racing_enabled'].value())

    def test_a_yard_administrator_cannot_open_the_switch(self):
        from core.roles_testutils import make_admin

        administrator = make_admin('yard-admin')
        administrator.is_staff = True
        administrator.save()
        self.client.force_login(administrator)
        self.assertNotEqual(self.client.get(self.change).status_code, 200)
        self.client.post(self.change, {
            'name': 'Yard B', 'slug': 'yard-b', 'status': 'trial', 'plan': '', 'data_region': '',
            'racing_enabled': 'on',
        })
        self.yard.refresh_from_db()
        self.assertFalse(self.yard.racing_enabled)


@override_settings(TRAINING_ENABLED=True)
class TrainingSwitchTests(CacheClearedMixin, TestCase):
    """Training is a module: on for a yard only when the server switch and
    the yard's own switch are both on (training go-live check, 14 Dec 2026)."""

    def setUp(self):
        super().setUp()
        from core.roles_testutils import make_admin

        self.yard_a = Organisation.objects.default()
        self.yard_b = Organisation.objects.create(name='Yard B', slug='yard-b')
        self.client.force_login(make_admin('boss'))

    def switch(self, on):
        Organisation.objects.filter(pk=self.yard_a.pk).update(training_enabled=on)
        cache.clear()

    def test_yard_1_starts_with_training_on_and_a_new_yard_with_it_off(self):
        self.assertTrue(self.yard_a.training_enabled)
        self.assertFalse(self.yard_b.training_enabled)
        yard, _person, _made = create_yard('Hill Farm', administrator_email='sam@hillfarm.example')
        self.assertFalse(yard.training_enabled)
        self.assertTrue(module_on('training', self.yard_a.pk))
        self.assertFalse(module_on('training', self.yard_b.pk))

    @override_settings(TRAINING_ENABLED=False)
    def test_the_server_switch_off_turns_training_off_in_every_yard(self):
        from training.access import training_on

        self.assertFalse(training_on(self.yard_a.pk))
        self.assertEqual(self.client.get(reverse('training_home')).status_code, 404)

    def test_the_migration_turns_training_on_for_yard_1_only(self):
        self.switch(False)
        migration = import_module('organisations.migrations.0006_training_switch')
        migration.training_on_for_the_first_yard(apps, SimpleNamespace(connection=SimpleNamespace(alias='default')))
        self.yard_a.refresh_from_db()
        self.yard_b.refresh_from_db()
        self.assertTrue(self.yard_a.training_enabled)
        self.assertFalse(self.yard_b.training_enabled)

    def test_a_yard_with_training_off_sees_no_training(self):
        page = self.client.get(reverse('dashboard'))
        self.assertContains(page, 'href="/training/"')
        self.assertEqual(self.client.get(reverse('training_home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('help_article', args=['training'])).status_code, 200)
        self.switch(False)
        self.assertNotContains(self.client.get(reverse('dashboard')), 'href="/training/"')
        self.assertEqual(self.client.get(reverse('training_home')).status_code, 404)
        self.assertEqual(self.client.get(reverse('training_board')).status_code, 404)
        self.assertEqual(self.client.get(reverse('help_article', args=['training'])).status_code, 404)

    def test_platform_staff_switch_training_on_and_the_history_keeps_who(self):
        root = User.objects.create_superuser('root', 'root@example.com', 'pw')
        self.client.force_login(root)
        change = reverse('admin:organisations_organisation_change', args=[self.yard_b.pk])
        self.assertContains(self.client.get(change), 'name="training_enabled"')
        response = self.client.post(change, {
            'name': 'Yard B', 'slug': 'yard-b', 'status': 'trial', 'plan': '', 'data_region': '',
            'training_enabled': 'on',
        })
        self.assertEqual(response.status_code, 302)
        self.yard_b.refresh_from_db()
        self.assertTrue(self.yard_b.training_enabled)
        self.assertEqual(self.yard_b.history.first().history_user, root)
        self.assertTrue(module_on('training', self.yard_b.pk))
